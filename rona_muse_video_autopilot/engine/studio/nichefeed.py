# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""My feeds (Ideation step 4): up to 5 niche "algorithms" - each section is its own anonymous YouTube viewer that only watches one
niche, so what YouTube recommends to it stays in that niche (no account, no mixed-up home page).

  python -m studio.nichefeed list                         the sections + when each was refreshed
  python -m studio.nichefeed add <channel | video | @handle> [--name "..."] [--kind long|shorts|both]
  python -m studio.nichefeed refresh <sid | all> [--force]   watch the niche's videos, read YouTube's "up next", keep the niche
  python -m studio.nichefeed show <sid> [--n 30]          the section's feed (new first)
  python -m studio.nichefeed save <sid> <video id> ["note"]  /  unsave <video id>  /  saved      the catalogue of saved videos
  python -m studio.nichefeed hide <sid> <video id> [--channel]   "not for me": that video (or its whole channel) never comes back
  python -m studio.nichefeed remove <sid>

How a section learns (honest: a logged-out YouTube home page is barely personalised, so we do not rely on it):
  1. the seed (a channel, or a video = its channel) gives the niche: its channel, the channels it features and its title words;
  2. every refresh "watches" up to 6 videos - the seed channel's best + newest uploads, the member's SAVED videos of that section and
     the best items of the last refresh - with the section's OWN cookie jar (its own YouTube visitor id) and its own proxy lane, and
     reads each watch page's recommendations ("up next" = YouTube's algorithm), plus the section's home page when it has items;
  3. it keeps what fits the niche (a known niche channel, or the niche words in the title), drops hidden videos / channels, Shorts or
     long ones by the section's kind, mixes, lives and music; ranks by views per day (x the channel median when known), how many
     watched videos recommended it, and how new it is. Saved and "not for me" steer the next refresh.
