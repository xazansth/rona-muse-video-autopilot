# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Free-licence photo downloads that never fail silently (2026-11-08: a Learjet crash video's two photo agents fetched 21 of ~70
Wikimedia / Flickr photos by hand - `studio.rushes images` sent a bare "Mozilla/5.0" User-Agent, so Wikimedia's upload servers
answered HTTP 429 and Flickr refused, and every failed download was dropped without a word).

  UA            "AutoBRollStudio/<date of the newest release> (+https://github.com/xazansth/Rona)": the tool's name,
                a version and where the tool lives - what Wikimedia's User-Agent policy asks for (never a personal e-mail)
  ua_for(url)   UA on Wikimedia, Flickr and Openverse (FREE_SITES), the old "Mozilla/5.0" on every other host (a site that
                answers only browsers keeps working as before)
  get(url)      -> (response, None) for a 2xx answer, else (None, why): "HTTP 404 Not Found", "HTTP 429 Too Many Requests after
                4 tries (Retry-After 120 s)", "no answer after 2 tries (ReadTimeout)", "not tried: ...". Polite on every host:
                one SITE (upload. and thumb.wikimedia.org = wikimedia.org) gets at most AT_ONCE downloads at a time, GAP_S
                between two starts; HTTP 429 / 500 / 502 / 503 / 504 is asked again (TRIES in all) after the answer's
                Retry-After (seconds or a date, never longer than RETRY_AFTER_MAX_S) or BACKOFF_S, 2x, 4x (a little jitter);
                a 429 / 503 holds back every request to that site that long while this URL's next try is still to come (its
                LAST try holds the site only for the server's own Retry-After - no try follows, so no backoff of ours), and it
                doubles that site's gap between two starts (at most SLOW_MAX x GAP_S; every photo that comes eases it back);
                a site that fails STRIKES times in a row - HTTP 429, a 5xx or no answer, no success between - is left alone
                for OFF_S: its other URLs come back at once as "not tried"; a timeout / a lost connection is tried once more.
                The pace is kept per process (two runs at once each keep their own).
  plan(urls)    -> (about how many seconds the downloads take while no site asks to slow down, {site: URLs}) - the run's estimate
