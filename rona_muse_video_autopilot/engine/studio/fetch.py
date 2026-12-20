# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Step 3: plan.json -> projects/<slug>/media/shot_<id>.* + sources.json + contact sheets.

Sources: YouTube (Creative Commons filter only) and Wikimedia Commons. Every download is
re-measured (resolution / aspect) and recorded for credits. Contact sheets are for a human
(or Claude) to LOOK at before building - roughly 1 in 5 automatic picks is off-topic.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import contextlib, json, math, os, re, subprocess, sys, shutil, random, threading, time
import truststore; truststore.inject_into_ssl()
import requests
from studio import netproxy           # the member's download proxy (optional, .env RONA_PROXY)
from studio import cookiecopy         # the temp copies of a YouTube login yt-dlp gets (security report 1, M-04)
from studio import commentary as CM   # movie / comic / anime / game explainers: the footage is the work itself
from studio import moments as MO      # a long film: the storyboard moment that matches the line, tried first

CC_FILTER = "EgIwAQ%253D%253D"  # YouTube search filter: Creative Commons
MAX_USES_PER_VIDEO = 3        # hard cap per source video; short sources get fewer (max_uses), and never within MIN_GAP_S
MIN_GAP_S = 45.0              # the same source video never comes back within 45 s of the timeline (members saw 4-5 repeats)


def max_uses(total):
    """how many shots one source video may supply: a short clip is one scene (it looks the same every time)"""
    return 1 if total < 90 else (2 if total < 600 else MAX_USES_PER_VIDEO)
# User-approved (2026-10-02): reuse the Chrome login so YouTube stops answering "confirm you're not a bot".
# Set FETCH_COOKIES_BROWSER="" to disable.
COOKIES_BROWSER = os.environ.get("FETCH_COOKIES_BROWSER", "chrome")
COOKIES_TXT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cookies.txt")   # the member's export
# several download lanes at once (_fetch_lanes): on = this process runs one video's shots on all its lanes; login = the lane id the
# home login (cookies.txt / the Chrome login) may ride - "direct" when the home internet is a lane, else '' (nobody gets it)
_LM = {"on": False, "login": ""}


def _lid():
    """the id of the download lane this thread goes through ('' = none)"""
    ln = netproxy._cur()
    return ln["id"] if ln else ""


def _login_here():
    """the home login may go out here: always on one lane (as before); with several lanes only on the home lane - it follows the
    IP, never the thread (a worker swapped onto a proxy lane loses it there: one Google login on two IPs at once looks stolen)"""
    return not _LM["on"] or bool(_LM["login"] and _lid() == _LM["login"])


def _yt_base(own_login=None):
    """own_login=False: a search running ahead on ANOTHER download lane (_Ahead) - no cookies.txt and no Chrome login there (one
    Google login on two IPs at once looks stolen), only that lane's own cookies (an AdsPower download account). None = decided by
    the lane: with several lanes only the home lane carries the home login (_login_here)"""
    own_login = _login_here() if own_login is None else (own_login and _login_here())
    o = {"quiet": True, "no_warnings": False, "logger": _YtLog(),     # silent, except the n-challenge / PO-token warnings (said once)
         # 8-16 s before each yt-dlp DOWNLOAD (the slower way only; the lookup drops it). There is NO per-request pacing of the
         # page / player requests: yt-dlp reads that from 'sleep_interval_requests', and the 'sleep_requests' key this used to
         # carry was never read (a no-op since it was written). What spaces YouTube calls is SEARCH_GAP_S before each search and one
         # lookup per video per run (_LOOK) - the lookups themselves follow each other as fast as the tries do.
         # Turning the real key on would add ~1-3 s to every lookup - the owner's call, not done silently.
         "sleep_interval": 8, "max_sleep_interval": 16,
         "retries": 1, "extractor_retries": 1, "socket_timeout": 15,     # a stalled connection gives up instead of hanging for minutes
         # JS runtime for YouTube's signature (Node ships with the tool; same as studio.rushes)
         "js_runtimes": {"node": {}}, "remote_components": ["ejs:github"]}
    ck = COOKIES_TXT
    if not os.path.exists(ck) and os.path.exists("cookies.txt"):
        ck = "cookies.txt"
    lck = netproxy.lane_cookies()                # this run's lane is an AdsPower download account: its own cookies -
    if lck:                                      # netproxy.apply below hands yt-dlp this thread's copy of that login
        pass                                     # (with_lane_login: cookiecopy.mine) - never a second copy of it made here,
    #                                              which apply replaced at once and nobody used (security report 1, M-04)
    elif not own_login:
        pass
    elif os.path.exists(ck):                     # exported by the user (most reliable on Windows)
        tmp = cookiecopy.shared(ck, "fetch", (_lid() or "none") if _LM["on"] else "")   # yt-dlp rewrites its cookie file: hand it a
        if tmp:                                                                        # copy (several lanes: one per lane), keep
            o["cookiefile"] = tmp                                                      # the member's export intact
    elif COOKIES_BROWSER:
        o["cookiesfrombrowser"] = (COOKIES_BROWSER,)
    if "browser" in _LOGIN_BAD:                  # the login source itself failed earlier this run (_login_bad): not asked again
        o.pop("cookiesfrombrowser", None)
    if "file" in _LOGIN_BAD and not lck:
        o.pop("cookiefile", None)
    o = netproxy.apply(o)
    key = f"lane:{_lid()}"
    if lck and key in _LOGIN_BAD:                  # AFTER apply() (with_lane_login puts the lane's file back); one lane's broken
        #                                            file never switches the HOME login off. Only while the lane still holds the
        #                                            file that was found dead: the pre-run check / the stale line tell the member to
        #                                            drop a fresh export on its box while the run goes on - that fresh login is used
        #                                            at once (left out, the lane met its next bot check with NO login and the stop
        #                                            recorded the fresh file as the one that failed: the lane never came back)
        if (key not in _DEAD_H or netproxy.login_hash(lck) in ("", _DEAD_H[key])   # still the dead (or unreadable) file / no
                or _bot_n() >= _bot_limit()):                 # file recorded: left out (as before); at its bot-check limit (no call
            o.pop("cookiefile", None)                         # goes out now) the mark stays, so the stop records the DEAD file and
            #                                                   the fresh one brings the lane back through its check (_rejoin / _yt_off)
        else:                                                     # a fresh login landed on its box mid-run: used from now on
            with _STATE_LOCK:
                back = _LOGIN_BAD.pop(key, None) is not None
                _DEAD_H.pop(key, None)
            if back:                                              # (said once: the mark is gone now)
                ln = netproxy.ridden() or {}
                netproxy.say(f"[fetch] lane {ln.get('n', '?')} (Proxy {netproxy.line_of(ln.get('n')) or ln.get('n', '?')}): a fresh "
                             f"YouTube login is on its box - its downloads use it from now on")
    return o


_RUNS, _RUNS_LOCK = {"n": 0}, threading.Lock()   # the fetch runs going on in this process (fetch): the last one to end drops the copies


def _copies_done(ended=True):
    """a fetch run ended: once no other run of this process goes on, _yt_base's login copies leave the temp folder (security report
    1, M-04: the one-lane copy had no clean-up at all; a killed run's: cookiecopy.sweep) - the next run copies afresh; whatever
    else is still recorded goes at exit (cookiecopy.drop_all). ended=False (_lm_off: the several-lane part of a run is over): the
    same, never while another run of this process may still read them (the last run's end drops them then)"""
    with _RUNS_LOCK:
        if ended:
            _RUNS["n"] = max(0, _RUNS["n"] - 1)
        if _RUNS["n"] <= (0 if ended else 1):
            cookiecopy.drop_tag("fetch")


_LOGIN_BAD = {}       # "browser" / "file" -> why the login SOURCE failed this run (not YouTube): searched / looked up without it
_DEAD_H = {}          # "lane:<id>" -> the hash of THAT lane's own login file that was found dead / unreadable (set with its
#                       _LOGIN_BAD mark): the mark holds only while the lane still has that file (_yt_base), and a bot-check stop
#                       records it - never a fresh file dropped on the box since, which then brings the lane back (pick / _yt_off)
_REFRESHED = {}       # several lanes: lane id -> the hash of the fresh login it rejoined this run with (bot-checked again = flagged)
LOGIN_CHECK_SHOTS = 30       # a fetch with this many shots to do checks every proxy lane's OWN login first (one YouTube call each)
REJOIN_LOCK_WAIT_S = 10      # a mid-run rejoin's check waits at most this long for the PC's YouTube queue (the run's main loop - its
#                              sources.json saves, the bar, the fallback - waits with it; busy: tried again at the next join tick)
LOGIN_WAIT_DEFAULT = 20      # minutes a run with no lane left waits for a fresh proxy login (RONA_LOGIN_WAIT_MIN; 0 = at once, as before)


def _login_wait_s():
    """RONA_LOGIN_WAIT_MIN (.env, else the environment) in seconds - 20 min by default, 0 = no wait (the stand-ins at once)"""
    try:
        v = float(netproxy._get("RONA_LOGIN_WAIT_MIN") or LOGIN_WAIT_DEFAULT)
    except (ValueError, OverflowError):
        v = LOGIN_WAIT_DEFAULT
    return max(0.0, v) * 60


def _dead_login():
    """yt-dlp said the login cookies it was given are no longer valid (YouTube retired that login: an open YouTube tab renewed it
    after the export - bug mwdh701b, 2026-11-12). This thread's lane's OWN login: said once per lane, its calls leave it out from
    now on (one request a video instead of two) and it is recorded (.lanes/logins.json: its box, the bell); else the home
    cookies.txt / Chrome login the same way. The warning used to be dropped: nothing said a login had died."""
    lck = netproxy.lane_cookies()
    if lck:
        key, h = f"lane:{_lid()}", netproxy.login_hash(lck)   # (hashed outside the leaf lock: a file read)
        with _STATE_LOCK:
            if key in _LOGIN_BAD:
                return
            _LOGIN_BAD[key] = "its saved YouTube login no longer works (YouTube says its cookies are no longer valid)"
            _DEAD_H[key] = h                                 # THIS file is dead - a fresh one on its box is used again
        ln = netproxy.ridden() or {}
        netproxy.login_note_path(lck, "stale", "YouTube says its saved cookies are no longer valid")
        netproxy.say(f"[fetch] lane {ln.get('n', '?')} (Proxy {netproxy.line_of(ln.get('n')) or ln.get('n', '?')}): its saved YouTube "
                     f"login no longer works (YouTube says its cookies are no longer valid) - its downloads go on WITHOUT it (one "
                     f"request a video instead of two); refresh it: {netproxy.safe_export(ln.get('n'))}")
        return
    src = "file" if (os.path.exists(COOKIES_TXT) or os.path.exists("cookies.txt")) else "browser"
    with _STATE_LOCK:
        if src in _LOGIN_BAD:
            return
        _LOGIN_BAD[src] = "YouTube says its login cookies are no longer valid"
    netproxy.say("[fetch] your " + ("cookies.txt" if src == "file" else "Chrome YouTube login") + " no longer works - YouTube says "
                 "its login cookies are no longer valid (an open YouTube tab renewed the login after it was exported): searching "
                 "WITHOUT a login for the rest of this run. Export a fresh cookies.txt (Chrome, logged in to YouTube: open "
                 "youtube.com/robots.txt, 'Get cookies.txt LOCALLY' -> Export, into the tool's folder) and close that YouTube tab "
                 "right after")


_LOGIN_FAIL_RX = re.compile(       # yt-dlp's OWN messages when it cannot read a login (never a search's / a video's words)
    r"could not copy \w+ cookie database|could not find \w+ cookies? database|failed to decrypt|unable to get key for cookie"
    r"|cannot decrypt v\d+ cookies|does not look like a netscape format cookies file|cookies file must be netscape formatted"
    r"|cookies? (?:database|file)[^\n]{0,40}(?:locked|permission denied|in use by another)"
    r"|could not find local state file|no encrypted key in local state|ERROR: invalid key\s*$", re.I)   # (Chrome's key on Windows)


def _login_failed(e):
    """the login source broke, not YouTube: Chrome open keeps its cookie database locked / its cookies cannot be decrypted, a
    cookies.txt yt-dlp cannot read (2026-11-11: with no cookies.txt, every search failed 'Could not copy Chrome cookie database'
    while Chrome was open - every shot of the GTA training video became a card)"""
    m = re.sub(r"\x1b\[[0-9;]*m", "", str(e))      # yt-dlp colours its 'ERROR:' prefix on a console (a run by hand)
    m = re.sub(r'query ".*?" page \d+|query "[^"]*"|"[^"\n]{0,200}"', " ", m)   # the search's words (quotes in them too:
    #                                                   up to yt-dlp's ' page N') / a quoted title are never the login
    return bool(_LOGIN_FAIL_RX.search(m))


def _login_bad(opts, e):
    """remember the failed login source (said once): this run's later searches / lookups leave it out"""
    ck = str(opts.get("cookiefile") or "")
    lane_own = bool(netproxy.lane_cookies())             # this thread's lane carries its OWN login: the failing file is that one
    src = ("browser" if "cookiesfrombrowser" in opts else f"lane:{_lid()}" if ck and lane_own else "file" if ck else None)
    if src and src not in _LOGIN_BAD:
        _LOGIN_BAD[src] = str(e)[:160]
        if src.startswith("lane:"):
            _DEAD_H[src] = netproxy.login_hash(netproxy.lane_cookies())   # this unreadable file only (_yt_base)
        print("[fetch] " + ("Chrome's YouTube login could not be read (Chrome keeps it locked while it is open, or cannot decrypt "
                            "it) - searching WITHOUT a login for the rest of this run. For a login: close Chrome, or export a "
                            "cookies.txt into the tool's folder." if src == "browser" else
                            "your cookies.txt could not be read - searching WITHOUT a login for the rest of this run. Export a "
                            "fresh one (logged in to YouTube) into the tool's folder." if src == "file" else
                            "this download proxy's own YouTube login file could not be read - its searches run WITHOUT it for the "
                            "rest of this run. Drop a fresh cookies file on its box under Download proxies."), flush=True)


def _probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height:format=duration", "-of", "json", path],
        capture_output=True, text=True, errors="replace").stdout
    d = json.loads(out or "{}")
    s = (d.get("streams") or [{}])[0]
    return s.get("width", 0), s.get("height", 0), float((d.get("format") or {}).get("duration") or 0)


def _yt_search(query, limit=8, cc=True, own_login=None):
    """the raw hits of one YouTube search (flat entries, not filtered) through this thread's download lane"""
    import yt_dlp
    url = f"https://www.youtube.com/results?search_query={requests.utils.quote(query)}" + (f"&sp={CC_FILTER}" if cc else "")
    opts = {**_yt_base(own_login), "extract_flat": True, "playlistend": limit}
    try:
        with yt_dlp.YoutubeDL(opts) as y:
            info = y.extract_info(url, download=False)
    except Exception as e:
        if not (_login_failed(e) and ("cookiesfrombrowser" in opts or "cookiefile" in opts)):
            raise
        _login_bad(opts, e)                                 # the login source broke, not the search: once more without it
        with yt_dlp.YoutubeDL({k: v for k, v in opts.items() if k not in ("cookiesfrombrowser", "cookiefile")}) as y:
            info = y.extract_info(url, download=False)
    return list((info or {}).get("entries") or [])


# AI-made video, by its title or its CHANNEL (Muse autopilot live install V0001: three shots of an AI-drawn "Howard Carter" from a
# channel named "Redrawn AI", titled "Buried Beneath the Sun: How Howard Carter Found Tutankhamun's Tomb" - a real person's AI
# likeness, YouTube's altered content); and someone else's documentary by its channel ("HGDocu": "documentary" in a title only)
AI_MADE = re.compile(r"\b(ai|a\.i\.)\b|\bai[- ]?(generated|art|animat\w*|video|film|made)|midjourney|\bsora\b|\bveo\s?\d|\bkling\b|"
                     r"runway\s?(ml|gen)|stable diffusion|\bredrawn\b|re-?imagined|brought to life", re.I)
DOCU_CH = re.compile(r"docu", re.I)
# (Muse autopilot V0002, 2026-12-14) someone else's branded or edited video: a "POLICE ACTIVITY" bodycam clip with its logo on an
# elephant line, a whale clip under an audio visualizer's bars - the title / channel says what it is
BRANDED = re.compile(r"\bbody\s?cam|police\s?activity|\bdash\s?cam\b|\bvisuali[sz]er\b|\baudio\s?spectrum\b|\blyrics?\b|"
                     r"\bkaraoke\b|\breacts?\b|\breaction\b|\bmeme\b|\bprank\b", re.I)


def branded(e):
    """a search hit / an entry whose title, channel or uploader says it is someone else's branded or edited video (BRANDED)"""
    return bool(BRANDED.search(" ".join(str(e.get(k) or "") for k in ("title", "channel", "uploader", "author"))))


# (Muse autopilot, 2026-12-16, V0004 review: a modern Leopard 2 tank and modern trucks on 1944 lines) a search for a PAST era (the
# archive anchor's "1940s archival footage", a year before 1990, a world war) never takes a hit whose title says it is modern, a
# re-enactment or a game
PAST_Q = re.compile(r"\b(1[6-9]\d0s|1[6-8]\d\d|19[0-8]\d|archival|newsreel|world war|ww ?(?:i{1,2}|1|2)|civil war)\b", re.I)
MODERN_HIT = re.compile(r"\b(re-?enact\w*|airsoft|gameplay|arma ?3|war ?thunder|call of duty|battlefield ?\d|hell let loose|"
                        r"enlisted|leopard ?2|abrams|bundeswehr|ukrain\w*|fpv|gopro|bodycam|modern|nowadays|military exercise|"
                        r"live[- ]fire|nato|20[12]\d)\b", re.I)


def wrong_era(query, e):
    """a past-era search's hit that says it is modern (MODERN_HIT in its title) - never for a search that is not about the past"""
    return bool(PAST_Q.search(query or "")) and bool(MODERN_HIT.search(str(e.get("title") or "")))


def made_by_ai(e):
    """a search hit / an entry whose title, channel or uploader says it was made by AI"""
    return bool(AI_MADE.search(" ".join(str(e.get(k) or "") for k in ("title", "channel", "uploader", "author"))))


def yt_candidates(query, min_dur, limit=8, cc=True, entries=None, max_dur=3600):
    """cc=False (plan "any_license": true) searches all of YouTube; reviews/walkthroughs are then allowed because
    for a niche subject they are the only footage (talking heads are still rejected frame by frame).
    entries = the hits of this search already made (on another lane, _Ahead): filtered here, no new search.
    max_dur = the longest video kept (only the window is downloaded; commentary: an official 80-min comic recap)."""
    if entries is None:
        entries = _yt_search(query, limit, cc)
    bad = ("vlog", "reaction", "tiktok", "tutorial", "how to", "explained", "review", "episode", "interview",
           "podcast", "conference", "forum", "unboxing", "tips", "q&a", "live", "lesson", "course", "documentary", "talk", "pakistan", "restores", "restoration", "infoku", "how it works", "making")
    good = ("footage", "b-roll", "broll", "drone", "timelapse", "time-lapse", "4k", "cinematic", "aerial", "stock")
    if not cc:
        bad = ("reaction", "tiktok", "podcast", "shorts", "#shorts", "live")
    # "live" as a word / a stream / a live channel only ("Oliver", "Liverpool", "alive", "delivers", "live-action" / "Live Action"
    # trailers were dropped; "LiveNOW from FOX", "Live24" still are); every other word still as a part of a word ("Reactions")
    hit = lambda b, t: (re.search(r"\blive(now|\d+)?\b(?![- ]action)|live-?stream", t) if b == "live" and not cc else b in t)
    vlog = re.compile(r"\b(ep|e|part|day|week)\.?\s?#?\d+\b|\|\s*ep\b|\bs\d+\s?e\d+\b", re.I)   # numbered vlog episodes: people + burned-in captions
    # a Short's hit (its url is /shorts/<id>) is vertical: downloaded only to be refused as 480x854 (test 4: 4 tries spent that way)
    rank = {id(e): k for k, e in enumerate(entries)}         # (its place in the search's own order)
    out = [e for e in entries
           if e.get("id") and min_dur + 6 <= (e.get("duration") or 0) <= max_dur and "/shorts/" not in (e.get("url") or "")
           and not any(hit(b, (e.get("title") or "").lower()) for b in bad) and not (cc and vlog.search(e.get("title") or ""))
           and not made_by_ai(e) and not branded(e) and not wrong_era(query, e) and not (cc and DOCU_CH.search(str(e.get("channel") or e.get("uploader") or "")))]
    # the good words sort inside the search's first SEARCH_FIRST hits, then inside the rest (footage round 3, gap 16: ranks 9-16 come
    # after every old one). A tuple on purpose: a "try last" element (gap 10's broadcaster list, Rona's call) goes in front of it
    out.sort(key=lambda e: (rank[id(e)] >= SEARCH_FIRST, -sum(g in (e.get("title") or "").lower() for g in good)))
    return out


# ---------------------------------------------------------------- fast path: one lookup per video + only the window is downloaded
# (members on slow CPU-only PCs spent hours in the slow path: 8-16 s sleeps before every download, stalled downloads that
# never timed out, retries after YouTube's bot check). Idea from a member's Speed Pack, written fresh here.
# 2026-10-25: YouTube slows down every request for a stream that has no end to its byte range (one open request: 430-500 KiB/s
# at home, 3-19 KiB/s through a member's proxies). The window now comes as small byte ranges (studio.ytrange): the DASH mp4
# fragments that cover it, <= 8 MB per request (measured 2,000-8,500 KiB/s), then ffmpeg cuts it on this PC. A stream that is
# not a DASH mp4 is read by ffmpeg in 10 MB requests (a recent FFmpeg that has -request_size; an older one reads it the old way).
_LOOK = {}                   # (video id, proxy) -> yt-dlp info with a direct video-only stream URL (None = failed, don't retry);
                             # per proxy: a stream URL only plays from the IP (download lane) that looked it up
_NOHD = {}                   # video id -> why it has no usable 720-1080p stream (_doomed: yt-dlp's own answer) - the VIDEO's, not
                             # the IP's (tests 8-10: 347 such videos, not one downloaded on another lane): never looked up again this
                             # run on any lane, and never a try spent on it (test 10 spent 301 of its tries on such repeats)
_BOT = {"n": 0}              # bot checks in a row: after BOT_LIMIT YouTube is skipped for this run (other sources take over);
                             # "slow": (why, when) the home internet was throttled (_home_slow)
BOT_LIMIT = 6
SPARE_BOT_LIMIT = 1          # several lanes: a lane without the home login stops at its first bot check (its shot goes to another)
_BOT_N = {}                  # several lanes: lane id -> bot checks in a row on that lane (one run-wide count on one lane: _BOT["n"])
_STATE_LOCK = threading.Lock()   # _BOT_N / _SLOW / _SAFARI_LANES / _LOOK / _SEARCH_T / _CHAN / _AGAIN / _NOCHANNEL (a leaf lock: nothing slow inside)
_SLOW = {}                   # proxy ('' = home) -> pieces in a row that came too slowly (ytrange.TooSlow)
SLOW_LIMIT = 3               # that many in a row = YouTube throttles this IP: its lane is set aside / YouTube skipped for a while
HOME_SLOW_S = 600            # ...the home internet: YouTube skipped this long, then tried again (a proxy lane: netproxy, 10 min too)
CUT_TIMEOUT = 90             # seconds for ffmpeg reading a window from the stream URL (download + cut); see STOPPED_S
STOPPED_S = 8                # ...at that limit the stream counts as stopped (TooSlow) only when no new frame came for this long
LOCAL_CUT_MAX = 900          # seconds: the longest the cut of a window ALREADY ON THIS PC may take (only a hung ffmpeg gets there)
X264_QUICK = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast"]   # every cut without a card encoder (2026-11-09): enc's own
                                                                     # quality target (crf 18), only the quicker preset (2x+ on the CPU)
_CPU_SLOW = []               # set once a local cut ran past its budget: said once (the processor, not the internet)
_CUTS = threading.BoundedSemaphore(max(1, (os.cpu_count() or 1) // 6))   # several lanes: at most this many cuts on this PC at once
                                                                         # (12 threads: 2 - more only fight over the same CPU)
# DASH mp4 (avc1) first: it comes as byte ranges; 30 fps first (half the bytes and the CPU of 60 fps b-roll); then as before
_FAST_FMT = ("bv*[ext=mp4][vcodec^=avc1][height>=720][height<=1080][fps<=30]/bv*[ext=mp4][vcodec^=avc1][height>=720][height<=1080]/"
             "bv*[height>=720][height<=1080][vcodec!*=av01]/bv*[height>=720][height<=1080]")
_PIECE = threading.local()   # .last = {"how", "mb", "secs", "kibs"} of this thread's last piece (the [fetch] lines say it),
                             # .tm = {"lookup", "download", "check", "cut": seconds} of this thread's current try (the piece line)
_PRE = threading.local()     # set by _do_shot around one try (footage, never commentary): .need = the shot's seconds -> the byte-range
                             # window is checked RAW for cuts / a talking head before its re-encode (.lic = any licence allowed);
                             # _range_cut hands back .at = the clean start it cut the clip at (s past `start`; 0 / None = at start);
                             # .two = the shot's two-take gate (_two_ctx; None = none): a cut window with two clean takes is kept
_SEEN_T = threading.local()  # .bad = the SURE cut / black-flash times (s into the window or clip it scanned) the last cut check of
                             # this thread found (_sure_bad: clean_offset / clean_start / _precheck) - the reject memory keeps them
                             # per video (Claims.seen); a thread-local, so the selftests' 3-argument clean_offset stub still fits;
                             # .allbad = clean_offset's EVERY bad time (its clip's cut pattern; None = no scan - a stub)


class LocalCutError(RuntimeError):
    """the cut of a window already downloaded failed on this PC (CPU time, never the network): no TooSlow, no second download"""


class Refused(RuntimeError):
    """the downloaded window, checked BEFORE its re-encode with the clip checks' own rules, has a cut / dissolve / black flash
    wherever the shot could start (.kind "cut") or a talking head (.kind "face", .at = the clean start it was seen from): the
    caller tries another moment exactly as for those checks. The piece itself came fine - never throttling, never the slower way
    (that would download the same window again), never a bot check. .cuts (a cut, _cut_pattern) = how the window is cut: the
    caller leaves a montage at once and tries the take right after a single cut (None = not measured: another moment)."""

    def __init__(self, kind, at=0.0, cuts=None):
        super().__init__(f"{kind} seen in the window before its re-encode")
        self.kind, self.at, self.cuts = kind, at, cuts


class YouTubeBlocked(RuntimeError):
    pass


class BotCheck(RuntimeError):
    """YouTube answered this video with its bot check: the caller tries another video - never the slow path's extract_info on
    the same video (one more bot check, nothing else)"""


# ---------------------------------------------------------------- YouTube held HD back (the durable YouTube fix, unit 2 - 2026-11-23)
# 'Requested format is not available' is two different answers: YouTube WITHHELD the HD streams from this player (at most 2 video
# formats, all 360p or below - the probe's made-for-kids upload on an old yt-dlp, a throttled IP's burst) or the upload IS low-res
# (3+ formats, all below 720p - a correct answer, never a failure). _lookup reads which from the same answer (no request). An
# isolated HELD BACK verdict stays the video's (_NOHD, as before: 347 such videos never downloaded on another lane); HELD_LIMIT in a
# row on one lane are the IP's (the yacht run: lane 1 had runs of 5 to 91 inside 20:15-21:45, never more than 3 outside it; lanes
# 2 and 3 never more than 2) - their videos leave _NOHD and the lane is set aside (_held)
class HeldBack(RuntimeError):
    """YouTube withheld a video's HD streams from this player (B1). Never the slower way into it (B2). .burst: this verdict tipped
    its lane over (B4); .cached: the lane's own verdict on this video from such a burst (no request was made)"""
    burst = False
    cached = False


class HeldPause(YouTubeBlocked):
    """the home internet's HD pause after a burst (B4) - a shot's stand-in says why"""
    skip_why = "YouTube held back HD on this connection"


HELD_LIMIT = 5               # HELD BACK verdicts in a row on one lane = the IP's answer, not the videos'
HELD_PAUSE_S = 600           # ...the home internet then rests this long, doubling while it repeats (at most HELD_PAUSE_MAX_S); a
HELD_PAUSE_MAX_S = 2400      # proxy lane / the home internet as a lane is set aside the way a throttled one is (netproxy.mark_slow)
HELD_WAIT_MAX_S = 1800       # the home internet is the only lane: the run WAITS the pause out, at most this long per run
NOCK_MAX = 3                 # (B3) no-cookie retries per lane per run
FMT_SKIP = "YouTube held back HD on this connection"     # a stand-in's yt_skipped (--retry-skipped fetches it again)
OLD_SKIP = "this PC's yt-dlp/Node is too old for this video"
CUT_SKIP = "its YouTube search did not run to its end"   # THE OPEN LIBRARY's stand-in after a search YouTube itself cut short (every
#                                                          search empty, a failed search / download - _lib_after): --retry-skipped
_HELD = {}                   # lane ('' = home) -> the video ids of its HELD BACK verdicts in a row (an HD answer empties it)
_HELD_N = {}                 # lane -> its bursts this run (the home pause doubles)
_HELD_LANE = {}              # (video id, lane) -> until: a burst's videos keep their verdict on THEIR lane only, till its pause ends
_HELDV = set()               # (round 2, B5) the videos whose isolated HELD BACK verdict is the video's own (_NOHD): an old yt-dlp's mark
_HELD_W = {"s": 0.0}         # seconds this run waited for the home internet's pause (HELD_WAIT_MAX_S)
_HELD_WAIT = threading.Lock()   # (one lookup waits; the others wait behind it)
_NOCK = {}                   # lane -> no-cookie retries this run ("off": a bot check on one switched them off for the lane)
_YTF = {}                    # (C2) this run's counters -> fetch_run.json "yt_fmt" (yt_fmt())
_WARN = threading.local()    # (C1) .l = yt-dlp's warnings during this thread's current lookup try (B3 reads the solver crash)


def _ytf_reset():
    with _STATE_LOCK:
        _HELD.clear(); _HELD_N.clear(); _HELD_LANE.clear(); _NOCK.clear(); _HELDV.clear()
        _YTF.clear()
        _YTF.update(held=0, lowres=0, nock_ok=0, nock_bad=0, bursts=[], solver=0, nojs=0)
        _HELD_W["s"] = 0.0
    _BOT.pop("fmt", None)


_ytf_reset()


def _ladder(raw, e):
    """(B1) 'Requested format is not available' read against the formats YouTube offered in the same answer -> HeldBack (at most 2
    video formats, all 360p or below), a low-res RuntimeError (3 or more, all below 720p: the upload's own - _doomed, never counted),
    or e itself (anything else: as before)"""
    fm = [f for f in ((raw or {}).get("formats") or []) if isinstance(f, dict) and f.get("vcodec") != "none"
          and isinstance(f.get("height"), (int, float)) and f.get("format_note") != "storyboard"]
    n, top = len(fm), int(max((f["height"] for f in fm), default=0))
    if n <= 2 and top <= 360:
        return HeldBack(f"{str(e)[:120]} (YouTube offered {n} video format{'' if n == 1 else 's'}, max {top}p)")
    if top < 720:
        with _STATE_LOCK:
            _YTF["lowres"] = _YTF.get("lowres", 0) + 1
        return RuntimeError(f"{str(e)[:120]} (a low-res upload: {n} video formats, max {top}p)")
    return e


def _extract(y, url):
    """(B1) extract_info(process=False) + process_ie_result: the same requests as before (rushes.py looks so too), and the raw
    answer's format list for _ladder -> (info, raw). (round 2: every stand-in in the selftests takes process= too - no fallback)"""
    raw = y.extract_info(url, download=False, process=False)
    pie = getattr(y, "process_ie_result", None)
    if pie is None or not isinstance(raw, dict) or raw.get("url"):
        return raw, raw
    try:
        return pie(raw, download=False), raw
    except Exception as e:                                # noqa: BLE001 - read against the raw answer, then raised
        if "requested format is not available" in str(e).lower():
            raise _ladder(raw, e) from None
        raise


def _lane_name(lane):
    return "your own internet" if not lane else (netproxy._tag().strip(" :") or "the download proxy")


def _lane_alone():
    """(round 2, M3) no other lane of this run works now (each other one down or set aside): setting this one aside would leave the
    run no lane at all (the home internet as lane 1 next to dead proxy lanes) - it waits its pause out instead"""
    def out(ln):                                          # (round 3: down / set aside, or retired by the run for bot checks)
        if netproxy._ldown(ln):
            return True
        lim = BOT_LIMIT if _LM.get("login") and ln.get("id") == _LM.get("login") else SPARE_BOT_LIMIT
        with _STATE_LOCK:
            return _BOT_N.get(ln.get("id"), 0) >= lim
    try:
        me, p = netproxy._cur(), netproxy.proxy()
        others = [ln for ln in netproxy.lanes() if (ln.get("id") != me.get("id") if me else (ln.get("proxy") or "") != (p or ""))]
        return not any(not out(ln) for ln in others)
    except Exception:                                     # noqa: BLE001 - unreadable: as before (set aside, the run swaps)
        return False


def _held(vid, e):
    """(B4) one more HELD BACK verdict on this lane; at HELD_LIMIT in a row the answers are the IP's: the streak's videos leave
    _NOHD and _LOOK (another lane asks them; this lane keeps their verdict until its pause ends), the lane is set aside - a proxy
    lane / the home internet as a lane: netproxy.mark_slow (the run swaps to a free lane); the home internet alone: _BOT["fmt"]
    (_held_pause: the run waits) - said once -> True when this verdict tipped it"""
    lane = netproxy.proxy()
    now = time.time()
    with _STATE_LOCK:
        _YTF["held"] = _YTF.get("held", 0) + 1
        st = _HELD.setdefault(lane, [])
        if vid not in st:
            st.append(vid)
        if len(st) < HELD_LIMIT:
            return False
        vids, _HELD[lane] = list(st), []
        n = _HELD_N[lane] = _HELD_N.get(lane, 0) + 1
        pause = min(HELD_PAUSE_S * 2 ** (n - 1), HELD_PAUSE_MAX_S)
        for v in vids:
            _NOHD.pop(v, None)
            _HELDV.discard(v)
            _LOOK.pop((v, lane), None)
            _HELD_LANE[(v, lane)] = now + pause
        _YTF.setdefault("bursts", []).append({"lane": _lane_name(lane), "from": time.strftime("%H:%M", time.localtime(now)),
                                              "to": time.strftime("%H:%M", time.localtime(now + pause)), "n": len(vids)})
    why = (f"YouTube held back HD on {_lane_name(lane)} for {len(vids)} videos in a row - that is this connection's answer, not the "
           f"videos'")
    if not _lane_alone() and netproxy.mark_slow(why):
        netproxy.say(f"[fetch] {netproxy._tag()}{why}: this lane is set aside for 10 min - the shots meanwhile go through another "
                     f"lane (their stand-ins, if any: `--retry-skipped` later)")
    else:                                                 # (round 2, M3: the home internet alone, or the LAST lane alive - never set
        _BOT["fmt"] = (f"{why} - YouTube rests here for {pause // 60} min", now + pause, lane)   #  aside: the run would have none)
        try:
            many = len(netproxy.lanes()) > 1
        except Exception:                                 # noqa: BLE001
            many = False
        netproxy.say(f"[fetch] {netproxy._tag()}{why}: YouTube rests here for {pause // 60} min, then the run asks again (it waits - "
                     f"nothing is stuck; " + ("no other lane works now" if many else "a download proxy avoids it") + ")")
    return True


def _held_ok():
    """an HD answer on this lane: its HELD BACK streak starts again"""
    lane = netproxy.proxy()
    with _STATE_LOCK:
        if _HELD.get(lane):
            _HELD[lane] = []


def _held_pause():
    """(B4) '' or why YouTube is not asked on the home internet now (a burst's pause). It is the run's only lane, so the lookup
    WAITS the pause out (fetch_run.json "fmt_wait": app.status check says it is not stuck) - at most HELD_WAIT_MAX_S a run; past that
    the shots go on without YouTube (their stand-ins: yt_skipped, `--retry-skipped`)"""
    h = _BOT.get("fmt")
    if not h or (h[2] if len(h) > 2 else "") != netproxy.proxy():
        return ""                                         # (round 2, M3: only the paused lane's own lookups - the home internet, or
    with _HELD_WAIT:                                      #  the run's last lane alive)
        h = _BOT.get("fmt")
        if not h:
            return ""
        why, until = h[0], h[1]
        name = _lane_name(h[2] if len(h) > 2 else "")
        now = time.time()
        left = (HELD_WAIT_MAX_S - _HELD_W["s"]) if _RUNS.get("n") else 0   # (round 2: only a footage run waits - another tool's
        if now < until and left > 0:                                       #  lookup goes on at once, without YouTube)
            wait = min(until - now, left)
            _NOW["fmt_wait"] = {"lane": name, "since": time.strftime("%H:%M", time.localtime(now)),
                                "until": time.strftime("%H:%M", time.localtime(now + wait))}
            netproxy.say(f"[fetch] waiting {max(1, round(wait / 60))} min for YouTube to give HD again on {name} (not stuck)")
            t0 = time.time()
            while time.time() - t0 < wait:
                time.sleep(min(5.0, max(0.05, wait - (time.time() - t0))))
            _HELD_W["s"] += time.time() - t0
            _NOW.pop("fmt_wait", None)
            now = time.time()
        if now >= until:
            _BOT.pop("fmt", None)
            netproxy.say(f"[fetch] asking YouTube for HD again on {name}")
            return ""
        return why


def _nock_due(e, low):
    """(B3) a try WITH the lane's own login failed in a way the signed-out try may not meet: HELD BACK, 'This video is not
    available', or YouTube's new player crashed the puzzle solver (its warning, C1) - asked once without the login (at most NOCK_MAX
    a lane a run; a bot check on one switches them off for the lane)"""
    lane = netproxy.proxy()
    if _NOCK.get(lane) == "off" or (_NOCK.get(lane) or 0) >= NOCK_MAX:
        return False
    crash = any(_SOLVER_RX.search(w) for w in (getattr(_WARN, "l", None) or []))
    if not (isinstance(e, HeldBack) or "this video is not available" in low or crash):
        return False
    with _STATE_LOCK:
        _NOCK[lane] = (_NOCK.get(lane) or 0) + 1
    return True


_SOLVER_RX = re.compile(r"typeerror|is not a function|error running node process", re.I)
_NOJS_RX = re.compile(r"no supported javascript runtime", re.I)


def _old_mark(ytskip, vid=None):
    """(B5, round 2: wherever a video's HELD BACK verdict lands - its own lookup at the download, the run's earlier verdict (_NOHD:
    vid given, only a held-back one), a long film's storyboard look) an old yt-dlp / Node gets made-for-kids uploads in 360p or not
    at all: the shot's stand-in says so (--retry-skipped after the update)"""
    if vid is not None and vid not in _HELDV:
        return
    try:
        from studio import ytdeps as _YD
        if _YD.why_old() and OLD_SKIP not in ytskip:
            ytskip.append(OLD_SKIP)
    except Exception:                                     # noqa: BLE001 - bookkeeping never stops a fetch
        pass


def yt_fmt():
    """(C2) this run's YouTube format story for fetch_run.json "yt_fmt": held back / low-res verdicts, no-cookie retries, bursts
    (lane, from, to), the solver crashes / missing JS runtime said, and the yt-dlp / Node versions"""
    with _STATE_LOCK:
        d = {k: (list(v) if isinstance(v, list) else v) for k, v in _YTF.items()}
    try:
        from studio import ytdeps
        old = ytdeps.why_old()
        d.update(ytdeps._OLD.get("versions") or {})
        if old:
            d["old"] = old
    except Exception:                                     # noqa: BLE001 - bookkeeping never stops a fetch
        pass
    return d


def yt_line(slug, d=None):
    """(C2) the run's ONE line when YouTube downloads failed on this PC for a reason it can fix -> '[fetch] YouTube downloads failed
    on this PC: <why> - <the one fix>' | '' (the top cause: an old yt-dlp / Node, a burst, the solver crash)"""
    d = d if d is not None else yt_fmt()
    again = f"python -m studio.fetch {slug} --retry-skipped --detach"
    try:
        from studio import ytdeps
        node_fix = ytdeps.NODE_FIX
    except Exception:                                     # noqa: BLE001
        node_fix = "update Node.js to 22 or newer"
    old = str(d.get("old") or "")
    if old and "yt-dlp" in old and (d.get("held") or 0):
        return (f"[fetch] YouTube downloads failed on this PC: {old} - YouTube gives it 360p or nothing for some videos - python -m "
                f"studio.ytdeps ensure, then {again}")
    if old and "Node" in old and ((d.get("held") or 0) or (d.get("nojs") or 0)):
        return f"[fetch] YouTube downloads failed on this PC: {old} - {node_fix}, then {again}"
    bu = d.get("bursts") or []
    if bu:
        span = f"{bu[0].get('from')}-{bu[-1].get('to')}"
        return (f"[fetch] YouTube downloads failed on this PC: YouTube held back HD on {bu[0].get('lane')} {span} (not the videos) - "
                f"{again}; if it keeps happening, the proxies-youtube skill: a new IP (a download proxy, or restart the router)")
    if d.get("solver"):
        return ("[fetch] YouTube downloads failed on this PC: YouTube's new player crashed yt-dlp's puzzle solver (nothing is broken "
                "here) - python -m studio.ytdeps ensure takes the fixed yt-dlp when there is one; downloads went on signed out")
    return ""


def _botcheck(msg):
    low = str(msg).lower()
    return "not a bot" in low or ("sign in" in low and "bot" in low)


def _bot_n():
    """bot checks in a row: the run's (one lane), else this thread's lane's (several lanes)"""
    if not _LM["on"]:
        return _BOT["n"]
    with _STATE_LOCK:
        return _BOT_N.get(_lid(), 0)


def _bot_limit():
    """BOT_LIMIT; several lanes: BOT_LIMIT on the home-login lane, SPARE_BOT_LIMIT on the others"""
    return BOT_LIMIT if not _LM["on"] or (_LM["login"] and _lid() == _LM["login"]) else SPARE_BOT_LIMIT


def _bot_reset():
    if not _LM["on"]:
        _BOT["n"] = 0
        return
    with _STATE_LOCK:
        _BOT_N[_lid()] = 0


def _bot_seen():
    """one more bot check in a row; at BOT_LIMIT YouTube is skipped for the rest of the run (said once) - until the lane's own
    YouTube login is refreshed (its file's hash is kept: _yt_off). Several lanes: counted for this lane only - at its limit that
    lane stops (its worker says so), the others go on"""
    if _LM["on"]:
        with _STATE_LOCK:
            _BOT_N[_lid()] = _BOT_N.get(_lid(), 0) + 1
        return
    _BOT["n"] += 1
    if _BOT["n"] == BOT_LIMIT:
        ck = (netproxy._cur() or {}).get("cookies") or ""
        # the DEAD file's hash while its mark holds (its calls ran without it): a fresh login dropped on the box before this stop
        # still differs and brings YouTube back (_yt_off) - never the fresh file recorded as the one that failed
        _BOT["hash"] = (_DEAD_H.get(f"lane:{_lid()}") or netproxy.login_hash(ck)) if ck else ""
        netproxy.say("[fetch] YouTube keeps asking for a bot check: skipping YouTube for the rest of this run"
                     + (" - unless this proxy's own YouTube login is refreshed (it looks stale: drop a fresh one on its box under "
                        "Download proxies; the run takes it back by itself)" if ck else ""))


def _ago(path):
    try:
        return netproxy.ago(os.path.getmtime(path))
    except OSError:
        return "?"


def _bot_stop_why():
    """why this lane stops at its bot-check limit, in plain words: a lane with its OWN YouTube login says its saved login looks stale
    (and how to refresh it - the lane joins this run again by itself once a fresh one lands on its box); a lane that came back with a
    fresh login and is bot-checked again: the spare account or the IP is flagged; a bare lane / the home lane: the words of before"""
    ln = netproxy._cur() or {}
    ck = ln.get("cookies") or ""
    if not (_LM["on"] and ln.get("proxy") and ck):
        return f"YouTube asked its IP for a bot check {_bot_n()} time(s) in a row"
    box = netproxy.line_of(ln["n"]) or ln["n"]
    if _REFRESHED.get(ln["id"]) and _REFRESHED.get(ln["id"]) == netproxy.login_hash(ck):
        why = ("Proxy {box}: YouTube asked for its robot check even with a fresh login - the spare account or this proxy's IP is "
               "flagged: give it another spare account, or ask your provider for another IP").format(box=box)
        netproxy.login_note(ln["id"], "blocked", "flagged: a robot check even with a fresh login", path=ck)
        return why
    key = f"lane:{ln['id']}"
    # its login marked dead (its calls ran without it): the verdict goes to THAT file - a fresh one dropped on the box since was never
    # used and must not read 'blocked' on its box / the bell / preflight (nor keep a fetch started in 20 min from taking the lane)
    netproxy.login_note(ln["id"], "blocked", "YouTube asked for its robot check even with its login", path=ck,
                        h=_DEAD_H.get(key) if key in _LOGIN_BAD else None)
    return (f"Proxy {box}'s saved YouTube login looks stale - YouTube asked for its robot check even with this proxy's own YouTube "
            f"login (added {_ago(ck)} ago; YouTube renews the login of an open YouTube tab, and the copy you exported stops "
            f"working). Refresh it: {netproxy.safe_export(ln['n'])}. The lane joins this run again by itself within a minute of the "
            f"new login")


class _YtLog:
    """yt-dlp's logger for fetch: silent like quiet/no_warnings, except the two warnings that explain slow or missing downloads -
    YouTube's player puzzle ("n challenge") not solved on this PC, or formats skipped for a missing PO token - said ONCE per run"""
    said = set()

    def debug(self, m):
        pass

    info = debug

    def error(self, m):
        pass                                               # the exception that follows carries it

    def warning(self, m):
        low = str(m).lower()
        w = getattr(_WARN, "l", None)                          # (C1: this lookup's warnings - B3 reads a solver crash from them)
        if w is not None:
            w.append(low[:300])
        if netproxy.DEAD_CK.search(low):                       # the login it was given is dead: said, left out from now on
            with contextlib.suppress(Exception):
                _dead_login()
            return
        key = ("solver" if _SOLVER_RX.search(low) else         # (2026-11-23, C1: YouTube's new player crashed the solver - not Node,
               "nojs" if _NOJS_RX.search(low) else             #  GitHub or antivirus; Node below 22: no runtime at all, silent before)
               "n" if "challenge" in low and any(x in low for x in ("fail", "unable", "could not", "error")) else
               "pot" if "po token" in low else "")
        if key == "n" and any(_SOLVER_RX.search(x) for x in (w or [])):   # (round 3: this lookup's own warnings only)
            key = ""                                       # (round 2, C1: yt-dlp's generic 'n challenge' warning after a solver crash
        #                                                    is the same event - never the Node / GitHub / antivirus hint next to it)
        if key in ("solver", "nojs"):
            with _STATE_LOCK:
                _YTF[key] = _YTF.get(key, 0) + 1
        if key and key not in _YtLog.said:
            _YtLog.said.add(key)
            if key == "solver":
                netproxy.say("[fetch] YouTube's new player crashed yt-dlp's puzzle solver - nothing is broken on this PC; python -m "
                             "studio.ytdeps ensure takes the fixed yt-dlp when there is one; downloads go on signed out")
            elif key == "nojs":
                try:
                    from studio import ytdeps
                    fix = ytdeps.NODE_FIX
                except Exception:                              # noqa: BLE001
                    fix = "update Node.js to 22 or newer"
                netproxy.say(f"[fetch] yt-dlp found no JavaScript runtime it can use - YouTube's HD needs Node.js 22 or newer: {fix}")
            else:
                netproxy.say("[fetch] YouTube's player puzzle could not be solved on this PC - downloads may come slowly or only in "
                             "low quality. Usual causes: Node.js missing (run the setup again), no internet to GitHub, or antivirus "
                             "HTTPS scanning (Avast / AVG Web Shield, Kaspersky, ESET, Bitdefender)" if key == "n" else
                             "[fetch] YouTube held back some formats of this video for this player (a 'PO token') - the other "
                             "players and formats are used; nothing to do unless every clip fails")


def _lookup(vid):
    nohd = _NOHD.get(vid)
    if nohd:                                                # (any lane found it: the same answer here, no request)
        raise RuntimeError(f"lookup failed earlier: {nohd}")
    until = _HELD_LANE.get((vid, netproxy.proxy()))
    if until and time.time() < until:                       # (B4: a burst's video on ITS lane - no request till the pause ends)
        e = HeldBack(f"Requested format is not available - {FMT_SKIP} earlier this run")
        e.cached = True
        raise e
    if _bot_n() >= _bot_limit():
        raise YouTubeBlocked("YouTube keeps asking for a bot check: skipping YouTube for the rest of this run" if not _LM["on"] else
                             f"YouTube asked this lane's IP for a bot check {_bot_n()} time(s) in a row")
    slow = _home_slow()
    if slow:
        raise YouTubeBlocked(slow)
    held = _held_pause()                                    # (B4: the home internet's HD pause - waited out, else skipped)
    if held:
        raise HeldPause(held)
    key = (vid, netproxy.proxy())
    if key in _LOOK:
        if _LOOK[key] == "bot":
            raise BotCheck("YouTube asked for a bot check on this video earlier")
        if _LOOK[key] is None or isinstance(_LOOK[key], str):     # its reason kept: _doomed judges THAT, never a passing timeout
            raise RuntimeError("lookup failed earlier" + (f": {_LOOK[key]}" if _LOOK[key] else ""))
        return _LOOK[key]
    import yt_dlp
    base = {k: v for k, v in _yt_base().items() if k not in ("sleep_interval", "max_sleep_interval")}   # no download sleeps: nothing is downloaded here
    # (no per-request sleep either: the 'sleep_requests' = 1.0 set here before was a key yt-dlp never reads - see _yt_base)
    last = None
    plain = {k: v for k, v in base.items() if k not in ("cookiefile", "cookiesfrombrowser")}
    # no cookies first (logged-in sessions are often capped at 360p), cookies only when YouTube asks for the bot check - except
    # on a lane with its OWN YouTube login (a spare account made through that proxy): its IP is flagged, every new video would
    # cost a bot check without it, so the login goes first there
    login = "cookiefile" in base or "cookiesfrombrowser" in base     # (no login here - a proxy lane without its own: ONE try,
    order = ((base, plain) if netproxy.lane_cookies() and "cookiefile" in base else    # never the same request twice into a check)
             (plain, base) if login else (plain,))
    last_e, retry, first = None, False, None
    for opts in order:
        _WARN.l = []
        try:
            with yt_dlp.YoutubeDL({**opts, "format": _FAST_FMT, "noplaylist": True}) as y:
                info, _raw = _extract(y, f"https://www.youtube.com/watch?v={vid}")   # (B1: HeldBack / a low-res upload told apart)
            if info.get("url"):
                with _STATE_LOCK:
                    _LOOK[key] = info
                    if retry:
                        _YTF["nock_ok"] = _YTF.get("nock_ok", 0) + 1
                _bot_reset()
                _held_ok()
                return info
            last, last_e = "no direct HD stream", None
            break
        except Exception as e:
            if opts is not plain and _login_failed(e):     # the login SOURCE broke (Chrome's locked cookie DB ...), not the video:
                _login_bad(opts, e)                         # the try without it keeps its own answer (the bot check it met) -
                continue                                    # or comes next (a lane with its own login tries that first)
            last, last_e = str(e), e
            if retry:                                       # (B3: the signed-out retry of the login's failure)
                with _STATE_LOCK:
                    _YTF["nock_bad"] = _YTF.get("nock_bad", 0) + 1
                if _botcheck(last):                         # a bot check on it: never counted toward the lane's limit, and no
                    with _STATE_LOCK:                       # more such retries on this lane this run
                        _NOCK[netproxy.proxy()] = "off"
                    last, last_e = first
                break
            if opts is order[0] and opts is not plain and plain in order and _nock_due(e, last.lower()):
                retry, first = True, (last, last_e)        # (B3: the lane's own login went first and failed in a way signed out
                continue                                    #  may not: P7 vs P8 - signed out 1080p, signed in 'not available')
            if "bot" not in last.lower() and "sign in" not in last.lower():
                break                                       # removed / private / no HD: cookies will not help
            if opts is order[-1] and _botcheck(last):       # (an age gate is not a bot check)
                _bot_seen()
        finally:
            _WARN.l = None
    if last and _botcheck(last):                            # the slow path would only ask again into the same check
        with _STATE_LOCK:
            _LOOK[key] = "bot"
        raise BotCheck(last[:150])
    with _STATE_LOCK:
        _LOOK[key] = (last or "lookup failed")[:150]       # the reason, for the next moment of this video (_doomed)
        if last and _doomed(last, vid):
            _NOHD[vid] = last[:150]                        # (every lane: no HD stream is the video's, not this IP's)
            if isinstance(last_e, HeldBack):
                _HELDV.add(vid)                            # (round 2, B5: a held-back verdict - the old yt-dlp's mark wherever it lands)
    if isinstance(last_e, HeldBack):                        # (B4: counted on its lane - HELD_LIMIT in a row = the IP's, not the video's)
        e = HeldBack(last[:150])
        e.burst = _held(vid, e)
        raise e
    raise RuntimeError((last or "lookup failed")[:150])


# 2026-11-15 (bug mwgsmu8p): a member's commentary video lost ALL its official footage - yt-dlp's search answer (yt-dlp 2026.10.26
# with that PC's YouTube login; probably its newer results format) carried no channel and no uploader name, so the commentary gate
# refused even Rockstar Games' own uploads as "channel 'None' is not an official one" (68 of 172 shots became cards). Such a hit now
# gets its channel from the video's own lookup before the gate judges it (_lookup: kept in _LOOK - a download of the video makes that
# same lookup anyway). A channel found so is kept for the rest of the run by its channel id (one lookup per channel), and one search
# looks up at most CHANNEL_LOOKUPS new videos (each one is a YouTube request)
CHANNEL_LOOKUPS = 6
NOCHANNEL_WHY = "no channel name in YouTube's answer"
NOMARK_WHY = "no verified mark in YouTube's answer"
_CHAN = {}                   # channel id -> the channel / uploader / ids / verified mark one of its videos' lookups gave this run
_NOCHANNEL = {"said": False, "memo": False}   # the run's note on a search answer without channel names (_nochannel_note): once
#                                               for a search made this run, once for hits remembered from an earlier search
# 2026-11-15 (the review of that fix): a lookup that failed for a reason that can pass - a timeout, HTTP 429 / 5xx, YouTube's "try
# again later", a reset or refused connection, the proxy's own hiccup (yt-dlp's "Unable to download ..." is always the network) -
# is asked again by a later search (_settle_channels: kept as failed, it refused an official trailer for the whole run while a
# download would still go the slower way). _RATE: YouTube said "too many requests" - the search's other lookups wait for the next
# search, as after a bot check (never a burst of requests into the same answer). 2026-12-07 (bug mxcc6o42): yt-dlp's "Unsupported url
# scheme" = no handler could make a TLS context (a key-log path that stopped opening, set aside at the next look - studio/tlsenv.py):
# it passes too
_RATE = r"(?<![\w-])429(?![\w-])|too many requests|try again later|rate[- ]?limit"
_PASSING = re.compile(_RATE + r"|unable to download|timed? ?out|(?<![\w-])5\d\d(?![\w-])|connection|proxy|tunnel|socks|"
                      r"getaddrinfo|name resolution|unreachable|temporar|incomplete ?read|eof occurred|errno|winerror|"
                      r"unsupported url scheme", re.I)
_RATE = re.compile(_RATE, re.I)
AGAIN_S = 60                 # such a lookup is asked again by the next search, then AGAIN_S after its 2nd failure, 3x, 7x... (at most
AGAIN_MAX_S = 1800           # AGAIN_MAX_S apart): one video that keeps timing out never costs every search its 15-30 s
_AGAIN = {}                  # (video id, proxy) -> (its lookups that failed so this run, when it may be asked again)


def _passing(why, vid=""):
    """a lookup's failure kept in _LOOK (its reason) that a later try may well not meet (_PASSING) - never a bot check ('bot'), never
    the video's own answer: removed / private / members-only / age-gated / no HD stream (_doomed, netproxy's dead-video words)"""
    s = str(why or "").replace(vid, "") if vid else str(why or "")
    if FMT_SKIP.lower() in s.lower():                       # (B4: a burst's verdict is the connection's - it passes)
        return True
    return s != "bot" and bool(_PASSING.search(s)) and not _doomed(s) and not netproxy._DEAD.search(s)


def _no_mark(c):
    """a named search hit whose official-channel verdict hangs on YouTube's verified mark ("Sony Pictures India": verified = the
    studio's own channel) and whose answer carried no mark at all - yt-dlp's newer results format never reads it (the older one
    always says True / None). 2026-11-15 review: such a hit was refused as "not an official one" without a look"""
    ch = c.get("channel") or c.get("uploader")
    return bool(ch) and "channel_is_verified" not in c and CM.official_channel(ch, True) and not CM.official_channel(ch)


def _settle_channels(hits, cap=None, wait=None):
    """the hits that came with neither a channel nor an uploader name get them (and channel_id / uploader_id / channel_is_verified),
    and a named hit with no verified mark that decides its verdict (_no_mark) gets the mark: from this run's channel memory (a
    channel id looked up before: no request), else from the video's own lookup - in the order given (the most promising first), at
    most `cap` (CHANNEL_LOOKUPS) new lookups. A bot check or "too many requests" met NOW, or YouTube skipped, ends the new lookups
    (a bot check kept from an earlier search is only that hit's own failure); a lookup that failed earlier for a reason that can
    pass (_passing) is a new lookup again. wait() runs before each lookup sent to YouTube: the shot's one-job-per-IP wait
    (_Rt.before_dl, as before its downloads - 2026-11-15 review: these lookups went out while another job rode the lane's IP).
    -> ({video id: why it is still not settled}, the lookups sent to YouTube, {"bot" / "blocked" / "again": why} - the reasons
    that are YouTube's "not now", never its answer: a bot check (met now or kept), YouTube skipped on this IP, a failure that can
    pass or a lookup not made. 2026-11-15 review: the caller marks the shot for them as the try marks its own (a final card before)"""
    cap = CHANNEL_LOOKUPS if cap is None else cap
    left, n, stop, stop_k, later = {}, 0, "", "", {}
    for c in hits:
        ch = c.get("channel") or c.get("uploader")
        if ch and not _no_mark(c):
            continue
        vid, cid = c.get("id"), c.get("channel_id")
        with _STATE_LOCK:
            got = _CHAN.get(cid) if cid else None
        if got is None:
            key = (vid, netproxy.proxy())
            with _STATE_LOCK:
                old, (fails, t_ok) = _LOOK.get(key), _AGAIN.get(key, (0, 0.0))
                again = (isinstance(old, str) and vid not in _NOHD and _passing(old, vid)   # (2026-11-15: a timeout / 429 earlier,
                         and time.time() >= t_ok)                                          # its wait over: AGAIN_S)
                new = again or (key not in _LOOK and vid not in _NOHD)    # (looked up before: its kept answer, no request)
            if new and (stop or n >= cap):
                left[vid] = "not looked up: " + (stop or f"{cap} lookups per search")
                later.setdefault(stop_k if stop else "again", left[vid])   # (2026-11-15 review: never judged - the shot is marked)
                continue
            if new and wait:
                wait()                                      # (2026-11-15 review: a job riding this IP goes first - one job per IP)
            if again:
                with _STATE_LOCK:
                    _LOOK.pop(key, None)                    # (asked again now: _lookup keeps its new answer)
            try:
                info = _lookup(vid)
            except Exception as e:                          # noqa: BLE001 - its own reason (the gate refuses the hit with it)
                if isinstance(e, YouTubeBlocked):           # (no request made: YouTube is skipped here - none after it either)
                    stop, stop_k = netproxy.explain(e, 80), "blocked"
                elif new:                                   # (a request made now - 2026-11-15: a KEPT bot check / failure is that
                    n += 1                                  # hit's own and stops nothing)
                    if isinstance(e, BotCheck):
                        stop, stop_k = "YouTube asked for a bot check at another lookup of this search", "bot"
                    elif _RATE.search(str(e).replace(vid or "", "")):
                        stop, stop_k = "YouTube answered another lookup of this search with 'too many requests'", "again"
                    if not isinstance(e, BotCheck) and _passing(e, vid):
                        with _STATE_LOCK:                   # (asked again: by the next search, then 1, 3, 7... x AGAIN_S later)
                            _AGAIN[key] = (fails + 1, time.time() + min(AGAIN_MAX_S, AGAIN_S * (2 ** min(fails, 10) - 1)))
                left[vid] = "its lookup failed: " + netproxy.explain(e, 80)
                kind = ("blocked" if isinstance(e, YouTubeBlocked) else "bot" if isinstance(e, BotCheck) else
                        "again" if _passing(e, vid) else "")   # (2026-11-15 review: never the video's own answer: removed, no HD...)
                if kind:
                    later.setdefault(kind, netproxy.explain(e, 150))
                continue
            n += new
            got = {k: info.get(k) for k in ("channel", "uploader", "channel_id", "uploader_id") if info.get(k) is not None}
            got["channel_is_verified"] = info.get("channel_is_verified")   # (None: looked up, not verified)
            if not (ch or got.get("channel") or got.get("uploader")):
                left[vid] = "its lookup named no channel either"
                continue
            if got.get("channel_id") or cid:
                with _STATE_LOCK:
                    _CHAN.setdefault(got.get("channel_id") or cid, got)
        c.update({k: v for k, v in got.items() if c.get(k) is None})   # (a hit's own name stays: only what it lacks)
    return left, n, later


def _login_words(own_login=None):
    """this lane's YouTube login for its next call, in plain words - as _yt_base(own_login) decides it, nothing copied or asked
    (own_login=False: a search run ahead on another lane - its own login only, never the home one)"""
    if netproxy.lane_cookies():
        return ("no YouTube login (this download lane's own failed this run)" if f"lane:{_lid()}" in _LOGIN_BAD else
                "YouTube login: this download lane's own")
    if own_login is False:
        return "no YouTube login (a search run ahead on another lane never carries the home login)"
    if not _login_here():
        return "no YouTube login (the home login stays on the home lane)"
    if os.path.exists(COOKIES_TXT) or os.path.exists("cookies.txt"):
        return "no YouTube login (cookies.txt failed this run)" if "file" in _LOGIN_BAD else "YouTube login: cookies.txt"
    if COOKIES_BROWSER:
        return (f"no YouTube login ({COOKIES_BROWSER.title()}'s failed this run)" if "browser" in _LOGIN_BAD else
                f"YouTube login: {COOKIES_BROWSER.title()}'s")
    return "no YouTube login"


def _nochannel_note(com, came=None):
    """said once per run: a search answer whose hits came without channel names - with the yt-dlp version and the login of the
    search that answered (what a member's log needs to tell why). com = a commentary video (its official-channel check looks the
    channels up). came = who searched the hits when this lane did not just search them itself: "memo" = remembered from an earlier
    search (its yt-dlp and login not known: said once, and a search made this run is still said after it), else _Ahead.came's
    words (another lane searched them ahead, with ITS login). 2026-11-15 review: the note named this lane's login for both"""
    with _STATE_LOCK:
        if _NOCHANNEL["said"] or (came == "memo" and _NOCHANNEL["memo"]):
            return
        _NOCHANNEL["memo" if came == "memo" else "said"] = True
    try:
        import yt_dlp.version as YV
        v = YV.__version__
    except Exception:                                       # noqa: BLE001 - a note never stops a shot
        v = "?"
    how = (f"remembered from an earlier search - the yt-dlp and the YouTube login that searched it are not known; yt-dlp {v} now"
           if came == "memo" else f"yt-dlp {v}, {came or _login_words()}")
    netproxy.say(f"[fetch] YouTube's search answer came without channel names ({how}) - "
                 + (f"each such hit's channel is looked up before the official-channel check (one lookup per channel this run, "
                    f"at most {CHANNEL_LOOKUPS} new ones per search)" if com else
                    "the channel rules (a re-upload, an archive seller's preview, the review's channel bans) cannot judge its hits"))


def _piece(how, nbytes, secs):
    _PIECE.last = {"how": how, "mb": nbytes / 2 ** 20, "secs": secs, "kibs": nbytes / 1024 / max(secs, 1e-3)}


def last_piece():
    """{"how", "mb", "secs", "kibs"} of this thread's last downloaded piece ({} = none yet)"""
    return getattr(_PIECE, "last", None) or {}


def _took(k, secs):
    """add `secs` to this try's step k (lookup / download / check / cut) - only while _do_shot measures a try (took_reset)"""
    tm = getattr(_PIECE, "tm", None)
    if tm is not None:
        tm[k] = tm.get(k, 0.0) + max(0.0, secs)


def took_reset():
    _PIECE.tm = {}


def took():
    """' - seconds: lookup 2.1, download 1.4, check before the cut 0.6, cut 5.8' for this try's piece line ('' = nothing measured):
    where a try's time goes (the CPU re-encode was never in the piece's seconds)"""
    tm = getattr(_PIECE, "tm", None) or {}
    names = (("lookup", "lookup"), ("download", "download"), ("check", "check before the cut"), ("cut", "cut"))
    parts = [f"{n} {tm[k]:.1f}" for k, n in names if k in tm]
    return " - seconds: " + ", ".join(parts) if parts else ""


def cut_budget(dur, fps=30, height=1080):
    """seconds a CPU-only PC may need to re-encode `dur` s of video: measured on 11 s of 1080p30 with libx264 'fast' 17 s on 12
    threads, ~37 s on 4, ~119 s on 1 (2026-10-26); a 1080p60 stream (YouTube's only HD avc1 of a 60 fps upload) has twice the
    frames, a busy PC (a render beside it) needs more -> 60 s + 0.25 s per 1080p frame, at least CUT_TIMEOUT"""
    frames = max(1.0, dur) * max(1.0, min(float(fps or 30), 120.0))
    px = max(0.25, (float(height or 1080) / 1080.0) ** 2)
    return int(min(LOCAL_CUT_MAX, max(CUT_TIMEOUT, 60 + 0.25 * frames * px)))


def _local_cut(src, dest, off, dur, fps=30, height=1080):
    """the exact cut of a window already on this PC (CPU time only - never a sign of throttling): its own frame-scaled budget;
    past it this PC counts as slow for the run and the cut runs again with a quicker x264 preset (no second download, no
    TooSlow). LocalCutError only when even that takes LOCAL_CUT_MAX."""
    with _CUTS:
        _local_cut_(src, dest, off, dur, fps, height)


def _clip_v():
    """the encoder of a fetched clip: the graphics card's encoder when this PC has one (NVIDIA NVENC, AMD AMF, Intel Quick Sync -
    studio.enc picks it), else x264 veryfast at enc's own quality target (crf 18). enc's 'fast' preset took 14.4 s for a 9.5 s
    1080p window on a 4-thread CPU, veryfast about half (measured 2026-11-09) - the re-encode was 35-55 % of a shot's CPU time on
    members' PCs without an NVIDIA card. Never a lower quality to be faster (the picture checks judge these clips: at crf 20 a
    slide deck's 'slide' score already moved)."""
    from studio import enc as ENC
    return ENC.v() if ENC.hw() else list(X264_QUICK)


def _local_cut_(src, dest, off, dur, fps=30, height=1080):
    from studio import enc as ENC
    base = ["ffmpeg", "-y", "-v", "error", "-ss", f"{off:.6f}", "-t", f"{dur:.2f}", "-i", src, "-an"]
    tail = ["-pix_fmt", "yuv420p", "-movflags", "+faststart", dest]
    budget = cut_budget(dur, fps, height)
    if not ENC.hw():                        # the CPU: the quick preset from the start - never killed at the budget and encoded
        t0 = time.monotonic()               # again (that only threw the work away): it runs to LOCAL_CUT_MAX, and a cut past the
        try:                                # budget is said once (the processor, not the internet)
            res = ENC.run(base + _clip_v() + tail, capture_output=True, timeout=LOCAL_CUT_MAX)
        except subprocess.TimeoutExpired as e:
            raise LocalCutError(f"this PC took over {LOCAL_CUT_MAX // 60} min to cut one clip - close other heavy jobs (a render, a "
                                "voice job) and run the fetch again") from e
        took = getattr(res, "took", None)   # (a selftest's slow-PC fake says how long its encode took)
        took = took if isinstance(took, (int, float)) else time.monotonic() - t0
        if took > budget and not _CPU_SLOW:
            _CPU_SLOW.append(budget)
            netproxy.say(f"[fetch]    this PC needed over {budget} s to cut one {dur:.0f} s clip (a busy or slow processor - not the "
                         "internet): every clip is still cut, it only takes longer - close other heavy jobs to go faster")
        return
    if not _CPU_SLOW:
        try:                                # a card job past the budget = the card stuck: enc.run switches it off and cuts the
            ENC.run(base + _clip_v() + tail, capture_output=True, timeout=budget)   # clip on the CPU (only that can time out here)
            return
        except subprocess.TimeoutExpired:
            _CPU_SLOW.append(budget)
            netproxy.say(f"[fetch]    this PC needed over {budget} s to cut one {dur:.0f} s clip (a busy or slow processor - not the "
                         "internet): cutting it again with no time limit, and the next clips too; the downloaded piece is kept")
    quick = _clip_v()
    try:
        ENC.run(base + quick + tail, capture_output=True, timeout=LOCAL_CUT_MAX)
    except subprocess.TimeoutExpired as e:
        raise LocalCutError(f"this PC took over {LOCAL_CUT_MAX // 60} min to cut one clip - close other heavy jobs (a render, a voice "
                            "job) and run the fetch again") from e


def _watch(cmd, limit, env=None):
    """ffmpeg reading a stream URL, with its output watched (-progress): -> (returncode, stderr bytes, timed out?, seconds since
    the last new frame, frames). At the time limit a stream that still sends (frames keep coming - a slow CPU, or a slow but
    flowing stream) is told apart from one that stopped. The card's encoder (NVENC / AMF / Quick Sync) failing -> once more on
    libx264, like enc.run (the card tested again once that worked) - only when ffmpeg's errors name that encoder: a refused or
    stalled stream never does, and is never asked twice (ytrange.refused's rule). A cut killed at the limit without one frame (a
    stopped stream, or a stuck card encoder - 2026-11-11 review): the card is tested again; failing = libx264 with a new limit,
    passing = the stream's verdict (TooSlow), as before."""
    from studio import enc as ENC
    t_end, failed = time.time() + limit, None
    while True:
        p = subprocess.Popen(cmd[:1] + ["-nostats", "-progress", "pipe:1"] + cmd[1:], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             env=env)
        st = {"f": 0, "t": time.time()}
        err = []

        def rd():
            for ln in p.stdout:
                if ln.startswith(b"frame="):
                    try:
                        f = int(ln[6:].strip() or 0)
                    except ValueError:
                        continue
                    if f > st["f"]:
                        st["f"], st["t"] = f, time.time()

        threads = [threading.Thread(target=rd, daemon=True), threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)]
        for th in threads:
            th.start()
        timed = False
        try:
            p.wait(timeout=max(1.0, t_end - time.time()))
        except subprocess.TimeoutExpired:
            timed = True
            p.kill()
            p.wait()
        for th in threads:
            th.join(5)
        out = (p.returncode, err[0] if err else b"", timed, time.time() - st["t"], st["f"])
        name = ENC.held(cmd)[0]
        if failed and p.returncode == 0:
            ENC._failed(failed)                                 # the CPU redo worked: the card itself gone? (like enc.run)
        if name and timed and not st["f"]:                      # not one frame: a stopped stream, or the card's encoder stuck -
            ENC._failed(name)                                   # its test tells (already off: no test)
            if not ENC.on(name):
                cmd, t_end = ENC.cpu_cmd(cmd), time.time() + limit
                continue
        if timed or p.returncode == 0 or not ENC.named(name, out[1]) or time.time() >= t_end:
            return out
        failed, cmd = name, ENC.cpu_cmd(cmd)                    # the card's encoder busy / gone: the CPU encoder


def _range_cut(info, dest, start, dur, tell=None):
    """the window as byte ranges of the DASH mp4 stream (studio.ytrange) + one ffmpeg cut on this PC -> True; False = this stream
    can't be read that way (not a fragmented mp4): the caller lets ffmpeg read it"""
    import yt_dlp
    from studio import ytrange as R
    if not (R.on() and R.fragmented(info)):
        return False
    tmp = dest + ".win.mp4"
    meter = R.Meter(tell=tell)
    try:
        try:
            # the same lane (IP) as the lookup: netproxy.apply inside this thread's lane; no cookies needed for a stream URL
            with yt_dlp.YoutubeDL(netproxy.apply({"quiet": True, "no_warnings": True, "socket_timeout": R.STALL_S})) as y:
                got = R.window(y, info, start, dur, tmp, meter)
        except R.TooSlow:
            raise
        except Exception as e:                  # stuck again after a retry (no data for 15 s / a broken connection): this IP,
            if R.stalled(e) and not R.refused(e):   # not the stream's format - ffmpeg and the slow path would only wait again
                raise R.TooSlow(f"the stream stalled (no data for {R.STALL_S} s, asked again; {meter.got / 2 ** 20:.1f} MB in "
                                f"{meter.secs:.0f} s)", meter.kibs()) from e
            raise
        if got is None:
            return False
        t0, t1, nbytes = got
        _piece("byte ranges", nbytes, meter.secs)
        _took("download", meter.secs)
        # the offset in whole microseconds, rounded DOWN: ffmpeg compares in microseconds, and 3 decimals put the seek up to 0.5 ms
        # past a frame that sits exactly on `start` (a 24 fps fragment starts at 117.958333 s): that frame was dropped
        off = math.floor(max(0.0, start - t0) * 1e6 + 1e-3) / 1e6
        need = getattr(_PRE, "need", None)
        at = None
        if need:                                # footage: the cut / face checks on the raw window first (Refused = no re-encode)
            t = time.time()
            try:
                at = _precheck(tmp, info, off, dur, need, t1 - t0)
            finally:
                _took("check", time.time() - t)
        elif getattr(_PRE, "edge", None):       # commentary: the trailer's own cut rule on the raw window first (Refused = no
            t = time.time()                     # re-encode; else the window is cut and checked exactly as before)
            try:
                _precheck_edge(tmp, off, dur, *_PRE.edge, t1 - t0)
            finally:
                _took("check", time.time() - t)
        fps, hgt = info.get("fps") or 30, info.get("height") or 1080
        t = time.time()
        if at is not None and at > 0.05:        # clean only further in: cut ONCE there, the shot's length (was: cut, then a 2nd
            _PRE.at = at                        # re-encode in trim() to step around the cut - the same frames, one encode less)
            _local_cut(tmp, dest, math.floor((off + at) * 1e6 + 1e-3) / 1e6, need, fps, hgt)
        else:
            _local_cut(tmp, dest, off, dur, fps, hgt)   # CPU only: its own budget
        _took("cut", time.time() - t)
    finally:
        _rm(tmp)                                # (the raw window: retried while another program holds it - never raised)
    return True


def _not_hd(vid, info):
    """the footage shot loop only (_PRE set by _do_shot - a Clipping Farm / Facecam cutaway keeps its own rules): a stream that is
    not landscape 720p+ -> its reason, remembered for the run (_NOHD: no try, no lane looks it up again). The clip check refuses
    it after the cut anyway (h < 700 or w / h < 1.5) - 10 % of the tries of two real runs were these, most the same videos again
    (2026-11-09). None: it may be downloaded."""
    if getattr(_PRE, "need", None) is None and getattr(_PRE, "edge", None) is None:
        return None
    w_, h_ = (info or {}).get("width") or 0, (info or {}).get("height") or 0
    if not (w_ and h_ and (h_ < 700 or w_ / h_ < 1.5)):
        return None
    why = f"not a landscape 720p+ video ({w_}x{h_})"
    with _STATE_LOCK:
        _NOHD[vid] = why
    return why


_REUP_WHY = ("a re-upload", "watermarked stock-site preview")   # how _reupload's reasons start (the 2nd: a stock site's item page
#                                                                 in the description - gate.STOCK_LINK, 2026-11-15)


def _reupload(vid, info):
    """the footage shot loop only (as _not_hd): the description the lookup ALREADY fetched says the uploader does not own the video
    (gate.reupload_desc_reason: "I do not own", "Copyright Disclaimer Under Section 107", "all rights belong to ...", "credit: BBC
    ...") -> its reason, remembered for the run (_NOHD: no try, no lane looks it up again); None = it may be downloaded. No new
    request, read here at the call site, never inside _lookup (footage round 3, gap 13: the CC label is the uploader's word, unchecked
    in all-licence mode - 8 of the top 10 CC hits for "great white shark breaching" were broadcaster / news re-uploads)."""
    if getattr(_PRE, "need", None) is None:                  # (a cutaway / a commentary video's work footage: their own rules)
        return None
    from studio import gate as G
    i = info or {}
    why = G.reupload_desc_reason(i.get("description"), i.get("channel") or i.get("uploader"))
    if why:
        with _STATE_LOCK:
            _NOHD[vid] = why
    return why


def _fast_cut(vid, dest, start, dur, tell=None):
    """only [start, start+dur] of the HD stream (video only - the edit never uses clip sound): byte ranges of the DASH mp4, else
    ffmpeg reads the window from the stream URL (in 10 MB requests when this ffmpeg can)."""
    from studio import enc as ENC, ytrange as R
    t = time.time()
    info = _lookup(vid)
    _took("lookup", time.time() - t)
    why = _not_hd(vid, info) or _reupload(vid, info)        # (gap 13: before any byte - its description says a re-upload)
    if why:
        raise RuntimeError(why)
    try:
        if _range_cut(info, dest, start, dur, tell) and os.path.exists(dest) and os.path.getsize(dest) > 5000:
            return info
    except (R.TooSlow, YouTubeBlocked, LocalCutError, Refused):   # (this PC's cut / the raw window's verdict: the window is
        raise                                                     # never downloaded again)
    except Exception as e:
        if R.refused(e):
            raise RuntimeError(f"YouTube refused the stream: {netproxy.scrub(e)[:100]}")
        netproxy.say(f"[fetch]    byte-range download failed ({netproxy.explain(e, 90)}) - ffmpeg reads the window instead")
    _PRE.at = None                                          # (ffmpeg cuts the whole window from `start`: the clip checks as always)
    if os.path.exists(dest):
        _rm(dest)                                           # (held by another program past LOCK_WAIT_S: ffmpeg -y writes over it -
    hdr = info.get("http_headers") or {}                    #  a reader that shares writing lets it; else the cut fails: the next
    #                                                         try writes the shot's next free name, _do_shot's _shot_file)
    R.wait_available(info)                                  # ffmpeg reads the stream URL itself: 403 before its available_at
    cmd = ["ffmpeg", "-y", "-v", "error", "-rw_timeout", str(R.STALL_S * 1000000)]
    if hdr.get("User-Agent"):
        cmd += ["-user_agent", hdr["User-Agent"]]
    cmd += [*R.ffmpeg_args(), "-ss", f"{start:.2f}", "-t", f"{dur:.2f}", "-i", info["url"], "-an", *ENC.v(), "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", dest]
    t = time.time()
    rc, err, timed, quiet, frames = _watch(cmd, CUT_TIMEOUT, env=netproxy.ffmpeg_env())   # same IP as the lookup
    if timed:                                               # killed at the limit (any OS)
        if os.path.exists(dest):
            _rm(dest)
        if not frames or quiet >= STOPPED_S:
            # the stream stopped sending: this IP - the slow path would download the SAME window again, unchunked - never that
            raise R.TooSlow(f"the stream stopped (no new frame for {quiet:.0f} s, {frames} frames in {CUT_TIMEOUT} s)", 0.0)
        # frames kept coming: this PC encoding slowly, or a slow stream that still sends - not throttling proof: the slower way
        raise RuntimeError(f"the cut was still running after {CUT_TIMEOUT} s ({frames} frames, the stream still sending)")
    ok = rc == 0
    err = err.decode("utf-8", "replace") if isinstance(err, bytes) else str(err)
    if re.search(r"I/O error|timed out|Connection reset|partial file", err) and not R.refused(Exception(err)):
        if os.path.exists(dest):                            # -rw_timeout: the stream went silent for 15 s (ffmpeg may even
            _rm(dest)                                       # exit 0 with a short file) - this IP, never the slow path on it
        raise R.TooSlow(f"the stream stalled (no data for {R.STALL_S} s)", 0.0)
    if ok and os.path.exists(dest) and os.path.getsize(dest) > 5000:
        _piece("ffmpeg" + (" in 10 MB requests" if R.ffmpeg_args() else ""), os.path.getsize(dest), time.time() - t)
        return info
    if os.path.exists(dest):
        _rm(dest)
    raise RuntimeError("fast cut failed")


_SAFARI_LANES = set()  # proxies ('' = no proxy) whose IP gets HTTP 403 on every stream but the Safari one, this run
FALLBACK_MAX_S = 600    # the 403 fallback downloads the WHOLE video: only for videos up to 10 min (a 40-min one took 35 min / 750 MB)
# the lookup's own "no HD here" answers (_lookup: yt-dlp's format pick, an info without a stream URL - also when the same video
# failed so earlier this run: its cached reason is in the message; a timeout / 429 / reset earlier keeps the slower way). The slower way asks YouTube the same question with the same player and a format list that differs only above 1080p /
# in old 720p muxed files YouTube no longer serves - it always failed on these (job.log 2026-10-31: every one said "Requested format
# is not available" a second time), so it is skipped. An HTTP 403 is never one of these: that case keeps the slower way.
_DOOMED = ("requested format is not available", "no direct hd stream",  # "lookup failed earlier: <reason>" carries its reason
           "confirm your age", "age-restricted", "inappropriate for some users", "not a landscape 720p+ video",
           "watermarked stock-site preview",   # (_reupload: a stock site's item page in its description - 2026-11-15 review:
           #                                     it went the slower way - a window downloaded, a try spent, the shot 'partly')
           "a re-upload (")   # (_reupload: its description, footage round 3 gap 13) - an age gate (2026-11-09: Rockstar's 27-min
# "GTA VI: An Extended Look" came up on about half of a GTA 6 video's lines - each time a spent try, a 'partly' card and the same
# video searched again on every later run). The lookup already asked with the login when there is one; still gated = no try, no lane
# looks it up again this run.


def _doomed(e, vid=""):
    """True: the fast way failed in the lookup because the video has no usable HD stream - the slower way would fail the same.
    Never for an HTTP 403 (ffmpeg's 3436169992): the slower way exists for that (other player clients, the Safari stream)."""
    s = str(e).replace(vid, "") if vid else str(e)           # (a video id can contain "403")
    return any(w in s.lower() for w in _DOOMED) and "3436169992" not in s and "403" not in s


def yt_download(vid, dest, start, dur, total=0, tell=None):
    """Only [start, start+dur] of the video. Some videos answer the partial download with HTTP 403 (ffmpeg 3436169992); for
    short videos the other YouTube player clients are tried (they download the whole 720p file, then it is cut), long ones are
    skipped - never a whole 40-min video for a 7-s shot. tell(meter): live progress of a byte-range download (studio.ytrange).
    ytrange.TooSlow: YouTube sends this IP the piece too slowly - the caller tries another video (never the same window again).
    LocalCutError: this PC could not cut the downloaded window even with the quicker preset - never counted as throttling."""
    from studio import enc as ENC, ytrange as R
    try:
        return _fast_cut(vid, dest, start, dur, tell)        # fast path first; anything it can't cut goes the old way
    except (YouTubeBlocked, R.TooSlow, BotCheck, LocalCutError, Refused, HeldBack):   # (a bot check / HD held back: the slow path's
        raise                                       # meet it again; this PC's own cut / the raw window's verdict: never the window
                                                    # downloaded again)
    except Exception as e:
        _PRE.at = None                              # (the slower way cuts from `start`: the clip checks as always)
        if _doomed(e, vid):                         # the lookup found no 720-1080p stream: the slower way's own extraction would
            raise                                   # only say so again (one more youtube.com request, ~2-5 s) - the caller moves on
        netproxy.say(f"[fetch]    fast way failed ({netproxy.explain(e, 80)}) - trying the slower way")
    import yt_dlp
    url = f"https://www.youtube.com/watch?v={vid}"
    fin = {}

    def _get(o):
        try:
            with yt_dlp.YoutubeDL(o) as y:
                got = y.extract_info(url, download=True)
        except Exception as e:
            if _botcheck(e):                                 # counted like the lookup's bot checks (BOT_LIMIT)
                _bot_seen()
                raise BotCheck(str(e)[:150]) from e
            raise
        _bot_reset()
        return got
    # video only (the edit never uses clip sound: half the requests); stream copy of the window (no CPU re-encode at yt-dlp's slow
    # "medium" preset: 70-110 s per clip on a 4-thread PC), then ONE exact cut below; ffmpeg asks in 10 MB pieces when it can
    rng = {"download_ranges": yt_dlp.utils.download_range_func(None, [(start, start + dur)]), "force_keyframes_at_cuts": False}
    opts = R.section_opts({
        **_yt_base(), "overwrites": True, "outtmpl": dest, **rng,
        "format": "bv*[height>=720][height<=1080][vcodec^=avc1]/bv*[height>=720][height<=1080][ext=mp4]/"
                  "b[height>=720][height<=1080][ext=mp4]/bv*[height>=720]/b[height>=720]",
        "merge_output_format": "mp4",
        # the download's own time (yt-dlp's "finished" status): the KiB/s line never counts the page lookup and the 8-16 s
        # sleep before it (they made a fast link look throttled)
        "progress_hooks": [lambda d: fin.update(d) if d.get("status") == "finished" else None],
    })
    def _403(e):
        return "3436169992" in str(e) or "403" in str(e)
    lane = netproxy.proxy()
    info = None
    t = time.time()
    if lane not in _SAFARI_LANES:
        try:
            info = _get(opts)
        except BotCheck:
            raise
        except Exception as e:
            if not _403(e) or not (0 < total <= FALLBACK_MAX_S):
                raise
    elif not (0 < total <= FALLBACK_MAX_S):
        raise RuntimeError("this lane's IP gets HTTP 403 on YouTube's normal stream and the video is too long for the whole-file fallback")
    if info is None:
        opts.update(format="bv*[height=720][vcodec^=avc1]/bv*[height=720]/bv*[height>=720][height<=1080]")
        # the other player clients; an IP YouTube 403s on them too (the embedded player) often still gets the Safari stream alone
        for clients in ([] if lane in _SAFARI_LANES else [["mweb", "tv_simply", "web_embedded", "web_safari"]]) + [["web_safari"]]:
            opts["extractor_args"] = {"youtube": {"player_client": clients}}
            try:
                info = _get(opts)
                break
            except Exception as e:
                if isinstance(e, BotCheck) or not _403(e) or clients == ["web_safari"]:
                    raise
                with _STATE_LOCK:
                    _SAFARI_LANES.add(lane)               # this IP: straight to the Safari stream for the rest of the run
                netproxy.say(f"{netproxy._tag()}YouTube answers this IP with HTTP 403 on its normal stream - using the Safari stream")
    if not os.path.exists(dest):
        raise RuntimeError("the slower way downloaded nothing")
    why = _reupload(vid, info)                               # (gap 13: the lookup failed - a timeout, "lookup failed" -, so the
    if why:                                                  # slower way's own info carries the description: the window came
        _rm(dest)                                            # down, the clip is never kept; _do_shot: _doomed, no try, _NOHD)
        raise RuntimeError(why)
    if fin.get("elapsed"):
        _piece("yt-dlp section", os.path.getsize(dest), fin["elapsed"])
    else:                                                    # no "finished" status: said with what the time includes
        _piece("yt-dlp section, incl. lookup + wait", os.path.getsize(dest), time.time() - t)
    w, h, d = _probe(dest)
    # one exact cut: the whole file came down (keep only the window), or a stream-copied window (it starts on the key frame
    # before `start` and plays from `start`): re-cut so no frame from before the window can ever show at the shot's edge
    tmp = dest + ".win.mp4"
    try:
        with _CUTS:
            ENC.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start if d > dur + 5 else 0.0:.2f}", "-i", dest, "-t", f"{dur:.2f}",
                     "-an", *ENC.v(), "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp], capture_output=True)
        try:
            _swap(tmp, dest)
        except PermissionError as e:                         # (the shot's file held by another program past LOCK_WAIT_S: the
            _rm(dest)                                        #  uncut download goes too - this try fails, the shot goes on)
            raise RuntimeError(f"{LOCKED} ({os.path.basename(dest)})") from e
    finally:                                                 # a failed cut never leaves its .win.mp4 behind
        _rm(tmp)
    return info


def _home_slow():
    """'' or why YouTube is skipped on the home internet now: SLOW_LIMIT too-slow pieces in a row there, at most HOME_SLOW_S ago
    (a Steam / Windows update for a few minutes must not cost the rest of the video its real clips); said once when it ends"""
    h = _BOT.get("slow")
    if not h:
        return ""
    why, t = h if isinstance(h, tuple) else (str(h), time.time())
    if time.time() - t < HOME_SLOW_S:
        return why
    _BOT.pop("slow", None)
    netproxy.say(f"[fetch] {HOME_SLOW_S // 60} min passed: trying YouTube again on your own internet")
    return ""


def slow_note(e):
    """a TooSlow piece -> True once SLOW_LIMIT came in a row on this IP: its lane is set aside for 10 min (a run with another free
    lane swaps to it; the only lane: YouTube waits 10 min), said once in plain words. The home internet the same: as a lane next to
    proxies (`direct on`) it is set aside and the run moves to a free proxy lane; with no proxies YouTube is skipped for
    HOME_SLOW_S, then tried again (_home_slow)"""
    lane = netproxy.proxy()
    with _STATE_LOCK:
        _SLOW[lane] = n = _SLOW.get(lane, 0) + 1
        if n >= SLOW_LIMIT:
            _SLOW[lane] = 0
    if n < SLOW_LIMIT:
        return False
    k = getattr(e, "kibs", 0) or 0
    speed = f"only {k:.{0 if k >= 10 else 1}f} KiB/s" if k else "too slowly"
    if lane:
        why = (f"YouTube sends this proxy {speed}, even in small pieces (its IP is throttled) - a residential proxy, another server "
               "of your provider, or your own internet (python -m studio.netproxy direct on) will be faster")
        netproxy.mark_slow(why)
        netproxy.say(f"[fetch] {netproxy._tag()}{why}. The shots meanwhile use another lane, photos or library clips; run "
                     "`python -m studio.fetch <slug> <shot ids>` later for real clips")
    elif netproxy.mark_slow(f"YouTube sends your own internet {speed}, even in small pieces - set aside for 10 min"):
        netproxy.say(f"[fetch] {netproxy._tag()}YouTube sends your own internet {speed}, even in small pieces - it is set aside for "
                     "10 min: the shots meanwhile go through a free proxy lane, else photos or library clips")
    else:
        _BOT["slow"] = (f"YouTube sends this internet connection {speed} - skipping YouTube for {HOME_SLOW_S // 60} min (photos "
                        "and library clips take over meanwhile, then it tries again; a download proxy avoids it)", time.time())
        netproxy.say("[fetch] " + _BOT["slow"][0])
    return True


def slow_ok():
    """a piece came in time: the too-slow count of this IP starts again"""
    with _STATE_LOCK:
        _SLOW[netproxy.proxy()] = 0


WIKI_UA = "Rona/1.0 (https://github.com/xazansth/Rona; video editing tool) python-requests"


# footage round 3, gap 32: what _do_shot adds to an extinct animal's line (plan "nofilm_name") for the photo searches - the line is
# ABOUT its drawings and reconstructions (gate.LOGO_LINE: the logo-name and flat-colour tests excuse them), but _no_logo still runs
# the text-on-a-page test on its pixels: a labelled paleo-art plate / size chart (the member-reported captioned drawing) is refused
NOFILM_PIC = " illustration drawing reconstruction"


def _no_logo(name, line, dest=None):
    """a picture result that is a logo / emblem / icon / flat graphic, not a photo -> the reason, else None (studio.gate: by its
    name - title, page, url - before the download, by its pixels after it: dest, then removed so the next result is tried). A
    member's Deep Dive video "picks images that have logos" (2026-11-07): a Commons search for a company returns its logo. line =
    the shot's own words (a line about a logo, a flag, a crest, a drawing keeps them; an extinct animal's - NOFILM_PIC at its end -
    keeps only the text-on-a-page test, gap 32); None = no check"""
    if line is None:
        return None
    from studio import gate as G
    nf = bool(line) and line.endswith(NOFILM_PIC)
    why = (G.logo_name_reason(name, line) if dest is None else
           G.graphic_reason(dest, line[:-len(NOFILM_PIC)], text_only=True) if nf else G.graphic_reason(dest, line))
    if why and dest is not None:
        _rm(dest)                                        # (held: retried; still held - the shot's end tries again, _stuck_sweep)
    return why


def _pic_out(dest, data=None, im=None):
    """a picture written WHOLE or not at all - 2026-11-22 handoff item 1 (bug mwq3d8sq, an 8-min War Tech video): `review split`
    crashed on cut-off JPEGs the fetch had saved. The downloaded bytes (data) or a picture (im: a JPEG at quality 92, as before) go
    into a temp file beside dest, then one rename (_swap): a run stopped mid-write (the member's stop, a killed lane or redo) never
    leaves a cut-off picture under the shot's name. A write that fails raises, as the plain write did, and leaves no temp file"""
    tmp = f"{dest}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        if im is None:
            with open(tmp, "wb") as fh:
                fh.write(data)
        else:
            im.save(tmp, "JPEG", quality=92)
        _swap(tmp, dest)                                 # (a held dest: retried for LOCK_WAIT_S, then the PermissionError)
    finally:
        if os.path.lexists(tmp):
            _rm(tmp)                                     # (gone after the rename; a failed write leaves none)


# 2026-11-17 (from a member's fix, report 20261117-082526-a6e285): a Commons search is asked again when Commons rate-limits (its
# HTML error page), times out or answers a 429 / 5xx - and a Commons that is DOWN is skipped for a while, as Openverse is (OV_OFF_S),
# instead of costing every photo search its waits (the main PC's review: 50 photo shots = +25 min)
WIKI_TRIES = 3               # a search's tries, WIKI_WAIT_S apart (the member's 10 s, then 20 s) - a 429 / 503's Retry-After
WIKI_WAIT_S = (10, 20)       # instead, at most the longest of them
WIKI_FAILS = 2               # this many failed searches in a row (each with all its tries) -> Commons skipped for WIKI_OFF_S (one
WIKI_OFF_S = 900             # [fetch] line), then asked again - still down: one failed search skips it again; an answer resets it
WIKI_HOLD_S = 60             # 2026-11-17 (the review): a search whose connection never came up holds Commons this long and counts as
#                              a failed search - a blip (a Wi-Fi reconnect, one lost DNS answer) is over by then: never 15 min at once
_WIKI = {"routes": {}, "lock": threading.Lock()}   # (the lanes are threads of one process) 2026-11-17 (the review): route ->
#   {"until", "fails", "said"} - '' = this PC's own internet, every lane's (one breaker for the fetch), else - RONA_WEB_VIA_PROXY - a
#   lane's proxy (_wiki_route); "until" on time.monotonic(): a PC clock set back meanwhile never lengthens the skip


def _wiki_route():
    """2026-11-17 (the review): the way this thread reaches Commons - '' = this PC's own internet (every lane's), or, RONA_WEB_VIA_PROXY
    on, its lane's proxy: netproxy.web_guard sends each lane's call through its own, so whether Commons answers (that proxy dead,
    refusing, a 407, that IP rate-limited) is that lane's own fact - one bad lane never switches Commons off for the others"""
    try:
        return netproxy.proxy() if netproxy.web_only() else ""
    except Exception:                                    # noqa: BLE001 - only the breaker's key depends on it
        return ""


def _wiki_never(e):
    """a failed Commons try that no retry helps -> "down": the connection never came up - the name did not resolve, refused, no
    route, a connect timeout (studio.cloudprov.unreached), or (2026-11-17, the review) RONA_WEB_VIA_PROXY's lane proxy could not be
    used: urllib3 wraps that - refused, no route, unresolved, a connect timeout, its CONNECT refused (a 407, a SOCKS5 relay's 502) -
    in its own ProxyError, worded in this Windows' language, so it is read by its type: the internet itself is down (fetch's
    NetDown waits for it: _wait_net), or Commons is, or that lane's proxy; "unsent": no request went out (RONA_WEB_VIA_PROXY with no
    proxy saved: netproxy.web_guard's ConnectionError wraps no network error); "" = worth another try (an error page, a timeout, a
    dropped connection)"""
    if not isinstance(e, requests.ConnectionError):
        return ""
    try:
        from studio import cloudprov
        from urllib3.exceptions import ProxyError as U3ProxyError
        a0 = e.args[0] if e.args else None
        if cloudprov.unreached(e) or (isinstance(e, requests.exceptions.ProxyError)
                                      and isinstance(getattr(a0, "reason", a0), U3ProxyError)):
            return "down"
    except Exception:                                    # noqa: BLE001 - only the waits depend on it
        pass
    return "" if e.args and isinstance(e.args[0], BaseException) else "unsent"


def _wiki_wait(resp, n):
    """the wait before a failed Commons search's next try (n: the try that failed, from 0): a 429 / 503's Retry-After - seconds or
    an HTTP date - at most WIKI_WAIT_S[-1]; else WIKI_WAIT_S[n]. 2026-11-17 (the review): an HTTP date with no zone (or -0000) is
    GMT, as HTTP dates are - read as this PC's local time, Windows raised OSError out of wiki_image for one before 1970 / after
    3000; a date the PC can't place gets WIKI_WAIT_S[n] too"""
    ra = str((getattr(resp, "headers", None) or {}).get("Retry-After") or "").strip()
    if ra and getattr(resp, "status_code", 0) in (429, 503):
        try:
            import datetime, email.utils
            if re.fullmatch(r"\d+(\.\d+)?", ra):
                s = float(ra)
            else:
                d = email.utils.parsedate_to_datetime(ra)
                s = (d if d.tzinfo is not None else d.replace(tzinfo=datetime.timezone.utc)).timestamp() - time.time()
            return max(0.0, min(s, WIKI_WAIT_S[-1]))
        except (TypeError, ValueError, OverflowError, OSError):
            pass
    return WIKI_WAIT_S[min(n, len(WIKI_WAIT_S) - 1)]


def _wiki_off(why, route="", hold=0):
    """a Commons search failed on that route (_wiki_route) - all its tries, or (hold) its connection never came up: Commons held
    there that long (2026-11-17, the review: no longer 15 min at once) -> WIKI_FAILS in a row skip it there for WIKI_OFF_S, said
    once (Openverse's line; through a lane's proxy: the lane named)"""
    with _WIKI["lock"]:
        st = _WIKI["routes"].setdefault(route, {"until": 0.0, "fails": 0, "said": False})
        if hold and time.monotonic() < st["until"]:      # 2026-11-17 (the final check): held already - this try left before the
            return                                       # hold, in the same blip (several lanes at once): counted once
        st["fails"] += 1
        if st["fails"] < WIKI_FAILS:
            if hold:
                st["until"] = max(st["until"], time.monotonic() + hold)
            return
        st["until"] = time.monotonic() + WIKI_OFF_S
        said, st["said"] = st["said"], True
    if not said:
        tag = ""
        if route:
            with contextlib.suppress(Exception):
                tag = netproxy._tag()                    # "lane 2: " with several lanes
        via = "" if not route else " through this lane's proxy" if tag else " through your download proxy"
        netproxy.say(f"[fetch] {tag}the photo site Wikimedia Commons is not answering{via} ({why}) - skipping it "
                     f"{'on this lane ' if tag else ''}for {WIKI_OFF_S // 60} min (Openverse and the other sources still look)")


def _wiki_on(route=None):
    """Commons answered on that route - or (None) the internet is back (_wait_net): on every route - the count starts again, Commons
    is asked at once, a later switch-off is said again"""
    with _WIKI["lock"]:
        if route is None:
            _WIKI["routes"].clear()
        else:
            _WIKI["routes"].pop(route, None)


def wiki_image(query, dest, subject=None, line="", refuse=None, accept=None, exclude=None):
    """Largest usable Commons image for the query (subject: only one that passes photo_subject_ok on its title +
    description - a namesake is skipped and the next result tried; a list of names: it must name one of them; a logo / emblem /
    icon / SVG drawing - by its name or its pixels - skipped too: _no_logo, line = the shot's words; refuse(title + description)
    -> a reason = skipped too: the shot's place test, member report 2026-11-10 - "File:Baird Texas and Pacific Depot.jpg", "Depot
    in Baird, Texas", was taken for Abilene's railroad). Returns metadata or None. 2026-11-17: an error page / a timeout / a 429 /
    5xx is asked again (WIKI_TRIES, _wiki_wait); Commons down - WIKI_FAILS failed searches in a row - is skipped for WIKI_OFF_S:
    None at once, said once (_wiki_off); one whose connection never came up holds it WIKI_HOLD_S (the review: per route -
    _wiki_route - on the monotonic clock). 2026-12-02 (THE BALANCE's planned photo - _do_shot's judged; None = as before):
    accept(dest, metadata) -> False = the picture is refused (its picture check) and the NEXT result is tried, at most PHOTO_NEXT
    refused a search; exclude = file pages taken already (Claims.photo_snapshot) - skipped before any download"""
    r, why, route = None, "", _wiki_route()                # Commons answers an HTML error page when it rate-limits: wait, retry
    for _try in range(WIKI_TRIES):                         # (member's local edit, kept through the 2026-11-13 update)
        with _WIKI["lock"]:                                # (2026-11-17: Commons down - skipped, no request: _wiki_off)
            if time.monotonic() < _WIKI["routes"].get(route, {}).get("until", 0.0):
                return None
        resp = None
        try:                                               # no answer (3 tries; offline / no proxy for RONA_WEB_VIA_PROXY: at once): no
            resp = requests.get("https://commons.wikimedia.org/w/api.php", params={     # picture here - never a crash of the shot
                "action": "query", "generator": "search", "gsrsearch": query, "gsrnamespace": 6,
                "gsrlimit": 8, "prop": "imageinfo", "iiprop": "url|size|extmetadata",
                "iiurlwidth": 2560, "format": "json"},
                headers={"User-Agent": WIKI_UA}, timeout=30)
            code = getattr(resp, "status_code", 200)
            if code == 429 or (isinstance(code, int) and code >= 500):
                why = f"HTTP {code}"                       # (2026-11-17: a failed try, also with a JSON body)
            else:
                r = resp.json()
                break
        except (requests.RequestException, ValueError) as e:
            why, never = type(e).__name__, _wiki_never(e)
            if never:                                      # (2026-11-17: no retry - no wait in front of fetch's NetDown either;
                if never == "down":                        # the review: Commons held WIKI_HOLD_S on this route, not 15 min)
                    _wiki_off(why, route, hold=WIKI_HOLD_S)
                return None
        if _try == WIKI_TRIES - 1:
            _wiki_off(why, route)
            return None
        wait = _wiki_wait(resp, _try)
        netproxy.say(f"[fetch] Wikimedia search failed ({why}) - retry in {wait:.0f} s")
        time.sleep(wait)
    _wiki_on(route)
    left = PHOTO_NEXT                                       # (accept: the results a refused pick gives way to)
    for page in (r.get("query", {}).get("pages", {}) or {}).values():
        ii = (page.get("imageinfo") or [{}])[0]
        url = ii.get("thumburl") or ii.get("url")
        if not url or not url.lower().split("?")[0].endswith((".jpg", ".jpeg", ".png")):
            continue
        if ii.get("width", 0) < 1600:
            continue
        if exclude and ii.get("descriptionurl") in exclude:
            continue                                        # (a picture another shot shows already: never downloaded again)
        _qw = [w for w in re.split(r"\W+", query.lower()) if len(w) > 2]
        _qn = photo_names(query, line)                      # (Muse autopilot: the thing the search names - photo_names)
        _title = (page.get("title") or "").lower() + " " + str((ii.get("extmetadata", {}).get("ImageDescription") or {}).get("value", "")).lower()
        if _qw and sum(w in _title for w in _qw) < min(2, len(_qw)):
            continue                                        # loose keyword match -> not the subject, skip
        if not names_photo(_qn, re.sub(r"<[^>]+>", " ", _title)):   # (Muse autopilot) the thing the search names: in its
            continue                                                  # title / description, never only its kind ("mountain")
        if subject is not None and not _subject_ok(subject, re.sub(r"<[^>]+>", " ", _title), q=query):
            continue
        if (page.get("title") or "").lower().endswith((".pdf", ".djvu", ".tif", ".tiff")):
            continue
        if refuse is not None and refuse(re.sub(r"<[^>]+>", " ", f"{page.get('title') or ''} " + str(
                (ii.get("extmetadata", {}).get("ImageDescription") or {}).get("value", "")))):
            continue                                        # (another place: the shot's own test)
        if _no_logo(f"{page.get('title') or ''} {url}", line):
            continue                                        # "File:Rio Tinto logo.svg" (drawn as a PNG it passed every test above)
        rr = requests.get(url, headers={"User-Agent": WIKI_UA}, timeout=60)
        if rr.status_code != 200 or not rr.headers.get("content-type", "").startswith("image/"):
            continue                                        # 429 / error page (Wikimedia wants a UA with contact info)
        data = rr.content
        try:
            _pic_out(dest, data)
        except PermissionError:                             # (the shot's picture file held by another program past LOCK_WAIT_S:
            netproxy.say(f"[fetch]    {LOCKED} ({os.path.basename(dest)})")   # the next result would meet it too - the shot
            return None                                     # goes on without a Commons photo)
        if _no_logo("", line, dest):
            continue
        meta = ii.get("extmetadata", {})
        out = {"title": page.get("title"), "url": ii.get("descriptionurl"),
               "license": (meta.get("LicenseShortName") or {}).get("value", ""),
               "author": (meta.get("Artist") or {}).get("value", "")}
        if accept is not None and not accept(dest, out):
            left -= 1                                       # (its picture refused: the next result - a few at most)
            if left <= 0:
                return None
            continue
        return out
    return None


# HyperFrames' own headless Chrome (website screenshots), its folder built from parts as studio.preflight checks it: a Mac
# never expanded the old r"~\.cache\..." (a backslash is a letter of a file name there), so no website screenshot ever worked
# on a Mac and each one quietly became a picture search - a member's GTA 6 article shots got unrelated news photos (2026-11-09)
CHROME = os.path.join(os.path.expanduser("~"), ".cache", "hyperframes", "chrome", "chrome-headless-shell")


def pick_starts(total, dur, taken):
    """Start offsets inside the BODY of a video (skip intro/outro where talking heads and slates live),
    best-first (middle of the video), avoiding passages already used by other shots."""
    long_video = total >= 90
    lo = min(25.0, total * 0.15) if long_video else 3.0
    hi = total - dur - (max(15.0, total * 0.1) if long_video else 2.0)
    if hi < lo:
        return []
    cands = [lo + (hi - lo) * k / 3 for k in range(4)]
    cands.sort(key=lambda s: abs(s - (lo + hi) / 2))
    return [s for s in cands if not any(s < b + 2 and s + dur > a - 2 for a, b in taken)]


_GENERIC = set("stock footage 4k drone b-roll broll no copyright free video hd cinematic aerial shot close up view of the a an in on at and with".split())


def _nwords(name):
    """a name's own words (lower case, without 'and' / 'of')"""
    return [x for x in re.split(r"[^a-z0-9]+", str(name or "").lower()) if x and x not in ("and", "of")]


def title_relevant(query, title, names=None, species=None):
    """The clip's title must share at least one meaningful word with the query (kills 'village drone view' for 'locomotive').
    names = the voice-over's names (subjectpool.name_runs): a query word that is part of a multi-word name the query holds counts
    only when the title has the WHOLE name (subjectpool.has_name, "T&P" for "Texas and Pacific" too). Member report 2026-11-10:
    one shared word of a name let other things through - 'Pacific' of "Texas and Pacific" (Pacific Ocean films, Union Pacific),
    'Earth' of "Snowball Earth". A place name's own core counts as it (subjectpool.place_core: the state of "South Florida",
    "Palm Beach" of "Palm Beach County" - the fix-up review 2026-11-11: the delivered Learjet video's Fort Myers storm and the
    crash film 'in Palm Beach' were refused as half a name).
    species = (head, the line's species, the video's) - subjectpool.line_species, footage round 3, gap 12: the line's lower-case
    species phrase is a whole name too. Its modifier words ('great', 'white', 'whale') are evidence only when the title names one of
    the line's species (with or without the head: "Massive Great White Breach", "White Shark Breach 4K" - never "Great Barrier Reef"
    or "Humpback Whale Breach"); its head word ('shark') only then or when the title names no species at all ("Shark Breach Slow
    Motion": the picture check decides) - "Tiger Shark Attack" shares no word with 'great white shark breaching'. The lenient
    variant of the map (a strict one, the head never alone, dropped every generic 'Shark ...' title)."""
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if len(w) > 2 and w not in _GENERIC]
    if not words:
        return True
    t = (title or "").lower()
    held = [n for n in names or () if len(_nwords(n)) > 1 and set(_nwords(n)) <= set(re.split(r"[^a-z0-9]+", query.lower()))]
    sp = None
    if species and species[0] and species[1]:
        from studio import subjectpool as SP
        head, lsp, vsp = (tuple(species) + ({},))[:3]
        ts = SP.title_species(title, head, {**(vsp or {}), **lsp})
        named = any(SP._sp_match(k, l) for k in ts for l in lsp)
        sp = (head, {SP._one(m) for raw in lsp.values() for m in raw}, named, named or not ts)
    if not held and sp is None:
        return any(w in t or w.rstrip("s") in t for w in words)
    from studio import subjectpool as SP
    for w in words:
        if not (w in t or w.rstrip("s") in t):
            continue
        if sp is not None and ((SP._one(w) in sp[1] and not sp[2]) or (SP._one(w) == sp[0] and not sp[3])):
            continue                                    # half a species name / the head of another species: no evidence
        hs = [n for n in held if w in _nwords(n)]
        if hs and not any(SP.has_name(title, n) or SP.has_core(title, n) for n in hs):
            continue                                    # half a name ("Pacific" of "Texas and Pacific"): no evidence
        return True
    return False


def _off_topic_why(query, title, cx=None, species=None):
    """the rejected.jsonl reason of a hit title_relevant dropped (footage round 3, batch 12) - which of its rules: another species'
    head / half the line's species name, half a whole name the search holds, or no word of the search at all"""
    names = getattr(cx, "multi", None) if cx is not None else None
    try:
        if species and title_relevant(query, title, names, None):
            sp = " / ".join(" ".join(r) + " " + str(species[0]) for r in (species[1] or {}).values())
            return (f"off-topic title: its only word of '{query[:60]}' is the head of another species or half the line's species "
                    f"name (no evidence for the line's {sp[:60]})")
        if names and title_relevant(query, title, None, None):
            return (f"off-topic title: its only word of '{query[:60]}' is half a name the search holds (no evidence for the whole "
                    f"name)")
    except Exception:                                    # noqa: BLE001 - a log line never stops a shot
        pass
    return f"off-topic title: no word of the search '{query[:60]}'"


_FACE = threading.local()    # .c = this thread's OpenCV face finder (detectMultiScale is not safe on one object from two threads)


# (bug, 2026-11-12: a member's tool folder under OneDrive\<Arabic name>: cv2.CascadeClassifier loaded the venv's face model EMPTY
# - OpenCV cannot open a path with non-English letters on Windows - and shot 3's face check crashed with '!empty()'.) cvsafe.cascade
# loads it through a plain-letter copy, or gives None (one warning): _head_at then skips the check. ASCII paths: the same call.
def _face():
    import cv2
    from studio import cvsafe
    c = getattr(_FACE, "c", None)
    if c is None:
        c = _FACE.c = cvsafe.cascade(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    return c


def _profile():
    import cv2
    from studio import cvsafe
    c = getattr(_FACE, "p", None)
    if c is None:
        c = _FACE.p = cvsafe.cascade(cv2.data.haarcascades + "haarcascade_profileface.xml")
    return c


# the face check (2026-11-04, from 24 presenter clips the reviewers refused in tests 11 + 12 and 89 clips they passed): 5 frames,
# frontal AND side faces, a big face (>= HEAD_W of the width) in >= HEAD_MIN of them - a presenter stays in the picture, a person
# passing by does not. 7 of 24 presenters caught (3 frames / frontal / any frame: 6) and 1 of 89 clean clips refused (was 2). Side
# faces in ONE frame, or smaller faces, refused 8-19 % of the clean clips (riders, workers): the face finder cannot tell a person
# in the footage from someone talking to the camera, so the rest stays the reviewers' call.
HEAD_AT = (0.1, 0.3, 0.5, 0.7, 0.9)  # the face check's 5 frames, as parts of the clip's length (= gate.OVERLAY_FR: one decode)
HEAD_VF = "scale=640:-1"     # ...and their size
HEAD_W = 0.09                # a face this wide (of the frame) is a talking head's
HEAD_MIN = 2                 # ...in this many of the frames


def has_talking_head(path):
    """True if a big face (frontal or side) shows in >= HEAD_MIN of the 5 sampled frames (vlogger / presenter / interview)."""
    from studio import gate as G
    d = G.memo_dur(path)                              # (gate.prefetch read it: the same number as ffprobe's, no process)
    if d is None:
        w, h, d = _probe(path)
    return _head_at(path, _head_times(d))


def _head_times(d):
    return [round(max(d * frac, 0.2), 2) for frac in HEAD_AT]


def _head_frames(d):
    """the face check's 5 grabs for gate.prefetch's one decode: the exact -ss text and filter _head_at's own grab uses"""
    return [(f"{t:.6f}", HEAD_VF) for t in _head_times(d)]


def _grab_many(path, times, vf):
    """the frames at `times` (s) of `path` from ONE ffmpeg process -> {t: JPEG bytes}: one input per frame, each with its own
    accurate -ss before -i, exactly as a single grab (`-ss t -i path -frames:v 1 -vf vf`) - the same frames, byte for byte
    (tools/fetch_speed_selftest.py). Five processes cost 3.1-7.2 s per raw window on a 4-thread CPU, one 2.3-2.8 s (2026-11-09).
    {} on any failure: the caller grabs them one by one as before."""
    if len(times) < 2:
        return {}
    import tempfile
    d = tempfile.mkdtemp(prefix="rona_grab_")
    try:
        cmd = ["ffmpeg", "-y", "-v", "error"]
        for t in times:
            cmd += ["-ss", f"{t:.6f}", "-i", path]
        for i in range(len(times)):
            cmd += ["-map", f"{i}:v:0", "-frames:v", "1", "-vf", vf, os.path.join(d, f"{i}.jpg")]
        subprocess.run(cmd, capture_output=True, timeout=120)
        out = {}
        for i, t in enumerate(times):
            f = os.path.join(d, f"{i}.jpg")
            if os.path.exists(f) and os.path.getsize(f) > 0:
                with open(f, "rb") as fh:
                    out[t] = fh.read()
        return out
    except Exception:                                          # noqa: BLE001 - a timeout / no ffmpeg: one by one as before
        return {}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _head_at(path, times, need=None):
    """the face check on the frames at `times` (s) of `path`: True = a big frontal or side face in >= HEAD_MIN of them (all of
    them when fewer frames are asked for). has_talking_head asks for its 5 frames of a clip; the raw-window check (_precheck) for
    the SAME frames of the window before it is re-encoded. need = another count than HEAD_MIN (footage round 3, gap 21: the
    review's redo check of a shot the review refused for a PRESENTER asks for 1 - the fetch's 2-of-5 rule passed that clip once)"""
    import cv2
    import numpy as np
    from studio import cvsafe
    from studio import gate as G
    face, side = _face(), _profile()
    if face is None or side is None:                   # OpenCV's face finder did not load (cvsafe warned once): no face check,
        return False                                   # never the '!empty()' crash (bug, 2026-11-12, see _face)
    tmp = path + ".chk.jpg"
    need, hits, left = min(need or HEAD_MIN, len(times)), 0, len(times)
    got = None
    try:
        for i, t in enumerate(times):
            left -= 1
            b = G.memo_jpg(path, f"{t:.6f}", HEAD_VF)  # the checked clip: its frame from gate.prefetch's one decode
            if b is None:                              # not there (a raw window has no prefetch): this frame and the rest
                if got is None:                        # in ONE ffmpeg process (was one process per frame)
                    got = _grab_many(path, times[i:], HEAD_VF)
                b = got.get(t)
            if b is not None:
                img = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
            else:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.6f}", "-i", path, "-frames:v", "1",
                                "-vf", HEAD_VF, tmp], capture_output=True)
                img = cvsafe.imread(tmp)               # (= cv2.imread; also next to a clip in a non-English folder - bug 2026-11-12)
            if img is not None:
                g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                big = HEAD_W * img.shape[1]
                if (any(fw > big for (_, _, fw, _) in face.detectMultiScale(g, 1.1, 6, minSize=(48, 48)))
                        or any(fw > big for (_, _, fw, _) in side.detectMultiScale(g, 1.1, 6, minSize=(48, 48)))
                        or any(fw > big for (_, _, fw, _) in side.detectMultiScale(cv2.flip(g, 1), 1.1, 6, minSize=(48, 48)))):
                    hits += 1
                    if hits >= need:
                        return True
            if hits + left < need:                     # (cannot reach it any more)
                return False
        return False
    finally:
        if os.path.exists(tmp):
            _rm(tmp)                                   # (a frame another program holds - a scan - never ends the shot)


# footage round 3, batch 9 (gap 26, LOG ONLY - measured 2026-11-12 on the builder PC, research/qa/footage_r3/picture_exp/REPORT.md):
# YuNet's frontal faces at one place (score >= 0.9, >= 6 % of the width, yaw <= 0.25, the same place in >= 3 of 5 frames) OR-ed with
# Haar found no presenter Haar missed (Haar: 14 of 14 film presenters, YuNet alone 7) and refused no clean clip; the lecturer the
# blind judges refused is 3.4-3.8 % of the width - a rule that small fires on a boat's crew and crowd stock -, and a plain swap
# (score >= 0.8, w > 0.09, 2 of 5) refused 2 PLAIN library clips (dropped). So never a refusal: the faces go into the clip's
# sources.json entry / rejected.jsonl row ("face_yn": the rule's verdict - Haar already said no - and each frame's faces) for the
# main PC's 24 presenters + 89 clean clips (bar: <= 1 of 89). ~0.14 s CPU a clip, on the face check's own prefetched frames only
# (never a decode of its own), in the clip check of _do_shot only (not the raw window, a subject film's take, clipper / facecam)
YUNET = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "talkfx", "models", "yunet.onnx")
HEAD_YN = dict(score=0.9, w=0.06, yaw=0.25, dx=0.08, dy=0.14, n=3,   # (g7's rule, the report's "yn_g7")
               log_w=0.03, log_n=3)                                  # (logged: faces >= 3 % of the width, the 3 biggest a frame)


def _yunet(w, h):
    """this thread's YuNet face finder (studio/talkfx/track.py's model, library/talkfx/models/yunet.onnx) for w x h frames, or None
    (no model file, no cv2.FaceDetectorYN, an OpenCV error: nothing is logged)"""
    import cv2
    from studio import cvsafe
    d = getattr(_FACE, "yn", None)
    if d is None:
        if getattr(_FACE, "yn_off", False) or not os.path.exists(YUNET) or not hasattr(cv2, "FaceDetectorYN"):
            _FACE.yn_off = True
            return None
        try:                                            # (cvsafe: a tool folder with non-English letters - the 4b5fe3f rule)
            d = _FACE.yn = cv2.FaceDetectorYN.create(cvsafe.model_path(YUNET), "", (w, h), 0.5, 0.3, 50)
        except cv2.error:
            _FACE.yn_off = True
            return None
    d.setInputSize((w, h))
    return d


def _yn_presenter(frames, p=HEAD_YN):
    """the report's YuNet presenter rule on each frame's faces [[w, cx, cy, score, yaw], ...] (shares of the frame): a frontal face
    (score >= p["score"], >= p["w"] of the width, yaw <= p["yaw"]) with one at the same place (within dx x dy) in >= p["n"] frames
    (itself counted)"""
    cand = [[f for f in fr if f[0] >= p["w"] and f[3] >= p["score"] and f[4] <= p["yaw"]] for fr in frames]
    return any(sum(1 for o in cand if any(abs(g[1] - f[1]) < p["dx"] and abs(g[2] - f[2]) < p["dy"] for g in o)) >= p["n"]
               for fr in cand for f in fr)


def face_log(path):
    """LOG ONLY (gap 26, above): YuNet on the face check's 5 prefetched frames -> {"face_yn": {"hit": _yn_presenter, "f": each
    frame's faces [w, cx, cy, score, yaw]}}, {} when no face >= log_w, a frame is not in the memo or YuNet is missing. Never raises"""
    try:
        import cv2
        import numpy as np
        from studio import gate as G
        d = G.memo_dur(path)
        if d is None:
            return {}
        out = []
        for t in _head_times(d):
            b = G.memo_jpg(path, f"{t:.6f}", HEAD_VF)
            img = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR) if b is not None else None
            if img is None:
                return {}
            h, w = img.shape[:2]
            det = _yunet(w, h)
            if det is None:
                return {}
            fr, found = [], det.detect(img)[1]                 # (rows [x, y, w, h, 5 landmarks x / y, score]; None = no face)
            for r in (found if found is not None else ()):
                fx, fy, fw, fh = (float(v) for v in r[:4])
                rex, _, lex, _, nx = (float(v) for v in r[4:9])
                if fw / w >= HEAD_YN["log_w"]:
                    fr.append([round(fw / w, 3), round((fx + fw / 2) / w, 3), round((fy + fh / 2) / h, 3), round(float(r[-1]), 3),
                               round(abs(nx - (rex + lex) / 2) / max(abs(lex - rex), 1.0), 3)])
            out.append(sorted(fr, key=lambda v: -v[0])[:HEAD_YN["log_n"]])
        return {"face_yn": {"hit": _yn_presenter(out), "f": out}} if any(out) else {}
    except Exception:                                          # noqa: BLE001 - a log value never stops a clip
        return {}


# footage round 3, batch 9 (gaps 26 + 29, LOG ONLY): SigLIP's presenter opinion - the max of 'a TV presenter talking to the camera'
# and 'a news anchor' on score()'s own cached frame embeddings, 0.4 ms - fired on 5 of 15 presenters, all of them Haar-caught, and
# scores the lecture presenter 0.000: "face_p" (g7's PRESENTER_P 0.15 is never applied). Gap 29's species shares against the
# VIDEO'S OWN species only (great white / tiger / hammerhead / whale shark for the shark video - g4's 12 siblings refused 2 right
# clips: aerial great whites lead 'basking', an albino pup 'lemon'): another own species leading every seen frame with >= 0.6 caught
# 1 of 6 dirty baseline files and 17 of 30 film confusions with 0 right refusals, on thresholds chosen on those same 6 - so
# "species_share" in sources.json / rejected.jsonl, never a refusal. One text pass, 0.3 ms
PRESENTER_PROMPTS = ("a TV presenter talking to the camera", "a news anchor")
SPECIES_SEEN = 0.01          # a frame counts when one species prompt's sigmoid reaches this (open water, a diver: none - no verdict)
SPECIES_LEAD = 0.6           # "other": another own species leads every seen frame with this softmax share (the wanted one never)


def species_share(lg, names, seen=SPECIES_SEEN, lead=SPECIES_LEAD):
    """frames x species logits (the line's species first, then the video's other own species: names) -> {"want": names[0], "shares":
    {name: its best softmax share over the seen frames}, "other": the species that leads the most seen frames with >= lead on each of
    them, the wanted one leading none - else None}, or None (no frame seen). research/qa/footage_r3/picture_exp/analyze.py's
    species_reason, mode 'leader'"""
    rows = [r for r in lg if max(1 / (1 + math.exp(-x)) for x in r) >= seen]
    if not rows:
        return None
    sms = []
    for r in rows:
        e = [math.exp(x - max(r)) for x in r]
        sms.append([x / sum(e) for x in e])
    top = [max(range(len(sm)), key=sm.__getitem__) for sm in sms]
    other = None
    if 0 not in top:
        k = max(dict.fromkeys(top), key=top.count)               # (the most common leader; a tie: the first seen, as Counter's)
        if min(sm[k] for sm in sms) >= lead:
            other = names[k]
    return {"want": names[0], "shares": {n: round(max(sm[i] for sm in sms), 3) for i, n in enumerate(names)}, "other": other}


def _species_names(cx, lspecies):
    """gap 29's prompt names for a line: its own species first (the one it names; none named: the subject's, g4's fallback), then
    the video's other own species (cx.vspecies) -> ["great white shark", "tiger shark", ...] (2+), or None (no animal subject, a
    commentary video, a line naming 2+ species, the video names no other species)"""
    head = getattr(cx, "sp_head", "")
    if not head or getattr(cx, "com", False):
        return None
    from studio import subjectpool as SP
    want = list((lspecies or {}).items())
    if not want:
        want = list(SP.video_species(head, [], cx.plan.get("subject_full") or cx.plan.get("subject") or "").items())
    if len(want) != 1:
        return None
    wk, wr = want[0]
    names = [" ".join(wr) + " " + head]
    for k, r in (getattr(cx, "vspecies", None) or {}).items():
        n = " ".join(r) + " " + head
        if not SP._sp_match(k, wk) and n not in names:
            names.append(n)
    return names if len(names) >= 2 else None


def _pic_logits(img, prompts):
    """the picture check's own maths (gate._emb_score: the model's logit scale / bias) on frame embeddings -> frames x prompts
    logits as lists, or None (the check off, no model, no embeddings - or a selftest's fake, which is no tensor)"""
    if img is None or type(img).__name__ != "Tensor" or os.environ.get("RONA_NO_GATE"):
        return None
    from studio import gate as G
    M = G._load()
    if not M:
        return None
    txt = G._text_emb(M, list(prompts))
    m = M["m"]
    return (img @ txt.T * float(m.logit_scale.detach().exp()) + float(m.logit_bias.detach())).tolist()


def pic_log(path, species=None):
    """LOG ONLY (gaps 26 + 29, above) -> {"face_p": SigLIP's presenter opinion, "species_share": species_share(...)} from score()'s
    cached frame embeddings (gate.clip_emb: no new vision pass), {} when the picture check is off / fails. Never raises; call it
    under the picture-check lock (_gate), after score()"""
    try:
        from studio import gate as G
        lg = _pic_logits(G.clip_emb(path), list(PRESENTER_PROMPTS) + ["a photo of a " + n for n in species or ()])
        if not lg:
            return {}
        out = {"face_p": round(max(1 / (1 + math.exp(-x)) for r in lg for x in r[:len(PRESENTER_PROMPTS)]), 4)}
        sh = species_share([r[len(PRESENTER_PROMPTS):] for r in lg], species) if species else None
        if sh:
            out["species_share"] = sh
        return out
    except Exception:                                          # noqa: BLE001 - a log value never stops a clip
        return {}


def _gate_exp():
    """footage round 3, batch 9: RONA_GATE_EXP=1 (.env or the environment, read through netproxy._get like the other switches;
    default OFF) also runs the redo path's stricter overlay passes (gate.overlay_more) on the first fetch's clips - the experiment
    the main PC measures before they may run there by default (REPORT.md: <= 1 new refusal per clean set, C2 how-to-test 6)"""
    return (netproxy._get("RONA_GATE_EXP") or "").strip().lower() in ("1", "on", "yes", "true", "all")


def has_qr(path):
    """True if a QR code shows in the face check's 5 frames: another creator's sponsor read (test 7, 2026-11-02: a magazine
    held next to a QR code and "for 20% off" was used twice) - a QR code is never the footage a line asks for"""
    import cv2
    import numpy as np
    from studio import cvsafe
    from studio import gate as G
    d = G.memo_dur(path)
    if d is None:
        d = _probe(path)[2]
    det, tmp = cv2.QRCodeDetector(), path + ".qr.jpg"
    try:
        for t in _head_times(d):
            b = G.memo_jpg(path, f"{t:.6f}", HEAD_VF)
            if b is not None:
                img = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
            else:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.6f}", "-i", path, "-frames:v", "1",
                                "-vf", HEAD_VF, tmp], capture_output=True)
                img = cvsafe.imread(tmp)               # (= cv2.imread; a non-English folder read None: no QR check - bug 2026-11-12)
            if img is None:
                continue
            # DECODED text only: plain detect() took solar cell grids, ship decks and a factory line for QR corners (7 of 9 hits
            # on test 7's clips); a sponsor's code decodes to its link
            data, pts, _ = det.detectAndDecode(img)
            if data and pts is not None:
                return True
        return False
    except Exception:
        return False
    finally:
        if os.path.exists(tmp):
            _rm(tmp)                                   # (a frame another program holds - a scan - never ends the shot)


MAX_TRIES = 8          # downloads per shot before falling back (the best refused clip, photos, stock): one shot once took 15+ min
# member report 2026-11-10: the 8 tries went on 1-4 videos of the FIRST search (5 on one ranch film, 8 on three lecture / news
# videos for the gas-turbine line) and the planner's other searches never ran - "West Texas wind farm drone" (7 of its 8 hits
# Texas wind-farm films) and Oracle's own Abilene film for the Oracle line were never reached; a redo kept the 5th try of one
# explainer (a 3D render). Footage only (a commentary video keeps its own order):
VIDEO_TRIES = 3        # downloads of ONE video for one shot (no ok pick in the reproduction came from a 4th try of a video)
QUERY_RESERVE = 2      # tries every LATER search of the shot keeps: a search stops at MAX_TRIES - 2 x the searches after it (never
#                        below 2 x its place in the order: the n-th search may run to 2n - a redo's 6 searches go 2, 2, 2, 2), and
#                        its hits not tried come back after the last search (from the run's search memory: no new request)
REDO_WEAK = 0.1        # footage round 3, batch 13 (the test day's sharkgw 3, replayed on batch 12): a REDO shot's clip under this
#                        match from a later search is held as the closest clip while an earlier named search still has untried hits
#                        among its first SEARCH_FIRST - its 2nd turn goes next; the held clip is used when they show nothing better.
#                        The redo's 6 searches give search 1 two tries (QUERY_RESERVE): a cut-prone video spent both, search 2's
#                        0.092 'Great White Shark Legend - Seal Island and Breach clip' was taken while search 1's 0.875 breach
#                        (0CrRDiD0OuU, its next hit) waited
LOW_MATCH = 0.005      # a clip whose picture check is under this shows nothing of the line (test 4's misses: 0.000-0.003)...
LOW_STOP = 3           # ...that many of them on one shot = stop downloading for it (test 4's shot 3 spent 6 tries at ~0.003)
#                        (= gate.NEAR_ZERO: two scores both under it are a tie - gate.soft_worse, footage round 3 gap 3)
# footage round 3, gap 16: a search kept its first 8 hits - the shark sample's clean hits sat at ranks 9-10, thrown away. Measured on
# this PC (2026-11-12, shark / Abilene / Ediacaran): ytsearch 8, 16 and 20 each cost ONE results-page request and gave 8 / 16 / 20
# hits - 16 is free. The shot loop and the search-ahead (_Ahead) ask for SEARCH_HITS, the same lists (searches.json serves both);
# yt_candidates keeps the old first SEARCH_FIRST hits first, in their old order - ranks 9-16 only after them (a rank-15 "4K"
# broadcaster upload never jumps ahead on its good words). Never inside _yt_search / _lookup (the proxy session's)
SEARCH_HITS = 16
SEARCH_FIRST = 8
# (bug mwd4v4wl, 2026-11-12: a member's CPU-only PC spent 20+ min on each missing shot of a GTA 6 map-guide video. Reproduced on
# upstream main, CPU-only, a 14-shot commentary plan: 4 shots ended NOTHING FOUND after 8 tries / 139-204 s each, every try an
# official trailer window refused for a cut - at 15-40 s a try (a slower PC / internet) 8 such tries pass 5 min.) A shot's tries
# stop once it has looked this long - the fallbacks (the closest clip, the subject photos, the library, a card) take over exactly
# as when its MAX_TRIES are spent. WALL time from its first try, waits for the YouTube lock included: the member waits on the
# clock, not on CPU seconds, and a lane that queues behind another lane's download on the same IP holds the video up just the same
# (.env / environment RONA_SHOT_BUDGET_S overrides; read per shot, so a change counts from the next shot on)
SHOT_BUDGET_S = 300
SHOT_MIN_TRIES = 3     # ...but never before this many tries: one slow first try (a lookup, a lock wait, a 40 s download on a slow
#                        line) must not turn the shot into a fallback - 3 tries reach past the first video (a cut verdict leaves a
#                        video at its 2nd window: _cut_next) to one more, and at 40 s a try they still end inside the budget
_shot_clock = time.monotonic   # (monotonic: a clock set back never stretches a shot; a selftest swaps in a fake clock)


def _shot_budget():
    """the seconds one shot may look for footage (SHOT_BUDGET_S; .env / environment RONA_SHOT_BUDGET_S overrides it)"""
    try:
        v = float(netproxy._get("RONA_SHOT_BUDGET_S") or SHOT_BUDGET_S)
    except ValueError:
        return SHOT_BUDGET_S
    return v if v > 0 else SHOT_BUDGET_S


def _short_q(q):
    """a search of 5+ words that found nothing -> its first 4 words (None when it is short already)"""
    w = q.split()
    return " ".join(w[:4]) if len(w) >= 5 else None
SHORT_AFTER = 2         # cut refusals on one shot before it asks for a shorter take (edited footage: news, documentaries)
SHORT_TAKE = 0.75       # ... that share of the shot's length: hf_build slows it 1.33x to fit
TAKE_MIN = 3.0          # never a take under this (s)
EXTRA = 3.0            # seconds downloaded beyond the shot so a cut near the edge can be stepped around
# (2026-12-01) what of a clip file the build SHOWS: hf_build starts a shot's clip `lead` s before its cut (stylekeys.lead: the
# renderer's 0.42 s, a dissolve style's longer dissolve) and plays it from 0.3 s in, with 0.1 s to spare at its end
CLIP_EDGE = 0.4        # s: that 0.3 s start + 0.1 s end
SHOW_SLACK = 0.3       # s of room past what the build shows: a two-take piece holds it, the shorter take's tail check reads it


def clean_offset(path, need, have):
    """Start offset (s) of a window of `need` s with no source cut / dissolve / black flash, inside a downloaded clip of `have` s.
    0 = the clip is clean from the start; None = no clean window. Its every bad time (s into the clip) is kept in _SEEN_T.allbad:
    a refused clip's cut pattern (_cut_pattern - the next step, a two-take) and the shorter take's shown tail read it"""
    try:
        from studio.clean_cuts import scores, bad_times, clean_window
        sc = scores(path)
        bad = bad_times(sc)
        _SEEN_T.bad = _sure_bad(sc)
        _SEEN_T.allbad = bad
        return clean_window(bad, 0.0, need, 0.0, have - 0.05)
    except Exception:
        return 0.0


# the reject memory's "sure" bad times: a frame bad_times() flags with room to spare - a hard cut at 2x its threshold or a frame
# far darker than its black line (never a dissolve run: that counts from where a scan starts). Any other scan of the same moment
# (another window over it, the raw stream or the re-encode) flags it too, so a window holding one is refused there as well.
SURE_CUT, SURE_BLACK = 0.56, 12.0


def _sure_bad(sc):
    return [t for i, (t, s, y) in enumerate(sc) if i and (s >= SURE_CUT or y < SURE_BLACK)]


def clean_start(path, need):
    """a clip _range_cut already cut at its clean start (the raw window's verdict): 0.0 if its first `need` s are still free of a
    source cut / dissolve / black flash after the re-encode (the same rule as clean_offset, at start 0 only - it was cut to the
    shot's length, nothing to step to), None if not: the re-encoded frames are checked too, never the raw verdict alone"""
    try:
        from studio.clean_cuts import scores, bad_times, clean_window
        sc = scores(path)
        # a scan's first frames score high on any moving picture (ffmpeg's scene score has no frame before them: rough seas
        # read 0.29-0.31 > HARD at 0.033 s) - the raw window's scan already judged that start clean; has_cut skips them too
        _SEEN_T.bad = [t for t in _sure_bad(sc) if t > 0.15]
        return clean_window([t for t in bad_times(sc) if t > 0.15], 0.0, need, 0.0, need + 0.05)
    except Exception:
        return 0.0


# ---------------------------------------------------------------- a window refused for a cut: what its scan says about the VIDEO
# (2026-11-03, tests 8-10: 541 of test 8's 989 downloaded windows were thrown away for a cut inside them. After a video's first
# window had a cut, its later moments gave a clip on 7-12 % of tries - a new video's first try on 13-30 %: most such videos are
# edited montages, cut the same way everywhere. A plain 30 s window per video would cost ~2x on EVERY first try for few finds -
# the clean take, when there was one, sat a median 60-120 s away. So the window already downloaded is read instead:)
CUT_EVENT_GAP = 0.4    # s: bad frames closer than this are ONE cut (a dissolve run, a black flash's frames)
MONTAGE_RUN = 0.6      # 2+ cuts and no clean run of this share of the take in the window: a montage - its other moments are cut the
                       # same way (the shorter take after SHORT_AFTER is 0.75 of the shot: that would not fit either) -> next video
AFTER_CUT = 0.1        # s: the next try of a video cut ONCE in its window starts this far past that cut - the take that begins there


def _cut_pattern(bad, have):
    """the bad times (s past the window's start, clean_cuts.bad_times) of a window of `have` s -> {"events": the cuts in it,
    "longest": its longest clean run (s), "after": where its last cut ends (s), "have": have, "runs": its clean runs [[a, b], ...]
    (s past the window's start, in order - a two-take's pieces come from them, _two_take; never in the reject memory's rows)}"""
    ev = []                                                  # [first, last] bad time of each cut
    for t in sorted(b for b in bad if 0.0 <= b <= have):
        if ev and t - ev[-1][1] <= CUT_EVENT_GAP:
            ev[-1][1] = t
        else:
            ev.append([t, t])
    edges = [0.0] + [x for a, b in ev for x in (a, b)] + [have]
    spans = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]
    return {"events": len(ev), "longest": round(max(b - a for a, b in spans), 2), "after": round(ev[-1][1], 2) if ev else 0.0,
            "have": round(have, 2), "runs": [[round(a, 3), round(b, 3)] for a, b in spans]}


def _cut_next(cuts, n_cut, start, dur, total, shorter):
    """a cut refusal on one video -> ("video", why) = its other moments are not worth a download for this shot, or ("moment",
    s, why) = the next try of the video (s = the take right after the cut; None = the next planned moment). n_cut = cut refusals
    on this video for this shot (this one included); shorter = this refusal just made the shot ask for a shorter take (the video's
    other moments may hold that one - a montage's do not: its clean runs are shorter than even that take)"""
    after = None                                             # the take that begins right after the window's last cut
    if cuts and cuts["events"] >= 1 and total > 0:
        s = round(start + cuts["after"] + AFTER_CUT, 2)
        if s <= total - dur - (max(15.0, total * 0.1) if total >= 90 else 2.0):   # (pick_starts' end of the video's body)
            after = s
    if _is_montage(cuts, dur):
        return "video", (f"a montage ({cuts['events']} cuts in {cuts['have']:.0f} s, longest clean run {cuts['longest']:.1f} s) - "
                         f"its other moments are cut the same way")
    if shorter:
        return "moment", after, (f"the take that starts right after its cut at {after:.0f}s, with the shorter take" if after is not None
                                 else "trying another moment with the shorter take")
    if n_cut >= 2:
        return "video", "its 2nd window with a cut - this video cuts too often for this shot"
    if after is not None:
        return "moment", after, f"the take that starts right after its cut at {after:.0f}s"
    return "moment", None, "trying another moment"


def _pat_rec(cuts, dur, sid):
    """a cut window's scan (_cut_pattern) -> the reject memory's keys of its record (_seen_rec: gap 20's long / have - the
    shorter take inside it -, batch 14's ev / after - _cut_next's next step -, the montage verdict for this shot); {} = no scan"""
    if not cuts:
        return {}
    return {"long": cuts.get("longest"), "have": cuts.get("have"), "ev": cuts.get("events"),
            "after": cuts.get("after") if cuts.get("events") else None, "mont": sid if _is_montage(cuts, dur) else None}


# ---------------------------------------------------------------- two clean takes from one window (2026-12-01)
# The owner's two timed runs of the same 45-shot boat plan (no proxy): 316 refusals each, 105-148 of them a cut inside the clip -
# promo montages whose clean runs were 2.5-5.7 s while the takes asked were 5-10 s - 67 downloads of "the take right after its cut"
# and 7 shots NOTHING FOUND. Such a window often holds TWO clean pieces: the shot becomes two plan shots cut at a word, each with its
# own clean piece of the SAME download (no new download, no new video). The fetch keeps both pieces (the entry's "two") and
# studio.twotake splits the plan shot at the run's end - never a try less: only a refusal turns into a shot.
TWO_MIN = 2.4          # s: the shortest piece (plan_gemini.limits' min_gap cap - a style with shorter shots: its own min_gap)
TWO_PAD = 0.1          # s: a piece starts / ends this far from a cut's own frames (AFTER_CUT's margin)
_PHRASE_END = (".", ",", ";", ":", "!", "?", "\u2026")   # a word ending so: the next one starts a phrase (a split's first choice)


def _two_take(two, cuts):
    """a window refused for a cut -> its two clean pieces for the shot two = _two_ctx(...) describes, or None. cuts = the window's
    _cut_pattern (its "runs" / "have", s past its start). The two longest clean runs (each kept TWO_PAD from a cut's own frames);
    the split = a word's START inside [start + gap, end - gap]; each piece holds its part of the shot + the clip lead + CLIP_EDGE +
    SHOW_SLACK, or at least SHORT_TAKE of that (hf_build slows it 1.33x at most). The best split: never right where one of the
    shot's overlays lands when another word fits (the hand plan's rule - a word's 4th value 2, _two_ctx), the least slow-down, the
    runs in the window's own order, a word that starts a phrase, not under an overlay on screen (4th value 1 - one that is runs on
    across the cut, "span": studio.twotake), the middle of the shot. Ranked, never left out: never a two-take less. -> (split s on
    the voice's clock, [a1, b1] the 1st part's piece, [a2, b2] the 2nd part's piece - s past the window's start). Pure: no file,
    no clock"""
    if not two or not cuts or not cuts.get("runs"):
        return None
    try:
        s0, s1, gap, lead = float(two["start"]), float(two["end"]), float(two["gap"]), float(two["lead"])
        have = float(cuts.get("have") or 0.0)
    except (KeyError, TypeError, ValueError):
        return None
    if s1 - s0 < 2 * gap - 1e-6:
        return None
    spans = []
    for r in cuts["runs"]:
        try:
            a, b = float(r[0]), float(r[1])
        except (TypeError, ValueError, IndexError):
            continue
        a += TWO_PAD if a > 0.0 else 0.0                     # (the window's own start / end are no cut)
        b -= TWO_PAD if b < have - 0.02 else 0.0
        if b - a > 0.5:
            spans.append((round(a, 3), round(b, 3)))
    spans = sorted(spans, key=lambda r: r[1] - r[0], reverse=True)[:2]
    if len(spans) < 2:
        return None
    first, second = sorted(spans)
    mid, best = (s0 + s1) / 2, None
    for w in two.get("words") or ():
        t, punct = float(w[0]), bool(w[2]) if len(w) > 2 else False
        ov = w[3] if len(w) > 3 and w[3] in (0, 1, 2) else 0
        if not (s0 + gap - 1e-6 <= t <= s1 - gap + 1e-6):
            continue
        na, nb = (t - s0) + lead + CLIP_EDGE + SHOW_SLACK, (s1 - t) + lead + CLIP_EDGE + SHOW_SLACK
        for swap, (ra, rb) in enumerate(((first, second), (second, first))):
            la, lb = ra[1] - ra[0], rb[1] - rb[0]
            if la < SHORT_TAKE * na - 1e-6 or lb < SHORT_TAKE * nb - 1e-6:
                continue
            key = (ov == 2, round(max(1.0, na / la, nb / lb), 1), swap, not punct, ov == 1, abs(t - mid))
            if best is None or key < best[0]:
                best = (key, t, ra, rb)
    return None if best is None else (best[1], list(best[2]), list(best[3]))


def _clip_lead(cx):
    """the longest a shot's clip starts before its cut at the build (stylekeys.lead): the renderer's 0.42 s, or the style's own
    dissolve (plan "cut_mix" with dissolves, "dissolve_len") when longer"""
    from studio import stylekeys as SK
    plan = getattr(cx, "plan", None) or {}
    try:
        m = SK.mix(plan, log=None)
        return max(SK.T, SK.dissolve_len(plan, log=None)) if m and m[0] > 0 else SK.T
    except Exception:                                        # noqa: BLE001 - the renderer's own
        return SK.T


def _two_gap(cx):
    """a two-take's shortest piece for this video: TWO_MIN, or its style's own shortest shot when lower (plan_gemini.limits'
    min_gap: a 2-4 s style 1.8 s) - read once a run"""
    g = getattr(cx, "two_gap", None)
    if g is None:
        g, sty = TWO_MIN, (getattr(cx, "plan", None) or {}).get("style")
        if sty:
            try:
                from studio import styles as STY, plan_gemini as PG
                st = next((s for s in STY.STYLES if s.get("id") == sty), None) or STY.get(sty)
                g = min(TWO_MIN, float(PG.limits(st)[0])) if st else TWO_MIN
            except Exception:                                # noqa: BLE001 - TWO_MIN
                g = TWO_MIN
        g = cx.two_gap = max(1.0, g)
    return g


def _redo_one(cx, shot):
    """the shot is a REDO shot - a review redo / the AI check's redo fetch (cx.redo), its old clip kept aside (cx.prev), or one the
    assembly line handed over mid-run (cx.inj): review's redo bookkeeping (its check of the new clip and its put-back, the avoid
    list, redone.json, the 2nd look) knows only the shots it asked for, never a shot a two-take would add"""
    try:
        inj = int(shot.get("id")) in (getattr(cx, "inj", None) or ())
    except (TypeError, ValueError):
        inj = False
    return getattr(cx, "redo", None) is not None or str(shot.get("id")) in (getattr(cx, "prev", None) or {}) or inj


def _ov_lands(shot, words, s0, s1):
    """the shot's overlays where the build puts them (hf_build ov_on: 0.12 s before the first start of its at_word inside the
    shot - Words.find's match -, else at start + "at"; never in its first 0.2 s) -> [(lands, leaves)] in s on the voice's clock
    (lands: its word's start / start + "at"; leaves: its "dur" after it shows)"""
    out = []
    for o in shot.get("overlays") or ():
        if not isinstance(o, dict):
            continue
        t = None
        if o.get("at_word"):
            term = str(o["at_word"]).lower().strip(".,!?'\"")
            t = next((x for x, w in words if s0 - 0.01 <= x < s1 and str(w).lower().strip(".,!?'\"").startswith(term)), None)
        try:
            t0 = max(t - 0.12, s0 + 0.2) if t is not None else max(s0 + float(o.get("at", 0.8)), s0 + 0.2)
            t = t0 if t is None else t
            d = float(o.get("dur", 3.2))
        except (TypeError, ValueError):
            continue
        out.append((t, t0 + d))
    return out


def _two_ctx(cx, shot, lead):
    """the two-take gate for one shot (footage only: never a commentary video, a GTA 6 video, a shot with a template, a photo /
    screenshot / card shot, one too short for two pieces, a redo shot - _redo_one; RONA_NO_TWO_TAKE=1 / the assembly line: off) ->
    what _two_take needs ({start, end, gap, lead, words: [(start s, word, starts a phrase, overlay)]}, overlay = 2: one of the
    shot's overlays lands right there (0.5 s before - 0.9 s after: the hand plan's "no cut as an overlay lands"), 1: an overlay is
    on screen there, 0: none) or None"""
    if (getattr(cx, "com", False) or shot.get("kind") != "video" or shot.get("template") or not getattr(cx, "voice_words", None)
            or netproxy._is_on("RONA_NO_TWO_TAKE") or _redo_one(cx, shot)):
        return None
    try:
        s0, s1 = float(shot["start"]), float(shot["end"])
    except (KeyError, TypeError, ValueError):
        return None
    if s1 - s0 < 2.0 or _gta_video(cx):                      # (2 x the lowest gap _two_gap gives: no style read for it)
        return None
    gap = _two_gap(cx)
    if s1 - s0 < 2 * gap - 1e-6:
        return None
    W = cx.voice_words
    ovs = _ov_lands(shot, W, s0, s1)
    ov_at = lambda t: (2 if any(a - 0.5 < t < a + 0.9 for a, _e in ovs) else 1 if any(a - 0.5 < t < e + 0.05 for a, e in ovs)
                       else 0)
    ws = [(t, w, k > 0 and W[k - 1][1].rstrip().endswith(_PHRASE_END), ov_at(t)) for k, (t, w) in enumerate(W)
          if s0 + gap - 1e-6 <= t <= s1 - gap + 1e-6]
    return {"start": s0, "end": s1, "gap": gap, "lead": lead, "words": ws} if ws else None


def _two_name(reg, sid):
    """a media name for shot sid's 2nd piece that no sources.json entry plays (its file, or a "two" waiting for its split):
    media/shot_<sid>_two.mp4, else _two2, _two3 ... (a redo of a shot split before writes a new name - never its other shot's)"""
    taken = set()
    for e in list((reg or {}).values()):
        if isinstance(e, dict):
            taken.add(e.get("file"))
            if isinstance(e.get("two"), dict):
                taken.add(e["two"].get("file"))
    name, k = f"media/shot_{sid}_two.mp4", 1
    while name in taken:
        k += 1
        name = f"media/shot_{sid}_two{k}.mp4"
    return name


def _two_pieces(dest, b_path, tw, wanted, line_words, clean=True, pic_seen=None, okw=None):
    """a two-take's pieces cut from the window at dest: the 2nd part's to b_path, the 1st part's IN PLACE (dest), then the checks
    the clip check runs on one clip, on each piece (its own frames: a check reads a share of its file): a talking head and the
    picture (gate.score >= MIN_MATCH for the line's words) on both; on the 2nd also a QR code (clean), another creator's logo /
    watermark / captions / text burnt in (gate.overlay_reason, okw = gate.owner_mark's {"owner": ...}; + overlay_more with
    RONA_GATE_EXP, as the clip check), a slide / text screen / a still, a picture on screen already (inside black bars) and SigLIP's
    slide / 3D render (gate.slide_prob) - the 1st meets those in the clip check right after this. -> (None, {"sa", "sb": the
    pieces' picture scores, "pics": the 2nd's hashes}) when both pass, else (fail, None): the window stays refused for its cut, as
    before; fail = {"why", "at": [a, b] the piece the check refused (s past the window's start; None = the cut itself failed),
    "video": None, or the VIDEO's verdict the clip check gives such a refusal - "overlay" ("ovl" = the reason, "more" = overlay_more's)
    / "slide" ("sp_why" = SigLIP's reason): the caller leaves the video for the run, exactly as for one clip}"""
    from studio import gate as G
    _split, (a0, a1), (b0, b1) = tw
    fail = lambda why, at=None, video=None, **k: (dict({"why": why, "at": at, "video": video}, **k), None)
    _rm(b_path)
    try:
        trim(dest, b0, b1 - b0, out=b_path)                  # (from the whole window first, then the window becomes the 1st piece)
        trim(dest, a0, a1 - a0)
    except Exception as e:                                   # noqa: BLE001 - this PC's cut (or a file another program holds,
        for f in (b_path, b_path + ".trim.mp4", dest + ".trim.mp4"):   # LOCK_WAIT_S: trim's _swap): the window's refusal stands
            _rm(f)
        return fail(f"its pieces could not be cut ({netproxy.explain(e, 60)})")
    names = (("1st", dest, [a0, a1]), ("2nd", b_path, [b0, b1]))
    for nm, p, at in names:
        G.prefetch(p, _head_frames)                          # (one decode per piece for every check below)
        if has_talking_head(p):
            return fail(f"a talking head in its {nm} take", at)
    sc = {}
    for nm, p, at in names:
        sc[nm] = _gate(G.score, p, wanted)
        if sc[nm] is not None and sc[nm] < G.MIN_MATCH:
            return fail(f"its {nm} take does not show '{wanted[0] if wanted else '?'}' (match {sc[nm]:.3f})", at)
    bat = [b0, b1]
    if clean and has_qr(b_path):
        return fail("a QR code in its 2nd take", bat)
    ovl = G.overlay_reason(b_path, line_words, **(okw or {})) if clean else None   # (an official upload's own logo: never)
    more = False
    if not ovl and clean and _gate_exp():                    # (the clip check's stricter passes: RONA_GATE_EXP only, as there)
        ovl = G.overlay_more(b_path, line_words, None, **(okw or {}))
        more = bool(ovl)
    if ovl:
        return fail(f"its 2nd take: {ovl}", bat, "overlay", ovl=ovl, more=more)
    why = G.slide_reason(b_path, line_words) or G.file_reason(b_path)
    if why:
        return fail(f"its 2nd take: {why}", bat)
    pics = clip_pics(b_path)
    if pics and pic_seen and pic_seen(pics):
        return fail("its 2nd take shows a picture that is on screen already", bat)
    sp = _gate(G.slide_prob, b_path, sc["2nd"], line_words)   # (after its picture score, as the clip check)
    if sp is not None and sp[1]:
        return fail(f"its 2nd take: {sp[1]}", bat, "slide", sp_why=sp[1])
    return None, {"sa": sc["1st"], "sb": sc["2nd"], "pics": pics}


def _two_after_ok(cuts, fail):
    """the take right after a window's last cut (_cut_next's next try) is still worth its download once that window's two-take was
    refused: False when the piece a check refused IS that take's start - the window's last clean run (its next try would start on
    the very frames just refused: the next planned moment instead, as a cut refusal took before the clip's own scan); True when the
    other piece failed, the pieces could not be cut, or no two-take was tried"""
    at = (fail or {}).get("at")
    if not cuts or not at or not cuts.get("events"):
        return True
    try:
        return float(at[0]) < float(cuts.get("after") or 0.0) - 1e-6
    except (TypeError, ValueError, IndexError):
        return True


def _precheck(tmp, info, off, dur, need, span):
    """the byte-range window BEFORE its CPU re-encode (that encode cost every try ~6 s, and 60 % of tries were then thrown away
    for a cut or a face): the clip checks' own rules on the same frames -> the clean start (s past `off`) the clip is cut at.
    Refused("cut"): no clean `need` s anywhere in the window (clean_offset's rule); Refused("face"): a talking head in the 5
    frames has_talking_head would look at. None = no verdict here, the window is cut as always and the clip checks decide:
    not Creative Commons / too small or short (those checks come FIRST and leave the video, not the moment), or a check failed.
    Every clip that passes is still checked again after its re-encode, so nothing passes on the raw verdict alone.
    (2026-12-01) A window with no clean `need` s that holds two clean takes for the shot (_two_take on _PRE.two) -> 0.0: it is cut
    whole, and the clip check splits it in two pieces (each gets the face / picture checks there) - never refused here."""
    if not (getattr(_PRE, "lic", False) or "creative commons" in (info.get("license") or "").lower()):
        return None
    try:
        from studio.clean_cuts import scores, bad_times, clean_window
        w, h, d = _probe(tmp)
        have = min(dur, (d or span) - off)                   # what the re-encode would last (-t dur from off)
        if h < 700 or w / max(h, 1) < 1.5 or have < need - 0.5:
            return None
        sc = scores(tmp, off, dur)                           # (times past `off` = past the shot's `start`)
        _SEEN_T.bad = _sure_bad(sc)
        bad = bad_times(sc)
        at = clean_window(bad, 0.0, need, 0.0, have - 0.05)
        if at is None:
            pat = _cut_pattern(bad, have)
            if _two_take(getattr(_PRE, "two", None), pat):
                return 0.0                                   # (two clean takes: the window whole - the clip check cuts the pieces)
            raise Refused("cut", cuts=pat)
        n = need if at > 0.05 else have                      # the length of the clip the face check would see
        face = _head_at(tmp, [off + at + round(max(n * frac, 0.2), 2) for frac in HEAD_AT])
    except Refused:
        raise
    except Exception:
        return None
    if face:
        raise Refused("face", at)
    return at


def _precheck_edge(tmp, off, dur, need, play, span):
    """commentary (an official trailer / clip, cut every 1-3 s by its own editors): the byte-range window BEFORE its CPU re-encode,
    with the clip checks' own rules on the same frames - a clean `need` s anywhere (clean_offset), else clean SEEN edges
    (edge_offset: the build-time montage rule). Neither anywhere in the window -> Refused("cut"), no re-encode: 85-98 % of a GTA
    trailer's windows were encoded only to be thrown away - 35-45 s a try on a PC without an NVIDIA card (2026-11-09). None = it
    has one (or no verdict here): the window is cut as always and the clip checks decide on the re-encode, exactly as before. A
    refusal carries no cut pattern: _cut_next treats it like the clip check's own refusal (a trailer is a montage everywhere -
    the pattern would leave the video after one window; the old rule gives it a second one)."""
    try:
        from studio.clean_cuts import scores, bad_times, clean_window, drift_times, montage_times, black_times, montage_dirty
        w, h, d = _probe(tmp)
        have = min(dur + 0.05, (d or span) - off)            # the re-encode lasts up to a frame more than dur (-t dur rounds
        if h < 700 or w / max(h, 1) < 1.5 or have < need - 0.5:   # up to whole frames): the slack only ever turns a refusal into
            return None                                      # "no verdict", never the other way
        sc = scores(tmp, off, dur)                           # (times past `off` = past the shot's `start`, as on the clip)
        if clean_window(bad_times(sc), 0.0, need, 0.0, have - 0.05) is not None:
            return None                                      # a clean take: the usual cut, clean_offset finds it again
        cuts, black = montage_times(sc, drift_times(tmp, off, dur)), black_times(sc)
        k = 0.0
        while k + need <= have - 0.05:
            if not montage_dirty(cuts, black, k + 0.3, play):
                return None                                  # clean seen edges: the usual cut, edge_offset finds them again
            k += 0.1
    except Exception:                                        # noqa: BLE001 - no verdict: cut as always, the clip checks decide
        return None
    raise Refused("cut")


def edge_offset(path, need, have, play=None):
    """Commentary videos (an official trailer / clip: cut every 1-3 s by its own editors): start offset of a `need` s window whose
    SEEN edges are clean - no source cut / dissolve / black flash within 0.35 s of where the shot starts (0.3 s in: the renderer's
    data-media-start) or ends (play s later) - the trailer's own cuts in between are its editing, not a stray frame. Also needs a
    clean first and last 1.2 s of view, so the shot never opens / ends on a one-second flash cut, and no black frame anywhere in
    view. The SAME rule as clean_cuts at build time (montage_times / montage_dirty: hard cuts + slow dissolves). None = no such
    window."""
    try:
        from studio.clean_cuts import scores, drift_times, montage_times, black_times, montage_dirty
        sc = scores(path)
        cuts, black = montage_times(sc, drift_times(path)), black_times(sc)
    except Exception:
        return 0.0
    play = play or max(need - 1.05, 1.0)
    k = 0.0
    while k + need <= have - 0.05:
        if not montage_dirty(cuts, black, k + 0.3, play):
            return round(k, 2)
        k += 0.1
    return None


def trim(path, off, dur, out=None):
    """the clip at path cut to [off, off + dur] (re-encoded), in place - or into out (a two-take's 2nd piece: path stays whole)"""
    from studio import enc as ENC
    dst = out or path
    tmp = dst + ".trim.mp4"
    with _CUTS:
        ENC.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{off:.2f}", "-i", path, "-t", f"{dur:.2f}", "-an", *_clip_v(), tmp], check=True)
    try:
        _swap(tmp, dst)                                      # (dst held by another program: retried for LOCK_WAIT_S - the Editor
    except OSError:                                          #  window's own answers never hold it: app/fileserve.py)
        _rm(tmp)
        raise                                                # (the caller gives up this clip: LOCKED, never the run)


def has_cut(path, need):
    """True if the part of the clip that will be SEEN (first `need` s) contains a source cut, dissolve or black flash:
    those were the 'random jump' clips. Same detector as studio.clean_cuts."""
    try:
        from studio.clean_cuts import scores, bad_times
        return any(0.15 < t < need + 0.1 for t in bad_times(scores(path, 0, need + 0.2)))
    except Exception:
        return False


# A website screenshot never shows the site's cookie / consent notice (a member's screenshots kept them, 2026-11-07): headless
# Chrome is driven over its DevTools socket - the page loads, its consent tool gets SHOT_SETTLE_S to put its notice up, then
# _CONSENT_JS HIDES it (never a click on Accept or Reject: nobody consents on the member's behalf) and lets a page that a consent
# wall locked (overflow hidden on html / body) scroll again, then the capture. Hidden: the known consent tools' own boxes
# (_CONSENT_BOXES), a fixed / sticky box or a dialog named like a cookie / consent notice (its id / class, or an aria-label that
# says cookie / consent) or worded like one AND carrying a notice's own button (Accept, Reject, Settings ...), a consent tool's
# frame, a box in the page named like a notice AND worded like one with such a button, and the dimming veil left behind them.
# Never the page itself (html, body, main, article or what holds them), a box with a lot of text, a cookie RECIPE, a sticky
# "most read" list whose headline says "consent" (links, no button), onetrust.com's own product frame (a label naming OneTrust).
# Before the settle the page must SHOW its content (bug report mwd4we5l, 2026-11-12: Rockstar's newswire through a member's proxies
# came out blank - an 8 KB empty capture, thrown away by the old 20 KB check, so the shot got a photo): a page its scripts build
# (requests gets a 4 KB shell) fires its load event on the empty shell, and its own requests - the app, the posts, their pictures -
# come after it, slower through a proxy (the live newswire on 2026-11-12, no proxy, a busy PC: its text came 10-18 s after the
# load event, its main picture 21 s after - its posts show only once their pictures came). _shot_wait looks at the page twice a
# second (_SHOT_READY_JS: it only reads, never a click) until its own text is SHOT_TEXT characters (the member's own check) and
# the pictures of its first screen came (<img> and CSS background pictures: a small one not SHOT_PICS_S after the text, a big
# one - a tenth of the screen - for SHOT_PICS_MAX_S after the text, past SHOT_CONTENT_S: the live newswire asks for all 20 of its
# posts' pictures at once, 10 MB, and its first one came 9-23 s after its text on a ~4 Mbit/s line, 2026-11-12) and, when the
# text came during the wait, the page stopped changing for SHOT_STILL_S or SHOT_PICS_S passed - and its own data / code requests
# (XHR, fetch, scripts: DevTools' network events) are done, at two looks in a row, for SHOT_CALM_S after the text at most (the
# newswire's menus come first, its posts a moment later from a data request: a slow proxy widens that gap; a long poll - a forum's
# message bus - never ends: Discourse waited 17-25 s for nothing). A worker's requests are not counted: their end never reaches the
# page (Google Maps' 7 held its wait 14-15 s). Not the page's own text: a consent tool's notice (hidden before the
# capture) and the site's own bars - its header, menus and footer (header / nav / footer and their ARIA roles; a header in its
# main part or article is its headline): the newswire's menus are 516 characters, 1-2 s before its posts. A picture page with
# little text is ready once its pictures show (a video's frames or poster too) and it stopped changing; a loading screen over
# the page (7 of 9 points of the first screen on one fixed box that paints it, no text, no picture of its own - the GTA VI
# page's covers it 18-20 s after its load event) is no content: the wait goes on until it is gone. A page there at the load
# event passes at the first look (no slower than before) - a big first-screen picture of it still coming is waited for
# SHOT_PICS_PLAIN_S at most, then it is taken as it is (its text shows: a stalled hero picture never costs its screenshot). At
# SHOT_CONTENT_S (or SHOT_PICS_MAX_S after the text) a page its scripts build whose big first-screen picture still did not come
# gives NO screenshot (its posts are not shown - the shot gets a photo, as before the wait); any other page is taken as it is.
# Any error in the wait (the page navigating away, no answer in time) ends it. Then every capture - both
# ways - must show something below the site's bar (_shot_detail, SHOT_DETAIL): a blank page, the bars over an empty screen or a
# loading screen is no screenshot (they passed the old 20 KB check: the newswire's bars over a dark screen are 90-190 KB) -
# unless the wait's last look saw the WHOLE page on it (_shot_whole: its own text, one screen high, no loading screen, no bot
# check - info.cern.ch's heading and 4 links fill only its top 170 px).
# Worst case of one screenshot: SHOT_LOAD_S + SHOT_CONTENT_S + SHOT_PICS_MAX_S + SHOT_SETTLE_S + 0.8 s = about 78 s after the
# page answered (was 23) - only a page whose text came at the very end and whose big picture comes at the last moment.
SHOT_LOAD_S = 20             # the page's load event, at most this long (a page that never finishes is taken as it is then)
SHOT_CONTENT_S = 25          # ...then until the page shows its content, at most this long (an empty page is taken as it is)
SHOT_TEXT = 200              # characters of the page's own text: its content came (the member's own check)
SHOT_PICS_S = 3              # this long after the text came, a small picture still missing / a page still changing is not waited for
SHOT_PICS_MAX_S = 30         # ...a big first-screen picture (a tenth of the screen) still coming: this long after the text at most
SHOT_PICS_PLAIN_S = 15       # ...on a page there at its load event (its text shows without it): this long, then taken as it is
SHOT_STILL_S = 2             # unchanged this long: a page its scripts build stopped filling in
SHOT_NET = ("XHR", "Fetch", "Script")   # the page's own requests the wait lets finish: its data, its code (never a picture)
SHOT_NET_OLD_S = 15          # ...one in flight longer than this is not waited for (a long poll, a stream)
SHOT_CALM_S = 8              # ...and none at all this long after the text came (a slow proxy's data request: 6-7 s after its menus)
SHOT_SETTLE_S = 2.5          # consent tools put their notice up a moment after the load
SHOT_DETAIL = 0.08           # a capture shows its page: this share of its 40 px tiles below the top 15 % (the site's bar) has detail
#                              (_shot_detail - measured 2026-11-12 on 46 captures: blank, bars only, the GTA VI loading screen
#                              0-4.3 %; real pages - Wikipedia, the Guardian, Flickr, the newswire, the GTA VI page - 19-77 %)
_CONSENT_BOXES = ", ".join((
    "#onetrust-consent-sdk", "#onetrust-banner-sdk", ".onetrust-pc-dark-filter", "#CybotCookiebotDialog",
    "#CybotCookiebotDialogBodyUnderlay", "#didomi-host", ".didomi-popup-backdrop", "#qc-cmp2-container", ".qc-cmp2-container",
    "#usercentrics-root", "#usercentrics-cmp-ui", "#truste-consent-track", "#consent_blackbar", ".truste_overlay",
    ".truste_box_overlay", "[id^='sp_message_container']", ".sp_veil", ".fc-consent-root", ".fc-dialog-overlay", "#cmpbox",
    "#cmpbox2", ".cmpboxBG", "#cmpwrapper", "#iubenda-cs-banner", ".osano-cm-window", ".cky-consent-container", ".cky-overlay",
    "#cmplz-cookiebanner-container", "#BorlabsCookieBox", "#axeptio_overlay", "#termly-code-snippet-support", "#cookie-notice",
    "#cookie-law-info-bar", "#moove_gdpr_cookie_info_bar", "#hs-eu-cookie-confirmation", "#cookiescript_injected_wrapper"))
_CONSENT_JS = r"""(() => {
  const D = document, R = D.documentElement, B = D.body;
  if (!B) return 0;
  const BOXES = __BOXES__;
  // named like a consent notice by its id / class (a fixed / sticky box or a dialog; IN the page: a notice's own name) or by its
  // aria-label (only these words: a label is a sentence - "OneTrust product frame" on onetrust.com is their product, no notice)
  const NAME = /cookie|consent|gdpr|onetrust|optanon|cookiebot|cybot|didomi|quantcast|qc-cmp|usercentrics|trustarc|truste[-_]|sp_message|sp_veil|fc-consent|iubenda|osano|cookieyes|cky-|cmplz|borlabs|axeptio|termly|evidon|klaro|privacy[-_ ]?(choice|banner|notice|cent|manager|prompt|modal|popup|wall|setting)/i;
  const INPAGE = /consent|gdpr|cookies?[-_ ]?(banner|bar|notice|consent|law|popup|modal|message|wall|warning|info|box|dialog|disclaimer|alert|prompt|overlay|container|notification)|onetrust|cookiebot|didomi|qc-cmp|usercentrics|trustarc|sp_message|(^|[^a-z])cmp([-_]?(banner|consent|popup|modal|overlay|dialog|wrapper|box|root|ui|app)|\d)/i;
  const LABEL = /cookie|consent|gdpr|privacy[- ]?(choice|setting|preference|cent)/i;
  // worded like one: a consent word, or "cookie" next to accept / reject / settings / privacy ... (in the members' languages) -
  // AND a notice's own button (a sticky "most read" list whose headline says "consent" has links, no such button)
  const CONSENT = /consent|gdpr|dsgvo|rgpd|einwilligung|toestemming|we and our partners|personal data/i;
  const ASK = /accept|agree|allow|reject|decline|refuse|deny|manage|setting|preference|privacy|policy|partner|akzept|zustimm|ablehn|einstell|datenschutz|accepter|refuser|param[eè]tre|confidentialit|aceptar|rechazar|configura|privacidad|aceitar|rejeitar|privacidade|accett|rifiut|accepteren|weigeren|instelling/i;
  const BUTTON = /accept|agree|allow|got it|understand|^ok(ay)?\b|reject|decline|refuse|deny|manage|setting|preference|option|customi[sz]e|continue|close|dismiss|akzept|zustimm|ablehn|einstell|accepter|refuser|param|personnaliser|continuer|fermer|aceptar|rechazar|configur|aceitar|rejeitar|accett|rifiut|chiudi|accepteren|weigeren|instelling|sluiten|^[×✕✖x]$/i;
  const FRAME = /consent|privacy-mgmt|consensu|cookielaw|cookiebot|usercentrics|didomi|trustarc|truste\.|quantcast|sourcepoint|sp_message|privacy-?cent|(^|[^a-z])cmp[-_.]/i;
  const MEDIA = 'img,video,canvas,picture,iframe', PAGE = 'main,article,[role=main]';
  let n = 0;
  const page = e => e === R || e === B || e.matches(PAGE) || !!e.querySelector(PAGE);
  const text = e => (e.innerText || '').trim();
  const says = t => t.length < 3000 && (CONSENT.test(t) || (/cookie/i.test(t) && ASK.test(t)));
  const acts = e => [...e.querySelectorAll('button,[role=button],input[type=button],input[type=submit],a[class*=btn i],a[class*=button i]')].some(b => {
    const w = (b.innerText || b.value || b.getAttribute('aria-label') || b.title || '').trim();
    return w.length < 40 && BUTTON.test(w);
  });
  const named = e => [e.id, typeof e.className === 'string' ? e.className : e.getAttribute('class'), e.getAttribute('name')].join(' ');
  const labeled = e => LABEL.test(e.getAttribute('aria-label') || '');
  const hide = e => {                     // the notice + the wrapper that holds only it (its fixed bar, its veil)
    let t = e;
    for (let p = t.parentElement; p && !page(p) && text(p) === text(t)
         && p.querySelectorAll(MEDIA).length === t.querySelectorAll(MEDIA).length; p = p.parentElement) t = p;
    if (page(t) || t.hasAttribute('data-rona-hidden')) return;
    t.style.setProperty('display', 'none', 'important');
    t.setAttribute('data-rona-hidden', '');
    n++;
  };
  D.querySelectorAll(BOXES).forEach(e => { if (!e.closest('[data-rona-hidden]')) hide(e); });
  if (!D.getElementById('rona-consent')) { // a consent tool's own box it shows again stays hidden
    const s = D.createElement('style');
    s.id = 'rona-consent';
    s.textContent = BOXES + ' { display: none !important; }';
    (D.head || R).appendChild(s);
  }
  for (const e of B.querySelectorAll('*')) {
    if (e.closest('[data-rona-hidden]') || !e.getClientRects().length) continue;
    const cs = getComputedStyle(e);
    if (cs.visibility === 'hidden') continue;
    const nm = named(e);
    const over = cs.position === 'fixed' || cs.position === 'sticky'
                 || e.matches('dialog[open],[role=dialog],[role=alertdialog],[aria-modal=true]');
    if (e.tagName === 'IFRAME' ? FRAME.test(nm + ' ' + (e.getAttribute('src') || '') + ' ' + (e.title || ''))
        : over ? NAME.test(nm) || labeled(e) || (says(text(e)) && acts(e))
        : (INPAGE.test(nm) || labeled(e)) && text(e).length < 2000 && says(text(e)) && acts(e))
      if (!page(e)) hide(e);
  }
  if (n || D.querySelector('[data-rona-hidden]')) {
    const W = innerWidth, H = innerHeight;
    for (const e of B.querySelectorAll('*')) {  // the dimming veil a notice leaves behind: fixed, most of the screen, no text
      if (e.closest('[data-rona-hidden]') || !e.getClientRects().length) continue;
      const cs = getComputedStyle(e);
      if (cs.position !== 'fixed' || cs.backgroundImage !== 'none' || e.querySelector(MEDIA) || text(e).length > 30) continue;
      const r = e.getBoundingClientRect(), a = (cs.backgroundColor.match(/[\d.]+/g) || []).map(Number);
      const cover = Math.max(0, Math.min(r.right, W) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, H) - Math.max(r.top, 0));
      const dim = (a.length > 3 && a[3] > 0 && a[3] < 1) || +cs.opacity < 1 || (cs.backdropFilter || 'none') !== 'none';
      if (cover >= 0.8 * W * H && dim && !page(e)) hide(e);
    }
    for (const e of [R, B])                 // the page scrolls again (a consent wall's overflow: hidden on html / body)
      if (/hidden|clip/.test(getComputedStyle(e).overflowY)) e.style.setProperty('overflow-y', 'visible', 'important');
  }
  return n;
})()""".replace("__BOXES__", json.dumps(_CONSENT_BOXES))
# _shot_wait's look at the page (it only reads): [its own text (characters), elements, pictures in the page, pictures of the
# first screen, still coming, big ones still coming, the share of the first screen its pictures show, its height, a loading
# screen covers it (1 / 0), a bot check's page (1 / 0)]
_SHOT_READY_JS = r"""(() => {
  const D = document, R = D.documentElement, B = D.body;
  if (!B) return [0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
  const W = innerWidth, H = innerHeight, BOXES = __BOXES__;
  const BARS = 'header, nav, footer, [role=banner], [role=navigation], [role=contentinfo]', MAIN = 'main, article, [role=main]';
  const shows = e => e.getClientRects().length > 0;  // (innerText of a box that is not shown is ALL its text, hidden or not)
  const len = e => (e.innerText || '').trim().length;
  const area = r => Math.max(0, Math.min(r.right, W) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, H) - Math.max(r.top, 0));
  // the page's elements, a web component's own ones too (its open shadow root: the page's innerText never reaches into it)
  const roots = [D], all = [];
  for (let i = 0; i < roots.length; i++)
    for (const e of roots[i].querySelectorAll('*')) { all.push(e); if (e.shadowRoot) roots.push(e.shadowRoot); }
  let t = shows(B) ? len(B) : 0;
  for (let i = 1; i < roots.length; i++) for (const e of roots[i].children) if (shows(e)) t += len(e);
  // no content of the page: the site's own bars - its header, menus, footer (the newswire's menus come 1-2 s before its posts) -
  // but a header in its main part or article is its headline (and a "bar" that holds them is none); and a consent tool's notice
  // (it is hidden before the capture)
  const bars = [...D.querySelectorAll(BARS)].filter(e => shows(e) && !(e.parentElement && e.parentElement.closest(BARS))
                                                     && !e.closest(MAIN) && !e.querySelector(MAIN) && !e.closest(BOXES));
  for (const e of bars) t -= len(e);
  for (const e of D.querySelectorAll(BOXES))
    if (shows(e) && !(e.parentElement && e.parentElement.closest(BOXES)) && !bars.some(b => b.contains(e))) t -= len(e);
  t = Math.max(t, 0);
  // a CSS background picture came: the browser timed it, or its own image cache has it (an image object never added to the page)
  const loaded = u => !/^https?:/i.test(u) || performance.getEntriesByName(u).length > 0
                      || (() => { const i = new Image(); i.src = u; return i.complete; })();
  const urls = bg => bg.indexOf('url(') < 0 || bg.indexOf('image-set(') >= 0 ? []
                     : [...bg.matchAll(/url\(\s*(['"]?)(.*?)\1\s*\)/g)].map(m => m[2]);
  let pics = 0, wait = 0, big = 0, shown = 0;
  for (const e of all) {
    const r = e.getBoundingClientRect();
    const w = Math.min(r.right, W) - Math.max(r.left, 0), h = Math.min(r.bottom, H) - Math.max(r.top, 0);
    if (w < 40 || h < 40) continue;              // not in the first screen (or a tracking pixel, an icon)
    let done;
    if (e.tagName === 'IMG') {
      done = e.complete;                         // (a broken picture or one with no source never comes: nothing to wait for)
      if (done && e.naturalWidth > 0) shown += w * h;
    } else if (e.tagName === 'VIDEO') {
      if (e.readyState >= 2 || (e.poster && loaded(e.poster))) shown += w * h;   // (never waited for: its frames or its poster)
      continue;
    } else if (e.tagName === 'CANVAS') {
      continue;                                  // (what the page draws there - maybe nothing yet: never counted, never waited for)
    } else {
      const u = urls(getComputedStyle(e).backgroundImage);   // (the page's own background - body, html - too)
      if (!u.length) continue;
      done = u.some(loaded);
      if (done) shown += w * h;
    }
    pics++;
    if (!done) { wait++; if (w * h >= W * H / 10) big++; }
  }
  // a loading screen over the page (the GTA VI page's for 18-20 s after its load event, its text and pictures already there under
  // it): 7 of 9 points of the first screen on ONE fixed / absolute box that covers 80 % of it and paints it (an opaque colour or
  // gradient - never a see-through veil, an empty click-catcher or a picture's shade), shown (opacity 0.9+), with under 30
  // characters and no picture, video, canvas, frame or drawing of a tenth of the screen (its logo may be there) - never a
  // consent tool's box (hidden before the capture)
  const alpha = c => { const a = (c.match(/[\d.]+/g) || []).map(Number); return a.length < 3 ? 0 : a.length > 3 ? a[3] : 1; };
  const solid = e => { const cs = getComputedStyle(e), g = cs.backgroundImage, stops = g.match(/rgba?\([^)]*\)/g) || [];
                       return alpha(cs.backgroundColor) >= 0.9 || (/gradient\(/.test(g) && !/url\(/.test(g) && stops.length > 0
                              && stops.every(c => alpha(c) >= 0.9)); };
  const over = new Map();
  for (const fy of [0.15, 0.5, 0.85]) for (const fx of [0.15, 0.5, 0.85]) {
    const path = [];
    for (let p = D.elementFromPoint(W * fx, H * fy); p && p !== B && p !== R; p = p.parentElement) path.push(p);
    let k = -1;
    path.forEach((p, i) => { if (/^(fixed|absolute)$/.test(getComputedStyle(p).position) && area(p.getBoundingClientRect()) >= 0.8 * W * H) k = i; });
    if (k >= 0 && path.slice(0, k + 1).some(solid)) over.set(path[k], (over.get(path[k]) || 0) + 1);
  }
  let cover = 0;
  for (const [c, n] of over) {
    if (n < 7 || len(c) >= 30 || c.closest(BOXES) || c.querySelector(BOXES) || getComputedStyle(c).visibility !== 'visible') continue;
    let op = 1;
    for (let p = c; p; p = p.parentElement) op *= +getComputedStyle(p).opacity;
    if (op < 0.9) continue;                      // (fading out: gone by the capture)
    const media = [c, ...c.querySelectorAll('*')].some(e => {
      if (area(e.getBoundingClientRect()) < W * H / 10) return false;
      if (e.tagName === 'IMG') return e.complete && e.naturalWidth > 0;
      if (/^(VIDEO|CANVAS|IFRAME|EMBED|OBJECT)$/.test(e.tagName) || e.tagName.toLowerCase() === 'svg') return true;
      return urls(getComputedStyle(e).backgroundImage).some(loaded);
    });
    if (!media) cover = 1;
  }
  // a bot check's page (Cloudflare's "Verify you are human" - vimeo.com in headless Chrome, 2026-11-12: 208 characters of its own
  // on one screen, it never lets the page through): never "the whole page" (_shot_whole)
  const wall = D.querySelector('#challenge-running, #challenge-stage, #challenge-form, #cf-challenge-running') ? 1 : 0;
  return [t, all.length, D.images.length, pics, wait, big, shown / (W * H), R.scrollHeight, cover, wall];
})()""".replace("__BOXES__", json.dumps(_CONSENT_BOXES))
_SHOT_PLAIN = []             # said once a run: this PC takes website screenshots the plain way
_SHOT_NOCHROME = []          # said once a run: no headless Chrome on this PC - website screenshot shots get a photo instead
_SHOT_NOPROXY = []
_SHOT_FLAGS = ["--use-mock-keychain"]   # both ways: Chrome on a Mac never asks for the member's keychain (HyperFrames'
#                                         renders start this same Chrome with it; Windows ignores it)
# (Muse autopilot, 2026-12-20: a "google.com" approval card timed out during studio.fetch) Chrome's own background traffic -
# updates, safe browsing, sync, metrics, translate / optimization hints - switched off: the screenshot Chrome reaches only the
# page it is asked for
_SHOT_FLAGS += ["--disable-background-networking", "--disable-component-update", "--disable-sync", "--disable-default-apps",
                "--disable-domain-reliability", "--disable-client-side-phishing-detection", "--disable-breakpad",
                "--metrics-recording-only", "--no-first-run", "--no-default-browser-check", "--no-pings",
                "--disable-features=OptimizationHints,OptimizationGuideModelDownloading,MediaRouter,Translate,"
                "AutofillServerCommunication,CertificateTransparencyComponentUpdater,InterestFeedContentSuggestions"]


def _shot_wait(cdp, sid, busy=None):
    """after the page's load event: wait until it SHOWS its content (the rules above SHOT_LOAD_S; bug report mwd4we5l,
    2026-11-12) -> (why the wait ended, its last look at the page - _SHOT_READY_JS' list, None if there was none): "text" (its
    text and its first screen's pictures came - or, on a page there at its load event, SHOT_PICS_PLAIN_S passed: taken as it
    is), "still" (a picture page with little text, its pictures showing, stopped changing), "cap" (SHOT_CONTENT_S, or
    SHOT_PICS_MAX_S after its text: the caller takes it as it is - or not at all when a big first-screen picture still did not
    come), "error" (the page navigated away, no answer in time, the look failed: taken as it is). busy() = how many of the
    page's own data / code requests are in flight (None: not known - never waited for). Only reads the page - never a click."""
    start = time.time()
    end, first, came, plain, last, since, quiet, look = start + SHOT_CONTENT_S, True, None, False, None, start, False, None
    while True:
        try:
            v = cdp("Runtime.evaluate", sid, timeout=max(1.0, min(5.0, end - time.time())), expression=_SHOT_READY_JS,
                    returnByValue=True)["result"]["value"]
            text, els, imgs, pics, wait, big, shown, high, cover, wall = (float(x) for x in v)
            look = [text, els, imgs, pics, wait, big, shown, high, cover, wall]
        except Exception:                                    # (any error ends the wait: the capture follows as before)
            return "error", look
        now = time.time()
        n = busy() if busy else 0
        calm, quiet = quiet and not n, not n                 # none of its own requests in flight at this look and the one before
        sig = (text, els, imgs, pics, wait, high, cover)
        if sig != last:
            last, since = sig, now
        still = now - since >= SHOT_STILL_S
        if not cover:                                        # (a loading screen over it: its content is not shown yet)
            if text >= SHOT_TEXT:
                if came is None:                             # there at the first look = a page the load event already built
                    came, plain = now, first
                    end = max(end, came + SHOT_PICS_MAX_S)   # (its big pictures: SHOT_PICS_MAX_S after the text, past the cap)
                late = now - came >= SHOT_PICS_S
                if not big and (not wait or late) and (plain or ((still or late) and (calm or now - came >= SHOT_CALM_S))):
                    return "text", look
                if big and plain and now - came >= SHOT_PICS_PLAIN_S:   # (its text shows without that picture: taken as it is)
                    return "text", look
            elif still and calm and not big and shown >= 0.05:   # a picture page with little text: its pictures show (a 20th
                return "still", look                             # of the first screen at least)
        if now >= end:
            return "cap", look
        first = False
        time.sleep(min(0.5, max(0.0, end - time.time())))


def _shot_cdp(exe, url, dest, height, extra=(), out=None):
    """the screenshot through Chrome's DevTools socket: load the page, wait until it shows its content (_shot_wait), wait
    SHOT_SETTLE_S, hide its cookie / consent notice (_CONSENT_JS, twice: a tool that puts it back), capture -> True (dest
    written), False (the page did not load, or its big first-screen picture never came: no screenshot), None (no DevTools
    socket here or it broke off: the caller takes it the plain way, as before). out (a list): gets the wait's last look."""
    import base64
    try:
        from websockets.sync.client import connect          # (comes with google-genai)
    except Exception:
        return None
    p = None
    try:
        p = subprocess.Popen([exe, "--headless", "--disable-gpu", "--hide-scrollbars", *_SHOT_FLAGS, *extra, "--remote-debugging-port=0",
                              f"--window-size=1920,{height}", "about:blank"],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        box, up = [], threading.Event()

        def _read():                                         # (read to the end: a full pipe would stall Chrome)
            for raw in iter(p.stderr.readline, b""):
                m = re.search(rb"DevTools listening on (ws://\S+)", raw)
                if m and not box:
                    box.append(m.group(1).decode())
                    up.set()
        threading.Thread(target=_read, daemon=True, name="shot-devtools").start()
        if not up.wait(20):
            return None
        try:
            ws = connect(box[0], max_size=None, open_timeout=10, proxy=None)   # (Chrome on this PC: never through a proxy)
        except TypeError:                                    # (websockets before 15 has no proxy setting)
            ws = connect(box[0], max_size=None, open_timeout=10)
        with ws:
            seq, seen, flight = [0], set(), {}

            def note(m):                                     # a DevTools event: its name; the page's own data / code requests
                meth, par = m.get("method"), m.get("params") or {}   # in flight (requestId -> when it started) - never a
                seen.add(meth)                               # worker's (no loaderId: its script, a blob: one too - their end
                #                                              never reaches this page: Google Maps' 7 held its wait 14-15 s)
                if meth == "Network.requestWillBeSent" and par.get("type") in SHOT_NET and par.get("loaderId"):
                    flight.setdefault(par.get("requestId"), time.time())   # (a redirect keeps its id: the same request)
                elif meth in ("Network.loadingFinished", "Network.loadingFailed"):
                    flight.pop(par.get("requestId"), None)

            def busy():                                      # (one in flight longer than SHOT_NET_OLD_S is not waited for)
                now = time.time()
                return sum(1 for t0 in flight.values() if now - t0 < SHOT_NET_OLD_S)

            def cdp(method, sid=None, timeout=30, **params):
                seq[0] += 1
                ws.send(json.dumps({"id": seq[0], "method": method, "params": params, **({"sessionId": sid} if sid else {})}))
                end = time.time() + timeout
                while True:
                    m = json.loads(ws.recv(timeout=max(0.05, end - time.time())))
                    if m.get("id") == seq[0]:
                        if "error" in m:
                            raise RuntimeError(f"{method}: {m['error'].get('message')}")
                        return m.get("result") or {}
                    note(m)
            try:
                tid = cdp("Target.createTarget", url="about:blank", width=1920, height=height)["targetId"]
                sid = cdp("Target.attachToTarget", targetId=tid, flatten=True)["sessionId"]
                cdp("Emulation.setDeviceMetricsOverride", sid, width=1920, height=height, deviceScaleFactor=1, mobile=False)
                cdp("Page.enable", sid)
                cdp("Page.setBypassCSP", sid, enabled=True)  # (a strict page's own rules never block the hiding style)
                net = True
                try:
                    cdp("Network.enable", sid)               # (its requests: the wait lets its data come - 2026-11-12)
                except Exception:
                    net = False                              # (no network events: the wait never waits for a request)
                seen.clear()                                 # (only THIS page's load event counts, never about:blank's)
                flight.clear()
                if cdp("Page.navigate", sid, timeout=SHOT_LOAD_S + 10, url=url).get("errorText"):
                    return False
                end = time.time() + SHOT_LOAD_S
                while "Page.loadEventFired" not in seen and time.time() < end:
                    try:
                        note(json.loads(ws.recv(timeout=max(0.05, end - time.time()))))
                    except TimeoutError:
                        break
                why, look = _shot_wait(cdp, sid, busy if net else None)   # a page its scripts build: until it SHOWS its
                if why == "cap" and look and look[5]:        # content (2026-11-12) - its big first-screen picture never came
                    return False                             # (its posts are not shown): no screenshot, the shot gets a photo
                if out is not None and look:
                    out[:] = look
                time.sleep(SHOT_SETTLE_S)
                for _ in range(2):
                    cdp("Runtime.evaluate", sid, expression=_CONSENT_JS, returnByValue=True)
                    time.sleep(0.4)
                png = base64.b64decode(cdp("Page.captureScreenshot", sid, format="png")["data"])
                with open(dest, "wb") as f:
                    f.write(png)
                return True
            finally:
                with contextlib.suppress(Exception):
                    cdp("Browser.close", timeout=5)
    except Exception:
        return None
    finally:
        if p is not None:
            with contextlib.suppress(Exception):
                p.wait(5)
            if p.poll() is None:
                with contextlib.suppress(Exception):
                    p.kill()
                    p.wait(5)


def web_screenshot(url, dest, height=1080):
    """Full-HD screenshot of a web page with headless Chrome. Returns metadata or None. The site's cookie / consent notice is
    hidden first - never clicked (_shot_cdp); where Chrome's DevTools socket does not work it is taken the plain way (said once).
    No headless Chrome on this PC: None, said once a run (the shot then gets a photo - never silently). A capture that shows
    nothing below the site's bar (_shot_detail: blank, bars only, a loading screen) is no screenshot either."""
    import glob as _g
    exe = (_g.glob(os.path.join(CHROME, "*", "*", "chrome-headless-shell.exe")) or _g.glob(os.path.join(CHROME, "*", "*", "chrome-headless-shell")) or [None])[0]
    if not exe:
        if not _SHOT_NOCHROME:
            _SHOT_NOCHROME.append(1)
            netproxy.say(f"[fetch] website screenshots: no headless Chrome in {CHROME} - those shots get a photo instead "
                         "(the setup installs it: npx hyperframes browser ensure)")
        return None
    extra = netproxy.chrome_flags(url)                      # RONA_WEB_VIA_PROXY: Chrome through the proxy too (None = on, none saved)
    if extra is None:
        if not _SHOT_NOPROXY:
            _SHOT_NOPROXY.append(1)
            netproxy.say("[fetch] website screenshots: your footage web traffic goes only through your download proxies and none "
                         "is saved - those shots get a photo instead")
        return None
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
        if r.status_code != 200:
            return None
    except Exception:
        return None
    look = []                                                # (the wait's last look at the page: _shot_whole)
    done = _shot_cdp(exe, url, dest, height, extra, look)
    if done is False:                                        # (Chrome could not open the page - never its error page as a shot -
        return None                                          # or its big first-screen picture never came)
    if done is None:
        look.clear()                                         # (the plain way's capture is not the one the wait looked at)
        if not _SHOT_PLAIN:
            _SHOT_PLAIN.append(1)
            netproxy.say("[fetch] website screenshots: Chrome's DevTools connection did not work on this PC - they are taken the "
                         "plain way, so a site's cookie notice may show on them: look at those shots")
        subprocess.run([exe, "--headless", "--disable-gpu", "--hide-scrollbars", *_SHOT_FLAGS, *extra, f"--screenshot={os.path.abspath(dest)}",
                        f"--window-size=1920,{height}", "--virtual-time-budget=6000", url], capture_output=True, timeout=60)
    if not os.path.exists(dest):
        return None
    if _shot_detail(dest) < SHOT_DETAIL and not _shot_whole(look, height):   # a blank page, the site's bars over an empty
        _rm(dest)                                            # screen, a loading screen: no screenshot (the shot gets a photo) -
        return None                                          # never kept in the media folder
    return {"title": url, "url": url, "license": "web screenshot", "author": ""}


def _shot_whole(look, height):
    """the wait's last look (_SHOT_READY_JS' list) saw the WHOLE page on the capture, and the page is its own: its own text
    (SHOT_TEXT - never its bars), one screen high, no loading screen, no bot check. A short page with its content on top has
    little detail - info.cern.ch (a heading, a line and 4 links in its top 170 px) scored 0.012 - but it is the page (2026-11-12)"""
    return len(look) >= 10 and look[0] >= SHOT_TEXT and look[7] <= height and not look[8] and not look[9]


def _shot_detail(path):
    """how much of a capture shows something: the share of its 40 px tiles below the top 15 % (the site's bar) whose grey
    levels span more than 24 (text, edges, a photo's texture) - 0.0 when it cannot be read (SHOT_DETAIL, 2026-11-12)"""
    try:
        import numpy as np
        from PIL import Image
        with Image.open(path) as im:
            g = np.asarray(im.convert("L"), dtype=np.int16)
    except Exception:
        return 0.0
    g = g[int(g.shape[0] * 0.15):]
    h, w = g.shape[0] // 40 * 40, g.shape[1] // 40 * 40
    if not h or not w:
        return 0.0
    t = g[:h, :w].reshape(h // 40, 40, w // 40, 40)
    return float(((t.max(axis=(1, 3)) - t.min(axis=(1, 3))) > 24).mean())


_PHOTO_STOP = {"the", "and", "of", "a", "an", "in", "on", "at", "for", "to", "with", "from", "by", "photo", "image", "picture",
               "footage", "video", "stock", "broll", "roll", "drone", "aerial", "shot", "clip", "hd", "4k"}


_NAME_SKIP = {"mount", "mt", "lake", "river", "cape", "isle", "island", "fort", "saint", "st", "sea", "gulf", "bay", "port"}


def _pwords(s):
    return [w for w in re.findall(r"[^\W_]+", (s or "").lower()) if w not in _PHOTO_STOP and (len(w) > 1 or w.isdigit())]


def photo_subject_ok(subject, title, tags="", q=""):
    """A photo only counts if it shows the SUBJECT itself, not a namesake (a name can also be a place, a club, a street):
    the subject's name word (whole word), and - when the subject or the search query has more words - one of those too.
    A one-word subject searched with nothing else needs only its name."""
    t = set(_pwords(f"{title} {tags}"))
    sw = _pwords(subject)
    sw.sort(key=lambda w: w in _NAME_SKIP)                # "Mount Everest": the name is Everest, not Mount
    if not sw or sw[0] not in t:
        return False
    more = (set(sw[1:]) | set(_pwords(q))) - {sw[0]} - _NAME_SKIP   # "lake" alone tells no namesake apart
    two = [w for w in _pwords(subject) if w not in _NAME_SKIP]
    if len(two) == 2 and set(two) <= t:                  # a two-word name in the title: side by side, either order ("Francisco
        tl = _pwords(title)                              # Franco", "Franco, Francisco") - test 9 took "Boris, Franco Sá - Retrato
        if not any({tl[i], tl[i + 1]} == set(two) for i in range(len(tl) - 1)):   # do Conselheiro Francisco ..." as Franco
            return False
    return not more or bool(more & t)


def _subject_ok(subject, title, tags="", q=""):
    """photo_subject_ok for one subject, or for a list of names (the shot's own things, _shot_names): the photo names one of them"""
    if isinstance(subject, (list, tuple)):
        return any(photo_subject_ok(s, title, tags, q=q) for s in subject)
    return photo_subject_ok(subject, title, tags, q=q)


OV_TIMEOUT = 8               # Openverse's search answers in 1-2 s when it is up (it hung 25 s per photo query on 2026-10-30: 27 % of a run)
OV_OFF_S = 900               # ...after a timeout / no connection it is skipped this long (one [fetch] line), then tried again
_OV = {"until": 0.0, "said": False, "lock": threading.Lock()}


# (Muse autopilot, 2026-12-16, V0004 review: Ama Dablam and Annapurna photos on Machapuchare lines - "Annapurna, Nepal mountain"
# passed "Machapuchare Nepal mountain" on its two words 'nepal' + 'mountain') a photo search that NAMES a particular thing - a word
# capitalised in the search, or said capitalised mid-sentence over the shot - takes only a photo whose title / tags / description
# name it. Never a country or a state (a photo of the thing seldom says "Nepal"), a generic word (_SHOT_NAME_SKIP) or a short word
COMMON_LEAD = set(("this that these those there their then when where what which while after before during since until today "
                   "every some many most none nobody everyone people here once only even still just about over under into").split())
_SENT_START = re.compile(r"(?:^|[.!?:;\"\u201c]\s*)([A-Z][\w'-]*)")


def photo_names(query, line=""):
    """the particular things a photo search names (lower case, 4+ letters, no country / state / generic word) -> [] = none"""
    qws = re.findall(r"[A-Za-z][A-Za-z'-]+", query or "")
    lead = {m.group(1) for m in _SENT_START.finditer(line or "")}
    caps_all = {w.lower() for w in re.findall(r"[A-Z][a-z][\w'-]+", line or "")}
    caps_line = {w.lower() for w in re.findall(r"[A-Z][a-z][\w'-]+", line or "") if w not in lead}
    caps_line |= {w for w in caps_all if w not in COMMON_LEAD}   # (a name that opens its sentence: "Machapuchare rises ...")
    try:
        from studio import subjectpool as _SP
        big = _SP.gazetteer()["names"]
    except Exception:                                   # noqa: BLE001 - no gazetteer: no country / state is skipped
        big = set()
    out = []
    for w in qws:
        lw = w.lower().strip("'-")
        if len(lw) < 4 or lw in _SHOT_NAME_SKIP or lw in big or lw in out:
            continue
        if (w[:1].isupper() and (qws.index(w) > 0 or lw in caps_all)) or lw in caps_line:   # (a search's first word: a
            #                                                                 name only when the line says it capitalised too)
            out.append(lw)
    return out


def names_photo(names, text):
    """the photo's text names one of the search's particular things (photo_names) - or the search names none"""
    if not names:
        return True
    t = set(re.findall(r"[a-z0-9]+", (text or "").lower()))
    return any(n in t or n + "s" in t or n.rstrip("s") in t for n in names)


def openverse_image(query, dest, min_w=900, exclude=None, subject=None, line="", refuse=None, accept=None):
    """Real photo from Openverse (Flickr, Wikimedia...). Commercial use OK; 'no derivatives' licences are skipped
    because we crop and zoom. Returns metadata (with credit info) or None. Openverse down (a timeout / no connection): skipped for
    OV_OFF_S - None at once - said once (never for a search made while the key-log path could not be opened: bug mxcc6o42).
    refuse(title + tags) -> a reason = that result is skipped (the shot's place test).
    accept(dest, metadata) -> False (2026-12-02, THE BALANCE's planned photo; None = as before): its picture refused - the NEXT
    result, at most PHOTO_NEXT refused a search (as wiki_image)"""
    with _OV["lock"]:
        if time.time() < _OV["until"]:
            return None
    n0 = _keylog_n()                                    # (bug mxcc6o42, round 4: the key-log path's set-asides before the search)
    try:
        try:
            _ovp = {"q": query, "license_type": "commercial", "page_size": 20}
            if os.environ.get("RONA_OV_SOURCES"):       # (Muse autopilot, 2026-12-16) only the image hosts the machine may reach:
                _ovp["source"] = os.environ["RONA_OV_SOURCES"]   # Openverse's other providers (w.org, sketchfab.com,
            r = requests.get("https://api.openverse.org/v1/images/",   # museumsvictoria...) raised approval cards that timed out
                             params=_ovp,
                             headers={"User-Agent": "Rona/1.0"}, timeout=OV_TIMEOUT)
        except (requests.Timeout, requests.ConnectionError) as e:
            if _keylog_moved(n0):                       # (bug mxcc6o42, round 4) it ran while this program's key-log path could not
                return None                             #  be opened (set aside now): Openverse is not out - no 15-min skip, no line
            with _OV["lock"]:
                _OV["until"] = time.time() + OV_OFF_S
                said, _OV["said"] = _OV["said"], True
            if not said:
                netproxy.say(f"[fetch] the photo site Openverse is not answering ({type(e).__name__}) - skipping it for "
                             f"{OV_OFF_S // 60} min (Wikimedia and the other sources still look)")
            return None
        if r.status_code != 200:
            return None
        q_words = [w for w in re.split(r"\W+", query.lower()) if len(w) > 2]
        q_names = photo_names(query, line)                  # (Muse autopilot: the thing the search names - in the title / tags)
        left = PHOTO_NEXT                                   # (accept: the results a refused pick gives way to)
        for it in r.json().get("results", []):
            lic = (it.get("license") or "").lower()
            if "nd" in lic.split("-") or (it.get("width") or 0) < min_w:
                continue
            text = f"{it.get('title','')} {' '.join(t.get('name','') for t in it.get('tags') or [])}".lower()
            if q_words and sum(w in text for w in q_words) < min(2, len(q_words)):   # >=2 query words must really appear
                continue
            if not names_photo(q_names, f"{text} {it.get('description') or ''}"):
                continue
            if subject and not _subject_ok(subject, it.get("title") or "", " ".join(t.get("name", "") for t in it.get("tags") or []), q=query):
                continue
            if refuse is not None and refuse(f"{it.get('title') or ''} " + " ".join(t.get("name", "") for t in it.get("tags") or [])):
                continue
            url = it.get("url")
            if not url or (exclude and (it.get("foreign_landing_url") or url) in exclude):
                continue
            if _no_logo(f"{text} {url}", line):
                continue
            try:
                data = requests.get(url, headers={"User-Agent": "Rona/1.0"}, timeout=40).content
            except Exception:
                continue
            if len(data) < 60_000:
                continue
            _pic_out(dest, data)
            if _no_logo("", line, dest):
                continue
            out = {"title": it.get("title"), "url": it.get("foreign_landing_url") or url,
                   "license": f"CC {lic.upper()}", "author": it.get("creator") or ""}
            if accept is not None and not accept(dest, out):
                left -= 1                                   # (its picture refused: the next result - a few at most)
                if left <= 0:
                    return None
                continue
            return out
    except Exception:
        return None
    return None


STOCK_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "stock")
_STOCK_STOP = {"footage", "broll", "b-roll", "drone", "stock", "video", "clip", "shot", "the", "and", "with", "of", "a", "on", "in"}


def _stock_names(it, names):
    """a library/stock clip's words (its keywords + its file name) name one of these whole (every word of the name, a plural too)"""
    ws = {str(w).lower() for w in it.get("words") or []} | set(re.findall(r"[a-z0-9]+", str(it.get("file") or "").lower()))
    for n in names or ():
        nw = [w for w in re.findall(r"[a-z0-9]+", str(n).lower()) if len(w) > 1]
        if nw and all(w in ws or w + "s" in ws or (w.endswith("s") and w[:-1] in ws) for w in nw):
            return True
    return False


def local_stock(shot, dest, dur, used_stock, names=()):
    """Fallback: a clip from library/stock whose keywords overlap the shot's searches (stock.json, tools/import_stock.py).
    Needs >= 2 matching words (or 1 for a one-word query); each library clip is used at most twice per video. names = what the line
    itself names (Smart finder stage 5.4, Rona's literal rule - never a generic "could be a fit" clip of another thing): then
    only a clip whose words name one of them (_stock_names); a line that names nothing takes any clip, as before."""
    try:
        idx = json.load(open(os.path.join(STOCK_DIR, "stock.json")))
    except Exception:
        return None
    toks = set()
    for q in shot.get("queries", []) + [shot.get("must_show") or ""]:
        toks |= {t for t in re.findall(r"[a-z]+", q.lower()) if len(t) > 2 and t not in _STOCK_STOP}
    banned = set(shot.get("avoid_stock") or [])      # a redo: the library clip this shot was rejected with never comes back

    def choose(counts):                              # the best library clip still under its 2 uses (pure: run under the claims lock)
        best, score = None, 0
        for it in idx:
            if counts.get(it["file"], 0) >= 2 or it["file"] in banned or (names and not _stock_names(it, names)):
                continue
            sc = len(toks & set(it.get("words", [])))
            if sc > score:
                best, score = it, sc
        return best if best and score >= (1 if len(toks) <= 2 else 2) else None
    if isinstance(used_stock, Claims):               # a run's claims: picked + counted at once, the cut outside the lock
        best, n0 = used_stock.stock_pick(choose)
    else:
        best = choose(used_stock)
        n0 = used_stock.get(best["file"], 0) if best else 0
    if not best:
        return None
    src = os.path.join(STOCK_DIR, best["file"])
    try:
        w, h, d = _probe(src)
        start = 0.0 if not n0 else max(0.0, d - dur)      # second use: take the other end
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.2f}", "-i", src, "-t", f"{dur:.2f}", "-c", "copy", dest], check=True)
    except BaseException:
        if isinstance(used_stock, Claims):
            used_stock.stock_release(best["file"], n0)   # (bug mxcc6o42, round 6: the use it was - a start comes back as a start)
        raise
    if not isinstance(used_stock, Claims):
        used_stock[best["file"]] = used_stock.get(best["file"], 0) + 1
    return {"platform": "library", "title": best["file"], "kind": "video", "from": start, "to": start + dur,
            "stock_use": n0,                         # (round 6: which use this is - 0 the clip's start, 1 its end - Claims.stock_release)
            "query": " ".join(sorted(toks))[:80]}


# stock sites (watermarked previews), shops and fan-art / AI-art sites, matched on the HOST of the page / image (never a word in a
# path: "betsy", "the-amazon.html", m.media-amazon.com = IMDb's official stills, lexicanum): every web image (2026-10-28)
_WEB_SKIP_NAMES = re.compile(r"(^|\.)(shutterstock|alamy|gettyimages|istockphoto|dreamstime|123rf|depositphotos|vecteezy|freepik|"
                             r"pngtree|deviantart|artstation|pinterest|redbubble|teepublic|etsy|amazon|ebay|aliexpress)\.[a-z.]+$")
_WEB_SKIP_HOSTS = ("stock.adobe.com", "adobestock.com", "pinimg.com", "etsystatic.com", "ebayimg.com", "lexica.art", "civitai.com",
                   "nightcafe.studio", "playground.com", "openart.ai")
# commentary videos also skip social posts, wallpaper and toy / statue sites (fan art, edits, AI, merch - never an official panel)
_WEB_SKIP_FAN = ("reddit.com", "redd.it", "tumblr.com", "instagram.com", "cdninstagram.com", "x.com", "twitter.com", "twimg.com",
                 "facebook.com", "fbcdn.net", "tiktok.com", "wallpapers.com", "wallpapercave.com", "wallpaperaccess.com",
                 "wallpaperflare.com", "hdqwalls.com", "wallpaperbat.com", "wallhaven.cc", "sideshow.com", "hottoys.com.hk", "funko.com",
                 "lego.com", "cosplay.com")
# ... and try publisher / database hosts first (their panels / covers / stills are the official ones)
_WEB_PREFER = ("marvel.com", "dc.com", "comicvine.gamespot.com", "comics.org", "imdb.com", "media-amazon.com", "wikipedia.org",
               "wikimedia.org", "rockstargames.com", "media-rockstargames-com.akamaized.net")   # Rockstar's own screenshots first
               # (2026-11-07: a winning GTA 6 upload's stills are Rockstar's official screenshots - research/gta6_deeper/REPORT.md)
BING_GAP_S = 2.5             # gentle pacing: at least this long between two web image searches (one Bing search per query a run)
_BING = {"t": 0.0, "lock": threading.Lock(), "cache": {}}


def _host(x):
    from urllib.parse import urlparse
    try:
        return (urlparse(x or "").hostname or "").lower()
    except Exception:
        return ""


def _host_in(x, domains):
    h = _host(x)
    return bool(h) and any(h == d or h.endswith("." + d) for d in domains)


def _web_skip(page, url, fan=False):
    """the page or the image is on a stock / shop / AI-art site (fan=True: also social, wallpaper and toy sites)"""
    return any(_WEB_SKIP_NAMES.search(_host(x)) or _host_in(x, _WEB_SKIP_HOSTS + (_WEB_SKIP_FAN if fan else ())) for x in (page, url))


def _bing(query):
    """the Bing image results page of a query: once per query a run (cached), >= BING_GAP_S after the previous search"""
    with _BING["lock"]:
        if query in _BING["cache"]:
            return _BING["cache"][query]
        wait = BING_GAP_S - (time.time() - _BING["t"])
        if wait > 0:
            time.sleep(wait)
        try:
            r = requests.get("https://www.bing.com/images/search", params={"q": query, "qft": "+filterui:imagesize-large", "form": "IRFLTR"},
                             headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}, timeout=30)
        except Exception:
            return None
        finally:
            _BING["t"] = time.time()
        if r.status_code != 200:
            return None
        if len(_BING["cache"]) > 300:
            _BING["cache"].clear()
        _BING["cache"][query] = r.text
        return r.text


def web_image(query, dest, subject=None, exclude=None, min_w=1000, words=None, portrait=False, line="", log=None, accept=None):
    """Any-license photo from a web image search (plan "any_license": true). Landscape, >= min_w px,
    and the result title must name the subject. words = name words of the work / character (a commentary video: min(2, n) of them
    as whole words in the title / page / url, instead of the subject; no fan art / AI / toy / cosplay / wallpaper / edit word
    there - a page word (a wiki's episode, a review, news) never refuses its picture: commentary.img_not_work -, no social /
    wallpaper / toy site; any other web page, publisher / database hosts first); portrait=True also takes comic covers /
    pages (>= 900 px tall), drawn as a card on a blurred copy (sources.json "portrait"). Stock-watermark, shop and AI-art sites
    are skipped (by host). A query naming a numbered work (GTA 6, Spider-Man 2, Episode IV) never takes a result whose title /
    page / url names ANOTHER number of it (the GTA 5 cover: commentary.other_part) - log(source, reason) names each one
    (rejected.jsonl). accept(dest, metadata) -> False (2026-12-02, THE BALANCE's planned photo; None = as before): its picture
    refused - the NEXT result, at most PHOTO_NEXT refused a search (as wiki_image)."""
    from PIL import Image
    import html as _h
    page_text = _bing(query)
    if page_text is None:
        return None
    subj = (subject or "").lower().split(" ")[0]
    metas = []
    for m in re.finditer(r'm="(\{[^"]+\})"', page_text):
        try:
            metas.append(json.loads(_h.unescape(m.group(1))))
        except Exception:
            continue
    fan = words is not None                                # commentary (a query of only STOP words too: [] = no name filter)
    if fan:                                                # the publisher's / a database's own pictures first
        metas.sort(key=lambda mt: not (_host_in(mt.get("purl"), _WEB_PREFER) or _host_in(mt.get("murl"), _WEB_PREFER)))
    left = PHOTO_NEXT                                      # (accept: the results a refused pick gives way to)
    for meta in metas:
        url, title, page = meta.get("murl"), meta.get("t") or "", meta.get("purl") or ""
        if not url or (exclude and url in exclude):
            continue
        hay = (title + " " + page + " " + url).lower()
        if subj and subj not in hay:
            continue
        # (2026-11-17 15:45: a commentary video's stills from ANY web page - a page word - "Episode 167", "Review" - never refuses
        # its picture: img_not_work; the publisher's / a database's own first, sorted above)
        if fan and (not CM.names_in(words, hay) or CM.fan_img(hay, words) or CM.img_not_work(title, " ".join(words))):
            continue
        if _web_skip(page, url, fan=fan):
            continue
        why = CM.other_part(query, f"{title} {page} {url}")
        if why:                                            # another game / film / issue of the series (a GTA 5 cover for a GTA 6
            if log:                                        # line, 2026-11-07): never, even when no other result is left
                with contextlib.suppress(Exception):       # (the note never stops the search)
                    log(f"{title[:100]} [{page or url}]", f"web image of another part of the series: {why}")
            continue
        if not fan and _no_logo(f"{title} {page} {url}", line):
            continue                                       # (commentary: a comic cover / panel IS flat colour and has its logo)
        try:
            from studio import photodl                     # Wikimedia / Flickr: the tool's own User-Agent (a bare "Mozilla/5.0" gets
            b = requests.get(url, timeout=25, headers={"User-Agent": photodl.ua_for(url)})   # 429 / refused); other hosts as before
            if b.status_code != 200 or len(b.content) < 40000:
                continue
            import io as _io
            with Image.open(_io.BytesIO(b.content)) as im:       # decode in memory: no open file handle on Windows
                w, h = im.size
                tall = w / max(h, 1) < 1.2
                if (w < min_w or tall) and not (portrait and h >= 900 and w >= 560):
                    continue
                _pic_out(dest, im=im.convert("RGB"))
        except PermissionError:                              # (the shot's picture file held by another program past LOCK_WAIT_S:
            netproxy.say(f"[fetch]    {LOCKED} ({os.path.basename(dest)})")   # the next result would meet it too - no web
            return None                                      # photo for this shot, it goes on)
        except Exception:
            if os.path.exists(dest):
                _rm(dest)                                    # (held by another program: retried, never raised here)
            continue
        if not fan and _no_logo("", line, dest):
            continue
        out = {"title": title[:120], "url": url, "page": page, "author": page.split("/")[2] if page.count("/") > 2 else "",
               "license": "unknown (any-license mode)", **({"portrait": True} if tall else {})}
        if accept is not None and not accept(dest, out):
            left -= 1                                      # (its picture refused: the next result - a few at most)
            if left <= 0:
                return None
            continue
        return out
    return None


# ---------------------------------------------------------------- several download lanes: the searches run ahead on the free ones
SEARCH_GAP_S = 4.0           # YouTube throttles fast search bursts (returns empty lists): this long before every search on one IP


class _Ahead:
    """Several download lanes (studio.netproxy, e.g. the member's home internet + a proxy): the searches this run is SURE to make
    - the first query of every video shot that goes to YouTube - run ahead, in shot order, on the other lanes that are free right
    now (it never waits for one: another video's lane stays with it). Each lane keeps SEARCH_GAP_S before every search and searches
    without cookies.txt / the Chrome login (one Google login on two IPs at once looks stolen; an AdsPower download account's own
    cookies ride on their lane). The shot loop stays single-threaded and takes the results in shot order: a search in progress is
    waited for, one not started yet is made by the run's own lane exactly as before, and so is every later query (running those
    ahead would add searches a one-lane run never makes); a search done ahead also serves a later shot with the same words. A lane
    that fails (proxy down, bot check, any error, two empty lists in a row) stops and leaves its searches to the run's own lane; a
    lane another video waits for is given back after its search.
    0-1 lane: never started - the run is exactly as before."""

    def __init__(self, keys, what, found=None):
        self.q = list(keys)                                     # (shot index, (query, cc)) of each sure shot, in shot order
        self.total, self.what = len({k for _, k in keys}), what
        self.found = found                                      # the run's search memory (_Found): a search it answers is not made
        self.res, self.busy, self.log = {}, {}, []              # key -> (hits, lane n); key -> lane n now; (lane n, key, t0, t1, ok)
        self.cv, self.halt = threading.Condition(), threading.Event()
        self.workers, self.used = [], 0
        self.opener = threading.Thread(target=self._open, daemon=True, name="search-ahead")

    @classmethod
    def start(cls, keys, what, found=None):
        """None (nothing changes) with 0-1 lane or nothing to search ahead"""
        if not keys or len(netproxy.lanes()) < 2:
            return None
        a = cls(keys, what, found)
        a.opener.start()
        return a

    def _open(self):
        """the lanes free right now (never waits), one searcher thread each"""
        try:
            n = min(len(self.q), len(netproxy.lanes()) - 1)
            got = [l for l in (netproxy.take(n, self.what, timeout=0, tell=lambda *a: None,
                                             pick=lambda l: not (l["proxy"] and netproxy._down(l["proxy"]))) if n > 0 else [])
                   if l["locked"]]
        except Exception as e:                                  # never a traceback: the run's own lane simply searches as before
            netproxy.say(f"[lanes] the searches stay on this run's lane ({netproxy.scrub(e)[:80]})")
            return
        if self.halt.is_set():                                  # the shot loop is over already
            for l in got:
                netproxy.release(l)
            return
        if got:
            netproxy.say(f"[lanes] {self.total} footage searches run ahead on " + ", ".join(f"lane {l['n']} ({l['label']})" for l in got)
                         + " - the shots and their downloads stay on this run's lane")
        for l in got:
            t = threading.Thread(target=self._run, args=(l,), daemon=True, name=f"search-lane-{l['n']}")
            self.workers.append(t)
            t.start()

    def _run(self, lane):
        tag, empty = f"[lanes] lane {lane['n']}", 0
        try:
            with netproxy.using(lane, what=self.what):
                while not self.halt.wait(SEARCH_GAP_S):         # this lane's own spacing, before every search
                    if not self.q or netproxy.check():          # nothing left / its proxy is down (said once): the run's lane does the rest
                        return
                    from studio import teamflag                 # Team mode: no search while the team's YouTube turn is fenced or
                    teamflag.yt_check()                         # lost (it waits here; FenceLost after REGAIN_MAX_S ends this lane)
                    if self.halt.is_set():
                        return
                    with self.cv:
                        key = None
                        while self.q and key is None:
                            key = self.q.pop(0)[1]
                            if (key in self.res or key in self.busy     # a later shot with the same search: searched once
                                    or (self.found is not None and (self.found.has(key)        # (the run's memory has it
                                                                    or self.found.dead_now("youtube", key[0])))):   # / skips it)
                                key = None
                        if key is None:
                            return
                        self.busy[key] = lane["n"]
                    hits, err, t0, how = None, None, time.time(), ""
                    try:
                        hits = _yt_search(key[0], SEARCH_HITS, cc=key[1], own_login=False)   # (gap 16: the shot loop's own size)
                        how = _login_words(own_login=False)     # (2026-11-15: ITS login - the note on hits without channel names)
                    except Exception as e:
                        err = e
                    finally:
                        with self.cv:
                            self.busy.pop(key, None)
                            if hits:
                                self.res[key] = (hits, lane["n"], how)
                            self.log.append((lane["n"], key, t0, time.time(), bool(hits)))
                            self.cv.notify_all()
                    if err is not None:
                        netproxy.say(f"{tag}: a search failed ({netproxy.explain(err, 80)}) - this run's own lane does the rest")
                        netproxy.hint_once(err, f"{tag}: ")     # a block on a lane that shares its login: ONE hint per run
                        return
                    empty = 0 if hits else empty + 1
                    if empty >= 2:
                        netproxy.say(f"{tag}: YouTube answered two searches with nothing - this run's own lane does the rest")
                        return
                    if netproxy.others_waiting():               # another video waits for a download lane: give this one back
                        netproxy.say(f"{tag}: another video is waiting for a download lane - lane {lane['n']} goes to it")
                        return
        except Exception as e:                                  # never a traceback: the run's own lane does the rest
            netproxy.say(f"{tag}: stopped searching ahead ({netproxy.explain(e, 80)}) - this run's own lane does the rest")
        finally:
            netproxy.release(lane)

    def result(self, si, key):
        """for the shot loop, in shot order (shot index si): the hits searched ahead for key (waits while a lane is searching it),
        or None = search it on the run's own lane as before (not started yet, failed, empty, or not one of the searches run ahead)"""
        with self.cv:
            if (si, key) in self.q:
                self.q.remove((si, key))                # not started: this shot searches it itself (a later shot keeps its place)
            while key in self.busy:
                self.cv.wait(1.0)
            hit = self.res.get(key)
        if hit:
            self.used += 1
            return hit[0]
        return None

    def came(self, key):
        """how the hits searched ahead for key were searched, in words: the lane and ITS login (2026-11-15 review: the run's note on
        hits without channel names named the shot lane's login for them) - None = not searched ahead"""
        with self.cv:
            hit = self.res.get(key)
        return f"searched ahead on lane {hit[1]}, {hit[2]}" if hit else None

    def forget(self, si, key):
        """the run's search memory answered this shot's search: it is not searched ahead for it (a later shot keeps its place)"""
        with self.cv:
            if (si, key) in self.q:
                self.q.remove((si, key))

    def stop(self):
        """the shot loop is over (or its own lane needs a free lane to swap to): searches not started are dropped and the lanes
        given back -> True when a searcher still held one"""
        self.halt.set()
        with self.cv:
            self.q.clear()
            self.cv.notify_all()
        self.opener.join(30)
        held = [t for t in self.workers if t.is_alive()]
        for t in held:
            t.join(60)
        return bool(held)

    def summary(self):
        ok = sum(1 for x in self.log if x[4])
        return f"[lanes] {ok} searches ran ahead on other lanes - {self.used} of the shots' searches came ready from them"


RUN_MEMORY = True            # the run's search memory (_Found): False (or RONA_FETCH_MEMORY=0 in .env / the environment) = off
SEARCH_KEEP_S = 3 * 86400    # searches.json: a project's saved searches older than this are searched again (YouTube moves on)
SUBJ_DEAD_N = 8              # a subject whose last 8 different searches (of one kind) found nothing, and never gave a clip /
SUBJ_PROBE_EVERY = 5         # picture this run, is skipped - every 5th shot still tries it once (a probe that can switch it back on)
_SUBJ_KIND = {               # what a kind of subject search is called in the log: (searches, nothing found)
    "youtube": ("YouTube searches", "no usable video"),
    "photo": ("photo searches (Openverse / web / Commons)", "no photo"),
    "commons": ("Commons image searches", "no image"),
    "web": ("web image searches", "no picture"),
}


def _memory_on():
    return RUN_MEMORY and (netproxy._get("RONA_FETCH_MEMORY") or "1").strip() != "0"


class _Found:
    """the run's search memory, shared by every lane (and _Ahead), ONE leaf lock (nothing slow inside):
    1. the hits of each YouTube search (query, Creative Commons only?) - a shot asking the same search again takes them from here:
       no request, no SEARCH_GAP_S. Only hits that came back (an empty list may be YouTube throttling: searched again). The
       shot's own filters still run on them (length, title, subject, slides earlier), so a pick is as strict as a new search's.
       Saved to the project's searches.json by the main thread only (a resumed run / a redo reuses them, up to SEARCH_KEEP_S old).
    2. dead subjects: a subject ('Nordhavn 46') whose last SUBJ_DEAD_N different searches of one kind (YouTube, its photo, Commons,
       web images) found nothing - and that never gave a clip / picture this run - is skipped for that kind; every
       SUBJ_PROBE_EVERY-th shot it reaches still tries it once. The first clip / picture from it switches the rule off for good,
       a probe that finds something switches it off until the next streak. Said once in the log.
    on=False (RUN_MEMORY / RONA_FETCH_MEMORY=0): remembers nothing, skips nothing - the run as before."""
    KEEP = ("id", "title", "duration", "channel", "uploader", "channel_is_verified",   # what the shot code reads of a hit
            "description",       # (footage round 3, gap 2(c): the search's free snippet - the namesake rule reads it before any try)
            "channel_id", "uploader_id")   # (2026-11-15, bug mwgsmu8p: a hit with no channel name is named by its channel id)

    def __init__(self, on=True, subject="", path=None):
        self.on, self.subject, self.path = on, subject, path
        self.word = subject.lower().split(" ")[0] if subject else ""   # a subject search names it (cx.subj_word)
        self.lk = threading.Lock()
        self.res, self.dirty, self.used = {}, False, 0      # (query, cc) -> (when, [hits]); new since the last save; served
        self.subj = {}                                      # kind -> its counters (_s)

    @classmethod
    def load(cls, path, subject=""):
        """the project's saved searches (searches.json) younger than SEARCH_KEEP_S; a missing / broken file = none"""
        f = cls(_memory_on(), subject, path)
        if not f.on or not path or not os.path.exists(path):
            return f
        try:
            with open(path, encoding="utf-8") as fh:
                d = json.load(fh)
            now = time.time()
            for e in d.get("searches") or []:
                if now - float(e.get("t") or 0) <= SEARCH_KEEP_S and e.get("hits") and isinstance(e.get("q"), str):
                    f.res[(e["q"], bool(e.get("cc")))] = (float(e["t"]), [{k: h.get(k) for k in cls.KEEP if k in h}
                                                                         for h in e["hits"] if isinstance(h, dict)])
        except (OSError, ValueError, TypeError, AttributeError):
            f.res = {}
        return f

    def has(self, key):
        if not self.on:
            return False
        with self.lk:
            return key in self.res

    def get(self, key):
        """copies of a search's remembered hits, or None = search it"""
        if not self.on:
            return None
        with self.lk:
            v = self.res.get(key)
            if v is None:
                return None
            self.used += 1
            return [dict(h) for h in v[1]]

    def put(self, key, hits):
        """a search's hits (never an empty list: maybe throttling - the next shot searches again)"""
        if not self.on or not hits:
            return
        keep = [{k: h.get(k) for k in self.KEEP if k in h} for h in hits if isinstance(h, dict)]
        with self.lk:
            if key not in self.res and keep:
                self.res[key], self.dirty = (time.time(), keep), True

    def save(self):
        """searches.json, atomically (the main thread only, like sources.json; nothing new = nothing written)"""
        if not self.on or not self.path:
            return
        with self.lk:
            if not self.dirty:
                return
            out = [{"q": k[0], "cc": k[1], "t": round(v[0]), "hits": v[1]} for k, v in self.res.items()]
            self.dirty = False
        keep = {}                                           # (batch 12: the subject films' hits - subject_films wrote them)
        with contextlib.suppress(OSError, ValueError, TypeError, AttributeError):
            with open(self.path, encoding="utf-8") as fh:
                old = json.load(fh)
            keep = {"subject_films": old["subject_films"]} if isinstance(old, dict) and old.get("subject_films") else {}
        tmp = f"{self.path}.{os.getpid()}.tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"searches": out, **keep}, f, ensure_ascii=False)
            for i in range(10):
                try:
                    os.replace(tmp, self.path)
                    return
                except PermissionError:                     # (Windows: another program has it open - retried, then next time)
                    time.sleep(0.1)
            with self.lk:
                self.dirty = True                           # not saved: the next save tries again
        except OSError:
            pass
        finally:
            with contextlib.suppress(OSError):              # never a stray searches.json.<pid>.tmp in the project folder
                os.remove(tmp)
        with self.lk:
            self.dirty = True                               # not swapped: the next save tries again

    def dead_now(self, kind, q):
        """a subject search of this kind would be skipped right now (no probe used up: _Ahead asks this)"""
        if not self.on or not self.word or self.word not in (q or "").lower():
            return False
        with self.lk:
            s = self.subj.get(kind)
            return bool(s and not s["oks"] and s["streak"] >= SUBJ_DEAD_N)

    def _s(self, kind):
        return self.subj.setdefault(kind, {"seen": set(), "streak": 0, "oks": 0, "n": 0, "shots": {}, "said": False})

    def skip(self, kind, sid):
        """a subject search of this kind for shot sid -> (skip it?, what to say): "" / "first" (the rule's first skip: said once)
        / "probe" (this shot tries it once more)"""
        if not self.on:
            return False, ""
        with self.lk:
            s = self._s(kind)
            if s["oks"] or s["streak"] < SUBJ_DEAD_N:
                return False, ""
            if sid not in s["shots"]:                       # every SUBJ_PROBE_EVERY-th shot it reaches tries one search of it
                s["n"] += 1
                s["shots"][sid] = s["n"] % SUBJ_PROBE_EVERY == 0
            if s["shots"][sid]:
                s["shots"][sid] = False                     # (one search: the probe)
                return False, "probe"
            first, s["said"] = not s["said"], True
            return True, "first" if first else ""

    def note(self, kind, key, got):
        """a subject search's outcome (got = it found something usable); each different search counts once -> True when it
        switched a dead subject back on"""
        if not self.on:
            return False
        with self.lk:
            s = self._s(kind)
            if s["oks"]:
                return False
            if got:
                was, s["streak"] = s["streak"] >= SUBJ_DEAD_N, 0
                s["said"] = False if was else s["said"]
                return was
            if key not in s["seen"]:
                s["seen"].add(key)
                s["streak"] += 1
            return False

    def ok(self, kind):
        """a clip / picture came from a subject search: never skipped again this run -> True when it had been skipped"""
        if not self.on:
            return False
        with self.lk:
            s = self._s(kind)
            s["oks"] += 1
            return s["oks"] == 1 and s["streak"] >= SUBJ_DEAD_N

    def dead_line(self, kind, how):
        """the plain-English line for the log (said once / when it switches back on)"""
        what, none = _SUBJ_KIND[kind]
        if how == "first":
            return (f"[fetch] the last {SUBJ_DEAD_N} {what} naming '{self.subject}' found {none} and none gave a clip or picture "
                    f"this run - they are skipped from now on (every {SUBJ_PROBE_EVERY}th shot still tries one); the shots' other "
                    f"queries and sources go on")
        return f"[fetch] {what} naming '{self.subject}' found something again - they run as usual for the rest of this run"


def _yt_down(ahead):
    """netproxy.check() for the shot loop ('' = go on). A dead lane is swapped for a free one: with searches running ahead, their
    lanes are given back first so the swap can take one."""
    why = netproxy.check()
    if why and ahead and ahead.stop():
        why = netproxy.check()
    return why


_W = threading.local()       # .lane = True in a lane worker of a several-lane run (its lines name the lane), .key = its first lane n
_SEARCH_T = {}               # several lanes: lane id -> when its last search started (SEARCH_GAP_S apart on one IP, after a swap too)


def _line(sid, msg):
    """one [fetch] line, flushed at once (several lanes print at once; the page's log keeps every line that starts this way);
    several lanes: "[fetch] shot 4 (lane 2): ..." """
    tag = f" (lane {_lane_n()})" if getattr(_W, "lane", False) and netproxy._cur() else ""
    netproxy.say(f"[fetch] shot {sid}{tag}: {msg}")


def _lane_n():
    ln = netproxy._cur()
    return ln["n"] if ln else 1


def _yt_off():
    """YouTube is skipped: for the rest of this run (bot checks), or for HOME_SLOW_S (the home internet is throttled) - said once
    when it happened. Several lanes: on this thread's lane (its own bot-check count). One lane: a proxy lane whose own YouTube login
    was refreshed since it hit the limit (another file) gets YouTube back"""
    if not _LM["on"] and _BOT["n"] >= BOT_LIMIT and _BOT.get("hash") is not None:
        ck = (netproxy._cur() or {}).get("cookies") or ""
        h = netproxy.login_hash(ck) if ck else ""
        if h and h != _BOT["hash"] and not netproxy._is_home(ck):
            _BOT["n"], _BOT["hash"] = 0, None
            _LOGIN_BAD.pop(f"lane:{_lid()}", None); _DEAD_H.pop(f"lane:{_lid()}", None)
            netproxy.say("[fetch] the proxy's YouTube login was refreshed - YouTube is back on for this run")
    return _bot_n() >= _bot_limit() or bool(_home_slow())


def _search_gap():
    """several lanes: wait until SEARCH_GAP_S passed since the last search on this thread's lane (its IP), then count this one"""
    lid = _lid()
    while True:
        with _STATE_LOCK:
            now = time.monotonic()                                        # (monotonic: a clock set back never stalls it)
            wait = min(SEARCH_GAP_S, _SEARCH_T.setdefault(lid, now) + SEARCH_GAP_S - now)   # a lane's first search waits the gap
            if wait <= 0:
                _SEARCH_T[lid] = now
                return
        time.sleep(wait)


RIDE_POLL_S = 2.0            # several lanes: how often a lane worker looks whether another job still rides its IP
RIDE_MAX_S = 600.0           # ... and how long it waits at most: a mark nothing removes never holds a shot (and the run) for hours


def _ride_wait():
    """several lanes: another job rides this lane's IP without its lock (netproxy.riders: a link download, the comment miner or the
    Script Reaper found every lane busy) - this lane's next YouTube call waits until it is done (one job per IP), said once"""
    lid, said, t0 = _lid(), False, time.time()
    while lid:
        who = netproxy.riders(lid)
        if not who:
            return
        if not said:
            netproxy.say(f"[fetch] lane {_lane_n()} waits: {who[0]} uses this IP right now (one job per IP)")
            said = True
        if time.time() - t0 > RIDE_MAX_S:
            netproxy.say(f"[fetch] lane {_lane_n()}: still marked busy after {RIDE_MAX_S / 60:.0f} min - going on")
            return
        time.sleep(RIDE_POLL_S)


_GATE = threading.Lock()     # the picture checks (SigLIP / the slide test): one at a time - several lanes share one model / GPU


def _gate(fn, *a):
    with _GATE:
        return fn(*a)


class _Live:
    """the footage bar of the page (and progress.json) WHILE a shot is sourced: "3/11 shots - shot 4: clip 2/8 downloading 40 % at
    2,950 KiB/s", at most every LIVE_S (each detail is a line in the page's log), never backwards. A finished shot prints the
    usual [progress] line (every shot: 11 shots used to show 1/11, 3/11, ... - the 10 % step skipped every other one); a shot that
    is skipped (a card, footage already there, not in a redo) writes nothing - the next line carries the count. n = the shots this
    run counts (a redo: only the redone ones). Several lanes: one detail per lane ("lane 1: shot 4 ...; lane 2: shot 5 ..."),
    the bar counts the finished shots plus the part of each shot in progress."""
    LIVE_S = 15

    def __init__(self, slug, n):
        self.slug, self.n, self.done, self.pct, self.t = slug, max(n, 1), 0, 0.0, 0.0
        self.lk, self.bits = threading.RLock(), {}         # lane key -> (what its shot is doing, how far that shot is)

    def _set(self, pct, detail, quiet=True):
        from studio import progress
        with self.lk:
            self.pct = max(self.pct, min(pct, 99.0 if self.done < self.n else 100.0))
            self.t = time.time()
            progress.set(self.slug, "footage", self.pct, detail, quiet=quiet)
            _NOW.update(doing=detail, done=self.done, n=self.n)     # (the run's journal: its last sign of life)

    def start(self):
        self._set(0, f"0/{self.n} shots", quiet=False)

    def shot_done(self, k, loud=True):
        """k counted shots are finished; loud=False (the shot was skipped): nothing is written (a redo of 1 shot in a 61-shot plan
        printed 62 lines in one second)"""
        with self.lk:
            self.done = k
            if loud:
                self._set(100.0 * k / self.n, f"{k}/{self.n} shots", quiet=False)
            else:                                       # (the journal's count: a resumed run's pace starts after its skips)
                _NOW["done"], _NOW["n"] = k, self.n

    def idle(self):
        """several lanes: this lane's shot is over - its detail leaves the bar"""
        with self.lk:
            self.bits.pop(getattr(_W, "key", None), None)

    def note(self, si, sid, detail, frac=0.0, force=False):
        """si: kept for the callers; the bar counts self.done (the counted shots finished so far)"""
        with self.lk:
            lane = getattr(_W, "lane", False)
            if lane:
                self.bits[getattr(_W, "key", None)] = (f"shot {sid}: {detail}", min(max(frac, 0.0), 0.95))
            if not force and time.time() - self.t < self.LIVE_S:
                return
            if force and time.time() - self.t < 3:
                return                                     # never a burst of page log lines
            if lane:
                part = min(sum(b[1] for b in self.bits.values()), max(0.0, self.n - self.done - 0.05))
                self._set(100.0 * (self.done + part) / self.n, f"{self.done}/{self.n} shots - " +
                          "; ".join(f"lane {k}: {d}" for k, (d, _) in sorted(self.bits.items(), key=lambda x: str(x[0]))))
                return
            self._set(100.0 * (self.done + min(max(frac, 0.0), 0.95)) / self.n, f"{self.done}/{self.n} shots - shot {sid}: {detail}")


def _teller(live, si, sid, k, say):
    """a ytrange.Meter callback: the page's bar every LIVE_S, and a console line every 15 s while a piece is slow"""
    last = [time.time()]

    def tell(m):
        pct = f"{m.frac() * 100:.0f} %" if m.need else f"{m.got / 2 ** 20:.1f} MB"
        live.note(si, sid, f"clip {k}/{MAX_TRIES} downloading {pct} at {m.kibs():,.0f} KiB/s", (k - 1 + 0.5 * m.frac()) / MAX_TRIES)
        if time.time() - last[0] >= 15:
            last[0] = time.time()
            say(f"downloading {pct} of {m.need / 2 ** 20:.1f} MB at {m.kibs():,.0f} KiB/s ({m.secs:.0f} s so far)")
    return tell


# ---------------------------------------------------------------- what the shots of one run have taken (one leaf lock)
class _OwnedLock:
    """a Lock that knows which thread holds it (the self-test checks no download / cut / check runs while THIS thread holds it)"""

    def __init__(self):
        self._l, self.owner = threading.Lock(), None

    def __enter__(self):
        self._l.acquire()
        self.owner = threading.get_ident()
        return self

    def __exit__(self, *a):
        self.owner = None
        self._l.release()

    def locked(self):
        return self._l.locked()

    def mine(self):
        return self.owner == threading.get_ident()


# ---------------------------------------------------------------- one PICTURE, whatever its link (member report 2026-11-10)
# The Ediacaran sample's redo gave shot 14 Openverse's copy of the Field Museum diorama shot 11 showed from Commons (and earlier
# the refused paleo-art drawing came back the same way): the photo claim compared links. A picture is compared by its content: a
# 64-bit dHash (9x8 grey: is each pixel brighter than its right neighbour) - another size, compression or site gives the same bits.
# Measured on this PC's 1,597 pictures (every project's photos and subject pools): the 15 real repeats under another link / title /
# size 0-2 bits apart, every other pair of real photos 10+ (4,680 pairs of photos of one subject 14+ - two shots of one plane after
# one landing -, stills of one cockpit flight 10+); website screenshots of different pages 5-10 - never compared by picture.
PIC_BITS = 4                 # two pictures whose dHash differ in at most this many of 64 bits are ONE picture


def _dhash_px(px):
    """the 9x8 grey bytes of a picture -> its 64-bit dHash (each pixel brighter than its right neighbour), None if not 72 bytes"""
    if len(px) != 72:
        return None
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = (bits << 1) | (px[y * 9 + x] > px[y * 9 + x + 1])
    return bits


def _px9(im):
    from PIL import Image
    return im.convert("L").resize((9, 8), Image.LANCZOS).tobytes()


def pic_hash(path):
    """a picture's 64-bit dHash (int), None when it is not a readable picture (a fake test file, a video)"""
    try:
        from PIL import Image
        with Image.open(path) as im:
            im.draft("L", (64, 64))                       # (a JPEG decodes at 1/8 size: ~10 ms for a 2560 px photo)
            px = _px9(im)
    except Exception:                                    # noqa: BLE001 - no picture: compared by its link only
        return None
    return _dhash_px(px)


# footage round 3, C gap 4: a picture already on screen came back INSIDE another video's black bars (a pillarboxed photo with a
# Ken Burns move) - nothing compared a video clip by picture content. clip_pics hashes the picture between the bars (gate.
# inner_pictures: file_reason's 3 frames, from the frame memo - no new decode) with pic_hash's own dHash, so same_pic / Claims.pics
# compare it with every photo on screen (and a later photo with it). Known limit (scratch prototype): a zoom / pan that moved far
# from the picture's own framing differs by 5-12 bits on the later frames - the early frame catches a slow centred zoom (2-4 bits)
PIC_FLAT = 6.0               # an inside whose 9x8 grey spread is under this (dark / flat) is no picture: its dHash is noise
# (the code review of C gap 4: hashes that describe the box's SHAPE, not a picture - a centred body / glow on black, 0x0f in every
# row, and a plain ramp, all 0 / all 1. Jupiter, the Moon, a limb-darkened planet and a Gaussian glow all came out
# 0f0f0f0f0f0f0f0f, 0-1 bits apart, and a vignetted full-frame photo of something else too: never compared)
PIC_DEGEN = (0x0f0f0f0f0f0f0f0f, 0, (1 << 64) - 1)
PIC_CLIP = "clip"            # Claims.pics' kind of a used clip's inside (a subject-pool photo's: its file name; a search's: None)


def _pic_degen(h):
    """a dHash within 2 x PIC_BITS of one of PIC_DEGEN: the box's shape, never a picture of its own"""
    return any(bin(h ^ d).count("1") <= 2 * PIC_BITS for d in PIC_DEGEN)


def clip_pics(path):
    """the dHashes (ints) of the picture inside a clip's pillar- / letterbox bars - [] when it has none, its inside is flat or
    hashes like the box's shape (PIC_DEGEN), or its frames are not in the frame memo (the fetch's file_reason has just put
    them there)"""
    from studio import gate as G
    out = []
    try:
        for c in G.inner_pictures(path, decode=False):
            px = _px9(c)
            m = sum(px) / max(len(px), 1)
            if (sum((p - m) ** 2 for p in px) / max(len(px), 1)) ** 0.5 < PIC_FLAT:
                continue
            h = _dhash_px(px)
            if h is None or _pic_degen(h):
                continue                                  # (a planet / the Sun / a glow on black: every one hashes alike)
            if h not in out:
                out.append(h)
    except Exception:                                    # noqa: BLE001 - no picture read: the clip is not compared
        return []
    return out


def _hex_pics(xs):
    """an entry's "pics" (16-hex dHashes, clip_pics at its try) -> ints; anything else dropped (a PIC_DEGEN one too: a seeded list
    never carries the box's shape)"""
    out = []
    for x in xs if isinstance(xs, list) else ():
        try:
            h = int(x, 16)
        except (TypeError, ValueError):
            continue
        if 0 <= h < 1 << 64 and not _pic_degen(h):
            out.append(h)
    return out


def same_pic(a, b):
    """two dHashes (int, or the hex text sources / plan entries keep) of ONE picture"""
    try:
        a, b = (int(x, 16) if isinstance(x, str) else x for x in (a, b))
    except (TypeError, ValueError):
        return False
    return a is not None and b is not None and bin(a ^ b).count("1") <= PIC_BITS


class Claims:
    """what the shots of one run have taken: clip windows (max_uses, MIN_GAP_S on the timeline, no overlap), photos, library clips,
    and the videos left for the run (slides / stills). ONE leaf lock, never held for a download, a cut, a picture check or a file:
    a shot reserves its window before the download, gives it back when the clip is refused, keeps it when the clip is used (or held
    as the weak 'alt' clip). A shot's own reservations never block itself, so one lane picks exactly as the old loop did. pad =
    several lanes: + EXTRA s (the downloaded window a cut may still shift into) - two lanes never end on overlapping windows.
    root = the project folder: the pictures on screen are claimed by their content too (pic_hash)."""

    def __init__(self, reg, tl, pad=0.0, root=None):
        self.lock, self.pad, self.n = _OwnedLock(), pad, 0
        self.used, self.at, self.res = {}, {}, {}           # video -> committed [(from, to)] / [timeline s]; token -> reservation
        self.photos = {v.get("url") for v in reg.values() if v.get("kind") == "image"}
        self.mine = {}                                   # (War Tech round 3: shot id -> (url, dHash) it may take back - own())
        # (dHash, its subject-pool photo or None) of every picture on screen - never a website screenshot (pages look alike) - read
        # HERE, before any lane runs: a redo shot writes its new candidate over its own media/shot_<id>.jpg BEFORE it claims it, so
        # a read at the run's first claim took that candidate for the shot's old picture and refused it, and the refused old
        # picture was never known (the code review 2026-11-11: the Stargate redo's first photo claim). ~10 ms a picture: 1-1.5 s
        # for a Learjet video's 75-113 pictures, nothing for a first fetch
        self.pics = [(h, k) for h, k in ((pic_hash(os.path.join(root, v["file"])), v.get("pool")) for v in reg.values()
                                         if root and isinstance(v, dict) and v.get("kind") == "image" and v.get("file")
                                         and v.get("platform") != "web") if h is not None]
        # (footage round 3, C gap 4: + the pictures inside a used clip's black bars - its entry's "pics", hashed at its try: read
        # from sources.json, no clip decoded here - a frame of every clip would cost 15-40 s on a 100-shot project). Kept as
        # PIC_CLIP: a later photo is compared with them, a later clip's inside never is (pic_seen)
        self.pics += [(h, PIC_CLIP) for v in reg.values() if isinstance(v, dict) for h in _hex_pics(v.get("pics"))]
        self.stock, self.bad_vids = {}, {}                  # library file -> uses; video -> "slide" / "still" / "slide?"
        self.stock_free0 = set()                            # (bug mxcc6o42, rounds 5-6) library files whose START (the first use)
        #                                                     is free again while another shot holds their end: the next pick takes it
        # the reject memory (footage fetch speed): video -> what its checked moments showed (_seen_skip). RUN_MEMORY /
        # RONA_FETCH_MEMORY=0 = off: nothing kept, every moment downloaded as before
        self.seen, self.seen_on = {}, _memory_on()
        if root and self.seen_on:                           # footage round 3, gap 20: + the windows earlier runs refused for a cut /
            try:                                            # a talking head / their picture (rejected.jsonl "window" rows) - a
                self.seen = _seen_load(root)                # redo / a later fetch no longer downloads them again (the QA redos: 12
            except Exception:                               # of 159 downloads were windows the previous run had refused). Only
                self.seen = {}                              # a speed-up: a file it cannot read never stops the fetch
        for sid, s in reg.items():
            if s.get("platform") == "youtube":
                tk = s.get("take") if s.get("film") else None     # a subject film's take: the whole take stays used (reserve_take)
                win = (float(tk[0]), float(tk[1])) if isinstance(tk, (list, tuple)) and len(tk) == 2 else (s["from"], s["to"])
                tw = s.get("two") if isinstance(s.get("two"), dict) else None   # (a two-take not split yet: both pieces taken)
                if tw and isinstance(tw.get("from"), (int, float)) and isinstance(tw.get("to"), (int, float)):
                    win = (min(win[0], tw["from"]), max(win[1], tw["to"]))
                self.used.setdefault(s["id"], []).append(win)
                self.at.setdefault(s["id"], []).append(tl.get(str(sid), 0))
            if s.get("platform") == "library":
                self.stock[s["title"]] = self.stock.get(s["title"], 0) + 1

    def _wins(self, vid, own):
        """(windows, timeline s) of a video: committed + the other shots' reservations (call under the lock)"""
        w, t = list(self.used.get(vid, [])), list(self.at.get(vid, []))
        for r in self.res.values():
            if r["vid"] == vid and r["own"] != own:
                w.append(r["win"]); t.append(r["tl"])
        return w, t

    def free(self, own, vid, total, tl, avoid=()):
        """the old per-video test: under its max_uses, not avoided, never within MIN_GAP_S of the timeline"""
        with self.lock:
            w, t = self._wins(vid, own)
        return not (len(w) >= max_uses(total) or vid in avoid or any(abs(tl - x) < MIN_GAP_S for x in t))

    def taken(self, own, vid):
        with self.lock:
            return self._wins(vid, own)[0]

    def reserve(self, own, vid, total, start, dur, tl):
        """-> a token, or None when another shot took this video's last use / window / timeline slot meanwhile"""
        a, b = start, start + dur + self.pad
        with self.lock:
            w, t = self._wins(vid, own)
            if (len(w) >= max_uses(total) or any(abs(tl - x) < MIN_GAP_S for x in t)
                    or any(a < y + 2 and b > x - 2 for x, y in w)):
                return None
            self.n += 1
            self.res[self.n] = {"own": own, "vid": vid, "win": (a, b), "tl": tl, "total": total}
            return self.n

    def reserve_take(self, own, vid, a, b, tl, mine=None):
        """a take [a, b] of one of the subject's own films (fetch._film_pick) for shot `own` -> a token, or None: that take (any part
        of it) is used already, the film is on FILM_USES shots, or another of them is within FILM_GAP_S of this shot on the timeline
        (member report 2026-11-10: the subject's films are cut by take, never the same take twice, never two shots in a row).
        mine = ((a0, b0), tl0): a redo shot's OWN old take of this film (seeded from sources.json until a new clip wins - _redo_end)
        - it never counts toward FILM_USES nor FILM_GAP_S for that shot itself, but stays held (no new take overlaps it). Footage
        round 3, gap 21: the old take blocked every take of its film for its own shot (its own timeline second, 0 s away), so a
        take the review refused for one take's presenter / captions / another animal never gave way to the film's other takes"""
        with self.lock:
            w, t = self._wins(vid, own)
            cw, ct = list(w), list(t)                     # (the count / gap test's copies: the full w keeps the old take held)
            if mine:
                (ma, mb), mt = mine
                k = next((k for k, (x, y) in enumerate(cw) if abs(x - ma) < 0.01 and abs(y - mb) < 0.01), None)
                j = next((j for j, x in enumerate(ct) if abs(x - mt) < 0.01), None)
                if k is not None and j is not None:       # (one window and one second, as forget() frees them)
                    del cw[k]
                    del ct[j]
            if len(cw) >= FILM_USES or any(abs(tl - x) < FILM_GAP_S for x in ct) or any(a < y and b > x for x, y in w):
                return None
            self.n += 1
            self.res[self.n] = {"own": own, "vid": vid, "win": (a, b), "tl": tl, "total": 0}
            return self.n

    def move(self, tok, start, dur):
        """the clip was trimmed to its clean part: its window is final now"""
        with self.lock:
            if tok in self.res:
                self.res[tok]["win"] = (start, start + dur)

    def release(self, tok):
        if tok:
            with self.lock:
                self.res.pop(tok, None)

    def release_owner(self, own):
        """a shot that stops half-way (its lane stopped / an error): every window it held is free again"""
        with self.lock:
            for k in [k for k, r in self.res.items() if r["own"] == own]:
                del self.res[k]

    def commit(self, tok, start, end):
        """the clip is used: its window and timeline second count for every later shot"""
        with self.lock:
            r = self.res.pop(tok)
            self.used.setdefault(r["vid"], []).append((start, end)); self.at.setdefault(r["vid"], []).append(r["tl"])

    def hold_alt(self, tok):
        """the weak clip keeps its reservation until its shot ends (used: commit_alt, else release)"""
        return tok

    def commit_alt(self, tok, start, end):
        """the shot falls back to its weak clip -> True when it may (its video's cap and timeline gap checked again)"""
        with self.lock:
            r = self.res.pop(tok, None)
            if r is None:
                return False
            w, t = self._wins(r["vid"], r["own"])
            if len(w) >= max_uses(r["total"]) or any(abs(r["tl"] - x) < MIN_GAP_S for x in t):
                return False
            self.used.setdefault(r["vid"], []).append((start, end)); self.at.setdefault(r["vid"], []).append(r["tl"])
            return True

    def forget(self, vid, win, tl):
        """a redo shot got a NEW clip: its old clip's window and timeline second are free again (one of each). Until then they stay
        taken - the old clip can go back in place without ever doubling a window another shot took meanwhile"""
        with self.lock:
            if win in self.used.get(vid, []):
                self.used[vid].remove(win)
            if tl in self.at.get(vid, []):
                self.at[vid].remove(tl)

    def photo(self, url, path=None, pool=None):
        """claim a photo -> True when no shot of this run used it yet: its url, and its picture (path: the file - the same picture
        from another site / in another size is the same photo). pool = a subject-pool photo's own key: its uses are the pool's
        call (subjectpool.Pool: twice, 4+ shots apart) - only the same picture brought by a search (or another pool photo) refuses
        it, and a search never brings back a pool photo that is on screen"""
        h = pic_hash(path) if path else None             # (a file read: outside the lock)
        with self.lock:
            own = self._mine(path)                        # (War Tech round 3: an UNREAD redo target takes ITS picture back)
            if own and ((url and url == own[0]) or (h is not None and own[1] is not None and same_pic(h, own[1]))):
                self.photos.add(url)
                if h is not None:
                    self.pics.append((h, pool))
                return True
            if pool is None and url in self.photos:
                return False
            if h is not None and any(same_pic(h, x) and (pool is None or k != pool) for x, k in self.pics):
                return False
            self.photos.add(url)
            if h is not None:
                self.pics.append((h, pool))
            return True

    def unphoto(self, url, path=None):
        """(bug mxcc6o42, round 3) a searched photo whose shot is searched again in this run (fetch._keylog_give_back) gives its
        claim back: its url and its picture (one copy, never a subject-pool photo's key nor a clip's inside) - so that search may
        take it again. Never for a subject-pool photo: its url may be another shot's too, and its own key never refuses it. Only
        the exact picture (round 4): the give-back reads the same media file the claim read - a picture a few bits off may be
        another shot's claim, and stays"""
        h = pic_hash(path) if path else None             # (a file read: outside the lock)
        with self.lock:
            if url:
                self.photos.discard(url)
            if h is not None:
                i = next((i for i, (x, k) in enumerate(self.pics) if k is None and x == h), None)
                if i is not None:
                    del self.pics[i]

    def photo_snapshot(self, path=None):
        """the urls a search must not bring - path = the shot's own media file: an UNREAD redo target's own url is not among them
        (it may take it back whole: own)"""
        with self.lock:
            own = self._mine(path)
            return set(self.photos) - ({own[0]} if own and own[0] else set())

    def own(self, sid, url, h):
        """(War Tech round 3) an UNREAD redo target - its FILE was cut off, never its content: its url / picture stay taken for
        every OTHER shot of the run; only this shot may take them back (photo / photo_snapshot read the shot from its media path)"""
        with self.lock:
            self.mine[str(sid)] = (url, h)

    def _mine(self, path):
        m = re.match(r"shot_(\d+)[._]", os.path.basename(str(path or "")))
        return self.mine.get(m.group(1)) if m else None

    def pic_seen(self, hs):
        """footage round 3, C gap 4: one of these dHashes (a clip's inside its black bars, clip_pics) is a PHOTO on screen already
        - of any shot, a subject-pool photo included. Never another clip's inside (the code review: moving film inside bars - dark
        / centre-lit underwater scenes - gives near-constant dHash rows, so different scenes fell within PIC_BITS: a fish school
        under light rays vs a shark over sand 3 bits, 6 of 3081 pairs of 79 real underwater clips)"""
        if not hs:
            return False
        with self.lock:
            return any(same_pic(h, x) for h in hs for x, k in self.pics if k != PIC_CLIP)

    def pic_add(self, hs):
        """a clip with these pictures inside its bars is used: a later photo of the same picture is refused (kind PIC_CLIP, never a
        pool's key: any pool photo too - Claims.photo); a later clip's inside is not compared with them (pic_seen). Checked at the
        try, added at the commit: a photo and a pillarboxed clip of one picture taken in the same instant by two lanes is the
        accepted race (Claims.photo's own check-and-add is one step)"""
        if hs:
            with self.lock:
                self.pics += [(h, PIC_CLIP) for h in hs]

    def stock_pick(self, choose):
        """choose(counts) -> a library clip or None, picked and counted at once -> (clip, its uses before - 0 also when its START
        is free again while another shot holds its end: stock_release)"""
        with self.lock:
            best = choose(self.stock)
            if not best:
                return None, 0
            n0 = self.stock.get(best["file"], 0)
            self.stock[best["file"]] = n0 + 1
            if best["file"] in self.stock_free0:             # (bug mxcc6o42, round 5: local_stock cuts the start, never the held end)
                self.stock_free0.discard(best["file"])
                n0 = 0
            return best, n0

    def stock_release(self, f, use=None):
        """a library clip's use given back. use (bug mxcc6o42, rounds 4-6) = WHICH use the pick handed out - local_stock's
        "stock_use": 0 = the clip's START (its first use), 1 = its END (the next) -, never where the cut began (the second use of
        a clip no longer than its shot begins at 0.0 too). A START given back while another use is still counted is marked free:
        the next pick takes that start, never the end another shot holds (the same seconds twice); an END given back is simply
        the next pick's end. Every caller passes it (fetch._keylog_give_back, local_stock's failed cut, THE BALANCE's photo
        floor); None (an entry without it): the count only"""
        with self.lock:
            n = max(0, self.stock.get(f, 0) - 1)
            self.stock[f] = n
            if use == 0 and n:
                self.stock_free0.add(f)

    def bad(self, vid):
        with self.lock:
            return self.bad_vids.get(vid)

    def bad_snapshot(self):
        with self.lock:
            return dict(self.bad_vids)

    def set_bad(self, vid, v):
        with self.lock:
            self.bad_vids[vid] = v

    def seen_add(self, vid, rec):
        """keep what one checked moment of `vid` showed (a dict nobody changes afterwards; the newest SEEN_MAX per video)"""
        if not self.seen_on:
            return
        with self.lock:
            lst = self.seen.setdefault(vid, [])
            lst.append(rec)
            del lst[:-SEEN_MAX]

    def seen_get(self, vid):
        """a snapshot of the video's remembered moments (judged outside the lock: the picture re-check is slow work)"""
        if not self.seen_on:
            return []
        with self.lock:
            return list(self.seen.get(vid, ()))


# ---------------------------------------------------------------- the reject memory: a moment refused once is not downloaded again
SEEN_MAX = 32                # remembered moments per video (a picture one holds ~6 KB of frame embeddings)
SEEN_EDGE = 0.5              # a remembered sure cut counts for another window only this far inside it (its first frame is never
                             # judged, and a scan's edge frame may fall either side)


# footage round 3, gap 20: the memory outlives the process. A refused window's row in rejected.jsonl carries it ("window": _seen_row)
# and the next run's claims read it back (_seen_load) - zz-fl-stargate_redo3 shot 4 downloaded two windows the previous try had
# refused, and the QA redos 12 of 159. Bump SEEN_V whenever a check that makes these verdicts changes (HEAD_W / HEAD_AT, the
# clean_cuts thresholds, MONTAGE_RUN): an old row of another version is ignored, never trusted. EXTRA / SHORT_TAKE are not in it
# (the row keeps the window's own length).
SEEN_V = 1
SEEN_KINDS = ("cut", "face", "picture")      # the verdicts a row carries (a QR code / an overlay / a slide: other memories)


def _seen_rec(start, dur, verdict=None, bad=(), emb=None, **more):
    """one remembered moment: the try's (start, dur) - the exact window downloaded was start .. start+dur+EXTRA - its verdict
    ("cut" / "face" / "picture" / None = not refused there), its sure cut times (_sure_bad) as times in the VIDEO, and for a
    picture miss the frame embeddings the picture check judged (gate.clip_emb). more (footage round 3, gap 20; None = left out):
    long / have = a cut window's longest clean run and its length (s, _cut_pattern: the raw window's scan) - batch 14: ev / after
    = its cuts and where the last one ends (the rest of that scan: a remembered cut leads to the take _cut_next would), mont = the
    shot it was judged a montage for, ek = the picture's embeddings in the gate cache (gate.emb_key), old = read from an earlier run"""
    return {"start": round(start, 3), "dur": round(dur, 3), "verdict": verdict, "emb": emb,
            "bad": sorted({round(t, 3) for t in bad}), **{k: v for k, v in more.items() if v is not None}}


def _is_montage(cuts, dur):
    """a cut window's scan (_cut_pattern) says montage: 2+ cuts and no clean run of MONTAGE_RUN of the take (its other moments are
    cut the same way) - _cut_next's rule, and the per-shot verdict a later run keeps (gap 20)"""
    return bool(cuts) and cuts["events"] >= 2 and cuts["longest"] < MONTAGE_RUN * dur


def _seen_row(rec):
    """a remembered refusal -> the extra keys of its rejected.jsonl row ({"window": ...}), {} when nothing about it is worth a later
    run (not refused for a cut / a talking head / its picture; a picture miss whose embeddings are not in the gate cache: nothing
    to re-score). "window", not "win": the claims' reservations use "win" already"""
    if not rec or rec.get("verdict") not in SEEN_KINDS or (rec["verdict"] == "picture" and not rec.get("ek")):
        return {}
    from studio import gate as G
    w = {"s": rec["start"], "d": rec["dur"], "v": rec["verdict"], "bad": list(rec.get("bad") or ())}
    w.update({k: rec[k] for k in ("long", "have", "ev", "after", "mont", "ek") if rec.get(k) is not None})
    w["ver"] = f"{SEEN_V}/{G.EMB_VER}"
    return {"window": w}


def _seen_load(root):
    """<root>/rejected.jsonl -> {video: [remembered moments]} for a new run's claims (old=True; the newest SEEN_MAX per video). Only
    "<id>@<s>" rows with a "window" of this version (SEEN_V / gate.EMB_VER): a subject film's rows, the memory's own 'remembered'
    rows and the review redo's rows have none and drop out; a row that does not parse is skipped (a torn multi-byte title - two
    processes appending at once, a full disk - reads as U+FFFD, never a UnicodeDecodeError: a broken row is skipped, the rest read)"""
    from studio import gate as G
    out, ver = {}, f"{SEEN_V}/{G.EMB_VER}"
    try:
        fh = open(os.path.join(root, "rejected.jsonl"), encoding="utf-8", errors="replace")
    except OSError:
        return out
    num = lambda x: None if x is None else float(x)
    with fh:
        for ln in fh:
            try:
                r = json.loads(ln)
                w = r.get("window") if isinstance(r, dict) else None
                m = re.match(r"([A-Za-z0-9_-]{11})@\d", str(r.get("source") or "")) if isinstance(w, dict) else None
                if not m or w.get("ver") != ver or w.get("v") not in SEEN_KINDS:
                    continue
                ek = w.get("ek") if isinstance(w.get("ek"), str) else None
                if w["v"] == "picture" and not ek:
                    continue
                rec = _seen_rec(float(w["s"]), float(w["d"]), w["v"], [float(t) for t in w.get("bad") or ()],
                                long=num(w.get("long")), have=num(w.get("have")),
                                ev=None if w.get("ev") is None else int(w["ev"]), after=num(w.get("after")),
                                mont=None if w.get("mont") is None else str(w["mont"]), ek=ek, old=True)
            except (ValueError, TypeError, KeyError, AttributeError):
                continue
            lst = out.setdefault(m.group(1), [])
            lst.append(rec)
            del lst[:-SEEN_MAX]
    return out


def _seen_cuts(r, rel=(), have=0.0, start=None):
    """footage round 3, batch 14: a remembered CUT -> the scan _cut_next would read had the window been downloaded now
    (_cut_pattern's keys), {} = no scan kept / no cut placed (the clip check's own cut refusal: _cut_next(None) there too).
    r = the row of the exact window (its scan: "long" / "have" - and since batch 14 "ev" / "after"); r None = the sure cuts
    (rel: s past this window's start) of other windows inside this one, have = this window's length; r + start = a shorter take
    at `start` inside r's window (its cuts placed in this one, its clean runs no longer than r's). A row without "ev" / "after"
    (every row before batch 14): its sure cuts give the take right after the last one - the re-test's RDQa0okkpf0 @ 185.5 s,
    its sure cut at 195.15 s -> the take at 195 s, the one the live refusal led to on the first test day"""
    if r is not None and start is not None:
        cut = [b - start for b in r.get("bad") or ()]
        if r.get("after") is not None and (r.get("ev") or 0) >= 1:
            cut.append(r["start"] + float(r["after"]) - start)
        p = _cut_pattern(sorted({round(t, 3) for t in cut if 0.0 <= t <= have}), have)
        if not p["events"]:
            return {}
        if r.get("long") is not None:
            p["longest"] = min(p["longest"], round(float(r["long"]), 2))
        return p
    if r is None:
        p = _cut_pattern(list(rel), have)
        return p if p["events"] else {}
    if r.get("long") is None or r.get("have") is None:
        return {}
    have = float(r["have"])
    p = _cut_pattern(sorted({round(b - r["start"], 3) for b in r.get("bad") or () if 0.0 <= b - r["start"] <= have}), have)
    p["longest"] = round(float(r["long"]), 2)
    if r.get("after") is not None:
        p["after"] = round(float(r["after"]), 2)
    if r.get("ev") is not None:
        p["events"] = int(r["ev"])
    elif r.get("mont") is not None:                          # (a montage at this very length: _cut_next's "video" again)
        p["events"] = max(2, p["events"])
    return p


def _seen_skip(cl, vid, start, dur, wanted, alt0):
    """the reject memory, before a moment is downloaded (footage shots only - never commentary): -> (how, why, cuts) to skip it,
    how = "moment" (the next moment, like a cut / talking-head refusal) or "video" (the next video, like a picture miss), or None
    = download it as always; cuts (batch 14) = None when the verdict is no cut, else the remembered scan (_seen_cuts: a dict, or
    {} when none was kept) - a cut skip takes the live cut refusal's next step, _cut_next: the memory saves the download, it never
    changes which moment is tried next. Only when the download's verdict is CERTAIN to be a refusal again - skipping never accepts anything:
    - the exact window (same start and length) refused for a cut or a talking head: the same bytes, the same checks, the same no;
    - sure cuts (_sure_bad) of this video, seen by any earlier window, that leave no clean `dur` s in this window - the clip
      check (clean_window) on the times a new download would show at least, so it would say no too;
    - the exact window refused because the picture did not show its shot's words: re-scored from its stored frame embeddings for
      THIS shot's words (gate.score_emb = score()'s maths on the same frames). Downloaded again when it shows them now
      (>= MIN_MATCH), or when it could become this shot's weak fallback clip (>= 0.002 and above the best refused one so far).
    Footage round 3, gap 20 (zz-fl-stargate_redo3 shot 4: two refused windows came back once the take shrank - SHORT_TAKE):
    - a SHORTER take inside a window refused for a cut whose longest clean run (its raw scan, _cut_pattern) is shorter than this
      take: every clean run of the smaller window lies inside one of the old window's, so none holds this take either. Inside,
      not merely starting inside: _cut_next's own retry right after the cut starts inside the old window and is often clean -
      when the old run is shorter than the take, that retry always reaches past the old window, so it is never skipped;
    - a shorter take that STARTS inside a window refused for its picture: re-scored the same way (other frames than its own -
      the heuristic part, measured with the rest);
    - never a talking head: a shorter take may end before the face comes in (exact window only, as before).
    A moment an earlier run refused (old: rejected.jsonl, _seen_load) counts like this run's and says so; its picture's
    embeddings come from the gate cache (gate.emb_load - a pruned entry: no skip).
    Slow work (the picture re-score) runs on a snapshot, never under the claims lock."""
    from studio import gate as G
    from studio.clean_cuts import clean_window
    recs = cl.seen_get(vid)
    if not recs:
        return None
    was = lambda r: " (an earlier run)" if r.get("old") else ""
    same = [r for r in recs if abs(r["start"] - start) < 0.01 and abs(r["dur"] - dur) < 0.01]
    for r in same:
        if r["verdict"] == "cut":
            return "moment", "a cut / black flash was found in this exact window before" + was(r), _seen_cuts(r)
        if r["verdict"] == "face":
            return "moment", "a talking head was found in this exact window before" + was(r), None
    hi = dur + EXTRA                                         # the window a download would bring
    rel = sorted({round(b - start, 3) for r in recs for b in r["bad"] if SEEN_EDGE <= b - start <= hi - SEEN_EDGE})
    if rel and clean_window(rel, 0.0, dur, 0.0, hi - 0.05) is None:
        return "moment", ("a cut / black flash seen earlier at " + ", ".join(f"{start + t:.0f}s" for t in rel[:3])
                          + f" leaves no clean {dur:.0f} s here"), _seen_cuts(None, rel, hi)
    for r in recs:                                           # (gap 20: a shorter take inside a cut window too short for it)
        if (r["verdict"] == "cut" and r.get("long") is not None and r["long"] < dur - 0.05 and r["start"] - 0.01 <= start
                and start + hi <= r["start"] + r.get("have", r["dur"] + EXTRA) + 0.01):
            return "moment", (f"inside a window refused for a cut before at {r['start']:.0f}s (its longest clean run "
                              f"{r['long']:.1f} s < {dur:.1f} s)" + was(r)), _seen_cuts(r, have=hi, start=start)
    ex = {id(r) for r in same}                               # (by identity: a record's embeddings never compared as values)
    inside = [r for r in recs if id(r) not in ex and dur < r["dur"] - 0.01 and r["start"] - 0.01 <= start < r["start"] + r["dur"]]
    for r in same + inside:                                  # (gap 20: + a shorter take starting inside a picture miss)
        if r["verdict"] != "picture":
            continue
        emb = r["emb"] if r["emb"] is not None else (G.emb_load(r["ek"]) if r.get("ek") else None)
        if emb is None:
            continue
        s = _gate(G.score_emb, emb, wanted)
        if s is None or s >= G.MIN_MATCH or (s >= 0.002 and s > alt0):
            return None
        return "video", (f"picture already checked: does not show '{wanted[0]}' (match {s:.3f})"
                         + ("" if id(r) in ex else f" - a shorter take inside its window at {r['start']:.0f}s") + was(r)), None
    return None


# ---------------------------------------------------------------- one run: set up, one shot, save, finish
HANDBACK_MAX = 2             # several lanes: a shot goes back to the queue at most this often (its lane stopped), then falls back there
JOIN_S = 60                  # several lanes: this often a run adds lanes that came free (a proxy back from its rest, another video done)


class LaneRetired(RuntimeError):
    """several lanes: this thread's lane stops for this run (bot checks, its proxy down, throttled) - its shot goes back to the
    queue for another lane"""


class NetDown(RuntimeError):
    """the internet is down (no DNS / no connection), not this shot's fault: nothing is recorded for it, the run stops and fetch()
    waits for the internet, then goes on from the finished shots (test 3, 2026-11-01: a 3 h DNS outage crashed the fetch - and a
    search failing meanwhile ends as "nothing found", a card saved for good)"""


class KeyLogSetAside(NetDown):
    """(bug mxcc6o42, 2026-12-07) a shot ran while this process's TLS key-log path could no longer be opened (an antivirus web
    shield's SSLKEYLOGFILE - studio/tlsenv.py): its searches failed before they connected, and the path is set aside now. Not
    the internet and not the shot: nothing is recorded for it - fetch() goes on at once from the finished shots (no wait) and
    searches it again. A redo raises none (its shots keep their old clips)"""


# (the [fetch] lines about it name the antivirus themselves)
_KEYLOG_WORDS = "this program's key-log path (SSLKEYLOGFILE - often set by an antivirus web shield such as Avast / AVG)"

# (the open library, 2026-12-07) the shot this thread runs now - _shot sets it around _do_shot and puts the one before it back:
# {"first": a first fetch's shot, "n0": the key-log set-asides when it began, "lib_ok": the member's own library was asked while
# the path still opened} (_keylog_lib_ok)
_KLSHOT = threading.local()


def _keylog_n():
    """how often this process set its key-log path aside so far (studio/tlsenv.py) - -1 when it cannot say"""
    try:
        from studio import tlsenv
        return int(tlsenv.state()["dropped"])
    except Exception:                                  # noqa: BLE001
        return -1


def _keylog_moved(n0):
    """a key-log path that could no longer be opened was set aside during a shot that began at count n0 - by this look
    (ensure(every=0): one open of the path, nothing at all on a PC without one) or meanwhile by the watch / a progress update.
    Never raises"""
    try:
        from studio import tlsenv
        return bool(tlsenv.ensure(every=0)) or (n0 >= 0 and tlsenv.state()["dropped"] != n0)
    except Exception:                                  # noqa: BLE001
        return False


def _keylog_lib_ok(say):
    """(the open library, 2026-12-07 - the release review) may this shot take a row of the member's own library now (_lib_after,
    _hard_lib)? Not while a first fetch's shot runs whose key-log path was set aside during it (_keylog_moved): its searches may
    have failed for that reason and _shot searches it again unless they found a YouTube clip (a photo line: a photo, a screenshot
    line: its page - _weak, _keylog_stand_in; a closest clip is kept too) - a row taken now would go with it while the run's
    claims still held its window / picture, the tier its place and index.db its 'picked' use (the search again could not take
    that upload or picture back, and the row would wait 30 days for a clip that never shipped). A row asked for while the path
    still opened is the shot's own result: _shot keeps it (lib_ok), also when the path is set aside after it. Outside _shot (a
    direct _do_shot call), a redo's shot and a shot the assembly line handed this fetch (they are never searched again): True,
    as before, with no look. Never raises"""
    st = getattr(_KLSHOT, "v", None)
    if not isinstance(st, dict) or not st.get("first"):
        return True
    if _keylog_moved(st.get("n0", -1)):
        with contextlib.suppress(Exception):
            say(f"your library is not asked for this shot: {_KEYLOG_WORDS} was set aside while this shot ran - its searches may "
                "have failed for that reason: unless they found a video clip (a photo line: a photo; a screenshot line: its "
                "page), the shot is searched again at once, your library after that search")
        return False
    st["lib_ok"] = True
    return True


def _keylog_stand_in(cx, rt, planned, entry):
    """(bug mxcc6o42) a result that may only be there because the shot's searches failed while the key-log path could not be
    opened: a planned clip that ended as a photo / library clip (_stand_in), a planned screenshot that ended as a photo / library
    clip instead of its page (_do_shot turns a screenshot that fails into a photo shot). Round 3 (the third review): never a
    community library row (taken before any search, and recorded for good - communitylib.lane_take), never an archive video's
    own subject-pool photo (its first choice: asked before any search, and again after them - _do_shot), never a stand-in of the
    fallback (no lane left: it searches no YouTube - rt.off). Round 4: never a planned screenshot's YouTube clip, subject-film
    take or closest clip (their window is committed in the run's claims for good - kept, as before round 3)"""
    if not isinstance(entry, dict) or entry.get("community"):
        return False
    if planned == "screenshot":
        return entry.get("platform") != "web" and _stand_in(entry)
    return (planned == "video" and _stand_in(entry) and not getattr(rt, "off", False)
            and not (entry.get("pool") and getattr(cx, "archive", False)))


def _keylog_give_back(cx, si, shot, entry, planned):
    """(bug mxcc6o42, round 3) a shot set aside (KeyLogSetAside) is searched again by the SAME run on several lanes
    (_Lanes.failed: back in the queue - the same claims, pools and plan): its planned kind is put back (_do_shot turns a
    screenshot that fails into a photo shot, in the plan itself) and what its result took is given back, so its search may take
    it again - a subject-pool photo's use (Pool.give_back; its claim is the pool's own key, which never refuses its own photo), a
    searched photo's claim (Claims.unphoto: its url and its picture), a library clip's use (Claims.stock_release with which use
    it was - its entry's "stock_use": a start given back while another shot holds the clip's end is the next pick's start, rounds
    5-6). The one-lane run starts again from a fresh _setup (nothing held there: harmless).
    Never a community library row, nor a row of the member's own library (none is asked for once the path was set aside during
    the shot - _keylog_lib_ok; one asked for before is the shot's own result, kept). Never raises"""
    with contextlib.suppress(Exception):
        if str(shot.get("kind") or "video") != planned:
            shot["kind"] = planned
    if not isinstance(entry, dict) or entry.get("community"):
        return
    cl = getattr(cx, "claims", None)
    with contextlib.suppress(Exception):
        pool_ = getattr(cx, "pool", None)
        if entry.get("pool") and pool_ is not None:
            from studio import subjectpool as SP
            pool = pool_.get(shot.get("entry")) if isinstance(pool_, SP.Pools) else pool_
            if pool is not None:
                pool.give_back(si, entry["pool"])
        elif (cl is not None and entry.get("kind") == "image" and entry.get("url") and entry.get("platform") != "web"
              and not entry.get("lib")):
            f = os.path.basename(str(entry.get("file") or ""))
            cl.unphoto(entry["url"], os.path.join(cx.media, f) if f else None)
    with contextlib.suppress(Exception):
        if cl is not None and entry.get("platform") == "library" and entry.get("title"):
            cl.stock_release(entry["title"], entry.get("stock_use"))   # (round 6: which use it was, never where its cut began)


NET_HOSTS = ("www.youtube.com", "commons.wikimedia.org")
NET_WAIT_S = 30              # an internet outage is checked again this often
NET_WAIT_MAX = 5 * 3600      # then the fetch stops (the finished shots are saved: the next run goes on from them)
NET_RESTARTS = 12            # outages one fetch waits out


def _net_ok(timeout=5.0):
    """the internet answers: a name resolves and a connection opens to one of NET_HOSTS. (Muse autopilot, 2026-12-14) A machine
    whose only way out is an HTTPS proxy in its environment (Muse: HTTPS_PROXY, every download goes through it) is asked through
    that proxy, as the downloads are: the bare socket to www.youtube.com:443 skipped it, Muse saw a direct TLS connection and raised
    an "HTTPS/TLS connection to www.youtube.com" approval card on every check - no website rule covers that card, so in a
    scheduled run each one timed out. No proxy in the environment: the bare socket, as before."""
    import socket
    import urllib.error
    import urllib.request
    envp = urllib.request.getproxies().get("https")
    for h in NET_HOSTS:
        try:
            if envp and not urllib.request.proxy_bypass(h):
                req = urllib.request.Request(f"https://{h}/", method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
                try:
                    urllib.request.urlopen(req, timeout=timeout).close()
                except urllib.error.HTTPError:           # the site answered (any status): the internet is up
                    pass
            else:
                socket.create_connection((h, 443), timeout=timeout).close()
            return True
        except (OSError, ValueError):                    # URLError / ssl / socket errors are OSError
            continue
    return False


def _weak(entry):
    """a result that needs no internet (a card, a library clip, THE HARD SHOT's clip from the member's own library - "lib_hard",
    2026-12-01): while the internet is down it only means the searches failed"""
    return (not entry or entry.get("kind") == "card" or entry.get("platform") in ("none", "library")
            or bool(entry.get("lib_hard")))


def _lib_row(e):
    """the row of the member's own library a sources.json entry names ("lib" + "lib_uid", as smartlib.replaced reads them) - None
    for an entry that names none"""
    return (str(e.get("lib")), str(e.get("lib_uid") or "")) if isinstance(e, dict) and e.get("lib") else None


def _stand_in(entry):
    """an entry that stands in for the YouTube clip a shot did not get - a photo, a library / stock clip, a card, and THE HARD SHOT's
    clip from the member's own library ("lib_hard", 2026-12-01: its platform is its upload's own, "youtube"). Its "yt_skipped"
    (the lanes cut the shot's YouTube search short) is what --retry-skipped searches again (skipped_ids). (A hard shot is only
    taken after a search that ran to its end - _hard_lib's cut; a lib_hard entry meets the lanes' reason when a later redo of
    the shot is cut short and _redo_end gives the clip back)"""
    return isinstance(entry, dict) and (entry.get("platform") != "youtube" or bool(entry.get("lib_hard")))


_KINDS, _KLOCK = {}, threading.Lock()   # (2026-12-02, THE BALANCE's measure - studio/brain.py) this run's finished shots by their
#                                          PLANNED kind: {kind: {"n", "s": wall seconds on their lanes, "empty", "empty_s"}} - the
#                                          journal writes it into fetch_run.json / the run's fetch_times.jsonl line ("kinds")


def _kind_note(kind, secs, entry):
    """one finished shot's wall seconds under its PLANNED kind (video = a planned clip, image = a planned photo, screenshot) - and
    whether it ended with nothing found (bookkeeping only: never a line, never a decision)"""
    if kind not in ("video", "image", "screenshot") or not isinstance(secs, (int, float)) or secs < 0:
        return
    with _KLOCK:
        k = _KINDS.setdefault(kind, {"n": 0, "s": 0.0, "empty": 0, "empty_s": 0.0})
        k["n"] += 1
        k["s"] = round(k["s"] + secs, 1)
        if _nothing(entry):
            k["empty"] += 1
            k["empty_s"] = round(k["empty_s"] + secs, 1)


def _shot(cx, si, shot, rt):
    """_do_shot - but a shot never ends as a card / library clip because the internet is down: NetDown instead (nothing recorded -
    a first fetch waits for the internet and starts again from a fresh _setup, a redo stops and its old clips go back: _stopped).
    A row of the member's own library the shot took then gives back its "picked" use (smartlib.replaced; never the row of a redo's
    own old clip). Each finished shot's wall seconds go into the run's record by its PLANNED kind (_kind_note - THE BALANCE's c
    and p). While _do_shot runs, _KLSHOT holds this shot's key-log state (_keylog_lib_ok: the member's own library is never asked
    once the path was set aside during the shot)"""
    from studio import teamflag; teamflag.yt_check()   # Team mode: waits while the team's YouTube turn is fenced (no IO unlinked)
    planned, t0 = str(shot.get("kind") or "video"), time.time()   # (before _do_shot: a screenshot that fails turns into an image)
    # (bug mxcc6o42) first: a shot this fetch searches for the first time - never a redo's, nor one the assembly line handed this
    # running fetch to redo (cx.inj): those keep their old clips. n0: the key-log path's set-asides before the shot
    first = getattr(cx, "redo", None) is None and int(shot["id"]) not in (getattr(cx, "inj", None) or ())
    n0 = _keylog_n()
    old = (getattr(cx, "prev", None) or {}).get(str(shot["id"]))   # (a redo's old clip - _redo_end lets it go once a new one came)
    kl, kl_was = {"first": first, "n0": n0, "lib_ok": False}, getattr(_KLSHOT, "v", None)
    _KLSHOT.v = kl                                     # (this thread's shot for _keylog_lib_ok - the one before it put back after)
    try:
        entry = _do_shot(cx, si, shot, rt)
    except (NetDown, LaneRetired):
        raise
    except Exception as e:
        if first and _keylog_moved(n0):
            _keylog_give_back(cx, si, shot, None, planned)
            raise KeyLogSetAside(f"shot {shot['id']} ran while {_KEYLOG_WORDS} could not be opened") from e
        if not _net_ok():
            raise NetDown(netproxy.explain(e, 80)) from e
        raise
    finally:
        _KLSHOT.v = kl_was
    # a shot that found nothing - or whose planned clip / screenshot ended as a stand-in (_keylog_stand_in) - while the path could
    # not be opened: what its result took is given back first (several lanes search it again in this same run). Never a row of the
    # member's own library asked for while the path still opened (_keylog_lib_ok - lib_ok): the shot's own result, kept
    if ((_weak(entry) or _keylog_stand_in(cx, rt, planned, entry)) and first
            and not (kl["lib_ok"] and isinstance(entry, dict) and entry.get("lib_hard")) and _keylog_moved(n0)):
        _keylog_give_back(cx, si, shot, entry, planned)
        raise KeyLogSetAside(f"shot {shot['id']} searched while {_KEYLOG_WORDS} could not be opened")
    if _weak(entry) and not _net_ok():
        if isinstance(entry, dict) and entry.get("lib_hard") and _lib_row(entry) != _lib_row(old[0] if old else None):
            with contextlib.suppress(Exception):       # (the release review, 2026-12-07) a row of the member's own library taken
                from studio import smartlib            # while the internet still answered never ships (a shot's result is saved
                smartlib.replaced(entry, cx.slug, shot["id"])   # only after _shot): its index.db "picked" use would hold the
        raise NetDown(f"shot {shot['id']} could not search")    # row 30 days - "replaced" (never the row of a redo's old clip)
    with contextlib.suppress(Exception):               # (bookkeeping never stops a shot. A first fetch counts its own shots only -
        if (getattr(cx, "redo", None) is not None      #  never a redo shot the assembly line handed it, nor a shot the review
                or not (shot.get("miss") or int(shot["id"]) in getattr(cx, "inj", ()))):   # marked: the hard shots searched
            _kind_note(planned, time.time() - t0, entry)                                  # again - studio/brain.py kind_secs)
    return entry


def _wait_net(slug, why):
    """the internet is down: wait for it (checked every NET_WAIT_S, the page says so, the project lock kept fresh) -> True when it
    is back, False after NET_WAIT_MAX"""
    from studio import joblock, progress
    t0 = time.time()
    print(f"[fetch] the internet is down ({why}) - waiting for it to come back (checked every {NET_WAIT_S} s); the finished shots "
          "are saved and the fetch goes on by itself", flush=True)
    pct = (progress.load(slug).get("steps", {}).get("footage") or {}).get("pct", 0)
    progress.set(slug, "footage", pct, f"waiting for the internet (down since {time.strftime('%H:%M')})")
    _NOW["net_down"] = time.strftime("%H:%M")          # (the journal says so: app.status check tells it from a slow run)
    try:
        while not _net_ok():
            if time.time() - t0 >= NET_WAIT_MAX:
                return False
            joblock._refresh_hold(slug)                # (a long outage never makes this fetch's project lock look stale)
            time.sleep(NET_WAIT_S)
    finally:
        _NOW.pop("net_down", None)
        _NOW["repace"] = True                          # (the journal measures the pace again from here: not across the outage)
    _wiki_on()                                         # (2026-11-17: Commons, switched off while the internet was down, asked again)
    print(f"[fetch] the internet is back after {(time.time() - t0) / 60:.0f} min - the fetch goes on", flush=True)
    return True


class _Rt:
    """how one shot reaches YouTube: the one-lane run (its lane + _Ahead: exactly as before), a lane worker (a lane that stops
    hands its shot to another lane instead of skipping YouTube for the run), or the fallback (no lane left: photos, library
    clips, cards)"""

    def __init__(self, ahead=None, lanes=False, off=False, handed=0):
        self.ahead, self.lanes, self.off, self.handed, self.retired = ahead, lanes, off, handed, ""

    def retire(self, why):
        """several lanes: this lane stops - LaneRetired hands the shot to another lane (at most HANDBACK_MAX times, then it falls
        back here and the lane stops after it). One lane: nothing changes. -> why"""
        if self.lanes and why:
            self.retired = self.retired or str(why)
            if self.handed < HANDBACK_MAX:
                raise LaneRetired(self.retired)
        return why

    def yt_down(self):
        if self.off:
            return "no download lane left"
        if not self.lanes:
            return _yt_down(self.ahead)
        return self.retired or self.retire(netproxy.check())

    def yt_off(self):
        if self.off:
            return True
        if not self.lanes:
            return _yt_off()
        if self.retired:
            return True
        if not _yt_off():
            return False
        self.retire(_bot_stop_why() if _bot_n() >= _bot_limit() else _home_slow() or "YouTube is skipped on this IP")
        return True

    def after_bot(self):
        """a bot check: several lanes - a lane at its limit stops now (a spare lane at its first one)"""
        if self.lanes:
            self.yt_off()

    def search_failed(self, e):
        if self.lanes and _botcheck(e):                    # several lanes: a search's bot check counts for its lane too
            _bot_seen()
            self.yt_off()

    def hits(self, si, key, found=None):
        """a search's hits without searching -> (hits, from the run's memory?): the run's memory (any lane / an earlier run's
        searches.json), else one lane's search-ahead (maybe searched on another lane); (None, False) = search it here"""
        hits = found.get(key) if found is not None else None
        if hits is not None:
            if self.ahead:
                self.ahead.forget(si, key)                 # (not searched ahead for this shot either)
            return hits, True
        return (self.ahead.result(si, key) if self.ahead else None), False

    def before_dl(self):
        if self.lanes:
            _ride_wait()

    def gap(self):
        if self.lanes:
            _ride_wait()
            _search_gap()
        else:                                              # YouTube throttles fast search bursts (returns empty lists): at least
            _search_gap()                                  # SEARCH_GAP_S since the last search on this IP (it slept 4 s every time)


class _Ctx:
    """one fetch run: the plan, sources.json in memory (only the main thread writes it), the claims, the bar"""


def _voice_words(wd):
    """words.json -> [(start s, the word as written)] in time order (a word without a start is left out)"""
    out, ws = [], wd.get("words") if isinstance(wd, dict) else None
    for w in ws if isinstance(ws, list) else ():
        try:
            out.append((float(w["s"]), str(w.get("w") or "")))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return sorted(out, key=lambda x: x[0])


def _setup(slug, redo=None, pad=0.0, retry=False):
    cx = _Ctx()
    cx.retry = bool(retry)                     # --retry-missing: 'nothing found' shots are searched again too (at the end)
    cx.dirty = set()                           # shots this run changed: the only ones its saves write (_put / _save)
    cx.slug, cx.redo = slug, redo
    cx.root = root = os.path.join("projects", slug)
    cx.plan = plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    wd_ = json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))
    total = wd_["duration"] + 0.5
    cx.voice_words = _voice_words(wd_)         # (2026-12-01) the voice's words: a two-take's split lands on one's start
    from studio import vlang as VL                 # the video's language, read once (2026-11-16, bug mwf3kh6m): words.json's
    cx.lang = VL.video_lang(root)                  # "language", else its words (an old French words.json is French) - a
    #                                                non-English line is judged by English wording only (_vlang, gate.foreign)
    shots_ = plan["shots"]
    for a, b in zip(shots_, shots_[1:]):
        a["end"] = b["start"]
    shots_[-1]["end"] = total
    cx.media = os.path.join(root, "media")
    os.makedirs(cx.media, exist_ok=True)
    with _STUCK_LOCK:                          # (a file an earlier run in this process could not remove is never this run's to remove)
        _STUCK.difference_update([p for p in _STUCK if os.path.dirname(p) == os.path.normcase(os.path.abspath(cx.media))])
    cx.reg_path = os.path.join(root, "sources.json")
    import glob as _g
    cx.reg = json.load(open(cx.reg_path, encoding="utf-8")) if os.path.exists(cx.reg_path) else {}
    # a save whose swap Windows refused (another program kept sources.json open) left the newest shots in sources.json.<pid>.m.tmp
    # (studio.srcjson keep=True; before the merge: .<pid>.tmp): they are taken back in (only a temp file at least as new as the real
    # one: an older one predates a later rewrite - a review that turned a shot into a card - and would bring dropped shots back),
    # saved, and only then is it removed; one that does not parse was cut short mid-write - the real file is whole. Another
    # process's temp while it still runs is left alone: a merge in flight (deleting it crashed that writer's swap) or a running
    # fetch that saves its own
    from studio import srcjson as SJ
    strays = sorted((f for f in _g.glob(glob_escape(cx.reg_path) + ".*.tmp") if not _stray_live(f, cx.reg_path)), key=_mtime0)
    t_reg = os.path.getmtime(cx.reg_path) if os.path.exists(cx.reg_path) else 0.0
    took = 0
    for f in strays:
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and os.path.getmtime(f) >= t_reg:
            for k, v in d.items():
                took += cx.reg.get(k) != v
                _put(cx, k, v)
    if took:
        netproxy.say(f"[fetch] {took} finished shot(s) from a save another program had blocked are back in sources.json")
        _save(cx)                              # (refused again: our own temp file keeps them for the next run)
    own = SJ.tmp_path(cx.reg_path)
    for f in strays:
        if f != own:
            with contextlib.suppress(OSError):
                os.remove(f)
    cx.prev, cx.kept = {}, []                  # a redo: sid -> (its old entry, the copy of its old file); shots that kept theirs
    cx.inj = set()                             # shots the assembly line handed this RUNNING fetch to redo (_Inbox): redo shots too
    with _STATE_LOCK:
        _NOHD.clear()                          # (a new run looks every video up again)
    _ytf_reset()                               # (2026-11-23: the run's HELD BACK streaks, pauses, retries and counters are its own)
    with _STATE_LOCK:
        _CHAN.clear()                          # (2026-11-15: the channels its lookups named, the waits of lookups to ask again,
        _AGAIN.clear()                         # and its notes on hits without a channel name are the run's own)
        _NOCHANNEL.update(said=False, memo=False)
    if _prev_back(cx):                         # a redo stopped mid-shot (killed / Cancel): its old clips back before anything runs
        _save(cx)
    cx.claims = Claims(cx.reg, {str(s["id"]): s.get("start", 0) for s in plan["shots"]}, pad, root=root)
    from studio import subjectpool as SP
    cx.subj_word = SP.subject_word(plan.get("subject"))   # its distinctive word: "Great Molasses" -> "molasses" (with "great" the
    #                                                    title filter threw away 6 of 8 real Molasses Flood hits)
    # the run's search memory, shared by every lane: searches made once (this run, or an earlier one's searches.json), subjects
    # that keep finding nothing skipped (_Found; RUN_MEMORY / RONA_FETCH_MEMORY=0 = off)
    cx.found = _Found.load(os.path.join(root, "searches.json"), (plan.get("subject") or "").strip())
    cx.photo_every = 0 if isinstance(plan.get("balance"), dict) else plan.get("photo_every", 3)   # (THE BALANCE's plan, studio/
    #                                            brain.py: its post-pass decided the photos - the every-Nth subject photo would take
    #                                            the clip slots it kept, the protected and the hook ones too)
    cx.any_lic = plan.get("any_license", False)
    # commentary video (movie / comic / anime / game explainer, studio.commentary): the footage IS the work - all-licence search on
    # EVERY query (not only the ones with the subject's first word: "Fantastic Four trailer" for subject "Doctor Doom" went to CC
    # search and found stock), official uploads first, panels / covers / stills from the web image search, no stock. Only what the
    # plan / the request / a catalog style DECIDED (for_plan never guesses from words: the planner said no = no)
    cx.com, com_why = CM.for_plan(plan, slug)
    # 2026-11-17 (the owner's decision: "the intentional limit should be lifted, its members call anyway and they just need brolls"):
    # the work's own scenes from ANY uploader (cx.anyup) - official channels first, then clean re-uploads, compilations and fan
    # uploads (commentary.upload_why), a re-upload's picture with the clean-picture checks. A GTA 6 video keeps official uploads
    # only: GTA 6 Farm's own switch decides other creators' clips (_gta_named, 2026-11-18 review: GTA 6's own names - never
    # _gta_video's broad words: an Avengers "trailer 2" breakdown, a Mermaid Melody explainer (Lucia), the film Rockstar went
    # official-only by them)
    cx.anyup = bool(cx.com) and not _gta_named(cx)
    if cx.com:
        cx.any_lic = True
        netproxy.say(f"[fetch] commentary video ({com_why}): " + (
            "the work's own trailers / clips / scenes - official channels first, then clean uploads of its scenes from any channel - "
            "and panels" if cx.anyup else "official trailers / clips / panels of the work (a GTA 6 video: official uploads only)")
            + ", all licences, no stock filler")
    # a topic explainer / a top list (plan "topic" / "list"): its searches name OTHER real things (Sharp's factory, Bell Labs, each
    # yacht) - all licences for every one of them, not only those that say the subject (test 7 would have searched "Sharp solar
    # factory" in Creative Commons only once the subject was out of it)
    cx.named_all = bool(plan.get("topic") or plan.get("list"))
    # (2026-11-30) the member's own footage choices (studio/footage.py; a request's own word first, then the saved one). licence
    # "any" = every licence for EVERY search of this video; "cc" = Creative Commons only whatever the plan or the style says
    # (never a commentary video: its footage IS the work); match "fast" = fewer tries and a shorter time a shot (_do_shot)
    cx.lic_choice = cx.match = ""
    try:
        from studio import footage as FP
        _job = _jread(os.path.join(root, "job.json")) or {}
        cx.lic_choice, cx.match = FP.licence(slug, job=_job), FP.matching(slug, job=_job)
    except Exception:                                  # noqa: BLE001 - unreadable = today's rules
        pass
    if not cx.com and cx.lic_choice == "any":
        cx.any_lic = True
        netproxy.say("[fetch] footage licence: every licence, for every shot - the member's own choice (python -m studio.footage)")
    elif not cx.com and cx.lic_choice == "cc":
        cx.any_lic = False
        netproxy.say("[fetch] footage licence: Creative Commons only, for every shot - the member's own choice (python -m "
                     "studio.footage)")
    if cx.match == "fast":
        netproxy.say(f"[fetch] footage match: Faster - the member's own choice: at most {FP.FAST_TRIES} tries and {FP.FAST_BUDGET_S} s "
                     f"a shot, then the closest clip (python -m studio.footage)")
    cx.balance = False                                 # (2026-12-02) THE BALANCE's switch (studio/brain.py, RONA_BALANCE - OFF by
    with contextlib.suppress(Exception):               #  default): a planned photo searches photos only (_photo_only), read once
        from studio import brain as _BR               #  a run; (2026-12-04) a plan THE MIX made too, whatever the switch
        cx.balance = _balance_run(cx.plan)
    if _photo_only(cx):                                # (only a plan the balance made - its "balance" record: never one planned
        _NOW["photo_only"] = True                      #  before it) - the run's journal says so (fetch_times.jsonl "photo_only":
        #                                                the photo cost p is measured from such runs only - studio/brain.py kind_secs)
        _mx = (cx.plan.get("balance") or {}).get("mix")   # (THE MIX's level heads the line - studio/mix.py)
        if isinstance(_mx, dict):
            from studio import mix as _MX
        _mixhd = f"the mix ({_MX.label(_mx.get('value'))})" if isinstance(_mx, dict) else f"the balance ({_BR.SWITCH})"
        netproxy.say(f"[fetch] {_mixhd}: a planned photo searches photos only - the subject's photos, the exact "
                     f"thing on Commons / Openverse / the web, a second wording, a library clip - never the clip tries (one that "
                     f"finds nothing: the review's redo searches it again in full); every photo it takes shows its line at the "
                     f"picture floor ({POOL_MIN}); every clip shot keeps its {MAX_TRIES} tries and every check")
    cx.t0 = time.time()                                # (the run's start: _run_secs without a journal)
    with contextlib.suppress(Exception):               # (2026-12-02) THE BALANCE's clip top-up stopped between a clip's two writes
        _topup_agree(cx)                               #  (sources.json, then plan.json): plan.json says clip now (_topup_agree)
    _ADAPT.clear()                                         # (2026-11-30) may THIS run adapt when it turns out slow (_adapt_beat)
    # OFF unless RONA_ADAPT=1 (the same evening's timed run of the 45-shot no-proxy plan: 45 working minutes instead of 61, but 14
    # shots with NOTHING FOUND instead of 7 - a hard shot's 5th-8th try is the one that finds it; the Faster fallbacks gave no clip).
    with contextlib.suppress(Exception):                   # a first fetch only, a matching the member never chose, never a
        _ADAPT["ok"] = bool(redo is None and not retry and not cx.com and cx.match != "fast" and FP.adapt_ok(slug, _job)   # commentary
                            and str(netproxy._get("RONA_ADAPT") or "").strip().lower() in ("1", "true", "yes", "on"))  # video
    cx.ccq = lambda q: not (cx.com or cx.lic_choice == "any"
                            or (cx.any_lic and (cx.named_all or (cx.subj_word and cx.subj_word in q.lower()))))   # True = CC only
    from studio import gate as G
    if G.foreign(cx.lang) and not cx.com:                  # ('': a language vlang has no words for - 2026-11-16 review)
        netproxy.say(f"[fetch] the voice-over is not in English ({cx.lang or 'a language the tool cannot name'}): each line is "
                     f"judged by the plan's English words (its must_show_en, its searches) - never by the words said")
    _pool_setup(cx)                            # the subject's own photos, found once (studio.subjectpool)
    _names_setup(cx)                           # the voice-over's whole names, its places and setting (member report 2026-11-10)
    _films_setup(cx)                           # the named subject's own films (subject_films, before this run): their clean takes
    G.warm()                                  # model loads while the first searches / downloads run (was loaded at the 1st clip)
    cx.counted = lambda s: redo is None or int(s["id"]) in redo or int(s["id"]) in cx.inj   # a redo counts only the redone shots
    #                                                                                       (it said 60/61 before the 1st)
    cx.live = _Live(slug, sum(1 for s in plan["shots"] if cx.counted(s)))   # the bar moves DURING a shot too (it sat at 0/11 for an hour)
    cx.live.start()
    for w in netproxy.login_warnings():        # a lane's login that is the home account: bot checks (a shared spare one: allowed)
        netproxy.say("[fetch] WARNING: " + w)
    if redo is not None:                       # a redo: its old clip is avoided, and kept safe until a better one comes
        _redo_keep(cx, redo)
    cx.retry_pass = _retry_pass(root, create=True) if cx.retry else None
    cx.kept_none = _resume_note(cx)            # a resumed run says what it does (and what it does not search again)
    # Smart finder, stage 3.3: a redo (or a run the assembly line may hand redo shots) asks the member's own library before any
    # search of a redo shot (_do_shot) - one tier a run, made at the first shot that asks (_smart_tier: a first fetch built its
    # round already); None while smartlib.reuse_ok says no (the release switch, the niche lock - none with the open library's
    # switch on: smartlib.open_lib - then the tier takes only a strong, fresh match before the redo's search, as the first fetch's
    # round, and the rest comes back after that search at FLOOR: _lib_after)
    cx.smart_ok = redo is not None or bool(os.environ.get(INBOX_ENV))
    return cx


# ---------------------------------------------------------------- a redo never loses a shot's old clip (owner, 2026-10-31: a redo
# that found nothing turned the flagged shot into a card - Nordhavn went from 77 to 100 cards). Every try writes media/shot_<id>.*
# (a refused one deletes it), so the old file is copied first and goes back when nothing better comes.
def _prev_side(cx, sid):
    return os.path.join(cx.media, f"shot_{sid}.prev.json")


def _mtime0(f):
    """a file's mtime, 0 when it vanished meanwhile (another writer swapped its temp file in)"""
    try:
        return os.path.getmtime(f)
    except OSError:
        return 0.0


def _stray_live(f, reg_path):
    """sources.json.<pid>[.m].tmp of ANOTHER process that still runs: its merge is in flight, or it is a running fetch that saves
    its own refused shots - never taken over or deleted (this process's own leftover - a run before in the same process - is ours)"""
    pid = os.path.basename(f)[len(os.path.basename(reg_path)) + 1:].split(".", 1)[0]
    if not pid.isdigit() or int(pid) == os.getpid():
        return False
    from studio.joblock import _alive
    return _alive(int(pid))


# 2026-12-01 (the owner's timed Autopilot test: the Editor window played media/shot_17.mp4 while the footage step moved that
# refused clip to shot_17.alt.mp4 - WinError 32, and the whole footage step stopped after 16 of 267 shots). Every rename / removal
# of a shot's media files goes through _swap / _rm: tried again for about LOCK_WAIT_S while another program holds the file (a
# player, an antivirus scan, the Explorer preview); still held = that ONE clip is given up (LOCKED, said plainly) and the shot goes
# on to its next try - never the run. The studio's own file answers no longer hold a file that way (app/fileserve.py)
LOCK_WAIT_S = 10.0                    # how long a held file is tried again
LOCK_STEP_S = 0.1                     # ...this far apart
LOCK_END_TRIES = 20                   # a held refused clip tried again at its shot's end: 2 s (the run's end: LOCK_WAIT_S)
LOCK_WHY = "a clip file was in use by another program"
LOCKED = LOCK_WHY + " - this clip is skipped"
_STUCK, _STUCK_LOCK = set(), threading.Lock()   # files _rm could not remove (still held): the shot's end and the run's end try again


def _tries(tries=None):
    return max(1, int(round(LOCK_WAIT_S / LOCK_STEP_S))) if tries is None else max(1, int(tries))


def _swap(src, dst, tries=None):
    """os.replace, retried while Windows refuses it (a player / the page's poll / an antivirus has the file open) for about
    LOCK_WAIT_S - then the PermissionError. A destination held by a reader that lets it be renamed (the studio's own file answers:
    app/fileserve.py) is renamed aside first (_aside): Windows refuses a replace ONTO an open file even then"""
    n = _tries(tries)
    for i in range(n):
        try:
            return os.replace(src, dst)
        except PermissionError as e:
            if getattr(e, "winerror", None) == 5 and _aside(src, dst):   # (5: the DESTINATION is open; a held source is 32)
                return None
            if i == n - 1:
                raise
            time.sleep(LOCK_STEP_S)


def _aside(src, dst):
    """Windows, dst held open by a reader that shares delete (os.replace's WinError 5 - a held source gives 32): dst is renamed
    aside, src takes its name, the old file is removed (its reader reads on from its open handle) -> True. Anything refused on the
    way (a reader that refuses a rename too) -> False with every file where it was"""
    if os.name != "nt" or not os.path.isfile(dst) or not os.path.isfile(src):
        return False
    old = f"{dst}.{os.getpid()}.{threading.get_ident()}.old"
    try:
        os.replace(dst, old)
    except OSError:
        return False                                  # (a reader that refuses a rename: the caller tries again)
    try:
        os.replace(src, dst)
    except OSError:
        with contextlib.suppress(OSError):
            os.replace(old, dst)                      # (src itself is held: the old file back under its name - nothing changed)
        return False
    _rm(old, tries=1)
    return True


def _rm(path, tries=None):
    """os.remove, retried while another program holds the file (as _swap) -> True when it is gone (or never was there); False when
    it is still held after about LOCK_WAIT_S - never raised for that: the caller gives up that ONE clip, and the file is kept in
    _STUCK for the shot's end and the run's end to try again (_stuck_sweep)"""
    key = os.path.normcase(os.path.abspath(path))
    n = _tries(tries)
    for i in range(n):
        try:
            os.remove(path)
            break
        except FileNotFoundError:
            break
        except PermissionError:
            if i == n - 1:
                with _STUCK_LOCK:
                    _STUCK.add(key)
                return False
            time.sleep(LOCK_STEP_S)
        except OSError:                               # (not a held file - another error: as the suppressed removes before)
            return not os.path.lexists(path)
    with _STUCK_LOCK:
        _STUCK.discard(key)
    return True


def _moved(src, dst):
    """_swap(src, dst) -> True; False when it could not be done (a file another program held past LOCK_WAIT_S, a file gone) -
    then nothing moved: dst is as it was"""
    try:
        _swap(src, dst)
        return True
    except OSError:
        return False


def _let_go(path, say):
    """a refused clip's file goes (_rm); still held by another program after LOCK_WAIT_S -> said plainly (LOCKED) and False: that
    clip is skipped as refused, the shot goes on to its next try - written under another name (_shot_file) - and its end tries the
    file again (_stuck_sweep) - a refused clip never becomes the shot's clip (its entry is never written for it)"""
    if _rm(path):
        return True
    say(f"{LOCKED} ({os.path.basename(path)} is tried again when the shot ends)")
    return False


def _shot_file(media, sid, ext=".mp4"):
    """where a shot's NEW clip (a picture: ext) is written: media/shot_<sid><ext> - unless this process could not remove that file
    (_STUCK: a refused clip another program still holds); then the first media/shot_<sid>_<n><ext> (n = 2, 3 ...) that is neither on
    disk nor held. (the media-lock review, 2026-12-01) A held name is never written again: a reader that shares only reading (a
    player) refuses every write - each later try of the shot downloaded its window for nothing, the closest clip and a best
    near-tie film take were given up, and the library-stock cut onto it ended the whole footage step. The shot's entry names the
    file its clip is in (the build, the Editor window, _files_of and the sweeps follow the entry); the held file goes at the shot's
    end or the run's end (_stuck_sweep)"""
    own = os.path.join(media, f"shot_{sid}{ext}")
    with _STUCK_LOCK:
        held = set(_STUCK)
    if os.path.normcase(os.path.abspath(own)) not in held:
        return own
    n = 2
    while True:
        p = os.path.join(media, f"shot_{sid}_{n}{ext}")
        if os.path.normcase(os.path.abspath(p)) not in held and not os.path.lexists(p):
            return p
        n += 1


def _media_rel(path):
    """a shot file's name as sources.json writes it ("media/shot_3.mp4")"""
    return "media/" + os.path.basename(path)


def _files_of(cx, entries):
    """the media files these sources.json entries play (their "file" and a two-take's 2nd piece) -> {normcased absolute path}"""
    out = set()
    for e in entries:
        if not isinstance(e, dict):
            continue
        for rel in (e.get("file"), (e.get("two") or {}).get("file") if isinstance(e.get("two"), dict) else None):
            if isinstance(rel, str) and rel:
                out.add(os.path.normcase(os.path.abspath(os.path.join(cx.root, *rel.split("/")))))
    return out


def _stuck_sweep(cx, sid=None, keep=(), tries=None):
    """the files this run's _rm could not remove, tried again (a player closed, a scan ended): sid = that shot's own files only
    (its end), else every one in this video's media folder (the run's end) - never a file a sources.json entry plays (keep: the
    shot's new entry; at the run's end every entry), never a redo's .prev copy (_prev_back keeps those) -> the paths still held"""
    media = os.path.normcase(os.path.abspath(cx.media))
    with _STUCK_LOCK:
        mine = sorted(p for p in _STUCK if os.path.dirname(p) == media)
    if sid is not None:
        mine = [p for p in mine if os.path.basename(p).startswith((os.path.normcase(f"shot_{sid}."), os.path.normcase(f"shot_{sid}_")))]
    used = set(keep) | (_files_of(cx, list(cx.reg.values())) if sid is None else set())
    left = []
    for p in mine:
        if p in used or ".prev." in os.path.basename(p):
            with _STUCK_LOCK:
                _STUCK.discard(p)                     # (a file a shot plays now / a redo's copy: never removed here)
            continue
        if not _rm(p, tries):
            left.append(p)
    return left


def _sig(path):
    """a file's (size, mtime_ns) - the same pair later = nothing wrote it since (None: no file)"""
    try:
        st = os.stat(path)
    except OSError:
        return None
    return [st.st_size, st.st_mtime_ns]


REDO_WRITES = (".mp4", ".jpg", ".png", ".alt.mp4")     # media/shot_<id><these>: every file a redo shot's tries / put-back write


def _redo_keep(cx, redo):
    """before any try: each redo shot's old video avoided (a YouTube id only - never None; a library clip: its file, avoid_stock),
    its file copied (with its time: a put-back clip is the same file again, never "changed since the review") to
    shot_<id>.prev.<ext> with its sources.json entry and the old file's size + mtime beside it (shot_<id>.prev.json, written once
    the copy is whole). Its window stays taken until a new clip wins (_redo_end: Claims.forget). A shot OUTSIDE the redo that plays
    a file the redo writes (review fill: "reused_from" - a chain of fills too: 9 <- 7 <- 5) gets its own copy first, under a name
    no other shot plays (shot_<id>.<ext>, else shot_<id>_own.<ext>) - never over another shot's clip."""
    ids = {int(i) for i in redo}
    try:                                                  # (War Tech round 2) an UNREAD target - its FILE was cut off, never its
        from studio.review import UNREAD                  #  content - may take its own picture back whole: its url and picture
    except Exception:                                     #  are not "taken" by itself
        UNREAD = None
    for shot in cx.plan["shots"] if UNREAD else ():
        mw = shot.get("miss_why") if isinstance(shot.get("miss_why"), dict) else {}
        e = cx.reg.get(str(shot.get("id"))) or {}
        if int(shot.get("id", -1)) in ids and " ".join(str(mw.get("problem") or "").split()) == UNREAD and isinstance(e, dict):
            f = os.path.join(cx.root, e["file"]) if e.get("file") else ""
            cx.claims.own(shot.get("id"), e.get("url"), pic_hash(f) if f and os.path.isfile(f) else None)   # (its own shot only)
    # (a redo shot's current file that is another shot's - a review-fill source - is only read: its tries, the put-back and a
    # new clip all write its OWN media/shot_<id>.* names)
    protect = {f"media/shot_{i}{x}" for i in ids for x in REDO_WRITES}
    refs = {e.get("file") for e in cx.reg.values() if isinstance(e, dict) and e.get("file")}
    moved = []
    for sid, e in list(cx.reg.items()):
        if not str(sid).isdigit() or int(sid) in ids or not isinstance(e, dict) or e.get("file") not in protect:
            continue
        src = os.path.join(cx.root, e["file"])
        if not os.path.isfile(src):
            continue
        ext, k = os.path.splitext(e["file"])[1], 1
        own = f"media/shot_{sid}{ext}"
        while own in refs or own in protect:
            k += 1
            own = f"media/shot_{sid}_own{'' if k == 2 else k - 1}{ext}"
        shutil.copy2(src, os.path.join(cx.root, own))
        refs.add(own)
        _put(cx, sid, {**e, "file": own})
        moved.append(sid)
    if moved:
        _save(cx, tries=50)
        netproxy.say(f"[fetch] shot(s) {','.join(moved)} played a file this redo writes (review fill): each has its own copy now")
    for shot in cx.plan["shots"]:
        sid = str(shot["id"])
        if shot["kind"] == "card" or int(sid) not in ids or sid not in cx.reg:
            continue
        old = cx.reg[sid]
        # (footage round 3, gap 21: a subject film's take on this PC that the review refused for one take's presenter / captions /
        # another animal - take_ban - is avoided as THAT TAKE: its other takes are cut here, no download; the id = the whole film)
        tb = take_ban(shot, old, cx.root) if old.get("platform") == "youtube" and old.get("id") else None
        mw = shot.get("miss_why") if isinstance(shot.get("miss_why"), dict) else {}
        if tb and mw.get("take") != tb["take"]:
            # (gap 21: honoured only for a verdict review._verdict marked as about THIS take - one left from an earlier round on
            # another clip, a hand `studio.fetch <slug> <ids>`, turned the whole-film ban of the shot's later film take into a
            # take-only one and _film_pick handed it another take of the same film: the whole film, as before)
            tb = None
        if tb:
            if tb not in shot.get("avoid_takes", []):
                shot.setdefault("avoid_takes", []).append(tb)
        elif old.get("platform") == "youtube" and old.get("id") and old["id"] not in shot.get("avoid", []):
            shot.setdefault("avoid", []).append(old["id"])
        if old.get("platform") == "library" and old.get("title") and old["title"] not in shot.get("avoid_stock", []):
            shot.setdefault("avoid_stock", []).append(old["title"])     # (a hard miss may take stock - never this rejected clip)
        f = os.path.join(cx.root, old["file"]) if old.get("file") else ""
        if not os.path.isfile(f):
            continue                               # (no file: nothing to keep - a card stays possible, as before)
        keep = os.path.join(cx.media, f"shot_{sid}.prev{os.path.splitext(f)[1]}")
        sig = _sig(f)
        shutil.copy2(f, keep)                      # (its time too: put back, it is stat-identical to the clip the agents judged)
        side = _prev_side(cx, sid)
        with open(side + ".tmp", "w", encoding="utf-8") as fh:
            json.dump({"entry": old, "copy": os.path.basename(keep), "sig": sig}, fh, ensure_ascii=False)
        _swap(side + ".tmp", side)
        cx.prev[sid] = (dict(old), keep, sig)


_OLD_SC = {}                                   # (the copy, its mtime) -> its picture-check score (an old clip without a stored one)


def _old_match(prev, shot, lang=None):
    """the old clip's picture-check score for the words a weak clip is judged by NOW: its copy scored ONCE (a stored "match" was
    scored with the old searches - a redo's requery changed them - and a review-fill clip's with ANOTHER shot's words); the stored
    "match" only when the copy cannot be scored (no copy / the check failed) - None = unscored. lang = the video's language
    (cx.lang: gate.wanted's words, 2026-11-16)"""
    old, keep = prev[0], (prev[1] if len(prev) > 1 else "")
    try:
        stored = float(old["match"]) if old.get("match") is not None else None
    except (TypeError, ValueError):
        stored = None
    if not (keep and shot is not None and os.path.isfile(keep)):
        return stored
    from studio import gate as G
    words = G.wanted(shot, lang)
    k = (keep, os.path.getmtime(keep), tuple(words))
    if k not in _OLD_SC:
        try:
            _OLD_SC[k] = _gate(G.score, keep, words)
        except Exception:                          # (the check failed: unscored - the old clip stays, see _old_beats)
            _OLD_SC[k] = None
    return _OLD_SC[k] if _OLD_SC[k] is not None else stored


def _old_beats(prev, hard, sc=None, shot=None, lang=None):
    """a redo's SOFT miss keeps its old clip over generic library stock (sc None) and over a weak clip whose match is no better
    than the old clip's (an old clip with no stored score - a photo, a hand-cut clip - is scored now; still unscored = it stays);
    an old LIBRARY clip never beats real footage ("never fill with generic stock"); a HARD miss (a talking head, a logo, burnt-in
    text, another subject: shot "miss": "hard") takes either. lang: _old_match's"""
    if not prev or hard:
        return False
    if sc is None:
        return True
    if prev[0].get("platform") == "library":
        return False
    m = _old_match(prev, shot, lang)
    from studio import gate as G                   # (footage round 3, gap 3: both under gate.NEAR_ZERO = a tie, the old clip stays -
    return m is None or sc <= float(m) or G.soft_worse(sc, float(m))   # the same test as review._redo_check's guard)


def _photo_beaten(prev, shot, sc, lang=None):
    """a SOFT redo shot's photo (sc = its picture-check score for gate.wanted(shot)) that shows the line no better than the old
    clip: gate.soft_worse against _old_match - the test review._redo_check's soft guard refuses it by after the run, the same
    words, the old clip's same copy. Footage round 3, gap 18: in the six QA redos the guard fired 3 times, each on a PHOTO the
    fetch had taken with no bar (Ediacaran shot 11's pool photo after LOW_STOP, Stargate shot 3's first Commons pick twice) - two of
    them 0.000 vs 0.001. Not _old_beats: it is True for sc None (the gate off would refuse every photo) and an old LIBRARY clip
    never beats there - the guard knows no such exemption. A hard miss / a shot outside a redo / no score: never beaten. lang:
    _old_match's"""
    if not prev or shot.get("miss") != "soft":
        return False
    from studio import gate as G
    return G.soft_worse(sc, _old_match(prev, shot, lang))


def _redo_end(cx, sid, entry, tl, say):
    """a redo shot's end. Nothing better (entry None): its old clip goes back as its OWN file (a review-fill clip that shared
    another shot's file too), stamped "kept" - still a miss, the 2nd look lists it; an old file no try touched (same size + mtime)
    needs no swap (another program may hold it open: the swap would fail for nothing). A swap Windows refuses: the copy waits and the
    next fetch of this video puts it back (the entry stays the old one, never "kept"). A new clip / photo: the old clip's window is
    free again; the copy stays until sources.json holds the new entry (_prev_back drops it then - a kill in between keeps it)."""
    prev = cx.prev.get(sid)
    if not prev:
        return entry
    old, keep, sig = (tuple(prev) + (None,))[:3]
    if entry is None:
        dst = _shot_file(os.path.join(cx.root, "media"), sid, os.path.splitext(keep)[1])   # (2026-12-01: its own name held by
        rel = _media_rel(dst)                      # another program - a refused try's clip it could not remove: the next free name)
        if old.get("file") == rel and sig and _sig(dst) == list(sig):
            _rm(keep)                              # untouched: the old file IS in place (a held copy: _prev_back later)
        else:
            try:
                _swap(keep, dst)
                os.utime(dst)                      # newer than the refused tries' cached check frames / gate_cache keys
            except OSError as e:
                say(f"its old clip could not be put back yet ({e.__class__.__name__}: another program has {rel} open?) - the next "
                    f"fetch of this video puts it back")
                cx.prev.pop(sid, None)             # (the copy + its side file stay on disk for _prev_back)
                return old
        entry = {**old, "file": rel, "kept": time.strftime("%Y-%m-%d %H:%M:%S")}
        cx.kept.append(int(sid))
        say("nothing better found -> keeps its old clip (still a miss: rushes / a real photo / a name card)")
        _rm(_prev_side(cx, sid))
    elif old.get("platform") == "youtube" and old.get("id"):
        win, tk = (old.get("from"), old.get("to")), (old.get("take") if old.get("film") else None)
        if isinstance(tk, (list, tuple)) and len(tk) == 2:
            win = (float(tk[0]), float(tk[1]))     # (a subject film's entry holds its WHOLE take in the claims: Claims.__init__)
        cx.claims.forget(old["id"], win, tl)
    if (old.get("lib") and isinstance(entry, dict)
            and (str(entry.get("lib") or ""), str(entry.get("lib_uid") or "")) != (str(old["lib"]), str(old.get("lib_uid") or ""))):
        try:                                       # (the smart-open fix review) a library pick this redo REPLACED - THE OPEN
            from studio import smartlib            # LIBRARY's stand-in that --retry-skipped searched again, a round / redo-tier
            smartlib.replaced(old, cx.slug, sid)   # pick a later redo replaced - never shipped: its "picked" use is "replaced",
        except Exception:                          # noqa: BLE001 - the 30-day rule reads it through _on_screen; never what stops a shot
            pass
    cx.prev.pop(sid, None)
    return entry


def _prev_back(cx, busy=()):
    """copies a redo left behind (a run killed / stopped before its shot ended, or a new clip whose entry is saved now): the old
    file goes back when sources.json still holds the old entry (a refused try may have overwritten or deleted it; an untouched one
    stays as it is); a shot that finished meanwhile = the copy just goes. One shot at a time: a file another program holds open
    keeps its copy for the next run (never a crash). busy = shot ids a live worker is still on: left alone.
    -> True when sources.json changed (an entry points at its own put-back file now)"""
    import glob as _g
    changed, wait = False, {str(b) for b in busy}
    for side in _g.glob(os.path.join(glob_escape(cx.media), "shot_*.prev.json")):
        sid = os.path.basename(side)[len("shot_"):-len(".prev.json")]
        if sid in wait or sid in getattr(cx, "prev", {}):
            wait.add(sid)                          # (this run's redo shot still in progress: its copy is its safety net)
            continue
        try:
            with open(side, encoding="utf-8") as fh:
                d = json.load(fh)
            old, keep, sig = d["entry"], os.path.join(cx.media, d["copy"]), d.get("sig")
        except (OSError, ValueError, KeyError, TypeError):
            old, keep, sig = None, "", None
        if old is not None and os.path.isfile(keep) and cx.reg.get(sid) == old:
            rel = f"media/shot_{sid}{os.path.splitext(keep)[1]}"
            dst = os.path.join(cx.root, rel)
            try:
                if not (old.get("file") == rel and sig and _sig(dst) == list(sig)):
                    _swap(keep, dst)
                    if sig:                        # the judged clip's own time back: a review row's "seen" still matches it
                        with contextlib.suppress(OSError):
                            os.utime(dst, ns=(sig[1], sig[1]))
            except OSError as e:
                netproxy.say(f"[fetch] shot {sid}: its old clip could not be put back yet ({e.__class__.__name__}: another program has "
                             f"{rel} open?) - the next run tries again")
                wait.add(sid)
                continue
            if old.get("file") != rel:
                _put(cx, sid, {**old, "file": rel})
                changed = True
            netproxy.say(f"[fetch] shot {sid}: a redo stopped before this shot ended - its old clip is back in place")
        for f in [side] + _g.glob(os.path.join(glob_escape(cx.media), f"shot_{sid}.prev.*")):
            _rm(f)                                 # (held by another program: retried; still held - the next run's look)
    for f in _g.glob(os.path.join(glob_escape(cx.media), "shot_*.prev.*")):   # (a copy without its entry: killed mid-copy)
        if os.path.basename(f)[len("shot_"):].split(".prev")[0] not in wait:
            _rm(f)
    return changed


def _stopped(cx):
    """a run that stops (an error, Cancel): the redo shots not finished get their old file back at once (the next run would too)"""
    cx.prev = {}                               # (no worker is left: every copy is up for its check)
    with contextlib.suppress(Exception):
        if _prev_back(cx):
            _save(cx, tries=50)


def glob_escape(p):
    import glob as _g
    return _g.escape(p)


def _search_key(shot):
    """what a shot's searches are made of (its kind, queries, words): a 'nothing found' made with the same key is not searched
    again by a resumed run"""
    import hashlib
    k = [shot.get("kind"), list(shot.get("queries") or []), shot.get("wiki"), shot.get("url"), shot.get("text"), shot.get("must_show")]
    return hashlib.sha1(json.dumps(k, ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def _nothing(e):
    """a sources.json entry that says 'nothing found' (the shot renders as a card): no file"""
    return isinstance(e, dict) and not e.get("file") and (e.get("platform") == "none" or e.get("kind") == "card")


def _searched(shot, e):
    """a 'nothing found' made by a search that ran to its end with this shot's CURRENT searches: the same searches would find
    nothing again (the line check's redo searches it with new words). An entry from before 2026-11-05 has no key: it was made
    with this plan (a re-plan sets the old sources.json aside: plan_agents)"""
    if not _nothing(e) or e.get("partly"):
        return False
    return e.get("key") in (None, _search_key(shot))


def _again(cx, shot):
    """a plain run's 'nothing found' shot that IS searched again - its searches changed, its search was cut short, or
    `--retry-missing` - after every untouched shot"""
    e = cx.reg.get(str(shot["id"]))
    return (cx.redo is None and shot["kind"] != "card" and _nothing(e)
            and ((getattr(cx, "retry", False) and not _retried(cx, shot, e)) or not _searched(shot, e)))


def _skip(cx, shot):
    """a card, footage already there (resume), a 'nothing found' with the same searches (resume), or not one of a redo's shots:
    nothing to do"""
    sid = str(shot["id"])
    if shot["kind"] == "card" or (cx.redo is not None and int(sid) not in cx.redo):
        # ids given = ONLY those shots (it used to fetch every empty shot too: a generic YouTube fetch of the named-subject lines
        # that were meant for studio.rushes - minutes of downloads thrown away by `place`)
        return True
    e = cx.reg.get(sid) if cx.redo is None else None
    if not e:
        return False
    if e.get("file") and os.path.exists(os.path.join(cx.root, e["file"])):
        return True
    return _searched(shot, e) and (not getattr(cx, "retry", False) or _retried(cx, shot, e))


RETRY_PASS_FILE = ".retry_pass"       # (2026-12-20) one --retry-missing pass: kept until the pass ends (_finish)
RETRY_PASS_MAX_S = 24 * 3600          # an older marker is a pass that never ended: a new pass starts


def _retry_pass(root, create=False):
    """the id of the --retry-missing pass going on in this project. Muse's runtime kills a long fetch every 1-2 h; each restart
    of --retry-missing used to search EVERY 'nothing found' shot again - the ones this same pass had already searched again
    and found nothing for too (V0009: killed at 114/261, then 227/261, starting from the top each time). A shot this pass
    searched to its end with the same searches is not searched again by a restart of the pass"""
    p = os.path.join(root, RETRY_PASS_FILE)
    try:
        if time.time() - os.path.getmtime(p) < RETRY_PASS_MAX_S:
            pid = open(p, encoding="utf-8").read().strip()
            if pid:
                return pid
    except OSError:
        pass
    if not create:
        return None
    pid = time.strftime("%Y%m%d%H%M%S") + "-" + os.urandom(3).hex()
    try:
        with open(p, "w", encoding="utf-8") as f:
            f.write(pid)
    except OSError:
        return None
    return pid


def _retried(cx, shot, e):
    """a 'nothing found' this --retry-missing pass already searched again to its end with the shot's current searches"""
    rp = getattr(cx, "retry_pass", None)
    return bool(rp) and isinstance(e, dict) and e.get("retry_pass") == rp and _searched(shot, e)


def _retry_pass_end(cx):
    """the pass reached its end: the next --retry-missing is a new pass"""
    if getattr(cx, "retry", False) and getattr(cx, "retry_pass", None):
        try:
            os.remove(os.path.join(cx.root, RETRY_PASS_FILE))
        except OSError:
            pass


def _order(cx):
    """every shot index in the order this run works on them: plan order - a plain run's 'nothing found' shots that are searched
    again go LAST (a restart used to re-search them first, every time, before the shots never tried)"""
    shots = cx.plan["shots"]
    if cx.redo is not None:
        return list(range(len(shots)))
    late = [si for si, s in enumerate(shots) if _again(cx, s)]
    lset = set(late)
    return [si for si in range(len(shots)) if si not in lset] + late


def _todo(cx):
    return [si for si in _order(cx) if not _skip(cx, cx.plan["shots"][si])]


def _resume_note(cx):
    """a plain run that goes on from an earlier one: what it does - footage there, 'nothing found' kept (and why), searched
    again at the end, still to do. -> the ids of the 'nothing found' shots kept (for _finish)"""
    if cx.redo is not None:
        return []
    shots = [s for s in cx.plan["shots"] if s["kind"] != "card"]
    have, keep, late, lib = 0, [], [], 0
    for s in shots:
        e = cx.reg.get(str(s["id"]))
        if not e:
            continue
        if e.get("file") and os.path.exists(os.path.join(cx.root, e["file"])):
            have += 1
            lib += bool(e.get("lib"))              # (the library round's shots: a first run is no "earlier run")
        elif _again(cx, s):
            late.append(s["id"])
        elif _nothing(e):
            keep.append(s["id"])
    kept = len(keep)
    todo = len(shots) - have - kept - len(late)
    if not (have - lib or kept or late):
        return []
    msg = f"[fetch] going on from the earlier run: {have} of {len(shots)} shots have footage"
    if kept:
        msg += (f", {kept} found nothing then and are NOT searched again (the same searches would find nothing again - the line "
                f"check's redo searches them with new words; `python -m studio.fetch {cx.slug} --retry-missing` searches them "
                f"again as they are)")
    msg += f"; {todo} still to do" + (f", then {len(late)} that found nothing before (their searches changed, or their search was "
                                       f"cut short / --retry-missing) are searched again at the end" if late else "")
    print(msg, flush=True)
    return keep


def _put(cx, sid, entry):
    """a shot's sources.json entry changed by this run (memory now, on disk at the next _save)"""
    cx.reg[sid] = entry
    if getattr(cx, "dirty", None) is not None:
        cx.dirty.add(sid)


def _save(cx, tries=10):
    """sources.json = the file on disk + the shots THIS run changed (_put), in plan order, merged under a lock and swapped in
    atomically (studio.srcjson) - so a finished part's review fill / cards (the assembly line) are never overwritten by a running
    fetch's old copy (it used to rewrite the whole file from memory). Shots another program changed come back into memory.
    -> False = Windows refused the swap (the page's poll had it open): the changes stay marked, the next save writes them"""
    from studio import srcjson as SJ
    order = [str(s["id"]) for s in cx.plan["shots"]]
    if getattr(cx, "dirty", None) is None:     # (a context made without it - an older caller / test: every shot in memory)
        cx.dirty = set(cx.reg)
    dirty = set(cx.dirty)
    out = SJ.merge(cx.reg_path, {k: cx.reg[k] for k in dirty if k in cx.reg}, order, tries=tries, keep=True)
    if out is None:                            # (refused: the merged file stays in SJ.tmp_path - the next save or run takes it in)
        return False
    cx.dirty -= dirty
    for k, v in out.items():                   # (in place: Claims and the lane workers hold this dict)
        if k not in cx.dirty and cx.reg.get(k) != v:
            cx.reg[k] = v
    return True


def _web_pick(cx, sid, qs, say):
    """commentary: a panel / cover / official still from the web image search for the first query that finds one"""
    from studio import gate as G
    for q in qs:
        dest = os.path.join(cx.media, f"shot_{sid}.jpg")
        meta = web_image(q, dest, exclude=cx.claims.photo_snapshot(dest), words=CM.name_words(q), portrait=True,
                         log=lambda src, why: G.log(cx.slug, sid, src, why))
        if meta and cx.claims.photo(meta["url"], dest):
            say(f"web image '{q}' -> {meta['title'][:60]}")
            return {"platform": "web-image", **meta, "file": f"media/shot_{sid}.jpg", "from": 0, "to": 0, "kind": "image", "query": q}
    return None


POOL_MIN = 0.01        # a subject photo's least match for a shot (gate.MIN_MATCH: below it a picture almost never shows the line)
POOL_SURE = 0.2        # ...one that clearly shows it, taken before a redo's searches on an EMPTY shot (the pool picks the review
#                        passed on this PC scored 0.44-0.99, the two it refused 0.056 and 0.065: Ediacaran shot 11's Cyclomedusa
#                        disc and the diorama - the code review 2026-11-11); a weaker one waits for the searches (the fallback below)
POOL_TRIES = 3         # pool photos a shot tries when the one it picked is on screen already from a search (Claims.photo)
POOL_NAMED = POOL_SURE  # a topic explainer's member line: a photo that is eligible only because its title / description names the
#                         line's thing still needs a picture that clearly shows the line (footage round 3, gap 5: the pool picked
#                         by the title over a weak picture - a Cyclomedusa disc described '... White Sea, Russia' went to a
#                         Dickinsonia line at 0.056, eligible through the line's PLACE words, taken at POOL_MIN)
# 2026-12-02 (the timed A/B's photo review - studio/brain.py THE BALANCE): a PLANNED photo under the balance ends only with a picture
# that shows its line at POOL_MIN - its first search too (B2's 212 photos: the line check's ok ones scored a median 0.158, its hard
# misses 0.000; POOL_MIN kept 64 of 70 ok photos and dropped 50 of 64 hard ones - a lingerie shoot, marine commandos, a weed-harvester
# barge on yacht lines). A refused pick gives way to its source's NEXT result instead of losing the whole search:
PHOTO_NEXT = 3          # ...at most this many refused pictures a search (wiki_image / openverse_image / web_image accept=)
PHOTO_SHOT_MAX = 8      # ...and this many in all for one planned photo's own searches (then the rest of them are skipped - a photo
#                         shot stays seconds; the video's own subject still gets its turn, with as many of its own)


_SMART_LOCK = threading.Lock()


def _smart_tier(cx):
    """the run's Smart finder tier (studio.smartlib.Tier) - made once, at the first redo / assembly-line shot that asks (its lanes
    wait for it); None when smartlib.reuse_ok says no, or the library cannot be read (every shot searches as before)"""
    with _SMART_LOCK:
        if not hasattr(cx, "_smart"):
            try:
                from studio import smartlib            # (a hard shot's tier made already: the run's one tier once this gate passes)
                cx._smart = smartlib.tier(cx, have=getattr(cx, "_smart_hard", None))
            except Exception as e:                     # noqa: BLE001 - never what stops a fetch
                netproxy.say(f"[fetch] your library: skipped ({netproxy.explain(e, 80)}) - every shot searches as before")
                cx._smart = None
        return cx._smart


def _hard_tier(cx):
    """THE HARD SHOT's tier (2026-12-01, studio/smartlib.py's module text): the run's own redo tier when it has one (an unlocked
    niche: the same library, the same rules - one tier a run), else one made once with smartlib.reuse_ok(hard=True), quietly (the
    first fetch's round / the redo tier said why the library is off for this video's ordinary shots). None = no reuse here: a GTA 6
    / commentary / no-reuse video, the kill switch, the release switch, reuse turned off, no library"""
    with _SMART_LOCK:
        t = getattr(cx, "_smart", None)
        if t is not None:
            return t
        if not hasattr(cx, "_smart_hard"):
            try:
                from studio import smartlib
                cx._smart_hard = smartlib.tier(cx, hard=True)
            except Exception as e:                     # noqa: BLE001 - never what stops a fetch
                netproxy.say(f"[fetch] your library: skipped for the hard shots ({netproxy.explain(e, 80)})")
                cx._smart_hard = None
        return cx._smart_hard


def _hard_lib(cx, si, shot, say, cut=None):
    """THE HARD SHOT (2026-12-01; studio/smartlib.py's module text) - step 2 of Rona's order for a shot with no footage (2026-11-15:
    "(1) a PHOTO of that exact thing, with the calm still moves, (2) a clip of the same subject this member already downloaded, (3)
    only then a card"; 2026-11-30: the smart finder that uses clips "should be on when sourcing is slow and the shot is hard to
    find"): a shot _do_shot would otherwise end NOTHING FOUND - its searches ran out, its photo step found no photo of the line and
    nothing after it filled the shot - takes a clip (a picture for an image shot) of its own subject from the member's library,
    whatever the niche's count: smartlib.reuse_ok(hard=True), the round's filters, the 30-day rule, the entity / subject rule, FLOOR,
    the first fetch's checks on the copy with this line's words + the face check, the run's Claims (Tier.pick hard). -> its entry
    ("lib_hard") or None. Never a GTA 6 video (its official-moment tier needs the 'nothing found': _gta_gap_one / _gta_gaps) nor a
    commentary one; never offline (a shot that could not search is no hard shot: _shot waits for the internet - _weak).
    cut (the hardlib review, 2026-12-01) = why the shot's YouTube search did NOT run to its end (_do_shot's partly / ytskip: every
    search came back empty, a search / channel lookup / download failed, a slow or blocked lane, bot checks, an old yt-dlp): no hard
    shot either - the niche lock opens only for a shot whose search is over ("the only thing left after it is a card"); this one
    ends 'nothing found' WITH its reason, so the next plain run / --retry-missing (partly) or --retry-skipped (the lanes' reasons,
    yt_skipped) searches it again, and the library comes once a search of it ran to its end. One line says so - only where the
    library could be asked at all (a GTA 6 / commentary / no-reuse video, the switches, no library: nothing to say). Never while
    a first fetch's shot had its key-log path set aside (_keylog_lib_ok: it is searched again)"""
    if shot.get("kind") not in ("video", "image") or getattr(cx, "com", False) or _gta_video(cx):
        return None
    tier = _hard_tier(cx)
    if tier is None:
        return None
    if cut:
        say(f"[hard shot] your library is not asked yet - this shot's YouTube search did not run to its end ({str(cut)[:90]}): "
            f"it is searched again first, the library only after a search of it that ran to its end")
        return None
    if not _net_ok() or not _keylog_lib_ok(say):
        return None
    entry = tier.pick(cx, si, shot, say, None, hard=True)
    if entry is not None:
        say(f"[hard shot] your library #{entry.get('lib')} '{str(entry.get('title') or '')[:60]}' (match "
            f"{float(entry.get('match') or 0):.3f}) - nothing else showed this line: a "
            f"{'picture' if entry.get('kind') == 'image' else 'clip'} of its own subject you downloaded before, instead of a card")
    return entry


def _open_lib(cx):
    """THE OPEN LIBRARY's switch for this run (studio.smartlib.open_lib), read once at the first shot that asks - False when it
    cannot be read"""
    v = getattr(cx, "_open_lib", None)
    if v is None:
        try:
            from studio import smartlib
            v = bool(smartlib.open_lib())
        except Exception:                              # noqa: BLE001 - never what stops a shot
            v = False
        cx._open_lib = v
    return v


def _lib_after(cx, si, shot, say, cut=None, prev=None, alt=None):
    """THE OPEN LIBRARY's way back AFTER the search (studio/smartlib.py's module text, (3); the smart-open review): its round left
    this shot to the search - its best row weaker or older than a strong, fresh match - or the redo tier did; the search found no
    clip that shows the line and the photo step no photo. The member's own library at FLOOR, any age (the round's filters, the
    30-day rule, the entity / subject rule, every copy check + the face check, the run's Claims; a soft redo miss only above its old
    clip: Tier.pick), BEFORE the closest clip (a clip the picture check refused - alt, its match), the wiki / web / library-stock
    steps and a card: Rona's order for an empty shot (2026-11-15) - a photo of that thing, then a clip of its own subject the member
    downloaded, then a card. cut = why the shot's YouTube search did not run to its end: the row is taken all the same, as a
    stand-in (_do_shot's end marks it "yt_skipped": the lanes' reason, else CUT_SKIP) that --retry-skipped searches again - never
    'nothing found' where the member's own library shows the line. Never a GTA 6 / commentary video; never offline (_weak - a row
    taken before the internet went down gives back its 'picked' use: _shot); never while a first fetch's shot had its key-log path
    set aside (_keylog_lib_ok: nothing of a row held - the shot is searched again unless its search found a YouTube clip, a
    closest clip too, or on a photo line a photo: _keylog_stand_in). -> its entry ("lib_hard") or None"""
    if shot.get("kind") not in ("video", "image") or getattr(cx, "com", False) or _gta_video(cx):
        return None
    tier = _hard_tier(cx)
    if tier is None or not _net_ok() or not _keylog_lib_ok(say):
        return None
    entry = tier.pick(cx, si, shot, say, prev, hard=True)
    if entry is not None:
        try:
            d = tier.age_of(entry.get("lib"))
        except Exception:                              # noqa: BLE001 - only the line's words
            d = None
        say(f"[after the search] your library #{entry.get('lib')} '{str(entry.get('title') or '')[:60]}' (match "
            f"{float(entry.get('match') or 0):.3f}" + (f", last kept {d:.0f} day(s) ago" if d is not None else "") + ") - "
            + (f"its YouTube search did not run to its end ({str(cut)[:80]}): your library's "
               f"{'picture' if entry.get('kind') == 'image' else 'clip'} stands in - --retry-skipped searches it again" if cut else
               f"nothing its search and photo step found showed this line: a {'picture' if entry.get('kind') == 'image' else 'clip'} "
               f"of its own subject you downloaded before, instead of "
               + (f"the closest clip (match {alt:.3f})" if alt is not None else "its old clip" if prev else "a card"))
            + " (the open library)")
    return entry


def _balance_run(plan):
    """THE BALANCE for this run (cx.balance): its switch on (studio/brain.py, RONA_BALANCE), or a plan THE MIX made - its "balance"
    record holds the member's or the studio's level (studio/mix.py, 2026-12-04): that plan is balanced whatever the switch"""
    from studio import brain as _BR
    pb = plan.get("balance") if isinstance(plan, dict) else None
    return bool(_BR.balance_on()) or (isinstance(pb, dict) and isinstance(pb.get("mix"), dict))


def _photo_only(cx):
    """THE BALANCE (studio/brain.py - its switch RONA_BALANCE on for this run: cx.balance, and a plan the balance made: its "balance"
    record): a planned photo searches PHOTOS only - never the clip tries (a planned photo that missed spent 48-302 s on them,
    2026-12-01). Never a plan made before the balance or one the brain kept out of it (its planned photos are today's: a miss
    searches clips), a commentary video (its panels / stills, then the work's own clips) nor a GTA 6 one (its official-moment tier)
    - their footage is the work"""
    return (bool(getattr(cx, "balance", False)) and isinstance((getattr(cx, "plan", None) or {}).get("balance"), dict)
            and not getattr(cx, "com", False) and not _gta_video(cx))


def _photo_words(cx, shot, tried=()):
    """THE BALANCE's photo-only path: a planned photo's SECOND wording of the exact thing - the whole names said over its line
    (_line_names, never the subject's / the setting's lower-case word), its caption when it names a thing, each search's short form
    (_photo_short) - never a wording searched already -> at most 3"""
    names = [x for x in _line_names(cx, shot) if str(x)[:1].isupper()]
    cap = " ".join(str(shot.get("must_show_en") or shot.get("must_show") or "").split())
    out = [" ".join(names[:2])] if names else []
    if cap and re.search(r"[A-Z0-9]", cap[1:]):
        out.append(cap[:70])
    for q in shot.get("queries") or []:
        out += _photo_short(cx, q)
    seen = {str(t or "").strip().lower() for t in tried}
    return [q for q in dict.fromkeys(x.strip() for x in out) if q and q.lower() not in seen][:3]


SUBJ_SHARE = 0.25      # _subject_qs: the word the video's planned searches share must be in at least this share of its shots (min 3)
_SUBJ_SKIP = _PHOTO_STOP | _GENERIC | set((
    "with from into over under near after before about their they them this that these those there here what when where which "
    "while very more most some many much each every other another people person persons man men woman women crowd view scene "
    "detail details closeup background interior exterior front side top inside outside night day sunset sunrise light dark old "
    "new modern large small big huge empty full black white red blue green yellow image images picture pictures data chart map "
    "graph text screen website article report document news headline").split())


def _subject_qs(cx):
    """THE BALANCE's last photo for a planned photo (2026-12-02, the A/B's photo review): the video's OWN subject in a generic
    search, when every photo of the line was refused - the word most of the plan's shots search for (its searches and the clip
    words the balance kept: "yacht" on the yacht video, whose plan subject was 'luxury'; a plural is the same word), then its most
    common two-word form ("yacht market") when one is shared by 3 shots or more. B2's second wordings that were that word
    ("Yachts") were line-check ok 67 % of the time. Read once a run -> [] when no word is in SUBJ_SHARE of the shots (min 3): no
    one subject. Its picture must still show the LINE at the floor (named_photo free=True, judged)"""
    v = getattr(cx, "_subjq", None)
    if v is not None:
        return v
    import collections
    shots = [s for s in ((getattr(cx, "plan", None) or {}).get("shots") or []) if isinstance(s, dict)]
    one, two, form = collections.Counter(), collections.Counter(), {}
    key = lambda w: w[:-1] if w.endswith("s") and not w.endswith("ss") and len(w) > 4 else w   # noqa: E731 - (yachts = yacht)
    for s in shots:
        got1, got2 = set(), set()
        for q in list(s.get("queries") or []) + list(s.get("queries_planned") or []):
            ws = [w for w in re.findall(r"[a-z][a-z'-]*[a-z]", str(q).lower())]
            for w in ws:
                if len(w) > 2 and w not in _SUBJ_SKIP:
                    got1.add(key(w))
                    form.setdefault(key(w), collections.Counter())[w] += 1
            for a, b in zip(ws, ws[1:]):
                if len(a) > 2 and len(b) > 2 and a not in _SUBJ_SKIP and b not in _SUBJ_SKIP:
                    got2.add((a, key(b)))
        one.update(got1)
        two.update(got2)
    out = []
    if one:
        k, n = max(one.items(), key=lambda kv: (kv[1], kv[0]))
        if n >= max(3, SUBJ_SHARE * len(shots)):
            out.append(form[k].most_common(1)[0][0])
            pair = [(ab, c) for ab, c in two.items() if k in (key(ab[0]), ab[1]) and c >= 3]
            if pair:
                (a, b), _c = max(pair, key=lambda x: (x[1], x[0]))
                out.append(f"{a} {form.get(b, collections.Counter({b: 1})).most_common(1)[0][0]}")
    cx._subjq = list(dict.fromkeys(out))[:2]
    return cx._subjq


def _photo_fallback(cx):
    """Smart finder stage 5.1: a video shot that found no clip asks for the line's own photo before a card - on, unless the plan says
    "photo_fallback": false or RONA_NO_PHOTO_FALLBACK=1 (.env / the environment)"""
    if (getattr(cx, "plan", None) or {}).get("photo_fallback") is False:
        return False
    return str(netproxy._get("RONA_NO_PHOTO_FALLBACK") or "").strip().lower() not in ("1", "true", "yes", "on")


def _gta_video(cx):
    """is this run's video a GTA 6 one - plan "gta6", a gta_* style, else GTA 6 Farm's own test on its lines (gta6._gta_project) -
    with or without the official pack on this PC (gta6.wants() is False without one)? The photo step never runs there: its
    official-moment tier needs the 'nothing found' entries (_gta_gap_one / _gta_gaps). Asked once a run; a check that fails counts
    as yes (the GTA path as before)"""
    if getattr(cx, "_gta", None) is None:
        try:
            plan = cx.plan or {}
            opts = {}
            with contextlib.suppress(OSError, ValueError, AttributeError):
                with open(os.path.join(cx.root, "job.json"), encoding="utf-8") as fh:
                    opts = (json.load(fh) or {}).get("options") or {}
            if plan.get("gta6") is True or str((opts if isinstance(opts, dict) else {}).get("style") or "").startswith("gta_"):
                cx._gta = True
            elif plan.get("gta6") is not None or not plan.get("shots"):
                cx._gta = False
            else:
                from studio import gta6 as G6
                with open(os.path.join(cx.root, "words.json"), encoding="utf-8") as fh:
                    words = (json.load(fh) or {}).get("words") or []
                S, rows = plan["shots"], []
                for k, s in enumerate(S):
                    a = float(s.get("start", 0))
                    b = float(S[k + 1].get("start", a + 8.0)) if k + 1 < len(S) else a + 8.0
                    rows.append((k, s, a, b, " ".join(str(w.get("w", "")) for w in words
                                                      if isinstance(w.get("s"), (int, float)) and a - 0.05 <= w["s"] < b - 0.05)))
                cx._gta = bool(G6._gta_project(plan, rows))
        except Exception:                              # noqa: BLE001
            cx._gta = True
    return cx._gta


# GTA 6's own names (gta6.GTA_RE without its broad words: "rockstar", "lucia", "trailer [123]", "launch trailer", "extended look")
_GTA_NAMED = re.compile(r"\b(gta|grand theft auto|leonida|vice city|vice beach|jason duval|caminos|grassrivers|port gellhorn|"
                        r"ambrosia|mount kalaga|leonida keys)\b", re.I)


def _gta_named(cx):
    """a GTA 6 video for a commentary video's any-upload rule (cx.anyup, 2026-11-18 review): what the request / plan DECIDED as
    _gta_video (plan "gta6", a gta_* style), else a fifth of its lines (min 3) naming GTA's own names (_GTA_NAMED) in their
    queries / must_show / words - never _gta_video's broad words (an Avengers "trailer 2" breakdown, a Mermaid Melody explainer
    with Lucia and the film Rockstar went official-only, every scene a card). Asked once a run; a check that fails counts as GTA
    (official uploads only: GTA 6 Farm's own switch decides other creators' clips)"""
    if getattr(cx, "_gta_any", None) is None:
        try:
            plan = cx.plan or {}
            opts = {}
            with contextlib.suppress(OSError, ValueError, AttributeError):
                with open(os.path.join(cx.root, "job.json"), encoding="utf-8") as fh:
                    opts = (json.load(fh) or {}).get("options") or {}
            if plan.get("gta6") is True or str((opts if isinstance(opts, dict) else {}).get("style") or "").startswith("gta_"):
                cx._gta_any = True
            elif plan.get("gta6") is not None or not plan.get("shots"):
                cx._gta_any = False
            else:
                words = []
                with contextlib.suppress(OSError, ValueError, AttributeError):
                    with open(os.path.join(cx.root, "words.json"), encoding="utf-8") as fh:
                        words = (json.load(fh) or {}).get("words") or []
                txt = lambda v: " ".join(map(str, v)) if isinstance(v, (list, tuple)) else str(v or "")   # noqa: E731
                S, hits = plan["shots"], 0
                for k, s in enumerate(S):
                    a = float(s.get("start", 0) or 0)
                    b = float(S[k + 1].get("start", a + 8.0) or a + 8.0) if k + 1 < len(S) else a + 8.0
                    said = " ".join(str(w.get("w", "")) for w in words if isinstance(w, dict) and isinstance(w.get("s"), (int, float))
                                    and a - 0.05 <= w["s"] < b - 0.05)
                    hits += bool(_GTA_NAMED.search(f"{txt(s.get('queries'))} {txt(s.get('must_show'))} {said}"))
                cx._gta_any = hits >= max(3, len(S) // 5)
        except Exception:                              # noqa: BLE001
            cx._gta_any = True
    return cx._gta_any


def _psubj(cx, q):
    """the subject a photo's title must name: the plan's, except in a topic explainer / top list on a search that does not say it
    (a photo of Sharp's Sakai factory never names "perovskite")"""
    subj = (cx.plan.get("subject") or "").strip()
    if getattr(cx, "named_all", False) and not (cx.subj_word and cx.subj_word in (q or "").lower()):
        # ...but the photo must name what the search names: test 7's unfiltered "Japan valley" took "Valley Gallery.jpg", "factory
        # China" a 1978 ceramics workshop. The search's own names (capitalised words, a year / number); none = no filter
        named = [w for w in (q or "").split() if w[:1].isupper() or any(c.isdigit() for c in w)]
        return " ".join(named[:2]) or None
    return subj or None


# capitalised search words that never name a shot's own thing (a month, a day, a media / generic word, a rank, a country
# acronym): a photo title never has to carry them
_SHOT_NAME_SKIP = set((
    "footage stock video photo image official news trailer teaser edition episode season part chapter series report update "
    "interview documentary clip scene live breaking exclusive full new old first last best top great big modern ancient early "
    "late final military army navy air force forces marine marines corps soldier soldiers troops war world launch launcher "
    "missile missiles system systems truck drone drones radar strait president prime minister general admiral king queen "
    "north south east west northern southern eastern western central united kingdom republic national international state "
    "states city inc corp company group the and of in on ii iii iv us usa uk eu un uae ussr tv ai ceo hq dc nyc la "
    "january february march april may june july august september october november december "
    "monday tuesday wednesday thursday friday saturday sunday islands isles key keys beach coast ocean valley desert "
    "mountains rally atlantic pacific arctic mediterranean caribbean baltic adriatic aegean").split()) | _NAME_SKIP


def _vlang(cx):
    """the video's language (cx.lang: _setup reads it once a run, studio.vlang - 2026-11-16, bug mwf3kh6m); None = not read (a
    context built by hand): English, as before"""
    return getattr(cx, "lang", None)


def _spoken(cx, shot, pad=1.0):
    """the words spoken over this shot (pad s before its start to its end) as photo words - words.json, read once per run"""
    words = getattr(cx, "_said_words", None)
    if words is None:
        try:
            words = json.load(open(os.path.join(cx.root, "words.json"), encoding="utf-8"))["words"]
        except (OSError, ValueError, KeyError, TypeError):
            words = []
        cx._said_words = words
    a = float(shot.get("start", 0)) - pad
    b = float(shot.get("end", float(shot.get("start", 0)) + 8.0))
    return set(_pwords(" ".join(str(w.get("w", "")) for w in words
                                if isinstance(w.get("s"), (int, float)) and a <= w["s"] < b)))


def _shot_names(cx, shot, said=None):
    """the things THIS shot is about, from its searches: names - an acronym / model number first (HIMARS, PAC-3, DF-21), then a
    capitalised word (Patriot, Leshan, Switchblade) - that are SPOKEN over the shot and are not the video's subject or a generic
    word. [] = the line names nothing (or no words.json, or a commentary video): the shot searches exactly as before.
    Why (a member's War Tech video "Taiwan's Porcupine Weapons", 2026-11-06: 140 of 155 shots to redo): the planner's last
    search is a safe generic one ("military launcher truck"), and when the named ones found nothing its first hit was taken -
    a 1941 Katyusha for HIMARS, a TOW team for Patriot, a drone light show for Switchblade; only the video's subject was checked.
    said = the words to count as spoken (studio.smartlib's reading of a non-English line: what is said + the English names of
    it - x F2); None = the words said over the shot (_spoken), as the fetch reads them"""
    qs = [q for q in (shot.get("queries") or []) if q]
    if not qs or getattr(cx, "com", False):
        return []
    said = _spoken(cx, shot) if said is None else said
    if not said:
        return []
    subj = set(_pwords(cx.plan.get("subject") or "")) | ({cx.subj_word} if getattr(cx, "subj_word", None) else set())
    out = []
    for q in qs:
        named = [t for t in re.findall(r"[A-Za-z0-9][A-Za-z0-9-]*", q)
                 if t.isupper() or t[:1].isupper() or any(c.isdigit() for c in t)]
        named.sort(key=lambda t: not (t.isupper() or any(c.isdigit() for c in t)))   # acronyms / model numbers first
        for t in named:
            w = (_pwords(t) or [""])[0]
            if w and not w.isdigit() and w in said and w not in subj and w not in _SHOT_NAME_SKIP and w not in out:
                out.append(w)
    return out


def _pool_setup(cx):
    """cx.pool = the subject's own photos (studio.subjectpool: its Wikipedia article's images, its Commons category, a Commons
    search on its name - found once, 0 requests on a 2nd run) and cx.archive = most years the voice-over says are before SP.ARCHIVE_YEAR (1960): no
    Creative Commons film of it exists, so its real photos go before any YouTube search. Off for commentary videos (their own
    rules), plan.json "pool": false or RONA_NO_POOL=1; plan.json "archive" true / false decides the era."""
    from studio import subjectpool as SP
    cx.pool, cx.archive = None, False
    if cx.com or cx.plan.get("pool") is False or os.environ.get("RONA_NO_POOL"):
        return
    try:
        words = json.load(open(os.path.join(cx.root, "words.json"), encoding="utf-8"))["words"]
    except (OSError, ValueError, KeyError):
        words = []
    cx.archive = SP.era(words, cx.plan) == "archive"
    cx.words = words
    subject = (cx.plan.get("subject") or "").strip()
    if cx.plan.get("list") and not subject:            # a top list (plan_gemini.apply_list): each entry's own photos
        try:
            pools = SP.build_list(cx.slug, cx.plan, log=netproxy.say, years=SP.years(words))
        except Exception as e:
            netproxy.say(f"[fetch] list photos: not found ({str(e)[:80]}) - every shot searches by itself")
            return
        if not len(pools):
            return
        cx.pool = pools
        idx = {str(s["id"]): i for i, s in enumerate(cx.plan["shots"])}
        ent = {str(s["id"]): s.get("entry") for s in cx.plan["shots"]}
        for sid, e in cx.reg.items():
            p = pools.get(ent.get(sid)) if isinstance(e, dict) and e.get("pool") and sid in idx else None
            if p:
                p.claim(idx[sid], e["pool"])
        netproxy.say(f"[fetch] list photos: {len(pools)} real photos for {len(pools.pools)} of {len(cx.plan['list'])} entries "
                     f"(" + ", ".join(f"{k} {len(v)}" for k, v in pools.pools.items()) + ") - for photo shots, and before a weak clip")
        return
    if not subject:
        return
    try:
        photos = SP.build(cx.slug, subject, log=netproxy.say, years=SP.years(words))
    except Exception as e:                     # no internet / Wikimedia down: the shots search as before
        netproxy.say(f"[fetch] subject photos: not found ({str(e)[:80]}) - every shot searches by itself")
        return
    if not photos:
        return
    cx.pool = SP.Pool(cx.slug, photos)
    idx = {str(s["id"]): i for i, s in enumerate(cx.plan["shots"])}
    for sid, e in cx.reg.items():              # photos earlier runs placed (a redo, a resumed fetch) still count
        if isinstance(e, dict) and e.get("pool") and sid in idx:
            cx.pool.claim(idx[sid], e["pool"])
    netproxy.say(f"[fetch] subject photos: {len(cx.pool)} real photos of '{subject}'"
                 + (f" - an archive video (most years said are before {SP.ARCHIVE_YEAR}): its real photos go before any YouTube search"
                    if cx.archive else " - for photo shots, and before a weak clip"))


def _says_subject(cx, shot, sw=None):
    """the subject's word (sw: another one - the films' _film_subject word) is SPOKEN over this shot (its start to the next shot's
    start). Not its searches: test 9's planner glued "Francisco Franco" onto the searches of lines about Hoare, Churchill and the
    generals, and Franco's photos went there"""
    sw = sw or cx.subj_word
    words = getattr(cx, "words", None)
    if not words:
        return any(sw in q.lower() for q in shot.get("queries", []))
    shots = cx.plan.get("shots", [])
    i = next((n for n, s in enumerate(shots) if s is shot or str(s.get("id")) == str(shot.get("id"))), None)
    a = float(shot.get("start", 0))
    b = float(shots[i + 1]["start"]) if i is not None and i + 1 < len(shots) else a + 8.0
    return any(sw in str(w.get("w", "")).lower() for w in words if a - 0.2 <= w.get("s", -1) < b)


def _pool_pick(cx, si, sid, shot, say, floor=POOL_MIN, ok=None):
    """the subject photo that best shows this shot's words (match >= floor, each photo at most twice, never in shots close
    together) -> its sources.json entry, or None. ok(dest, what) -> False = this photo is not used here (a soft redo shot's bar,
    _do_shot's photo_ok - footage round 3, gap 18): given back, the pool's next one is tried"""
    from studio import subjectpool as SP
    if not cx.pool:
        return None
    pool = cx.pool.get(shot.get("entry")) if isinstance(cx.pool, SP.Pools) else cx.pool   # (a list: this entry's own photos)
    if not pool:
        return None
    only = None
    # (footage round 3, gap 32: the pool holds the LIVING subject - a great white on the C2 megalodon line, asked before the Commons
    # fossil search on an image shot, or as the empty / weak shot's fallback: on an extinct animal's line, plan "nofilm_name", only
    # a photo whose title / description names that animal - a "Megalodon" video's own photos do. A deep-time line keeps the pool)
    nfn = shot.get("nofilm_name") if not getattr(cx, "com", False) else None
    if nfn:
        norm = lambda t: " " + " ".join(re.findall(r"[a-z0-9]+", str(t).lower()))   # ("T. rex" names "t rex", as _do_shot's)
        only = {p["file"] for p in getattr(pool, "photos", [])
                if norm(nfn) in norm(f"{p.get('title', '')} {p.get('desc', '')}")}
        if not only:
            return None
    if cx.plan.get("topic") and cx.subj_word and not _says_subject(cx, shot):   # a topic explainer: the subject's photos only
        # on lines about it (never a perovskite cell on Bell Labs) - or, on a line that names one of the subject's own members, the
        # photos whose title / description names it (member report 2026-11-10: "Dickinsonia was a flat oval of ribbed segments"
        # ended NOTHING FOUND while the pool held File:DickinsoniaCostata.jpg - 0.99 for its words)
        # (footage round 3, gap 5: never by a word of the line's own PLACES - "Dickinsonia fossil from the White Sea cliffs,
        # Russia" made a Cyclomedusa disc described '... White Sea, Russia' eligible, and a sibling scoring 0.98 qualifies so too)
        # (...but a line that names ONLY places keeps them - "at Mistaken Point, Newfoundland", "the biggest is Lake Superior": a
        # member that IS a place, its own photo the right one, still at POOL_NAMED - the fix-up review 2026-11-12: [] lost them)
        places = {w for p in _line_places(cx, shot) for w in _pwords(p)}
        said = _shot_names(cx, shot)
        names = [n for n in said if n not in places] or said
        named = {p["file"] for p in getattr(pool, "photos", []) if names and any(
            re.search(rf"\b{re.escape(n)}", f"{p.get('title', '')} {p.get('desc', '')}".lower()) for n in names)}
        only = named if only is None else named & only          # (gap 32: and the extinct animal's own, above)
        if not only:
            return None
        floor = max(floor, POOL_NAMED)               # (gap 5: eligible by its title only - it must clearly show the line too)
    texts = SP.shot_texts(shot, shot.get("entry") or cx.plan.get("subject"), _vlang(cx))
    dest = os.path.join(cx.media, f"shot_{sid}.jpg")
    cl, shown = getattr(cx, "claims", None), set()
    for _ in range(POOL_TRIES):
        kw = {} if only is None else {"only": only}
        if shown:
            kw["exclude"] = shown
        got = pool.pick(si, texts, floor, **kw)
        if not got:
            return None
        p, m = got
        try:
            from PIL import Image
            _pic_out(dest, im=Image.open(os.path.join(pool.dir, p["file"])).convert("RGB"))
        except Exception:
            pool.give_back(si, p["file"])
            return None
        if ok is not None and not ok(dest, f"subject photo '{p['title'][5:65]}'"):   # (gap 18: before the claim - nothing to undo)
            pool.give_back(si, p["file"])
            shown.add(p["file"])
            continue
        # (on screen now: no search brings the same picture to another shot - the pool's own 2 uses stay its call). One a search
        # put on another shot: the pool's next photo over the floor (the code review 2026-11-11: Ediacaran shot 11 ended a card -
        # its best photo, the diorama, was on shot 2 from a search, and the next free one was never tried)
        if cl is not None and not cl.photo(p.get("url") or p["file"], dest, pool=p["file"]):
            pool.give_back(si, p["file"])
            shown.add(p["file"])
            say(f"subject photo '{p['title'][5:65]}' is the same picture another shot shows already (from a search) - not used")
            continue
        say(f"subject photo '{p['title'][5:65]}' (match {m:.3f})")
        return {"platform": "wikimedia", "title": p["title"], "url": p.get("url"), "license": p.get("license", ""),
                "author": p.get("author", ""), "file": f"media/shot_{sid}.jpg", "from": 0, "to": 0, "kind": "image",
                "query": "subject photos", "match": m, "pool": p["file"]}   # (a list: the file name inside its entry's pool)
    return None


# ---------------------------------------------------------------- the voice-over's names, places and setting (member report 2026-11-10)
def _names_setup(cx):
    """cx.vruns = the voice-over's names, whole (subjectpool.name_runs), cx.vsaid = them in lower case, cx.multi = the multi-word
    ones (title_relevant's whole-name test - never one that glues the subject's own word to another: "the Florida Learjet 60
    crash", "Aviation Week's Learjet" made the real crash film half of 'Florida Learjet', the fix-up review 2026-11-11),
    cx.vplaces = the ones that are places, cx.vpaired = the state the voice-over / the plan puts each of them in
    (subjectpool.town_states), cx.setting = the subject's place word said on its own ("Stargate Abilene": abilene - every line's
    place too). cx.sp_head = the animal of a wildlife video ("shark": subjectpool.species_head - the planner's whole subject first,
    plan "subject_full", as the Gemini planner cuts "Great White Shark" to "Great White"), cx.vspecies = its species phrases
    (subjectpool.video_species), cx.vsp_alias = the ones it gives as one animal under two names (subjectpool.species_aliases),
    cx.vwords = the voice-over's words (footage round 3, gap 12: _line_species). A commentary video:
    none of it (its own title rules)."""
    from studio import subjectpool as SP
    cx.vruns, cx.vsaid, cx.multi, cx.vplaces, cx.setting, cx.vpaired = [], set(), [], set(), set(), {}
    cx.sp_head, cx.vspecies, cx.vwords, cx.vsp_alias = "", {}, [], {}
    if getattr(cx, "com", False):
        return
    try:
        words = json.load(open(os.path.join(cx.root, "words.json"), encoding="utf-8")).get("words") or []
    except (OSError, ValueError, AttributeError):
        words = []
    if not words:
        return
    shots = cx.plan.get("shots", [])
    texts = [str(s.get("must_show") or "") for s in shots] + [str(q) for s in shots for q in (s.get("queries") or [])]
    text, ms = " ".join(texts), " | ".join(str(s.get("must_show") or "") for s in shots)
    cx.vruns = SP.name_runs(words)
    cx.vsaid = {r["name"].lower() for r in cx.vruns}
    sw, subj = getattr(cx, "subj_word", "") or "", set(_nwords(cx.plan.get("subject") or ""))
    cx.multi = sorted({r["name"] for r in cx.vruns if len(_nwords(r["name"])) > 1
                       and not (sw and sw in _nwords(r["name"]) and not set(_nwords(r["name"])) <= subj)})
    cx.vplaces = SP.place_names(cx.vruns, text, ms)
    vo = " ".join(str(w.get("w", "")) for w in words)
    cx.vpaired = SP.town_states(cx.vplaces, texts + [vo])
    cx.setting = SP.setting_words(cx.plan.get("subject") or "", words, text, ms)
    # gap 12: the species rule (no animal subject: off). The must_shows count for the head too: a voice-over that says only "great
    # whites" leaves the cut subject "Great White" its head in the planner's "Great white shark breaching ..."
    mss = [str(s.get("must_show") or "") for s in shots]
    subj_sp = cx.plan.get("subject_full") or cx.plan.get("subject") or ""
    cx.vwords = words
    cx.sp_head = SP.species_head(subj_sp, [vo] + mss)
    cx.vspecies = SP.video_species(cx.sp_head, [vo] + mss, subj_sp) if cx.sp_head else {}
    # (the round 3 review: one animal under two names - "the Asian giant hornet, nicknamed the murder hornet" - is one species)
    cx.vsp_alias = SP.species_aliases(cx.sp_head, [vo] + mss) if cx.sp_head else {}


def _line_species(cx, shot):
    """the species THIS line names (subjectpool.line_species: a lower-case phrase said over it - start-0.3 to its end, as
    _line_places - or in its own must_show, never a split piece's parent's: ms_parent) -> ({key: modifier words}, the line's words
    for the 'vs' rule); ({}, "") = no species, or no animal subject (footage round 3, gap 12)"""
    head = getattr(cx, "sp_head", "")
    if not head or getattr(cx, "com", False):
        return {}, ""
    from studio import subjectpool as SP
    a = float(shot.get("start", 0)) - 0.3
    b = float(shot.get("end", a + 8.3))
    said = " ".join(str(w.get("w", "")) for w in getattr(cx, "vwords", None) or ()
                    if isinstance(w.get("s"), (int, float)) and a <= w["s"] < b)
    ms = "" if shot.get("ms_parent") else str(shot.get("must_show") or "")
    return SP.line_species(head, said, ms, getattr(cx, "vspecies", None), getattr(cx, "vsp_alias", {})), f"{said} {ms}"


def _line_places(cx, shot, setting=True):
    """the places THIS line names: spoken over it, in its must_show (a name the voice-over says) and the video's setting - only the
    voice-over's names that are places (cx.vplaces). [] = it names no place: no place test for it. setting=False: the line's own
    places only (footage round 3, gap 2(a) review: the setting is every line's place for place_reason's refusals, but a closest
    clip's title must name only what the line itself says or shows - the Stargate lines naming no town lost their right closest
    clips for not naming Abilene). 2026-11-16 (the review of bug mwf3kh6m): a non-English voice-over's line also names the
    places of its English caption (_caption_places; a plan made before the caption: none - its searches' countries are a rule of
    their own, _search_countries) - its own names are in its language ('Floride', 'Alemania', 'Londres': no place the gazetteer
    knows), so a French line about Florida named none and a Philippines clip stood in for it"""
    cap = _caption_places(cx, shot)
    runs, vpl = getattr(cx, "vruns", None), getattr(cx, "vplaces", None)
    if not runs or not vpl:
        return cap
    from studio import subjectpool as SP
    a = float(shot.get("start", 0)) - 0.3
    b = float(shot.get("end", a + 8.3))
    ms = str(shot.get("must_show") or "")
    names = [r["name"] for r in runs if a <= r["s"] < b and r["name"].lower() not in SP.MONTHS_DAYS]
    names += [r["name"] for r in runs if re.search(rf"(?<![A-Za-z]){re.escape(r['name'])}(?![A-Za-z])", ms, re.I)]
    names += [r["name"] for r in runs if setting and r["name"].lower() in getattr(cx, "setting", ())]
    out = [n for n in dict.fromkeys(names) if n.lower() in vpl]
    return out + [p for p in cap if p.lower() not in {n.lower() for n in out}]


def _caption_places(cx, shot):
    """a non-English voice-over's line: the places its English caption must_show_en names (a split piece: its parent's - the same
    line's), read as a title's places are (subjectpool.title_places: countries, states, a town with its region, a county, a lake)
    and its names holding a place word ("Mistaken Point", "Dead Sea": subjectpool.PLACE_WORD, as the voice-over's own names are
    read on an English video) -> [name] (2026-11-16, the review of bug mwf3kh6m: 'En Floride' names no place the gazetteer
    knows). [] = an English video, a commentary one, a shot without the caption: as before - a plan made before it is judged by
    its searches' COUNTRIES (_search_countries: its searches' places read as the line's own refused right clips, 2026-11-16)"""
    from studio import gate as G
    en = " ".join(str(shot.get("must_show_en") or "").split())
    if not en or getattr(cx, "com", False) or not G.foreign(_vlang(cx)):
        return []
    from studio import subjectpool as SP
    local, region, _towns = SP.title_places(en)
    runs = SP.name_runs([{"w": w} for w in ["-"] + en.split()])   # (a word before it: a name may open the caption)
    named = [r["name"] for r in runs if SP.PLACE_WORD.search(r["name"])]
    return list(dict.fromkeys([p.title() for p in sorted(local | region)] + named))


def _search_countries(cx, shot, lplaces=()):
    """a non-English voice-over's shot WITHOUT the English caption - a plan made before it: every member's plan, the reporter's
    own video when its missing shots are searched again - the countries its first 2 searches name (subjectpool.text_countries: a
    country, a state / province -> its country; never the generic third one, gate.wanted's) -> {ISO code: [names]}; when they
    name one, a town they write (subjectpool.town_countries: 'Tokyo skyline night aerial' beside 'Shanghai skyline at night') and
    the line's own places (lplaces: _line_places, its voice-over's - 'Canada' said in French, with no name of their own) add
    their countries. fetch refuses a hit before any download, and a closest clip, only when its title names another country -
    none of these, none the video names elsewhere (_video_countries) - subjectpool.country_reason: 'Typhoon Haiyan ...
    Philippines coast' for 'En Floride, ...' (its search 'Florida hurricane damage aerial'), 'Tesla Shanghai Gigafactory' for 'Hoy
    en Alemania, ...'. 2026-11-16, bug mwf3kh6m (the branch's 2nd final check): read as the line's own places, its searches'
    places refused right clips on this PC's real plans - 18.5% of their shots got places their line never names, glued names
    became places ('Asian City Skyline', 'Great White Shark Seal Island'), 'North Texas' / 'South Texas' clips were refused for
    'West Texas' searches, 'Wall Street ...' for 'New York financial district', the 1st search's own 'Tokyo, Japan skyline' for a
    2nd search naming Shanghai. {} = an English video, a commentary one, a shot with the caption (its places: _caption_places),
    searches naming no place the gazetteer knows: no country rule, the closest clip is used and flagged for the line check as
    before"""
    from studio import gate as G
    if getattr(cx, "com", False) or not G.foreign(_vlang(cx)) or str(shot.get("must_show_en") or "").strip():
        return {}
    from studio import subjectpool as SP
    out, more = {}, {}
    for q in (shot.get("queries") or [])[:2]:
        q = " ".join(str(q or "").split())
        for d, got in ((out, SP.text_countries(q, search=True)), (more, SP.town_countries(q))):
            for c, ns in got.items():
                d[c] = list(dict.fromkeys(d.get(c, []) + ns))
    if not out:                                     # (a bare town alone never turns the rule on: 'Darwin Island', 'Barro ...')
        return {}
    for c, ns in more.items():
        out[c] = list(dict.fromkeys(out.get(c, []) + ns))
    for p in lplaces or ():
        for c in {**SP.text_countries(str(p), search=True), **SP.town_countries(str(p))}:
            out.setdefault(c, [])
    return out


def _video_countries(cx):
    """the countries the whole video names - every search of its plan, every name its voice-over says (cx.vsaid: 'Panama',
    'Canada', 'Texas' are said so in French too) - as ISO codes, read once a run (subjectpool.text_countries). The country rule
    (_search_countries) lets a title naming only such countries through, as place_reason lets a place the voice-over says
    anywhere through (2026-11-16, bug mwf3kh6m: this PC's real plans - an Ediacaran line 'in Namibia, Australia and Canada'
    whose first 2 searches name Namibia and Australia kept its Mistaken Point, Canada clips; 'Why Panama Holds a Major Key to Our
    Biodiversity' a line on Barro Colorado Island)"""
    got = getattr(cx, "_vcc", None)
    if got is None:
        from studio import subjectpool as SP
        texts = [str(q) for s in (getattr(cx, "plan", None) or {}).get("shots") or [] if isinstance(s, dict)
                 for q in (s.get("queries") or []) if q] + sorted(getattr(cx, "vsaid", ()) or ())
        got = cx._vcc = frozenset(c for t in texts for c in SP.text_countries(" ".join(t.split()), search=True))
    return got


_CH_PLAIN = set("the official tv channel inc llc ltd media careers developer developers news studio studios group corp corporation "
                "company co hq live video videos films productions global world us usa".split())
_CH_LOCAL = re.compile(r"news|tv|tourism|visit|cvb")


def _owner(c, q, said, places=()):
    """the hit's channel is the line's own thing or place: every word of its name is a word the query or the line says (The White
    House, Oracle, NVIDIA Developer, OpenAI), or a news / tourism channel named after one of the line's places (CBC News NL -
    Newfoundland and Labrador, AbileneTexasCVB). Member report 2026-11-10: The White House's own upload of the Stargate
    announcement was dropped as an 'off-topic title' (the White House was its channel, not its title) and a re-upload with
    another channel's logo was used; Oracle's own Abilene film never got a try"""
    ch = str(c.get("channel") or c.get("uploader") or "")
    if not ch:
        return False
    ws = [w for w in _pwords(ch) if w not in _CH_PLAIN]
    if ws and set(ws) <= (set(_pwords(q)) | set(said or ())):
        return True
    sq = re.sub(r"[^a-z0-9]", "", ch.lower())
    return bool(_CH_LOCAL.search(sq)) and any(len(p) > 3 and re.sub(r"[^a-z0-9]", "", p.lower()) in sq for p in places)


def _chan_bans(cx, shot):
    """the channels the review banned for THIS shot, applied before any download (footage round 3, gap 15: a refused channel reached
    fetch only as the video ids of searches.json - its NEXT upload was downloaded, then refused by review._redo_check) - the same
    rule review._redo_check refuses a new clip by afterwards (review._mark_chans: the shot's own burnt-in-mark refusals; a channel
    refused so on MARK_SHOTS+ shots: every shot). Never plan.json's "avoid_channels" (every channel refused on ANY shot: it would
    undo MARK_SHOTS and the 11-11 fix) -> channel keys (review._chan); set() = a plan with no verdict yet (a first fetch never even
    imports review). A commentary video: only its RE-UPLOADERS (review._mark_chans com=True - 2026-11-18 review: a re-uploader
    refused for its logo came back with its next upload; its official channels' own logo never bans them)"""
    plan = getattr(cx, "plan", None) or {}
    if not any(isinstance(s, dict) and (s.get("avoid_channels") or s.get("miss_why")) for s in plan.get("shots") or []):
        return set()
    from studio import review as RV                     # (lazy: review has no top-level fetch import - no cycle)
    own, wide = RV._mark_chans(plan, com=bool(getattr(cx, "com", False)))
    return own.get(shot.get("id"), set()) | wide


def _chan_banned(bans, ch):
    """gap 15: a hit / film of a channel _chan_bans holds -> the reason (the review's own words for it); None = fine"""
    if not bans or not ch:
        return None
    from studio import review as RV
    return (f"channel refused by the review for a burnt-in mark: '{ch}' (on this shot, or on {RV.MARK_SHOTS}+ shots)"
            if RV._chan(ch) in bans else None)


def _alt_named(cx, shot, q, names):
    """the closest REFUSED clip (the picture check said no) may still stand in for the line only when its search names the line's
    own thing (a name spoken over it, the subject) or shares 2+ words with what is said over it. Member report 2026-11-10 (a real
    run of the Stargate sample): "This is Abilene, a city of about 125,000 people" kept an aerial of Corpus Christi at 0.003 from
    the planner's generic 'small Texas city drone footage' - a wrong city flagged for the line check. True = no words known here
    (no words.json words, no plan text): the old rule. 2026-11-16 (bug mwf3kh6m: a French video's every closest clip was refused -
    an English search never shares a word with French speech, 157 of its 306 shots became cards): on a non-English voice-over
    (cx.lang) the line's words are its English caption must_show_en (never a split piece's parent's); none = no words known, the
    old rule (_alt_place_ok after it still checks a place the line names against the clip's title - its review: the places its
    caption names too, _line_places; a plan made before the caption: its searches' countries, _search_countries)"""
    from studio import gate as G
    if G.foreign(_vlang(cx)):
        said = set(_pwords("" if shot.get("ms_parent") else shot.get("must_show_en") or ""))
    else:
        said = set(_spoken(cx, shot)) | set(_pwords(shot.get("text", "")))
    if not said:
        return True
    qw = [w for w in dict.fromkeys(_pwords(q)) if w not in _GENERIC]
    named = (set(names or ()) | set(_pwords(cx.plan.get("subject") or "")) | set(getattr(cx, "setting", ()))
             | ({cx.subj_word} if getattr(cx, "subj_word", "") else set()))
    return any(w in named for w in qw) or sum(1 for w in qw if w in said) >= 2


def _alt_place_ok(title, lplaces):
    """the closest REFUSED clip on a line that names a place may stand in only when its TITLE names one of the line's local places
    (its towns / sites; a line naming only a state or a country: one of those) - the picture check refused it, so nothing but its
    title vouches for the place (footage round 3, gap 2(a): _alt_named reads the search's words only - an 'Abilene Texas downtown
    aerial' search's "Historic Old West Town in Texas 4K" passed the title place rule (Texas is said) and stood in for Abilene).
    True = the line names no place. 'Downtown Abilene After Rain' (round 2's kept 0.003 clip) still stands in. lplaces = the line's
    OWN places (_line_places setting=False); a state's direction part is local ("West Texas Cattle Ranch Drone 4K" for "West
    Texas offered cheap land" - the round 3 review)"""
    if not lplaces:
        return True
    from studio import subjectpool as SP
    names = SP.gazetteer()["names"]
    local = [p for p in lplaces if p.lower() not in names or SP._DIRPART.fullmatch(p.lower())] or list(lplaces)
    return any(SP.has_name(title or "", p) for p in local)


# ---------------------------------------------------------------- the planner's generic search goes last (member report 2026-11-10)
# The Ediacaran sample's first fetch: shot 7 ("Ediacaran biota fossils on a rock surface") took a rock-polishing channel's "Mud
# Rocks FULL of Fossils" on try 7 from the planner's third search 'fossil rock surface close up' - its share of the tries came
# while both Ediacaran searches still had untried hits. On a line that names something, a search naming none of it goes after
# every search that does (and after their 2nd turns), keeps none of their tries, and its hits must name a word of the line (its
# must_show or the words said over it). Measured on this PC's 173 reviewed search clips: 26 came from such a search on a line
# naming something - 16 refused by the review, 5 passed; the title rule drops 7 of those 16 and 1 of the 5.
def _line_names(cx, shot):
    """the things THIS line names -> [name]: the voice-over's names (subjectpool.name_runs: cx.vruns) said over the shot or named
    by its own must_show (never a split piece's parent's - ms_parent: Ediacaran shot 10 says "crawled slowly over microbial mats",
    its must_show is its parent's Dickinsonia), the subject's word said over it or in that must_show, the video's setting ("Abilene"
    of "Stargate Abilene", every line's place). [] = it names nothing (no words.json, a commentary video): its searches keep their
    order and their hits. Never the searches' own words: the planner put the subject into searches of lines that do not say it"""
    if getattr(cx, "com", False) or not getattr(cx, "vruns", None):
        return []
    from studio import subjectpool as SP
    a = float(shot.get("start", 0)) - 0.3
    b = float(shot.get("end", a + 8.3))
    ms = "" if shot.get("ms_parent") else str(shot.get("must_show") or "")
    out = [r["name"] for r in cx.vruns if r["name"].lower() not in SP.MONTHS_DAYS
           and not r["name"].isdigit() and (a <= r["s"] < b or (ms and SP.has_name(ms, r["name"])))]
    out += sorted(getattr(cx, "setting", ()) or ())
    sw = getattr(cx, "subj_word", "")
    if sw and (sw in ms.lower() or sw in _spoken(cx, shot)):
        out.append(sw)
    return list(dict.fromkeys(out))


def _said_text(cx, shot):
    """the words said over THIS shot (start-0.3 to its end, as _line_species / _line_places read them), as one text"""
    words = getattr(cx, "vwords", None)
    if not words:
        _spoken(cx, shot)                                    # (its words.json, read once a run: cx._said_words)
        words = getattr(cx, "_said_words", None) or ()
    a = float(shot.get("start", 0)) - 0.3
    b = float(shot.get("end", a + 8.3))
    return " ".join(str(w.get("w", "")) for w in words if isinstance(w, dict) and isinstance(w.get("s"), (int, float))
                    and a <= w["s"] < b)


def _en_names(cx, shot, names, skip=()):
    """the line's names in ENGLISH - for a match against English words: the literal stock rule's clip words (stage 5.4), the
    member's library rows (studio.smartlib). 2026-11-17, the Smart finder x F2 notes: a non-English voice-over names its things in
    its own language and 'Floride' refused a 'florida' stock clip. Each name: itself when the shot's English caption must_show_en
    writes it (the plan's own English - 'Tesla' reads the same; never a split piece's parent's caption), else its English name
    (subjectpool.english_name: the map files' countries and states in the studio's languages, big places, common names - 'Floride'
    -> 'Florida', 'Allemagne' -> 'Germany', 'Brasilien' -> 'Brazil'), else itself; then the English names of the places the words
    said over the shot hold that no name run caught (subjectpool.english_places: "l'Allemagne", 'Statue de la Liberté', an Arabic
    line - no capitals there). skip = words never to give (the video's setting, which every line carries) - as said or in English.
    Local tables only, never a network call. An English video or a commentary one: `names` itself, unchanged.
    Its review (2026-11-17): a name said over the shot gets its English name only as the words around it read
    (english_places in the video's language: never an everyday word at a sentence's head - "Para entender ..." is no Pará -, never
    the tail of a longer written name - the run 'Island' of "Long Island" is no Iceland); one its must_show names (said elsewhere)
    by itself (english_name); a place english_places reads inside a name run is never added again ("Salvador Dalí" no El
    Salvador, "Windmills in Holland" no Netherlands next to Holland); the caption test with the accents off ('Dalí' / 'Dali')"""
    from studio import gate as G
    lang = _vlang(cx)
    if getattr(cx, "com", False) or not G.foreign(lang):
        return names
    from studio import subjectpool as SP
    fold = SP._exo_key
    cap = "" if shot.get("ms_parent") else fold(" ".join(str(shot.get("must_show_en") or "").split()))
    said = _said_text(cx, shot)
    named = {fold(w) for r in getattr(cx, "vruns", None) or () if isinstance(r, dict) for w in r.get("words") or ()}
    found = SP.english_places(said, lang, named)
    fsaid = fold(said)
    out = []
    for n in names or ():
        fn = fold(n)
        if cap and SP.has_name(cap, fn):
            out.append(n)
        elif SP.has_name(fsaid, fn):                         # (said over the shot: as its words there read)
            out += [e for raw, e in found if SP.has_name(fold(raw), fn)] or [n]
        else:
            out.append(SP.english_name(n, lang) or n)
    out += [e for raw, e in found if not any(SP.has_name(fold(n), fold(raw)) for n in names or ())]
    no = {str(x).lower() for x in skip or ()}
    no |= {SP.english_name(x, lang).lower() for x in list(no) if SP.english_name(x, lang)}
    return [n for n in dict.fromkeys(out) if str(n).lower() not in no]


def _owner_text(cx, shot):
    """what THIS line says and shows, as written - the words said over it (start-0.3 to its end, as _line_species), its own
    must_show (never a split piece's parent's), its overlays' kickers / texts - for gate.owner_mark (footage round 3, batch 12, the
    test day's shark 12: "The BBC's Planet Earth filmed these seal hunts ...", kicker "BBC"). Never the searches: the planner put
    names into searches of lines that do not say them"""
    words = getattr(cx, "vwords", None)
    if not words:
        _spoken(cx, shot)                                    # (its words.json, read once a run: cx._said_words)
        words = getattr(cx, "_said_words", None) or ()
    a = float(shot.get("start", 0)) - 0.3
    b = float(shot.get("end", a + 8.3))
    said = " ".join(str(w.get("w", "")) for w in words if isinstance(w.get("s"), (int, float)) and a <= w["s"] < b)
    ov = [str(o.get(k) or "") for o in shot.get("overlays") or [] if isinstance(o, dict) for k in ("kicker", "text")]
    ms = "" if shot.get("ms_parent") else str(shot.get("must_show") or "")
    return " | ".join(x for x in [said, str(shot.get("text") or ""), ms, *ov] if x.strip())


def _photo_short(cx, q):
    """the every-Nth subject photo's short search after the whole one: its first 2 words - never cut INSIDE the subject's phrase
    (footage round 3, batch 12, the test day's sharkgw 14: 'Nicole Great White South Africa Australia' became 'Nicole Great' and
    found a woman named Nicole): the cut runs on through the subject's words ('Nicole Great White') -> [] or [the short form]"""
    toks = [t for t in re.split(r"\W+", q or "") if t]
    plan = getattr(cx, "plan", None) or {}
    sw = set(_nwords(plan.get("subject"))) | set(_nwords(plan.get("subject_full")))
    sw |= {w for w in (getattr(cx, "subj_word", ""), getattr(cx, "sp_head", "")) if w}
    cut = 2
    while cut < len(toks) and toks[cut - 1].lower() in sw and toks[cut].lower() in sw:
        cut += 1
    return [" ".join(toks[:cut])] if len(toks) > cut else []


_NAMING = ("named", "called", "nicknamed", "dubbed", "christened")   # ... and "known as": the words that give an animal its name


def _given_name(words, i):
    """the voice-over's name run starting at words[i] is a name GIVEN to something - right after "named" / "called" / "nicknamed" /
    "dubbed" / "christened" / "known as" (an article between: "nicknamed the Queen") -> True"""
    pw = []
    for k in range(i - 1, max(-1, i - 4), -1):
        t = str((words[k] or {}).get("w", "")) if 0 <= k < len(words) and isinstance(words[k], dict) else ""
        if t.rstrip("\"')]").endswith((".", "!", "?", ";", ":")):
            break                                            # (the sentence before: never its words)
        w = re.sub(r"[^a-z]", "", t.lower())
        if w:
            pw.insert(0, w)
    if pw and pw[-1] in ("the", "a", "an"):
        pw.pop()
    return bool(pw) and (pw[-1] in _NAMING or pw[-2:] == ["known", "as"])


def _photo_namesakes(cx, shot, lplaces=()):
    """a wildlife video's line that gives its animal a NAME ("a tagged great white named Nicole") -> those names (the voice-over's
    names said over the line - never a place, a month, the subject's or a species' words); [] = none, or no animal subject
    (footage round 3, batch 12: _namesake_photo). Batch 13 (the code review of batch 12: 'Jaws', 'Gansbaai', "BBC's Planet Earth"
    and 'South African' were taken for the shark's name - the Jaws poster and a Gansbaai cage-diving boat refused on their own
    image lines): only a name the voice-over GIVES - right after "named" / "called" / "nicknamed" / "dubbed" / "known as" (_given_name)"""
    head = getattr(cx, "sp_head", "")
    runs = getattr(cx, "vruns", None)
    words = getattr(cx, "vwords", None) or ()
    if not head or not runs or not words or getattr(cx, "com", False):
        return []
    from studio import subjectpool as SP
    a = float(shot.get("start", 0)) - 0.3
    b = float(shot.get("end", a + 8.3))
    plan = getattr(cx, "plan", None) or {}
    animal = set(_nwords(plan.get("subject"))) | set(_nwords(plan.get("subject_full"))) | {head}
    animal |= {w for r in (getattr(cx, "vspecies", None) or {}).values() for w in r}
    pl = {p.lower() for p in lplaces or ()} | set(getattr(cx, "vplaces", ()) or ())
    out = [r["name"] for r in runs if a <= r["s"] < b and r["name"].lower() not in pl and r["name"].lower() not in SP.MONTHS_DAYS
           and not r["name"].isdigit() and not set(_nwords(r["name"])) & animal
           and isinstance(r.get("i"), int) and _given_name(words, r["i"])]
    return list(dict.fromkeys(out))


def _namesake_photo(cx, names, lspecies, text):
    """a photo result naming the line's name for its animal ("Nicole") but no animal - not its head word ('shark'), not the whole
    subject ('Great White'), not the line's own species ('great white', 'great white shark') -> the reason; None = fine (footage
    round 3, batch 12, the test day's sharkgw 14: 'File:Nicole (21188972918).jpg', a woman, on "A tagged great white named Nicole
    swam ..."). Batch 13: the species are the line's own NAMES (its dict's values - the keys are frozensets, never a name: 'Nicole,
    a great white tagged off South Africa' was refused on a plan whose subject keeps 'Shark'); never the video's other species -
    'whale' / 'tiger' would pass a 'Nicole Whale' title"""
    if not names or not text:
        return None
    from studio import subjectpool as SP
    hit = next((n for n in names if SP.has_name(text, n)), None)
    if not hit:
        return None
    head = getattr(cx, "sp_head", "")
    plan = getattr(cx, "plan", None) or {}
    sp = [" ".join(r) for r in (lspecies or {}).values() if r]
    whole = [plan.get("subject"), plan.get("subject_full")] + sp + [f"{n} {head}" for n in sp if head]
    if (head and {head, head + "s"} & set(_pwords(text))) or any(n and SP.has_name(text, n) for n in whole):
        return None
    return (f"a namesake: '{hit}' is the line's name for its {head or 'animal'}, but the picture names no {head or 'animal'} "
            f"(a person / a thing named like it)")


def _corner_mark(why):
    """an overlay refusal that is a static mark in a frame's CORNER (gate._mark "corner": "... burnt in (corner at ...") - the one
    refusal gate.owner_mark's exemption covers (footage round 3, batch 12)"""
    return str(why or "").startswith("another channel's logo / watermark burnt in (corner at")


def _names_any(q, names):
    """the search names one of the line's names (the whole name: subjectpool.has_name)"""
    from studio import subjectpool as SP
    return any(SP.has_name(q, n) for n in names or ())


def _ms_word(title, shot, said=(), lang=None):
    """the title names a word of the shot's must_show or of the words said over it (said: _spoken - a split piece carries its
    parent's must_show, Ediacaran shot 10's own words are "crawled slowly over microbial mats"); a plural too, stock / filler
    words never count - True when there is no such word. lang = the video's language (cx.lang): on a non-English voice-over only
    the shot's English caption must_show_en counts - never its must_show (the title card, in the video's language) nor the words
    said (2026-11-16, bug mwf3kh6m: every English title of a French line's generic search was dropped); none = no such word"""
    from studio import subjectpool as SP, gate as G
    if G.foreign(lang):
        text, said = shot.get("must_show_en"), ()
    else:
        text = shot.get("must_show")
    ws = [w for w in _pwords(text or "") + sorted(said or ())
          if len(w) > 2 and w not in _GENERIC and w not in SP.NAME_STOP]
    if not ws:
        return True
    tw = set(_pwords(title or ""))
    return any(w in tw or w + "s" in tw or w + "es" in tw or (w.endswith("s") and w[:-1] in tw) for w in ws)


def _line_text(cx, shot):
    """the line itself in the title rules' words (_line_words: gate.title_reason's "a word the line uses is allowed" - English word
    lists): its "text"; on a non-English voice-over (cx.lang) its English caption must_show_en instead - never the words said there
    (2026-11-16, bug mwf3kh6m)"""
    from studio import gate as G
    if G.foreign(_vlang(cx)):
        return str(shot.get("must_show_en") or "")
    return shot.get("text", "")


def _line_words(cx, shot):
    """the words this line's clips are judged by -> (line words, title words), each a gate.LineWords whose .said is the line's own
    "text" (the text-only screen test's exemption): the video's subject + that "text" + the line's searches - what the logo /
    ticker / caption, slide and 3D-render checks read (gate.DOC_WORDS, RENDER_LINE) and a deck / logo video's re-admission; the
    title words read _line_text in place of the "text" - on a non-English voice-over its English caption must_show_en, given to
    gate.title_reason's "a word the line uses is allowed" ONLY (2026-11-16, the review of bug mwf3kh6m: in every check's words its
    'screens', 'map', 'computer', 'online' ... turned the logo, ticker, slide and render checks off, and its 'website' / 'phone
    screen' kept text-only screens - an English line's planner caption never reaches them: its shots carry no "text").
    Footage round 3, gap 32: a line no camera filmed (plan "nofilm") IS about its fossils, reconstructions and drawings -
    title_reason's 'illustration' and the render check's 'reconstruct' (gate.RENDER_LINE) keep them. Never 'animation' / 'model':
    a CGI monster and a toy stay refused. (gate.DOC_WORDS has none of these words: the overlay / slide checks stay on)"""
    from studio import gate as G
    subj, qs, text = (getattr(cx, "plan", None) or {}).get("subject") or "", list(shot.get("queries", [])), shot.get("text", "")
    nf = " fossil reconstruction illustration museum skeleton" if shot.get("nofilm") else ""
    own = _line_text(cx, shot)
    lw = G.LineWords(" ".join([subj, text, *qs]) + nf, text)
    return lw, (lw if own == text else G.LineWords(" ".join([subj, own, *qs]) + nf, text))


# ---------------------------------------------------------------- the named subject's OWN films first (member report 2026-11-10)
# A member's Stargate Abilene video: the line check found 16 of 23 first-fetch shots wrong (drone-company logos, a Fox Business
# ticker, a Bloomberg chart, another data center) and it was fixed only by hand - 4 real films with studio.rushes (Oracle's,
# OpenAI's, a drone flight, downtown Abilene) and 6 picks. The searches had met such films (Oracle's "Building the Future of AI
# Infrastructure with Oracle: Abilene, TX", OpenAI's Abilene films, KTXS, NVIDIA's DGX GB200 film) and dropped or never tried
# them. Now fetch() first searches the subject once (+ its owners' names), downloads its own films whole (studio.rushes: the
# download lanes, the project lock, the catalog's clean takes) and gives every shot about the subject the take that shows its
# words best - checked like any clip (face, logo / captions, slides, the picture check) - before its own search. Licence: only
# when the plan searches every licence (plan "any_license": a named subject); the request's options.license "cc" keeps it off.
# They are standard YouTube uploads, credited by film and channel in sources.json.
FILMS_MAX = 5               # films downloaded whole (the make-video skill's Speed rules: 3-8 films for the subject)
FILMS_PER_CHANNEL = 2       # ... at most this many of one channel (three interview films of one owner crowd out its site film)
FILM_MIN_S, FILM_MAX_S = 20, 900   # a film of 20 s - 15 min: never a Short, never an hour-long tour / interview / stream
FILM_USES = 3               # one film on at most this many shots of a video ...
FILM_GAP_S = 10.0           # ... never two of them closer than this on the timeline (no two shots in a row from one film)
FILM_TRIES = 3              # takes cut and checked for one shot before its own search
FILM_TIE = 0.02             # takes this close on their thumbnails' picture check: the clips cut from them decide (batch 13)
FILM_OWNERS = 3             # the subject's owners / partners searched with it ("Stargate Abilene Oracle")
FILM_RETRY = 2              # runs that may download a film the first one could not get (never a loop: once per run)
FILMS_FILE = "subject_films.json"   # pool/: what was searched, taken and why (a 2nd run: no YouTube request)
_FILM_OFFICIAL = re.compile(r"news|\btv\b|tourism|\bvisit\b|cvb|city of|county|government|\bgov\b|department|ministry|agency|"
                            r"authority|council|official|national park", re.I)
# A film refused for a MARK (another channel's logo / watermark / ticker / emblem: on every take of it) or for being another
# creator's essay / explainer is retired for the whole video, and the refusal is kept in pool/FILMS_FILE ("bad", "bad_by", "bad_t":
# film_note). Footage round 3, gap 22: f["bad"] lived in one process - every resume / redo / redo-again offered a logo'd film again
# and spent a cut on it - and a review refusal reached only its own shot (the geography sample's shot 9 got another take of the film
# refused on shot 3). FILM_RETIRE reads a reviewer's problem: gate.MARK_WORDS (one list with review._OVL_WHY - critic G) + logo /
# watermark / ticker + the essay words - never captions / subtitles / a face: those are one take's (gap 21: take_ban, below).
# FILM_REFUSE: caption / face refusals of one film's takes that retire it too (film_note kind=; _film_pick counts them - gap 14(d))
from studio.gate import MARK_WORDS as _MARK_WORDS  # noqa: E402  (gate imports no fetch: no cycle)
FILM_RETIRE = re.compile(r"\b(watermark\w*|logos?|tickers?|" + _MARK_WORDS + r"|(?:video[- ])?essays?|explainers?|"
                         r"reaction (?:videos?|channels?)|analysis videos?|"
                         r"another (?:creator|channel|youtuber)(?:'s|s')? (?:edits?|videos?|explainers?|montages?))\b", re.I)
FILM_REFUSE = 2               # (footage round 3, batch 12: DIFFERENT takes - one bad take refused twice retires nothing)
FILMS_REFILL = 2              # fewer usable films than this left (retired / missing): the next ranked candidates (pool/FILMS_FILE
#                               "spare") are downloaded - no new search (batch 12, the test day's abilene 3: 1 of 5 films left)
FILMS_SPARE = 8               # ranked film candidates kept beyond FILMS_MAX for that
_FILMS_LK = threading.Lock()   # pool/FILMS_FILE read-modify-write: one at a time in this process (several fetch lanes)
_FILM_NOTES = ("bad", "bad_by", "bad_t", "refused", "refused_takes", "bad_takes")   # the keys film_note keeps on a film's entry


def _take_key(take):
    """a take [a, b] -> its rounded pair (one take refused on two shots is ONE take); None = no take known"""
    try:
        return [round(float(take[0]), 1), round(float(take[1]), 1)] if take and len(take) == 2 else None
    except (TypeError, ValueError):
        return None


def film_note(root, fid, why, kind=None, by="fetch", take=None):
    """a refusal of the subject film `fid` kept in <root>/pool/FILMS_FILE -> its "bad" (the reason it is left out for the whole
    video), None = still in use. kind None: retired now (its mark / an essay: why); kind "caption" / "face" (gap 14(d): _film_pick's
    refusals; the review's - never its "species": another animal is one line's verdict, batch 13): counted in its "refused" /
    "refused_takes", and a caption / face take (take = [a, b])
    banned for the whole video ("bad_takes" - _film_pick never cuts it again; another animal is one line's verdict - the shot's
    avoid_takes) - FILM_REFUSE DIFFERENT takes refused retire the film (footage round 3, batch 12, the test day's abilene 3: one
    caption take of CLS3GLrI6xE refused on shots 1 and 8 retired the film and its clean takes). A refusal with no take known
    counts as a take of its own (the old count). by = who refused it (fetch / review / redo). A film the file does not list (an
    older project, another subject's run): nothing kept, None (footage round 3, gap 22)"""
    fp = os.path.join(root, "pool", FILMS_FILE)
    with _FILMS_LK:
        st = _jread(fp)
        f = next((x for x in (st or {}).get("films") or [] if isinstance(x, dict) and x.get("id") == fid), None)
        if f is None or f.get("bad"):
            return (f or {}).get("bad")
        retire = not kind
        if kind:
            r = f.setdefault("refused", {})
            r[kind] = int(r.get(kind) or 0) + 1
            n = sum(int(v or 0) for v in r.values())
            rt = f.setdefault("refused_takes", [])          # (every kind: the count; None = no take known, a take of its own)
            tk = _take_key(take)
            if tk is None or tk not in rt:
                rt.append(tk)
            if tk is not None and kind in ("caption", "face") and tk not in f.setdefault("bad_takes", []):
                f["bad_takes"].append(tk)                    # (its captions / a face: on that take for every line - banned for
            nt = len(rt)                                     # the video; another animal is one line's verdict: avoid_takes)
            retire = nt >= FILM_REFUSE
            if retire:
                why = (f"{nt} takes refused ({', '.join(f'{v} {k}' for k, v in r.items())}"
                       + (f"; {n} refusals" if n != nt else "") + f") - the last: {why}")
        if retire:
            f["bad"], f["bad_by"], f["bad_t"] = " ".join(str(why or "refused").split())[:200], by, round(time.time())
        try:
            _jwrite(fp, st)
        except OSError as e:                             # (a read-only / full disk: this run still leaves it out - f["bad"] in memory)
            netproxy.say(f"[fetch] subject films: {FILMS_FILE} could not be written ({str(e)[:60]}) - the refusal lasts this run only")
        return f.get("bad")


# Footage round 3, gap 21: a review verdict on a subject film's take banned the WHOLE film for that shot (review.avoid_old and
# _redo_keep put its id into "avoid") whatever the verdict - a presenter in one take, captions on one take, another animal in one
# take - although its other takes are cut on this PC, no download. Such a verdict now bans THAT TAKE (plan "avoid_takes": [{"id",
# "take": [a, b]}], read by _film_pick); a mark / an essay still retires the film (FILM_RETIRE, gap 22), any other verdict (another
# place, a generic view) and every search hit keep the whole-video ban. _TAKE_ONLY: an overlay verdict that names one take's text
# (captions, a lower third, a credit) - never a mark (those are FILM_RETIRE's, on every take)
_TAKE_ONLY = re.compile(r"\b(captions?|subtitles?|lower[- ]thirds?|chyrons?|texts?|lettering|credits?|signatures?)\b", re.I)


def take_rec(e, root):
    """a sources.json entry that is a take of one of the subject's films ON THIS PC (pool/<film>.mp4: its other takes are cut here)
    -> its ban record {"id", "take": [a, b]}; None = a search hit, a film entry without its take, a film not on disk (gap 21)"""
    e = e or {}
    tk = e.get("take")
    if not (e.get("film") and e.get("platform") == "youtube" and e.get("id") and isinstance(tk, (list, tuple)) and len(tk) == 2
            and root and os.path.isfile(os.path.join(root, "pool", f"{e['film']}.mp4"))):
        return None
    try:
        return {"id": e["id"], "take": [round(float(tk[0]), 2), round(float(tk[1]), 2)]}
    except (TypeError, ValueError):
        return None


def take_ban(shot, e, root):
    """the review's verdict on the shot (plan "miss_why", review._verdict) bans only THE TAKE e of a subject film on this PC -> its
    record (take_rec), or None = the whole video as before: a presenter / another species (review._miss_kinds) or an overlay verdict
    that names one take's captions / text (_TAKE_ONLY) - never a mark or an essay (FILM_RETIRE: the film is retired), never a search
    hit (footage round 3, gap 21)"""
    rec = take_rec(e, root)
    mw = shot.get("miss_why") if isinstance(shot.get("miss_why"), dict) else {}
    p, kinds = str(mw.get("problem") or ""), set(mw.get("kinds") or [])
    if not rec or FILM_RETIRE.search(p):
        return None
    return rec if kinds & {"presenter", "species"} or ("overlay" in kinds and _TAKE_ONLY.search(p)) else None


def _film_notes(fp, subject, films):
    """films (a run's list, about to be written whole) with the refusals pool/FILMS_FILE holds NOW - a film_note made during the
    minutes-long download (a review redo beside this fetch, another process) is never lost by the rewrite (gap 22)"""
    st = _jread(fp) or {}
    now = {f.get("id"): f for f in st.get("films") or [] if isinstance(f, dict)} if st.get("subject") == subject else {}
    for f in films:
        for k in _FILM_NOTES:
            if k in (now.get(f.get("id")) or {}):
                f[k] = now[f["id"]][k]
    return films


def _vo_named(slug, subject):
    """the voice-over says the subject AS A NAME - a run of words capitalised mid-sentence (subjectpool.name_runs) holding one of
    its own words (not a common one: "great", "white"; all common - those), or a word of it written with a capital after its first
    letter ("iPhone", "OpenAI": never a run) -> True / False; None = no words.json, or one that never says the subject's words
    (another script: the old behaviour). Footage round 3, gap
    14(a): any capital letter in the PLAN's subject made it a named subject, so "Great White Shark" (the planner agents) or
    "Sharks" turned the films on for a voice-over that only says "a great white shark" - every "shark" title qualified"""
    from studio import subjectpool as SP
    try:
        words = json.load(open(os.path.join("projects", slug, "words.json"), encoding="utf-8")).get("words") or []
    except (OSError, ValueError, AttributeError):
        return None
    if not words:
        return None
    ws = _nwords(subject)
    ws = [w for w in ws if w not in SP.COMMON and len(w) > 2] or ws
    forms = {f for w in ws for f in (w, w + "s", w[:-1] if w.endswith("s") else w)}
    # (a hyphenated / possessive name is ONE words.json token - "Coca-Cola", "McDonald's": its own words, split as the subject's
    # are, never the raw token - the fix-up review 2026-11-12: Coca-Cola, Rolls-Royce, McDonald's lost their own films)
    if any(set(_nwords(x)) & forms for r in SP.name_runs(words) for x in r["words"]):
        return True
    toks = [t for t in (SP._nw(w.get("w")) for w in words) if t]
    # (the subject's words never said in any case - another script: an Arabic / Cyrillic / CJK voice-over, or a translation: cannot
    # tell, None - the old behaviour; False turned a "Burj Khalifa" video's films off, the fix-up review 2026-11-12)
    if not any(set(_nwords(t)) & forms for t in toks):
        return None
    return any(set(_nwords(t)) & forms and any(c.isupper() for c in t[1:]) for t in toks)


def _film_phrase(subject):
    """gap 14(b)'s whole-phrase rule: a subject holding a common word ("Great White Shark", "USS Iowa") -> the regex its films'
    titles must hold (the whole phrase, a plural too; a ship's "SS" / "MV" never part of it); None = a subject with no common word
    ("Stargate Abilene"): its films are chosen by its words"""
    from studio import subjectpool as SP
    toks = [x for x in re.split(r"[^a-z0-9]+", (subject or "").lower()) if x and x not in ("ss", "mv")]
    return (re.compile(r"\b" + r"[\W_]+".join(map(re.escape, toks)) + r"s?\b")
            if any(w in SP.COMMON and w not in ("the", "a", "an", "of", "and") for w in toks) else None)


def _film_subject(slug, plan):
    """the subject the films are searched, chosen and given by: the planner's whole answer (plan "subject_full": "Great White Shark",
    which plan_gemini.clean_subject cut to "Great White") when it extends plan "subject" and the voice-over says it as a name
    (_vo_named) - then _choose_films wants that whole phrase in a film's title; else plan "subject". Footage round 3, gap 14(e):
    the cut subject's words are all common - no film; its head noun alone would make any "shark" title a film. plan "subject",
    cx.subj_word, cx.ccq and any_license never change by it (whether an animal sends the plan all-licence: Rona's call).
    Footage round 3, batch 12 (the test day's shark 5): a whole answer holding a common word is taken when the voice-over says it in
    lower case too ("the great white shark is ...") - its whole-phrase rule (_film_phrase) does the narrowing"""
    subject = (plan.get("subject") or "").strip()
    full = " ".join(str(plan.get("subject_full") or "").split())
    if subject and full.lower().startswith(subject.lower() + " "):
        vn = _vo_named(slug, full)
        if vn is True or (vn is False and _film_phrase(full) is not None):
            return full
    return subject


def _films_local(subject, words, runs, owners, text="", ms=""):
    """a subject whose official / news / TV channels are its own footage: it has owners the plan pairs with it, a place word (the
    video's setting: "Stargate Abilene"), it IS a place, or the video is a news event (local news films are the event's real films:
    KTXS for Abilene, gap 10's news point) -> a reason, "" = none. Footage round 3, gap 14(c): a "Shark" subject ranked WRAL News'
    "Shark attack survivor speaks" and any TV channel's shark title before the films naming it"""
    from studio import subjectpool as SP
    if owners:
        return "its owners: " + ", ".join(owners)
    st = SP.setting_words(subject, words, text, ms)
    if st:
        return "its setting: " + ", ".join(sorted(st))
    if subject.lower() in SP.place_names(runs, text, ms):
        return "a place"
    ev = SP.news_event(words) if words else ""
    return f"a news event ({ev})" if ev else ""


def _lic_choice(slug):
    """the member's own footage licence choice for this video (studio/footage.py: the request's word, else the saved one):
    "any" | "cc" | "" (the automatic rule; unreadable = automatic)"""
    try:
        from studio import footage as FP
        v = FP.licence(slug, job=_jread(os.path.join("projects", slug, "job.json")) or {})
    except Exception:                                # noqa: BLE001
        return ""
    return v if v in ("any", "cc") else ""


def _films_off(slug, plan):
    """why the named subject's own films are NOT fetched first for this plan - None = they are"""
    subject = _film_subject(slug, plan)
    if netproxy._is_on("RONA_NO_SUBJECT_FILMS"):      # .env first, then the environment (overheat Ship A, 2026-11-12: it was
        return "RONA_NO_SUBJECT_FILMS is set"         # environment-only - a Mac member could not set it for Claude's shells)
    if plan.get("subject_films") is False:
        return 'plan.json "subject_films": false'
    if not subject or not any(w[:1].isupper() or any(ch.isdigit() for ch in w) for w in subject.split()):
        return "no named subject"
    if plan.get("list"):
        return "a top list (each entry searches its own name)"
    if plan.get("archive"):
        return "an archive video (its real photos come first)"
    if CM.for_plan(plan, slug)[0]:
        return "a commentary video (the work's own scenes from its searches - official channels first)"
    lic = _lic_choice(slug)                          # (2026-11-30) the member's own footage choice (studio/footage.py) first:
    if lic == "cc" or (lic != "any" and not plan.get("any_license")):      # "cc" = off whatever the plan says, "any" = on
        return ("the " + ("member's own footage choice is" if lic == "cc" else "plan searches") + " Creative Commons only"
                + ("" if lic == "cc" else " (the request's options.license \"cc\")") + ": a subject's own films are "
                "standard-licence uploads")
    # (footage round 3, gap 14(a): here only - plan_gemini.named_subject and the any_license switch stay as they are: Rona's call.
    # Batch 12, the test day's shark 5: "the great white shark is ..." in lower case switched off the Nat Geo film that won the
    # shot - a subject holding a common word keeps its films, gap 14(b)'s whole-phrase title rule (_film_phrase) narrows them; the
    # off switch stays for a subject with no common word, which has no such narrowing)
    if _film_phrase(subject) is None and _vo_named(slug, subject) is False:
        return (f"the voice-over never says '{subject}' as a name (capitalised mid-sentence) - a thing it names in lower case is "
                f"no named subject with its own films")
    # (batch 13, the code review of batch 12: a subject of common words only - the Gemini planner's cut 'Great White', no plan
    # "subject_full" - turned the films on with batch 12's rule, yet _choose_films can never take a film of it (no word of its own
    # for a title to name): 4 subject searches and 16 s of search gaps for nothing, before the first shot)
    if not _film_words(subject):
        return (f"the subject '{subject}' has no word of its own (common words only: "
                f"{' / '.join(_nwords(subject)) or '-'}) - no film title can be told as its own film")
    return None


def _film_words(subject):
    """the subject's own words a film title must name (_choose_films): longer than 2 letters, never a common one ("great", "white")"""
    from studio import subjectpool as SP
    return [w for w in _nwords(subject) if len(w) > 2 and w not in SP.COMMON]


def _film_owners(plan, runs, places, sw, subject=None):
    """the names the plan's subject searches pair with it - its owners / partners ("Stargate Abilene OpenAI Oracle": OpenAI,
    Oracle), most used first; only names the voice-over says, never a place or one of the subject's own words (subject: the
    films' own - _film_subject; plan "subject" when None)"""
    from studio import subjectpool as SP
    # (gap 14(e): the films' subject - "Great White Shark", never the cut "Great White": its head noun made "Tiger Shark" / "Shark
    # Week" owners - 2 more searches, news / TV channels first again, the fix-up review 2026-11-12)
    subj = set(_nwords(subject or plan.get("subject") or ""))
    cnt, order = {}, []
    for s in plan.get("shots", []):
        for q in s.get("queries") or []:
            if not sw or sw not in str(q).lower():
                continue
            for r in runs:
                n = r["name"]
                if n.lower() in places or set(_nwords(n)) & subj or not SP.has_name(q, n):
                    continue
                if n not in cnt:
                    order.append(n)
                cnt[n] = cnt.get(n, 0) + 1
    return sorted(order, key=lambda n: (-cnt[n], order.index(n)))


def _choose_films(hits, subject, sw, runs, local=True, spare=None):
    """the subject's OWN films among the search hits -> [film], best first: an owner's (its channel is a name the voice-over says)
    whose title names the subject, an official / local channel's whose title names the subject's word (local: only for a subject
    _films_local gives a reason - owners, a place, a news event), then any title naming the whole subject ("Stargate" +
    "Abilene"); never a Short, a stream, a film under 20 s or over 15 min, another channel's analysis / essay / interview /
    trailer (gate.title_reason - the subject's own words pass, as on the shots), a watermarked seller's preview
    (gate.channel_reason), a broadcaster's / its show's title on another channel (gate.reupload_reason); a subject holding a
    common word ("Great White Shark", "USS Iowa") only from a title holding the whole phrase; at most FILMS_PER_CHANNEL of one
    channel, FILMS_MAX in all. spare = a list: the next ranked ones (up to FILMS_SPARE, the channel cap counting the taken films
    only) go into it - pool/FILMS_FILE keeps them for a refill (footage round 3, batch 12)"""
    from studio import gate as G
    words = _film_words(subject)
    said = {w for r in runs for w in _pwords(r["name"])}
    # footage round 3, gap 14(b): the subject's common words ("great", "white") never count, so "Great White Shark" took any
    # "shark" title - "Tiger Shark Feeding Frenzy", "Shark attack survivor speaks" (4 films of 5 in a scratch run, 2 right). A
    # subject with a common word now wants its WHOLE phrase in the title ("Great White Sharks hunt ...": a plural too); a subject
    # with none ("Stargate Abilene") is unchanged. A ship's "SS" / "MV" is never part of it (the map's 2-letter rule: titles leave
    # it out - "Diving the Edmund Fitzgerald wreck"; "USS" / "HMS" still count; "of" / "a" stay: "Siege of Leningrad")
    phrase = _film_phrase(subject)
    out, seen = [], set()
    for k, (q, h) in enumerate(hits):
        vid, t = h.get("id"), str(h.get("title") or "")
        ch = str(h.get("channel") or h.get("uploader") or "")
        if not vid or vid in seen:
            continue
        seen.add(vid)
        d = h.get("duration") or 0
        if ("/shorts/" in str(h.get("url") or "") or not (FILM_MIN_S <= d <= FILM_MAX_S)
                or re.search(r"\blive\b|livestream|#shorts", t.lower())):
            continue
        # (round 3 gap 11: the subject's own words pass, as on the shots - a "Roblox" subject's films name the game; GAMES / SHOW /
        # SUBS refuse the rest: "hosted by", "[CC]"; gap 10: a broadcaster's / its show's title on another channel, a re-upload)
        if G.title_reason(t, subject or "") or G.channel_reason(ch) or G.reupload_reason(t, ch):
            continue
        if phrase is not None and not phrase.search(t.lower()):
            continue                                     # (gap 14(b): half the subject - "Tiger Shark ...", "Megalodon vs ...")
        tw = set(_pwords(t))
        named = [w for w in words if w in tw or w + "s" in tw]
        chw = [w for w in _pwords(ch) if w not in _CH_PLAIN]
        if chw and set(chw) <= said and named:
            rank, why = 0, f"its channel '{ch}' is a name the voice-over says; its title names {' / '.join(named)}"
        elif local and _FILM_OFFICIAL.search(ch) and sw in named:   # (gap 14(c): never for a subject with no place / owner)
            rank, why = 1, f"an official / local channel ('{ch}') whose title names '{sw}'"
        elif words and len(named) == len(words):
            rank, why = 2, f"its title names the whole subject ({' + '.join(words)})"
        else:
            continue
        out.append({"id": vid, "title": t, "channel": ch, "duration": d, "rank": rank, "why": why, "k": k, "q": q, "n": len(named),
                    # (batch 13: a broadcaster's own VERIFIED upload - gate.owner_mark / broadcaster_own read it in _film_pick)
                    **({"verified": True} if h.get("channel_is_verified") is True else {})})
    out.sort(key=lambda f: (f["rank"], -f["n"], f["k"]))     # (the titles naming more of the subject first: "... Abilene ... Stargate")
    got, per = [], {}
    for f in out:
        if per.get(f["channel"], 0) >= FILMS_PER_CHANNEL:
            continue
        if len(got) >= FILMS_MAX:                        # (batch 12: the next ranked ones kept for a refill - spare)
            if spare is not None and len(spare) < FILMS_SPARE:
                spare.append({k: v for k, v in f.items() if k not in ("k", "n")})
                continue
            break
        per[f["channel"]] = per.get(f["channel"], 0) + 1
        got.append({k: v for k, v in f.items() if k not in ("k", "n")})
    return got


def _jwrite(path, obj):
    """a small JSON file written whole (a temp file + one rename)"""
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


def _films_hits_log(root, qs, hits):
    """the subject-film searches' hits -> the project's searches.json "subject_films" ([{"q", "t", "hits": [{"pos", "id", "title",
    "channel", "duration"}]}]) - footage round 3, batch 12: the test day's abilene 3 was decided by the order YouTube gave these 20
    minutes apart, and nothing showed it. Never the "searches" list: a shot asking the same words searches its own 16 hits
    (_Found keeps this key when it saves). Any error: nothing written"""
    fp = os.path.join(root, "searches.json")
    try:
        d = _jread(fp) or {}
        if not isinstance(d, dict):
            d = {}
        now = round(time.time())
        d["subject_films"] = [{"q": q, "t": now, "hits": [
            {"pos": k, **{x: h.get(x) for x in ("id", "title", "channel", "duration") if h.get(x) is not None}}
            for k, h in enumerate(h for q2, h in hits if q2 == q)]} for q in qs]
        _jwrite(fp, d)
    except (OSError, TypeError, ValueError):
        pass


def subject_films(slug, say=None, ids=None):
    """the pre-step fetch() runs before the shots (inside the project lock and the sourcing turn): the named subject's own films -
    searched once ('<subject>', and '<subject> <owner>' for up to FILM_OWNERS names the plan pairs with it), downloaded whole
    (studio.rushes.download: its lanes, the catalog pre-scan) -> [film]. The log says why it runs, each film taken and why, and
    the licence. pool/subject_films.json keeps the answer: a 2nd run (a resume, a redo) searches nothing. Any failure: one line,
    and every shot searches by itself as before. ids = the shots this run fetches (a review redo, --retry-skipped, a fetch of named
    shots - 2026-12-05, the redo speed plan). (2026-12-07, round 5, repair 3:) ONE kind of run decides the films differently from
    main - a run that names its shots (ids) and takes no inbox: the refill counts only its named shots with a miss that take the
    films - a planned clip with a miss, as main counts it, or a planned photo with a miss that holds nothing (it tries the films
    whatever its line) -, it skips a spare every short count avoids, and a run none of whose named shots takes a film refills
    nothing and retries no film the last run could not get. A named clip with no miss is not counted, but it still makes the
    run a film run (the video's count and the missing-film retry). Every other run - ids None (a first fetch, a resumed one,
    --retry-missing) or one that takes an inbox (INBOX_ENV: the assembly line hands the running fetch later parts' redo shots
    mid-run, which ids does not name) - decides the films exactly as main: the refill counts every planned clip or photo with
    a miss (none on a line no camera filmed: nofilm_name), skips no spare as avoided, and the missing-film retry runs."""
    say = say or netproxy.say
    root = os.path.join("projects", slug)
    try:
        plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return []
    off = _films_off(slug, plan)
    if off:
        if off.startswith(("the plan searches Creative Commons", "the voice-over never says", "the subject '")):
            say(f"[fetch] subject films: off - {off}")
        return []
    from studio import subjectpool as SP
    subject = _film_subject(slug, plan)                  # (gap 14(e): "Great White Shark" for a plan "Great White", when said so)
    pool = os.path.join(root, "pool")
    fp = os.path.join(pool, FILMS_FILE)
    st = _jread(fp) or {}
    films, spare, refill = [], [], []
    if st.get("subject") == subject and isinstance(st.get("films"), list):
        have = [f for f in st["films"] if os.path.exists(os.path.join(pool, f["name"] + ".mp4"))]
        missing = [f for f in st["films"] if f not in have and not f.get("bad")]   # (gap 22: a retired film is never fetched again)
        spare = [f for f in st.get("spare") or [] if isinstance(f, dict) and f.get("id") and f.get("name")]
        # (footage round 3, batch 12 - the test day's abilene 3: the redo had 1 usable film of 5 left; the ranked candidate after
        # FILMS_MAX - BCAI's 'stargate project Abilene tx', whose aerial won A's shot - was never kept. Fewer than FILMS_REFILL
        # usable films: the next spare ones, by rank, no new search; the channel cap counts the usable films)
        # (batch 13, the code review of batch 12: "usable" counted every film on disk that was not retired - the B1 pool's SD film
        # (640x360, which _films_setup always leaves out) and a film shot 3's redo avoids made 2 of 1, and the refill never fired:
        # a usable film is one _films_setup offers (_film_unfit), and a redo shot counts only the films its avoid list leaves it)
        usable = [f for f in have if not f.get("bad") and not _film_unfit(slug, f)] if spare else []
        # (2026-12-05, the redo speed plan - the Dec 4 test: the refill took 227 s and 2 films, ~282 MB, before the redo's first
        # shot, for planned PHOTOS 51 and 65 - every clip it fetched had 2 films. A shot counts only when this run fetches it - ids:
        # a review redo's, --retry-skipped's, a named fetch's shots - and it takes the films: a planned clip, or (2026-12-05 review)
        # a planned photo of such a run that holds NOTHING - its miss and a 'nothing found' entry, THE BALANCE's photo_only one
        # too: after the subject's photos, _do_shot tries the subject's films for it before its own photo searches, whatever its
        # line (any_line). A planned photo that holds a picture is not counted - the Dec 4 cost: it tries the films too, but only
        # on a line about the subject, and with the films already in pool/. A run with ids whose shots take no film refills
        # nothing and retries no missing film (below) - the video-wide count buys them none)
        # (2026-12-07, round 5, repair 3: that saving, the photo rule above and the avoided-spare skip below hold for ONE kind
        # of run only - own: a run that names its shots and takes no inbox (the page's and the console's review redo,
        # --retry-skipped, a fetch of named shots). Every other run decides the films exactly as main: ids None (a first fetch,
        # a resumed one, --retry-missing) and a run that takes an inbox (the assembly line, INJECT on: INBOX_ENV set - the
        # running fetch is handed later parts' redo shots mid-run, which ids does not name): the refill counts every planned
        # clip or photo with a miss (none with nofilm_name), whatever a photo holds, skips no spare as avoided, and the
        # missing-film retry runs)
        own = ids is not None and not os.environ.get(INBOX_ENV)   # (named shots, no inbox: the one run not decided as main)
        reg_ = (_jread(os.path.join(root, "sources.json")) or {}) if own else {}   # (read by own's photo rule only)

        def takes(s):                                        # (a shot _do_shot offers the subject's films to)
            if not isinstance(s, dict) or s.get("nofilm_name"):
                return False
            if s.get("kind") == "video":
                return True
            return (s.get("kind") == "image" and bool(s.get("miss"))   # (not own: every planned photo with a miss, as main)
                    and (not own or _nothing(reg_.get(str(s.get("id"))))))
        rshots = [s for s in plan.get("shots") or [] if takes(s) and s.get("miss") and (not own or s.get("id") in ids)]
        av_of = {s.get("id"): set(s.get("avoid") or []) for s in rshots}   # (each run shot's avoid list - the refill below)
        film_run = not own or any(takes(s) and s.get("id") in ids for s in plan.get("shots") or [])

        def counts(extra):                                   # the usable films of each count: the video's (None - it avoids
            n = [(None, len(usable) + len(extra))]           #  nothing) and each run shot's (the ones its avoid list leaves)
            for s in rshots:
                av = set(s.get("avoid") or [])
                n.append((s.get("id"), sum(1 for f in usable + extra if f.get("id") not in av)))
            return n

        def fewest(extra):                                   # the fewest usable films a count has (the video, each run shot)
            return min(counts(extra), key=lambda x: x[1])
        if spare and film_run and fewest([])[1] < FILMS_REFILL:
            per, short0 = {}, fewest([])
            for f in usable:
                per[f.get("channel")] = per.get(f.get("channel"), 0) + 1
            for f in list(spare):
                short = [i for i, k in counts(refill) if k < FILMS_REFILL]   # (round 5: every count still below FILMS_REFILL)
                if not short:
                    break
                # (2026-12-05: a spare film a shot avoids - its review refused that video - gives that shot none. 2026-12-07, round
                # 5: it is skipped as avoided only when EVERY short count avoids it - the video's avoids nothing, so a short video
                # count takes it as main does; one short shot that avoids it no longer keeps it from another short shot.
                # 2026-12-07, round 5, repair 3: that skip is own's only - a run of named shots with no inbox; every other run
                # skips no spare as avoided, exactly as main)
                if (f.get("bad") or per.get(f.get("channel"), 0) >= FILMS_PER_CHANNEL
                        or any(f["id"] == g.get("id") for g in st["films"])
                        or (own and all(f["id"] in av_of.get(i, ()) for i in short))):
                    continue
                per[f.get("channel")] = per.get(f.get("channel"), 0) + 1
                refill.append(f)
                spare.remove(f)
            for f in refill:
                say(f"[fetch] subject films: {short0[1]} usable film(s) left"
                    + (f" for shot {short0[0]} (its redo avoids the others)" if short0[0] is not None else "")
                    + f" - taking the next ranked one '{f['title'][:70]}' ({f['channel']}, {f['duration']} s) - {f['why']} "
                      f"(kept from the search, no new search)")
        # (2026-12-05 review: a run whose shots take no film - film_run - downloads no film the last run could not get either: a
        # whole film before its first shot, for shots the refill does not count. The next run with a film shot does, its tries
        # untouched. 2026-12-07, round 5, repair 3: film_run is own's only - every run with no ids or with an inbox is a film
        # run, as main)
        if not refill and (not film_run or not missing or int(st.get("tries") or 1) >= FILM_RETRY):
            if have:
                say(f"[fetch] subject films: {len(have)} film(s) of '{subject}' already in pool/ - no new search")
            return have
        films, qs = st["films"] + refill, st.get("searched") or []   # (a film the last run could not get: downloaded again, once)
    else:
        try:
            words = json.load(open(os.path.join(root, "words.json"), encoding="utf-8")).get("words") or []
        except (OSError, ValueError, AttributeError):
            words = []
        runs = SP.name_runs(words) if words else []
        sw = SP.subject_word(subject)
        text = " ".join([str(s.get("must_show") or "") for s in plan.get("shots", [])]
                        + [str(q) for s in plan.get("shots", []) for q in (s.get("queries") or [])])
        ms = " | ".join(str(s.get("must_show") or "") for s in plan.get("shots", []))
        owners = _film_owners(plan, runs, SP.place_names(runs, text, ms), sw, subject)[:FILM_OWNERS]
        qs = [subject] + [f"{subject} {SP.name_query(o)}" for o in owners]
        local = _films_local(subject, words, runs, owners, text, ms)   # (gap 14(c): news / TV channels first only for these)
        say(f"[fetch] subject films: '{subject}' is a named subject - its own films come first. The plan searches every licence "
            f"({plan.get('any_license_by') or 'plan.json any_license'}): a subject's own films are rarely Creative Commons, so "
            f"these are standard YouTube uploads, each credited by film and channel; the request's options.license \"cc\" turns "
            f"this off. Searching YouTube: " + ", ".join(repr(q) for q in qs)
            + (f". Official / news / TV channels first ({local})" if local else
               ". No owner, place or news event: an official / news / TV channel's film is not ranked first"))
        hits = []
        try:
            with netproxy.run_lane(f"subject films ({slug})"):
                for q in qs:
                    _search_gap()
                    hits += [(q, h) for h in _yt_search(q, 12, cc=False)]
        except Exception as e:                           # noqa: BLE001 - every shot searches by itself as before
            say(f"[fetch] subject films: the search failed ({netproxy.explain(e, 80)}) - every shot searches by itself")
            netproxy.hint_once(e, "[fetch] ")
            return []
        _films_hits_log(root, qs, hits)                  # (batch 12: searches.json "subject_films" - the hit order traceable)
        films = _choose_films(hits, subject, sw, runs, bool(local), spare=spare)
        for f in films + spare:
            f["name"] = "sf_" + re.sub(r"[^\w-]", "_", f["id"])
        os.makedirs(pool, exist_ok=True)
        if not films:
            _jwrite(fp, {"v": 1, "subject": subject, "searched": qs, "t": round(time.time()), "films": [], "tries": 1})
            say(f"[fetch] subject films: none of the {len(hits)} hits is the subject's own film (an owner's / official / local "
                f"upload naming it, or a title naming the whole subject) - every shot searches by itself")
            return []
        for f in films:
            say(f"[fetch] subject films: taking '{f['title'][:70]}' ({f['channel']}, {f['duration']} s) - {f['why']}")
    tries = (int(st.get("tries") or 0) + (0 if refill else 1)) if st.get("subject") == subject else 1   # (a refill: no retry)
    with _FILMS_LK:                                      # (gap 22: the file's refusals kept - film_note may have written since)
        _jwrite(fp, {"v": 1, "subject": subject, "searched": qs, "t": round(time.time()), "films": _film_notes(fp, subject, films),
                     "tries": tries, "spare": spare})
    from studio import rushes as RU
    todo = [f for f in films if not os.path.exists(os.path.join(pool, f["name"] + ".mp4")) and not f.get("bad")
            and (f in refill or not refill or int(st.get("tries") or 1) < FILM_RETRY)]   # (a refill: the retry rule as before)
    try:
        if todo:
            RU.download(slug, [f"{f['id']}:{f['name']}" for f in todo])
    except Exception as e:                               # noqa: BLE001 - the films that landed are used
        say(f"[fetch] subject films: the download stopped ({netproxy.explain(e, 80)}) - the films that landed are used")
    reg = _jread(os.path.join(pool, "films.json")) or {}
    for f in films:
        f["license"] = (reg.get(f["name"]) or {}).get("license")
        f["url"] = f"https://www.youtube.com/watch?v={f['id']}"
    with _FILMS_LK:                                      # (a review's refusal made during the download is never dropped here)
        _jwrite(fp, {"v": 1, "subject": subject, "searched": qs, "t": round(time.time()), "films": _film_notes(fp, subject, films),
                     "tries": tries, "spare": spare})
    have = [f for f in films if os.path.exists(os.path.join(pool, f["name"] + ".mp4"))]
    lic = sorted({f.get("license") or "standard YouTube licence" for f in have})
    say(f"[fetch] subject films: {len(have)} of {len(films)} film(s) downloaded and catalogued ({', '.join(lic) or '-'}: not "
        f"Creative Commons unless it says so) - a shot cut from one names its film and channel in sources.json for the credits")
    return have


def _clean_take(t):
    """a catalog take _films_setup offers: no big face, not dark, not slowed (the catalog sheets' own rules), 2 thumbnails"""
    return not (t.get("face", 0) >= 40 or t.get("luma", 99) <= 25 or t.get("dup", 0) >= 0.3) and len(t.get("th") or []) >= 2


def _film_unfit(slug, f):
    """why a subject film is never offered to a shot (_films_setup's own tests, its thumbnails not opened): retired, not on disk,
    SD / 4:3 / vertical, its takes unreadable, no clean take -> the reason; None = usable (footage round 3, batch 13: the refill
    counts these, never the files on disk)"""
    if f.get("bad"):
        return "retired"
    src = os.path.join("projects", slug, "pool", f"{f.get('name')}.mp4")
    if not os.path.exists(src):
        return "not on disk"
    try:
        w, h, _d = _probe(src)
    except Exception:                                    # noqa: BLE001 - (no probe: _films_setup lets the cut's check decide)
        w = h = 0
    if w and h and (h < 700 or w / h < 1.5):
        return f"{w}x{h}"
    try:
        from studio import rushes as RU
        takes = RU._film_takes(slug, f["name"])
    except Exception as e:                               # noqa: BLE001
        return f"its takes could not be read ({str(e)[:40]})"
    if not any(_clean_take(t) and all(os.path.exists(p) for p in (t.get("th") or [])[:2]) for t in takes or ()):
        return "no clean take"
    return None


def _films_setup(cx):
    """cx.films = the subject films on disk (subject_films) with their clean takes - studio.rushes' catalog: no big face, not dark,
    not slowed - and each take's 2 thumbnails; [] when the step did not run or found nothing, and whenever the films are off for
    this plan (_films_off: plan "subject_films": false, RONA_NO_SUBJECT_FILMS, a Creative-Commons-only plan, a list / archive /
    commentary video - films an earlier run left in pool/ are never used then: the fix-up review 2026-11-11 found a CC-only run
    still cutting Oracle's standard-licence film while its log said "subject films: off")"""
    cx.films = []
    if getattr(cx, "com", False):
        return
    with contextlib.suppress(OSError):                   # (gap 22: _film_pick reads the refusals again when the file changes)
        cx.films_mt = os.path.getmtime(os.path.join(cx.root, "pool", FILMS_FILE))
    st = _jread(os.path.join(cx.root, "pool", FILMS_FILE)) or {}
    from studio import subjectpool as SP
    subject = _film_subject(cx.slug, cx.plan)            # (gap 14(e): the films' own subject - subject_films wrote it)
    cx.film_word = SP.subject_word(subject)              # (its word: the shots "about" it - "shark" of "Great White Shark")
    if not subject or st.get("subject") != subject:
        return
    off = _films_off(cx.slug, cx.plan) or (None if getattr(cx, "any_lic", False) else "the run searches Creative Commons only")
    if off:
        if st.get("films"):
            netproxy.say(f"[fetch] subject films: off - the {len(st['films'])} film(s) in pool/ are not used: {off}")
        return
    from studio import rushes as RU
    from PIL import Image
    for f in st.get("films") or []:
        src = os.path.join(cx.root, "pool", f["name"] + ".mp4")
        if not os.path.exists(src):
            continue
        # footage round 3, gap 22: a film an earlier run / the review retired (its mark, an essay - film_note) is never offered again
        if f.get("bad"):
            netproxy.say(f"[fetch] subject films: {f['name']} left out - {str(f['bad'])[:80]} (pool/{FILMS_FILE}, by "
                         f"{f.get('bad_by') or 'fetch'})")
            _film_retired(cx, f)
            continue
        try:
            w, h, _d = _probe(src)
        except Exception:                                # noqa: BLE001 - (no probe: the cut's own check decides)
            w = h = 0
        if w and h and (h < 700 or w / h < 1.5):         # a film YouTube gave this PC in SD only / a vertical one: no clip of it
            netproxy.say(f"[fetch] subject films: {f['name']} left out - {w}x{h} (fetch's clips are landscape 720p+)")
            continue
        try:
            takes = RU._film_takes(cx.slug, f["name"])
        except Exception as e:                           # noqa: BLE001 - a film the catalog cannot read is left out
            netproxy.say(f"[fetch] subject films: {f['name']} left out - its takes could not be read ({str(e)[:60]})")
            continue
        good = []
        for t in takes:
            if t.get("face", 0) >= 40 or t.get("luma", 99) <= 25 or t.get("dup", 0) >= 0.3:
                continue                                 # (the catalog sheets' own rules: a presenter, dark, slowed footage)
            ims = []
            for p in (t.get("th") or [])[:2]:
                with contextlib.suppress(Exception):
                    ims.append(Image.open(p).convert("RGB"))
            if len(ims) == 2:
                good.append({"a": float(t["a"]), "e": float(t["e"]), "ims": ims})
        if good:
            cx.films.append({**f, "src": src, "takes": good})
    if cx.films:
        netproxy.say(f"[fetch] subject films: {len(cx.films)} film(s), {sum(len(f['takes']) for f in cx.films)} clean takes - a "
                     f"shot about '{subject}' gets the take that shows its words best before its own search")


def _film_retired(cx, f):
    """a retired subject film (gap 22) is left for the whole run on the search side too: a search hit of the same upload is never
    downloaded for another shot (Claims.bad_vids "overlay", as a video the overlay check refused - a line about text keeps it)"""
    cl = getattr(cx, "claims", None)
    # (gap 14(d)'s FILM_REFUSE caption / face count - film_note's "N takes refused (...)" - retires the film's TAKES only: a search
    # hit of the same upload keeps the search's own rules - a face: another moment, a caption: its own overlay check. The fix-up
    # review 2026-11-12: two talking-head takes of an owner's film banned its aerial moments on every shot, as "a burnt-in logo")
    if cl is not None and f.get("id") and not re.match(r"\d+ takes refused \(", str(f.get("bad") or "")):
        # (batch 13: a broadcaster's own upload retired for a CORNER mark - an earlier run's verdict - stays open for a line that names
        # that broadcaster, as the search path's own refusal does: "overlay-own", gate.owner_mark decides there)
        from studio import gate as G
        own = _corner_mark(f.get("bad")) and G.broadcaster_own(f.get("title"), f.get("channel"), f.get("verified"))
        cl.set_bad(f["id"], "overlay-own" if own else "overlay")


def _films_reread(cx):
    """the refusals pool/FILMS_FILE got since cx.films was read (a review redo beside this running fetch - review.BESIDE_FETCH -,
    another process's film_note) onto cx.films; read again only when the file's mtime changed (footage round 3, gap 22)"""
    fp = os.path.join(cx.root, "pool", FILMS_FILE)
    try:
        mt = os.path.getmtime(fp)
    except OSError:
        return
    if mt == getattr(cx, "films_mt", None):
        return
    cx.films_mt = mt
    rows = [f for f in (_jread(fp) or {}).get("films") or [] if isinstance(f, dict)]
    bad = {f.get("id"): f["bad"] for f in rows if f.get("bad")}
    takes = {f.get("id"): f["bad_takes"] for f in rows if isinstance(f.get("bad_takes"), list)}   # (batch 12: banned takes)
    for f in cx.films:
        if takes.get(f.get("id")):
            f["bad_takes"] = takes[f["id"]]
        if bad.get(f.get("id")) and not f.get("bad"):
            f["bad"] = bad[f["id"]]
            _film_retired(cx, f)


def _about_subject(cx, shot, sw=None):
    """a shot about the subject: its must_show / searches name the subject's word (sw: the films' own - cx.film_word, gap 14(e)),
    or the voice-over says it over the shot"""
    sw = sw or getattr(cx, "subj_word", "")
    if not sw:
        return False
    if sw in str(shot.get("must_show") or "").lower() or any(sw in str(q).lower() for q in shot.get("queries") or []):
        return True
    return _says_subject(cx, shot, sw)


def _film_pick(cx, si, sid, shot, say, any_line=False):
    """the best clean take of the subject's own films (cx.films) for a shot about the subject (any_line: whatever its words name -
    a redo's EMPTY shot) -> its sources.json entry, or None.
    The takes are scored by the picture check against the shot's own words (gate.wanted) on their catalog thumbnails; the best
    ones (>= POOL_MIN, long enough) are cut from the film on this PC and checked like a downloaded clip - a talking head, a QR
    code, another creator's logo / watermark / captions (no line exemption: an owner's own captions are no footage either),
    slides, a still / black clip, the picture check on the clip itself - at most FILM_TRIES. A take is never used twice, a film on
    at most FILM_USES shots and never on two shots in a row (Claims.reserve_take - a redo shot's own old take never blocks its film
    for itself, gap 21); a film the shot's redo avoids is left out, a TAKE the review refused on it ("avoid_takes", gap 21) too, and
    one retired for the video (its mark, an essay: "bad" in pool/FILMS_FILE - read again when the file changes, gap 22; or
    FILM_REFUSE caption / face refusals of its takes, gap 14(d)). "About the subject": the films' own word (cx.film_word).
    None for a shot the films are for: one line says why none fits (member report 2026-11-10: the Stargate sample's OpenAI /
    Oracle line got no take of its 4 films and the log said nothing).
    Footage round 3, batch 13 (the code review of batch 12, which turned the shark sample's films back on):
    - a film whose TITLE names another species than the line's (subjectpool.species_reason - the search path's species_why) is no
      take for it: 'Orca Grandmother Defeats Great White Shark ...' took the Galapagos hammerhead line before its search ran;
    - a line that names a broadcaster ("The BBC's Planet Earth filmed ...": gate.line_broadcaster) takes no film of another channel -
      its own upload comes from the search;
    - the line's own broadcaster's film passes its corner bug (gate.owner_mark, as the search path); refused for that corner bug on
      another line, a broadcaster's own film is left out on THAT line only - never retired for the video;
    - takes within FILM_TIE on their thumbnails are told apart by their cut clips (and a long tied take by both its thumbnails'
      windows): the clip that shows the line best is kept (the test day's shark 5 - the orca strike 26.1-33.5 s won on the thumbnails
      by 0.792 to 0.790 over the fin at the surface)."""
    from studio import gate as G, subjectpool as SP
    films = getattr(cx, "films", None)
    if (not films or cx.com or not getattr(cx, "any_lic", False) or shot.get("kind") not in ("video", "image")
            or not (any_line or _about_subject(cx, shot, getattr(cx, "film_word", None)))):
        return None                                      # (a Creative-Commons-only run: never a standard-licence film)
    _films_reread(cx)                                    # (gap 22: a film the review / another process retired since this run began)
    texts = G.wanted(shot, _vlang(cx))
    dur = shot["end"] - shot["start"] + 1.5
    need = max(TAKE_MIN, dur * SHORT_TAKE)               # (a shorter take is slowed to fit, as the fetch's own short takes)
    avoid = set(shot.get("avoid") or [])
    # (footage round 3, gap 21: the takes the review refused on THIS shot for one take's presenter / captions / another animal -
    # plan "avoid_takes", review.avoid_old / _redo_check / _redo_keep: take_ban - the film's other takes still count)
    avoid_t = {}
    for r in shot.get("avoid_takes") or []:
        tk = r.get("take") if isinstance(r, dict) else None
        if isinstance(tk, (list, tuple)) and len(tk) == 2 and r.get("id"):
            avoid_t.setdefault(r["id"], []).append((float(tk[0]), float(tk[1])))
    # (...and a redo shot's OWN old take - held in the claims until a new clip wins - never blocks its film for that shot itself:
    # Claims.reserve_take mine=; else the FILM_GAP_S test against its own timeline second refused every take of it)
    prev = (getattr(cx, "prev", None) or {}).get(sid)
    old = prev[0] if prev else {}
    otk = old.get("take") if isinstance(old, dict) and old.get("film") else None
    mine = (((float(otk[0]), float(otk[1])), float(shot.get("start", 0)))
            if isinstance(otk, (list, tuple)) and len(otk) == 2 else None)
    bans = _chan_bans(cx, shot)                          # (footage round 3, gap 15: a film of a channel the review refused for a
    #                                                      mark on this shot - or on MARK_SHOTS+ shots - is left out, as its ids)
    lspecies, ltext = _line_species(cx, shot)            # (batch 13: the line's species - a film naming another one is no take)
    lpl_own = _line_places(cx, shot, setting=False) if lspecies else []   # (batch 14: its own places - never a species there)
    otext = _owner_text(cx, shot)                        # (batch 13: the line's own words - its broadcaster, gate.owner_mark)
    bline = G.line_broadcaster(otext)
    cands = []
    nt, why_n = 0, {"off": 0, "low": 0, "short": 0, "held": 0, "more": 0, "bad": 0, "refd": 0, "gone": 0, "species": 0, "owner": 0}
    refused, sp_why = [], []
    for f in films:
        if f["id"] in avoid or f.get("bad") or _chan_banned(bans, f.get("channel")):
            why_n["off"] += 1
            continue
        spw = (SP.species_reason(f.get("title"), getattr(cx, "sp_head", ""), lspecies, getattr(cx, "vspecies", None), ltext,
                                 lpl_own) if lspecies else None)
        if spw:                                          # (batch 13: as the search path's species_why on a hit's title)
            why_n["species"] += 1
            sp_why.append(spw)
            G.log(cx.slug, sid, f"{f['id']} (subject film '{f['title'][:50]}')", spw)
            continue
        if bline and not G.own_channel(f.get("channel"), bline[1]):
            why_n["owner"] += 1                          # (batch 13: the line names its broadcaster - its own upload, searched)
            continue
        ims = [im for t in f["takes"] for im in t["ims"]]
        sc = _gate(G.score_pics_cached, ("subject film", f["name"]), ims, texts)
        if not sc or len(sc) != len(ims):
            why_n["off"] += 1
            continue                                     # (no picture check here: the takes cannot be told apart)
        gone_t = [tuple(x) for x in f.get("bad_takes") or () if isinstance(x, (list, tuple)) and len(x) == 2]
        for k, t in enumerate(f["takes"]):
            nt += 1
            s0, s1 = sc[2 * k], sc[2 * k + 1]
            if any(t["a"] < y and t["e"] > x for x, y in avoid_t.get(f["id"], ())):
                why_n["refd"] += 1                       # (gap 21: refused on this shot before - this take only)
            elif any(t["a"] < y + 0.05 and t["e"] > x - 0.05 for x, y in gone_t):
                why_n["gone"] += 1                       # (batch 12: its captions / a face refused on any shot - banned for the
                #                                          video, pool/FILMS_FILE "bad_takes": never cut again)
            elif max(s0, s1) < POOL_MIN:
                why_n["low"] += 1
            elif t["e"] - t["a"] < need:
                why_n["short"] += 1
            else:
                cands.append({"s": max(s0, s1), "so": min(s0, s1), "frac": 0.3 if s0 >= s1 else 0.75, "f": f, "t": t,
                              "second": False})
    cands.sort(key=lambda x: -x["s"])
    cl, tl, n = cx.claims, shot.get("start", 0), 0
    keep = os.path.join(cx.media, f"shot_{sid}.film.mp4")   # (the passing clip kept while a near-tie's clip is cut too)
    best, own_skip, dead_t = None, set(), set()           # (dead_t: takes refused HERE for captions / a face - never their 2nd window)

    def window(t, frac):
        ln = round(min(dur, t["e"] - t["a"]), 2)
        mid = t["a"] + (t["e"] - t["a"]) * frac          # the window around that thumbnail
        return round(min(max(t["a"], mid - ln / 2), t["e"] - ln), 2), ln
    queue_ = list(cands)
    k = 0
    while k < len(queue_):
        c = queue_[k]
        k += 1
        s, frac, f, t = c["s"], c["frac"], c["f"], c["t"]
        if n >= FILM_TRIES:
            if best is None:
                why_n["more"] += 1
            continue
        if f.get("bad") or f["id"] in own_skip or (f["id"], t["a"]) in dead_t:
            why_n["bad" if f.get("bad") else "off"] += 1
            continue
        tok = cl.reserve_take(sid, f["id"], t["a"], t["e"], tl, mine=mine if f["id"] == old.get("id") else None)
        if tok is None:
            why_n["held"] += 1
            continue
        n += 1
        start, ln = window(t, frac)
        dest = _shot_file(cx.media, sid)                 # (a refused take another program still holds keeps the shot's name -
        #                                                  2026-12-01: this take is cut to the next free one, never onto it)
        say(f"subject film {f['name']} ({f['channel']}): take {t['a']:.1f}-{t['e']:.1f} s @ {start:.1f} s (thumbnails match "
            f"{c['so'] if c['second'] else s:.3f})" + (" - its other thumbnail's window" if c["second"] else "")
            + (" - a near-tie: its clip decides" if best is not None else ""))
        why, sc2 = None, None
        try:
            _local_cut(f["src"], dest, start, ln)
            w, h, d = _probe(dest)
            if h < 700 or w / max(h, 1) < 1.5 or d < ln - 0.6:
                why = f"not usable here ({w}x{h}, {d:.1f} s)"
                f["bad"] = why
        except Exception as e:                           # noqa: BLE001 - the next take
            why = "cut failed: " + str(e)[:60]
        if not why:
            G.prefetch(dest, _head_frames)
            why = ("talking head" if has_talking_head(dest) else "QR code: a sponsor read / an ad" if has_qr(dest) else None)
        if not why:
            # (batch 13: the line's own broadcaster's film - its corner bug passed over, as on the search path)
            own = G.owner_mark(otext, f.get("title"), f.get("channel"), f.get("verified"))
            why = G.overlay_reason(dest, "", **({"owner": own} if own else {}))
            if why and _corner_mark(why) and G.broadcaster_own(f.get("title"), f.get("channel"), f.get("verified")):
                own_skip.add(f["id"])                    # (its own bug on another line: left out HERE, its takes stay for a line
                why += " - the broadcaster's own bug: its film is left out on this line only"   # naming that broadcaster)
            elif why and re.search(r"logo|watermark|mark", why):
                f["bad"] = why                           # (a channel's mark is on every take of its film - kept in pool/FILMS_FILE:
                film_note(cx.root, f["id"], why)         # every later run, resume and redo leaves it out too, footage round 3 gap 22)
                _film_retired(cx, f)
        if not why:
            why = G.slide_reason(dest, "") or G.file_reason(dest)
        if not why:
            sc2 = _gate(G.score, dest, texts)
            if sc2 is not None and sc2 < G.MIN_MATCH:
                why = f"picture does not show '{texts[0]}' (match {sc2:.3f})"
        # footage round 3, gap 14(d): a face / caption refusal is one take's, but FILM_REFUSE of them retire the film too (a QA film
        # refused 9 times for faces and captions stayed in use) - counted in pool/FILMS_FILE: across shots, lanes and processes
        # (batch 12: the take itself is banned for the video at once - pool/FILMS_FILE "bad_takes" - and the film retired only when
        # FILM_REFUSE DIFFERENT takes were refused: the test day's CLS3GLrI6xE lost its clean takes to one caption take cut twice)
        kind = "face" if why == "talking head" else "caption" if str(why or "").startswith("burnt-in caption") else None
        if kind:
            dead_t.add((f["id"], t["a"]))
        if kind and not f.get("bad"):
            tk = _take_key((t["a"], t["e"]))
            if tk not in (f.get("bad_takes") or []):
                f.setdefault("bad_takes", []).append(tk)
            b = film_note(cx.root, f["id"], why, kind, take=(t["a"], t["e"]))
            if b:
                f["bad"] = b
                _film_retired(cx, f)
        if why:
            say(f"subject film {f['name']} @ {start:.0f}s: {why} -> " + (
                "its other takes are left out" if f.get("bad") else
                "this take is left out for the video, the next take" if kind else "the next take"))
            G.log(cx.slug, sid, f"{f['id']}@{start:.0f} (subject film '{f['title'][:50]}')", why)
            _let_go(dest, say)
            cl.release(tok)
            refused.append(re.split(r" \(|:", why)[0])
            continue
        e_ = {"platform": "youtube", "id": f["id"], "title": f["title"], "channel": f["channel"],
              "url": f.get("url") or f"https://www.youtube.com/watch?v={f['id']}", "license": f.get("license"),
              "file": _media_rel(dest), "from": start, "to": round(start + ln, 2), "kind": "video",
              "query": "subject films", "match": sc2, "film": f["name"], "take": [t["a"], t["e"]], "film_why": f["why"]}
        if best is None:
            # (batch 13: the takes still to come within FILM_TIE of this one on the thumbnails - the thumbnails cannot tell them
            # apart: their clips are cut too, the main windows first, then a long tied take's other thumbnail's window)
            rest = [x for x in queue_[k:] if x["s"] >= s - FILM_TIE and not x["second"]]
            seconds = []
            for x in [c] + rest:
                tx, fx = x["t"], 1.05 - x["frac"]
                if abs(window(tx, fx)[0] - window(tx, x["frac"])[0]) >= dur / 2:   # (its 2 thumbnails' windows differ)
                    seconds.append({**x, "frac": fx, "second": True})
            if sc2 is None or not rest or n >= FILM_TRIES:
                cl.commit(tok, t["a"], t["e"])
                say(f"OK  subject film '{f['title'][:60]}' @ {start:.0f}s ({f['channel']}) - {f['why']}")
                return e_
            say(f"subject film {f['name']} @ {start:.0f}s passes (match {sc2:.3f}) - {len(rest)} more take(s) within {FILM_TIE} "
                f"on the thumbnails: cut too, the clip that shows the line best is kept")
            queue_ = [c] + rest + seconds
            k = 1
            try:
                _swap(dest, keep)
            except OSError:                              # (2026-12-01) a file another program holds (LOCK_WAIT_S): this take
                cl.commit(tok, t["a"], t["e"])           # passed every check and is in the file its entry names - it is used,
                say(f"{LOCK_WHY} - the near-tie takes are not cut: this take is used")   # the near-ties are not cut
                say(f"OK  subject film '{f['title'][:60]}' @ {start:.0f}s ({f['channel']}) - {f['why']}")
                return e_
            best = (sc2, e_, tok, f)
            continue
        if sc2 is not None and sc2 > best[0]:
            say(f"subject film {f['name']} @ {start:.0f}s shows the line better (match {sc2:.3f} > {best[0]:.3f}) - kept instead")
            try:
                _swap(dest, keep)
            except OSError:                              # (held: the better take stays in the file its entry names - used now;
                cl.release(best[2])                      #  the kept one goes, the other near-ties are not cut)
                cl.commit(tok, t["a"], t["e"])
                _rm(keep)
                say(f"{LOCK_WHY} - the other near-tie takes are not cut: this take is used")
                say(f"OK  subject film '{f['title'][:60]}' @ {start:.0f}s ({f['channel']}) - {f['why']}")
                return e_
            cl.release(best[2])
            best = (sc2, e_, tok, f)
        else:
            say(f"subject film {f['name']} @ {start:.0f}s (match {sc2 if sc2 is None else round(sc2, 3)}) shows the line no better "
                f"than {best[1]['film']} @ {best[1]['from']:.0f}s ({best[0]:.3f})")
            _let_go(dest, say)
            cl.release(tok)
    if best is not None:
        sc2, e_, tok, f = best
        dest = _shot_file(cx.media, sid)                 # (2026-12-01: a no-better take another program still holds keeps the
        try:                                             #  shot's name - the best take goes to the next free one, never lost)
            _swap(keep, dest)
        except OSError:                                  # (its own copy held past LOCK_WAIT_S - a player opened it: the best
            cl.release(tok)                              #  take cannot move - that ONE clip is given up, the shot searches)
            _rm(keep)
            say(f"{LOCKED} (subject film '{f['title'][:60]}' @ {e_['from']:.0f}s) - the shot goes on to its searches")
            return None
        e_["file"] = _media_rel(dest)
        cl.commit(tok, e_["take"][0], e_["take"][1])
        say(f"OK  subject film '{f['title'][:60]}' @ {e_['from']:.0f}s ({f['channel']}) - {f['why']} (the best of {n} near-tie "
            f"clips, match {sc2:.3f})")
        return e_
    bits = ([f"{why_n['low']} of {nt} take(s) do not show '{texts[0][:50]}' (picture check under {POOL_MIN})"] if why_n["low"] else []) \
        + ([f"{why_n['short']} show it but are shorter than the {need:.1f} s this shot needs"] if why_n["short"] else []) \
        + ([f"{why_n['refd']} refused on this shot before (the review: that take's presenter / captions / another animal)"]
           if why_n["refd"] else []) \
        + ([f"{why_n['gone']} refused for captions / a face before (that take is left out for the video)"]
           if why_n["gone"] else []) \
        + ([f"{why_n['held']} used already or held by a shot within {FILM_GAP_S:.0f} s (a film never on two shots in a row, on "
            f"{FILM_USES} at most)"] if why_n["held"] else []) \
        + ([f"{len(refused)} tried and refused ({', '.join(dict.fromkeys(refused))})"] if refused else []) \
        + ([f"{why_n['more']} more not tried ({FILM_TRIES} tries a shot)"] if why_n["more"] else []) \
        + ([f"{why_n['bad']} of a film left out for this video (its mark, an essay, or captions / a face on {FILM_REFUSE} "
            f"different takes)"] if why_n["bad"] else []) \
        + ([f"{why_n['species']} film(s) whose title names another species ({sp_why[0][:90]})"] if why_n["species"] else []) \
        + ([f"{why_n['owner']} film(s) of another channel than {bline[0]}'s, which the line names (its own upload is searched)"]
           if why_n["owner"] else []) \
        + ([f"{why_n['off']} film(s) avoided / left out"] if why_n["off"] else [])
    say(f"subject films: none fits this shot - " + ("; ".join(bits) or "no take"))
    return None


def _do_shot(cx, si, shot, rt):
    """one shot start to finish (photo first, Commons, search, download, cut, checks, fallbacks) on this thread's lane -> its
    sources.json entry (a card when nothing was found). The caller puts it in place and saves. Every cross-shot rule goes through
    cx.claims, so lanes may run shots side by side. A shot marked "_topup" (THE BALANCE's clip top-up - _topup_try: a copy of a
    planned photo's row with its clip words) is ONE clip search with every check of the search below - its films, its 8 tries -
    and returns a clip that passed them or None: never the pool, the community round, a photo, the closest clip, stock or a card"""
    from studio import gate as G, ytrange as R, subjectpool as SP
    plan, media, slug, live, cl = cx.plan, cx.media, cx.slug, cx.live, cx.claims
    sid = str(shot["id"])
    say = lambda msg, sid=sid: _line(sid, msg)
    topup = bool(shot.get("_topup"))                         # (2026-12-02 THE BALANCE's clip top-up: a clip or nothing - _topup)
    key0 = _search_key(shot)                                 # (before anything below changes the shot: a 'nothing found' keeps it)
    ytskip = []                                              # why its YouTube search was cut short BY THE LANES (no lane left, bot
    #                                                          checks, a throttled IP): a stand-in then gets "yt_skipped" (--retry-skipped)
    partly = []                                              # why its YouTube search did not run to its end (a dead lane, bot
    #                                                          checks, a failed / empty search, a download refused or failed
    #                                                          before its clip was judged): such a 'nothing found' is searched again
    srch = [0, 0]                                            # its YouTube searches: made, with hits (all empty: maybe throttling)

    def say_piece():                                         # this try's piece: MB / s / KiB/s, and where its seconds went
        pz = last_piece()
        if pz:
            say(f"piece {pz['mb']:.1f} MB in {pz['secs']:.1f} s ({pz['kibs']:,.0f} KiB/s, {pz['how']}"
                + (f", lane {_lane_n()}" if len(netproxy.lanes()) > 1 else "") + ")" + took())
        return pz
    found = cx.found

    def dead(kind, q):                                       # a subject search of this kind that keeps finding nothing: skipped
        if cx.com or not (cx.subj_word and cx.subj_word in (q or "").lower()):   # (commentary: its own rules, never skipped)
            return False
        skip, how = found.skip(kind, sid)
        if how == "first":
            netproxy.say(found.dead_line(kind, "first"))
        if how == "probe":
            say(f"'{q}': trying the subject once more (every {SUBJ_PROBE_EVERY}th shot does)")
        elif skip:
            say(f"'{q}' skipped: {_SUBJ_KIND[kind][0]} naming '{found.subject}' found {_SUBJ_KIND[kind][1]} this run")
        return skip

    def noted(kind, q, got, used=False):                     # a subject search's outcome (used = its clip / picture was taken)
        if cx.com or not (cx.subj_word and cx.subj_word in (q or "").lower()):
            return
        back = found.note(kind, (q, kind), got)
        if used:
            back = found.ok(kind) or back
        if back:
            netproxy.say(found.dead_line(kind, "back"))
    entry = None
    dur = shot["end"] - shot["start"] + 1.5
    dur0, cuts = dur, [0]                                    # (cut refusals on this shot: SHORT_AFTER of them -> a shorter take)

    def cut_seen():                                          # edited footage (news, documentaries, explainers) cuts every 3-5 s:
        nonlocal dur                                         # test 7 refused 90 tries for a cut, 11 shots found nothing. After
        cuts[0] += 1                                         # SHORT_AFTER, ask for SHORT_TAKE of the length (never < TAKE_MIN):
        if cuts[0] == SHORT_AFTER and dur0 * SHORT_TAKE >= TAKE_MIN and not cx.com:   # hf_build slows it to fit (max 2.5x)
            dur = round(dur0 * SHORT_TAKE, 2)
            say(f"{SHORT_AFTER} clips cut inside: asking for a {dur:.1f} s take now (slowed to fit the {dur0:.1f} s shot)")
    lead = _clip_lead(cx)                                    # (how long before its cut the build starts a clip: what it SHOWS)
    two_ctx = _two_ctx(cx, shot, lead)                       # (2026-12-01) a cut window with two clean takes fills it - None = never
    two_tmp = [None]                                         # ...the 2nd piece the last such try cut (removed unless the shot uses it)
    alt, alt_file = [-1.0, None], os.path.join(media, f"shot_{sid}.alt.mp4")   # best clip the picture check refused
    alt_tok = [None]                                         # ...its reservation (kept while it may still be used)
    tries = 0                                                # downloads spent on this shot (capped: speed)
    lows = 0                                                 # clips whose picture matched almost nothing (LOW_MATCH): LOW_STOP of
    #                                                          them = the searches find the wrong thing - the fallbacks now
    tl = shot.get("start", 0)
    live.note(si, sid, "starting", force=True)
    if _AS_MAIN:                                             # (2026-12-05, the redo speed plan: the PC's free RAM at each shot's
        m_ = _mem()                                          #  start - a line only, in EVERY fetch run as its own process: the
        #                                                       page, Autopilot, Claude, --detach - the slow stretches read against memory)
        if m_.get("free_mb") is not None:
            say(f"free RAM {m_['free_mb']} MB of {m_.get('ram_mb')} MB (this fetch {m_.get('mb', '?')} MB)")
    if shot["kind"] == "screenshot":
        dest = os.path.join(media, f"shot_{sid}.png")
        say(f"screenshot {shot.get('url')}")
        meta = web_screenshot(shot.get("url", ""), dest)
        if meta:
            entry = {"platform": "web", **meta, "file": f"media/shot_{sid}.png", "from": 0, "to": 0, "kind": "image",
                     "query": shot.get("url")}
            say("OK screenshot")
        elif shot.get("queries"):
            shot["kind"] = "image"                       # fall back to a Commons image
    prev = getattr(cx, "prev", {}).get(sid)                   # a redo shot: (its old entry, the copy of its old file)
    hard = shot.get("miss") == "hard"                         # (review redo / the AI check: a hard miss may take stock / a weak clip)

    def photo_ok(dest, what, floor=None):
        """footage round 3, gap 18: a SOFT redo shot's photo pick (the pool, a Commons / Openverse / web photo) takes the old
        clip's score as its bar - gate.soft_worse, the test review._redo_check's guard refused 3 photos by after the QA redos
        (Ediacaran shot 11's pool photo after LOW_STOP, Stargate shot 3's Commons pick twice; two of them 0.000 vs 0.001). Run on
        the file at dest before its claim (nothing to undo); False = not used, the next photo / search. No bar on search clips:
        a search floor would only add downloads (the wasted ones ran out of tries) - gap 19's soft-miss policy is Rona's call.
        Batch 12 (the blind test day's sharkgw 14): a HARD redo shot's photo has an absolute floor - POOL_MIN (gate.MIN_MATCH):
        a hard redo took a 0.000 photo of a woman named Nicole for the tagged-shark line, nothing compared it with anything.
        floor (batch 14): a hard redo's every-Nth subject photo after its searches - it must show the line better than their
        closest clip too (the pool's own rule there), an empty shot's (no old clip) as well"""
        if cx.com or not (prev or floor is not None):
            return True
        if shot.get("miss") == "hard" or floor is not None:
            fl = max(POOL_MIN, floor or 0.0)
            sc = _gate(G.score, dest, G.wanted(shot, _vlang(cx)))
            if sc is None or sc >= fl:
                return True
            fs = f"{fl:.3f}" if fl > POOL_MIN else f"{POOL_MIN}"
            say(f"{what} (match {sc:.3f}) does not show the line (a hard miss's redo photo needs {fs}) - not used")
            G.log(slug, sid, str(what)[:90], f"a hard redo's photo under the floor (match {sc:.3f} < {fs})")
            return False
        if shot.get("miss") != "soft":
            return True
        sc = _gate(G.score, dest, G.wanted(shot, _vlang(cx)))
        if not _photo_beaten(prev, shot, sc, _vlang(cx)):
            return True
        om = _old_match(prev, shot, _vlang(cx))
        say(f"{what} (match {sc:.3f}) shows the line no better than the old clip (match {om:.3f}) - not used")
        G.log(slug, sid, str(what)[:90], f"a soft redo's photo no better than the old clip (match {sc:.3f} / old clip {om:.3f})")
        return False
    # (2026-12-02, the timed A/B's photo review - studio/brain.py THE BALANCE) a PLANNED photo under the balance (its switch on, a
    # plan it made: _photo_only) ends only with a picture that shows its line at the picture floor POOL_MIN: its first search took
    # whatever Commons / Openverse gave (floor None). pfloor is read by every photo step such a shot can end with - the subject pool,
    # its searches (judged: a refused pick gives way to its source's next result), Commons without its subject filter, the web
    # image, the video's own subject; a library CLIP stays as it was. None (the switch off, a plan made before it, a clip shot):
    # every photo step exactly as before
    pfloor = POOL_MIN if (shot["kind"] == "image" and not cx.com and _photo_only(cx)) else None
    pst = {"n": 0, "said": False}                             # (its pictures downloaded and refused so far: PHOTO_SHOT_MAX)

    def photo_shown(dest, what, floor):                      # a redo's bars (photo_ok), then the photo-before-a-card floor
        if not photo_ok(dest, what):
            return False
        if floor is None or cx.com:
            return True
        # (2026-11-17, Smart finder x F2 note 1: the line's words as F2 reads them - a non-English plan made before its English
        # caption is scored by its searches, never by its must_show in the voice-over's language: gate.wanted with the language)
        sc = _gate(G.score, dest, G.wanted(shot, _vlang(cx)))
        if sc is None or sc >= floor:
            return True
        need_w = "a planned photo" if pfloor is not None else "a photo instead of a card"   # (THE BALANCE's planned photo, above)
        say(f"{what} (match {sc:.3f}) does not show the line ({need_w} needs {floor}) - not used")
        G.log(slug, sid, str(what)[:90], f"{'a planned photo' if pfloor is not None else 'a photo before a card'} under the floor "
                                         f"(match {sc:.3f} < {floor})")
        return False

    def pic_ok(dest, what):                                   # a subject-pool pick: a redo's bars - and a planned photo's floor
        return photo_ok(dest, what) if pfloor is None else photo_shown(dest, what, pfloor)

    def judged(src, q, floor, took, why=None):
        """THE BALANCE's planned photo: a photo source's accept= (wiki_image / openverse_image / web_image) - each result judged in
        the source's own loop: a web title's place / species refusal (why), the picture floor (photo_shown: a redo's bars too), the
        claim (another shot's picture: Claims.photo); refused = the source's NEXT result. took: the urls it accepted (their checks
        are over - named_photo takes them as they are)"""
        def acc(dest_, m):
            t_ = str(m.get("title") or "")
            what = f"{src} '{(t_ or q)[:60]}'"
            w_ = why(t_) if why else None
            if w_:
                say(f"{src} '{q}' -> {t_[:50]}: {w_} - not used")
            elif not photo_shown(dest_, what, floor):
                pass
            elif m.get("url") and not cl.photo(m["url"], dest_):
                say(f"'{t_[:50]}' is taken already (the same picture another shot shows) - next")
            else:
                took.append(m.get("url"))
                return True
            pst["n"] += 1
            return False
        return acc

    def capped():                                             # (its own searches stop after PHOTO_SHOT_MAX refused pictures)
        if pst["n"] < PHOTO_SHOT_MAX:
            return False
        if not pst["said"]:
            pst["said"] = True
            say(f"[photo only] {pst['n']} pictures did not show the line - its other photo searches are skipped (a photo shot "
                f"stays seconds)")
        return True
    # the subject's own photos first: every shot of an archive video (no film of 1919 exists - test 4 got modern stock on 16 of
    # 16 shots), the photo shots of any video
    if entry is None and cx.pool and not topup and shot["kind"] in ("video", "image") and (cx.archive or shot["kind"] == "image"):
        entry = _pool_pick(cx, si, sid, shot, say, ok=pic_ok)
    # an EMPTY shot of a redo (nothing found the last time - member report 2026-11-10: Stargate shot 2, "This is Abilene", stayed
    # a card in both rounds): the subject's own films are tried first, whatever its words name - their picture checks decide (a
    # take that does not show the line is never used) - and a subject photo only when it clearly shows the line (POOL_SURE): a
    # weaker one waits for the searches review._empty_searches wrote (the code review 2026-11-11: Ediacaran shot 11 took a
    # Cyclomedusa disc at 0.056 and none of its searches ran) and the pool's fallback after them
    empty = bool(shot.get("miss")) and getattr(cx, "redo", None) is not None and _nothing(cx.reg.get(sid))
    # the named subject's OWN films first (member report 2026-11-10: its real films - the owners' / local uploads - were met by the
    # searches and dropped or never tried): a shot about the subject gets their take that shows its words best (_film_pick) - never
    # an extinct animal's line (footage round 3, gap 32 + critic C2-32(i): plan "nofilm_name" - a great white film's take is no
    # megalodon, and an EMPTY redo shot took any line's take: any_line). A deep-time line alone keeps them: "What appeared next is
    # called the Ediacaran biota" is the subject's own fossil films, "these cliffs were a tropical sea" the Dorset cliff films
    if entry is None and getattr(cx, "films", None) and not shot.get("nofilm_name"):
        entry = _film_pick(cx, si, sid, shot, say, any_line=empty)
    if entry is None and empty and cx.pool and shot["kind"] in ("video", "image") and not (cx.archive or shot["kind"] == "image"):
        entry = _pool_pick(cx, si, sid, shot, say, POOL_SURE, ok=photo_ok)   # (an archive video / a photo shot asked the pool
        #                                                                       above already; an empty shot has no old clip: no bar)
    if entry is None and getattr(cx, "redo", None) is None and not topup and shot["kind"] in ("video", "image"):
        try:                                                 # the community library's rows for this shot (asked before the lanes:
            from studio import communitylib as _CL           # communitylib.plan_round) - tried on THIS lane before any search but
            entry = _CL.lane_take(cx, si, shot, rt, say)     # AFTER the subject's own photos and films above (review D9), only
            #                                                  their seconds / picture downloaded, every check of the round (the
            #                                                  import inside the try too: one that does not import never stops a shot)
        except (NetDown, LaneRetired):
            raise
        except Exception as e:                               # noqa: BLE001 - never what stops a shot: it searches as before
            entry = None
            say(f"community library: skipped ({netproxy.explain(e, 80)})")
        if entry is not None:
            return entry
    # Smart finder, stage 3.3: a REDO shot (the review's miss, an assembly-line redo handed to this run) asks the member's own
    # library before any search - a soft miss only for a row that beats its old clip, a hard / empty one at the library's floor;
    # the run's own Claims, the first fetch's own checks with this line's words (smartlib.Tier.pick). Local files only
    if (entry is None and getattr(cx, "smart_ok", False)
            and (bool(prev) or (getattr(cx, "redo", None) is not None and bool(shot.get("miss"))) or int(sid) in cx.inj)):
        tier = _smart_tier(cx)
        if tier is not None:
            entry = tier.pick(cx, si, shot, say, prev)
    # the community library for a REDO shot too (2026-12-01; the owner: "whatever is useful for the sourcing ... should be
    # automatic"): a redo searches a hard shot again with new words - the index was asked for exactly its shots with those words
    # before the lanes (fetch: communitylib.plan_round redo=True) and the shot tries its rows here, on its lane, AFTER the member's
    # own library above (the first fetch's order) and before any search: the first fetch's filters and caps (TRIES_SHOT, the
    # video's download cap), never a row this shot refused before (its own verdicts - rejected.jsonl -, the review's refusals,
    # the clip this redo replaces), and a SOFT miss only for a row that shows the line better than its old clip (the tier's own
    # bar). Its entry flows on like the tier's pick: _redo_end frees the old clip's window
    if entry is None and getattr(cx, "redo", None) is not None and shot["kind"] in ("video", "image"):
        cbar = None
        if prev and shot.get("miss") == "soft":
            om_c = _old_match(prev, shot, _vlang(cx))
            cbar = (lambda v, om_c=om_c: not G.soft_worse(v, om_c)) if om_c is not None else (lambda v: False)
        try:
            from studio import communitylib as _CL
            entry = _CL.lane_take(cx, si, shot, rt, say, bar=cbar)
        except (NetDown, LaneRetired):
            raise
        except Exception as e:                               # noqa: BLE001 - never what stops a shot: it searches as before
            entry = None
            say(f"community library: skipped ({netproxy.explain(e, 80)})")
    # the line's own places (member report 2026-11-10: Sam Rayburn Lake, Amarillo, Baird's depot, a Kansas wind farm, Crimea, the
    # Frontier site were kept for lines that name Abilene / Texas / the White Sea): a hit or a photo naming ANOTHER place is refused
    lplaces = _line_places(cx, shot)
    # (gap 2(a): a refused clip's title may vouch only for the places the line itself says or shows - never the video's setting)
    alt_pl = _line_places(cx, shot, setting=False) if lplaces else []
    # 2026-11-16 (bug mwf3kh6m, the branch's 2nd final check): a non-English plan made before its English caption ('En Floride,
    # ...': no place the gazetteer knows) - a hit / a closest clip whose TITLE names another country than its first 2 searches do
    # is refused (_search_countries; {} = no such rule on this line). Never a description or a photo's text: they list many places
    scc = _search_countries(cx, shot, lplaces)
    country_why = (lambda title: SP.country_reason(title, scc, _video_countries(cx))) if scc else (lambda title: None)
    # ...and its own species (footage round 3, gap 12, the C2 shark case: "Tiger Shark Attack" / "Megalodon vs Great White Shark"
    # passed a great-white line on the one word 'shark'): a hit or a photo naming ANOTHER species, or an animal "X vs Y" the line
    # does not say, is refused - on a wildlife video's lines that name a species only
    lspecies, ltext = _line_species(cx, shot)
    spn = _species_names(cx, lspecies)                       # (footage round 3, batch 9, gap 29: the species shares' names - log only)

    def place_why(text):
        from studio import subjectpool as SP_
        return SP_.place_reason(text, lplaces, getattr(cx, "vsaid", ()), getattr(cx, "vpaired", None)) if lplaces else None

    def species_why(text):                                   # (batch 14: the line's OWN places - "Galapagos" of "Hammerheads and
        return (SP.species_reason(text, cx.sp_head, lspecies, getattr(cx, "vspecies", None), ltext, alt_pl)   # Galapagos sharks"
                if lspecies else None)                                                                     # is no species there)

    def namesake_why(text):                                  # gap 2(c): a hit's / a video's DESCRIPTION - the namesake rule only
        if not lplaces or not text:                          # (place_reason's other rules never read free text: a description
            return None                                      # lists many places), worded apart from the title's place rule
        why = SP.namesake_reason(text, lplaces, getattr(cx, "vsaid", ()), getattr(cx, "vpaired", None))
        return why.replace("another place:", "another place (description):", 1) if why else None

    pnames = _photo_namesakes(cx, shot, lplaces)             # (batch 12: the line's own name for its animal - "named Nicole")

    def photo_refuse(text, names=()):                        # (a photo search's result: logged, the next result tried)
        why = place_why(text) or species_why(text) or _namesake_photo(cx, names, lspecies, text)
        if why:
            G.log(slug, sid, str(text)[:90], why)
        return why
    pkw = {"refuse": photo_refuse} if lplaces or lspecies else {}   # (no place / species on this line: the photo searches as before)
    # (batch 13, the code review of batch 12: the namesake test only on the every-Nth SUBJECT photo below - its search holds the
    # subject's word, so a picture naming the animal's name and no animal is a person / a thing named like it. Never on an image
    # line's own searches ('Jaws 1975 film poster', 'Gansbaai shark cage diving'): the name there is what the line shows)
    pkw_s = ({"refuse": lambda text: photo_refuse(text, pnames)} if lplaces or lspecies or pnames else {})
    # a photo's logo / flat-graphic test (_no_logo) reads the line's words: an extinct animal's line (footage round 3, gap 32: plan
    # "nofilm_name") is ABOUT its drawings and reconstructions - gate.LOGO_LINE's 'illustration' / 'drawing' keep a paleo-art picture
    # by its name and its flat colour; its text-on-a-page test stays on (_no_logo: NOFILM_PIC - a labelled plate / size chart passed
    # through, then RULES_NOFILM made it a hard miss). Deep time keeps every test (gate.graphic_reason's text-on-a-page check was made
    # for the Ediacaran sample's captioned paleo-art drawing)
    pline = shot.get("text", "") + (NOFILM_PIC if shot.get("nofilm_name") else "")
    # (2026-11-17, Smart finder x F2 note 4: the searches a web image try of THIS shot made - the subject photo's, the line's own
    # photo step's - so the web image block after the closest clip never searches the same words again, nor takes the picture the
    # photo step refused under its floor)
    web_tried = set()

    def subject_photo(step, floor=None):
        """the every-Nth subject photo's searches (Openverse, a web image, Commons) -> its entry or None. floor: batch 14's
        deferred step of a hard redo (photo_ok's floor)"""
        for q in dict.fromkeys(step):
            if dead("photo", q):
                continue
            dest = os.path.join(media, f"shot_{sid}.jpg")
            meta = None; plat = "openverse"
            pl = pline
            meta = openverse_image(q, dest, exclude=cl.photo_snapshot(dest), subject=_psubj(cx, q), line=pl, **pkw_s)
            if not meta and cx.any_lic:
                web_tried.add(q)
                meta = web_image(q, dest, subject=_psubj(cx, q), exclude=cl.photo_snapshot(dest), line=pl,
                                 log=lambda src, why: G.log(slug, sid, src, why)); plat = "web-image"
            if not meta:
                try:
                    meta = wiki_image(q, dest, subject=_psubj(cx, q) or "", line=pl, **pkw_s); plat = "wikimedia"
                except Exception:
                    meta = None
            nm = _namesake_photo(cx, pnames, lspecies, (meta or {}).get("title")) if meta else None   # (batch 12: a web image
            if nm:                                                                                   # has no refuse= - its title)
                say(f"photo '{q}' -> {str(meta.get('title') or '')[:50]}: {nm} - not used")
                G.log(slug, sid, str(meta.get("title") or q)[:90], nm)
                meta = None
            used = (bool(meta) and photo_ok(dest, f"photo '{q}'", floor)   # (gap 18: a soft redo's bar; batch 12: a hard one's
                    and cl.photo(meta.get("url"), dest))                  # floor) (a photo another shot of this run shows: the next query)
            noted("photo", q, bool(meta), used)
            if used:
                say(f"photo '{q}' -> {meta.get('title','')[:50]}")
                return {"platform": plat, **meta, "file": f"media/shot_{sid}.jpg", "from": 0, "to": 0, "kind": "image", "query": q}
        return None
    # every Nth subject-specific shot gets a REAL PHOTO of the subject (also saves YouTube requests)
    pstep = []                                               # (batch 14: a hard redo's - after its searches and the pool)
    if (entry is None and not topup and shot["kind"] == "video" and cx.photo_every and cx.subj_word and si % cx.photo_every == 1
            and shot.get("queries") and cx.subj_word in shot["queries"][0].lower()):
        base_q = [x for x in shot["queries"][:2] if cx.subj_word in x.lower()][0]
        step = [base_q] + _photo_short(cx, base_q)
        if cx.com:                                       # commentary: an official still / panel of the work (Openverse /
            entry = _web_pick(cx, sid, list(dict.fromkeys(step)), say)   # Commons have none, their subject test is narrow)
        elif hard and (prev or getattr(cx, "redo", None) is not None):
            # (footage round 3, batch 14 - the re-test's sharkgw 14: batch 12 asked the subject pool first on a HARD miss's
            # redo and took a 0.048 great white still - the reviewer's three Nicole searches never ran, and the other arm's
            # winner, a tagged dorsal fin from a video about the trip, was a hit of the shot's first search. A hard miss of a
            # video shot is a call for footage: the reviewer's searches run first, the subject pool (its own fallback below)
            # and then this photo search - each needing to show the line better than the searches' closest clip - after them)
            pstep = step
            say(f"a hard miss's redo: its searches first - the subject photo ('{base_q[:50]}') only after them")
        else:
            entry = subject_photo(step)
    if shot["kind"] == "image" and entry is None and cx.com:   # commentary: comic panels / covers / official stills (web search)
        entry = _web_pick(cx, sid, ([shot.get("wiki")] if shot.get("wiki") else []) + shot.get("queries", []), say)
        if entry is None:
            say("no panel / still found -> searching the work's trailers / clips instead")
    names = _shot_names(cx, shot)                            # the line's own things (HIMARS, Patriot): photos + the video search

    def named_photo(queries, floor=None, judge=False, free=False):
        """the line's own photo, search by search: Commons, then Openverse, then - an all-licence request only (Smart finder stage
        5.3) - a web image -> its entry or None. The planner's generic search (no capital, no digit - plan_gemini.generic_query:
        its "safe" last one, "military launcher truck") only takes a photo that names the line's own thing - never a 1941 Katyusha
        for a HIMARS line; named searches ("Santa Maria replica" on a Columbus line) and one naming the video's subject: as before.
        The line's place / species refusals (pkw, photo_refuse), a redo's bars (photo_ok), never a picture on screen already
        (cl.photo: url + dHash). floor = a picture-check floor (stage 5.1's photo before a card / the closest clip).
        2026-11-17 (Smart finder x F2 note 4): each source keeps its own count of subject searches that find nothing - the Commons /
        Openverse searches as "commons", the web image try as "web" (it was counted as Commons: the web image block after the
        closest clip, which skips a dead "web" search, searched it again and could take the very picture refused here under the
        floor); a dead Commons search still leaves the web try its own turn.
        judge (2026-12-02, THE BALANCE's planned photo - pfloor): each source's results are judged in its own loop (judged: the
        floor, a web title's refusals, the claim) - a refused pick gives way to the source's NEXT result (PHOTO_NEXT a search,
        PHOTO_SHOT_MAX a shot: capped), never the whole search lost to one bad pick; free = no name filter (the video's own subject,
        asked last: its picture must show the line all the same). judge off: every step exactly as before"""
        for q in queries:
            if judge and capped():
                break
            c_dead = dead("commons", q)
            if c_dead and not cx.any_lic:
                continue
            need = (names if names and not free and not re.search(r"[A-Z0-9]", q) and not (set(_pwords(q)) & set(names))
                    and not (cx.subj_word and cx.subj_word in q.lower()) else None)
            dest = os.path.join(media, f"shot_{sid}.jpg")
            meta, plat, barred = None, "wikimedia", False      # (barred: a photo found but under a soft redo's bar - gap 18)
            ptook, n0 = [], pst["n"]                            # (judge: the results its source accepted; the refusals before)
            jkw = lambda src, why=None: {"accept": judged(src, q, floor, ptook, why)} if judge else {}   # noqa: E731
            if not c_dead:
                say(f"commons image '{q}'" + (f" (the photo must name {' / '.join(need)})" if need else ""))
                try:
                    meta = wiki_image(q, dest, subject=need, line=pline, **pkw, **jkw("commons image"),
                                      **({"exclude": cl.photo_snapshot(dest)} if judge else {}))
                except Exception:
                    meta = None
                if meta and judge and meta.get("url") in ptook:
                    pass                                       # (judged in its source's loop: the floor, the claim)
                elif meta and not photo_shown(dest, f"commons image '{(meta.get('title') or q)[:60]}'", floor):
                    meta, barred = None, True
                elif meta and meta.get("url") and not cl.photo(meta["url"], dest):   # another shot's photo (by its picture too),
                    say(f"'{meta.get('title', '')[:50]}' is taken already (another shot, or the photo this redo replaces) - next")
                    meta = None                                                      # or a redo's own rejected one
                if not meta and not (judge and capped()):
                    meta = openverse_image(q, dest, exclude=cl.photo_snapshot(dest), subject=need, line=pline, **pkw,
                                           **jkw("openverse image"))
                    plat = "openverse"
                    if meta and judge and meta.get("url") in ptook:
                        pass
                    elif meta and not photo_shown(dest, f"openverse image '{(meta.get('title') or q)[:60]}'", floor):
                        meta, barred = None, True
                    elif meta and meta.get("url") and not cl.photo(meta["url"], dest):
                        say(f"'{meta.get('title', '')[:50]}' is taken already (the same picture another shot shows) - next")
                        meta = None
                barred = barred or pst["n"] > n0               # (judge: a picture refused in its loop found the subject too)
                noted("commons", q, bool(meta) or barred, bool(meta))   # (a bar refusal found the subject: never a dead search)
            if not meta and cx.any_lic and not dead("web", q) and not (judge and capped()):   # (stage 5.3: a web image - an
                web_tried.add(q)                                                              #  all-licence request only)
                wbar, n1 = False, pst["n"]
                meta = web_image(q, dest, subject=(need[0] if need else _psubj(cx, q)), exclude=cl.photo_snapshot(dest), line=pline,
                                 log=lambda src, why: G.log(slug, sid, src, why), **jkw("web photo", photo_refuse))
                plat = "web-image"
                if not (meta and judge and meta.get("url") in ptook):   # (judged in its loop: its title's refusals too)
                    why_ = photo_refuse(str((meta or {}).get("title") or "")) if meta else None   # (no namesake test: batch 13)
                    if why_:
                        say(f"web photo '{q}' -> {str(meta.get('title') or '')[:50]}: {why_} - not used")
                        meta = None
                    elif meta and not photo_shown(dest, f"web photo '{(meta.get('title') or q)[:60]}'", floor):
                        meta, wbar = None, True
                    elif meta and meta.get("url") and not cl.photo(meta["url"], dest):
                        meta = None
                wbar = wbar or pst["n"] > n1
                noted("web", q, bool(meta) or wbar, bool(meta))   # (the web image search's own count - never Commons')
            if meta:
                return {"platform": plat, **meta, "file": f"media/shot_{sid}.jpg", "from": 0, "to": 0, "kind": "image", "query": q}
        return None
    ponly = False                                            # (THE BALANCE: a planned photo searches photos only - _photo_only)
    if shot["kind"] == "image" and entry is None and not cx.com:
        tried_p = ([shot.get("wiki")] if shot.get("wiki") else []) + shot.get("queries", [])
        # (2026-12-02, the A/B's photo review) THE BALANCE's planned photo: its first search at the picture floor too, each
        # source's results judged one by one (pfloor, judged) - it took any pick before: B2's hard misses scored 0.000
        entry = named_photo(tried_p) if pfloor is None else named_photo(tried_p, pfloor, judge=True)
        if entry is not None:
            say(f"OK {'web photo' if entry.get('platform') == 'web-image' else 'wiki'} {entry.get('title')}")
        # (2026-12-02 review) a planned photo whose photos-only search found NOTHING (its entry "photo_only") gets its full search
        # when it is searched again - the review's redo (the page's AI check, the console's review), --retry-missing, a shot the
        # assembly line hands over: photos first, then its clip tries, like any empty shot. The owner's rule: a time-saver keeps
        # the shots (8 -> 4 tries saved 16 minutes and lost 7 shots); a page / Autopilot run has no hard-miss step of its own
        again = ((getattr(cx, "redo", None) is not None or getattr(cx, "retry", False) or int(sid) in getattr(cx, "inj", ()))
                 and (cx.reg.get(sid) or {}).get("photo_only") is True)
        if entry is None and _photo_only(cx) and again:
            say("[photo only] its photos-only search found nothing before - searched in full now (its photos, then its clip tries)")
        elif entry is None and _photo_only(cx):              # (2026-12-02, its switch on - studio/brain.py THE BALANCE): the
            ponly = True                                     #  subject's photos were asked first (above), its exact thing now:
            more = _photo_words(cx, shot, tried_p)           #  a second wording - then no clip tries in this search
            if more and not capped():
                say("[photo only] a second wording: " + ", ".join(repr(x) for x in more))
                entry = named_photo(more, POOL_MIN, judge=pfloor is not None)   # (a looser wording: its picture must still show
                if entry is not None:                        #  the line - the floor of a photo that stands in for a missed clip)
                    say(f"OK {'web photo' if entry.get('platform') == 'web-image' else 'wiki'} {entry.get('title')} (a second wording)")
            if entry is None:
                say("[photo only] no photo of this line yet - no clip tries in this search (the balance: a planned photo searches "
                    "photos only); Commons without its subject filter, a library clip and a photo of the video's own subject next "
                    "(every photo at the picture floor), then 'nothing found' - the review's redo searches it again in full")
        if entry is None and not ponly:
            say("no usable image -> searching video footage instead")
    # the line words every check reads - an English line's, on a non-English voice-over too - and the title rules' words, its
    # English caption there only (_line_words: 2026-11-16 review; a line no camera filmed keeps its fossil words in both, gap 32;
    # 2026-11-15 review: the text-screen test reads the line alone, .said)
    line_words, title_words = _line_words(cx, shot)
    otext = "" if cx.com else _owner_text(cx, shot)          # (batch 12: the line's own words - gate.owner_mark)
    bans = _chan_bans(cx, shot)                              # (gap 15: the review's channel bans for THIS shot, before any byte)
    qs = [] if ponly else list(shot.get("queries", []))      # (a search that finds nothing adds its short form at the end; THE
    #                                                          BALANCE's planned photo: no clip search at all)
    # (gap 32: an extinct animal's line - plan "nofilm_name" - searches only what exists of it, its fossils / skeleton /
    # reconstruction / drawings: "megalodon" found namesakes, games and today's sharks. None left = no YouTube search, no try spent:
    # its photos, then the hard-miss step. Deep time keeps its searches - a canyon cut 6 million years ago is filmed today)
    nfn = shot.get("nofilm_name") if not cx.com else None
    if nfn:
        skip = [q for q in qs if not SP.NOFILM_OK.search(q)]
        qs = [q for q in qs if q not in skip]
        if skip:
            say(f"no film of a living {nfn} exists ({shot['nofilm']}) - only its fossil / reconstruction searches: "
                + ", ".join(repr(q) for q in skip) + " skipped")
    vt = {}                                                  # tries per video on this shot
    desc_bad = set()                                         # gap 2(c): videos whose description names a namesake of THIS line's
    #                                                          town - skipped on this shot only, never through _NOHD (another
    #                                                          shot may be about that very place)
    share = not cx.com                                       # (VIDEO_TRIES / QUERY_RESERVE: footage only)
    # (bug mwd4v4wl, 2026-11-12: commentary shot 5 of the reproduction downloaded the SAME trailer windows twice - QdBZY2fkU-0 @32s
    # and @50s at tries 1-2 and again at 7-8: commentary keeps no VIDEO_TRIES and no reject memory (_seen_skip / seen() record
    # nothing for the work's own footage), so a video judged "this video cuts too often for this shot" came back through the shot's
    # next search.) This shot's own refusals, kept for its whole search in EVERY mode (footage and commentary) - never a verdict on
    # another shot, whose words / length differ:
    refused_here = {}                                        # (video, start, length) of every window refused in THIS shot -> its
    #                                                          verdict: never downloaded again for it (the same bytes, the same
    #                                                          checks, the same no; a "picture" miss leaves the video, see below)
    gone_here = {}                                           # video -> why it was left for THIS shot (it cuts too often / a montage,
    #                                                          a burnt-in logo, a slide deck / still picture): a later search of the
    #                                                          shot never brings it back
    scr_here = {}                                            # video -> its moments refused for a text screen in 1 of 3 frames, THIS
    #                                                          shot (2026-11-15 review: the 2nd = text-heavy, left as a slide deck)
    budget, clock0 = _shot_budget(), [None]                  # the shot's time (SHOT_BUDGET_S): its clock starts at its first try
    fast_n = 0                                               # (2026-11-30) the member chose Faster matching (studio/footage.py):
    fast_slow = bool(_ADAPT.get("on")) and getattr(cx, "match", "") != "fast" and not _gta_video(cx)   # ... or this run is slow
    if getattr(cx, "match", "") == "fast" or fast_slow:      # fewer tries and a shorter time, then the same fallbacks
        from studio import footage as FP
        budget, fast_n = min(budget, float(FP.FAST_BUDGET_S)), max(SHOT_MIN_TRIES, int(FP.FAST_TRIES))

    def time_up():                                           # before a new try: past its budget after SHOT_MIN_TRIES tries -> the
        nonlocal tries                                       # tries end as if spent (MAX_TRIES), so every loop below leaves the way
        if tries < SHOT_MIN_TRIES or clock0[0] is None:      # it does then and the fallbacks run unchanged (first fetch and redo)
            return False
        secs = _shot_clock() - clock0[0]
        if fast_n and fast_n <= tries < MAX_TRIES:
            why_fast = "this run is slow on this PC" if fast_slow else "the member's choice"
            say(f"Faster matching ({why_fast}): {tries} tries used - falls back to the closest clip / photos / a card")
            tries = MAX_TRIES
            return True
        if secs <= budget:
            return False
        say(f"this shot has looked for {secs:.0f} s - its time is up: falls back to the closest clip / photos / a card "
            f"({tries} tries; a shot's budget is {budget:.0f} s)")
        tries = MAX_TRIES
        return True
    # a line that names something: the searches naming none of it last, after every named one and its 2nd turn (_line_names)
    lnames = _line_names(cx, shot) if share and entry is None else []   # (a shot with its film / photo already: no search runs)
    gen = {q for q in qs if not _names_any(q, lnames)} if lnames and any(_names_any(q, lnames) for q in qs) else set()
    if gen:
        qs = [q for q in qs if q not in gen] + [q for q in qs if q in gen]
        say(f"{len(gen)} search(es) name nothing of what the line names ({' / '.join(lnames[:4])}) - tried after the others, "
            f"their hits must name a word of the line (its must_show / its words): " + ", ".join(repr(q) for q in qs if q in gen))
    turn2 = [False] * len(qs)                                # per search of qs: a search's 2nd turn (its hits it had no share for)
    # (footage round 3, batch 13 - REDO_WEAK: a redo shot's named searches whose share ran out with hits of their first
    # SEARCH_FIRST untried - "owed" their 2nd turn; a later search's weak clip waits for it as the closest clip, held = alt_pass)
    redo_shot = bool(prev) or (getattr(cx, "redo", None) is not None and bool(shot.get("miss")))
    owed, alt_pass, yielded = {}, [False], [False]

    def queue(q2, second):                                   # a search's 2nd turn / short form: at the end - a named one before
        pos = next((k for k in range(qi + 1, len(qs)) if qs[k] in gen), len(qs)) if q2 not in gen else len(qs)   # the generic
        qs.insert(pos, q2); turn2.insert(pos, second)        # (the loop sees what goes in after its current search)

    def owed_first():                                        # the owed searches' 2nd turns move up: right after this search
        moved = []
        for q2 in list(owed):
            k2 = next((k for k in range(qi + 1, len(qs)) if qs[k] == q2 and turn2[k]), None)
            if k2 is not None:
                qs.pop(k2); turn2.pop(k2)
                moved.append(q2)
        for j, q2 in enumerate(moved):
            qs.insert(qi + 1 + j, q2); turn2.insert(qi + 1 + j, True)
        return moved
    for qi, q in enumerate(qs):
        if entry is not None or tries >= MAX_TRIES or time_up():   # (time_up: no search whose hits no try may follow)
            break
        if turn2[qi]:
            owed.pop(q, None)                                # (its 2nd turn: what it owed is tried now)
        yielded[0] = False
        down = rt.yt_down()
        if down or rt.yt_off():                            # a dead download proxy / bot checks: said once, YouTube skipped
            partly.append("YouTube was skipped (no working download lane / bot checks)")   # (several lanes: this lane stops)
            ytskip.append("no download lane was left" if rt.off else "bot checks" if not down else "its download lane was down")
            break
        if dead("youtube", q):                             # a subject YouTube keeps finding nothing for: the next query
            continue
        say(f"yt '{q}'")
        live.note(si, sid, f"searching '{q[:40]}'", tries / MAX_TRIES)
        cc = cx.ccq(q)
        qwork = cx.com and not CM.NEWS_Q.search(q)        # commentary: the work's own footage (a news query: news footage)
        anyup = bool(qwork and getattr(cx, "anyup", False))   # (2026-11-17: ... from any uploader - official channels first)
        hits, memo = rt.hits(si, (q, cc), found)           # (the run's memory: no request, no SEARCH_GAP_S)
        # (2026-11-15 review: who searched them - remembered, or another lane ahead with its own login; None = this lane, now)
        came = "memo" if memo else (rt.ahead.came((q, cc)) if hits is not None and rt.ahead else None)
        try:
            if hits is None:
                rt.gap()                                   # SEARCH_GAP_S before every search on one IP
                hits = _yt_search(q, SEARCH_HITS, cc)          # (gap 16: one results page either way - 16 hits, not 8)
            found.put((q, cc), hits)                       # (never an empty list: maybe throttling - searched again next time)
            cands = yt_candidates(q, dur, cc=cc, entries=hits, max_dur=3 * 3600 if qwork else 3600)
        except Exception as e:
            say("search failed: " + netproxy.explain(e, 80))
            partly.append("a YouTube search failed")
            netproxy.hint_once(e, "[fetch] ")                 # a block on a lane that shares its login: ONE hint per run
            rt.search_failed(e)
            continue
        dropped = {}
        n_hits = len(hits)
        if n_hits and not any(isinstance(h, dict) and (h.get("channel") or h.get("uploader")) for h in hits):
            _nochannel_note(cx.com, came)                   # (2026-11-15: once per run - the yt-dlp version and the login)
        srch[0] += 1
        srch[1] += bool(n_hits)
        if n_hits > len(cands):
            dropped["length / vlog / format words"] = n_hits - len(cands)
        _marine = re.compile(r"(yacht|boat|trawler|ship|marina|harbou?r|sail|ocean|sea\b|cruis|vessel|shipyard|explorer)", re.I)
        marine_topic = bool(_marine.search((plan.get("subject") or "") + " " + q))   # marine words only count for marine topics
        n0 = len(cands)
        said_w = set() if qwork else _spoken(cx, shot)       # (the words over the shot: a channel the line names is its owner)
        own = (lambda c: False) if qwork or cx.com else (lambda c: _owner(c, q, said_w, lplaces))
        # whole names (member report 2026-11-10: one shared word of "Texas and Pacific" / "West Texas" / "Snowball Earth" let
        # Pacific Ocean films and a Texas turbine graveyard through) - and a channel the line names counts as its title does; the
        # line's lower-case species phrase is a whole name too (gap 12: 'shark' of "Tiger Shark Attack" is no evidence for it)
        spk = (cx.sp_head, lspecies, getattr(cx, "vspecies", None)) if lspecies else None
        keep_t = [c for c in cands if (CM.title_names(q, c.get("title")) if qwork else
                                       (title_relevant(q, c.get("title"), getattr(cx, "multi", None), spk) or own(c)))
                  or (marine_topic and _marine.search(c.get("title") or ""))]   # commentary: the NAME words, never just 'trailer'
        if n0 > len(keep_t):
            dropped["off-topic title"] = n0 - len(keep_t)
            if not qwork:                                   # (footage round 3, batch 12: logged - the test day's sharkgw 9 was
                for c in cands:                             # decided by such a drop, traceable only by re-running the filter)
                    if c not in keep_t:
                        G.log(slug, sid, f"{c.get('id')} '{(c.get('title') or '')[:80]}'", _off_topic_why(q, c.get("title"), cx, spk))
        cands = keep_t
        if q in gen:                                        # a search that names nothing of the line: a hit must name a word of
            n0 = len(cands)                                 # its must_show / its own words (or be the line's own channel)
            cands = [c for c in cands if _ms_word(c.get("title"), shot, said_w, _vlang(cx)) or own(c)]
            if n0 > len(cands):
                dropped["no word of the line in title"] = n0 - len(cands)
        demote = []
        for c in cands[:]:                                  # Orby-style title rules: trailers, interviews, essays, CGI, toys,
            ch_ = c.get("channel") or c.get("uploader")     # lectures / student slides / course codes...
            # (2026-11-15, bug mwgsmu8p: a hit with no channel name is judged here as an official channel's upload - the gate below
            # looks its channel up after these rules and refuses it then: never a lookup spent on a 'Breakdown'. The review: a
            # verified mark the answer did not carry at all - yt-dlp's newer format - is judged as there until the gate reads it)
            why = G.title_reason(c.get("title"), title_words, work=qwork,   # (title_words: + a non-English line's caption)
                                 official=qwork and (not ch_ or CM.official_channel(ch_, c.get("channel_is_verified", True))),
                                 any_upload=anyup)                         # (2026-11-17: a scene compilation passes too)
            why = why or G.channel_reason(ch_)              # a watermarked archive seller's preview
            # footage round 3, gap 10: a broadcaster's / its show's title on someone else's channel - a re-upload (its logo, its
            # licence the uploader's word; never a news station; on any line - a line naming it keeping it is Rona's call)
            why = why or (None if qwork else G.reupload_reason(c.get("title"), ch_))
            why = why or _chan_banned(bans, ch_)            # gap 15: a channel the review refused for a mark - before any byte
            why = why or (None if qwork else place_why(c.get("title")))   # another place / a namesake town (member report)
            why = why or (None if qwork else country_why(c.get("title")))   # (bug mwf3kh6m: an old non-English plan's countries)
            why = why or (None if qwork else species_why(c.get("title")))   # gap 12: another species / an unsaid "X vs Y"
            # gap 2(c): the search's free description snippet names the line's town with another state ("Old Abilene Town,
            # Kansas" under a title that says Texas) - the namesake rule only, its own dropped key
            why = why or (None if qwork else namesake_why(c.get("description")))
            if why:
                G.log(slug, sid, c.get("title"), why); cands.remove(c)
                k = why.split(":")[0]
                dropped[k] = dropped.get(k, 0) + 1
            elif G.title_flag(c.get("title"), line_words):  # a 3-4 digit course-code look ("ECE3204"): last, the slide
                cands.remove(c); demote.append(c)           # check decides
            elif getattr(cx, "archive", False):
                why = G.modern_reason(c.get("title"), shot.get("text", ""))   # (the narration only: a planner query "... drone" excuses nothing)
                if why:
                    G.log(slug, sid, c.get("title"), why); cands.remove(c)
                    dropped["modern footage (archive video)"] = dropped.get("modern footage (archive video)", 0) + 1
        cands += demote
        if qwork:                                           # commentary: an official channel's upload of the work first, then
            n0 = len(cands)                                 # (2026-11-17, anyup) a clean upload of its scenes from any channel -
            #                                                 never another creator's essay, edit or reaction, a fake trailer or a
            #                                                 subtitled re-upload (commentary.upload_why); a GTA 6 video: official only
            # the hits naming most of the query's names first (Doom AND the 2005 film before the 2005 film alone: a title
            # with only the film's name showed the wrong scene), then its trailers / clips / scenes
            cands.sort(key=lambda c: (-CM.name_hits(q, c.get("title")), not CM.footage_title(c.get("title"))))
            # (2026-11-15, bug mwgsmu8p: in that order, a hit with no channel name gets it from a lookup first: _settle_channels -
            # the review: so does a named hit the verified mark its answer did not carry, when that mark decides: _no_mark)
            unset = [c for c in cands if not (c.get("channel") or c.get("uploader")) or _no_mark(c)]
            k0 = sum(1 for c in unset if not (c.get("channel") or c.get("uploader")))
            # (2026-11-15 review: each lookup it sends waits as the shot's downloads do - rt.before_dl, one job per IP)
            left, n_look, later = _settle_channels(cands, wait=rt.before_dl) if unset else ({}, 0, {})
            if unset:
                say(" and ".join(x for x in (f"{k0} hit(s) came with no channel name" if k0 else "",
                                             f"{len(unset) - k0} with no verified mark that decides its channel"
                                             if len(unset) > k0 else "") if x)
                    + f": {len(unset) - len(left)} settled by a lookup or this run's channel memory ({n_look} new lookup(s))"
                    + (f", {len(left)} not - " + ("judged as another channel's upload" if anyup else "refused") if left else ""))
            nameless = 0
            for c in cands[:]:                              # (rejected.jsonl names each refused channel: a real studio
                ch, ver = c.get("channel") or c.get("uploader"), c.get("channel_is_verified")   # channel missing from
                why_up = CM.upload_why(c.get("title"), ch, q, ver, any_upload=anyup, dur=c.get("duration"))   # (OFFICIAL shows up there)
                if why_up:
                    cands.remove(c)
                    nameless += not ch
                    why_ = left.get(c.get("id"))
                    G.log(slug, sid, f"{c.get('title')} [{ch or 'no channel name'}{', verified' if ver else ''}]",
                          # (2026-11-18 review: a re-upload refused only for its title said "not an official upload ... is not
                          # an official one" - with anyup a channel is never the reason: its own words are)
                          f"not the work's own footage: {why_up}" + (     # (a hit with no channel name: its lookup's own reason
                              f" - {NOCHANNEL_WHY} ({why_ or 'not looked up'})" if not ch else   # - it could be the official
                              f" - channel '{ch}' is an official one only with YouTube's verified mark - {NOMARK_WHY} ({why_})"
                              if why_ else "") if anyup else                   # channel's: 2026-11-18 review)
                          "not an official upload of the work" + (
                              "" if CM.official_channel(ch, ver) else
                              f": {NOCHANNEL_WHY} ({why_ or 'not looked up'})" if not ch else
                              f": channel '{ch}' is an official one only with YouTube's verified mark - {NOMARK_WHY} ({why_})"
                              if why_ else f": channel '{ch}' is not an official one"))
            if n0 - len(cands) > nameless:
                dropped["not the work's own footage (its title, channel or length)" if anyup else
                        "not an official upload of the work"] = n0 - len(cands) - nameless
            if nameless:
                dropped[NOCHANNEL_WHY] = nameless
            if anyup:                                       # (2026-11-17) official channels first - better quality, fewer claims -
                cands.sort(key=lambda c: not CM.official_channel(c.get("channel") or c.get("uploader"),   # then the clean
                                                                 c.get("channel_is_verified")))           # uploads of others
            # (2026-11-15 review: a hit refused only for YouTube's "not now" at its lookup - a bot check, YouTube skipped on this IP,
            # a failure that can pass, a lookup not made - marks the shot as the try's own failures do: "partly" (a resumed run
            # searches it again), "yt_skipped" (--retry-skipped), the same line, several lanes hand it to another lane. It left a
            # final card: the next run said "found nothing then and are NOT searched again")
            if "bot" in later:
                say(f"YouTube asked for a bot check ({_bot_n()} in a row) -> another video")
                partly.append("YouTube asked for a bot check")
                ytskip.append("a bot check")
                netproxy.hint_once(prefix="[fetch] ")
                rt.after_bot()                              # (several lanes: a lane at its limit stops - its shot goes to another)
            if "blocked" in later:
                say(f"YouTube skipped: {later['blocked']}")
                partly.append("YouTube was skipped (bot checks / a throttled IP)")
                ytskip.append("bot checks / a throttled IP")
                netproxy.hint_once(later["blocked"], "[fetch] ")
                rt.retire(later["blocked"])                 # (several lanes: this lane stops, its shot goes to another)
                tries = MAX_TRIES
            if "again" in later:
                partly.append("a channel lookup failed or was not made")
        subj = cx.subj_word
        if subj and subj in q.lower() and not qwork:       # subject query: the video itself must be about the subject
                                                            # (commentary: the work's trailer rarely names the character)
            n0 = len(cands)
            # ...or a title naming the line's own thing, or its own channel (member report 2026-11-10: "no 'stargate' in title"
            # dropped Oracle's own "Building the Future of AI Infrastructure with Oracle: Abilene, TX" for a line about Oracle,
            # NVIDIA's GB200 films for the Nvidia line, three Dickinsonia films for the Dickinsonia line) - or naming the line's
            # species without its head word (gap 12: "Hammerhead school Galapagos 4K", "Massive Great White Breach" had no 'shark')
            # - or the extinct animal of a line no camera filmed (gap 32: "Megalodon tooth fossil hunt" had no 'shark'; critic E:
            # one filter, gap 12's species first)
            nfw = " " + " ".join(re.findall(r"[a-z0-9]+", nfn.lower())) if nfn else ""   # ("T-Rex Skeleton" names "t rex")
            nf_in = lambda t: bool(nfw) and nfw in " " + " ".join(re.findall(r"[a-z0-9]+", (t or "").lower()))
            cands = [c for c in cands if subj in (c.get("title") or "").lower()
                     or (names and set(_pwords(c.get("title") or "")) & set(names)) or own(c)
                     or (lspecies and SP.species_named(c.get("title"), cx.sp_head, lspecies)) or nf_in(c.get("title"))]
            if n0 > len(cands):
                dropped[f"no '{subj}' in title"] = n0 - len(cands)
        if names and not qwork:                            # the hits naming the line's own thing (HIMARS, Patriot) first - only
            cands.sort(key=lambda c: not (set(_pwords(c.get("title") or "")) & set(names)))   # an order: none is dropped
        if not qwork:                                      # its own channel first (member report 2026-11-10: The White House's
            cands.sort(key=lambda c: not own(c))           # upload, Oracle's Abilene film, NVIDIA's DGX GB200 film, NL Tourism's
            #                                                 Mistaken Point film were never tried) - an order only, the rest as before
        n0 = len(cands)
        docs = bool(G.DOC_WORDS.search(line_words or ""))       # a deck refused for an earlier shot: never downloaded again
        bv = cl.bad_snapshot()
        ovl = {c["id"] for c in cands if not docs and (bv.get(c["id"]) == "overlay" or (   # another channel's logo / captions
            bv.get(c["id"]) == "overlay-own" and not G.owner_mark(otext, c.get("title"), c.get("channel") or c.get("uploader"),
                                                                 c.get("channel_is_verified"))))}   # (batch 12: its owner's line)
        cands = [c for c in cands if c["id"] not in ovl and not (bv.get(c["id"]) == "still" or (bv.get(c["id"]) == "slide" and not docs))]
        if n0 - len(ovl) > len(cands):
            dropped["slides / a still picture earlier"] = n0 - len(ovl) - len(cands)
        if ovl:
            dropped["a burnt-in logo / captions earlier"] = len(ovl)
        # bad_vids "slide?" = slide-like by the pixel test alone (neither the title rule nor SigLIP agreed): tried last for the
        # next shots; refused by it again at another moment = a deck, left for the run (at most 2 downloads of one deck)
        last = [c for c in cands if bv.get(c["id"]) == "slide?" and not docs]
        if last:
            cands = [c for c in cands if c not in last] + last
        say(f"search '{q}': {n_hits} hits, {len(cands)} kept" +
            (" (dropped: " + ", ".join(f"{v} {k}" for k, v in dropped.items()) + ")" if dropped else "") +
            (f", {len(last)} slide-like earlier tried last" if last else "") +
            (" - remembered from an earlier search, no new YouTube search" if memo else ""))
        if n_hits and not qwork:                            # (no hits at all may be throttling: no evidence either way)
            noted("youtube", q, bool(cands))
        short = _short_q(q) if not n_hits else None         # a long search that found NOTHING: its first words once more
        if nfn and short and not SP.NOFILM_OK.search(short):   # (gap 32: never a short form that lost its 'fossil' word)
            short = None
        if short and short not in qs:                       # (test 4: 21 of them - "Great Molasses wave debris path newsreel")
            if gen and not _names_any(short, lnames):
                gen.add(short)                              # (a short form that lost the line's name is generic too)
            queue(short, False)
        # this search's share of the tries: QUERY_RESERVE kept for every later search of the shot (its 2nd turn takes the rest) -
        # and never less than its own QUERY_RESERVE after the searches before it (a redo's 5-6 searches, the reviewer's first,
        # gave caps of -2 / 0 / 2 ...: the reviewer's own searches got no try at all - the fix-up review 2026-11-11). A named
        # search keeps no tries for the generic ones (gen): they share what the named searches left
        mine = lambda k: (qs[k] in gen) == (q in gen) and not turn2[k]      # (a first turn of this search's own kind)
        later = MAX_TRIES - QUERY_RESERVE * sum(1 for k in range(qi + 1, len(qs)) if mine(k))
        cap = (max(QUERY_RESERVE * (1 + sum(1 for k in range(qi) if mine(k))) if q not in gen else tries + QUERY_RESERVE, later)
               if share and not turn2[qi] else MAX_TRIES)
        # footage round 3, batch 12 (the blind test day's abilene 8): gap 16's ranks 9-16 of search 1 took the shot's last try on a
        # rank-13 comparison piece (WTOC "AI Next Door: What Abilene learned ...", match 0.018) and search 2 - the one that gave the
        # other arm its winner - never ran. A search's ranks SEARCH_FIRST+1.. wait for its 2nd turn (queued now, from the run's
        # memory: no new request) while a later search of its own kind has not had its first turn; the first 8 as before
        held = []
        if share and not qwork and not turn2[qi] and _memory_on() and any(mine(k) for k in range(qi + 1, len(qs))):
            rk = {id(h): k for k, h in enumerate(hits)}
            held = [c for c in cands if rk.get(id(c), 0) >= SEARCH_FIRST]
            if held:
                cands = [c for c in cands if c not in held]
                queue(q, True)
                say(f"'{q}': its {len(held)} hit(s) below rank {SEARCH_FIRST} wait until every later search had its first "
                    f"{SEARCH_FIRST} - they come back after the last search")
        # (2026-11-18 review) a commentary video: official channels first across ALL the shot's searches - the shot stops at its
        # first clip that passes, so search 1's clean re-upload took it before search 2's official clip ran. Other channels'
        # uploads wait for this search's 2nd turn (from the run's memory), after every later search had its first
        if anyup and not turn2[qi] and _memory_on() and any(mine(k) for k in range(qi + 1, len(qs))):
            rest = [c for c in cands if not CM.official_channel(c.get("channel") or c.get("uploader"), c.get("channel_is_verified"))]
            if rest:
                cands = [c for c in cands if c not in rest]
                if not held:
                    queue(q, True)
                held = held + rest
                say(f"'{q}': its {len(rest)} upload(s) from other channels wait until every later search had its turn - the "
                    f"work's official channels first")
        for ci, c in enumerate(cands):
            vid = c["id"]
            if tries >= MAX_TRIES or time_up():              # (time_up: before a long film's storyboard lookup too)
                break
            if tries >= cap:                                 # its share is spent: the next search first, its other hits later
                if _memory_on() and not turn2[qi]:            # (from the run's memory: no new YouTube request)
                    if not held:                              # (batch 12: queued already for its held ranks)
                        queue(q, True)
                    say(f"'{q}': its share of the tries is used ({tries}/{MAX_TRIES}) - the next search gets its turn; its "
                        f"other hits come back after the last search" + (" naming the line's own thing" if gen and q not in gen else ""))
                    if redo_shot and share and not qwork and q not in gen:   # (batch 13: REDO_WEAK - its untried first 8 owed)
                        rk1 = {}
                        for j, h in enumerate(hits):
                            rk1.setdefault(h.get("id"), j)
                        if any(rk1.get(x.get("id"), 0) < SEARCH_FIRST for x in cands[ci:]):
                            owed[q] = True
                break
            if share and vt.get(vid, 0) >= VIDEO_TRIES:      # (VIDEO_TRIES of this video for this shot already)
                continue
            if vid not in gone_here and share and not qwork:   # footage round 3, gap 20: a montage verdict on THIS shot by an
                mo = next((r for r in cl.seen_get(vid) if r.get("mont") == sid   # earlier run (rejected.jsonl) or a lane
                           and r.get("long") is not None and r["long"] < MONTAGE_RUN * dur0), None)   # that handed the shot back
                if mo:                                       # - the whole video, as this run's own verdict (zz-fl-stargate_redo3
                    gone_here[vid] = (f"a montage for this shot (its window at {mo['start']:.0f}s"   # shot 4: tries 1, 3, 5).
                                      + (", an earlier run" if mo.get("old") else "") + ")")       # Its scan judged again for
                #                                              the shot's full take NOW (the code review: a retime / a re-plan in
                #                                              the same folder keeps the ids, changes the lengths). dur0, never
                #                                              cut_seen()'s shorter take: an unchanged plan keeps every verdict
            if vid in gone_here:                             # left for this shot by an earlier search's try (bug mwd4v4wl)
                say(f"{vid}: left for this shot already ({gone_here[vid][:70]}) - not tried again, no download")
                continue
            if vid in desc_bad:                              # (gap 2(c): its description named a namesake - this shot only)
                continue
            total = c.get("duration") or 0
            if vid in _NOHD:                                  # (this run, any lane: no 720-1080p stream - no request, no try)
                why_ = _NOHD.get(vid) or ""
                say(f"{vid}: {why_ if why_.startswith(('not a landscape',) + _REUP_WHY) else 'no 720-1080p stream'} "
                    "(found earlier this run) -> next video, no try spent")
                _old_mark(ytskip, vid)                        # (round 2, B5: a held-back verdict met earlier this run - marked too)
                continue
            # (gap 21: a film whose take the review refused on this shot - "avoid_takes" - is cut locally by _film_pick only: a
            # search download of the same upload could land in the refused take again, A -> B -> A)
            if not cl.free(sid, vid, total, tl, list(shot.get("avoid") or [])
                           + [r.get("id") for r in shot.get("avoid_takes") or [] if isinstance(r, dict)]):
                continue
            taken = cl.taken(sid, vid)
            starts = pick_starts(total, dur, taken)[:3]
            # a long film (an archive newsreel: test 9 found the right films and cut the wrong minute of them): its storyboard
            # thumbnails scored against the line first - the best-matching moments are tried before the blind starts
            if not qwork and (getattr(cx, "archive", False) or total >= 600) and total >= MO.MIN_TOTAL:
                why_ = None
                try:
                    sb_info = _lookup(vid)
                    _PRE.need, _PRE.edge = dur, None          # (the landscape rule of this try: _not_hd reads it)
                    try:
                        why_ = _not_hd(vid, sb_info) or _reupload(vid, sb_info)   # (gap 13: a re-upload by its description)
                    finally:
                        _PRE.need = None
                    if not why_:                              # never 32-44 s of picture scores for a film the try refuses
                        MO.tiles(sb_info, total)              # the sheets: read here, outside the lock (once per video)
                        best, top = _gate(MO.scan, sb_info, G.wanted(shot, _vlang(cx)), dur, total, taken)
                except HeldBack as e_:                      # (round 2, B5: a held-back verdict met at the storyboard look - its
                    if not (e_.burst or e_.cached):               #  mark, as at the download)
                        _old_mark(ytskip)
                    best, top = [], None
                except Exception:                           # noqa: BLE001 - the lookup's own errors come back at the download
                    best, top = [], None
                if why_:
                    say(f"{vid}: skipped - {why_} -> next video, no try spent")
                    if why_.startswith(_REUP_WHY):            # (rejected.jsonl: not "<id>@<s>" - no verdict on a moment)
                        G.log(slug, sid, f"{vid} '{(c.get('title') or '')[:60]}'", why_[:150])
                    continue
                if best:
                    say(f"{vid}: storyboard moments {', '.join(f'{b:.0f}s' for b in best)} match the line best (top {top:.3f}) "
                        f"- tried first")
                    starts = (best + [s for s in starts if all(abs(s - b) > dur for b in best)])[:3]
                elif top is not None and top < MO.SKIP_SCORE:  # not one thumbnail of the film shows the line: no download
                    say(f"{vid}: storyboard - no moment of this film shows the line (top {top:.4f}) -> another video, no download")
                    G.log(slug, sid, f"{vid} '{(c.get('title') or '')[:60]}'", f"storyboard: nothing matches the line (top {top:.4f})")
                    continue
                elif top is not None:
                    say(f"{vid}: storyboard - weak match only (top {top:.3f}) - the usual starts")
            n_cut, mi = 0, -1                                 # cut refusals on THIS video for this shot (_cut_next)
            while mi + 1 < len(starts):                       # (a cut can add the take right after it as the next moment)
                mi += 1
                start = starts[mi]
                if tries >= MAX_TRIES or tries >= cap or time_up():
                    break
                if share and vt.get(vid, 0) >= VIDEO_TRIES:   # member report 2026-11-10: 5 tries on one ranch film, the 5th
                    say(f"{vid}: {VIDEO_TRIES} tries of this video for this shot - the next video")   # try of one explainer kept
                    break
                w0 = (vid, round(start, 1), round(dur, 1))    # this window (its start before a clean-start step moves it)
                if w0 in refused_here:                        # refused by this shot's earlier try (bug mwd4v4wl): no try spent
                    say(f"{vid} @ {start:.0f}s: already refused for this shot - no download")
                    if refused_here[w0] == "picture":         # (review 2026-11-12: a picture miss leaves the VIDEO - its branch
                        break                                 # breaks, _seen_skip answers "video" - never its next window through
                    continue                                  # a later search: those tries are kept for new videos)
                tok = cl.reserve(sid, vid, total, start, dur, tl)   # (several lanes: another shot may have taken it meanwhile)
                if tok is None:
                    continue
                # the reject memory: a moment refused before (this shot's other query, or another shot) is not downloaded
                # again when its verdict is certain (_seen_skip) - asked AFTER the reservation, so a lane that refuses it right
                # now has remembered it before giving the window back. No try spent, no YouTube request.
                s0 = start                                    # (the try's own start, before a clean-start step moves it)
                ds0 = dur                                     # (... and its length, before a cut refusal asks for the shorter take:
                #                                               footage round 3, gap 20 - the clip check's cut was remembered at
                #                                               the NEW length, a window never downloaded)
                hit = None if qwork else _seen_skip(cl, vid, start, dur, G.wanted(shot, _vlang(cx)), alt[0])
                if hit and hit[0] != "video" and hit[2] is not None:
                    # (footage round 3, batch 14 - the re-test's ediacaran 11: a REMEMBERED cut went on to the storyboard's next
                    # moment - RDQa0okkpf0 @ 344 s, an armoured fish of a later era - where the live refusal of the same window
                    # leads to the take right after its cut, 195 s, as the main arm's redo took it. Now it takes the live
                    # refusal's own next step (_cut_next on the remembered scan, the shot's cut count, the shorter take): the
                    # memory saves the download, never changes which moment is tried)
                    cl.release(tok)
                    refused_here[w0] = "cut"
                    n_cut += 1
                    d0 = dur
                    cut_seen()
                    how, *nxt = _cut_next(hit[2] or None, n_cut, start, d0, total, dur != d0)
                    say(f"{vid} @ {start:.0f}s skipped, no download: {hit[1]} -> "
                        + ("next video: " + nxt[0] if how == "video" else nxt[1]))
                    G.log(slug, sid, f"{vid}@{start:.0f}", hit[1] + " (remembered, not downloaded again)")
                    if how == "video":
                        gone_here[vid] = nxt[0]
                        break
                    if dur != d0:
                        n_cut = 0
                    if nxt[0] is not None and all(abs(nxt[0] - s) > 2.0 for s in starts[mi + 1:]):
                        starts.insert(mi + 1, nxt[0])
                    continue
                if hit:
                    cl.release(tok)
                    say(f"{vid} @ {start:.0f}s skipped, no download: {hit[1]} -> trying another {hit[0]}")
                    G.log(slug, sid, f"{vid}@{start:.0f}", hit[1] + " (remembered, not downloaded again)")
                    if hit[0] == "video":
                        break
                    continue
                if clock0[0] is None:                         # the shot's clock (SHOT_BUDGET_S) starts at its first try
                    clock0[0] = _shot_clock()
                tries += 1
                vt[vid] = vt.get(vid, 0) + 1
                say(f"try {tries}/{MAX_TRIES}: {vid} '{(c.get('title') or '')[:50]}' @ {start:.0f}s")
                live.note(si, sid, f"clip {tries}/{MAX_TRIES} downloading", (tries - 1) / MAX_TRIES, force=True)
                tell = _teller(live, si, sid, tries, say)
                rt.before_dl()                                # (several lanes: never beside another job on this IP)
                took_reset()                                  # (the piece line says where this try's seconds went)
                dest = _shot_file(media, sid)                 # (2026-12-01: a refused clip another program still holds keeps the
                #                                               shot's name - its later tries write the next free one, never onto it)
                # footage: the byte-range window is checked for cuts / a talking head BEFORE its re-encode (commentary keeps its
                # own order: trailer edges, official footage titles' faces)
                _PRE.need, _PRE.lic, _PRE.at = (None if qwork else dur), cx.any_lic, None
                _PRE.edge = (dur, shot["end"] - shot["start"] + 0.45) if qwork else None   # (the clip check's edge_offset args)
                _PRE.two = None if qwork else two_ctx         # (2026-12-01: a raw window with two clean takes is cut whole, kept)
                _SEEN_T.bad = None
                try:
                    info = yt_download(vid, dest, start, dur + EXTRA, total, tell=tell)   # a little extra: room to step around a cut
                except Refused as e:                          # the raw window: a cut everywhere / a talking head - not re-encoded,
                    slow_ok()                                 # the same verdict and the same next step as the clip checks below
                    say_piece()
                    rec, pat = None, (e.cuts or {}) if e.kind == "cut" else {}
                    if not qwork:                             # remembered (the raw check's sure cuts: times past `start`) - at the
                        #                                       window's own length, before cut_seen() shortens the take; gap 20:
                        #                                       + its scan (the shorter take inside it) and a montage verdict
                        rec = _seen_rec(start, dur, e.kind, [start + t for t in getattr(_SEEN_T, "bad", None) or ()],
                                        long=pat.get("longest"), have=pat.get("have"), ev=pat.get("events"),
                                        after=pat.get("after") if pat.get("events") else None,   # (batch 14: _cut_next's scan)
                                        mont=sid if _is_montage(e.cuts if e.kind == "cut" else None, dur) else None)
                        cl.seen_add(vid, rec)
                    cl.release(tok)
                    refused_here[w0] = e.kind                 # (this shot: never this window again - bug mwd4v4wl)
                    if e.kind == "cut":
                        n_cut += 1
                        d0 = dur
                        cut_seen()
                        how, *nxt = _cut_next(e.cuts, n_cut, start, d0, total, dur != d0)
                        say(f"cut / black flash inside the clip at {start:.0f}s (seen before cutting it) -> "
                            + ("next video: " + nxt[0] if how == "video" else nxt[1]))
                        G.log(slug, sid, f"{vid}@{start:.0f}", "source cut / black flash inside", **_seen_row(rec))
                        if how == "video":
                            gone_here[vid] = nxt[0]           # (a montage / cuts too often: never back through a later search)
                            break
                        if dur != d0:
                            n_cut = 0                         # (the shorter take: this video gets its own chance at it)
                        if nxt[0] is not None and all(abs(nxt[0] - s) > 2.0 for s in starts[mi + 1:]):
                            starts.insert(mi + 1, nxt[0])
                    else:                                     # (gap 20: logged like a subject film's - a redo / a later run
                        #                                       reads the window back and never downloads it again)
                        say(f"talking head at {start + e.at:.0f}s (seen before cutting it) -> trying another moment")
                        G.log(slug, sid, f"{vid}@{start:.0f}", "talking head (seen before cutting it)", **_seen_row(rec))
                    continue
                except R.TooSlow as e:
                    cl.release(tok)
                    say(f"too slow: {e} -> another video")
                    partly.append("a download was too slow (the lane was throttled)")   # (never judged: tried again later)
                    G.log(slug, sid, f"{vid}@{start:.0f}", f"too slow: {e}")
                    if slow_note(e) and (rt.yt_down() or rt.yt_off()):
                        tries = MAX_TRIES                     # this IP is set aside: the shot falls back (photo / library / card)
                        ytskip.append("a throttled download lane")
                    break
                except YouTubeBlocked as e:                   # bot checks / a throttled home IP: said once, YouTube off
                    cl.release(tok)
                    say(f"YouTube skipped: {e}")
                    sw = getattr(e, "skip_why", None)         # (B4: the home internet's HD pause - its own reason)
                    partly.append(f"YouTube was skipped ({sw or 'bot checks / a throttled IP'})")
                    ytskip.append(sw or "bot checks / a throttled IP")
                    netproxy.hint_once(e, "[fetch] ")
                    rt.retire(str(e))                         # (several lanes: this lane stops, its shot goes to another)
                    tries = MAX_TRIES
                    break
                except BotCheck:                              # no slow-path retry into it; BOT_LIMIT in a row = YouTube off
                    cl.release(tok)
                    say(f"YouTube asked for a bot check ({_bot_n()} in a row) -> another video")
                    partly.append("YouTube asked for a bot check")
                    ytskip.append("a bot check")
                    netproxy.hint_once(prefix="[fetch] ")     # on a lane that shares its login: ONE hint per run (Rona)
                    rt.after_bot()
                    break
                except HeldBack as e:                         # (the durable YouTube fix: HD withheld from this player)
                    cl.release(tok)
                    tries -= 1                                # (a lookup, not a download: no try spent)
                    vt[vid] = vt.get(vid, 1) - 1
                    if e.burst or e.cached:                   # B4: this connection's answer - never the video's (no _NOHD)
                        say(f"YouTube held back HD on this connection ({netproxy.explain(e, 80)}) -> next video")
                        ytskip.append(FMT_SKIP)
                        partly.append(FMT_SKIP)
                        if not _BOT.get("fmt") and (rt.yt_down() or rt.yt_off()):
                            tries = MAX_TRIES                 # (its lane set aside, no other: the shot falls back - --retry-skipped)
                        break
                    with _STATE_LOCK:                         # (an isolated verdict: the video's own, as before)
                        _NOHD.setdefault(vid, netproxy.explain(e, 150))
                        _HELDV.add(vid)
                    _old_mark(ytskip)                         # B5: an old yt-dlp / Node gets made-for-kids uploads in 360p or not at
                    #                                           all - the stand-in says so (--retry-skipped after the update)
                    say(f"download failed: {netproxy.explain(e, 70)} - no try spent")
                    break
                except Exception as e:
                    cl.release(tok)
                    nohd = _doomed(e, vid)                    # no 720-1080p stream: a lookup, not a download - no try spent,
                    if nohd:                                  # and no lane looks this video up again this run
                        tries -= 1
                        vt[vid] = vt.get(vid, 1) - 1
                        with _STATE_LOCK:
                            _NOHD.setdefault(vid, netproxy.explain(e, 150))
                        _old_mark(ytskip, vid)                # (round 2, B5: its lookup's held-back verdict, met here)
                    else:                                     # (no HD stream is the video's own: never a reason to search again)
                        partly.append("a download failed")
                    reup = any(w in str(e) for w in ("a re-upload (", _REUP_WHY[1]))   # (gap 13: its description, read before
                    #                                                                    any byte - a stock site's item page too)
                    say((f"skipped - {str(e).replace('lookup failed earlier: ', '')}" if "not a landscape" in str(e) or reup else
                         "download failed: " + netproxy.explain(e, 70))
                        + (" - no try spent" if nohd else ""))
                    if reup:                                  # (rejected.jsonl: not "<id>@<s>" - no verdict on a moment)
                        G.log(slug, sid, f"{vid} '{(c.get('title') or '')[:60]}'", str(e).replace("lookup failed earlier: ", "")[:150])
                    netproxy.hint_once(e, "[fetch] ")         # a 403-style refusal there: the same one hint
                    break
                finally:
                    _PRE.need = _PRE.edge = _PRE.two = None
                pre = getattr(_PRE, "at", None) or 0.0        # > 0: already cut at its clean start, the shot's length (no trim)
                _PRE.at = None
                slow_ok()
                pz = say_piece()
                live.note(si, sid, f"clip {tries}/{MAX_TRIES} checking" + (f" ({pz['kibs']:,.0f} KiB/s)" if pz else ""),
                          (tries - 0.5) / MAX_TRIES, force=True)
                if "creative commons" not in (info.get("license") or "").lower() and not cx.any_lic:
                    say("not Creative Commons -> another video")
                    _let_go(dest, say); cl.release(tok); break
                # gap 2(c): the video's own description (the lookup's, no new request) names the line's town with another state -
                # a title can say "Texas" over Abilene, Kansas. Before any clip check and never the closest clip; the next video
                # (this shot only: a namesake verdict depends on the line, never _NOHD / the seen memory)
                nw = None if qwork else namesake_why(info.get("description"))
                if nw:
                    say(f"{nw} -> next video"); G.log(slug, sid, f"{vid}@{start:.0f}", nw)
                    desc_bad.add(vid)
                    _let_go(dest, say); cl.release(tok); break
                w, h, d = _probe(dest)
                if h < 700 or w / max(h, 1) < 1.5 or d < dur - 1:
                    say(f"rejected {w}x{h} {d:.1f}s"); _let_go(dest, say); cl.release(tok); break
                work = qwork                                  # (commentary: the work's own upload - its edges, its faces)
                # 2026-11-17: a commentary video's upload from a channel that is not the work's own (anyup: a re-upload, a scene
                # compilation, a fan upload) gets the clean-picture checks of any footage - another creator's logo / watermark /
                # captions burnt in, a QR sponsor read - and its entry says so ("reupload": credit the studio); an official one never
                reup = anyup and not CM.official_channel(c.get("channel") or c.get("uploader"), c.get("channel_is_verified"))
                clean = not work or reup
                raw_bad, _SEEN_T.bad = getattr(_SEEN_T, "bad", None), None   # (the raw window's sure cuts, past `start`)
                _SEEN_T.allbad = None
                # cut at the raw window's clean start: that scan IS today's clean_offset verdict (made on the long window, never
                # re-scanned after the trim). A second scan of the cut clip was stricter than today: ffmpeg's first scene scores
                # and the re-encode's own noise refused rough-sea clips the studio always took (review 2026-10-31)
                off = 0.0 if pre > 0.05 else clean_offset(dest, dur, d)
                clip_bad = getattr(_SEEN_T, "bad", None)      # (the clip's: past `start`, or past start + pre when cut there)
                allbad = getattr(_SEEN_T, "allbad", None)     # (2026-12-01: the clip's every bad time - its cut pattern, its tail)

                def seen(verdict, emb=None, kept=False, ek=None, **more):   # this moment, remembered for the run's later tries
                    bad = [s0 + t for t in raw_bad or ()] + [s0 + pre + t for t in clip_bad or ()]   # (footage only; None = its sure
                    rec = None                                # cuts only) -> the record (gap 20: its rejected.jsonl row, _seen_row)
                    if not work and (verdict or bad):
                        rec = _seen_rec(s0, ds0, verdict, bad, emb, ek=ek, **more)
                        cl.seen_add(vid, rec)
                    if not kept:                              # every refusal (cut, face, qr, overlay, slide / still, picture), any
                        refused_here[w0] = verdict            # mode: this shot never downloads this window again (bug mwd4v4wl)
                    return rec
                if off is None and work:                      # a trailer cuts every 1-3 s: clean edges are what counts
                    off = edge_offset(dest, dur, d, shot["end"] - shot["start"] + 0.45)
                    montage = off is not None
                else:
                    montage = False
                # (2026-12-01) the refused clip's own scan, as the raw window's: a montage leaves the video, one cut gives the take
                # right after it, the reject memory keeps it - and a two-take reads its clean runs. A scan's first frames score high
                # on any moving picture (clean_start, has_cut): never a cut here. A trailer's (commentary): no pattern, as before
                cpat = (_cut_pattern([t for t in allbad if t > 0.15], d) if off is None and not work and allbad is not None
                        else None)
                two = two_fail = None                         # (a two-take: the 2nd piece's {"at", "file", "from", "to", ...})
                if off is None and cpat and two_ctx:
                    tw = _two_take(two_ctx, cpat)
                    if tw:                                    # two clean takes: cut both, each checked as one clip would be
                        rel_b = _two_name(cx.reg, sid)
                        two_tmp[0] = os.path.join(cx.root, *rel_b.split("/"))
                        ch_t = c.get("channel") or c.get("uploader")   # (the clip check's owner_mark: the line's own broadcaster's
                        own_t = G.owner_mark(otext, c.get("title"), ch_t, c.get("channel_is_verified"))   # corner bug passes there)
                        two_fail, got = _two_pieces(dest, two_tmp[0], tw, G.wanted(shot, _vlang(cx)), line_words, clean,
                                                    cl.pic_seen, {"owner": own_t} if own_t else None)
                        if got:
                            at_, (a0, a1), (b0, b1) = tw
                            two = {"at": round(at_, 2), "file": rel_b, "from": round(s0 + b0, 3), "to": round(s0 + b1, 3),
                                   **({"match": got["sb"]} if got["sb"] is not None else {}),
                                   **({"pics": [f"{h:016x}" for h in got["pics"]]} if got["pics"] else {})}
                            two_sa, two_pics, two_len = got["sa"], got["pics"], round(a1 - a0, 3)
                            two_win = (round(s0 + min(a0, b0), 3), round(s0 + max(a1, b1), 3))
                            two_cut = s0 + (a1 if a0 < b0 else b1) + TWO_PAD   # (the cut between the two takes, in the video)
                            two_word = next((w for t, w in cx.voice_words if abs(t - at_) < 1e-6), "").strip(" .,;:!?\"'()[]\u2026")
                            start, off = round(s0 + a0, 3), 0.0
                            cl.move(tok, two_win[0], two_win[1] - two_win[0])
                if off is None:
                    n_cut += 1
                    d0 = dur
                    cut_seen()
                    how, *nxt = _cut_next(cpat or None, n_cut, start, d0, total, dur != d0)
                    two_v = (two_fail or {}).get("video")     # (its 2nd take's burnt-in overlay / SigLIP slide: the VIDEO's verdict)
                    if two_v:                                 # the video is left for the run, as the clip check leaves it for one clip
                        how, nxt = "video", [two_fail["ovl"] if two_v == "overlay" else two_fail["sp_why"]]
                    elif how == "moment" and nxt[0] is not None and not _two_after_ok(cpat, two_fail):
                        nxt = [None, "trying another moment" + (" with the shorter take" if dur != d0 else "")
                               + " (the take right after its cut starts on the piece just refused)"]
                    say(f"cut / black flash inside the clip at {start:.0f}s"
                        + (f" (two clean takes, but {two_fail['why']})" if two_fail else "")
                        + " -> " + ("next video (left for this run)" if two_v else "next video: " + nxt[0] if how == "video"
                                    else nxt[1]))
                    _let_go(dest, say); rec = seen("cut", **_pat_rec(cpat, ds0, sid)); cl.release(tok)
                    if two_tmp[0] and os.path.exists(two_tmp[0]):
                        _rm(two_tmp[0])
                    G.log(slug, sid, f"{vid}@{start:.0f}", "source cut / black flash inside", **_seen_row(rec))
                    if two_v:                                 # (its own row, as the clip check writes it: a later redo avoids the video)
                        at_v = f"{vid}@{s0 + float(two_fail['at'][0]):.0f}"
                        if two_v == "overlay":
                            ovl_t = two_fail["ovl"]
                            G.log(slug, sid, at_v, ovl_t, **({"check": "overlay_more"} if two_fail.get("more") else {}))
                            cl.set_bad(vid, "overlay-own" if (_corner_mark(ovl_t) and G.broadcaster_own(c.get("title"),
                                       c.get("channel") or c.get("uploader"), c.get("channel_is_verified"))) else "overlay")
                        else:
                            G.log(slug, sid, at_v, two_fail["sp_why"])
                            cl.set_bad(vid, "slide")
                    if how == "video":
                        gone_here[vid] = nxt[0]               # (cuts too often / a montage: never back through a later search)
                        break
                    if dur != d0:
                        n_cut = 0
                    if nxt[0] is not None and all(abs(nxt[0] - s) > 2.0 for s in starts[mi + 1:]):
                        starts.insert(mi + 1, nxt[0])         # (the take right after its cut: the next moment tried)
                    continue
                if two:                                       # (both pieces cut already: dest is the 1st)
                    pass
                elif pre > 0.05:                              # (cut there once already, from the raw window)
                    start += pre; cl.move(tok, start, dur)
                elif off > 0.05:                              # keep the clean part instead of throwing the clip away
                    try:
                        trim(dest, off, dur)
                    except OSError:                           # (2026-12-01: its file held by another program past LOCK_WAIT_S -
                        say(LOCKED); _rm(dest); cl.release(tok)   # that ONE clip is given up, the next try; never the run)
                        continue
                    start += off; cl.move(tok, start, dur)
                elif not work and allbad is not None and d > dur + 0.05:
                    # (2026-12-01) clean from its start, never trimmed: the file runs EXTRA s past the take the cut check cleared,
                    # and the build shows the shot + its lead from 0.3 s in - for the shorter take (and a long dissolve's lead) more
                    # than was checked, with no slow-down (the file is long enough). That part is checked now: has_cut's rule (a bad
                    # frame 0.15 s .. the shown end + 0.1 s) on the scan clean_offset made of the whole clip - no second decode. A
                    # cut there = the clip ends at the clean take and hf_build slows it to fit: never a frame on screen unchecked
                    shown = shot["end"] - shot["start"] + lead + CLIP_EDGE + SHOW_SLACK
                    end_ = min(shown, d)
                    if shown > dur + 0.01 and any(0.15 < t < end_ + 0.1 for t in allbad):
                        try:
                            trim(dest, 0.0, dur)
                        except OSError:                       # (held past LOCK_WAIT_S: that ONE clip is given up, the next try)
                            say(LOCKED); _rm(dest); cl.release(tok)
                            continue
                        cl.move(tok, start, dur)
                        say(f"clean for its {dur:.1f} s take, not past it: a cut before {end_:.1f} s, which the build would show "
                            f"- the clip ends at the clean take (slowed to fit)")
                face_on = not (work and not reup and CM.footage_title(c.get("title")))   # the work's trailer / clip / scene: its faces
                #                                     (2026-11-18 review: never a re-upload's - "xQc Watches ... Scene" skipped it)
                                                              # are the characters (an official talk show / interview upload
                                                              # keeps the face check - a re-upload with no such title too)
                # ONE decode of the clip for every check below (the face frames, the slide / file / picture frames and the
                # black-frame pass) instead of 5-6: the same frames byte for byte, so the same verdicts. Outside every lock
                # (each lane its own clip); a frame it could not grab is grabbed by its check the old way. A two-take: both pieces'
                # faces and pictures were checked already (_two_pieces) - dest is its 1st piece for every other check below.
                G.prefetch(dest, _head_frames if face_on else None)
                if face_on and not two and has_talking_head(dest):   # (gap 20: logged now - a search's talking heads were never in
                    say(f"talking head at {start:.0f}s -> trying another moment")   # rejected.jsonl, a subject film's were)
                    _let_go(dest, say); rec = seen("face"); cl.release(tok)
                    G.log(slug, sid, f"{vid}@{start:.0f}", "talking head", **_seen_row(rec))
                    continue
                # (footage round 3, batch 9: the log-only values of this clip - YuNet's faces now, the presenter opinion / species
                # shares after the picture check, the overlay hints - go into its entry / its rejected.jsonl row; never a refusal.
                # YuNet's face log costs ~0.35 s of processor a clip with a face (measured here) and decides nothing: only with
                # RONA_GATE_EXP on - members' PCs run hot enough (the overheat report, 2026-11-12); the presenter / species values
                # reuse the picture check's cached embeddings and stay on)
                lx = face_log(dest) if face_on and _gate_exp() else {}
                if clean and has_qr(dest):                   # another creator's sponsor read: another moment of the video
                    say(f"QR code at {start:.0f}s (a sponsor read / an ad) -> trying another moment")
                    G.log(slug, sid, f"{vid}@{start:.0f}", "QR code: a sponsor read / an ad")
                    _let_go(dest, say); seen("qr"); cl.release(tok); continue
                # another creator's logo / watermark / captions burnt in (2026-11-04: a third of test 12's first-look misses, and
                # the redo picked another one 61 % of the time): they run through the whole video - the next video, and this one is
                # left for the run's later shots too (a line about text / screens / signs keeps them: G.DOC_WORDS)
                # (footage round 3, batch 12 - the test day's shark 12: the line's own broadcaster's upload - BBC Earth's Planet Earth
                # clip on "The BBC's Planet Earth filmed ..." - carries its own corner bug: gate.owner_mark passes that corner mark
                # over, never its captions / a ticker band / burnt-in text)
                ch_o, ver_o = c.get("channel") or c.get("uploader"), c.get("channel_is_verified")
                own = None if work else G.owner_mark(otext, c.get("title"), ch_o, ver_o)
                okw = {"owner": own} if own else {}
                if own:
                    say(f"'{ch_o}' is the line's own broadcaster ({own}): a corner mark is its own bug, not another channel's "
                        f"logo - its captions / a ticker band / burnt-in text are still refused")
                ovl = G.overlay_reason(dest, line_words, **okw) if clean else None   # (an official upload's own logo: never)
                # (footage round 3, batch 9: the redo path's stricter passes - one frame's wide subtitle, a mark in 4 of 5 frames,
                # 3-frame medians, gate.overlay_more - on the first fetch only with RONA_GATE_EXP=1: the main PC's measurement. Its
                # refusal is an overlay like any other here; its row says "check": "overlay_more" - counted apart, and a later redo
                # never reads it back as a whole-video verdict, review._rejected_videos)
                hint, more = [], False
                if not ovl and clean and _gate_exp():
                    ovl = G.overlay_more(dest, line_words, hint, **okw)
                    more = bool(ovl)
                if hint:
                    lx["ovl_hint"] = hint
                if ovl:
                    say(f"{ovl} at {start:.0f}s -> next video (left for this run)")
                    G.log(slug, sid, f"{vid}@{start:.0f}", ovl, **lx, **({"check": "overlay_more"} if more else {}))
                    # (batch 12: a broadcaster's own upload refused for a CORNER mark on a line that does not name it stays open
                    # for a line that does - "overlay-own": the next searches drop it unless gate.owner_mark passes it there)
                    cl.set_bad(vid, "overlay-own" if (_corner_mark(ovl) and G.broadcaster_own(c.get("title"), ch_o, ver_o))
                               else "overlay")
                    gone_here[vid] = ovl                      # (the run's bad list drops it from the next searches too)
                    _let_go(dest, say); seen(None); cl.release(tok); break
                # slides first: a still slide deck is a deck (the still check alone tried 3 moments of it, again every shot)
                why = G.slide_reason(dest, line_words) or G.file_reason(dest)   # no model: outside the picture-check lock
                if why:
                    # (2026-11-15 review: a text screen in ONE of the 3 frames - a trailer's title card, a chapter card between
                    # two scenes - is that moment's: another moment of the same video, on every shot. Its 2nd such moment for
                    # this shot = a text-heavy video: refused as a slide deck below - left for this shot, tried last by the next)
                    if why.startswith(G.SCREEN_MOMENT):
                        scr_here[vid] = scr_here.get(vid, 0) + 1
                        if scr_here[vid] >= 2:
                            why = ("slide / text screens at 2 moments of this video, not footage (a text-only screen in 1 of 3 "
                                   "frames at each)")
                    # a slide deck, or a still picture at the video's first moment: its other moments are the same - leave
                    # the video. A still picture / a deck the title or the picture check confirms is never downloaded again
                    # this run; a deck seen by the pixel test alone is tried last, and left for the run when the pixel test
                    # refuses it a 2nd time (another moment, a later shot: a deck every time, not one odd frame)
                    leave = why.startswith("slide") or (why.startswith("still") and mi == 0)
                    if why.startswith("slide"):
                        sure = _gate(G.slide_ban, dest, c.get("title"), line_words) or (
                            "slide-like at 2 moments" if cl.bad(vid) == "slide?" else None)
                        still = not sure and mi == 0 and (_gate(G.file_reason, dest) or "").startswith("still")
                        cl.set_bad(vid, "slide" if sure else "still" if still else "slide?")   # a still picture: the still rule
                        why += (f" ({sure}: left for this run)" if sure else " (a still picture: left for this run)" if still
                                else " (tried last for the next shots)")
                    elif leave:
                        cl.set_bad(vid, "still")
                    say(f"{why} -> trying another {'video' if leave else 'moment'}"); G.log(slug, sid, f"{vid}@{start:.0f}", why)
                    _let_go(dest, say); seen(None); cl.release(tok)
                    if leave:
                        gone_here[vid] = why                  # (a "slide?" deck is only tried LAST by the next searches - and a
                        #                                       line about documents keeps decks: never again for this shot)
                        break
                    continue
                # footage round 3, C gap 4: a picture on screen already, back INSIDE this video's black bars (a pillarboxed photo
                # with a slow zoom - file_reason refuses it only held still): its inside compared with every picture on screen
                # (clip_pics: file_reason's frames from the memo, no decode) BEFORE the picture check's model. Another moment,
                # not another video: a slideshow's next picture may be new (VIDEO_TRIES still caps it). Commentary: the work's
                # own footage, never compared
                pics = [] if work else clip_pics(dest)
                if pics and cl.pic_seen(pics):
                    why = "the same picture is on screen already (inside this video's black bars)"
                    say(f"{why} at {start:.0f}s -> trying another moment")
                    G.log(slug, sid, f"{vid}@{start:.0f}", why)
                    _let_go(dest, say); seen(None); cl.release(tok); continue
                kp = {"pics": [f"{h:016x}" for h in pics]} if pics else {}   # (in its entry: a later run claims them too)
                # (must_show + the first 2 searches, gate.wanted - never the must_show alone: on the Learjet videos that refused 17
                # of 84 used clips, 4 of them passed by the line check, and no score separates a 3D render from them)
                sc = two_sa if two else _gate(G.score, dest, G.wanted(shot, _vlang(cx)))   # (a two-take: its 1st piece's score)
                sp = _gate(G.slide_prob, dest, sc, line_words)
                if not work:                                  # (batch 9, gaps 26 + 29, log only: score()'s cached embeddings)
                    lx.update(_gate(pic_log, dest, spn))
                if sp is not None and sp[1]:
                    why = sp[1]
                    say(f"{why} -> trying another video"); G.log(slug, sid, f"{vid}@{start:.0f}", why, **lx)
                    cl.set_bad(vid, "slide")
                    gone_here[vid] = why
                    _let_go(dest, say); seen(None); cl.release(tok); break
                if sc is not None and sc < (G.MIN_MATCH_WORK if work else G.MIN_MATCH):   # the picture does not show the line:
                                                                                          # keep it only as a fallback
                    why = f"picture does not show '{G.wanted(shot, _vlang(cx))[0]}' (match {sc:.3f})"
                    say(f"{why} -> trying another clip")
                    # remembered with the frames' embeddings (before the file moves: from score()'s own cache) - another shot
                    # re-judges this moment for ITS words instead of downloading it again (_seen_skip); gap 20: the row names
                    # their gate cache entry (gate.emb_key: asked while the clip is still at dest) - a later run re-judges it too
                    emb = None if work or not cl.seen_on else _gate(G.clip_emb, dest)
                    rec = seen("picture", emb, ek=G.emb_key(dest) if emb is not None else None)
                    G.log(slug, sid, f"{vid}@{start:.0f}", why, **_seen_row(rec), **lx)
                    if not work and sc < LOW_MATCH:
                        lows += 1
                        if lows >= LOW_STOP and alt[0] < LOW_MATCH:   # (a weak-but-real clip found already: the tries go on)
                            say(f"{lows} clips in a row show nothing of the line - the searches find the wrong thing: "
                                f"the subject photos / a card instead of more downloads")
                            tries = MAX_TRIES
                    # (footage round 3, gap 2(a) review: the place test BEFORE the slot - a later clip with a higher score whose
                    # title cannot vouch for the line's place never evicts a place-named one: "Historic Old West Town in Texas 4K"
                    # at 0.004 pushed out 'Downtown Abilene After Rain' at 0.003 and the shot ended with no clip)
                    stand = cx.com or not _alt_named(cx, shot, q, names) or _alt_place_ok(info.get("title"), alt_pl)
                    if not stand:
                        say(f"'{(info.get('title') or '')[:50]}' does not name {' / '.join(alt_pl)} - its picture cannot vouch "
                            f"for the place: never the closest clip")
                    elif not cx.com and country_why(info.get("title")):   # (bug mwf3kh6m: an old non-English plan's countries)
                        stand = False
                        say(f"'{(info.get('title') or '')[:50]}' - {country_why(info.get('title'))}: never the closest clip")
                    if stand and sc > alt[0] and not _moved(dest, alt_file):
                        # (2026-12-01, the owner's timed test: this move met WinError 32 - the Editor window played the clip - and
                        # the whole footage step stopped. Held by another program past LOCK_WAIT_S now: that ONE clip is given up,
                        # a clip held before stays the closest one, the shot goes on to its next try)
                        say(LOCKED); _rm(dest); cl.release(tok)
                    elif stand and sc > alt[0]:
                        cl.release(alt_tok[0]); alt_tok[0] = cl.hold_alt(tok)
                        alt[:] = [sc, {"platform": "youtube", "id": vid, "title": info.get("title"),
                                       "channel": info.get("uploader") or info.get("channel"),
                                       "url": f"https://www.youtube.com/watch?v={vid}", "license": info.get("license"),
                                       "file": _media_rel(dest), "from": start, "to": start + dur, "kind": "video",
                                       "query": q, "match": sc, "weak_match": True,
                                       **({"slide_p": sp[0]} if sp is not None else {}), **({"montage": True} if montage else {}),
                                       **kp, **lx}]
                    else:
                        _let_go(dest, say); cl.release(tok)
                    break
                new_e = {"platform": "youtube", "id": vid, "title": info.get("title"),
                         "channel": info.get("uploader") or info.get("channel"),
                         "url": f"https://www.youtube.com/watch?v={vid}", "license": info.get("license"),
                         "file": _media_rel(dest), "from": start, "to": start + (two_len if two else dur), "kind": "video",
                         "query": q, "match": sc, **({"slide_p": sp[0]} if sp is not None else {}),
                         **({"montage": True} if montage else {}), **kp, **lx,
                         **({"reupload": True} if reup else {}),   # (2026-11-17: not the work's own channel - credit the studio)
                         **({"two": two} if two else {})}   # (2026-12-01: its 2nd piece - studio.twotake makes it its own plan shot)
                # (footage round 3, batch 13 - REDO_WEAK: a redo shot's weak clip from a later search waits while an earlier named
                # search still owes hits of its first SEARCH_FIRST - held as the closest clip, that search's 2nd turn goes next)
                if alt_pass[0] and sc is not None and sc <= alt[0]:
                    say(f"'{(info.get('title') or '')[:50]}' (match {sc:.3f}) shows the line no better than the held clip (match "
                        f"{alt[0]:.3f}) - the next video")
                    _let_go(dest, say); seen(None); cl.release(tok)
                    break
                wo = ([q2 for q2 in owed if q2 != q] if redo_shot and share and not work and not turn2[qi] and sc is not None
                      and sc < REDO_WEAK else [])
                if wo:
                    seen(None, kept=True)                     # (its sure cuts: they still rule out other windows over them)
                    if not _moved(dest, alt_file):            # (held by another program past LOCK_WAIT_S: that ONE clip is given
                        say(LOCKED); _rm(dest); cl.release(tok)   # up - the next video, never the run)
                        break
                    cl.release(alt_tok[0]); alt_tok[0] = cl.hold_alt(tok)
                    alt[:] = [sc, new_e]
                    alt_pass[0] = True
                    if ci + 1 < len(cands) and not held:      # (its own untried hits: its 2nd turn, after the others)
                        queue(q, True)
                    moved = owed_first()
                    say(f"'{(info.get('title') or '')[:50]}' (match {sc:.3f}) is weak for a redo shot (under {REDO_WEAK}) - held as "
                        f"the closest clip: " + " / ".join(repr(x) for x in moved or wo) + f" still has untried hits among its first "
                        f"{SEARCH_FIRST} - they go first; the held clip is used when they show the line no better")
                    yielded[0] = True
                    break
                entry = new_e
                seen(None, kept=True)                         # (its sure cuts: they still rule out other windows over them)
                if two:                                       # (one claim: the window both pieces come from)
                    cl.commit(tok, *two_win)
                    cl.pic_add(two_pics)
                    say(f"two clean takes from one clip (a cut at {two_cut:.0f}s) - the shot is split at the word "
                        f"'{two_word}' ({two['at']:.1f} s): its 2nd take is a shot of its own")
                else:
                    cl.commit(tok, start, start + dur)
                cl.pic_add(pics)                              # (gap 4: the picture inside its bars is on screen now)
                say(f"OK  {info.get('title','')[:60]} @ {start:.0f}s")
                if not qwork:
                    noted("youtube", q, True, True)           # a clip from a subject search: never skipped this run
                break
            if entry is not None or tries >= MAX_TRIES or yielded[0]:   # (batch 13: a held weak clip - the owed searches next)
                break
        if entry is not None:
            break
    if two_tmp[0] and not (isinstance(entry, dict) and isinstance(entry.get("two"), dict)):
        _rm(two_tmp[0])                                       # (a 2nd piece cut for a try that a later check refused: never left
        #                                                       behind - the shot's own clip is the 1st piece only when it is used)
    if entry is None and alt_pass[0] and alt[1]:              # (batch 13: the held weak clip passed every check - the owed hits
        if cl.commit_alt(alt_tok[0], alt[1]["from"], alt[1]["to"]):   # showed the line no better: it is the shot's clip)
            own = _shot_file(media, sid)                      # (the shot's name, or the next free one while a refused clip
            if _moved(alt_file, own):                         #  another program holds keeps it)
                cl.pic_add(_hex_pics(alt[1].get("pics")))
                entry = {**alt[1], "file": _media_rel(own)}
                say(f"OK  {(entry.get('title') or '')[:60]} @ {entry['from']:.0f}s - the held clip (match {alt[0]:.3f}): the "
                    f"waiting hits showed the line no better")
                noted("youtube", entry.get("query"), True, True)
            else:                                             # (2026-12-01: a file held by another program past LOCK_WAIT_S - the
                cl.forget(alt[1]["id"], (alt[1]["from"], alt[1]["to"]), tl)   # held clip cannot take the shot's name: that ONE
                say(f"{LOCKED} (the held clip) - the shot goes on to its photos / library / a card")   # clip is given up)
        alt_tok[0] = None
        alt[:] = [-1.0, None]
    if topup:                                                 # (2026-12-02) THE BALANCE's clip top-up (_topup): a clip that passed
        cl.release(alt_tok[0])                                #  every check above, or nothing - never the closest clip, a photo,
        alt_tok[0] = None                                     #  stock or a card: a try that finds no clip KEEPS the shot's photo
        if os.path.exists(alt_file):                          #  (its file is never touched here: the clip tries write .mp4 names)
            _rm(alt_file)
        _stuck_sweep(cx, sid, keep=_files_of(cx, [entry, cx.reg.get(sid)]), tries=LOCK_END_TRIES)
        return entry
    if entry is None and cx.pool:                             # a subject photo that shows the line better than the weak clip
        entry = _pool_pick(cx, si, sid, shot, say, max(POOL_MIN, alt[0]), ok=pic_ok)   # (and before the library / a card below;
        #                                                                                a soft redo: better than its old clip; THE
        #                                                                                BALANCE's planned photo: at its floor too)
    if entry is None and pstep:                               # (batch 14: a hard redo's every-Nth subject photo - after its searches
        entry = subject_photo(pstep, max(POOL_MIN, alt[0]))   # and the pool, under the pool's own bar)
    # Smart finder stage 5.1 - A PHOTO BEFORE A CARD (Rona 2026-11-15: "(1) a PHOTO of that exact thing, with the calm still moves,
    # (2) a clip of the same subject this member already downloaded, (3) only then a card"): a VIDEO shot whose searches found no
    # clip asks for the line's own photo here - BEFORE the closest clip (the best clip the picture check REFUSED: it may score
    # 0.002) with the pool's own bar, max(POOL_MIN, the closest clip's match) - and before the wiki / web / library-stock steps and
    # the card. Its named searches first, a generic search's photo naming the line's thing, the place / species refusals, a redo's
    # bars, never a picture on screen already (named_photo). It renders as a still with its calm move. Never commentary (its
    # _web_pick below) nor a GTA 6 video (its official-moment tier needs the 'nothing found': _gta_gap_one / _gta_gaps). Off: plan
    # "photo_fallback": false / RONA_NO_PHOTO_FALLBACK=1
    photo_tried = False
    # (a redo shot the review marked: a hard miss's photo at its floor, a soft one's only above its old clip - photo_ok; a redo
    # nobody marked - `studio.fetch <slug> <ids>` by hand - keeps its old clip when no new CLIP comes, as before)
    if (entry is None and shot["kind"] == "video" and not cx.com and _photo_fallback(cx) and not _gta_video(cx)
            and not (prev and shot.get("miss") not in ("hard", "soft"))):
        lnm = _line_names(cx, shot)
        pq = list(dict.fromkeys(q for q in ([shot.get("wiki")] if shot.get("wiki") else []) + list(shot.get("queries") or []) if q))
        if lnm:
            pq.sort(key=lambda q: not _names_any(q, lnm))      # (stable: the named searches first, each group in its own order)
        if pq:
            bar = max(POOL_MIN, alt[0])
            say(f"no clip shows this line -> its own photo first (a photo needs {bar:.3f}"
                + (f": better than the closest clip" if alt[1] else "") + ")")
            photo_tried = True
            entry = named_photo(pq, bar)
            if entry is not None:
                say(f"[photo step] photo instead of " + (f"the closest clip (match {alt[0]:.3f})" if alt[1] else "a card")
                    + f": {(entry.get('title') or '')[:60]} ({entry.get('platform')}) - a calm still move")
            elif alt[1]:
                say(f"[photo step] no photo showed the line better than the closest clip (match {alt[0]:.3f})")
    # THE OPEN LIBRARY (studio/smartlib.py's module text, (3) - the smart-open review): its round (or the redo tier) left this shot to
    # the search - its row weaker or older than a strong, fresh match - and nothing the search or the photo step found shows the
    # line: the member's own library at FLOOR, of any age, comes HERE - before the closest clip (a clip the picture check refused),
    # the wiki / web / library-stock steps and a card (Rona's order: a photo, then a clip of its own subject he downloaded, then a
    # card). A search cut short takes the row too, as a stand-in marked for --retry-skipped (the end below). A redo nobody marked
    # keeps its old clip, as the photo step's rule above (THE HARD SHOT further down stays the switch-off path)
    lib_after, lib_cut = False, None
    if entry is None and _open_lib(cx) and not (prev and shot.get("miss") not in ("hard", "soft")):
        lib_after = True
        cut_now = partly + ytskip + (["every YouTube search came back empty (YouTube may have been slowing this PC down)"]
                                     if srch[0] and not srch[1] else [])
        entry = _lib_after(cx, si, shot, say, cut=cut_now[0] if cut_now else None, prev=prev,
                           alt=alt[0] if alt[1] and alt[0] >= 0.002 else None)
        if entry is not None and cut_now:
            lib_cut = ytskip[0] if ytskip else CUT_SKIP
    if entry is None and alt[1] and alt[0] >= 0.002:          # weak but real footage beats generic stock / an empty card
        if shot.get("nofilm_name"):                           # ...never on an extinct animal's line (footage round 3, gap 32: a weak
            #                                                   clip the picture check refused there shows something else - today's
            #                                                   shark for the C2 megalodon line): its photos / the hard-miss step. A
            #                                                   deep-time line alone keeps it (a canyon cut 6 million years ago)
            say(f"the closest clip (match {alt[0]:.3f}) is not used - no film of this line exists ({shot['nofilm']}): its photos, "
                f"then the hard-miss step (a real moment, a style device, an AI image when on, a card)")
        elif _old_beats(prev, hard, alt[0], shot, _vlang(cx)):  # ...but not a redo's soft miss whose old clip matched as well or better
            om = _old_match(prev, shot, _vlang(cx))
            say(f"the closest clip (match {alt[0]:.3f}) is no better than the old one ("
                + (f"match {om:.3f}" if om is not None else "not scored - the picture check is off") + ") - not used")
        elif not cx.com and not _alt_named(cx, shot, alt[1].get("query"), names):
            say(f"the closest clip (match {alt[0]:.3f}) came from '{alt[1].get('query')}', a search that names nothing said over "
                f"this line - not used")                     # (member report 2026-11-10: Corpus Christi for "This is Abilene")
        elif not cx.com and not _alt_place_ok(alt[1].get("title"), alt_pl):   # (gap 2(a): only its title can vouch for the place
            say(f"the closest clip (match {alt[0]:.3f}) '{(alt[1].get('title') or '')[:50]}' does not name "   # - the line's own)
                f"{' / '.join(alt_pl)} - its picture cannot vouch for the place: not used")
        elif not cx.com and country_why(alt[1].get("title")):   # (bug mwf3kh6m: an old non-English plan's countries)
            say(f"the closest clip (match {alt[0]:.3f}) '{(alt[1].get('title') or '')[:50]}' - {country_why(alt[1].get('title'))}: "
                f"not used")
        elif cl.pic_seen(_hex_pics(alt[1].get("pics"))):     # (C gap 4: checked at its try - another lane may have put that
            say(f"the closest clip (match {alt[0]:.3f}) shows a picture another shot took meanwhile (inside its black bars) "
                f"- not used")                               # picture on screen since)
        else:
            if cl.commit_alt(alt_tok[0], alt[1]["from"], alt[1]["to"]):   # (several lanes: unless another shot took its last use)
                own = _shot_file(media, sid)                  # (the shot's name, or the next free one while a refused clip another
                if _moved(alt_file, own):                     #  program holds keeps it)
                    cl.pic_add(_hex_pics(alt[1].get("pics")))
                    entry = {**alt[1], "file": _media_rel(own)}
                    say(f"using the closest clip (match {alt[0]:.3f}) - flagged for the line check")
                    noted("youtube", entry.get("query"), True, True)   # (a weak clip is a clip too)
                else:                                         # (2026-12-01: a file held by another program past LOCK_WAIT_S -
                    cl.forget(alt[1]["id"], (alt[1]["from"], alt[1]["to"]), tl)   # the closest clip cannot take the shot's name:
                    say(f"{LOCKED} (the closest clip) - the shot goes on to its photos / library / a card")   # given up)
            alt_tok[0] = None
    cl.release(alt_tok[0])                                    # a weak clip not used: its window is free again
    if os.path.exists(alt_file):
        _rm(alt_file)                                         # (held: retried; still held - the shot's end tries it again)
    if entry is None and cx.com:                              # commentary: a still / panel of the work for ANY query
        entry = _web_pick(cx, sid, shot.get("queries", []), say)
    if entry is None and not cx.com and not photo_tried and (shot.get("wiki") or shot["kind"] == "image"):
        for q in ([shot.get("wiki")] if shot.get("wiki") else []) + shot.get("queries", []):
            if pfloor is not None and capped():               # (THE BALANCE's planned photo: PHOTO_SHOT_MAX pictures refused)
                break
            dest = os.path.join(media, f"shot_{sid}.jpg")
            ptook = []                                        # (THE BALANCE's planned photo: each result judged in its loop - never
            #                                                   named "took": that would make took() - the piece timer say_piece
            #                                                   calls - a local of this function for every shot, a NameError)
            meta = wiki_image(q, dest, line=pline, **pkw, **({"accept": judged("commons image", q, pfloor, ptook),
                                                               "exclude": cl.photo_snapshot(dest)} if pfloor is not None else {}))
            what_ = f"commons image '{(meta.get('title') or q)[:60]}'" if meta else ""
            if meta and pfloor is not None and meta.get("url") in ptook:
                pass                                          # (judged in its loop: the floor, the claim)
            elif meta and not (photo_shown(dest, what_, POOL_MIN) if (ponly or pfloor is not None) else photo_ok(dest, what_)):
                meta = None                                   # (gap 18: a soft redo's bar; THE BALANCE's planned photo: no subject
                #                                               filter here, so its picture must show the line - POOL_MIN,
                #                                               2026-12-02 review - its full search at a redo too: pfloor)
            elif meta and meta.get("url") and not cl.photo(meta["url"], dest):   # (another shot's photo / the one this redo replaces)
                meta = None
            if meta:
                entry = {"platform": "wikimedia", **meta, "file": f"media/shot_{sid}.jpg", "from": 0, "to": 0, "kind": "image", "query": q}
                say(f"OK wiki {meta['title']}")
                break
    if (entry is None and not cx.com and cx.any_lic and cx.subj_word
            and any(cx.subj_word in q.lower() for q in shot.get("queries", []))):   # (commentary: web_pick searched these already)
        for q in [x for x in shot.get("queries", []) if cx.subj_word in x.lower()]:
            if q in web_tried:                                # (x F2 note 4: this shot's photo step / subject photo searched the
                continue                                      # web for these words already - its picture was judged there)
            if dead("web", q):
                continue
            if pfloor is not None and capped():
                break
            dest = os.path.join(media, f"shot_{sid}.jpg")
            ptook, n1 = [], pst["n"]                          # (THE BALANCE's planned photo: judged in its loop, at its floor)
            meta = web_image(q, dest, subject=_psubj(cx, q), exclude=cl.photo_snapshot(dest), line=pline,
                             log=lambda src, why: G.log(slug, sid, src, why),
                             **({"accept": judged("web photo", q, pfloor, ptook, photo_refuse)} if pfloor is not None else {}))
            if pfloor is not None:
                used = bool(meta) and (meta.get("url") in ptook or (photo_shown(dest, f"web photo '{q}'", pfloor)
                                                                   and cl.photo(meta["url"], dest)))
                noted("web", q, bool(meta) or pst["n"] > n1, used)
            else:
                used = bool(meta) and photo_ok(dest, f"web photo '{q}'") and cl.photo(meta["url"], dest)   # (gap 18: the bar first)
                noted("web", q, bool(meta), used)
            if used:
                entry = {"platform": "web-image", **meta, "file": f"media/shot_{sid}.jpg", "from": 0, "to": 0, "kind": "image", "query": q}
                say(f"web photo '{q}' -> {meta['title'][:50]}")
                break
    # (commentary: never unrelated stock - a name card is better; a redo's soft miss: its old clip is better; an ARCHIVE video:
    # the library is modern business b-roll - test 10's Sputnik line got "profit-skyrocket" - a card on that line is better)
    if entry is None and not cx.com and not getattr(cx, "archive", False) and not _old_beats(prev, hard):
        # (THE BALANCE's planned photo with no photo too - 2026-12-02 review: a library clip costs no search and no download; the
        # names rule below keeps it literal: a line that names something takes only a clip whose words name it)
        # (stage 5.4: a line that names something takes only a stock clip whose words name it - its own names, never the video's
        # setting place, which every line carries; off with the photo step's switch. The stock clips' words are English: a
        # non-English line's names in English - x F2 note 2, _en_names - an English line's as before)
        st_set = getattr(cx, "setting", ()) or ()
        st_names = (_en_names(cx, shot, [n for n in _line_names(cx, shot) if str(n).lower() not in {str(x).lower() for x in st_set}],
                              st_set) if _photo_fallback(cx) else [])
        own = _shot_file(media, sid)                          # (2026-12-01, the media-lock review: a refused clip another program
        try:                                                  # still held under the shot's name - ffmpeg -y onto it ended the whole
            meta = local_stock(shot, own, dur, cl, st_names)  # footage step: the next free name, and a cut that fails anyway is
        except (OSError, subprocess.CalledProcessError) as e:   # that ONE library clip given up - local_stock gave its use back)
            meta = None
            say(f"library clip skipped - its cut failed ({netproxy.explain(e, 90)})")
            if os.path.lexists(own):
                _rm(own)                                      # (a half-written cut: never left under the shot's name)
        stock_low = None                                      # (2026-12-02 review) THE BALANCE's planned photo: the library clip is
        if meta and pfloor is not None:                       # shown instead of its photo - matched by shared words only, so its
            stock_low = _gate(G.score, own, G.wanted(shot, _vlang(cx)))   # picture must show the line at the floor too (B2's
            if stock_low is not None and stock_low < pfloor:  # keyword matches put business / real-estate stock on yacht lines)
                say(f"library clip {meta['title']} (match {stock_low:.3f}) does not show the line (a planned photo needs {pfloor}) - "
                    f"not used")
                G.log(slug, sid, str(meta["title"])[:90], f"a planned photo's library clip under the floor (match {stock_low:.3f} "
                                                          f"< {pfloor})")
                with contextlib.suppress(Exception):
                    cl.stock_release(meta["title"], meta.get("stock_use"))   # (its use back: another line it shows may take it -
                    #                                           a start as a start, bug mxcc6o42 round 6)
                _rm(own)
                meta = None
            else:
                stock_low = None
        if meta:
            entry = {**meta, "file": _media_rel(own)}
            say(f"library clip {meta['title']}")
        elif st_names and stock_low is None:
            say(f"no library clip names {' / '.join(st_names[:3])} - never a clip of another thing (the hard-miss step decides)")
    if prev:
        entry = _redo_end(cx, sid, entry, tl, say)            # nothing better: the old clip back (never a card in its place)
    if entry is None and srch[0] and not srch[1]:             # (before THE HARD SHOT below: such a search did not run to its end)
        partly.append("every YouTube search came back empty (YouTube may have been slowing this PC down)")
    # THE HARD SHOT (2026-12-01; studio/smartlib.py's module text, _hard_lib): nothing above filled this shot - its searches, its
    # photo step, the closest clip, the wiki / web / stock steps, a redo's old clip - so it would end NOTHING FOUND: a clip of its own
    # subject from the member's library first (Rona's order, step 2), outside the 10-videos niche lock for this shot only. Only
    # when its YouTube search ran to its END (the hardlib review: nothing in partly / ytskip) - one that was cut short keeps its
    # 'nothing found' with the reason, and the next run, --retry-missing or --retry-skipped searches it again (_again / skipped_ids).
    # The open library (smartlib.open_lib): no niche lock at all - its way back after the search is _lib_after above, before the
    # closest clip (asked once: lib_after)
    if entry is None and not lib_after:
        entry = _hard_lib(cx, si, shot, say, cut=(partly + ytskip)[0] if (partly or ytskip) else None)
    # (2026-12-02, the A/B's photo review) THE BALANCE's planned photo whose every photo was refused: a photo of the video's OWN
    # subject in a generic search (_subject_qs: "yacht" on the yacht video - B2's "Yachts" wordings were line-check ok 67 % of the
    # time) before 'nothing found' - its picture must show the line at the floor all the same, its own PHOTO_SHOT_MAX
    if entry is None and pfloor is not None:
        sq = _subject_qs(cx)
        if sq:
            pst.update(n=0, said=False)
            say("[photo only] no photo of this line passed - a photo of the video's own subject next: " + ", ".join(repr(x) for x in sq))
            entry = named_photo(sq, pfloor, judge=True, free=True)
            if entry is not None:
                say(f"OK {'web photo' if entry.get('platform') == 'web-image' else 'wiki'} {entry.get('title')} (the video's own "
                    f"subject - its picture shows the line)")
    if entry is None:
        say("NOTHING FOUND - " + ("no photo of this line (the balance: a planned photo searches photos only - no clip tries in "
                                  "this search): the review's redo searches it again in full, its clip tries too" if ponly else
                                  "no clip for this shot yet: the review's redo searches it again") + " (the build never shows its "
            "words as a card - it holds the picture next to it)")
        # when + with which searches: a resumed run never searches it again with the SAME searches (a member's 402-shot fetch
        # re-searched its ~50 'nothing found' shots - up to 8 downloads each - on every restart, before the 261 untouched ones:
        # 7 h and still at 122/402). Its searches changed, or its search was cut short (partly): searched again, after the rest.
        entry = {"platform": "none", "file": None, "kind": "card", "from": 0, "to": 0, "searched": round(time.time()),
                 "key": key0, **({"partly": partly[0]} if partly else {}), **({"photo_only": True} if ponly else {}),
                 **({"retry_pass": cx.retry_pass} if getattr(cx, "retry_pass", None) else {})}
    # a photo / library clip / card that is here ONLY because the lanes cut its YouTube search short: marked (bug mwdh701b - a
    # member's 76 such shots, photos and library clips lost the reason) - `--retry-skipped` fetches exactly these again. Decided
    # again on every run of the shot: kept when YouTube was skipped again, gone when YouTube was searched to its end
    if isinstance(entry, dict):
        entry = {k: v for k, v in entry.items() if k != "yt_skipped"}
        if ytskip and _stand_in(entry):                       # (2026-12-01: THE HARD SHOT's library clip too - its platform is
            entry["yt_skipped"] = ytskip[0]                   #  its upload's own "youtube")
        elif entry.get("lib_hard") and (lib_cut or (prev and _open_lib(cx) and (partly or (srch[0] and not srch[1])))):
            entry["yt_skipped"] = CUT_SKIP                    # (THE OPEN LIBRARY's stand-in after a search YouTube itself cut short -
            #                                                   every search empty, a failed search / download: _lib_after; a later
            #                                                   redo of it cut short again gives it back with the mark)
    # (2026-12-01) a refused clip's file another program still held when the shot let it go (_rm, LOCK_WAIT_S): tried again now -
    # never the file the shot's entry plays (a later try may have written its clip under the same name); still held = the run's
    # end tries once more (_finish). A refused clip never stays the shot's clip: its entry is never written for it
    left = _stuck_sweep(cx, sid, keep=_files_of(cx, [entry]), tries=LOCK_END_TRIES)
    if left:
        say(f"{', '.join(os.path.basename(p) for p in left)} still held by another program - never this shot's clip; the run's "
            f"end tries to remove it again")
    return entry


def skipped_ids(slug, reg=None, plan=None):
    """the shots whose sources.json entry is a stand-in (a photo / library clip / card, a hard shot's clip from the member's own
    library: _stand_in) ONLY because the lanes cut its YouTube search short ("yt_skipped") - in plan order"""
    root = os.path.join("projects", slug)
    if reg is None:
        try:
            reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
        except (OSError, ValueError):
            reg = {}
    if plan is None:
        try:
            plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
        except (OSError, ValueError):
            plan = {"shots": []}
    marked = {k for k, v in (reg or {}).items() if isinstance(v, dict) and v.get("yt_skipped") and _stand_in(v)}
    order = [int(sh["id"]) for sh in plan.get("shots") or [] if str(sh.get("id")) in marked]
    return order + sorted(int(k) for k in marked if k.isdigit() and int(k) not in order)


def legacy_skipped(slug):
    """a video fetched before the stand-ins were marked (bug mwdh701b's own 76 shots, 2026-11-12): its run's log names them - the
    shot lines WITHOUT a lane tag after "no download lane is left for YouTube in this run" are the fallback worker's (every lane
    worker's line says "(lane N)"), up to that run's "[fetch] lanes:" summary; the shots whose entry is still a stand-in (not a
    YouTube clip) -> [shot ids] in plan order. fetch.log (a --detach run), else the page's job.log."""
    root = os.path.join("projects", slug)
    try:
        reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
        shots = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8")).get("shots") or []
    except (OSError, ValueError, AttributeError):
        return []
    kinds = {str(s.get("id")): s.get("kind") for s in shots if isinstance(s, dict)}
    for name in ("fetch.log", "job.log"):
        try:
            with open(os.path.join(root, name), encoding="utf-8", errors="replace") as fh:
                lines = fh.read().splitlines()
        except OSError:
            continue
        at = max((i for i, l in enumerate(lines) if "no download lane is left for YouTube in this run" in l), default=None)
        if at is None:
            continue
        ids = []
        for l in lines[at + 1:]:
            if "[fetch] lanes: " in l:
                break
            m = re.search(r"\[fetch\] shot (\d+): ", l)          # (a lane worker's: "[fetch] shot 6 (lane 3): ...")
            if m and m.group(1) not in ids:
                ids.append(m.group(1))
        got = [int(i) for i in ids if isinstance(reg.get(i), dict) and reg[i].get("platform") != "youtube"
               and kinds.get(i) in ("video", None)]               # (an image / card shot never needed YouTube)
        if got:
            return got
    return []


def _lanes_words(out):
    """lanes_out -> "(lanes 3, 2 and 1 stopped at a robot check - their saved YouTube logins look stale)" / "(no download lane was
    left)" """
    st = [o for o in (out or []) if o.get("why") in ("stale", "blocked")]
    if st:
        ns = [str(o["n"]) for o in st]
        w = ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " and " + ns[-1]
        return (f"(lane{'s' if len(ns) > 1 else ''} {w} stopped at a robot check - "
                f"{'its saved YouTube login looks' if len(ns) == 1 else 'their saved YouTube logins look'} stale)")
    return "(no download lane was left)" if out is not None else "(YouTube was skipped - bot checks / no download lane left)"


def _skip_reason(reg, ids):
    """(C2) the stand-ins' top yt_skipped reason in words for the bar / the summary: "no download lane left" (lanes, logins, bot
    checks - as before), or YouTube's HD held back / this PC's old yt-dlp or Node"""
    from collections import Counter
    c = Counter(str((reg.get(str(i)) or {}).get("yt_skipped") or "") for i in ids)
    top = c.most_common(1)[0][0] if c else ""
    return ("YouTube held back HD on this connection" if top == FMT_SKIP else "this PC's yt-dlp / Node is too old" if top == OLD_SKIP
            else "their YouTube search did not run to its end (it came back empty or failed)" if top == CUT_SKIP
            else "no download lane left")


def skipped_line(slug, n, lanes_out=None, why=None):
    """the run summary's last line when shots got a stand-in only because YouTube was skipped: the count, why, and the ONE command
    (2026-11-23: worded by the stand-ins' own reason - a held-back HD or an old yt-dlp / Node is no lane login to refresh)"""
    if why and why != "no download lane left":
        fix = ("python -m studio.ytdeps ensure (or the Node line of python -m studio.preflight), then: "
               if "too old" in why else "")
        return (f"[fetch] {n} shot(s) got a photo / library clip / card only because {why}. {fix}python -m studio.fetch {slug} "
                f"--retry-skipped --detach - exactly those {n} shots search YouTube again (each keeps what it has when nothing "
                f"better comes). Do it BEFORE the line check (review split).")
    return (f"[fetch] {n} shot(s) got a photo / library clip / card only because YouTube was skipped {_lanes_words(lanes_out)}. "
            f"Refresh the proxies' logins (each proxy's box under Download proxies says how; Test all should say \"works\"), then: "
            f"python -m studio.fetch {slug} --retry-skipped --detach - exactly those {n} shots search YouTube again (each keeps what "
            f"it has when nothing better comes). Do it BEFORE the line check (review split): its redo would rewrite their searches, "
            f"which never ran.")


def _gta_gap_one(cx, shot, entry):
    """a GTA 6 video (2026-11-15 review - the assembly line rendered parts with the text card: _gta_gaps runs at the fetch's END,
    once the line had reviewed and rendered every part): a GTA line that ends 'nothing found' gets its official moment (else a
    calm one) HERE, one shot at a time, before its entry is saved - so a part is filled before the line reviews it (studio.gta6
    place only=[id] gaps=True, under this fetch's own lock; the main thread only: sources.json's one writer here). Asked once a run
    whether the video is a GTA 6 one; a problem turns it off for the run (the end's _gta_gaps tries again, and says how by hand).
    -> the entry to save: place's, else entry as it came"""
    if not _nothing(entry) or shot.get("kind") == "card" or getattr(cx, "g6", None) is False:
        return entry
    sid = str(shot["id"])
    try:
        from studio import gta6 as G6
        if getattr(cx, "g6", None) is None:
            cx.g6, cx.g6_said = bool(G6.wants(cx.slug)), set()
        if not cx.g6:
            return entry

        def say(m):                                    # (a line every call says - the opt-out note - only once a run)
            if m not in cx.g6_said:
                cx.g6_said.add(m)
                print(m, flush=True)
        got = G6.place(cx.slug, only=[sid], gaps=True, say=say)
    except (Exception, SystemExit) as e:                # noqa: BLE001 - never what stops a fetch
        cx.g6 = False
        print(f"[fetch] GTA 6: the official-moment tier is off for the rest of this run ({str(e)[:160]}) - the fetch's end tries "
              f"again", flush=True)
        return entry
    if sid not in (got or {}):
        return entry
    from studio import srcjson as SJ
    e = SJ.read(cx.reg_path).get(sid)
    return e if isinstance(e, dict) and e.get("file") else entry


def _gta_gaps(cx):
    """a GTA 6 video (2026-11-15 - a member's video showed "Most GTA 6 videos exaggerate from here on" as a full-screen text card:
    the search found nothing for the line, so the renderer drew its words): every GTA line this fetch found nothing for gets the
    official moment of the line from the pack / the member's own gameplay, else the closest official still - never a text card
    (studio.gta6 place gaps=True; a news line, a line about another game and a plan card keep theirs). At the end of every fetch,
    a redo's too; it never stops the fetch - a problem is said with the command that does it by hand. -> the shots it filled.
    (2026-11-15 review: each line is done during the run - _gta_gap_one; this takes what is left: an earlier run's 'nothing found'
    the run kept, a line the run's tier could not do)"""
    if not any(_nothing(cx.reg.get(str(s["id"]))) or str(s["id"]) not in cx.reg for s in cx.plan["shots"] if s.get("kind") != "card"):
        return {}
    try:
        from studio import gta6 as G6
        if not G6.wants(cx.slug):
            return {}
        got = G6.place(cx.slug, gaps=True, say=lambda m: print(m, flush=True))
    except (Exception, SystemExit) as e:                # noqa: BLE001 - never what stops a fetch
        print(f"[fetch] GTA 6: the lines with nothing found could not get their official moment ({str(e)[:160]}) - by hand: "
              f"python -m studio.gta6 place {cx.slug} --gaps", flush=True)
        return {}
    if got:
        from studio import srcjson as SJ
        now = SJ.read(cx.reg_path)
        for k in got:                                  # (in place: Claims and the lane workers hold this dict)
            if k in now:
                cx.reg[k] = now[k]
    return got


def no_pack_stop(slug):
    """a console fetch of a GTA 6 video with no official pack on this PC (studio.gta6 needs_pack - the member's own TAGGED gameplay
    replaces it, nothing else) -> the stop's message, None = go on. (2026-11-22) gameplay that does not count yet is named with how it
    counts: without the pack, the gap tier had no moment for the lines the search found nothing for (two members' empty cards)"""
    try:
        from studio import gta6 as G6
        if not G6.needs_pack(slug):
            return None
    except Exception:                          # noqa: BLE001 - never stop a fetch for the check itself
        return None
    try:
        raw = [g["id"] for g in G6.gameplay_list() if not g.get("creator") and not g.get("tagged")]
    except Exception:                          # noqa: BLE001
        raw = []
    return (f"GTA 6 VIDEO WITHOUT THE OFFICIAL FOOTAGE PACK - get it first (about 100 MB, once per PC), then place it:\n"
            f"  python -m studio.gta6 pack download\n  python -m studio.gta6 place {slug}\n  python -m studio.fetch {slug}\n"
            "Without it every GTA line searches YouTube for Rockstar's trailers: hours on a PC without an NVIDIA card, and "
            "most lines end as text cards. Only if the download cannot work: add --no-pack."
            + (f"\n(Your own gameplay counts once its moments are tagged - {len(raw)} recording(s) not tagged yet: python -m studio.gta6 "
               f"gameplay tag {raw[0]}. Another creator's pasted clip never replaces the pack.)" if raw else ""))


def _two_apply(cx):
    """the run's end (its project lock held - studio.joblock lets this process through): every shot a two-take filled becomes two
    plan shots now (studio.twotake.apply: idempotent, plan.json and sources.json read again first) and the run's sources.json in
    memory follows -> how many shots were split. Never what stops a fetch: a shot left whole is split by the render / the line
    check (studio.slice, studio.review)"""
    if not any(isinstance(v, dict) and isinstance(v.get("two"), dict) for v in list(cx.reg.values())):
        return 0
    try:
        from studio import twotake as TT
        n = TT.apply(cx.slug, say=netproxy.say) or 0
    except Exception as e:                     # noqa: BLE001 - the render / the line check split them later
        netproxy.say(f"[fetch] two-take shots not split yet ({netproxy.explain(e, 100)}) - the render / the line check split them")
        return 0
    if n:
        from studio import srcjson as SJ
        for k, v in SJ.read(cx.reg_path).items():     # (in place: Claims and the lane workers hold this dict)
            if cx.reg.get(k) != v:
                cx.reg[k] = v
    return n


def _finish(cx):
    """the last save (it must land: retried longer), the redo / cards summary, 100 %, the contact sheets"""
    from studio import progress
    cx.found.save()
    _prev_back(cx)                             # (every redo shot ended through _redo_end: nothing is left - a safety net)
    left = _stuck_sweep(cx)                    # (2026-12-01) refused clips another program still held at their shot's end: once
    if left:                                   # more (LOCK_WAIT_S each) - never a file a sources.json entry plays
        print(f"[fetch] {len(left)} refused clip file(s) are still held by another program and stay in media/ (no shot plays them): "
              f"{', '.join(os.path.basename(p) for p in left[:6])}", flush=True)
    if not _save(cx, tries=100):
        from studio import srcjson as SJ
        raise RuntimeError(f"{cx.reg_path} could not be saved (another program keeps it open) - the finished shots wait in "
                           f"{SJ.tmp_path(cx.reg_path)}: close that program and run the fetch again, it takes them back in")
    _retry_pass_end(cx)
    _gta_gaps(cx)                              # (2026-11-15) a GTA 6 video: never a text card where the pack shows the line's game
    n_two = _two_apply(cx)                     # (2026-12-01) each two-take: two plan shots now, before the sheets / the line check
    plan, reg, redo = cx.plan, cx.reg, cx.redo
    empty = [s["id"] for s in plan["shots"] if str(s["id"]) not in reg and s.get("kind") != "card"]
    if redo is not None and empty:
        print(f"[fetch] only shots {','.join(map(str, redo))} fetched; still without footage: {','.join(map(str, empty))} "
              f"(rushes place them, or `studio.fetch {cx.slug} <ids>`)")
    missing = sum(1 for v in reg.values() if v.get("kind") == "card")
    skipped = skipped_ids(cx.slug, reg, plan)
    _NOW["skipped_yt"] = sum(1 for i in skipped if (reg.get(str(i)) or {}).get("yt_skipped") != CUT_SKIP)   # (studio/brain.py's
    #   Faster rule reads it: the lanes, bot checks, a held-back HD, an old yt-dlp - never THE OPEN LIBRARY's stand-in after a search
    #   that came back empty or failed (CUT_SKIP): the switch off, that shot is 'nothing found' with its "partly", never counted)
    _NOW["yt_fmt"] = yfm = yt_fmt()                 # (C2: the run's YouTube format story -> fetch_run.json)
    why_sk = _skip_reason(reg, skipped)
    mine = sum(1 for v in reg.values() if isinstance(v, dict) and v.get("lib") and v.get("file"))   # (Smart finder: your library)
    com = sum(1 for v in reg.values() if isinstance(v, dict) and v.get("community") and v.get("file"))   # (the community library)
    progress.set(cx.slug, "footage", 100, f"{len(plan['shots']) + n_two} shots" + (f", {mine} from your library" if mine else "")
                 + (f", {com} from the community library" if com else "")
                 + (f", {missing} with nothing found" if missing else "")
                 + (f", {len(skipped)} without YouTube ({why_sk})" if skipped else ""))
    if not os.environ.get("RONA_FETCH_NO_SHEETS"):  # (the assembly line reviews from its own line-check sheets: these cost
        sheets(cx.slug)                            # 4 min at the end of test 5's 176-shot redo, with the next part waiting)
    keep = [i for i in getattr(cx, "kept_none", []) if _nothing(reg.get(str(i)))]
    if keep:
        print(f"[fetch] {len(keep)} shot(s) kept the 'nothing found' of an earlier run - not searched again with the same searches: "
              f"{','.join(map(str, keep))} (the line check's redo searches them with new words; `python -m studio.fetch "
              f"{cx.slug} --retry-missing` searches them again as they are)", flush=True)
    if getattr(cx, "inj", None):
        print(f"[fetch] {len(cx.inj)} redo shot(s) the assembly line handed over during this run: "
              f"{','.join(map(str, sorted(cx.inj)))}", flush=True)
    if getattr(cx, "kept", None):                  # (last: the console reads it right above the prompt)
        if getattr(cx, "what", "") == "--retry-skipped":
            print(f"[fetch] YouTube found nothing better for shot(s) {','.join(map(str, sorted(cx.kept)))}: each keeps the photo / "
                  f"library clip / card it had", flush=True)
        else:
            print(f"[fetch] nothing better found for shot(s) {','.join(map(str, sorted(cx.kept)))}: they keep their old clip (still "
                  f"misses - the real subject with studio.rushes, a real photo, or a name / map card)", flush=True)
    if skipped:                                    # (the very last line: what to do about the stand-ins)
        print(skipped_line(cx.slug, len(skipped), getattr(cx, "lanes_out", None), why_sk), flush=True)
    yl = yt_line(cx.slug, yfm)                     # (C2: YouTube downloads failed on this PC for a reason it can fix: ONE line)
    if yl and (skipped or yfm.get("held") or yfm.get("bursts")):
        print(yl, flush=True)


# ---------------------------------------------------------------- THE BALANCE's clip top-up (2026-12-02, the timed A/B's rhythm repair;
# studio/brain.py's module text). B2 (the balance on, no download proxy, the same 269-shot plan as arm A): 50 planned clips -> 32
# clips, 8 photos, 11 empty; the plan's longest stretch without a clip was 37 s, after the fetch 139 s (four planned clips in a row
# failed), 17 stretches over 30 s - and the run ended 49 minutes under its 129-minute footage budget (62.4 s a planned clip shot, 6.7
# s a planned photo). At the end of a balanced FIRST fetch that unused budget buys clip tries where the rhythm broke
TOPUP_S = 45.0          # a stretch with no clip longer than this gets one clip try per TOPUP_S of its length (the plan's own runs
#                         reach about 37 s)
TOPUP_LANE_WAIT = 30    # s a several-lane run waits for a free lane for its top-up's tries (none: run_lane's ride, said once)
VIDEO_EXT = (".mp4", ".mov", ".webm", ".mkv", ".m4v")   # a shot's media that is a clip
_JR = {}                # the running fetch's journal ({"jr"}: its working seconds now - _run_secs); fetch() sets it
ASSEMBLY_ENV = "RONA_FETCH_ASSEMBLY"   # (2026-12-02 review) set on EVERY fetch the assembly line starts (studio/assembly.py _ENV - its
#                         inbox only with RONA_ASSEMBLY_INJECT on): its parts are reviewed and rendered while the fetch runs - never a
#                         top-up there (a photo swapped for a clip in a part already rendered, its credit gone from sources.json)


def _clip_media(cx, e, kind=False):
    """a sources.json entry whose media is a clip - a video file on disk (kind=True: and its entry says "video")"""
    f = e.get("file") if isinstance(e, dict) else None
    return (isinstance(f, str) and os.path.splitext(f)[1].lower() in VIDEO_EXT and (not kind or e.get("kind") == "video")
            and os.path.isfile(os.path.join(cx.root, *f.split("/"))))


def _topup_words(plan, s):
    """a top-up try's clip words: the planner's own clip searches when the balance made the clip row a photo (its queries_planned -
    the shot's searches are then their footage-free form, plan_gemini._photo_queries; list mode keeps ITS queries_planned, the
    searches before it named the entry: then the shot's own), else the shot's searches"""
    qs = [q for q in (s.get("queries") or []) if isinstance(q, str) and q.strip()]
    qp = [q for q in (s.get("queries_planned") or []) if isinstance(q, str) and q.strip()]
    if qp:
        try:
            from studio import plan_gemini as PG
            if PG._photo_queries(qp) == qs:
                return qp
        except Exception:                                  # noqa: BLE001 - (cannot tell: a plan with no list - only the balance
            if not (plan or {}).get("list"):               #  sets it there)
                return qp
    return qs


REVIEW_DEALT = ("rounds.json", "split.json", "misses.json")   # (2026-12-02, the builder's review) what the footage review leaves
#                         once it has dealt a round of this video (studio/review.py split: rounds.json, split.json; merge: misses.json)


def _review_dealt(root):
    """the footage review has dealt a round of this video: review/rounds.json, split.json or misses.json exists (an assembly part's
    review/p<K>/ too) - from then on its shots are the review's (its stop rule: the redo, the 2nd look, the final report)"""
    import glob as _g
    rv = os.path.join(root, "review")
    return any(os.path.isfile(os.path.join(rv, f)) or _g.glob(os.path.join(glob_escape(rv), "p*", f)) for f in REVIEW_DEALT)


def _topup_ok(cx):
    """may THE BALANCE's clip top-up run at the end of this run: its switch on and a plan it made (_photo_only), a plain first
    fetch - never a redo, --retry-missing / --retry-skipped, a fetch the assembly line started (ASSEMBLY_ENV, with or without its
    inbox) or a run with a shot it handed over -, no shot the review marked yet ("miss"), and this plan's top-up not ended
    (plan.json "balance" "topup" "ended"). (2026-12-02, the builder's review) Never a 60-second sample (job.json options.sample:
    its balance budget is the brain's BUDGET_MIN, 60 min, for one minute of voice - minutes of clip tries on a preview), and never
    once the review has dealt a round of this video (_review_dealt): a top-up a stopped run began never carries on into shots the
    review judged - a plain fetch between its split / merge and its redo would swap their photos for clips no look has seen. A
    round of this video, whichever plan: a re-plan (plan_gemini.finish -> review.rounds_reset) removes only rounds.json, the
    earlier plan's split.json / misses.json stay - a re-planned video's fetch then tops up nothing (today's run: the safe side)"""
    try:
        if not _photo_only(cx) or getattr(cx, "redo", None) is not None or getattr(cx, "retry", False):
            return False
        m = (cx.plan.get("balance") or {}).get("mix")     # (2026-12-04) THE MIX: a fixed level is the member's share - no clip
        if isinstance(m, dict) and m.get("value") != "auto":   #  top-up over it (auto: the budget's, as before)
            return False
        if (os.environ.get(INBOX_ENV) or os.environ.get(ASSEMBLY_ENV) or getattr(cx, "inj", None)
                or str(getattr(cx, "what", "") or "") not in ("", "fetch")):
            return False
        if any(isinstance(s, dict) and s.get("miss") for s in cx.plan.get("shots") or []):
            return False
        root = getattr(cx, "root", None)
        if root:
            try:
                with open(os.path.join(root, "job.json"), encoding="utf-8-sig") as fh:
                    o = (json.load(fh) or {}).get("options") or {}
            except (OSError, ValueError):
                o = {}
            if o.get("sample") or _review_dealt(root):
                return False
        st = (cx.plan.get("balance") or {}).get("topup")
        return not (isinstance(st, dict) and st.get("ended"))
    except Exception:                                      # noqa: BLE001 - (cannot tell: no top-up - today's run)
        return False


def _topup_budget(cx):
    """THE BALANCE's footage budget for this video in minutes and its c (s a clip shot) -> (budget, c): the decision's record in
    job.json options.balance (the plan's "balance" record carries none - read there too, should one hold it); None = not recorded"""
    try:
        with open(os.path.join(cx.root, "job.json"), encoding="utf-8-sig") as fh:
            o = (json.load(fh) or {}).get("options") or {}
    except (OSError, ValueError, AttributeError):
        o = {}
    recs = [x for x in ((o.get("balance") if isinstance(o, dict) else None), (cx.plan or {}).get("balance")) if isinstance(x, dict)]
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0   # noqa: E731
    return (next((float(x["budget"]) for x in recs if num(x.get("budget"))), None),
            next((float(x["c"]) for x in recs if num(x.get("c"))), None))


def _run_secs(cx):
    """this run's working seconds now: its journal's count (the PC asleep never counts) + the moments since its last heartbeat"""
    jr = _JR.get("jr")
    if jr is not None:
        dt = time.time() - float(getattr(jr, "tick", time.time()))
        return float(getattr(jr, "active", 0.0) or 0.0) + (dt if 0 <= dt <= 4 * BEAT_S else 0.0)
    t0 = getattr(cx, "t0", None)
    return max(0.0, time.time() - float(t0)) if t0 else 0.0


def _first_secs(cx):
    """the working seconds this video's FIRST fetch has spent so far: its earlier plain runs (fetch_times.jsonl, what "fetch" - a run
    cut off too: the journal wrote its line) + this run's own (_run_secs) - what the balance's footage budget is measured against"""
    tot = 0.0
    with contextlib.suppress(OSError):
        with open(os.path.join(cx.root, TIMES_FILE), encoding="utf-8") as fh:
            for ln in fh:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if not isinstance(r, dict) or str(r.get("what") or "fetch") != "fetch":
                    continue
                a = r.get("active")
                if isinstance(a, (int, float)) and not isinstance(a, bool) and a > 0:
                    tot += float(a)
                    continue
                try:
                    s = float(r.get("ended") or 0) - float(r.get("started") or 0)
                except (TypeError, ValueError):
                    s = 0.0
                tot += s if 0 < s < 30 * 86400 else 0.0
    return tot + _run_secs(cx)


def _topup_per(c=None):
    """the seconds a top-up try is expected to take before one is measured: this run's own planned clip shots (its kinds' "video" -
    their wall seconds a shot on their lane), else the balance's c, else brain.C_SLOW"""
    with _KLOCK:
        v = dict(_KINDS.get("video") or {})
    n, s = v.get("n"), v.get("s")
    if isinstance(n, int) and n > 0 and isinstance(s, (int, float)) and s > 0:
        return float(s) / n
    if c:
        return float(c)
    from studio import brain as _B
    return float(_B.C_SLOW)


def _topup_rows(cx, tried=(), total=None):
    """THE BALANCE's clip top-up, its plan: the stretches of the video with no clip (by the shots' start times and the voice-over's
    end; a clip = the shot's media is a video file: _clip_media) longer than TOPUP_S -> (those stretches [(seconds, start, end)],
    the tries [(stretch seconds, stretch start, shot index)]), both the longest stretch first. A stretch gets one try per TOPUP_S
    of its length, on the planned PHOTO rows nearest evenly spaced points inside it (the middle one first) - never a screenshot, a
    graphic / template / card row, a shot already a clip, a row tried before (tried: also the rows plan.json holds as no planned
    photo NOW - _topup_busy), a shot the assembly line handed over, an extinct animal's line (no film of it exists), a named thing
    with no film of its own (clip_need named_no_footage - the planner's word: its photo IS the line's picture, 2026-12-02 review),
    a row with no searches, and at the image-led end never a Rule-0 line (clip_need stat / document / place / list / cta -
    studio/brain.py RULE0, as plan_gemini.balance_pass keeps them clip-free). Asked again after each round of tries (_topup): a
    stretch a missed try left - or one its clips cut down to still more than TOPUP_S - gets its next try"""
    from studio import brain as _B
    shots = [s for s in (cx.plan.get("shots") or []) if isinstance(s, dict)]
    n = len(shots)
    if not n:
        return [], []
    t = [float(s.get("start") or 0.0) for s in shots]
    end = float(total if total is not None else (shots[-1].get("end") or t[-1] + 8.0))
    img = str((cx.plan.get("balance") or {}).get("led") or "") == "image"
    tried = {str(x) for x in tried or ()}
    inj = {str(x) for x in getattr(cx, "inj", None) or ()}

    def ok(i):
        s = shots[i]
        return (s.get("kind") == "image" and not s.get("url") and not s.get("nofilm_name")
                and not (isinstance(s.get("template"), dict) and s["template"])
                and str(s.get("clip_need") or "") != "named_no_footage"
                and not (img and str(s.get("clip_need") or "") in _B.RULE0)
                and str(s.get("id")) not in tried and str(s.get("id")) not in inj and bool(_topup_words(cx.plan, s)))
    runs, cur = [], []
    for i in range(n):
        if _clip_media(cx, (cx.reg or {}).get(str(shots[i].get("id")))):
            if cur:
                runs.append(cur)
            cur = []
        else:
            cur.append(i)
    if cur:
        runs.append(cur)
    mid = lambda i: (t[i] + (t[i + 1] if i + 1 < n else end)) / 2.0   # noqa: E731
    long_, tries = [], []
    for r in runs:
        a, b = t[r[0]], (t[r[-1] + 1] if r[-1] + 1 < n else end)
        L = b - a
        if L <= TOPUP_S:
            continue
        long_.append((L, a, b))
        k = int(L // TOPUP_S)
        pts = sorted((a + (j + 1) * L / (k + 1) for j in range(k)), key=lambda p: abs(p - (a + b) / 2.0))
        elig, got = [i for i in r if ok(i)], []
        for p in pts:
            free = [i for i in elig if i not in got]
            if not free:
                break
            got.append(min(free, key=lambda i: (abs(mid(i) - p), i)))
        tries += [(L, a, i) for i in got]
    long_.sort(key=lambda x: (-x[0], x[1]))
    tries.sort(key=lambda x: (-x[0], x[1]))                # (stable: a stretch's own tries keep the middle-first order)
    return long_, tries


def _topup_apply(plan, clips=(), tried=None, start=None, end=None, how=None, order=None):
    """THE BALANCE's clip top-up into a plan (plan.json's, or the run's copy) -> False when it holds no balance record (planned
    again since: nothing of the top-up's). Each shot of clips is a clip shot again: kind "video", its clip words back
    (_topup_words), no still move ("beat"), "topup": true. Its record, plan "balance" "topup": {"plan": its tries in order as
    [shot id, stretch s, stretch start] (order: each round's added after the ones there), "tried", "got", "started", "ended",
    "how"} - what a later run reads: a run stopped in the middle carries on with the rest of that plan, a row tried is never tried
    again, an ended top-up never runs again"""
    bal = plan.get("balance") if isinstance(plan, dict) else None
    if not isinstance(bal, dict):
        return False
    ids = {str(x) for x in clips or ()}
    for s in plan.get("shots") or []:
        if isinstance(s, dict) and str(s.get("id")) in ids:
            w = _topup_words(plan, s)
            s["kind"] = "video"
            if w:
                s["queries"] = list(w)
            s.pop("beat", None)
            s["topup"] = True

    def ids_(old, new):                                    # (plan ids as the plan holds them: numbers)
        v = {str(x) for x in old or ()} | {str(x) for x in new}
        return [int(x) if x.isdigit() else x for x in sorted(v, key=lambda x: (0, int(x)) if x.isdigit() else (1, x))]
    tu = dict(bal["topup"]) if isinstance(bal.get("topup"), dict) else {}
    if order is not None:                                  # (a later round's tries after the ones there - a row once only)
        had = [list(x) for x in tu.get("plan") or [] if isinstance(x, (list, tuple))]
        ids0 = {str(x[0]) for x in had if x}
        tu["plan"] = had + [list(x) for x in order if x and str(x[0]) not in ids0]
    if tried is not None:
        tu["tried"] = ids_(tu.get("tried"), [tried])
    if ids:
        tu["got"] = ids_(tu.get("got"), ids)
    if start is not None and not tu.get("started"):
        tu["started"] = start
    if end is not None:
        tu.update(ended=end, how=how or "done")
    bal["topup"] = tu
    return True


def _topup_plan(cx, clips=(), **kw):
    """_topup_apply on plan.json - read fresh under its lock and swapped in whole, as studio.twotake writes it (a graphics merge may
    have written it meanwhile) - and then on the run's own copy -> written? (2026-12-02 review) graphics-merge writes plan.json
    without that lock (plan_agents._write_if: its bytes compared, then the rename): its bytes are compared again right before the
    swap here too - a plan written in between is read and changed again, never put back over that write"""
    from studio import srcjson as SJ
    pp = os.path.join(cx.root, "plan.json")
    try:
        with SJ._lock(pp):
            for _again in range(5):
                with open(pp, "rb") as fh:
                    raw = fh.read()
                plan = json.loads(raw.decode("utf-8-sig"))
                if not _topup_apply(plan, clips, **kw):
                    return False
                tmp = f"{pp}.{os.getpid()}.{threading.get_ident()}.tmp"
                try:
                    with open(tmp, "w", encoding="utf-8") as fh:
                        json.dump(plan, fh, indent=1, ensure_ascii=False)
                    with open(pp, "rb") as fh:
                        if fh.read() != raw:
                            continue                       # (another step wrote it meanwhile: changed again on its version)
                    _swap(tmp, pp)
                    break
                finally:
                    if os.path.lexists(tmp):
                        _rm(tmp)
            else:
                raise OSError("another step kept writing it")
    except (OSError, ValueError, TypeError, AttributeError) as e:
        netproxy.say(f"[fetch] [balance] clip top-up: plan.json could not be written ({netproxy.explain(e, 90)}) - the next run of "
                     f"this video writes it")
        return False
    _topup_apply(cx.plan, clips, **kw)
    return True


def _topup_agree(cx):
    """a run stopped between a top-up clip's two writes (sources.json first, then plan.json): a shot whose entry is a top-up clip
    while the plan still holds a photo there becomes a clip shot in plan.json now (_setup, before anything runs) - the build, the
    review and the next steps read one kind"""
    if not isinstance((cx.plan or {}).get("balance"), dict):
        return
    ids = [str(s.get("id")) for s in cx.plan.get("shots") or [] if isinstance(s, dict) and s.get("kind") == "image"
           and isinstance(cx.reg.get(str(s.get("id"))), dict) and cx.reg[str(s.get("id"))].get("topup")
           and _clip_media(cx, cx.reg[str(s.get("id"))], kind=True)]
    if ids and _topup_plan(cx, ids):
        netproxy.say(f"[fetch] [balance] clip top-up: shot(s) {', '.join(ids)} got their clip in a run that stopped before plan.json "
                     f"said so - it says clip now")


def _topup_busy(cx):
    """(2026-12-02 review) the shots plan.json holds NOW as no planned photo - a device / template a graphics merge put on one while
    the footage downloaded (the make-video skill merges the graphics pass meanwhile: the run's own copy is the plan as it started),
    another kind -> their ids: the top-up never tries them (a clip under a full-page device is budget spent on nothing); plan.json
    unreadable: none"""
    try:
        with open(os.path.join(cx.root, "plan.json"), encoding="utf-8-sig") as fh:
            shots = (json.load(fh) or {}).get("shots") or []
    except (OSError, ValueError, AttributeError):
        return set()
    return {str(s.get("id")) for s in shots if isinstance(s, dict)
            and (s.get("kind") != "image" or (isinstance(s.get("template"), dict) and s["template"]))}


def _topup_try(cx, si, rt):
    """ONE clip top-up try on a planned photo's row: its clip search - _do_shot on a copy of the row marked "_topup", with its clip
    words (_topup_words): its films, its 8 tries, every check - which never touches its sources.json entry, its photo's file or
    its plan row. A clip that passed: it replaces the photo - sources.json first (the clip's entry + "topup": {"at", "was": the
    photo's file, left on disk}), then plan.json (_topup_apply: kind "video", its clip words): the build, the review and the next
    run read one kind. Nothing: the shot stays exactly as it was (its photo / its 'nothing found') -> ("clip", entry) |
    ("none", "") | ("worse", why) | ("net", why) | ("error", why). (2026-12-02 review) A clip replaces a PHOTO only when it shows
    the line at least as well - both scored for the try's words (gate.wanted), gate.soft_worse as a soft redo weighs its photo
    against its old clip: never a photo that shows the line better given away for the rhythm ("worse": the clip's file goes, the
    photo stays); a 'nothing found' row takes any clip that passed every check"""
    from studio import gate as G
    shot = cx.plan["shots"][si]
    sid = str(shot["id"])
    tshot = {k: v for k, v in shot.items() if k not in ("beat", "topup")}
    tshot.update(kind="video", queries=list(_topup_words(cx.plan, shot)), _topup=True)
    try:
        e = _do_shot(cx, si, tshot, rt)
    except (NetDown, LaneRetired) as ex:
        return "net", str(ex)[:120]
    except Exception as ex:                                # noqa: BLE001 - one try's error never costs the shot its photo
        return ("error" if _net_ok() else "net"), netproxy.explain(ex, 100)
    if not _clip_media(cx, e, kind=True):
        return ("none", "") if _net_ok() else ("net", "the internet went down")
    old = cx.reg.get(sid) if isinstance(cx.reg.get(sid), dict) else {}
    pf = old.get("file") if old.get("kind") == "image" and isinstance(old.get("file"), str) else None
    pf = os.path.join(cx.root, *pf.split("/")) if pf else None
    if pf and os.path.isfile(pf):
        ps, cs = _gate(G.score, pf, G.wanted(tshot, _vlang(cx))), e.get("match")
        if G.soft_worse(cs, ps):
            why = f"its clip (match {cs:.3f}) shows the line no better than its photo (match {ps:.3f})"
            G.log(cx.slug, sid, str(e.get("title") or e.get("id") or "")[:90], f"a clip top-up's clip no better than the photo "
                                                                                  f"(match {cs:.3f} / photo {ps:.3f})")
            _rm(os.path.join(cx.root, *str(e["file"]).split("/")))   # (the clip's own .mp4 name: the photo's file is untouched)
            return "worse", why
    new = {**{k: v for k, v in e.items() if k != "yt_skipped"}, "topup": {"at": round(time.time()), "was": old.get("file")}}
    _put(cx, sid, new)
    _save(cx)                                              # (Windows refused it: the change stays marked - the next save writes it)
    with contextlib.suppress(Exception):
        cx.found.save()
    _topup_plan(cx, [sid])
    return "clip", new


def _topup(cx, ride=None):
    """THE BALANCE's CLIP TOP-UP (2026-12-02; studio/brain.py's module text): at the end of a balanced FIRST fetch (_topup_ok) whose
    working time (this video's plain runs: _first_secs) is under the balance's footage budget (_topup_budget), the stretches of
    the video with no clip longer than TOPUP_S - longest first - get one clip try per TOPUP_S of their length, on the planned
    photo rows nearest evenly spaced points inside them (_topup_rows); a clip replaces the photo when it shows the line at least
    as well, a try that finds none keeps it (_topup_try). Round after round (2026-12-02 review - B2's 139-s stretch: its three
    nearest rows alone left 48.7 s even if all three found a clip, a miss up to 104 s, with 39 minutes of budget unused): after
    its tries, a stretch still over TOPUP_S - a miss's, or one its clips cut down to more than that - gets its next try on a row
    not tried yet. It stops as soon as the next try would pass the budget (the top-up's own tries' working seconds once measured,
    else this run's seconds a planned clip shot, else the balance's c: _topup_per), when no stretch over TOPUP_S has a row left to
    try, when YouTube or the internet cannot be reached, or at an error. Each try is written into plan.json BEFORE it runs
    ("topup" "tried": never twice) and its end ("ended"): a run stopped in the middle carries on in the next plain run with the
    rows not tried yet and the budget left - never again once ended, nor once the review has dealt a round, nor on a 60-second
    sample (_topup_ok). A row plan.json holds as no planned photo NOW (a graphics
    merge's device since the run read the plan: _topup_busy) is never tried. Its own counts go into the run's line ("topup":
    {"n", "s", "got"}; while it runs also "left_s", the budget left - app.status check) - never into its "kinds" (the balance's c
    and p: studio/brain.py kind_secs). ride() = the lane the tries ride (a several-lane run: netproxy.run_lane - its workers gave
    theirs back), None = this thread's own -> the clips it got, None when it did not run"""
    if not _topup_ok(cx):
        return None
    bud, c_bal = _topup_budget(cx)
    if not bud:
        return None
    tag = "[fetch] [balance] clip top-up"
    st = (cx.plan.get("balance") or {}).get("topup")
    st = st if isinstance(st, dict) else {}
    over = lambda how: _topup_plan(cx, end=round(time.time()), how=how) if st.get("started") else None   # noqa: E731
    tried_all = {str(x) for x in st.get("tried") or ()}       # (over: a top-up a stopped run began ends here when nothing is left)
    skip = _topup_busy(cx)                                    # (a graphics merge's device on a planned photo since: never tried)
    long_, tries = _topup_rows(cx, tried_all | skip)
    on = bool(st.get("started") and isinstance(st.get("plan"), list))
    if on:                                                    # a run stopped in the middle: the rest of ITS plan first - the rows it
        at = {str(s.get("id")): i for i, s in enumerate(cx.plan.get("shots") or []) if isinstance(s, dict)}   # did not try yet that
        rest = [(float(x[1]), float(x[2]), at[str(x[0])]) for x in st["plan"] if isinstance(x, (list, tuple)) and len(x) == 3   # are
                and str(x[0]) in at and str(x[0]) not in tried_all and str(x[0]) not in skip     # still a planned photo with no clip;
                and cx.plan["shots"][at[str(x[0])]].get("kind") == "image"                         # none left: its next round
                and not _clip_media(cx, (cx.reg or {}).get(str(x[0])))]
        tries = rest or tries
    if not long_:
        netproxy.say(f"{tag}: no stretch over {TOPUP_S:.0f} s without a clip - nothing to top up")
        over("done")
        return None
    head = (f"{len(long_)} stretch{'es' if len(long_) != 1 else ''} over {TOPUP_S:.0f} s without a clip (the longest "
            f"{long_[0][0]:.0f} s)" + (" - carried on from a run that stopped in it" if on else ""))
    if not tries:
        netproxy.say(f"{tag}: {head} - no planned photo row left to try in them (screenshots, graphics, number / document / place "
                     f"/ list / call-to-action lines, or tried before)")
        over("done")
        return None
    sk = [k for k, v in (cx.reg or {}).items() if isinstance(v, dict) and v.get("yt_skipped")]
    if sk:                                                    # (2026-12-02 review: said as it is - --retry-skipped is no plain run)
        netproxy.say(f"{tag}: {head} - not run: YouTube was skipped for {len(sk)} shot(s) of this video (bot checks / a throttled "
                     f"IP), so its clip tries would meet the same block; --retry-skipped searches those shots again - the top-up "
                     f"itself runs only in a plain fetch of this video, before its review")
        return None
    worked, per = _first_secs(cx), max(1.0, _topup_per(c_bal))
    left = bud * 60.0 - worked
    fit = max(0, int(left // per))
    if fit <= 0:
        netproxy.say(f"{tag}: {head}, but the footage budget is used ({worked / 60:.0f} of {bud:.0f} min) - no clip tries")
        over("budget")
        return None
    n_plan = min(len(tries), fit)
    netproxy.say(f"{tag}: {head}, {left / 60:.0f} min of the footage budget left - "
                 + (f"{n_plan} clip tr{'ies' if n_plan != 1 else 'y'}" if n_plan == len(tries) else
                    f"about {n_plan} of {len(tries)} clip tries fit")
                 + f" (about {per:.0f} s each) on the planned photos nearest evenly spaced points inside them; a try that finds no "
                   f"clip keeps its photo; while budget is left, a stretch still over {TOPUP_S:.0f} s gets its next try")
    _topup_plan(cx, start=round(time.time()),                  # (its plan kept: a run stopped in it carries on with the rest)
                order=[[cx.plan["shots"][si].get("id"), round(L, 1), round(a, 1)] for L, a, si in tries])
    spent, got, how, why, t_0 = [], [], "done", "", _first_secs(cx)

    def note():                                               # (the run's journal: its own field - "left_s" for app.status check)
        _NOW["topup"] = {"n": len(spent), "s": round(max(0.0, _first_secs(cx) - t_0), 1), "got": len(got),
                         "left_s": round(max(0.0, bud * 60.0 - _first_secs(cx)))}
    note()
    k, n_all, rnd = 0, len(tries), list(tries)
    with (ride() if ride else contextlib.nullcontext()):
        rt = _Rt()
        while rnd and how == "done":
            for L, a, si in rnd:
                sid = str(cx.plan["shots"][si]["id"])
                now = _first_secs(cx)
                if now + ((sum(spent) / len(spent)) if spent else per) > bud * 60.0:
                    how = "budget"
                    break
                why = rt.yt_down() or ("YouTube is skipped on this internet now (bot checks / a throttled IP)" if rt.yt_off() else "")
                if why:
                    how = "youtube"
                    break
                if sid in _topup_busy(cx):                 # (a graphics merge put a device on it during the tries: never tried)
                    skip.add(sid)
                    netproxy.say(f"{tag}: shot {sid} holds a graphic in plan.json now - not tried")
                    continue
                k += 1
                _topup_plan(cx, tried=sid)                 # (BEFORE the try: a run stopped in it never tries this row again)
                tried_all.add(sid)
                with contextlib.suppress(Exception):
                    cx.live._set(cx.live.pct, f"{cx.live.done}/{cx.live.n} shots - the clip top-up (the balance): try {k} of "
                                              f"{n_all} so far, shot {sid}")
                was = "photo" if isinstance(cx.reg.get(sid), dict) and cx.reg[sid].get("file") else "'nothing found'"
                res, info = _topup_try(cx, si, rt)
                spent.append(max(0.0, _first_secs(cx) - now))
                if res == "clip":
                    got.append(sid)
                note()
                where = f"shot {sid} (a {L:.0f} s stretch from {int(a // 60)}:{int(a % 60):02d})"
                if res == "clip":
                    netproxy.say(f"{tag} {k}/{n_all}: {where} - a clip passed every check: '{str(info.get('title') or '')[:60]}' - "
                                 f"it replaces the {was}")
                elif res == "none":
                    netproxy.say(f"{tag} {k}/{n_all}: {where} - no clip passed its checks: it keeps its {was}")
                elif res == "worse":
                    netproxy.say(f"{tag} {k}/{n_all}: {where} - {info}: it keeps its {was}")
                else:
                    how, why = res, info
                    netproxy.say(f"{tag} {k}/{n_all}: {where} - {'the internet went down' if res == 'net' else 'an error'} "
                                 f"({info}): it keeps its {was}")
                    break
            if how != "done":
                break
            long_r, rnd = _topup_rows(cx, tried_all | skip | _topup_busy(cx))   # (2026-12-02 review: the next round - a stretch a
            if rnd:                                                             #  miss left, or one still over TOPUP_S)
                n_all += len(rnd)
                netproxy.say(f"{tag}: {len(long_r)} stretch{'es' if len(long_r) != 1 else ''} still over {TOPUP_S:.0f} s without a "
                             f"clip (the longest {long_r[0][0]:.0f} s) - {len(rnd)} more clip tr{'ies' if len(rnd) != 1 else 'y'} on "
                             f"planned photos not tried yet")
                _topup_plan(cx, order=[[cx.plan["shots"][si].get("id"), round(L, 1), round(a, 1)] for L, a, si in rnd])
    total_s = max(0.0, _first_secs(cx) - t_0)
    _NOW["topup"] = {"n": len(spent), "s": round(total_s, 1), "got": len(got)}
    if how in ("done", "budget"):
        _topup_plan(cx, end=round(time.time()), how=how)
    long2 = _topup_rows(cx)[0]
    netproxy.say(f"{tag}: {len(got)} of {len(spent)} tr{'ies' if len(spent) != 1 else 'y'} found a clip"
                 + (f" (shot{'s' if len(got) != 1 else ''} {', '.join(got)})" if got else "") + f" in {total_s / 60:.0f} min"
                 + {"done": "", "budget": " - it stopped at the footage budget"}.get(
                     how, f" - it stopped ({why or how}); a plain run of this fetch carries on with the rows not tried yet, as long "
                          f"as the review has dealt no round of this video")
                 + (f"; {len(long2)} stretch{'es' if len(long2) != 1 else ''} over {TOPUP_S:.0f} s without a clip now (the longest "
                    f"{long2[0][0]:.0f} s)" if long2 else f"; no stretch over {TOPUP_S:.0f} s without a clip now"))
    return len(got)


def _topup_run(cx, ride=None):
    """_topup at a run's end - never what stops a fetch: an error of its own is said in one line and every shot keeps what it has"""
    try:
        return _topup(cx, ride)
    except Exception as e:                                 # noqa: BLE001
        netproxy.say(f"[fetch] [balance] clip top-up: stopped ({netproxy.explain(e, 120)}) - every shot keeps what it has")
        return None


# ---------------------------------------------------------------- the assembly line's inbox: a reviewed part's redo joins the RUNNING
# fetch (2026-11-03). Before, a part's misses waited for the fetch of EVERY part to end (test 10: part 1 reviewed at +9 min, its
# redo started at +89, it rendered at +108), and a part reviewed during the redo restarted that fetch (~1 min each time). Now the
# line writes the part's redo shots into assembly/inbox.json and the running fetch (RONA_FETCH_INBOX = that file) takes them
# between two shots, in plan order - an early part's redo goes before the next parts' first pass, so the part goes on to its
# render while the rest is still sourced. While the inbox is open a fetch with nothing left waits for more (its lanes kept)
# instead of ending; the line closes it once no part is left to review. The fetch answers in <inbox>.taken.json: the requests it
# took (a request it never took = its part waits for the next redo fetch) and the ids it could not take. RONA_ASSEMBLY_INJECT=0
# (the line) = off, as before.
INBOX_ENV = "RONA_FETCH_INBOX"
INBOX_POLL = 1.0             # s between two looks at the inbox (its mtime: nothing is read while it is unchanged)
LINGER_MAX = 20 * 60         # s an open inbox with no new request keeps a fetch with nothing left waiting (the line stopped?)


def _jread(path):
    """a small JSON object file -> its dict; None = missing, mid-write or broken"""
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


class _Inbox:
    """the main thread's view of the line's inbox ({"pid", "open", "adds": [{"n", "ids"}]}); nothing here runs on a lane"""

    def __init__(self, path):
        self.path, self.ack = path, path + ".taken.json"
        self.mt, self.t_look, self.t_new, self.d = None, 0.0, time.time(), {}
        self.taken = set((_jread(self.ack) or {}).get("taken") or [])   # (a fetch that restarted: a request is never taken twice)
        self.left = {}
        self._read()

    @classmethod
    def from_env(cls):
        p = os.environ.get(INBOX_ENV)
        return cls(p) if p else None

    def _read(self):
        """the inbox again when it changed since the last look (self.d: its last whole content; gone = closed)"""
        try:
            mt = os.path.getmtime(self.path)
        except OSError:
            self.d = {}
            return
        if mt != self.mt:
            d = _jread(self.path)
            if d is not None:                           # (None: the line was writing it - the next look)
                self.mt, self.d = mt, d

    def poll(self, cx, force=False):
        """between shots: the requests not taken yet -> taken (_inject) and answered -> their shot indices, plan order ([] = none)"""
        if not force and time.time() - self.t_look < INBOX_POLL:
            return []
        self.t_look = time.time()
        self._read()
        new = [r for r in self.d.get("adds") or [] if isinstance(r, dict) and r.get("n") not in self.taken]
        out = []
        for r in new:
            got, miss = _inject(cx, [int(i) for i in r.get("ids") or [] if str(i).lstrip("-").isdigit()])
            self.taken.add(r.get("n"))
            if miss:
                self.left[str(r.get("n"))] = miss
            out += got
            self.t_new = time.time()
            netproxy.say(f"[fetch] the assembly line handed this fetch {len(got)} shot(s) to redo"
                         + (f" ({','.join(str(cx.plan['shots'][si]['id']) for si in got)})" if got else "")
                         + (f" - not taken (not in this run's plan / a card / not fetched yet): {','.join(map(str, miss))}" if miss else "")
                         + " - an early part's redo goes before the next parts")
        if new:
            self._answer()
        return sorted(set(out))

    def _answer(self):
        tmp = f"{self.ack}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"taken": sorted(self.taken, key=str), "left": self.left, "at": time.time()}, fh)
        _swap(tmp, self.ack)

    def linger(self):
        """a fetch with nothing left keeps waiting for more: the inbox open, the line that wrote it alive, a request within LINGER_MAX"""
        self._read()
        if not (self.d.get("open") and time.time() - self.t_new < LINGER_MAX):
            return False
        from studio.joblock import _alive
        try:
            return _alive(int(self.d.get("pid")))
        except (TypeError, ValueError):
            return False


def _inject(cx, ids):
    """redo shots handed over mid-run -> (their shot indices, the ids not taken). Their plan entries come back from plan.json (the
    review's new searches, the avoided video, hard / soft) at the timing this run works with; their old clips are kept safe exactly
    as at a redo's start (_redo_keep). Main thread only (sources.json's one writer)."""
    fresh = None
    for _ in range(5):                                   # (plan.json is swapped in whole by the review: a read never sees half)
        try:
            with open(os.path.join(cx.root, "plan.json"), encoding="utf-8") as fh:
                fresh = {int(s["id"]): s for s in json.load(fh)["shots"]}
            break
        except (OSError, ValueError, KeyError, TypeError):
            time.sleep(0.2)
    if fresh is None:
        return [], list(ids)
    idx = {int(s["id"]): si for si, s in enumerate(cx.plan["shots"])}
    got, miss = [], []
    for i in dict.fromkeys(ids):
        si, f = idx.get(i), fresh.get(i)
        if (si is None or f is None or f.get("kind") == "card" or i in cx.inj or str(i) not in cx.reg
                or (cx.redo is not None and i in cx.redo)):  # (one of this redo's own shots: done once, from its own list)
            miss.append(i)
            continue
        old = cx.plan["shots"][si]
        cx.plan["shots"][si] = {**f, "start": old["start"], "end": old["end"]}
        cx.inj.add(i)
        got.append(si)
    if got:
        _redo_keep(cx, [int(cx.plan["shots"][si]["id"]) for si in got])
        with cx.live.lk:
            cx.live.n += len(got)
    return got, miss


def _redo_stamp(cx, sid, entry):
    """a redo shot's end, also when nothing new came: the assembly line closes a part on it (test 6: shots with no footage again
    looked unfinished till the end)"""
    if (cx.redo is not None or int(sid) in cx.inj) and isinstance(entry, dict):
        return {**entry, "redo_at": round(time.time(), 1)}
    return entry


def _want_lanes():
    """how many download lanes this fetch may use at once: every lane (RONA_MAX_LANES caps them); RONA_FETCH_LANES=N (.env, else the
    environment) at most N - 1 = the one-lane run exactly as before (the kill switch)"""
    n = len(netproxy.lanes())
    try:
        k = int(float(netproxy._get("RONA_FETCH_LANES") or 0))
    except (ValueError, OverflowError):
        k = 0
    return min(n, k) if k >= 1 else n


# ---------------------------------------------------------------- the run's journal: a fetch that vanishes is never a mystery
# (2026-11-05: a member's 402-shot fetch "crashed twice with no error". A process ended from outside - its console / Claude
# session closed or restarted, the PC restarting, Windows out of memory - prints nothing.) Each run keeps projects/<slug>/
# fetch_run.json: when it started, a heartbeat every BEAT_S (what the bar said last, shots done, its memory and the PC's), and how it
# ended. The next run reads it first: a run that never wrote its end was stopped from outside - said in plain words, with its last
# shot, its memory, and the report of fetch_crash.log when Python itself crashed (faulthandler, the command line only).
RUN_FILE = "fetch_run.json"
TIMES_FILE = "fetch_times.jsonl"   # (2026-11-30) one line a finished run: fetch_run.json only keeps the LAST run, so after a redo of
#   2 shots a 273-shot video read "273 shots in 1 min" - studio.footage.times() adds the runs up from here
CRASH_FILE = "fetch_crash.log"
BEAT_S = 30
PACE_EVERY_S, PACE_KEEP = 120, 16   # (2026-11-27, video-time item 4) the journal keeps the last ~30 min of progress, a sample
                                    # every 2 min: app.status check paces from it - the lanes still running, not the run's average
_NOW = {}                    # the bar's last detail + counts (_Live._set), read by the journal's heartbeat
_ADAPT = {}                  # (2026-11-30) a slow first fetch MAY adapt (OFF unless RONA_ADAPT=1 - studio/footage.py adapt): {"ok": this run may,
#                              "a0" / "d0": its working seconds / finished shots when its own count started, "on": {"at", "pace",
#                              "left_min"} once the rest of its shots match the Faster way}. _setup fills it, the journal's
#                              heartbeat decides (_adapt_beat), _do_shot reads it
_CRASH_FH = []               # the open fetch_crash.log (faulthandler writes to its descriptor: kept open for the whole run)


def _mem():
    """{"mb": this process's memory (Windows: private bytes), "free_mb" / "ram_mb": the PC's free / total RAM, "commit_free_mb":
    Windows' free commit (0 = it is out of memory)} - only what this PC can tell"""
    out = {}
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            class _PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                    (n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                                                   "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                                                   "PagefileUsage", "PeakPagefileUsage")]

            class _MS(ctypes.Structure):
                _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD)] + [
                    (n, ctypes.c_ulonglong) for n in ("ullTotalPhys", "ullAvailPhys", "ullTotalPageFile", "ullAvailPageFile",
                                                      "ullTotalVirtual", "ullAvailVirtual", "ullAvailExtendedVirtual")]
            k32 = ctypes.windll.kernel32
            psapi = ctypes.WinDLL("psapi")
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
            pmc = _PMC()
            pmc.cb = ctypes.sizeof(_PMC)
            if psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
                out["mb"] = round(pmc.PagefileUsage / 2 ** 20)
            ms = _MS()
            ms.dwLength = ctypes.sizeof(_MS)
            if k32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                out.update(free_mb=round(ms.ullAvailPhys / 2 ** 20), ram_mb=round(ms.ullTotalPhys / 2 ** 20),
                           commit_free_mb=round(ms.ullAvailPageFile / 2 ** 20))
        else:
            import resource
            r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss          # the peak: bytes on a Mac, KB on Linux
            out["mb"] = round(r / 2 ** 20 if sys.platform == "darwin" else r / 1024)
            out["ram_mb"] = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 20)
    except Exception:
        pass
    return out


def _crash_lines(slug, pid):
    """the report fetch_crash.log holds for the run with this pid (Python itself crashed), or []"""
    try:
        with open(os.path.join("projects", slug, CRASH_FILE), encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError:
        return []
    head = f"--- fetch pid {pid} started"
    if head not in text:
        return []
    block = text.rsplit(head, 1)[1].split("\n--- fetch pid ", 1)[0].splitlines()[1:]
    return [l.rstrip() for l in block if l.strip()]


class _Journal:
    """projects/<slug>/fetch_run.json for one run (see above)"""

    def __init__(self, slug, redo=None, retry=False, what=None):
        self.slug, self.path = slug, os.path.join("projects", slug, RUN_FILE)
        now = round(time.time())
        self.d = {"pid": os.getpid(), "started": now, "beat": now,
                  "what": what or (("redo of shot(s) " + ",".join(map(str, redo))) if redo else ("--retry-missing" if retry else "fetch"))}
        self.peak, self.stop, self.th = 0, threading.Event(), None
        self.active, self.tick = 0.0, time.time()      # the run's WORKING seconds: a gap between two heartbeats far longer than
        #                                                 BEAT_S is the PC asleep / hibernating, never footage time
        self.lanes_key = ()                            # (the lanes out at the last heartbeat: a change starts the window again)

    def last(self):
        """the run before this one, when it vanished: a plain-English note (it is also printed); else an empty string"""
        try:
            with open(self.path, encoding="utf-8") as fh:
                old = json.load(fh)
        except (OSError, ValueError):
            return ""
        if not isinstance(old, dict) or old.get("ended") or old.get("pid") == os.getpid():
            return ""
        from studio import joblock
        if joblock._alive(old.get("pid", -1)):
            return ""
        with contextlib.suppress(Exception):           # its working time still counts in the video's footage time (TIMES_FILE)
            self._times(dict(old, ended=old.get("beat"), how="cut off - no end written"))
        hm = lambda t: time.strftime("%Y-%m-%d %H:%M", time.localtime(t)) if t else "?"
        msg = (f"[fetch] the last fetch of this video ({old.get('what', 'fetch')}, started {hm(old.get('started'))}) stopped "
               f"WITHOUT an error message: its last sign of life was at {hm(old.get('beat'))}")
        if old.get("doing"):
            msg += f" ({str(old['doing'])[:140]})"
        msg += (". Nothing printed an error because its process was ended from outside: the console window or the Claude "
                "session that ran it was closed or restarted, the PC restarted / shut down (updates), or the PC ran out of memory")
        m = old.get("mem") or {}
        if m.get("mb"):
            msg += f" (it used {m['mb']:,} MB" + (f", peak {old['peak_mb']:,} MB" if old.get("peak_mb", 0) > m["mb"] else "")
            if m.get("ram_mb"):
                msg += f"; the PC had {m.get('free_mb', 0):,} MB of its {m['ram_mb']:,} MB RAM free"
            msg += ")"
        low = (m.get("commit_free_mb") is not None and m["commit_free_mb"] < 1024) or (
            m.get("ram_mb") and m.get("free_mb") is not None and m["free_mb"] < 0.08 * m["ram_mb"])
        if low:
            msg += " - the PC was almost out of memory then: close other heavy programs (renders, browser tabs) during the fetch"
        crash = _crash_lines(self.slug, old.get("pid"))
        if crash:
            where = next((l.strip() for l in crash if l.strip().startswith("File ")), "")
            msg += f". Python itself crashed: {crash[0][:120]}" + (f" ({where[:160]})" if where else "") + \
                   f" - the full report is in projects/{self.slug}/{CRASH_FILE}"
        msg += ". Its finished shots are kept: this run goes on from them."
        print(msg, flush=True)
        return msg

    def _write(self):
        tmp = f"{self.path}.{os.getpid()}.tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(self.d, fh, ensure_ascii=False)
            for i in range(10):                        # Windows: a reader holding it open blocks the swap for a moment
                try:
                    os.replace(tmp, self.path)
                    return
                except PermissionError:
                    time.sleep(0.05)
        except OSError:
            pass
        with contextlib.suppress(OSError):
            os.remove(tmp)

    def _beat(self):
        t_ = time.time()
        gap = t_ - self.tick if 0 <= t_ - self.tick <= 4 * BEAT_S else 0.0     # (the working seconds since the last heartbeat)
        self.active += gap
        self.tick = t_
        self.d["active"] = round(self.active)
        m = _mem()
        self.peak = max(self.peak, m.get("mb") or 0)
        self.d.update(beat=round(time.time()), mem=m, peak_mb=self.peak,
                      **{k: _NOW[k] for k in ("doing", "done", "n") if k in _NOW})
        now_, has, done_ = round(time.time()), "done" in _NOW, _NOW.get("done")
        lk = tuple(sorted(str(o.get("n")) for o in (_NOW.get("lanes_out") or []) if isinstance(o, dict)))
        if _NOW.pop("repace", None):                   # an outage: the run's pace and its window start again from here
            self.d.pop("done0", None); self.d.pop("t0", None); self.d.pop("pace_log", None)
        elif lk != self.lanes_key:                     # (2026-11-27, video-time item 4) a lane stopped / came back: the window
            self.d.pop("pace_log", None)                # starts again - the run's own count stays (app.status's ESTIMATE paces
        self.lanes_key = lk                            # finished runs from done0 / t0)
        if "done0" not in self.d and has:              # where THIS run started counting (a resumed run counts the shots it skips
            self.d.update(done0=done_, t0=now_)        # at once): app.status check paces from here
        with contextlib.suppress(Exception):           # (2026-11-30) a slow first fetch: the rest matches the Faster way
            _adapt_beat(self, done_ if has else None)
        if has and isinstance(done_, (int, float)):    # the last ~30 min of progress (app.status check paces from it)
            pl = self.d.setdefault("pace_log", [])
            if not pl or now_ - pl[-1][0] >= PACE_EVERY_S:
                pl.append([now_, done_])
                del pl[:-PACE_KEEP]
        if _NOW.get("net_down"):
            self.d["net_down"] = _NOW["net_down"]          # waiting for the internet (app.status check says so, no pace)
        else:
            self.d.pop("net_down", None)
        for k in ("login_wait", "login_check", "lanes_out", "skipped_yt", "fmt_wait", "yt_fmt"):   # the lanes' logins (bug
            if _NOW.get(k) is not None:                                                             # mwdh701b), YouTube's HD
                self.d[k] = _NOW[k]                                                                 # (2026-11-23): app.status
            elif k in ("login_wait", "fmt_wait"):                                                   # check
                self.d.pop(k, None)
        waits = [k for k, on in (("net", _NOW.get("net_down")), ("yt", _NOW.get("login_wait") or _NOW.get("fmt_wait"))) if on]
        if waits and gap:                              # (2026-12-01) the working seconds this run WAITED - for the internet, for
            wd = self.d.setdefault("waited", {})       #  YouTube (a held-back HD, a proxy's login) - kept after the wait ends:
            for k in waits:                            #  studio/brain.py reads them (a blocked footage step = a lighter review)
                wd[k] = round(wd.get(k, 0) + gap)
        with _KLOCK:                                   # (2026-12-02) its shots' wall seconds by their planned kind: THE BALANCE's
            if _KINDS:                                 #  c and p (studio/brain.py kind_secs / costs)
                self.d["kinds"] = json.loads(json.dumps(_KINDS))
        if _NOW.get("photo_only"):                     # (its planned photos searched photos only - _photo_only: only such a run
            self.d["photo_only"] = True                #  measures THE BALANCE's photo cost p)
        if isinstance(_NOW.get("topup"), dict):        # (2026-12-02) THE BALANCE's clip top-up: its tries, working seconds and
            self.d["topup"] = dict(_NOW["topup"])      #  clips in a field of their own - never in "kinds" (brain.kind_secs)
        self._write()

    def start(self):
        _NOW.clear()
        with _KLOCK:
            _KINDS.clear()                             # (this run's own shots only)
        with contextlib.suppress(Exception):           # (2026-12-02 review) the download proxies it runs with - in fetch_run.json
            self.d["proxies"] = sum(1 for ln in netproxy.lanes() if ln.get("proxy"))   # too: a run cut off keeps them in the line
        self._beat()                                   #  last() writes for it (studio/brain.py same_net: c and p per internet)

        def loop():
            while not self.stop.wait(BEAT_S):
                with contextlib.suppress(Exception):   # (bookkeeping never stops a fetch)
                    self._beat()
        self.th = threading.Thread(target=loop, daemon=True, name=f"fetch-journal-{self.slug}")
        self.th.start()
        return self

    def end(self, how, rc=None):
        """how the run ended; rc (2026-11-15): the exit code `python -m studio.fetch` ends with for that end (None: not known -
        Ctrl+C) - a fetch that wrote its end but never closed is counted as that by the step waiting on it (review.FetchWatch:
        NoLane's 5 keeps the page's stale-logins message)"""
        self.stop.set()
        if self.th:
            self.th.join(timeout=5)
        with contextlib.suppress(Exception):
            self._beat()
            self.d.update(ended=round(time.time()), how=how, **({} if rc is None else {"rc": rc}))
            self._write()
        with contextlib.suppress(Exception):           # (bookkeeping never stops a fetch)
            self._times()

    def _times(self, d=None):
        """one run's line in projects/<slug>/fetch_times.jsonl: what it was, when, its working seconds, the shots it had to do, the
        download proxies it had. d: the run BEFORE this one, which was cut off (last()) - its time counts too"""
        mine = d is None
        d = self.d if mine else d
        row = {k: d[k] for k in ("what", "started", "ended", "how", "active", "n", "done", "done0", "adapted", "waited", "kinds",
                                 "photo_only", "topup", "proxies") if d.get(k) is not None}   # ("proxies": a cut-off run's, from its
        p = os.path.join("projects", self.slug, TIMES_FILE)                                  #  start - 2026-12-02 review)
        if mine:
            with contextlib.suppress(Exception):
                row["proxies"] = sum(1 for ln in netproxy.lanes() if ln.get("proxy"))
        else:                                          # (a cut-off run's line is written once, however often it is noticed)
            with contextlib.suppress(OSError), open(p, encoding="utf-8") as fh:
                if any(f'"started": {json.dumps(d.get("started"))},' in ln for ln in fh):
                    return
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _adapt_beat(jr, done):
    """the journal's heartbeat asks once a beat: is this first fetch slow on this PC? Its OWN pace decides (the working seconds a
    shot it finished itself - a resumed run's skipped shots never count) - studio/footage.py adapt. Yes = the rest of its shots
    match the Faster way (_do_shot reads _ADAPT["on"]), said once and written into the run's line (TIMES_FILE "adapted")."""
    if not _ADAPT.get("ok") or _ADAPT.get("on") or not isinstance(done, (int, float)) or isinstance(done, bool):
        return
    if _NOW.get("net_down"):                           # (waiting for the internet is no pace)
        return
    if "d0" not in _ADAPT:                             # where this run's own count starts
        _ADAPT.update(d0=done, a0=jr.active)
        return
    n = jr.d.get("n") if isinstance(jr.d.get("n"), (int, float)) else _NOW.get("n")
    if not isinstance(n, (int, float)):
        return
    from studio import footage as FP
    v = FP.adapt(done - _ADAPT["d0"], jr.active - _ADAPT["a0"], n - done)
    if not v:
        return
    _ADAPT["on"] = dict(v, at=int(done))
    jr.d["adapted"] = int(done)
    netproxy.say(f"[fetch] this run is slow on this PC ({v['pace']:.0f} s a shot - about {FP.dur(v['left_min'])} left at that pace): "
                 f"from here the search matches the Faster way by itself - at most {FP.FAST_TRIES} tries and {FP.FAST_BUDGET_S} s a "
                 f"shot, then the closest clip or a real photo. The full search every time: python -m studio.footage set match exact")


def _crash_log(slug):
    """the command line: a crash of Python itself (no Python error to print) leaves its report in projects/<slug>/fetch_crash.log,
    which the next run reads (_Journal.last). Kept under 1 MB."""
    import faulthandler
    p = os.path.join("projects", slug, CRASH_FILE)
    try:
        if os.path.exists(p) and os.path.getsize(p) > 2 ** 20:
            os.replace(p, p + ".old")
        fh = open(p, "a", encoding="utf-8")
        fh.write(f"--- fetch pid {os.getpid()} started {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        fh.flush()
        faulthandler.enable(file=fh, all_threads=True)
        _CRASH_FH.append(fh)
    except OSError:
        pass


class NoLane(RuntimeError):
    """no download lane could reach YouTube before the run's first shot (every proxy's saved login looks stale / blocked) and no
    fresh login came during the wait: the run STOPS - nothing spent on stand-ins, nothing to redo (exit 5 on the console; a page /
    Autopilot job shows the message - Resume after the refresh)"""


_AS_MAIN = __name__ == "__main__"      # a run started as python -m studio.fetch (the page, Claude, Autopilot, --detach): it keeps yt-dlp
#                                        current first (studio/ytdeps.py, 2026-11-23) - never a selftest that calls fetch() itself


def _tt(slug, step, ev, **kw):
    """(video-time item 13) what a footage run keeps no record of, for the video's time table (studio/timetable.py): the subject
    films' own time inside it and the wait for its sourcing turn - one short line each. The run's own times stay the journal's
    (fetch_run.json / fetch_times.jsonl above): the table reads them. Never what stops a fetch"""
    try:
        from studio import timetable as TT
        TT.mark(slug, step, ev, pdir=os.path.join("projects", slug), **kw)
    except Exception:                                  # noqa: BLE001
        pass


def _tt_end(slug):
    """(video-time item 13) this run ended: the PC's awake clock at its end (a gap after it that the PC slept through is told so)
    and the video's time table written again - never what stops a fetch"""
    try:
        from studio import timetable as TT
        TT.tick(slug, os.path.join("projects", slug), write=True)
    except Exception:                                  # noqa: BLE001
        pass


def fetch(slug, redo=None, retry=False, what=None):
    """what: the journal's name for the run ("--retry-skipped": app.status's carry-on line repeats the flag)"""
    from studio import joblock, teamflag
    t_call = time.time()                               # (the time table: how long it waited for its sourcing turn)
    turn = (contextlib.nullcontext() if netproxy._get("RONA_SOURCING_QUEUE") == "0"
            else joblock.sourcing_turn(slug, say=lambda m: print(m, flush=True)))   # one video sources at a time on this PC
    # (Team mode: the 2 linked PCs take turns with YouTube - studio/teamturn.py; a no-op on an unlinked PC; kept for its redo)
    with joblock.hold(slug, "footage fetch (studio.fetch)"), turn, teamflag.yt_turn(slug, "footage fetch", keep="sourcing"):
        jr = _Journal(slug, redo, retry, what)
        jr.last()                                      # the run before vanished: say so first
        jr.start()
        _tt(slug, "turn", "span", since=round(t_call, 3))   # (the time table: the wait for its turn, in one line as the run starts)
        _NOW["what"] = what or ""                      # (after start(): it clears _NOW) - the several-lane run's summary words
        _JR["jr"] = jr                                 # (THE BALANCE's clip top-up measures the run's working seconds: _run_secs)
        how, rc = "error", None                        # rc: the exit code of that end (the journal's - 2026-11-15, _Journal.end)
        with _RUNS_LOCK:
            _RUNS["n"] += 1                            # (its cookie copies are dropped when the last run of this process ends)
        try:
            if _AS_MAIN:                               # yt-dlp kept current (studio/ytdeps.py, 2026-11-23) before the run's first
                from studio import ytdeps              # YouTube call; its versions line every run
                ytdeps.hook(netproxy.say)
            if redo is None:                           # Smart finder (studio/smartlib.py): the member's own library first - before
                try:                                   # any lane starts, the shots it fills cost no search and no download (THE
                    from studio import smartlib        # OPEN LIBRARY - smartlib.open_lib, on for every member since 2026-12-07 -:
                    smartlib.fetch_round(slug)         # no lock, a row only at a strong, fresh match, the other shots go on to the
                    #                                    community round below and their search - the library after it: _lib_after;
                    #                                    a PC whose .env says RONA_SMARTLIB_OPEN=0: locked until 10 finished videos
                    #                                    in the niche; off while the release switch is off: it says so).
                    #                                    Local files only - never a YouTube request (Team mode)
                except Exception as e:                 # noqa: BLE001 - never what stops a fetch: every shot searches by itself
                    netproxy.say(f"[fetch] your library: skipped ({netproxy.explain(e, 80)}) - every shot searches as before")
                try:                                   # the community library (studio/communitylib.py): the clips other members'
                    from studio import communitylib    # reviews kept - asked here, taken on the download lanes (_do_shot:
                    communitylib.plan_round(slug)      # lane_take - only their windows / pictures downloaded, every rule of the
                except Exception as e:                 # noqa: BLE001 - library round + the picture check on the real frames).
                    #                                    On since 2026-11-26 (communitylib.UNLOCKED); never what stops a fetch
                    netproxy.say(f"[fetch] community library: skipped ({netproxy.explain(e, 80)}) - every shot searches as before")
            else:                                      # (2026-12-01) a REDO asks the community index too - for its own shots, with
                try:                                   # their searches as they are now (the review's new words); each tries its rows
                    from studio import communitylib    # on its lane after the member's own library tier (_do_shot), never a row
                    communitylib.plan_round(slug, ids=[int(x) for x in redo], redo=True)   # that shot refused before
                except Exception as e:                 # noqa: BLE001 - never what stops a fetch
                    netproxy.say(f"[fetch] community library: skipped ({netproxy.explain(e, 80)}) - every shot searches as before")
            _tt(slug, "films", "start", inner=True)    # (the time table: the films' own time - the run's record holds it inside)
            try:
                if redo is None:                       # the named subject's own films first (member report 2026-11-10)
                    subject_films(slug)
                else:                                  # (2026-12-05: a redo, --retry-skipped, named shots - only their film shots)
                    subject_films(slug, ids={int(x) for x in redo if str(x).strip().isdigit()})
            except Exception as e:                     # noqa: BLE001 - never what stops a fetch: every shot searches by itself
                netproxy.say(f"[fetch] subject films: skipped ({netproxy.explain(e, 80)}) - every shot searches by itself")
            finally:
                _tt(slug, "films", "end", write=False)
            for n in range(NET_RESTARTS + 1):          # the internet down: wait for it, then go on from the finished shots
                try:
                    out = _fetch_once(slug, redo, retry)
                    how, rc = "done", 0
                    return out
                except Exception as e:
                    if isinstance(e, NoLane) or n >= NET_RESTARTS or not (isinstance(e, NetDown) or not _net_ok()):
                        raise
                    if isinstance(e, KeyLogSetAside):  # (bug mxcc6o42: not the internet - the key-log path, set aside now)
                        print(f"[fetch] {e} - it is set aside now: the fetch goes on from the finished shots and searches that "
                              "shot again", flush=True)
                        continue
                    if redo is not None:               # (a redo's finished shots are kept, the others got their old clip back)
                        print("[fetch] the internet went down - this redo stopped: run the same command again when it is back", flush=True)
                        raise
                    if not _wait_net(slug, netproxy.explain(e, 80)):
                        raise SystemExit(f"[fetch] no internet for {NET_WAIT_MAX // 3600} h - the fetch stopped. Its finished shots are saved: "
                                         "run it again when the internet is back, it goes on from them") from e
        except KeyboardInterrupt:
            how = "stopped by hand (Ctrl+C)"
            raise
        except SystemExit as e:                        # (rc as Python ends with it: no code 0, a number itself, a message 1)
            how, rc = f"stopped: {e}"[:300], (0 if e.code is None else e.code if isinstance(e.code, int) else 1)
            raise
        except NoLane:                                 # (__main__ ends it with exit 5)
            how, rc = "stopped: no download lane could reach YouTube (the proxies' saved YouTube logins look stale)", 5
            raise
        except BaseException as e:
            how, rc = "error: " + netproxy.explain(e, 200), 1
            raise
        finally:
            try:
                with contextlib.suppress(Exception):   # the community round's line + its plan freed (an error too)
                    from studio import communitylib as _CL
                    _CL.round_done(slug)
            finally:                                   # (the unlock fix list's SMALL-1: a KeyboardInterrupt / SystemExit out of
                try:                                   #  round_done - a 2nd Ctrl+C while it drains its reports - still ends the
                    jr.end(how, rc)                    #  journal and drops the login copies)
                    _tt_end(slug)                      # (video-time item 13: the time table, written again as this run ends)
                finally:
                    _JR.pop("jr", None)
                    _copies_done()                     # the run's login copies leave the temp folder (security report 1, M-04)


def _fetch_once(slug, redo=None, retry=False):
    # several download lanes (studio.netproxy: the home internet + proxies): one worker per lane runs whole shots on its own IP
    # (_fetch_lanes); the shots' cross-shot rules go through one Claims object and sources.json has one writer.
    # One lane, or RONA_FETCH_LANES=1: ONE lane for the whole run, the shot loop single-threaded exactly as before (other lanes
    # free right now run the run's sure searches ahead: _Ahead). A lane that dies mid-run is swapped for a free one.
    if _want_lanes() > 1:
        with contextlib.ExitStack() as later:
            return _fetch_lanes(slug, redo, later, retry)
    with netproxy.run_lane(f"footage fetch ({slug})"), contextlib.ExitStack() as later:
        return _fetch(slug, redo, later, retry)


def _fetch(slug, redo=None, later=None, retry=False):
    """the one-lane run: every shot in plan order on this thread's lane (the searches maybe run ahead on other free lanes)"""
    cx = _setup(slug, redo, retry=retry)
    ln = netproxy._cur()
    h0 = netproxy.login_hash((ln or {}).get("cookies"))   # its file AS CHECKED (hashed before: a fresh one dropped during the
    #                                                       check is never taken for the dead one)
    rows = login_precheck(len(_todo(cx)), [ln] if ln and ln.get("proxy") else [])
    for r in rows:                                     # (its lane only: the other lanes here only search ahead, without cookies)
        if r["state"] == "stale":
            _LOGIN_BAD[f"lane:{r['id']}"] = r["why"]   # its calls leave the dead login out - that file only (_DEAD_H, _yt_base)
            _DEAD_H[f"lane:{r['id']}"] = h0
        elif r["state"] == "blocked" and ln and r["id"] == ln["id"]:
            _BOT["n"], _BOT["hash"] = BOT_LIMIT, h0        # no request spent on it until refreshed (the checked file's hash)
    try:
        _one_lane(cx, later)
    except BaseException:
        _stopped(cx)                       # a redo stopped half-way: its shots not done get their old file back now
        raise


def _one_lane(cx, later):
    plan, reg, live = cx.plan, cx.reg, cx.live
    prev = None                                # prev = (counted, worked on) of the shot before: skipped shots write nothing
    # the bar = the shots done: those this run finds done (a resume: footage there, a 'nothing found' kept; the cards) from its
    # start, as the lanes' run does - it fell back to 0/14 (the page's overall bar from 40 % to 15 %) when a fetch went on after
    # an outage (real 2-project test, 2026-11-22) - then one more for each shot this run finishes
    k_done = sum(1 for s in plan["shots"] if cx.counted(s) and _skip(cx, s))
    if k_done:
        live.shot_done(min(k_done, live.n))
    ahead = None
    if len(netproxy.lanes()) > 1:          # several download lanes: the searches this run is SURE to make run ahead on the free ones
        keys = []
        for si in _order(cx):
            shot = plan["shots"][si]
            if (shot["kind"] != "video" or not shot.get("queries") or _skip(cx, shot)
                    or (cx.photo_every and cx.subj_word and si % cx.photo_every == 1 and cx.subj_word in shot["queries"][0].lower()
                        and (cx.com or shot.get("miss") != "hard" or getattr(cx, "redo", None) is None))):
                continue                   # (the same tests as the loop below: a card, done already, a photo or a picture tried first
                #                            - batch 14: a hard miss's redo searches before its photo)
            q = shot["queries"][0]
            keys.append((si, (q, cx.ccq(q))))
        ahead = _Ahead.start(keys, f"footage search ({cx.slug})", cx.found)
        if ahead and later is not None:
            later.callback(ahead.stop)     # an error mid-run gives the lanes back too
    rt = _Rt(ahead)
    inbox, extra = _Inbox.from_env(), []      # the assembly line's redo shots handed over mid-run: before the next shot (plan order)

    def one(si, shot):                     # (a GTA 6 line it found nothing for: its official moment first - _gta_gap_one, 2026-11-15)
        e_ = _redo_stamp(cx, shot["id"], _gta_gap_one(cx, shot, _shot(cx, si, shot, rt)))
        _put(cx, str(shot["id"]), e_)
        _save(cx)                          # (Windows: the page's poll had it open - the next shot's save tries again)
        cx.found.save()                    # searches.json: a resumed run / a redo reuses this run's searches

    def handed(force=False):               # the inbox's shots, as long as more come (each counts on the bar: cx.inj)
        nonlocal k_done
        while inbox:
            extra[:] = sorted(set(extra + inbox.poll(cx, force)))
            force = False
            if not extra:
                return
            si = extra.pop(0)
            one(si, plan["shots"][si])
            k_done += 1
            live.shot_done(min(k_done, live.n))
    for si in _order(cx):                  # plan order; 'nothing found' shots searched again: last
        shot = plan["shots"][si]
        if prev is not None and prev[0] and prev[1]:   # (a skipped shot is in the count from the start)
            k_done += 1
            live.shot_done(min(k_done, live.n))
        handed()
        prev = (cx.counted(shot), False)
        if _skip(cx, shot) or int(shot["id"]) in cx.inj:   # (a handed-over shot runs once, from the inbox)
            continue
        prev = (prev[0], True)
        one(si, shot)
    if prev is not None and prev[0] and prev[1]:
        k_done += 1
        prev = None
    while inbox:                           # nothing left: wait while the line may still hand over a part's redo
        handed()
        if not inbox.linger():
            handed(force=True)             # (the requests written with the close)
            break
        time.sleep(INBOX_POLL)
    if ahead:
        ahead.stop()
        if ahead.workers:
            print(ahead.summary())
    _topup_run(cx)                             # (2026-12-02) THE BALANCE's clip top-up, on this run's own lane (_topup)
    _finish(cx)


# ---------------------------------------------------------------- several lanes: one worker per lane, whole shots on its own IP
_WAIT = object()             # _Lanes.pop: no shot now - the line's inbox may still hand over a part's redo (the worker waits)


class _Lanes:
    """one video's shots on all its download lanes at once. Each worker rides its lane (netproxy._riding, swap=False: a dead lane
    stops its worker and hands the shot back - a worker never lands on a lane the run stopped) and runs whole shots, taken in plan order from one queue; the main thread is the only writer of sources.json (finished shots
    come back through a queue), counts the bar and every JOIN_S adds lanes that came free. A lane that stops (bot checks, its proxy
    down / throttled) hands its shot back (at most HANDBACK_MAX times a shot); a lane another video waits for is given to it after
    its current shot (one lane always stays). No lane left: one fallback worker finishes the queue without YouTube (photos,
    library clips, cards). A shot's first error sends it back once; a second one stops the run (raised, every lane given back)."""

    def __init__(self, cx, what, want):
        import collections, queue
        self.cx, self.what, self.want = cx, what, want
        self.lk, self.halt, self.out = threading.Lock(), threading.Event(), queue.Queue()
        self.q = collections.deque([si, 0, 0, ""] for si in _todo(cx))   # [shot index, handed back, errors, lane id it left]
        self.total = len(self.q)
        # the bar's count before any worker starts (one that started would already have popped its shot): counted shots not to do
        self.k0 = sum(1 for s in cx.plan["shots"] if cx.counted(s)) - sum(1 for it in self.q if cx.counted(cx.plan["shots"][it[0]]))
        self.rejoin = False                                  # a lane stopped: try the free ones at once, not after JOIN_S
        self.alive, self.threads, self.fb, self.keep = 0, [], None, None
        self.botout, self.did = {}, {}                       # lanes stopped by bot checks: lane id -> the hash of its OWN login
        #                                                      file at the stop (None: no own login - never taken again this run;
        #                                                      a hash: it joins again once that file changed and its check passes)
        self.tried, self.back = {}, set()                    # lane id -> new login files checked (each once); lanes back this run
        self.lanes_out, self.waiting, self.waited = [], None, False   # [{n, line, why, at}] (fetch_run.json); the wait for a
        #                                                      fresh login (one that ran out is not started again this run)
        self.inbox = _Inbox.from_env()                       # the assembly line's redo shots, handed over mid-run (_Inbox)
        self.lingering = bool(self.inbox and self.inbox.linger())   # ...while it may hand over more, an idle worker waits

    def pick(self, l):
        """a lane this run may take: never one stopped by bot checks - unless its own YouTube login FILE changed since (a fresh
        login dropped on its box: checked once under its lock in join(), never the home account)"""
        lid = l["id"]
        if lid not in self.botout:
            return True
        h0 = self.botout[lid]
        ck = l.get("cookies") or ""
        if h0 is None or not ck:
            return False
        h = netproxy.login_hash(ck)
        return bool(h) and h != h0 and h not in self.tried.get(lid, set()) and not netproxy._is_home(ck)

    def precheck(self, first):
        """before the workers start: a long run checks each own-login lane's login (login_precheck) - stale: its calls leave the dead
        login out; blocked: the lane starts OUT (no request spent on it) and joins once a fresh login lands on its box"""
        ls = netproxy.lanes()
        hs = {l["id"]: netproxy.login_hash(l["cookies"]) for l in ls if l.get("cookies")}   # each file AS CHECKED (hashed before:
        #                                                  a fresh one dropped during the check is never taken for the dead one)
        rows = login_precheck(self.total, ls)
        for r in rows:
            if r["state"] == "stale":
                _LOGIN_BAD[f"lane:{r['id']}"] = r["why"]
                _DEAD_H[f"lane:{r['id']}"] = hs.get(r["id"], "")   # that file only: a fresh one dropped on its box while the
                #                                                    run goes on is used at once (_yt_base)
            elif r["state"] == "blocked":                  # the CHECKED file's hash too: a fresh one dropped during the check
                self.botout[r["id"]] = hs.get(r["id"]) or None   # still differs, so pick() takes the lane back through its check
                self._out(r["n"], "blocked")
        return [l for l in first if l["id"] not in self.botout]

    def _out(self, n, why, drop=False):
        """lane n stopped (why: stale | blocked | bot | down | slow) - or, drop=True, it is back: the journal's lanes_out. Two
        workers stop at the same moment: under the run's lock (an unlocked read-modify-write lost one of them)"""
        line = netproxy.line_of(n)
        with self.lk:
            keep = [o for o in self.lanes_out if o["n"] != n]
            self.lanes_out[:] = keep + ([] if drop else [{"n": n, "line": line, "why": why, "at": round(time.time())}])
            _NOW["lanes_out"] = list(self.lanes_out)

    def _rejoin(self, l):
        """a stopped lane with a NEW login file, taken (its lock held): ONE YouTube call with it (that lane only) - ok / unknown =
        back in this run (its bot count, its dead-login mark and its videos' bot-check marks reset), else it stays out"""
        lid, ck = l["id"], l.get("cookies") or ""
        h = netproxy.login_hash(ck)
        self.tried.setdefault(lid, set()).add(h)
        rows = netproxy.login_check([l], call=True, fresh=0, lock_wait=REJOIN_LOCK_WAIT_S)
        if rows and rows[0].get("busy"):                   # never asked (the PC's YouTube queue / this lane busy): it stays out and
            self.tried[lid].discard(h)                     # the SAME fresh login is checked at the next join tick - never back
            return False                                   # unchecked (the stricter side); a short wait: the main loop saves / counts
        st, why = (rows[0]["state"], rows[0]["why"]) if rows else ("unknown", "")
        box = netproxy.line_of(l["n"]) or l["n"]
        if st not in ("ok", "unknown"):
            netproxy.say(f"[fetch] lane {l['n']} (Proxy {box}): its new YouTube login does not work either ({why}) - it stays out; "
                         f"refresh it once more: {netproxy.safe_export(l['n'])}")
            return False
        self.botout.pop(lid, None)
        with _STATE_LOCK:
            _BOT_N[lid] = 0
            for k in [k for k, v in _LOOK.items() if k[1] == l["proxy"] and v == "bot"]:
                _LOOK.pop(k, None)                         # (videos bot-checked before: looked up again with the new login)
            _LOGIN_BAD.pop(f"lane:{lid}", None); _DEAD_H.pop(f"lane:{lid}", None)
        _REFRESHED[lid] = h
        self.back.add(lid)
        self._out(l["n"], "", drop=True)
        return True

    def add(self, sis):
        """redo shots handed over mid-run (the inbox) -> the queue in plan order: an early part's redo before the next first pass"""
        with self.lk:
            for si in sis:
                pos = next((k for k, x in enumerate(self.q) if x[0] > si), len(self.q))
                self.q.insert(pos, [si, 0, 0, ""])
            self.total += len(sis)

    def start(self, lanes):
        for l in lanes:
            with self.lk:
                self.alive += 1
            t = threading.Thread(target=self.work, args=(l,), daemon=True, name=f"fetch-lane-{l['n']}")
            self.threads.append(t)
            t.start()

    def pop(self, lid):
        """the next shot, in plan order - one this lane failed on goes to another lane when there is one (_WAIT: none now, but
        the line may still hand over a part's redo - the worker waits with its lane)"""
        with self.lk:
            if self.halt.is_set():
                return None
            if not self.q:
                return _WAIT if self.lingering else None
            it = next((x for x in self.q if x[3] != lid), None) or self.q[0]
            self.q.remove(it)
            return it

    def drop(self, sid):
        """a shot that stops half-way: its windows are free again, its weak clip goes"""
        self.cx.claims.release_owner(sid)
        _rm(os.path.join(self.cx.media, f"shot_{sid}.alt.mp4"))   # (held: retried; still held - the run's end tries again)

    def failed(self, it, sid, e, lid):
        """a shot's error: the first time it goes back to the queue (another lane), the second time the run stops -> True.
        The internet down (NetDown): the run stops at once - every lane is offline; fetch() waits for it and goes on. A shot that
        ran while the key-log path could not be opened (KeyLogSetAside, bug mxcc6o42 - set aside now): back to the front of the
        queue with no try spent and no stop - a lane, or the fallback once no lane is left, searches it again at once (a stop
        made fetch() start the whole run again: its lanes' logins waited for anew, the fallback's shots on no lane - NoLane)"""
        if isinstance(e, KeyLogSetAside):
            netproxy.say(f"[fetch] {e} - it is set aside now: that shot is searched again at once")
            with self.lk:
                self.q.appendleft(it)
            return False
        it[2] += 1
        if it[2] >= 2 or isinstance(e, NetDown):
            self.halt.set()
            self.out.put(("error", e))
            return True
        netproxy.say(f"[fetch] shot {sid}: error {netproxy.explain(e, 100)} - tried again on another lane")
        it[3] = lid
        with self.lk:
            self.q.appendleft(it)
        return False

    def give_back(self):
        """another video waits for a download lane: this extra lane goes to it after its shot (never our first lane - the home
        login's, when home is a lane - nor our last one; the joiner adds none while one waits)"""
        with self.lk:
            if not self.q or self.alive <= 1 or getattr(_W, "key", None) == self.keep:
                return False
        if not netproxy.others_waiting():
            return False
        with self.lk:
            if self.alive <= 1:
                return False
            self.alive -= 1                                    # counted out now: the next worker's test sees it
            return True

    def bot_out(self):
        """this worker's lane stopped: kept out of the run when it is at its bot-check limit (read on the lane it is on NOW) - with
        its own login file's hash: a fresh login brings it back (pick)"""
        cur = _lid()
        with _STATE_LOCK:
            nb = _BOT_N.get(cur, 0)
        if cur and nb >= _bot_limit():
            ln = netproxy._cur() or {}
            ck = ln.get("cookies") or ""
            # its login marked dead (its calls ran WITHOUT it): the stop keeps THAT file's hash - a fresh login dropped on its
            # box meanwhile (as the stale line asks) still differs, so pick() takes the lane back with it (its check under its
            # lock, _rejoin); the fresh file's hash here kept the lane out for the rest of the run
            self.botout[cur] = (_DEAD_H.get(f"lane:{cur}") or netproxy.login_hash(ck)) if ck and ln.get("proxy") else None
            self._out(ln.get("n"), "stale" if self.botout[cur] else "bot")

    def work(self, lane):
        cx, n, stop, counted_out = self.cx, lane["n"], "", False
        _W.lane, _W.key = True, lane["n"]
        try:
            with netproxy._riding(lane, self.what, swap=False):
                while not self.halt.is_set():
                    lid, n = _lid(), _lane_n()
                    it = self.pop(lid)
                    if it is None:
                        break
                    if it is _WAIT:
                        time.sleep(0.3)
                        continue
                    si = it[0]
                    shot = cx.plan["shots"][si]
                    sid = str(shot["id"])
                    rt = _Rt(lanes=True, handed=it[1])
                    try:
                        entry = _shot(cx, si, shot, rt)
                    except LaneRetired as e:
                        self.drop(sid)
                        if not _net_ok():                         # the internet is down, not this lane: the run waits for it
                            self.failed(it, sid, NetDown(str(e)), lid)
                            break
                        self.bot_out()
                        it[1] += 1; it[3] = _lid()
                        with self.lk:
                            self.q.appendleft(it)
                        stop = f"{e} - shot {sid} goes to another lane"
                        break
                    except Exception as e:
                        self.drop(sid)
                        if self.failed(it, sid, e, lid):
                            break
                        continue
                    finally:
                        cx.live.idle()
                    self.out.put(("done", si, sid, entry, _lane_n()))   # (lane n: its line at the end)
                    if rt.retired:
                        self.bot_out()
                        stop = rt.retired
                        break
                    if self.give_back():
                        counted_out = True
                        stop = "another video is waiting for a download lane - it goes to it"
                        break
        except Exception as e:                                  # never a silent dead worker
            stop = netproxy.explain(e, 120)
        finally:
            if stop:
                netproxy.say(f"[fetch] lane {n} stopped: {stop}")
                self.rejoin = not counted_out
                if not counted_out and not any(o["n"] == n for o in self.lanes_out):
                    self._out(n, "slow" if re.search(r"too slow|throttl", stop, re.I) else "down")
            if not counted_out:
                with self.lk:
                    self.alive -= 1

    def fall(self):
        """no download lane left: the shots still queued get photos, library clips or cards (YouTube skipped), as on one lane"""
        cx = self.cx
        _W.lane = False
        while not self.halt.is_set():
            with self.lk:
                it = self.q.popleft() if self.q else None
            if it is None:
                return
            si = it[0]
            shot = cx.plan["shots"][si]
            sid = str(shot["id"])
            try:
                entry = _shot(cx, si, shot, _Rt(off=True))
            except Exception as e:
                self.drop(sid)
                if self.failed(it, sid, e, ""):
                    return
                continue
            self.out.put(("done", si, sid, entry, 0))

    def drain(self):
        """finished shots still in the queue -> sources.json in memory (the caller saves)"""
        import queue
        while True:
            try:
                msg = self.out.get_nowait()
            except queue.Empty:
                return
            if msg[0] == "done":
                _put(self.cx, msg[2], msg[3])

    def stop_all(self, wait=3.0):
        """the run stops on an error / Ctrl+C raised in the main loop: no worker takes another shot, the finished ones are saved
        -> True when no worker (nor the fallback) is alive any more. Only then may a redo's copies go back: a live worker - or an
        ffmpeg it started - may still write media/shot_<id>.* (a put-back clip was overwritten that way and its copy deleted). Never
        an endless wait: a worker mid-shot can take minutes, and a 2nd Ctrl+C only stops the waiting."""
        self.halt.set()
        ts = self.threads + ([self.fb] if self.fb else [])
        end = time.time() + wait
        with contextlib.suppress(BaseException):
            for t in ts:
                while t.is_alive() and time.time() < end:
                    t.join(0.2)
        with contextlib.suppress(BaseException):
            self.drain()
            _save(self.cx, tries=50)
            self.cx.found.save()
        return not any(t.is_alive() for t in ts)

    def join(self, later):
        """lanes that came free and work (never one stopped by bot checks here - unless a fresh login came: _rejoin) -> started"""
        n = self.want - self.alive
        got = netproxy.take_live(self.what, n, pick=self.pick) if n > 0 else []
        ok_ = []
        for l in got:
            if l["id"] in self.botout and not self._rejoin(l):
                netproxy.release(l)
                continue
            later.callback(netproxy.release, l)
            ok_.append(l)
        self.start(ok_)
        return ok_

    def _joined(self, l):
        if l["id"] in self.back:
            self.back.discard(l["id"])
            return f"[fetch] lane {l['n']} (Proxy {netproxy.line_of(l['n']) or l['n']}) joins again: its YouTube login was refreshed"
        return f"[fetch] lane {l['n']} ({l['label']}) joins: it works again / came free"

    def _fixable(self):
        """the stopped lanes a fresh YouTube login would bring back (their own login stopped them)"""
        return [lid for lid, h in self.botout.items() if h is not None]

    def _wait_words(self):
        ns = sorted({netproxy.line_of(l["n"]) or l["n"] for l in netproxy.lanes() if l["id"] in self._fixable()})
        ns = [str(x) for x in ns]
        return "Proxy " + (ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " or " + ns[-1]) if ns else "a proxy"

    def _wait_start(self, done):
        """no lane left, but a fresh login would bring one back: WAIT (bounded) instead of the stand-ins - said once, on the bar
        and in the journal (app.status check: WAITING FOR A FRESH PROXY LOGIN)"""
        now = time.time()
        who, mins = self._wait_words(), int(round(_login_wait_s() / 60))
        st = [o for o in self.lanes_out if o.get("why") in ("stale", "blocked")]
        ns = [str(o["n"]) for o in st] or ["?"]
        lw = ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " and " + ns[-1]
        self.waiting = {"since": now, "lanes": who, "until": now + _login_wait_s()}
        _NOW["login_wait"] = {"since": time.strftime("%H:%M", time.localtime(now)), "lanes": who,
                              "until": time.strftime("%H:%M", time.localtime(now + _login_wait_s()))}
        netproxy.say(f"[fetch] no download lane can reach YouTube: lane{'s' if len(ns) > 1 else ''} {lw} stopped at a robot check - "
                     f"{'its saved YouTube login looks' if len(ns) == 1 else 'their saved YouTube logins look'} stale. Waiting up to "
                     f"{mins} min for a fresh login (drop it on that proxy's box under Download proxies - the run takes it at once); "
                     f"after that the other shots use photos, library clips or cards and `python -m studio.fetch {self.cx.slug} "
                     f"--retry-skipped` fetches them again later.")
        self.cx.live._set(self.cx.live.pct, f"{done}/{self.cx.live.n} shots - waiting for a fresh YouTube login on {who} (since "
                          f"{_NOW['login_wait']['since']})", quiet=False)

    def _wait_end(self, how):
        if self.waiting is not None:
            netproxy.say(f"[fetch] {how}")
        self.waiting = None
        _NOW.pop("login_wait", None)

    def run(self, first, later):
        import queue
        cx = self.cx
        self.keep = first[0]["n"] if first else None           # the lane that goes on to the end when another video waits
        k = self.k0
        cx.live.shot_done(k, loud=k > 0)                       # a resume: the bar starts at the shots already done
        self.start(first)
        got = self.join(later)
        ls = first + got
        if ls:                                                 # (none: every lane's own login looked stale at the start - the wait says so)
            netproxy.say(f"[fetch] {len(ls)} lane{'s' if len(ls) > 1 else ''}: " + ", ".join(f"lane {l['n']} ({l['label']})" for l in ls)
                         + " - each downloads whole shots on its own IP; your YouTube login (cookies.txt) only goes through "
                         + ("your own internet" if _LM["login"] else "your own internet, which is not a lane here: none of them uses it")
                         + ("" if len(ls) >= self.want else f"; {self.want - len(ls)} more join when they come free"))
        done = 0
        t_join, said_fb, err = time.time(), False, None
        while True:
            if self.inbox:                                     # the line hands over a part's redo: queued in plan order
                new = self.inbox.poll(cx)
                if new:
                    self.add(new)
                lg = self.inbox.linger()
                if not lg:                                     # closed: the requests written with the close are queued
                    new = self.inbox.poll(cx, force=True)      # BEFORE an idle worker may stop (it would leave its lane)
                    if new:
                        self.add(new)
                self.lingering = lg
            if done >= self.total and not self.lingering:
                break
            try:
                msg = self.out.get(timeout=0.5)
            except queue.Empty:
                msg = None
            if msg and msg[0] == "error":
                err = msg[1]
                break
            if msg:
                _, si, sid, entry, n = msg                     # (a GTA 6 line nothing was found for: its official moment
                entry = _gta_gap_one(cx, cx.plan["shots"][si], entry)   # first, before its save - 2026-11-15 review)
                entry = _redo_stamp(cx, sid, entry)            # (a redo shot's end, also when nothing new came)
                _put(cx, sid, entry)
                _save(cx)                                      # (Windows: the page's poll had it open - the next save tries again)
                cx.found.save()                                # searches.json (the main thread: its only writer too)
                done += 1
                self.did[n] = self.did.get(n, 0) + 1
                if cx.counted(cx.plan["shots"][si]):
                    k += 1
                    cx.live.shot_done(min(k, cx.live.n))
            with self.lk:                                      # (the inbox and the end: at the top of the next turn)
                queued, alive = len(self.q), self.alive
            fb = self.fb is not None and self.fb.is_alive()
            if queued and not alive and not fb:
                if self.waiting is None or time.time() - t_join >= JOIN_S:   # (waiting: join() once a JOIN_S - only the login
                    t_join = time.time()                                    # files' hashes, no YouTube request until one changed)
                    if self.waiting is not None:
                        with contextlib.suppress(Exception):               # (a long wait never makes this fetch's project lock
                            from studio import joblock                     # look stale - RONA_LOGIN_WAIT_MIN can be hours)
                            joblock._refresh_hold(cx.slug)
                    got = self.join(later)
                    if got:
                        for l in got:
                            netproxy.say(self._joined(l))
                        self._wait_end("a fresh YouTube login came - the run goes on")
                        continue
                if self._fixable() and _login_wait_s() > 0 and not self.waited:
                    if self.waiting is None:
                        self._wait_start(k)
                    if time.time() < self.waiting["until"]:
                        continue
                    if not any(k_ for n_, k_ in self.did.items() if n_):   # not one shot on a lane yet: stop, no stand-ins
                        self._wait_end("no fresh login came in time - the run stops")
                        raise NoLane(f"[fetch] no download lane could reach YouTube: the proxies' saved YouTube logins look stale "
                                     f"({self._wait_words()}) and no fresh one came in {int(round(_login_wait_s() / 60))} min - the "
                                     f"run stopped before its first shot (nothing to redo). Refresh them (each proxy's box under "
                                     f"Download proxies says how; Test all should say \"works\"), then run the fetch again: "
                                     f"python -m studio.fetch {cx.slug} --detach")
                    self.waited = True
                    self._wait_end(f"no fresh login came in {int(round(_login_wait_s() / 60))} min - the other shots use photos, "
                                   f"library clips or cards now")
                if not said_fb:
                    netproxy.say("[fetch] no download lane is left for YouTube in this run - the other shots use photos, library "
                                 "clips or cards (`python -m studio.fetch <slug> <shot ids>` later for real clips)")
                    said_fb = True
                self.fb = threading.Thread(target=self.fall, daemon=True, name="fetch-fallback")
                self.fb.start()
            elif queued and alive < self.want and (self.rejoin or time.time() - t_join >= JOIN_S):
                t_join, self.rejoin = time.time(), False
                if not netproxy.others_waiting():
                    for l in self.join(later):
                        netproxy.say(self._joined(l))
            elif not queued and not alive and not fb and self.out.empty() and done < self.total:
                err = RuntimeError(f"footage fetch: {self.total - done} shot(s) were lost by a stopped lane worker")
                break
        self.halt.set()
        for t in self.threads + ([self.fb] if self.fb else []):
            t.join()
        self.drain()                                           # shots finished while the run stopped: saved for the resume
        if err is not None:
            _save(cx, tries=50)
            cx.found.save()
            raise err
        netproxy.say("[fetch] lanes: " + ", ".join(f"lane {n} did {k_} shot{'s' if k_ != 1 else ''}" if n else
                                                   f"{k_} without a lane (photos / library clips / cards)"
                                                   for n, k_ in sorted(self.did.items(), key=lambda x: (x[0] == 0, x[0]))))


def _state_words(r):
    st, why = r["state"], r.get("why") or ""
    if st == "ok":
        return "its YouTube login works"
    if st == "stale":
        return (f"LOGIN STALE - {why}" + (f" (added {netproxy.ago(r['added'])} ago)" if r.get("added") else "") +
                ". Its downloads go on without it for now.")
    if st == "blocked":
        return (f"LOGIN STALE - {why}: kept out of this run until a fresh login lands on Proxy {r.get('line') or r['n']}'s box (it "
                f"joins by itself).")
    if st == "home":
        return "its login is your home cookies.txt (the same Google account) - expect bot checks; give it a different spare account"
    return f"its login could not be checked ({why}) - it runs as usual"


def login_precheck(n_todo, ls=None, out=None):
    """before a fetch with at least LOGIN_CHECK_SHOTS shots to do: each lane in use with its OWN YouTube login gets ONE YouTube call
    (netproxy.login_check - a verdict younger than 20 min for the same file is used again: the console's check before --detach
    serves the run it starts) -> the rows, said in plain words; also kept for the journal (app.status check). [] = not checked."""
    ls = netproxy.lanes() if ls is None else [l for l in ls if l]
    if n_todo < LOGIN_CHECK_SHOTS or not any(l.get("proxy") and l.get("cookies") for l in ls):
        return []
    try:
        rows = netproxy.login_check(ls)
    except Exception as e:                                 # noqa: BLE001 - a check never stops a fetch
        netproxy.say(f"[lanes] login check skipped ({netproxy.explain(e, 80)})")
        return []
    if not rows:
        return []
    say = out or netproxy.say
    said = all(r.get("fresh") for r in rows)
    say(f"[lanes] login check before this {n_todo}-shot fetch (" + ("checked minutes ago - no new YouTube call" if said else
        "one YouTube call per proxy with its own login") + "):")
    for r in rows:
        say(f"[lanes]   lane {r['n']} (Proxy {r.get('line') or r['n']}): {_state_words(r)}")
    bad = [r for r in rows if r["state"] in ("stale", "blocked")]
    if bad:
        say(f"[lanes]   refresh a stale login: {netproxy.safe_export(bad[0]['n'])}")
    _NOW["login_check"] = [{"n": r["n"], "line": r.get("line"), "state": r["state"], "at": r.get("at")} for r in rows]
    return rows


def _todo_light(slug, redo=None, retry=False):
    """how many shots a fetch of this video would do (the console's check before --detach: no _setup, no picture model)"""
    cx = _Ctx()
    cx.slug, cx.redo, cx.retry, cx.inj = slug, redo, bool(retry), set()
    cx.root = os.path.join("projects", slug)
    cx.retry_pass = _retry_pass(cx.root) if cx.retry else None
    try:
        cx.plan = json.load(open(os.path.join(cx.root, "plan.json"), encoding="utf-8"))
        cx.reg = json.load(open(os.path.join(cx.root, "sources.json"), encoding="utf-8")) if os.path.exists(
            os.path.join(cx.root, "sources.json")) else {}
    except (OSError, ValueError):
        return 0
    return len(_todo(cx))


def _lm_off():
    """several lanes are over: one-lane rules again, the per-lane counts and cookie copies gone (cookiecopy, _copies_done)"""
    _LM.update(on=False, login="")
    with _STATE_LOCK:
        _BOT_N.clear(); _SEARCH_T.clear()
    _REFRESHED.clear()
    _copies_done(ended=False)


def _fetch_lanes(slug, redo=None, later=None, retry=False):
    """several download lanes: the first lane is waited for like the one-lane run, the others are taken when free and working
    (take_live: one handshake each); then _Lanes runs the shots. The home login rides only the home lane (_LM, _login_here)."""
    own = later is None
    later = contextlib.ExitStack() if own else later
    try:
        what = f"footage fetch ({slug})"
        first = [l for l in netproxy.take(1, what) if l["locked"]]
        for l in first:
            later.callback(netproxy.release, l)
        if not first:                                          # (no lane to lock: one lane exactly as before)
            with netproxy.run_lane(what):
                return _fetch(slug, redo, later, retry)
        _LM.update(on=True, login=next((l["id"] for l in netproxy.lanes() if l["id"] == "direct" and l["locked"]), ""))
        later.callback(_lm_off)
        cx = _setup(slug, redo, pad=EXTRA, retry=retry)
        cx.what = _NOW.get("what") or ""
        L = _Lanes(cx, what, _want_lanes())
        cx.lanes_out = L.lanes_out
        keep = L.precheck(first)                              # a long run: each proxy's own login checked first (one call each)
        for l in first:
            if l not in keep:                                 # (its login looks stale: it starts out, no request spent on it)
                netproxy.release(l)
        first = keep
        try:
            L.run(first, later)
        except BaseException:
            if L.stop_all():                                   # every worker gone: a redo stopped half-way gets its old clips back now
                _stopped(cx)
            elif getattr(cx, "prev", None):
                netproxy.say("[fetch] a lane is still finishing its shot - the redo's old clips go back at the next fetch of this video")
            raise
        cx.lanes_out = L.lanes_out
        _topup_run(cx, ride=lambda: netproxy.run_lane(f"footage fetch ({slug}) - its clip top-up", wait=TOPUP_LANE_WAIT))   # (THE
        _finish(cx)                                    # BALANCE, 2026-12-02: its tries one after another on one lane - _topup)
    finally:
        if own:
            later.close()


def sheets(slug):
    """Contact sheets (6 per row) with the shot id + query printed on each thumbnail."""
    from PIL import Image, ImageDraw
    root = os.path.join("projects", slug)
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
    tmp = os.path.join(root, "_thumbs"); os.makedirs(tmp, exist_ok=True)
    tiles = []
    for shot in plan["shots"]:
        sid = str(shot["id"]); s = reg.get(sid)
        if not s or not s.get("file"):
            continue
        src = os.path.join(root, s["file"]); th = os.path.join(tmp, f"{sid}.jpg")
        if s["kind"] == "video":
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "2", "-i", src, "-frames:v", "1",
                            "-vf", "scale=480:270:force_original_aspect_ratio=increase,crop=480:270", th])
        else:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-frames:v", "1",
                            "-vf", "scale=480:270:force_original_aspect_ratio=increase,crop=480:270", th])
        if os.path.exists(th):
            tiles.append((sid, shot, s, th))
    per = 12
    for n in range(0, len(tiles), per):
        chunk = tiles[n:n + per]
        sheet = Image.new("RGB", (480 * 3, 310 * ((len(chunk) + 2) // 3)), (20, 20, 20))
        d = ImageDraw.Draw(sheet)
        for i, (sid, shot, s, th) in enumerate(chunk):
            x, y = (i % 3) * 480, (i // 3) * 310
            sheet.paste(Image.open(th), (x, y))
            d.text((x + 4, y + 273), f"#{sid} want: {shot.get('must_show', shot.get('queries', [''])[0])[:62]}", fill=(255, 255, 0))
            d.text((x + 4, y + 291), f"got: {(s.get('title') or '')[:68]}", fill=(180, 220, 255))
        p = os.path.join(root, f"sheet_{n // per + 1}.jpg"); sheet.save(p, quality=88)
        print("[sheets]", p)


if __name__ == "__main__":
    from studio import progress as _progress
    _progress.live_output()                     # every [fetch] line shows at once, also when the output goes to a log
    netproxy.web_guard()                        # RONA_WEB_VIA_PROXY: this process's other web calls only through the proxies
    _args = [a for a in sys.argv[1:] if not a.startswith("--")]
    _flags = [a for a in sys.argv[1:] if a.startswith("--")]
    _usage = ("usage: python -m studio.fetch <slug> [<shot ids, e.g. 4,7,12>] [--retry-missing] [--retry-skipped] [--no-pack] "
              "[--detach]\n"
              "  --retry-missing: also search again the shots that found nothing in an earlier run (after the rest)\n"
              "  --retry-skipped: ONLY the shots that got a photo / library clip / card because YouTube was skipped (no download lane "
              "left - stale proxy logins): each searches YouTube again and keeps what it has when nothing better comes (no shot ids "
              "with it)\n"
              "  --no-pack: a GTA 6 video without the official footage pack on this PC (only when its download cannot work)\n"
              "  --detach: the fetch as its own process (output: projects/<slug>/fetch.log) - closing the console or the Claude "
              "session never stops it; watch it with python -m app.status check <slug>")
    if (not _args or [f for f in _flags if f not in ("--retry-missing", "--retry-skipped", "--no-pack", "--detach")] or len(_args) > 2
            or ("--retry-skipped" in _flags and (len(_args) > 1 or "--retry-missing" in _flags))):
        raise SystemExit(_usage)
    slug = _args[0]
    redo = [int(x) for x in _args[1].split(",")] if len(_args) > 1 else None
    _what = None
    if "--retry-skipped" in _flags:                # exactly the marked stand-ins, as a redo (each keeps its stand-in when nothing
        redo = skipped_ids(slug)                   # better comes - _redo_keep / _redo_end)
        if not redo:                               # a video fetched before the marks existed: its own log names them
            redo = legacy_skipped(slug)
            if redo:
                print(f"[fetch] --retry-skipped: this video was fetched before the stand-ins were marked - its fetch log names "
                      f"{len(redo)} shot(s) the run gave a stand-in after 'no download lane is left for YouTube'", flush=True)
        if not redo:
            print("[fetch] nothing to retry: no shot of this video got a stand-in because YouTube was skipped", flush=True)
            raise SystemExit(0)
        _what = "--retry-skipped"
        print(f"[fetch] --retry-skipped: {len(redo)} shot(s) that got a photo / library clip / card because YouTube was skipped "
              f"search YouTube again: {','.join(map(str, redo))}", flush=True)
    if "--no-pack" not in _flags:               # a GTA 6 video, no official pack: every GTA line would go to YouTube (hours, ~4 in 5 cards)
        _np = no_pack_stop(slug)
        if _np:
            raise SystemExit(_np)
    if "--detach" in _flags:                    # (member report 2026-11-11: a Claude background task dies with its session)
        from studio import detach as _dt, joblock as _jb
        _h = _jb.holder(slug)
        if _h and _h.get("pid") != os.getpid():
            raise SystemExit(_jb._busy_msg(slug, _h, "start another fetch / download"))
        try:                                    # a long run: the proxies' own logins checked HERE first - Claude sees the
            login_precheck(_todo_light(slug, redo, "--retry-missing" in _flags), out=print)   # verdict at once and tells the
        except Exception:                       # noqa: BLE001 - (member; the run it starts uses it again: no 2nd call)
            pass
        _dt.relaunch(slug, "studio.fetch", sys.argv[1:], "fetch")
        raise SystemExit(0)
    _crash_log(slug)                            # a crash of Python itself leaves its report for the next run
    from studio import detach as _dt
    with _dt.ending("studio.fetch", _CRASH_FH):  # 2026-11-15 (bug mwfjey50): a --detach run ends right after its work (its
        try:                                    # python.exe sat at 1 thread after its last line); a console run as before
            fetch(slug, redo, retry="--retry-missing" in _flags, what=_what)
        except NoLane as _e:                    # every lane stale before the first shot: the message + exit 5 (no traceback)
            print(str(_e), flush=True)
            raise SystemExit(5)