YouTube etiquette (the make-video skill's pitfalls): every request holds the shared YouTube lock (nichefinder._lock), >= 4 s apart, stops at the first
block (blocked.json, ~1 h); a refresh = ~8 requests (~1 min), at most once every 20 h per section unless --force; watch pages are
cached 20 h. No account cookies are ever sent (not even cookies.txt). Data: library/nichefeed/ (git-ignored, this PC only).
A dead proxy lane (2026-11-23, the owner's channel-workflow test: 1 of 5 lanes worked - 2 proxy plans answered 401 - and every
watch page of a new section said "Max retries exceeded" -> "0 videos", no word why): a lane that cannot CONNECT (its proxy
refuses - 401 / 407 -, is unreachable, times out, or does not answer its CONNECT in CONNECT_S s) hands the refresh
to the next free lane, then to the home connection - never for a member who keeps footage traffic on the proxies (netproxy web on)
- and the refresh says which lane failed and why in netproxy's words (_next_route); no way left = an error with every lane's reason,
never "0 videos". A connection that broke off (a reset, "Connection aborted.") is sent once more on the same way first - a working
lane meets it too; twice in a row: netproxy's own CONNECT handshake says whether the lane is down (_fail_kind, _broke_why). A
refresh cut short keeps what it read, says why on the page and keeps its old refresh time (the next one tries again).
`add` gives a new section a lane whose last `netproxy test` passed when one is known (_new_lane).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, json, math, os, re, sys, threading, time, uuid
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import nichefinder as NF                   # noqa: E402
from studio import jsonio as JIO                       # noqa: E402  (My feeds: the refresh thread rewrites them while the page polls)

D = os.path.join(ROOT, "library", "nichefeed")
FEEDS = os.path.join(D, "feeds.json")
SAVED = os.path.join(D, "saved.json")
MAX_SECTIONS, SEEDS, KEEP, STALE = 5, 6, 60, 20 * 3600
UA = NF.UA
STOP = set("""a an the and or of to in on for with without from by at is are was were be been it its this that these those you your
your i me my we our they them their he she his her not no yes do does did how why what when where who which will would can could
should just than then so if as vs into over under out up down about after before more most very new best top first last one two
three four five six seven eight nine ten every all any some only ever never really video videos official full part ep episode
shorts short""".split())
_RUN = {}                                              # sid -> {"pct", "detail", "started"} while a refresh runs (the page polls it),
_LOCK = threading.Lock()                               # {"error", "at"} after a read that failed
ERR_RETRY_S = 30 * 60                                  # a section whose last read failed: the automatic refreshes (the page's daily
#                                                        one, Autopilot's bell) read it again after this; the member's Refresh at once


def _j(p, d, strict=False):
    """the file's JSON, or d (missing / broken). (2026-11-17) studio.jsonio: on Windows a read that meets a rewrite (the refresh thread
    writes while the page polls) is read again (~0.4 s); strict = the read of a read-modify-write: one that stays refused raises -
    [] written back would remove every feed section / saved video"""
    return JIO.read_json(p, d, strict=strict)


def _w(p, o):
    """o -> p through studio.jsonio (2026-11-17): its own temp file (it was ONE fixed <file>.tmp for every writer), the replace tried
    again for ~2 s while the page holds p (Windows), then the real error raised; the old file is kept"""
    JIO.write_json(p, o)


def sections(strict=False):
    return _j(FEEDS, [], strict=strict)


def section(sid, strict=False):
    s = next((x for x in (sections(strict=True) if strict else sections()) if x["id"] == sid), None)
    if not s:
        raise SystemExit(f"no section {sid} (python -m studio.nichefeed list)")
    return s


def _put(sec, refresh=False):
    """sec -> feeds.json (in its place, or added): one change of feeds.json at a time (studio.jsonio.locked), the sections read
    strictly. refresh = a refresh's copy read a minute ago: the "not for me" lists saved meanwhile stay, and a section removed
    meanwhile is not brought back (2026-11-17) -> False then, else True"""
    with JIO.locked(FEEDS):
        ss = sections(strict=True)
        cur = next((x for x in ss if x["id"] == sec["id"]), None)
        if refresh and cur is None:
            return False
        if refresh:
            for k in ("hidden", "hidden_ch"):
                sec[k] = list(dict.fromkeys((sec.get(k) or []) + (cur.get(k) or [])))[-500:]
        ss = [sec if x["id"] == sec["id"] else x for x in ss] if cur is not None else ss + [sec]
        _w(FEEDS, ss)
    return True


_DF = {}


def _df():
    """how common each title word is across the channels the Niche Finder has cached (share of channels using it): a word most
    channels use ("here's", "nobody", "entire") says nothing about a niche"""
    if _DF:
        return _DF
    d = os.path.join(NF.CACHE, "channels")
    n, c = 0, Counter()
    try:
        names = os.listdir(d)
    except OSError:
        names = []
    for f in names[:400]:
        ch = _j(os.path.join(d, f), None)
        if not ch:
            continue
        n += 1
        c.update(set(_words([v.get("title") for v in (ch.get("videos") or [])[:60]])))
    _DF.update({w: k / n for w, k in c.items()} if n >= 20 else {})
    return _DF


def niche_words(c, extra=()):
    """the niche's distinctive words (seed channel titles + saved titles), generic YouTube title words removed"""
    wc = _words([v.get("title") for v in c.get("videos") or []] + [s.get("title") for s in c.get("shorts") or []] + list(extra))
    df = _df()
    return [w for w, n in wc.most_common(80) if n >= 2 and df.get(w, 0) <= .05][:30]


def title_leads(c):
    """the channel's signature title opening ("what if", "i survived") - only when it starts a third of its titles or more"""
    vids = c.get("videos") or []
    heads = Counter(" ".join(re.findall(r"[a-z0-9']+", (v.get("title") or "").lower())[:2]) for v in vids)
    return [h for h, n in heads.most_common(3) if len(h) > 3 and vids and n / len(vids) >= .3]


def _words(titles):
    c = Counter()
    for t in titles:
        for w in set(re.findall(r"[a-z][a-z0-9']{2,}", (t or "").lower())):
            if w not in STOP and not w.isdigit():
                c[w] += 1
    return c


# ------------------------------------------------------------------ sections
def add(link, name=None, kind="both", cb=None):
    ss = sections(strict=True)                         # (a refused read: an error - never a 6th section or a second one of a channel)
    if len(ss) >= MAX_SECTIONS:
        raise SystemExit(f"you already have {MAX_SECTIONS} sections - remove one first")
    link = (link or "").strip()
    if not re.search(r"(youtube\.com|youtu\.be)/|^@[\w.\-]+$|^UC[\w-]{22}$", link):
        raise SystemExit("paste a YouTube channel, @handle or video link")
    c = NF.fetch_channel(link, cb=cb)
    cid = c.get("id") or NF.resolve(link)
    if any(x.get("cid") == cid for x in ss):
        raise SystemExit(f"{c.get('name') or cid} already has a section")
    top, leads = niche_words(c), title_leads(c)
    if kind not in ("long", "shorts", "both"):
        kind = "both"
    sec = {"id": uuid.uuid4().hex[:8], "name": (name or c.get("name") or "My niche")[:60], "seed": link, "cid": cid,
           "channel": c.get("name"), "subs": c.get("subs"), "kind": kind, "words": top, "leads": leads,
           "channels": list(dict.fromkeys([cid] + [x for x in c.get("related") or [] if x != cid]))[:20],
           "lane": _new_lane(ss), "created": time.time(), "refreshed": 0, "hidden": [], "hidden_ch": []}
    _put(sec)
    return sec


def _new_lane(ss):
    """the lane a new section gets - an index into the proxy lanes, as _session reads it: one whose last `netproxy test` passed
    (.lanes/tests.json: Test / Test all under Download proxies), the one the fewest sections use (then the old spread); none passed:
    one never tested before one whose test failed; no test known at all, or no proxy: len(ss), the old spread over the lanes
    (2026-11-23: it was always len(ss) - a 3rd section got lane index 2, a dead one on a PC where only 1 of 5 lanes worked)"""
    try:
        from studio import netproxy
        ls = [l for l in netproxy.lanes() if l.get("proxy")]
        tests = netproxy._tests_read()
    except Exception:                                  # noqa: BLE001 - (no lane list / no test file: as before)
        return len(ss)
    known = {i: tests[l["id"]] for i, l in enumerate(ls) if isinstance(tests.get(l["id"]), dict)}
    if not ls or not known:
        return len(ss)
    pool = [i for i in known if known[i].get("ok") is True] or [i for i in range(len(ls)) if i not in known]
    if not pool:
        return len(ss)
    used = Counter()
    for x in ss:
        with contextlib.suppress(TypeError, ValueError):
            used[int(x.get("lane") or 0) % len(ls)] += 1
    return min(pool, key=lambda i: (used[i], (i - len(ss)) % len(ls)))


def remove(sid):
    with JIO.locked(FEEDS):                            # (read strictly: a refused read never removes every section)
        _w(FEEDS, [x for x in sections(strict=True) if x["id"] != sid])
    for f in (f"feed_{sid}.json", f"jar_{sid}.txt"):
        try:
            os.remove(os.path.join(D, f))
        except OSError:
            pass


def feed(sid, strict=False):
    return _j(os.path.join(D, f"feed_{sid}.json"), {"items": [], "refreshed": 0}, strict=strict)


def saved(strict=False):
    return _j(SAVED, [], strict=strict)


def save(sid, vid, note=""):
    it = next((x for x in feed(sid)["items"] if x["id"] == vid), None) or {"id": vid, "title": vid}
    with JIO.locked(SAVED):                            # (read strictly under its lock: never every saved video lost to a refused read)
        sv = [x for x in saved(strict=True) if x["id"] != vid]
        sv.insert(0, dict(it, sid=sid, note=(note or "")[:300], saved=time.time()))
        _w(SAVED, sv)
    return sv[0]


def unsave(vid):
    with JIO.locked(SAVED):
        _w(SAVED, [x for x in saved(strict=True) if x["id"] != vid])


def hide(sid, vid, channel=False):
    sec = section(sid, strict=True)                    # (a refused read: its own error, never "no section")
    it = next((x for x in feed(sid)["items"] if x["id"] == vid), None)
    if channel and it and it.get("cid"):
        sec["hidden_ch"] = list(dict.fromkeys((sec.get("hidden_ch") or []) + [it["cid"]]))
    sec["hidden"] = list(dict.fromkeys((sec.get("hidden") or []) + [vid]))[-500:]
    _put(sec)
    fp = os.path.join(D, f"feed_{sid}.json")
    with JIO.locked(fp):                               # (the feed read strictly: a refused read never empties it)
        f = feed(sid, strict=True)
        f["items"] = [x for x in f["items"] if x["id"] != vid and not (channel and it and x.get("cid") == it.get("cid"))]
        _w(fp, f)


# ------------------------------------------------------------------ YouTube (the section's own anonymous viewer)
HOME = "your own internet"                             # netproxy's name for the home connection (its "direct" lane's label)
ERR_N = 1000                                          # a failed refresh's error as the page shows it: every lane's reason, never cut
CONNECT_S, READ_S = 15, 40                            # a request's timeouts: its connection - through a proxy lane its CONNECT answer
#                                                       too (netproxy.CHECK_S: a proxy silent that long is down) - and the page


class NoLane(RuntimeError):
    """this refresh has no way left to read YouTube: the section's lane and every other free lane failed to CONNECT (the proxy
    refused - 401 / 407 -, could not be reached, timed out) and the home connection failed too or is never used (the member keeps
    footage traffic on the proxies: netproxy.web_only). Its text: each lane that failed and why, in netproxy's words"""


def _session(sec, say=None):
    """a requests session with the section's OWN cookie jar (its YouTube visitor id) and its own proxy lane - never account cookies.
    Its way to YouTube (_next_route): s.rona_lane = the lane it reads through (None = the home connection), s.rona_order = the proxy
    lanes in the section's order (its own first), s.rona_tried / s.rona_fails = the ways that failed this refresh ({"lane", "why"}),
    s.rona_dead = the NoLane every further request raises (not one request more), s.rona_say = where its lines go (say)"""
    NF._ssl()
    import requests
    from http.cookiejar import MozillaCookieJar
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    jar = MozillaCookieJar(os.path.join(D, f"jar_{sec['id']}.txt"))
    try:
        jar.load(ignore_discard=True, ignore_expires=True)
    except Exception:
        pass
    s.cookies = jar
    from requests.cookies import create_cookie
    jar.set_cookie(create_cookie("SOCS", "CAI", domain=".youtube.com"))      # EU consent wall: "reject all"
    s.rona_order, s.rona_tried, s.rona_fails, s.rona_dead, s.rona_say = [], set(), [], None, say
    try:
        from studio import netproxy
        ls = [l for l in netproxy.lanes() if l.get("proxy")]
    except Exception:                                  # noqa: BLE001 - (no lane list: the home internet, as before lanes)
        ls = []
    if ls:
        try:
            i = int(sec.get("lane") or 0) % len(ls)   # the same lane every time = one consistent viewer per niche - unless
        except (TypeError, ValueError):
            i = 0
        s.rona_order = ls[i:] + ls[:i]                 # it rests after a YouTube bot check: the next lane for this refresh
        b = NF._block_read()                          # (GitHub issue #14 - only that lane rests; every lane rests: its own,
        ln = next((l for l in s.rona_order if NF.lane_free(l, b)), ls[i])      # _get stops with that lane's words)
        bad = _ride(s, ln)                            # (_get: a block met through it is that lane's, not this PC's)
        if bad:                                       # its local SOCKS5 relay did not start: its words, then the next way
            s.rona_tried.add(ln["id"])
            s.rona_fails.append({"lane": NF._box(ln), "why": bad})
            with contextlib.suppress(NoLane):
                _go_on(s, NF._box(ln), bad)
        elif NF.lane_free(ln, b) and netproxy._ldown(ln):     # known down right now (another job found it dead in the last
            with contextlib.suppress(NoLane):                 # 10 min): its words, then the next way - no request on it
                _next_route(s, None)
    return s, jar


def _ride(s, ln):
    """the session reads YouTube through download lane ln from now on (a SOCKS5 one through its local relay); None = the home
    connection (no proxy at all: what a PC without proxies does) -> '' - or why it cannot (the relay did not start: a bind /
    listen of this PC failed), the session then left exactly as it was (its proxy cleared first sent the next request through
    the home connection under the failed lane's name - also with netproxy web on)"""
    p = ""
    if ln is not None:
        try:
            from studio import netproxy
            p = netproxy.as_http(ln["proxy"])
        except Exception as e:                        # noqa: BLE001
            return _clean("this PC could not start its local SOCKS5 relay (" + _err_text(e)[:160] + ")")[:300]
    s.proxies.clear()
    if p:
        s.proxies.update({"http": p, "https": p})
    s.rona_lane = ln
    return ""


def _clean(t):
    """t with every trace of a proxy password / token masked (netproxy.scrub): every line and error of a refresh goes through it"""
    try:
        from studio import netproxy
        return netproxy.scrub(str(t))
    except Exception:                                  # noqa: BLE001
        return str(t)


def _fail_kind(e, lane):
    """how a request through `lane` (a proxy lane; None = the home connection) failed with e, before YouTube answered:
    'lane'  = the way cannot connect: a ProxyError (the proxy refused - 401 / 407 -, could not be reached or timed out), a
              ConnectTimeout, or - through a proxy lane - no CONNECT answer in CONNECT_S s (_tunnel_hung: a proxy that takes
              the connection and never answers it; netproxy's own handshake calls a proxy silent that long down too);
    'broke' = any other ConnectionError: the connection broke off after the proxy took it ("Connection aborted.", a reset,
              closed without an answer) - a working lane meets it now and then, a dead proxy that closes its CONNECT without
              answering meets it every time: _get sends the request once more before the way counts as failed (2026-11-23 review);
    ''      = YouTube's own answer (an error page, a bot check: YtBlocked), a page that came too slowly (a read timeout of
              READ_S), a certificate this PC refuses (antivirus HTTPS scanning: no other lane helps) - that page skipped, as before"""
    if isinstance(e, (NF.YtBlocked, NoLane)):
        return ""
    try:
        import requests
        X = requests.exceptions
        if isinstance(e, X.SSLError):                 # (an SSLError, a ProxyError and a ConnectTimeout are ConnectionErrors)
            return ""
        if isinstance(e, (X.ProxyError, X.ConnectTimeout)):
            return "lane"
        if isinstance(e, X.ConnectionError):
            return "broke"
        if isinstance(e, X.ReadTimeout):
            return "lane" if isinstance(lane, dict) and _tunnel_hung(e) else ""
        if isinstance(e, X.RequestException):         # HTTPError ...: YouTube's side
            return ""
    except ImportError:
        pass
    m = str(e).lower()
    return "lane" if "max retries exceeded" in m or "unable to connect to proxy" in m else ""


def _tunnel_hung(e):
    """this read timeout came while the connection was made, not while the page was read: urllib3 gives the proxy's CONNECT answer
    (and the TLS handshake through its tunnel) the connect timeout and says it as "Read timed out. (read timeout=<CONNECT_S>)" - a
    page that came too slowly says READ_S (with one number for both, a silent proxy looked like a slow page: 40 s a page, 0 videos)"""
    return CONNECT_S != READ_S and re.search(rf"\(read timeout={CONNECT_S}(?:\.0+)?\)", str(e)) is not None


def _err_text(e):
    """a connection error in a few words: requests' / urllib3's chain read down to its own reasons, without the pool, the URL and
    object names - "ProxyError: Unable to connect to proxy: Tunnel connection failed: 401 Unauthorized" (the error's first line is
    cut before its status code; netproxy reads the code and its words from this). A text: itself"""
    if isinstance(e, str):
        return e[:300]
    parts = []

    def walk(x, d):
        if d > 8:
            return
        r = getattr(x, "reason", None)                 # urllib3's MaxRetryError: its own text is the long pool + URL line
        if isinstance(r, BaseException) and r is not x:
            walk(r, d + 1)
            return
        for a in getattr(x, "args", None) or ():
            if isinstance(a, BaseException):
                walk(a, d + 1)
            elif isinstance(a, str) and a.strip() and a.strip() not in parts:
                parts.append(a.strip())
    walk(e, 0)
    return (f"{type(e).__name__}: " + (": ".join(parts) if parts else str(e)))[:300]


def _err_words(e):
    """_err_text without the error's class name (the words a member reads): "Connection aborted.: Remote end closed ..." """
    t = _err_text(e)
    return t if isinstance(e, str) else t.split(": ", 1)[-1]


def _lane_why(ln, txt):
    """netproxy's own words for proxy lane ln's failure (txt: _err_text) - the lane then counts as down for 10 min in this process,
    as netproxy.failed() makes a download's dead proxy count (a timeout / an unreachable proxy it leaves to its caller: mark_slow,
    the same memory), so check() / take_live skip it meanwhile. A connection that broke off goes to _broke_why instead. Scrubbed:
    never a password"""
    from studio import netproxy
    try:
        with netproxy.using(ln):
            why = netproxy.failed(txt)
            if not why:
                why = netproxy._why(txt, ln["proxy"])
                netproxy.mark_slow(why)
    except Exception:                                  # noqa: BLE001 - the words never stop the refresh
        why = txt
    return _clean(why)[:300]


def _known_why(ln):
    """the words netproxy remembers for a lane known down right now (failed / mark_slow, the last 10 min)"""
    from studio import netproxy
    h = netproxy._STATE.get(ln.get("proxy") or ln["id"])
    return _clean((h or ("",))[0] or "it did not work minutes ago")[:300]


def _broke_why(ln, err):
    """proxy lane ln's connection broke off twice in a row (err: the second time) - a dead proxy that closes its CONNECT without an
    answer, or a working one whose connection broke off: netproxy's own CONNECT handshake (check() inside using(ln), its last
    verdict dropped; CHECK_S at most, no YouTube request) tells them apart. It fails: its words - netproxy remembers the lane as
    down for 10 min, as after any check. It opens the tunnel: the lane works, so it is NOT set aside for this PC's other jobs
    (2026-11-23 review: one reset put a working proxy down for 10 min for every YouTube job of the page server) - only this
    refresh moves on, with these words"""
    from studio import netproxy
    why = ""
    with contextlib.suppress(Exception):               # (no verdict: the words below)
        netproxy._STATE.pop(ln.get("proxy") or "", None)
        with netproxy.using(ln):
            why = netproxy.check()
    return _clean(why or "its connection broke off twice in a row (" + _err_words(err)[:160] + ")")[:300]


def _next_route(s, err, broke=False):
    """s could not CONNECT through its way (err: the error - None: the lane is known down right now; broke: its connection broke
    off twice in a row, _broke_why): said once - which lane and why, in netproxy's own words (the lane counts as down for 10 min
    in this process: _lane_why) - then _go_on"""
    cur = getattr(s, "rona_lane", None)
    if isinstance(cur, dict):
        who = NF._box(cur)
        why = (_known_why(cur) if err is None else _broke_why(cur, err) if broke else _lane_why(cur, _err_text(err)))
        s.rona_tried.add(cur["id"])
    else:
        who, why = HOME, "it did not connect either (" + _clean(_err_text(err))[:160] + ")"
        s.rona_tried.add("home")
    s.rona_fails.append({"lane": who, "why": why})
    _go_on(s, who, why)


def _go_on(s, who, why):
    """way `who` failed (why - in s.rona_fails already): said once, then the session goes on as the footage fetch's lane swap does:
    through the next lane of the section's order that is free (no rest after a bot check), not known down and not tried in this
    refresh, then through the home connection. NEVER the home connection for a member who keeps footage traffic on the proxies
    (netproxy.web_only, RONA_WEB_VIA_PROXY: its words cover the footage step's OTHER web traffic - YouTube stays on the lanes - but
    its tick under Download proxies says "never my home internet", so a feed never goes there either). A lane whose local SOCKS5
    relay does not start (_ride) is one more failed lane, said with the others. No way left: s.rona_dead = the NoLane raised (not
    one request more this refresh)"""
    from studio import netproxy
    said = [f"{who} is not working: {why}"]
    while True:
        b = NF._block_read()
        nxt = next((l for l in s.rona_order if l["id"] not in s.rona_tried and NF.lane_free(l, b) and not netproxy._ldown(l)), None)
        if nxt is None and ("home" in s.rona_tried or netproxy.web_only()):
            s.rona_dead = NoLane(_dead_text(s, b))
            _route_say(s, "; ".join(said) + " - " + (
                "no other way is left" if "home" in s.rona_tried else
                "no other proxy lane works, and your own internet is never used for it: you keep footage traffic on your proxies"))
            raise s.rona_dead
        bad = _ride(s, nxt)
        if not bad:
            break
        s.rona_tried.add(nxt["id"])
        s.rona_fails.append({"lane": NF._box(nxt), "why": bad})
        said.append(f"{NF._box(nxt)} is not working: {bad}")
    _route_say(s, "; ".join(said) + " - this refresh goes on through "
               + (NF._box(nxt) if nxt else f"{HOME} (no other proxy lane works)"))


def _dead_text(s, b):
    """the NoLane's text: every lane that failed and why (one known down / resting, never asked: its own words) and why the home
    connection was not used"""
    from studio import netproxy
    rows = [f"{f['lane']}: {f['why']}" for f in s.rona_fails]
    for l in s.rona_order:
        if l["id"] not in s.rona_tried:
            rows += ([f"{NF._box(l)}: it rests after a YouTube bot check"] if not NF.lane_free(l, b) else
                     [f"{NF._box(l)}: {_known_why(l)}"] if netproxy._ldown(l) else [])
    tail = "" if "home" in s.rona_tried else " - your own internet is never used for it: you keep footage traffic on your proxies"
    return _clean(f"no download lane could reach YouTube for this feed - {'; '.join(rows)}{tail} ({netproxy.FIX})")


def _route_say(s, line):
    f = getattr(s, "rona_say", None) or (lambda m: print(m, flush=True))
    with contextlib.suppress(Exception):               # (a line never stops the refresh)
        f(_clean(line))


def _via(s):
    """'' - or, once a way failed this refresh, where it reads now and which failed, and why (the page's progress line - the
    member sees nothing else of a refresh that went on - and the last line)"""
    fs = getattr(s, "rona_fails", None) or []
    if not fs:
        return ""
    bad = "; ".join(f"{f['lane']} is not working: {f['why'][:120]}" for f in fs)
    if getattr(s, "rona_dead", None) is not None:
        return f" - {bad} - no way left"
    cur = getattr(s, "rona_lane", None)
    return f" through {NF._box(cur) if isinstance(cur, dict) else HOME} ({bad})"


def _get(s, url):
    again = False                                     # this request already went once more on this way (its connection broke off)
    while True:
        if getattr(s, "rona_dead", None) is not None:  # every way failed this refresh (said once): not one request more
            raise s.rona_dead
        lane = getattr(s, "rona_lane", NF.VIA)         # the section's own proxy lane (no proxy: the home internet, as before)
        NF._check_block(lane=lane)
        NF._wait()
        NF._CALLS[0] += 1
        sep = "&" if "?" in url else "?"
        fail, kind = None, ""
        try:                                          # (its lane given with the request: a Windows / environment proxy setting
            r = s.get(url + sep + "hl=en&gl=US&persist_hl=1", timeout=(CONNECT_S, READ_S),    # never wins over it)
                      proxies=dict(s.proxies))
            if r.status_code in (401, 407) and isinstance(lane, dict):    # the proxy's own answer (YouTube asks no login so)
                fail, kind = f"HTTP Error {r.status_code}: {getattr(r, 'reason', '') or ''}".rstrip(": "), "lane"
        except Exception as e:                        # noqa: BLE001
            kind = _fail_kind(e, lane) if getattr(s, "rona_order", None) else ""
            if not kind:
                raise                                 # (no proxy lane: as before - the caller skips that page)
            fail = e
        finally:
            NF._LAST[0] = time.time()
        if fail is None:
            break
        if kind == "broke" and not again:             # its connection broke off: the same request once more on the same way,
            again = True                              # after the usual gap - no lane switch, no down mark, no page lost
            continue
        _next_route(s, fail, broke=kind == "broke")   # the next free lane, then the home connection - or NoLane, said
        again = False
    if r.status_code == 429 or "google.com/sorry" in r.url:          # an anonymous viewer (no login rode it): that lane alone rests
        raise NF._blocked(f"HTTP {r.status_code} (too many requests)", lane=lane, kin=False)
    if "consent.youtube.com" in r.url:
        raise NF.YtBlocked("YouTube shows its cookie-consent page" + (" to this proxy" if isinstance(lane, dict) else "")
                           + " - try again later")
    r.raise_for_status()
    return r.text


def _txt(o):
    if not o:
        return ""
    if isinstance(o, str):
        return o
    if "simpleText" in o:
        return o["simpleText"]
    if "runs" in o:
        return "".join(r.get("text", "") for r in o["runs"])
    return o.get("content", "")


def _vnum(t):
    """'1.8 million views' / '74K views' / '1,234 views' -> a number"""
    m = re.search(r"([0-9][0-9.,]*)\s*(thousand|million|billion|[KMB])?", t or "")
    if not m:
        return 0
    n = float(m.group(1).replace(",", ""))
    return int(n * {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "billion": 1e9, "b": 1e9}.get((m.group(2) or "").lower(), 1))


def _secs(s):
    p = [int(x) for x in re.findall(r"\d+", s or "")]
    return sum(v * 60 ** i for i, v in enumerate(reversed(p))) if p and ":" in (s or "") else None


def _age_days(s):
    m = re.search(r"(\d+)\s*(second|minute|hour|day|week|month|year)", s or "")
    if not m:
        return None
    n, u = int(m.group(1)), m.group(2)
    return n * {"second": 1 / 86400, "minute": 1 / 1440, "hour": 1 / 24, "day": 1, "week": 7, "month": 30, "year": 365}[u]


def _videos(data):
    """every video card on a page (watch-next, home): old compactVideoRenderer / videoRenderer and the new lockupViewModel"""
    out = []
    for key in ("compactVideoRenderer", "videoRenderer"):
        for v in NF._find(data, key, limit=120):
            if not isinstance(v, dict) or not v.get("videoId"):
                continue
            by = (v.get("longBylineText") or v.get("ownerText") or v.get("shortBylineText") or {})
            ch = next((r.get("navigationEndpoint", {}).get("browseEndpoint", {}).get("browseId") for r in by.get("runs") or []), None)
            out.append({"id": v["videoId"], "title": _txt(v.get("title")), "channel": _txt(by), "cid": ch,
                        "views_t": _txt(v.get("viewCountText")), "age_t": _txt(v.get("publishedTimeText")),
                        "len_t": _txt(v.get("lengthText")), "live": bool(v.get("badges") and "LIVE" in json.dumps(v.get("badges")))})
    for v in NF._find(data, "lockupViewModel", limit=120):
        if not isinstance(v, dict) or v.get("contentType") not in (None, "LOCKUP_CONTENT_TYPE_VIDEO") or not v.get("contentId"):
            continue
        md = (v.get("metadata") or {}).get("lockupMetadataViewModel") or {}
        mrows = ((md.get("metadata") or {}).get("contentMetadataViewModel") or {}).get("metadataRows") or []
        rows = [" ".join(_txt(p.get("text")) for p in r.get("metadataParts") or []) for r in mrows]
        labels = [p.get("accessibilityLabel") or _txt(p.get("text")) for r in mrows for p in r.get("metadataParts") or []]
        flat = json.dumps(v)
        ch = (re.search(r'"browseId":\s*"(UC[\w-]{22})"', flat) or [None, None])[1]
        badge = (re.search(r'"thumbnailBadgeViewModel":\s*\{[^{}]*"text":\s*"([^"]+)"', flat) or [None, ""])[1]
        info = " · ".join(rows)
        out.append({"id": v["contentId"], "title": _txt(md.get("title")), "channel": rows[0] if rows else "", "cid": ch,
                    "views_t": next((l for l in labels if re.search(r"[0-9.,]+\s*([KMB]|thousand|million|billion)?\s*views?$", l or "")), ""),
                    "age_t": next((l for l in labels if re.search(r"\d+\s*\w+\s+ago$", l or "")), ""),
                    "len_t": badge if ":" in badge else "", "live": "LIVE" in badge.upper()})
    seen, res = set(), []
    for x in out:
        if x["id"] not in seen:
            seen.add(x["id"]); res.append(x)
    return res


def _watch(s, vid):
    """a watch page through the section's session -> its recommendations (cached 20 h: library/nichefeed/watch/<id>.json)"""
    p = os.path.join(D, "watch", vid + ".json")
    c = _j(p, None)
    if c and time.time() - c.get("fetched", 0) < STALE:
        return c["recs"]
    recs = _videos(NF._initial_data(_get(s, f"https://www.youtube.com/watch?v={vid}")))
    _w(p, {"fetched": time.time(), "recs": recs})
    return recs


# ------------------------------------------------------------------ refresh
def _fit(sec, it):
    if it.get("cid") and it["cid"] in (sec.get("channels") or []):
        return 1.0
    w = set(re.findall(r"[a-z][a-z0-9']{2,}", (it.get("title") or "").lower())) - STOP
    ws = sec.get("words") or []
    strong = set(ws[:8]) & {x for x in ws if _df().get(x, 0) <= .02}                 # the niche's most used, rarest words (a brand, a model name)
    hits = len(w & set(ws)) + .45 * len(w & strong)
    t = " ".join(re.findall(r"[a-z0-9']+", (it.get("title") or "").lower()))
    lead = any(t.startswith(h + " ") for h in sec.get("leads") or [])               # same title format = same niche
    return min(1.0, hits * .35 + (.5 if lead else 0))       # near = 2 niche words, or the signature opening + 1


def _seeds(sec, prev):
    c = NF.fetch_channel(sec["cid"])
    vids = [v for v in c.get("videos") or [] if v.get("id") and v.get("live") not in ("is_live", "is_upcoming")]
    med = NF._median([v.get("views") or 0 for v in vids]) or 1
    best = sorted(vids, key=lambda v: -(v.get("views") or 0) / med)[:2]
    new = sorted(vids, key=lambda v: -(v.get("ts") or 0))[:2]
    mine = [x for x in saved() if x.get("sid") == sec["id"]][:2]
    top = sorted(prev, key=lambda x: -x.get("score", 0))[:2]
    ids = list(dict.fromkeys([v["id"] for v in best + new] + [x["id"] for x in mine + top]))
    return ids[:SEEDS], c, med


def _failed(sid, e):
    """a read that failed -> its words in _RUN (the page shows them; the member's Refresh reads it again at once, the automatic
    refreshes after ERR_RETRY_S) - never an entry left on "reading 5%" for good (2026-11-23: the bell's direct refresh left one).
    e: an error, or the words of a refresh cut short - scrubbed (never a proxy password) and up to ERR_N long: a dead lane's NoLane
    names every lane and why (never cut at 200)"""
    _RUN[sid] = {"error": (_clean(e) or type(e).__name__)[:ERR_N], "at": time.time()}


def resting(sid, now=None):
    """its last read in this process failed under ERR_RETRY_S ago: the automatic refreshes leave it alone that long"""
    r = _RUN.get(sid) or {}
    return bool(r.get("error")) and (now or time.time()) - float(r.get("at") or 0) < ERR_RETRY_S


def refresh(sid, force=False, cb=None):
    """watch the section's niche videos -> its feed. A read that fails (a SystemExit too: a channel YouTube cannot find) leaves its
    words in _RUN (_failed) and raises; an older failed read's words never show over a new read"""
    sec = section(sid)
    if not force and time.time() - (sec.get("refreshed") or 0) < STALE:
        return feed(sid)
    st = _RUN.get(sid)
    if not isinstance(st, dict) or st.get("error"):    # (a new try after a failed one: a fresh progress line)
        st = _RUN[sid] = {"started": time.time()}
    try:
        return _refresh(sid, sec, st, cb or (lambda m: print(m, flush=True)))
    except BaseException as e:                         # (why it failed, for the page and Autopilot's card: _failed - scrubbed, a dead
        _failed(sid, e)                                # lane's NoLane with every lane's reason, never cut at 200)
        raise


def _refresh(sid, sec, st, say):
    old = feed(sid)
    prev = old.get("items") or []
    seen_before = {x["id"] for x in prev}
    dead, unread = None, 0                             # NoLane: no way left to YouTube (said once) - the cached pages still count
    with NF._lock(say):
        st.update(pct=5, detail="reading the niche channel")
        ids, c, med = _seeds(sec, prev)
        sec["words"] = niche_words(c, [x.get("title") for x in saved() if x.get("sid") == sid])     # re-learnt every refresh
        sec["leads"] = title_leads(c)
        s, jar = _session(sec, say=lambda m: say(f"[feed] {sec['name']}: {m}"))
        pool, votes = {}, Counter()
        for i, vid in enumerate(ids):
            st.update(pct=10 + 70 * i // max(1, len(ids)), detail=f"watching {i + 1}/{len(ids)} niche videos" + _via(s))
            try:
                for r in _watch(s, vid):
                    votes[r["id"]] += 1
                    pool.setdefault(r["id"], r)
            except NF.YtBlocked:
                raise
            except NoLane as e:
                dead, unread = e, unread + 1
            except Exception as e:
                say(f"  [warn] watch {vid}: {_clean(e)[:120]}")
        hop = [r for r in sorted(pool.values(), key=lambda r: -votes[r["id"]])            # second hop: follow the 2 most recommended
               if r["id"] not in ids and _fit(sec, r) >= .5 and r.get("cid") not in set(sec.get("hidden_ch") or [])][:2]   # on-niche videos
        for i, r in enumerate(hop):
            st.update(pct=75, detail=f"following YouTube's lead {i + 1}/{len(hop)}" + _via(s))
            try:
                for r2 in _watch(s, r["id"]):
                    votes[r2["id"]] += .7
                    pool.setdefault(r2["id"], r2)
            except NF.YtBlocked:
                raise
            except NoLane as e:
                dead, unread = e, unread + 1
            except Exception:
                pass
        ids = ids + [r["id"] for r in hop]
        if prev and dead is None:                      # the section's own home page (when YouTube personalises a visitor at all)
            st.update(pct=85, detail="reading the section's home page" + _via(s))
            try:
                for r in _videos(NF._initial_data(_get(s, "https://www.youtube.com/"))):
                    pool.setdefault(r["id"], r); votes[r["id"]] += .5
            except NF.YtBlocked:
                raise
            except NoLane as e:
                dead = e
            except Exception:
                pass
        try:
            jar.save(ignore_discard=True, ignore_expires=True)
        except Exception:
            pass
    if dead is not None and not pool:                  # not one page read: every lane's reason - never "0 videos"; the feed and
        raise dead                                     # the section's refresh time stay as they were (the next refresh tries again)
    own = {v["id"]: v for v in c.get("videos") or []}
    hid, hch = set(sec.get("hidden") or []), set(sec.get("hidden_ch") or [])
    items = []
    for vid, it in pool.items():
        if vid in hid or vid in ids or it.get("cid") in hch or it.get("live"):
            continue
        L = _secs(it.get("len_t"))
        short = L is not None and L <= 60 or "#shorts" in (it.get("title") or "").lower()
        if (sec.get("kind") == "long" and short) or (sec.get("kind") == "shorts" and L and L > 180):
            continue
        if re.search(r"\b(mix|playlist|official (music )?video|lyrics?)\b", (it.get("title") or "").lower()):
            continue
        fit = _fit(sec, it)
        prox = "close" if it.get("cid") and it["cid"] in (sec.get("channels") or []) else "near" if fit >= .5 else "far"
        if fit < .25 and votes[vid] < 2:              # far AND recommended by one watched video only: off-niche noise
            continue
        views = _vnum(it.get("views_t")) or (own.get(vid) or {}).get("views") or 0
        age = _age_days(it.get("age_t"))
        vpd = views / max(1, (age or 30) + 2)
        vph = round(views / max(1, (age or 30) * 24), 1)
        cm = _chan_median(it.get("cid")) if it.get("cid") != sec["cid"] else med
        x = round(views / cm, 1) if cm else None
        score = (math.log10(vpd + 10) + .45 * (votes[vid] - 1) + .4 * fit + (.6 if (age or 99) <= 7 else 0) + (.3 if vid not in seen_before else 0)
                 - (.8 if prox == "far" else 0))
        items.append(dict(it, views=views, age_days=age, short=short, secs=L, vph=vph, prox=prox, fit=fit, votes=votes[vid], x=x, score=round(score, 3),
                          new=vid not in seen_before, first_seen=next((p["first_seen"] for p in prev if p["id"] == vid), time.time())))
    items.sort(key=lambda x: -x["score"])
    for p in prev:                                     # keep yesterday's good items a while (they slide down as they age)
        if len(items) >= KEEP:
            break
        if p["id"] not in {x["id"] for x in items} and p["id"] not in hid and time.time() - p.get("first_seen", 0) < 7 * 86400:
            items.append(dict(p, new=False, score=p.get("score", 0) - .5))
    items = items[:KEEP]
    mv = NF._median([x.get("vph") or 0 for x in items if x.get("vph")]) or 0
    for x in items:                                    # "x niche": this video's views/hour against the feed's median (the outlier badge)
        x["xn"] = round((x.get("vph") or 0) / mv, 1) if mv else None
    for x in items:                                    # niche learning: channels that keep coming back join the niche
        if x.get("cid") and x["votes"] >= 2 and x.get("fit", 0) >= .5 and x["cid"] not in sec["channels"] and x["cid"] not in hch:
            sec["channels"].append(x["cid"])
    sec["channels"] = sec["channels"][:60]
    if dead is None:                                   # a refresh cut short (its way to YouTube died after some pages) keeps the
        sec["refreshed"] = time.time()                 # section's old time: it stays as due as it was - the next refresh tries again
    kept = _put(sec, refresh=True)                     # (False: the section was removed during its refresh - it never comes back)
    out = {"items": items, "refreshed": time.time(), "watched": ids, "calls": len(ids) + (1 if prev else 0),
           "stats": stats(items, c), "prev_stats": old.get("stats"), "trends": trends(items)}
    if s.rona_fails:                                    # which lane failed and why (`list` says it; the page's progress line did)
        cur = getattr(s, "rona_lane", None)
        out["route"] = {"via": "" if dead is not None else NF._box(cur) if isinstance(cur, dict) else HOME,
                        "failed": list(s.rona_fails), "dead": _clean(dead) if dead is not None else ""}
    if kept:
        _w(os.path.join(D, f"feed_{sid}.json"), out)
    cut = ""
    if dead is not None:                               # what the page shows over the feed it kept (2026-11-23 review: it showed
        what = f"{unread} of the {len(ids)} niche videos" if unread else "the home page"         # 3 videos and no word why)
        cut = _clean(f"this refresh stopped early - {what} could not be read: {_clean(dead)[:ERR_N - 200]} - the feed shows what "
                     "it read; the next refresh tries again")
    if cut and kept:                                   # (the page draws a run's error; the member's Refresh runs the section again at
        _failed(sid, cut)                              # once, the automatic refreshes after ERR_RETRY_S - resting)
    else:
        _RUN.pop(sid, None)
    say(f"[feed] {sec['name']}: {len(items)} videos ({sum(1 for x in items if x['new'])} new) from {len(ids)} watched niche videos"
        + (f" - {cut}" if cut else _via(s)))
    return out


def _chan_median(cid):
    """a channel's median views from the Niche Finder cache only (never an extra YouTube call)"""
    if not cid:
        return None
    c = _j(os.path.join(NF.CACHE, "channels", cid + ".json"), None)
    if not c:
        return None
    return NF._median([v.get("views") or 0 for v in c.get("videos") or []]) or None


def stats(items, c=None):
    """the strip over a section: median VPH / views / length, outlier share (x >= 2), close / near / far counts, the seed channel's
    uploads per week (its last 30 days)"""
    md = lambda xs: NF._median([x for x in xs if x is not None]) if any(x is not None for x in xs) else None
    out = {"n": len(items), "vph": md([x.get("vph") for x in items]), "views": md([x.get("views") for x in items]),
           "secs": md([x.get("secs") for x in items]),
           "outliers": round(100 * sum(1 for x in items if (x.get("xn") or 0) >= 2) / max(1, len(items))) if items else None,
           "prox": dict(Counter(x.get("prox", "near") for x in items))}
    if c:
        now = time.time(); vs = [v for v in c.get("videos") or [] if v.get("ts") and now - v["ts"] < 30 * 86400]
        out["cadence"] = round(len(vs) / 30 * 7, 1)
    return out


def trends(items, n=4):
    """the formats that keep coming back in the feed's titles: recurring 2-3 word phrases weighted by VPH (local, no AI)"""
    c = Counter()
    for x in items:
        ws = [w for w in re.findall(r"[a-z0-9']+", (x.get("title") or "").lower())]
        grams = {" ".join(ws[i:i + k]) for k in (2, 3) for i in range(len(ws) - k + 1)}
        for gm in grams:
            parts = gm.split()
            if parts[0] in STOP or parts[-1] in STOP:
                continue
            c[gm] += 1 + math.log10((x.get("vph") or 0) + 1)
    out = []
    for gm, sc in c.most_common(30):
        if sum(1 for x in items if gm in (x.get("title") or "").lower()) >= 3 and not any(gm in o for o in out):
            out.append(gm)
        if len(out) >= n:
            break
    return out


def refresh_bg(sids, force=False):
    """refresh sections one after another in a background thread (the page): one at a time, never two of one section. A section
    whose last read failed is read again - at once when forced (the member's Refresh, a new section), else after ERR_RETRY_S (the
    page's daily refresh: never on every page load). 2026-11-23: a failed read's entry kept it out for good - its Refresh did
    nothing in that studio process. A YouTube block stops the rest, each with its words - never a "waiting" entry left behind"""
    def run(todo):
        for i, sid in enumerate(todo):
            try:
                refresh(sid, force=force, cb=lambda m: None)
                if (_RUN.get(sid) or {}).get("detail") == "waiting":   # (not forced and read meanwhile: nothing was read)
                    _RUN.pop(sid, None)
            except BaseException as e:                 # (a SystemExit too - refresh wrote its words; a section removed meanwhile)
                if not (_RUN.get(sid) or {}).get("error"):
                    _failed(sid, e)                    # (every dead lane's reason: never cut at 200)
                if isinstance(e, NF.YtBlocked):
                    for s in todo[i + 1:]:
                        _failed(s, e)
                    break
    with _LOCK:                                        # (a section whose last refresh failed - a dead lane - or was cut short runs
        now = time.time()                              # again: at once when forced, else after ERR_RETRY_S)
        todo = [s for s in dict.fromkeys(sids) if s not in _RUN or (_RUN[s].get("error") and (force or not resting(s, now)))]
        for s in todo:
            _RUN[s] = {"pct": 1, "detail": "waiting", "started": now}
        if todo:
            try:
                threading.Thread(target=run, args=(todo,), daemon=True).start()
            except BaseException:                      # (no thread: nothing left on "waiting")
                for s in todo:
                    _RUN.pop(s, None)
                raise
    return todo


def stale():
    return [s["id"] for s in sections() if time.time() - (s.get("refreshed") or 0) >= STALE]


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d
    cmd = a[0]
    if cmd == "list":
        for s in sections():
            ago = (time.time() - s["refreshed"]) / 3600 if s.get("refreshed") else None
            f = feed(s["id"])
            print(f"{s['id']}  {s['name']:32s} {s['kind']:6s} {len(f['items']):3d} videos  "
                  + (f"refreshed {ago:.0f} h ago" if ago is not None else "never refreshed"))
            rt = f.get("route") or {}
            if rt.get("failed"):                       # a lane that could not connect at the last refresh: which, why, and the way it took
                print("      last refresh: " + "; ".join(f"{x.get('lane')} was not working: {x.get('why')}" for x in rt["failed"])
                      + (f" - read through {rt['via']}" if rt.get("via") else ""))
        if not sections():
            print("no sections yet: python -m studio.nichefeed add <channel link>")
    elif cmd == "add":
        s = add(a[1], opt("--name"), opt("--kind", "both")); print(f"section {s['id']}: {s['name']} - niche words: {', '.join(s['words'][:12])}")
    elif cmd == "refresh":
        ids = [s["id"] for s in sections()] if a[1] == "all" else [a[1]]
        bad = 0
        for sid in ids:
            try:
                refresh(sid, force="--force" in a)
            except NoLane as e:                        # every lane failed to connect: each one's reason, the other sections go on
                bad += 1
                print(f"[feed] {next((x['name'] for x in sections() if x['id'] == sid), sid)}: {e}", flush=True)
        if bad:
            sys.exit(1)
    elif cmd == "show":
        for x in feed(a[1])["items"][:int(opt("--n", 30))]:
            print(f"{'NEW ' if x.get('new') else '    '}{x['score']:5.2f}  {x.get('views_t') or '':>12s}  {x.get('age_t') or '':>14s}  "
                  f"{(x.get('channel') or '')[:22]:22s}  {x['title'][:70]}  https://youtu.be/{x['id']}")
    elif cmd == "save":
        save(a[1], a[2], a[3] if len(a) > 3 else ""); print("saved")
    elif cmd == "unsave":
        unsave(a[1]); print("removed")
    elif cmd == "saved":
        for x in saved():
            print(f"{x['id']}  {(x.get('channel') or '')[:22]:22s}  {x.get('title', '')[:70]}  {x.get('note', '')}")
    elif cmd == "hide":
        hide(a[1], a[2], "--channel" in a); print("hidden")
    elif cmd == "remove":
        remove(a[1]); print("removed")
    else:
        print(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