2026-11-08 review (a local server answering 503 to everything, the real constants, rushes' 8 threads): only a 429 counted toward the
strikes, so 56 URLs of one site were each asked 4 times behind site-wide holds (224 requests, ~31 min, silent); the last try's own
backoff (16-20 s) held the whole site with no try following; and the pace never slowed after a 429 (under a 1 request/s limit 53 of
108 requests were 429s). Now a 503 / 5xx / timeout streak leaves the site alone like a 429 streak, and a "slow down" slows the site.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import email.utils, json, os, random, re, threading, time
from datetime import timezone
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = "https://github.com/xazansth/Rona"
OLD_UA = "Mozilla/5.0"                     # what the photo downloads sent before: kept for every host outside FREE_SITES
FREE_SITES = ("wikimedia.org", "wikipedia.org", "wikidata.org", "mediawiki.org",     # Commons: upload. / thumb. / commons.
              "flickr.com", "staticflickr.com", "flic.kr",                           # Flickr: live.staticflickr.com, farmN...
              "openverse.org")                                                       # Openverse's API and its thumbnails
GAP_S = 0.5                  # at least this long between two request starts to one site
SLOW_MAX = 8.0               # a "slow down" answer (HOLD_CODES) doubles its site's gap, up to SLOW_MAX x GAP_S (4 s) ...
EASE = 0.95                  # ... and every photo that comes takes 5 % of it back (never under GAP_S)
AT_ONCE = 2                  # at most this many downloads from one site at a time (rushes images runs 8 threads)
TRIES = 4                    # an HTTP 429 / 5xx answer: asked again up to TRIES - 1 times
NET_TRIES = 2                # a timeout / a lost connection: tried once more
BACKOFF_S = 2.0              # the wait before the next try when the answer has no Retry-After: 2 s, 4 s, 8 s (+ up to 25 %)
RETRY_AFTER_MAX_S = 30.0     # a longer Retry-After is waited this long (then the next try, or the URL is reported)
STRIKES = 6                  # this many failures in a row from one site (HTTP 429 / 5xx / no answer, no photo between) -> it is
OFF_S = 600.0                # left alone for OFF_S (or its Retry-After). More than one URL can fail by itself (TRIES + NET_TRIES - 1
#                              = 5): one broken URL never stops its site
RETRY_CODES = (429, 500, 502, 503, 504)
HOLD_CODES = (429, 503)      # "slow down" answers: every request to that site waits too, and the site's pace slows
REASON = {429: "too many requests", 500: "server error", 502: "bad gateway", 503: "service unavailable", 504: "gateway timeout"}
NO_ANSWER = "no answer"      # a timeout / a lost connection in a site's streak of failures


def _version():
    """the date of the newest release this copy has (library/whatsnew.json) as 2026.11.08; 1.0 when it cannot be read"""
    try:
        with open(os.path.join(ROOT, "library", "whatsnew.json"), encoding="utf-8") as fh:
            d = max(str(e.get("date") or "") for e in json.load(fh))
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
            return d.replace("-", ".")
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return "1.0"


UA = f"AutoBRollStudio/{_version()} (+{HOME})"


def host(url):
    try:
        return (urlparse(url or "").hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def site(url):
    """the site a URL is on - its host's last two labels ('upload.wikimedia.org' -> 'wikimedia.org'; an IP stays whole): the pace,
    the holds and the strikes count per site (Wikimedia's thumb. and upload. hosts share one limit)"""
    h = host(url)
    if not h or ":" in h or re.fullmatch(r"[\d.]+", h):
        return h
    return ".".join(h.split(".")[-2:])


def free_host(url):
    """the URL is on Wikimedia / Flickr / Openverse (a whole label: 'notwikimedia.org' is not)"""
    h = host(url)
    return bool(h) and any(h == d or h.endswith("." + d) for d in FREE_SITES)


def ua_for(url):
    """the User-Agent for a download from this URL: the tool's own on the free-licence photo sites, else the old one"""
    return UA if free_host(url) else OLD_UA


_LOCK = threading.Lock()
_SITES = {}                  # site -> {"sem": downloads at once, "next": earliest next start (monotonic), "slow": the gap's factor,
#                              "strikes": failures in a row, "fails": {what: how many} of them, "off": left alone until, "why"}


def reset():
    """forget every site's pace, holds and strikes (the selftest; a fresh start in the same process)"""
    with _LOCK:
        _SITES.clear()


def _state(s):
    with _LOCK:
        st = _SITES.get(s)
        if st is None:
            st = _SITES[s] = {"sem": threading.Semaphore(max(1, int(AT_ONCE))), "next": 0.0, "slow": 1.0, "strikes": 0, "fails": {},
                              "off": 0.0, "why": ""}
        return st


def _turn(st):
    """wait for this site's turn: a free place (AT_ONCE) and its gap (GAP_S, longer after a "slow down") after the last start / the
    end of a hold -> True (the place is taken: release it), or False when the site is left alone (nothing taken)"""
    st["sem"].acquire()
    while True:
        with _LOCK:
            now = time.monotonic()
            if st["off"] > now:
                st["sem"].release()
                return False
            if now >= st["next"]:
                st["next"] = now + GAP_S * st["slow"]
                return True
            wait = st["next"] - now
        time.sleep(min(wait, 0.25))


def _streak(st):
    """what a site's failures in a row were, for the "not tried" line: "answered HTTP 503 (service unavailable) 6 times in a row",
    "did not answer 6 times in a row", "failed 6 times in a row (HTTP 503 x4, no answer x2)" """
    n, fails = st["strikes"], st["fails"]
    if len(fails) == 1:
        (what,) = fails
        if what == NO_ANSWER:
            return f"did not answer {n} times in a row (a timeout / a lost connection)"
        code = int(what.split()[-1])
        return f"answered {what} ({REASON.get(code, 'an error')}) {n} times in a row"
    return f"failed {n} times in a row (" + ", ".join(f"{w} x{k}" for w, k in sorted(fails.items(), key=lambda x: (-x[1], x[0]))) + ")"


def _strike(st, s, what, ra=None):
    """one more failure in a row for site s (an HTTP 429 / 5xx or no answer; called with _LOCK held): the STRIKES-th with no photo
    between leaves the site alone for OFF_S (or the server's longer Retry-After) - its other URLs are "not tried" until then"""
    now = time.monotonic()
    st["strikes"] += 1
    st["fails"][what] = st["fails"].get(what, 0) + 1
    if st["strikes"] >= STRIKES and st["off"] <= now:
        st["off"] = now + max(OFF_S, ra or 0.0)
        st["why"] = f"not tried: {s} {_streak(st)} - it is left alone until {_clock(st['off'])}"


def plan(urls, dl_s=1.2, threads=8):
    """(about how many seconds the downloads of these URLs take while no site asks to slow down, {site: how many URLs}): every site
    paced on its own (AT_ONCE at a time, GAP_S apart), `threads` downloads at once in all, about dl_s a photo"""
    by = {}
    for u in urls:
        by[site(u)] = by.get(site(u), 0) + 1
    per_site = max([n * max(GAP_S, dl_s / max(1, int(AT_ONCE))) for n in by.values()] or [0.0])
    return max(per_site, len(urls) * dl_s / max(1, int(threads))), by


def retry_after(r):
    """the answer's Retry-After in seconds (a number, or an HTTP date), None when it has none or it cannot be read"""
    v = str((getattr(r, "headers", None) or {}).get("Retry-After") or "").strip()
    if not v:
        return None
    if re.fullmatch(r"\d+(\.\d+)?", v):
        return float(v)
    try:
        dt = email.utils.parsedate_to_datetime(v)
    except (TypeError, ValueError, IndexError, OverflowError):
        return None
    if dt is None:
        return None
    if dt.tzinfo is None:                                # "-0000": a naive time, meant as UTC
        dt = dt.replace(tzinfo=timezone.utc)
    return max(0.0, dt.timestamp() - time.time())


def _clock(mono):
    """a time.monotonic() moment as the wall-clock HH:MM"""
    return time.strftime("%H:%M", time.localtime(time.time() + max(0.0, mono - time.monotonic())))


def _tries(n):
    return f"{n} {'try' if n == 1 else 'tries'}"


def get(url, timeout=30, headers=None):
    """GET url politely (see the module docstring) -> (response, None) for a 2xx answer, else (None, why) - it never raises"""
    import requests
    hd = {"User-Agent": ua_for(url), **(headers or {})}
    s = site(url); st = _state(s)
    tries = net = 0; ra_seen = None; what = tail = ename = ""

    def mine():                                          # this URL's own failures so far
        return f"{what} after {_tries(tries)}{tail}" if tries else f"no answer after {_tries(net)} ({ename})"

    def alone():                                         # " - <site> is left alone until HH:MM" once its streak stopped it
        return f" - {s} is left alone until {_clock(st['off'])}" if st["off"] > time.monotonic() else ""
    while True:
        if not _turn(st):                                # left alone (this URL's own failures, or other URLs' on the same site)
            if tries or net:
                return None, f"{mine()} - {s} is left alone until {_clock(st['off'])}"
            return None, st["why"] or f"not tried: {s} is left alone for now"
        try:
            r, err = requests.get(url, timeout=timeout, headers=hd), None
        except Exception as e:                           # (a bad URL, no connection, a timeout ...: answered as why, never raised)
            r, err = None, e
        finally:
            st["sem"].release()
        if err is not None:
            if not isinstance(err, (requests.Timeout, requests.ConnectionError, requests.exceptions.ChunkedEncodingError)):
                return None, f"{type(err).__name__}: {str(err)[:160]}"
            net += 1; ename = type(err).__name__
            with _LOCK:
                _strike(st, s, NO_ANSWER)                # a site that never answers is left alone like one that says 503
            if net >= NET_TRIES:
                return None, mine() + alone()
            time.sleep(BACKOFF_S)
            continue
        code = r.status_code
        if 200 <= code < 300:
            with _LOCK:
                st["strikes"] = 0; st["fails"] = {}
                st["slow"] = max(1.0, st["slow"] * EASE)     # the site's pace comes back slowly after a "slow down"
            return r, None
        what = f"HTTP {code}" + (f" {r.reason}" if getattr(r, "reason", None) else "")
        if code not in RETRY_CODES:
            return None, what                            # 403 / 404 / 410 ...: asking again changes nothing
        tries += 1
        more = tries < TRIES                             # another try of this URL follows
        ra = retry_after(r)
        if ra is not None:
            ra_seen = ra
        wait = min(ra if ra is not None else BACKOFF_S * 2 ** (tries - 1) * (1 + 0.25 * random.random()), RETRY_AFTER_MAX_S)
        with _LOCK:
            now = time.monotonic()
            _strike(st, s, f"HTTP {code}", ra)           # a 429, a 503, any 5xx: STRIKES in a row leave the site alone
            if code in HOLD_CODES:
                st["slow"] = min(float(SLOW_MAX), st["slow"] * 2)   # "slow down": this site's gap doubles (_turn)
                if more or ra is not None:               # every request to this site waits too (_turn) - for our own backoff only
                    st["next"] = max(st["next"], now + wait)     # while this URL's next try is to come
        tail = f" (Retry-After {round(ra_seen, 1):g} s)" if ra_seen is not None else ""
        if not more:
            return None, mine() + alone()
        if code not in HOLD_CODES:
            time.sleep(wait)                             # (a hold makes _turn wait for it)
