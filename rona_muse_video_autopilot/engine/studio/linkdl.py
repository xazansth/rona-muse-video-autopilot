# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LINK DOWNLOADS for the page: one video from a link -> one mp4 on this PC, in a background thread of the page (Podcast Reaper "Paste a
link", Rona Studio "Train my own style" cards when the slider is at 1) or from the console (python -m app.podcast fetch <slug>).

  check(url)          -> (url, None) | (None, "plain-words error")   no network: http(s), not this PC / the home network, ONE video
                         (a YouTube channel / playlist link is refused: paste the link of one video / episode)
  download(url, out, progress=None, max_h=1080, max_s=6 h, need_video=True) -> {title, duration, uploader, url, id, site, mb}
                         raises LinkError (the message is meant for the member: blocked / private / members-only / no space ...)
  python -m studio.linkdl check <url>  |  info <url>  |  get <url> <out.mp4>  [--window a-b] [--audio]

STREAM LINKS (the Podcast Reaper "Stream" sub-tab): Twitch (twitch.tv/videos/<id>, twitch.tv/<channel>/v/<id>, clips: clips.twitch.tv/<slug>,
twitch.tv/<channel>/clip/<slug>), Kick (kick.com/<channel>/videos/<uuid>, kick.com/<channel>/clips/clip_..., ?clip=clip_...) and YouTube live
VODs. A channel link / a stream that is live now is refused ("wait until the stream has ended and the VOD is published"). Twitch / Kick take
no YouTube lock but download ONE at a time on this PC (projects/.stream_dl.lock). Extra download() keys (all optional, defaults = as before):
  window=(a, b)          only that part of the VOD (seconds; yt-dlp download ranges, cut at the nearest keyframes, so the file starts up to
                         a few seconds before a); the length limit (max_s) applies to the window - the VOD itself may be ANY length:
                         ffmpeg seeks straight to the window (the DASH stream's index, an HLS playlist: YouTube's, Twitch's, Kick's)
                         and reads only its seconds (2026-11-22: a 36-h GTA 6 walkthrough was refused at a 24-h VOD limit that
                         protected nothing - the whole-VOD downloads keep theirs: max_s, AUDIO_MAX_S for the sound, CHAT_MAX_S for a
                         chat replay)
  audio_only=True        the sound only (bestaudio -> m4a, ~60-120 MB per hour, VODs up to 12 h) -> audio_out (default: out as .m4a):
                         studio.clipper streamhooks scans it, then only the clipped minutes are downloaded with window=
  audio_if_longer=s      no window and the VOD is longer than s: switch to the sound only (one session, no second page read)
  chat=True              YouTube live-chat replay -> <out dir>/chat_raw.json (many requests on a long stream, all inside the one locked
                         session; Twitch / Kick have no replay in yt-dlp: the member uploads a chat file)
  returns + "window", "audio_only", "audio", "vod_duration", "chat"

Rules: <= 1080p, h264 video + AAC audio preferred (anything else is re-encoded to h264 / AAC with 2 threads); the free disk is checked
BEFORE the download (the video's size from the site, else ~0.6 MB per second of video, + 2 GB to spare). Every YouTube call holds the
shared YouTube lock (studio.ytlock.YtLock: one YouTube session on this PC at a time, first come first served) and respects a block
another tool met in the last hour (studio/nichefinder blocked.json); a block we meet is written there for every tool. cookies.txt is
only ever handed to yt-dlp as a temp copy (yt-dlp rewrites its cookie file). yt-dlp also reads most podcast / video sites: those
links download without the YouTube lock. Only podcasts the member owns, a client's, or a clipping campaign that allows it.

DOWNLOAD LANES (studio.netproxy, YouTube links only): INSIDE the YouTube lock a download takes a free lane (run_lane, wait=0 - that
lock is never held while waiting for a lane: all busy = the first saved proxy, as before lanes existed, with THAT lane's own login),
info() a quick one (light); the lane's own YouTube login (`netproxy cookies` / an AdsPower download account) replaces cookies.txt,
else cookies.txt rides on this download's ONE lane (studio/fetch.py's rule); a dead proxy is swapped / said in plain words before
anything is sent. HTTP 403 on YouTube's media: the other player clients, then the Safari stream alone (fetch.py's fallback), RETRY_GAP_S
apart (never two page reads back to back); an IP whose Safari stream WORKED starts there for 6 h (Safari 403s too -> the normal
stream again). No length limit here: a retry downloads what the first try would have (the whole episode, or only the window / the
sound); the parts of a refused stream never stay on the disk next to the Safari copy (another format: they never resume), nor
after the last try failed. A bot check through a download proxy is that proxy's (said in plain words, the lane rests 10 min), never
a PC-wide block - only the home connection's is. Every error is scrubbed (no proxy password on the page, in a log or blocked.json).
Twitch / Kick / other sites: no lane, as before. No proxies saved: one home lane, exactly as before.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, glob, ipaddress, json, os, re, shutil, subprocess, sys, threading, time
from urllib.parse import urlparse, parse_qs
from studio.fslock import drop_stale, excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YT_HOSTS = ("youtube.com", "youtu.be", "youtube-nocookie.com")
TWITCH_HOSTS = ("twitch.tv",)
KICK_HOSTS = ("kick.com",)
AUDIO_MAX_S = 12 * 3600          # a sound-only scan download (the WHOLE VOD's sound: its size and time grow with its length)
# (no VOD length limit for a window - 2026-11-22: VOD_MAX_S = 24 h refused every window of a 36-h walkthrough, though a window reads
# only its own seconds: the stream's index / playlist, then those fragments - its 20-s windows at 0:10:00, 18:00:00 and 35:30:00
# came down as 5.7, 8.5 and 3.4 MB, each one checked against YouTube's own storyboard frame of that second)
BLOCK_RX = r"not a bot|confirm you.{0,3}re not a robot|HTTP Error 429|Too Many Requests|unusual traffic|rate[- ]?limited|try again later|captcha"
DEAD_RX = (r"members[- ]only|join this channel|private video|video is private|this video is private|video unavailable|no longer available|"
           r"has been removed|been terminated|confirm your age|age[- ]restricted|inappropriate for some users|sign in to confirm your age")
LIVE_RX = r"live event will begin|premieres in|is not a valid live|this live event|live stream recording is not available"
MB_PER_S = 0.6e6                 # ~1080p h264 + AAC when the site gives no size (YouTube 1080p avc1 ~ 0.3-0.6 MB/s)
CHAT_MAX_S = 2 * 3600            # a YouTube chat replay is read only for streams up to this long (~1 request per 20-30 s of chat)
CHAT_GAP_S = 1.0                 # s between two chat-replay requests (yt-dlp sends them back to back)


def _pid_alive(pid):
    try:
        from studio.joblock import _alive
        return bool(_alive(pid))
    except Exception:
        return False


_CHAT_PATCHED = []


def _throttle_chat():
    """space yt-dlp's YouTube chat-replay requests CHAT_GAP_S apart (they run inside our one locked YouTube session)"""
    if _CHAT_PATCHED:
        return
    try:
        from yt_dlp.downloader.youtube_live_chat import YoutubeLiveChatFD
        from yt_dlp.downloader.fragment import FragmentFD
        last = [0.0]

        def slow(self, *a, **k):
            w = CHAT_GAP_S - (time.time() - last[0])
            if w > 0:
                time.sleep(w)
            last[0] = time.time()
            return FragmentFD._download_fragment(self, *a, **k)
        YoutubeLiveChatFD._download_fragment = slow
        _CHAT_PATCHED.append(True)
    except Exception as e:                                  # another yt-dlp layout: the replay runs unthrottled (still one session)
        print(f"[linkdl] chat throttle not set ({str(e)[:60]})", file=sys.stderr)


class _Heartbeat:
    """while yt-dlp downloads a window / the sound through ffmpeg (no progress hooks): every 2 s the size of the files being written ->
    progress(bytes, est, "download"), and the download lock is touched (a waiting Twitch / Kick download never takes it over)"""
    def __init__(self, base, est, lk, say):
        import threading
        self.base, self.est, self.lk, self.say = base, est, lk, say
        self.ev = threading.Event()
        self.t = threading.Thread(target=self.run, daemon=True)
        self.t.start()

    def run(self):
        while not self.ev.wait(2.0):
            try:
                got = sum(os.path.getsize(f) for f in glob.glob(glob.escape(self.base) + ".dl*") if os.path.isfile(f))
                if got:
                    self.say(got, self.est, "download", "")
                self.lk.touch()
            except Exception:
                pass

    def stop(self):
        self.ev.set()


class LinkError(RuntimeError):
    """a download that cannot work - the message is shown to the member as it is"""


def _host(url):
    try:
        return (urlparse(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def is_youtube(url):
    h = _host(url)
    return any(h == d or h.endswith("." + d) for d in YT_HOSTS)


def is_twitch(url):
    h = _host(url)
    return any(h == d or h.endswith("." + d) for d in TWITCH_HOSTS)


def is_kick(url):
    h = _host(url)
    return any(h == d or h.endswith("." + d) for d in KICK_HOSTS)


def stream_site(url):
    """"youtube" | "twitch" | "kick" | None (another site yt-dlp may read)"""
    return "youtube" if is_youtube(url) else "twitch" if is_twitch(url) else "kick" if is_kick(url) else None


LIVE_MSG = ("This is a channel or a stream that is live right now - wait until the stream has ended and the VOD is published, then paste "
            "the link of that ONE past broadcast (or one clip).")


def _check_stream(u):
    """Twitch / Kick: one VOD or one clip, never a channel (= its live stream) -> error text or None"""
    pu = urlparse(u); h = _host(u); path = pu.path or "/"; q = pu.query or ""
    if is_twitch(u):
        ok = (h.startswith("clips.") and len(path.strip("/")) >= 4) or re.match(r"^/videos/\d+", path) or \
             re.match(r"^/[^/]+/v(?:ideo)?/\d+", path) or re.match(r"^/(?:[^/]+/)?clip/[\w-]{4,}", path) or \
             (h.startswith("player.") and re.search(r"\bvideo=v?\d+", q)) or re.search(r"\bvodID=\d+", q)
        if ok:
            return None
        if re.match(r"^/[^/]+/(videos|clips)/?$", path) or "/collections/" in path:
            return "This is a Twitch list of videos or clips - open ONE broadcast or ONE clip and copy its link"
        return "Twitch: " + LIVE_MSG
    if is_kick(u):
        ok = re.match(r"^/[\w-]+/videos/[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}", path) or re.match(r"^/[\w-]+/clips/clip_[\w-]+", path) or \
             re.search(r"\bclip=clip_[\w-]+", q)
        if ok:
            return None
        if re.match(r"^/video/[\da-f-]{36}", path):
            return "Kick: open this VOD from the channel's Videos tab and copy that link (kick.com/<channel>/videos/...)"
        return "Kick: " + LIVE_MSG
    return None


def check(url):
    """(clean url, None) or (None, error) - no network"""
    u = (url or "").strip().strip("<>\"'")
    if u and not re.match(r"^[a-z][a-z0-9+.-]*://", u, re.I) and re.match(r"^(www\.|m\.)?[a-z0-9-]+(\.[a-z0-9-]+)+(/|$)", u, re.I):
        u = "https://" + u                                  # "youtube.com/watch?v=..." typed without https://
    if not u:
        return None, "Paste the link of the video"
    if len(u) > 600 or not re.match(r"^https?://", u, re.I) or re.search(r"\s", u):
        return None, "That is not a web link - paste the full link (it starts with https://)"
    h = _host(u)
    if not h or "." not in h and h != "localhost":
        return None, "That link has no web address - paste the full link of the video"
    try:
        ip = ipaddress.ip_address(h.strip("[]"))
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return None, "Links to this PC or your home network are not allowed - paste a public video link"
    except ValueError:
        if h == "localhost" or h.endswith((".localhost", ".local", ".lan", ".internal", ".home", ".arpa")):
            return None, "Links to this PC or your home network are not allowed - paste a public video link"
    if is_youtube(u):
        pu = urlparse(u); path = pu.path or "/"; q = parse_qs(pu.query)
        one = (h.endswith("youtu.be") and len(path.strip("/")) >= 6) or "v" in q or re.match(r"^/(shorts|live|embed|v)/[\w-]{6,}", path)
        if not one:
            if re.match(r"^/(playlist|@|channel/|c/|user/|feed|results)", path) or "list" in q:
                return None, ("This is a YouTube channel or playlist link - paste the link of ONE video (open the video, copy the link "
                              "from the address bar)")
            return None, "This YouTube link does not point to one video - open the video and copy the link from the address bar"
    bad = _check_stream(u)
    if bad:
        return None, bad
    return u, None


def _nf():
    try:
        from studio import nichefinder as NF
        return NF
    except Exception:
        return None


def _block_check():
    NF = _nf()
    if NF is None:
        return
    try:
        NF._check_block()
    except Exception as e:                                  # NF.YtBlocked
        raise LinkError("YouTube is blocking this PC right now, so nothing was sent. Every YouTube tool on this PC waits about 1 hour - "
                        f"send the link again after that, or upload the file instead. ({str(e)[:120]})")


PROXY_BOT = ("YouTube asked this download proxy to confirm it is not a bot - give it its own YouTube login (open YouTube THROUGH this "
             "proxy, log in with a spare Google account, export its cookies and drop the file on Proxy {box}'s own box under Download proxies, or tell Claude 'add this login to my proxy lane {n}'), or "
             "use a residential proxy")
PROXY_BOT_OWN = ("YouTube asked this download proxy to confirm it is not a bot, even with its own YouTube login - it may be logged out: "
                 "open YouTube THROUGH this proxy again, export fresh cookies and drop them on Proxy {box}'s own box under Download "
                 "proxies (or tell Claude 'add this login to my proxy lane {n}'), or use a residential proxy")


def _proxy_block():
    """a bot check / rate limit that came through a download proxy: that proxy's IP, not this PC (studio/rushes.py: a lane's bot
    check is that lane's) - it rests 10 min in this process (netproxy's 'not working' memory: other lanes take the next links, the
    next check says why) and the member reads what fixes it. blocked.json stays for the home connection. -> LinkError | None (no proxy)"""
    from studio import netproxy
    p = netproxy.proxy()
    if not p:
        return None
    n = (netproxy._cur() or {}).get("n") or 1
    box = netproxy.line_of(n) or n                          # its box on the page: "Proxy 1" = the first saved proxy (lane 2 with
    own = bool(netproxy.lane_cookies())                     # the home internet as lane 1)
    netproxy._STATE[p] = ((PROXY_BOT_OWN if own else PROXY_BOT).format(n=n, box=box), time.time())
    fp = netproxy.first()                                   # the next send takes a FREE working lane, else rides the first proxy
    other = any(l["proxy"] != p and not (l["proxy"] and netproxy._down(l["proxy"]))
                and (l["proxy"] == fp or not l["locked"] or netproxy.holder(l["id"]) is None) for l in netproxy.lanes())
    hint = netproxy.shared_hint()                           # its login is another lane's spare account too: the one hint (allowed)
    return LinkError(f"YouTube is blocking your download proxy {netproxy.masked(p)} right now (it asked to confirm you are not a bot), so "
                     "nothing was downloaded. "
                     + ("Its own YouTube login was refused too (log in again THROUGH this proxy, export fresh cookies" if own else
                        "Give this proxy its own YouTube login (open YouTube THROUGH it, log in with a spare Google account, export its cookies")
                     + f" and drop the file on Proxy {box}'s own box under 'Download proxies' on the studio page (at the top of HOME), or tell Claude 'add "
                     f"this login to my proxy lane {n}'), or use a residential proxy. "
                     + ("Send the link again: another lane takes it" if other else "Send the link again in ~10 min")
                     + " - or upload the file." + (f" {hint}" if hint else ""))


def _err(e, yt, what="episode", tried=False):
    """a yt-dlp failure -> LinkError in plain words (a YouTube block on the home connection is written for every tool on this PC; one
    through a download proxy is that proxy's - _proxy_block; never retried); what = "episode" (the Podcast tab) | "stream" (the
    Stream tab); tried = this request already went past its first try (the other player clients / the Safari stream)"""
    msg = re.sub(r"\x1b\[[0-9;]*m", "", str(e)).replace("ERROR: ", "").strip()
    if yt:                                                  # only YouTube goes through a download proxy: its own failure in plain words,
        from studio import netproxy                         # and no proxy password ever reaches the page, a log or blocked.json
        why = netproxy.failed(e)
        if why:
            return LinkError(f"The download proxy is not working: {netproxy.scrub(why)}. Fix or remove it under 'Download proxies' on the "
                             "studio page, at the top of HOME (or run python -m studio.netproxy test), then send the link again - or upload the file.")
        msg = netproxy.scrub(msg)
        if re.search(BLOCK_RX, msg, re.I):
            pb = _proxy_block()                             # through a download proxy: that lane's block, not this PC's
            if pb:
                return pb
    if yt and re.search(BLOCK_RX, msg, re.I):
        NF = _nf()
        if NF is not None:
            try:
                NF._blocked(msg.split("\n")[0])
            except Exception:
                pass
        return LinkError("YouTube is blocking this PC right now (it asked to confirm you are not a bot). Every YouTube tool on this PC now "
                         "waits about 1 hour - send the link again after that, or upload the file instead.")
    if re.search(DEAD_RX, msg, re.I):
        return LinkError("This video cannot be downloaded: it is private, members-only, removed or age-restricted. Upload the file "
                         "instead (only " + ("streams" if what == "stream" else "podcasts") + " you own, a client's, or a clipping "
                         + ("program" if what == "stream" else "campaign") + " that allows it).")
    if re.search(LIVE_RX, msg, re.I):
        return LinkError("This is a live stream or a premiere that has not finished yet - send the link again once it is a normal video.")
    if re.search(r"not available in your country|geo.?restrict|blocked it in your country", msg, re.I):
        return LinkError("This video is blocked in your country - upload the file instead.")
    if re.search(r"\bDRM\b", msg):
        return LinkError(f"This {'video' if what == 'stream' else 'episode'} is copy-protected (DRM) and cannot be downloaded - upload your own file instead.")
    if re.search(r"Unsupported URL|no suitable extractor|is not a valid URL", msg, re.I):
        return LinkError(f"This site is not supported - download the {'video' if what == 'stream' else 'episode'} from the site yourself and "
                         "upload the file" + (" (the Stream tab downloads Twitch, Kick and YouTube links)." if what == "stream" else "."))
    if re.search(r"HTTP Error 404|404: Not Found", msg, re.I):
        return LinkError("Nothing was found at this link (404) - check the link, or upload the file.")
    if yt and tried and _is403(msg):
        return LinkError("YouTube refused the download with HTTP 403 on every stream it offers, the Safari one included: " + _fix403())
    if yt and re.search(r"Requested format is not available|HTTP Error 403", msg, re.I):
        return LinkError("YouTube refused the download (" + ("HTTP 403" if (tried or _is403(msg)) else "no video format") + "): " + _fix403() + " "
                         + ("Its other players were tried too (after an HTTP 403)." if tried else "Nothing was retried."))
    x = LinkError(f"The download failed: {msg[:220]}")
    x.transient = True                                      # not a refusal (a dropped connection, a timeout ...): its parts resume
    return x


def _fix403():
    """what fixes YouTube's refusal for THIS download: the login it really used (the lane's own one / cookies.txt) and its IP - and
    whether it was tried WITHOUT that login too (_nocookie: then a stale login is not the (only) cause)"""
    from studio import netproxy
    nock = getattr(_NOCK, "v", False)
    p, n = netproxy.proxy(), (netproxy._cur() or {}).get("n") or 1
    box = netproxy.line_of(n) or n                          # its box on the page ("Proxy 1" = the first saved proxy)
    if p and netproxy.lane_cookies():
        hint = netproxy.shared_hint()                       # that login is another lane's spare account too: the one hint
        return (f"this download proxy's own YouTube login may have expired - open YouTube THROUGH it, log in again, export fresh cookies "
                f"and drop them on Proxy {box}'s own box under Download proxies (or tell Claude 'add this login to my proxy lane {n}') - or YouTube "
                "is refusing its IP: wait ~1 h."
                + (" (It was tried without that login too.)" if nock else "")
                + (f" {hint}" if hint else ""))
    if p and nock:
        return ("it was tried with and WITHOUT your cookies.txt, so YouTube is refusing this download proxy's IP: give it its own YouTube "
                f"login (drop its cookies file on Proxy {box}'s own box under Download proxies on the studio page (at the top of "
                f"HOME), or tell Claude 'add this login to my proxy lane {n}'), or wait ~1 h.")
    if p:
        return ("usually a stale cookies.txt - export a fresh one (logged in to YouTube) into the tool's folder - or YouTube is refusing "
                f"this download proxy's IP: give it its own YouTube login (drop its cookies file on Proxy {box}'s own box under Download proxies on "
                f"the studio page (at the top of HOME), or tell Claude 'add this login to my proxy lane {n}'), or wait ~1 h.")
    if nock:
        return ("it was tried with and WITHOUT your cookies.txt, so YouTube is refusing your IP (or this video) right now - wait ~1 h, "
                "or try another network.")
    return ("usually a stale cookies.txt - export a fresh one (logged in to YouTube) into the tool's folder - or YouTube is refusing your "
            "IP: wait ~1 h.")


def _is403(m):
    """HTTP 403 on YouTube's media (yt-dlp's HTTP Error 403, ffmpeg's 3436169992 / 403 Forbidden) - studio/fetch.py's test. A code
    on its own only: never digits inside a video id ("[youtube] ab-403-cdefg:") or a stream URL (itag=403) - those are no refusal
    and must not bring the 403 advice (nor the shared-login hint it carries)"""
    m = re.sub(r"\bhttps?://\S+", " ", str(m), flags=re.I)
    return "3436169992" in m or bool(re.search(r"(?<![\w-])403(?![\w-])", m))


class _Again(Exception):
    """HTTP 403 on YouTube's media and other player clients left to try: never shown, the next try starts"""


def _fail(e, yt, what, more, tried):
    """a yt-dlp failure inside the tries loop: _Again (YouTube's media answered HTTP 403 - not a block, not the proxy itself - and
    another player-client set is left) or the plain-words LinkError of _err"""
    if yt and more:
        from studio import netproxy
        m = str(e)
        if _is403(m) and not re.search(BLOCK_RX + "|" + DEAD_RX, m, re.I) and not netproxy.failed(e):
            return _Again(e)
    return _err(e, yt, what, tried)


CLIENTS = ["mweb", "tv_simply", "web_embedded", "web_safari"]   # the player clients studio/rushes.py downloads with on this PC
SAFARI = ["web_safari"]          # the Safari stream alone (a muxed HLS format: another file than the other players' parts)
_SAFARI = {}                     # proxy ('' = no proxy) -> when the Safari stream WORKED there after YouTube 403'd its normal one (fetch.py's
SAFARI_S = 6 * 3600              # _SAFARI_LANES); the page server runs for days: remembered 6 h, then the normal stream is tried again
RETRY_GAP_S = 8                  # s between two tries: each is a new page read + player calls (the make-video skill: 8-16 s between downloads)


def _tries(yt, first):
    """the player-client sets to try in turn - call it INSIDE the lane (its IP decides): first = the first try's (None = yt-dlp's
    default clients), then the other clients, then the Safari stream alone; an IP whose Safari stream worked in the last SAFARI_S s
    starts with it (it 403s too: the normal ones after it). No length limit (fetch.py's FALLBACK_MAX_S is there because its fallback
    turns a 7-s window into a whole video): a retry here downloads what the first try would have - the whole episode, or only the
    window / the sound - and costs one page read. Other sites: [first] = one try, the options exactly as before."""
    if not yt:
        return [first]
    from studio import netproxy
    normal = [first] + ([CLIENTS] if first != CLIENTS else [])
    if time.time() - _SAFARI.get(netproxy.proxy(), -1e18) < SAFARI_S:
        return [SAFARI] + normal
    return normal + [SAFARI]


def _again(tries, k, base, lk):
    """try k got HTTP 403 on YouTube's media: say what comes next; the remembered Safari stream 403'd too -> forgotten. A switch to /
    from the Safari stream (another format: these parts never resume) removes this try's parts first - never a second copy of the
    episode on the disk, nor stale bytes in the next disk check / the progress. Then RETRY_GAP_S s (the YouTube lock touched):
    never two YouTube page reads back to back."""
    from studio import netproxy
    nxt = tries[k + 1]
    if tries[k] == SAFARI:
        _SAFARI.pop(netproxy.proxy(), None)
        netproxy.say(f"{netproxy._tag()}YouTube answered the Safari stream with HTTP 403 too - trying its normal stream again")
    elif nxt == SAFARI:
        netproxy.say(f"{netproxy._tag()}YouTube answers this IP with HTTP 403 on its normal stream - using the Safari stream")
    else:
        netproxy.say(f"{netproxy._tag()}YouTube answered the download with HTTP 403 - trying its other players")
    if SAFARI in (tries[k], nxt):
        _clean(base)
    lk.touch()
    time.sleep(RETRY_GAP_S)
    lk.touch()


_NOCK = threading.local()        # this thread's download dropped its login after a 403 (the messages say what that means)


def _nocookie(o, st, tries, k, clients, base, lk, say):
    """try k got HTTP 403 WITH a login (a cookies.txt copy / the lane's own): the same players once more WITHOUT it before any other
    try - the login itself can be what YouTube refuses (the builder PC, 2026-11-11: every download 403'd with the member's cookies,
    a fresh export too, and worked at once signed out). True = that retry is queued; False = no login to drop / dropped already."""
    from studio import netproxy
    if not o.get("cookiefile") or st.get("nocookie") or netproxy.lane_cookies():
        return False                                        # (a lane's OWN login exists because its IP is bot-checked without one)
    st["ck_saved"] = o.pop("cookiefile")                    # kept: when the signed-out try fails too, the chain goes on signed in
    st["nocookie"], st["nock_k"] = True, k + 1
    tries.insert(k + 1, clients)
    netproxy.say(f"{netproxy._tag()}YouTube answered the download with HTTP 403 while signed in - trying once without the login")
    say(0, 0, "info", "YouTube refused the download with your login (HTTP 403) - trying once without it")
    lk.touch()                                              # (the same players = the same format: its parts resume)
    time.sleep(RETRY_GAP_S)
    lk.touch()
    return True


class _Back(Exception):
    """the signed-out retry failed: back to the login - the chain goes on exactly as before (never a block, never the final error)"""


def _fail_k(e, yt, what, more, tried, st, k):
    """_fail, except on the signed-out retry (_nocookie): its failure is no verdict - _Back (a 403 there too = YouTube refuses the
    IP whatever the login: the advice says so)"""
    if st.get("nock_k") == k:
        if _is403(str(e)):
            _NOCK.v = True
        return _Back(e)
    return _fail(e, yt, what, more, tried)


def _back(o, st, tries, k, base, lk, say):
    """the signed-out retry failed: the login back on, the next try of the chain (signed in, as before the retry existed)"""
    o["cookiefile"] = st.pop("ck_saved", None) or o.get("cookiefile")
    st["nock_k"] = None
    say(0, 0, "info", "signed out did not work either - going on with your login")
    _again(tries, k, base, lk)


def _nocookie_worked(st):
    """the download worked once the login was dropped: say so - the member's cookies.txt is refused (only when THAT signed-out try
    worked: a signed-out try that failed put the login back on - _back pops ck_saved)"""
    if st.get("nocookie") and st.get("ck_saved"):
        print("[linkdl] YouTube refused your login (HTTP 403) - this download worked WITHOUT it. Your cookies.txt has expired or is "
              "refused: export a fresh one (logged in to YouTube) into the tool's folder - or leave it out: public videos download "
              "without it.", flush=True)


def _worked(tries, k):
    """try k downloaded: the Safari stream after a 403 on this IP -> remembered (its next links start there for SAFARI_S s)"""
    if k and tries[k] == SAFARI:
        from studio import netproxy
        _SAFARI[netproxy.proxy()] = time.time()


def _failed_tries(k, base, err=None):
    """the request failed for good on try k: after a 403 chain (k > 0) the parts belong to streams YouTube refused on this IP -
    removed (a 2-h episode never leaves GBs of .part files). A first-try failure, or a later try that died on the network (err.transient:
    a dropped connection, not a refusal), keeps them: sending the link again resumes them (the same players reach that try again)."""
    if k and not getattr(err, "transient", False):
        _clean(base)


def _ytid(url):
    """the video id of a YouTube link (for the lane's 'what' - who holds it, shown to other jobs), else 'YouTube'"""
    pu = urlparse(url); q = parse_qs(pu.query); path = pu.path or "/"
    m = re.match(r"^/(?:shorts|live|embed|v)/([\w-]{6,20})", path)
    v = (q.get("v") or [""])[0] or (m.group(1) if m else "") or (path.strip("/").split("/")[0] if _host(url).endswith("youtu.be") else "")
    return re.sub(r"[^\w-]", "", v)[:20] or "YouTube"


def _lane(what, heavy=True):
    """a download lane for one YouTube link, taken INSIDE the YouTube lock and never waited for there (wait=0: a free lane at once,
    else the first saved proxy as before lanes existed - on that proxy's lane unlocked, so its OWN login, when it has one, goes with
    its IP instead of cookies.txt): heavy = a real download (run_lane: held to the end, a dead lane swapped), else a quick lookup (light).
    No proxies saved: the home lane, nothing changes. Never a lane that rests after a YouTube bot check another tool met through it
    (the Niche Finder's blocked.json "lanes" - GitHub issue #14: only that lane rests, the others take the link)."""
    from studio import netproxy
    NF = _nf()
    pick = getattr(NF, "lane_free", None) if NF is not None else None
    kw = {"pick": pick} if pick else {}                     # (no Niche Finder: exactly the call of before)
    return netproxy.run_lane(what, wait=0, **kw) if heavy else netproxy.light(what, wait=0, **kw)


def _proxy_ok():
    """inside the lane: its proxy opens a tunnel (netproxy.check: one handshake, no YouTube request; '' at once with no proxy); a dead
    lane is swapped for a free working one first. Still dead -> LinkError in plain words, before anything is sent to YouTube."""
    from studio import netproxy
    why = netproxy.check()
    if why:
        raise LinkError(f"The download proxy is not working: {netproxy.scrub(why)}. Nothing was downloaded - fix or remove it under "
                        "'Download proxies' on the studio page, at the top of HOME (or run python -m studio.netproxy test), then send the link "
                        "again - or upload the file.")


def _yt_opts(o):
    """YouTube options, INSIDE the lock + the lane: the lane's OWN YouTube login (`netproxy cookies` / an AdsPower download account:
    a temp copy) in place of cookies.txt, else a temp copy of cookies.txt - one Google login on this download's ONE lane (studio/fetch.py
    _yt_base's rule) - then the lane's proxy (netproxy.apply: through the local relay, the password never on a command line).
    Every cookie copy ends in the returned options' "cookiefile": the caller removes it (finally: _drop); removed here on a failure."""
    from studio import netproxy
    own = netproxy.with_lane_login(o)
    if own is o:
        ck = _cookies()
        if ck:
            o["cookiefile"] = ck
    try:
        return netproxy.apply(own)
    except Exception:
        _drop(own.get("cookiefile"))
        raise


def _cookies():
    """a temp copy of cookies.txt (yt-dlp rewrites its cookie file: never the original); made inside the YouTube lock, dropped after
    the download (_drop) - one per call: two downloads never share (or delete) a copy (studio.cookiecopy, security report 1, M-04)"""
    from studio import cookiecopy
    return cookiecopy.copy(os.path.join(ROOT, "cookies.txt"), "linkdl")


def _public_host(url):
    """the link's host must resolve to public addresses only (a name like 127.0.0.1.nip.io pointing at this PC / the home network is
    refused before yt-dlp opens it). A name that does not resolve is left to yt-dlp's own error."""
    import socket
    h = _host(url).strip("[]")
    try:
        addrs = {ai[4][0] for ai in socket.getaddrinfo(h, None)}
    except (socket.gaierror, UnicodeError, OSError):
        return
    for a in addrs:
        try:
            ip = ipaddress.ip_address(a.split("%")[0])
        except ValueError:
            continue
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            raise LinkError("Links to this PC or your home network are not allowed - paste a public video link")


def _drop(f):
    """a cookie copy goes once its YoutubeDL is closed (its cookie jar written back into the copy): studio.cookiecopy.drop - never a
    file it did not make; one Windows still holds open goes at exit or with the next sweep"""
    from studio import cookiecopy
    cookiecopy.drop(f)


def _fmt(max_h):
    return (f"bv*[height<={max_h}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={max_h}][vcodec^=avc1]+ba/b[height<={max_h}][vcodec^=avc1]/"
            f"bv*[height<={max_h}]+ba/b[height<={max_h}]/bv*+ba/b")


def _probe(f):
    try:
        d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,height:format=duration",
                                       "-of", "json", f], capture_output=True, text=True, errors="replace").stdout or "{}")
    except (OSError, ValueError):
        return {}
    v = next((s for s in d.get("streams") or [] if s.get("codec_type") == "video"), None)
    a = next((s for s in d.get("streams") or [] if s.get("codec_type") == "audio"), None)
    return {"v": (v or {}).get("codec_name"), "h": (v or {}).get("height") or 0, "a": (a or {}).get("codec_name"),
            "dur": float((d.get("format") or {}).get("duration") or 0)}


def _est_bytes(info):
    fs = info.get("requested_formats") or [info]
    b = sum(int(f.get("filesize") or f.get("filesize_approx") or 0) for f in fs)
    return b or int((info.get("duration") or 0) * MB_PER_S)


class _nolock:
    def __enter__(self):
        return self

    def touch(self):
        pass

    def __exit__(self, *a):
        pass


class _StreamLock:
    """ONE Twitch / Kick download at a time on this PC (projects/.stream_dl.lock = our pid; stale after 300 s without a touch or when its
    process is gone). Waiting is reported through say(..., "queue")."""
    def __init__(self, say=None):
        self.p = os.path.join(ROOT, "projects", ".stream_dl.lock"); self.say = say

    def __enter__(self):
        os.makedirs(os.path.dirname(self.p), exist_ok=True)
        told = False
        while True:
            try:
                fd = excl_open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd)
                return self
            except FileExistsError:                         # (also Windows' delete-pending lock file: held)
                pid = 0
                try:
                    pid = int(open(self.p).read().strip() or 0)
                    from studio.joblock import _alive
                    dead = not (pid and _alive(pid))
                except Exception:
                    dead = False
                try:                                        # stale = its process is gone, or 300 s without a touch AND no live pid
                    stale = time.time() - os.path.getmtime(self.p) > 300 and not (pid and _pid_alive(pid))
                except OSError:                             # the holder released it in between: try again
                    stale = True
                if (dead or stale) and drop_stale(self.p):  # removed, or gone already: try again at once (a refused remove -
                    continue                                # Windows delete pending - is waited for like a held lock below)
                if not told and self.say:
                    self.say(0, 0, "queue", "waiting for the other Twitch / Kick download on this PC"); told = True
                time.sleep(3)

    def touch(self):
        try:
            os.utime(self.p, None)
        except OSError:
            pass

    def __exit__(self, *a):
        try:
            os.remove(self.p)
        except OSError:
            pass


def _chat_file(base):
    """the finished chat replay of this download ('' = none yet): kept by _clean - reading it again costs hundreds of requests"""
    return next(iter(glob.glob(glob.escape(base) + ".dl*.live_chat.json")), "")


def _clean(base):
    for f in glob.glob(glob.escape(base) + ".dl*"):
        if f.endswith(".live_chat.json"):                   # a finished chat replay (moved to chat_raw.json when the download ends)
            continue
        try:
            os.remove(f)
        except OSError:
            pass


def download(url, out, progress=None, max_h=1080, max_s=6 * 3600, need_video=True, min_free=2e9, window=None, audio_only=False,
             audio_if_longer=None, audio_out=None, chat=False, vet=None):
    """url -> out (.mp4). progress(done_bytes, total_bytes, phase, note) is called every ~1.5 s (phase: queue | info | download |
    convert | done). Returns {title, duration, uploader, url, id, site, mb}; raises LinkError.
    Stream keys (module docstring): window=(a, b) s, audio_only, audio_if_longer=s, audio_out (the .m4a path), chat (YouTube replay).
    vet(info) (optional, 2026-11-12): the caller's own rules on the page this download read (yt-dlp's info: title, channel, duration,
    upload_date, availability ...), called inside the same locked session BEFORE any media is downloaded - it raises LinkError to
    refuse (nothing downloaded) or returns a new (a, b) window (studio.gtalink: the window clamped to the video's length) - so one
    YouTube session reads the page and downloads the window, never a second page read."""
    url, bad = check(url)
    if bad:
        raise LinkError(bad)
    if window or audio_only or audio_if_longer or chat:          # the stream path (the plain path below stays exactly as it was)
        return _download_stream(url, out, progress, max_h, max_s, min_free, window, audio_only, audio_if_longer, audio_out, chat, vet)
    import yt_dlp
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    yt = is_youtube(url)
    if not yt:
        _public_host(url)
    d = os.path.dirname(os.path.abspath(out)); os.makedirs(d, exist_ok=True)
    base = os.path.splitext(os.path.abspath(out))[0]
    sl = None if yt or not stream_site(url) else _StreamLock(lambda *a: progress and progress(*a))

    def say(*a):
        try:
            if progress:
                progress(*a)
        except Exception as e:                              # a progress display must never break the download
            print(f"[linkdl] progress: {e}", file=sys.stderr)
    st = {"last": 0.0, "files": {}, "total": 0, "touch": 0.0}
    if yt:
        _block_check()
        say(0, 0, "queue", "waiting for the YouTube queue (one YouTube job at a time on this PC)")
    lock = sl
    if yt:
        from studio.ytlock import YtLock
        lock = YtLock()
    with (lock or _nolock()) as lk, contextlib.ExitStack() as lane:
        if yt:
            _block_check()                                  # another job may have been blocked while we waited in the queue
            lane.enter_context(_lane(f"link download ({_ytid(url)})"))   # a download lane INSIDE the YouTube lock (never waited for there)
            _proxy_ok()

        def hook(h):
            now = time.time()
            if lk is not None and now - st["touch"] > 30:
                lk.touch(); st["touch"] = now               # the lock goes stale after 300 s without a touch
            fn = h.get("filename") or "?"
            st["files"][fn] = int(h.get("downloaded_bytes") or 0) if h.get("status") != "finished" else int(h.get("total_bytes") or h.get("downloaded_bytes") or 0)
            if h.get("status") == "finished" or now - st["last"] > 1.5:
                st["last"] = now
                say(sum(st["files"].values()), st["total"], "download", "")

        o = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "format": _fmt(max_h), "merge_output_format": "mp4",
             "outtmpl": {"default": base + ".dl.%(ext)s"}, "socket_timeout": 60, "retries": 3, "fragment_retries": 3, "continuedl": True,
             "progress_hooks": [hook], "concurrent_fragment_downloads": 1}
        if yt:
            o.update(js_runtimes={"node": {}}, remote_components=["ejs:github"])
            o = _yt_opts(o)                                 # the lane's own login or a cookies.txt copy + the lane's proxy (optional)
        say(0, 0, "info", "reading the video page")
        tries = _tries(yt, None)                            # YouTube: default players, the others on HTTP 403, then Safari; else one try
        _NOCK.v = False
        try:
            for k, clients in enumerate(tries):
                if clients:
                    o["extractor_args"] = {"youtube": {"player_client": clients}}
                else:                                       # yt-dlp's default players (also after a remembered Safari try 403'd:
                    o.pop("extractor_args", None)           # never that try's Safari-only setting again)
                st["files"] = {}                            # a new try: its own files (a dead try's .part never counts twice)
                more, tried = k + 1 < len(tries), k > 0
                try:
                    with yt_dlp.YoutubeDL(o) as y:
                        try:
                            info = y.extract_info(url, download=False)
                        except Exception as e:
                            raise _fail_k(e, yt, "episode", more, tried, st, k)
                        if not info:
                            raise LinkError("Nothing to download at this link - check it, or upload the file.")
                        if info.get("_type") in ("playlist", "multi_video") or info.get("entries") is not None:
                            raise LinkError("This link is a playlist, a feed or a channel - paste the link of ONE episode / video.")
                        if info.get("is_live") or info.get("live_status") in ("is_live", "is_upcoming", "post_live"):
                            raise LinkError("This is a live stream or a premiere that has not finished yet - send the link again once it is a normal video.")
                        if vet:                             # the caller's own rules on this page (raises LinkError: nothing downloaded)
                            vet(info)
                        dur = float(info.get("duration") or 0)
                        if dur and dur > max_s:
                            raise LinkError(f"This video is {dur / 3600:.1f} h long - the most this tool downloads is {max_s / 3600:.0f} h. Upload a shorter file.")
                        if need_video and info.get("vcodec") == "none" and not any((f.get("vcodec") or "none") != "none" for f in info.get("requested_formats") or []):
                            raise LinkError("This link has no video (an audio-only podcast). The Podcast Reaper needs the video episode - upload the video file.")
                        est = _est_bytes(info); st["total"] = est
                        free = shutil.disk_usage(d).free
                        if free < est * 1.3 + min_free:
                            raise LinkError(f"Not enough free disk space: this video needs about {max(est, 1e8) / 1e9:.1f} GB and only {free / 1e9:.1f} GB "
                                            "are free. Free some space, then send the link again.")
                        say(0, est, "download", f"{info.get('title') or ''}"[:80])
                        try:
                            info = y.process_ie_result(info, download=True)
                        except Exception as e:
                            raise _fail_k(e, yt, "episode", more, tried, st, k)
                    _worked(tries, k)
                    _nocookie_worked(st)
                    break
                except _Again:
                    if _nocookie(o, st, tries, k, clients, base, lk, say):
                        continue                            # the same players once more, signed out
                    say(0, 0, "info", "YouTube refused this stream (HTTP 403) - trying another of its players in a few seconds")
                    _again(tries, k, base, lk)
                except _Back:
                    _back(o, st, tries, k, base, lk, say)
                except LinkError as e:
                    if st.get("nock_k") == k:                   # (a check on what the signed-out try was offered - sound only ...):
                        _back(o, st, tries, k, base, lk, say)   # no verdict either - the login back on, the chain goes on
                        continue
                    _failed_tries(k, base, e)
                    raise
        finally:
            _drop(o.get("cookiefile"))
            if st.get("ck_saved"):                          # the login dropped for a signed-out try that worked: its copy goes too
                _drop(st.pop("ck_saved"))
    got = [x.get("filepath") for x in info.get("requested_downloads") or [] if x.get("filepath")]
    got = [f for f in got if os.path.exists(f)] or sorted((f for f in glob.glob(glob.escape(base) + ".dl.*")      # not the .part / per-format files
                                                           if not f.endswith((".part", ".ytdl")) and not re.search(r"\.dl\.f[\w-]+\.\w+$", f)),
                                                          key=os.path.getsize, reverse=True)
    if not got:
        raise LinkError("The download finished but no video file was found - send the link again, or upload the file.")
    src = got[0]
    pr = _probe(src)
    if need_video and not pr.get("v"):
        _clean(base)
        raise LinkError("This link has no video (an audio-only podcast). The Podcast Reaper needs the video episode - upload the video file.")
    if pr.get("v") not in ("h264", None) or (pr.get("h") or 0) > max_h or (pr.get("a") and pr.get("a") != "aac") or not src.endswith(".mp4"):
        say(0, 0, "convert", f"converting {pr.get('v')} {pr.get('h')}p to h264 (this site gave no h264 version)")
        tmp = base + ".dl.conv.mp4"
        vf = f"scale=-2:'min({max_h},ih)'" if (pr.get("h") or 0) > max_h else "null"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                            "-pix_fmt", "yuv420p", "-threads", "2", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tmp],
                           capture_output=True, text=True, errors="replace")
        if r.returncode or not os.path.exists(tmp):
            _clean(base)
            raise LinkError("The video downloaded but could not be converted to mp4 - upload the file instead. " + (r.stderr or "")[-160:])
        src = tmp
    os.replace(src, out)
    _clean(base)
    mb = os.path.getsize(out) / 1e6
    say(int(mb * 1e6), int(mb * 1e6), "done", "")
    return {"title": (info.get("title") or "")[:200], "duration": info.get("duration") or pr.get("dur"), "uploader": info.get("uploader") or info.get("channel"),
            "url": info.get("webpage_url") or url, "id": info.get("id"), "site": info.get("extractor_key") or info.get("extractor"), "mb": round(mb, 1)}


def _hms(v):
    p = [float(x) for x in str(v).split(":")]
    t = 0.0
    for x in p:
        t = t * 60 + x
    return t


def _download_stream(url, out, progress, max_h, max_s, min_free, window, audio_only, audio_if_longer, audio_out, chat, vet=None):
    """download() for stream links: a window of a long VOD, the sound only, or the chat replay - ONE locked session (the YouTube lock
    or the Twitch / Kick one), one YoutubeDL per try. YouTube: CLIENTS first; HTTP 403 on the media -> the Safari stream alone
    (_tries / _again, RETRY_GAP_S apart, the window / the sound only as asked). Twitch / Kick / other sites: one try, as before.
    vet(info) -> None | (a, b): download()'s docstring (called after the page read, before the window is set on the session)."""
    import yt_dlp
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    yt = is_youtube(url); site = stream_site(url)
    if not yt:
        _public_host(url)
    if window:
        a, b = float(window[0]), float(window[1])
        if b - a < 2:
            raise LinkError("The window is too short - give a start and an end at least a few seconds apart (hh:mm:ss).")
    d = os.path.dirname(os.path.abspath(out)); os.makedirs(d, exist_ok=True)
    base = os.path.splitext(os.path.abspath(out))[0]
    aout = audio_out or (base + ".m4a")

    def say(*x):
        try:
            if progress:
                progress(*x)
        except Exception as e:
            print(f"[linkdl] progress: {e}", file=sys.stderr)
    st = {"last": 0.0, "files": {}, "total": 0, "touch": 0.0}
    if yt:
        _block_check()
        say(0, 0, "queue", "waiting for the YouTube queue (one YouTube job at a time on this PC)")
        from studio.ytlock import YtLock
        lock = YtLock()
    else:
        lock = _StreamLock(say) if site else _nolock()
    res = {"window": None, "audio_only": False, "audio": None, "chat": None}
    with lock as lk, contextlib.ExitStack() as lane:
        if yt:
            _block_check()
            kind = "stream window" if window else "stream sound" if audio_only else "stream download"
            lane.enter_context(_lane(f"{kind} ({_ytid(url)})"))      # a download lane INSIDE the YouTube lock (never waited for there)
            _proxy_ok()

        def hook(h):
            now = time.time()
            if now - st["touch"] > 30:
                lk.touch(); st["touch"] = now
            fn = h.get("filename") or "?"
            st["files"][fn] = int(h.get("downloaded_bytes") or 0) if h.get("status") != "finished" else int(h.get("total_bytes") or h.get("downloaded_bytes") or 0)
            if h.get("status") == "finished" or now - st["last"] > 1.5:
                st["last"] = now
                say(sum(st["files"].values()), st["total"], "download", "")

        o = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "format": _fmt(max_h), "merge_output_format": "mp4",
             "outtmpl": {"default": base + ".dl.%(ext)s"}, "socket_timeout": 60, "retries": 3, "fragment_retries": 3, "continuedl": True,
             "progress_hooks": [hook], "concurrent_fragment_downloads": 1}
        if yt:                                              # the player clients studio/rushes.py downloads with on this PC (the
            o.update(js_runtimes={"node": {}}, remote_components=["ejs:github"],     # default clients got HTTP 403 on the media)
                     extractor_args={"youtube": {"player_client": list(CLIENTS)}})
            o = _yt_opts(o)                                 # the lane's own login or a cookies.txt copy + the lane's proxy (optional)
        say(0, 0, "info", "reading the stream page")
        tries, ao = _tries(yt, CLIENTS if yt else None), audio_only    # YouTube: these players, then Safari on HTTP 403; else one try
        _NOCK.v = False
        try:
            for k, clients in enumerate(tries):
                if clients:
                    o["extractor_args"] = {"youtube": {"player_client": clients}}
                st["files"] = {}; audio_only = ao; res.update(window=None, audio_only=False)    # a new try starts from the request
                more, tried = k + 1 < len(tries), k > 0
                try:
                    with yt_dlp.YoutubeDL(o) as y:
                        try:
                            info = y.extract_info(url, download=False)
                        except Exception as e:
                            raise _fail_k(e, yt, "stream", more, tried, st, k)
                        if not info:
                            raise LinkError("Nothing to download at this link - check it, or upload the file.")
                        if info.get("_type") in ("playlist", "multi_video") or info.get("entries") is not None:
                            raise LinkError("This link is a playlist, a channel or a list of videos - paste the link of ONE broadcast or clip.")
                        if info.get("is_live") or info.get("live_status") in ("is_live", "is_upcoming", "post_live"):
                            raise LinkError(LIVE_MSG)
                        if vet:                             # the caller's own rules on this page (raises LinkError: nothing downloaded);
                            nw = vet(info)                  # a window it returns replaces the asked one (clamped to the video)
                            if window and nw:
                                a, b = float(nw[0]), float(nw[1])
                                if b - a < 2:
                                    raise LinkError("The window is too short - give a start and an end at least a few seconds apart (hh:mm:ss).")
                        dur = float(info.get("duration") or 0)
                        full_est = _est_bytes(info)
                        o2 = {}                             # what changes for the download, set on the SAME session (y) below
                        if window:
                            if dur and a >= dur:
                                raise LinkError(f"The window starts at {a / 3600:.2f} h but the stream is only {dur / 3600:.2f} h long.")
                            b = min(b, dur) if dur else b
                            if b - a > max_s:       # (the window's own length; the VOD's length is no reason to refuse it)
                                raise LinkError(f"The window is {(b - a) / 3600:.1f} h - the most this tool downloads at once is {max_s / 3600:.0f} h.")
                            o2["download_ranges"] = yt_dlp.utils.download_range_func(None, [(a, b)])
                            o2["force_keyframes_at_cuts"] = False
                            if yt:                          # YouTube paces one open request: ffmpeg asks in 10 MB pieces (when it can)
                                from studio import ytrange
                                ytrange.section_opts(o2)
                            est = int(full_est * (b - a) / dur) if dur and full_est else int((b - a) * MB_PER_S)
                            res["window"] = [a, b]
                        else:
                            if audio_if_longer and dur and dur > float(audio_if_longer):
                                audio_only = True
                            lim = AUDIO_MAX_S if audio_only else max_s
                            if dur and dur > lim:
                                raise LinkError(f"This stream is {dur / 3600:.1f} h long - the most this tool downloads is {lim / 3600:.0f} h"
                                                + (" (sound only)" if audio_only else " - give a window (from - to) to download only a part") + ".")
                            est = int(dur * 0.02e6) if audio_only else full_est
                        if audio_only and not window:
                            o2["format"] = "bestaudio[ext=m4a]/bestaudio/worstvideo*+bestaudio/worst"
                            res["audio_only"] = True
                        elif not window and not audio_only and info.get("vcodec") == "none" and \
                                not any((f.get("vcodec") or "none") != "none" for f in info.get("requested_formats") or []):
                            raise LinkError("This link has no video (sound only). The Stream Reaper needs the video - upload the video file.")
                        if chat:
                            if yt and (info.get("subtitles") or {}).get("live_chat") and dur and dur > CHAT_MAX_S:
                                print(f"[linkdl] chat replay skipped: this stream is {dur / 3600:.1f} h - its chat takes hundreds of YouTube requests "
                                      f"(the limit is {CHAT_MAX_S / 3600:.0f} h). Upload a chat file instead (a chat downloader export).")
                            elif yt and (info.get("subtitles") or {}).get("live_chat") and _chat_file(base):
                                for k_ in ("writesubtitles", "subtitleslangs"):   # read on an earlier try / send: never again (y.params is o)
                                    y.params.pop(k_, None); o.pop(k_, None)
                                print("[linkdl] chat replay already read (an earlier try) - reusing it")
                            elif yt and (info.get("subtitles") or {}).get("live_chat"):
                                o2.update(writesubtitles=True, subtitleslangs=["live_chat"]); _throttle_chat()
                            else:
                                print("[linkdl] no chat replay at this link (Twitch / Kick have none in yt-dlp) - upload a chat file instead")
                        st["total"] = est
                        free = shutil.disk_usage(d).free
                        if free < est * 1.3 + min_free:
                            raise LinkError(f"Not enough free disk space: this needs about {max(est, 1e8) / 1e9:.1f} GB and only {free / 1e9:.1f} GB are free.")
                        say(0, est, "download", (("window " if window else "sound of " if audio_only else "") + f"{info.get('title') or ''}")[:80])
                        y.params.update(o2)                 # the SAME YoutubeDL session that read the page (a second instance got HTTP 403
                        if "format" in o2:                  # on YouTube media: the format URLs belong to the first session)
                            y.format_selector = y.build_format_selector(o2["format"])
                        if res["audio_only"]:
                            y.params.pop("merge_output_format", None)
                        hb = _Heartbeat(base, est, lk, say)  # section / sound downloads through ffmpeg report no progress: watch the file
                        try:
                            info = y.process_ie_result(info, download=True)
                        except Exception as e:
                            raise _fail_k(e, yt, "stream", more, tried, st, k)
                        finally:
                            hb.stop()
                    _worked(tries, k)
                    _nocookie_worked(st)
                    break
                except _Again:
                    if _nocookie(o, st, tries, k, clients, base, lk, say):
                        continue                            # the same players once more, signed out
                    say(0, 0, "info", "YouTube refused this stream (HTTP 403) - trying another of its players in a few seconds")
                    _again(tries, k, base, lk)
                except _Back:
                    _back(o, st, tries, k, base, lk, say)
                except LinkError as e:
                    if st.get("nock_k") == k:                   # (a check on what the signed-out try was offered - sound only ...):
                        _back(o, st, tries, k, base, lk, say)   # no verdict either - the login back on, the chain goes on
                        continue
                    _failed_tries(k, base, e)
                    raise
        finally:
            _drop(o.get("cookiefile"))
            if st.get("ck_saved"):                          # the login dropped for a signed-out try that worked: its copy goes too
                _drop(st.pop("ck_saved"))
    got = [x.get("filepath") for x in info.get("requested_downloads") or [] if x.get("filepath")]
    got = [f for f in got if os.path.exists(f)] or sorted((f for f in glob.glob(glob.escape(base) + ".dl.*")
                                                           if not f.endswith((".part", ".ytdl", ".json")) and not re.search(r"\.dl\.f[\w-]+\.\w+$", f)),
                                                          key=os.path.getsize, reverse=True)
    cj = [f for f in glob.glob(glob.escape(base) + ".dl.*.json")]
    if cj:
        cdst = os.path.join(d, "chat_raw.json"); os.replace(cj[0], cdst); res["chat"] = cdst
    if not got:
        raise LinkError("The download finished but no file was found - send the link again, or upload the file.")
    src = got[0]
    pr = _probe(src)
    if res["audio_only"]:
        if not pr.get("a"):
            _clean(base)
            raise LinkError("The download has no sound - upload the stream file instead.")
        say(0, 0, "convert", "saving the sound as m4a")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-c:a", "aac", "-b:a", "128k", "-ac", "2", aout], capture_output=True, text=True, errors="replace")
        if r.returncode or not os.path.exists(aout):
            _clean(base)
            raise LinkError("The sound downloaded but could not be saved - upload the file instead. " + (r.stderr or "")[-160:])
        _clean(base)
        res["audio"] = aout; final = aout
    else:
        if not pr.get("v"):
            _clean(base)
            raise LinkError("The download has no video - upload the video file instead.")
        if pr.get("v") not in ("h264", None) or (pr.get("h") or 0) > max_h or (pr.get("a") and pr.get("a") != "aac") or not src.endswith(".mp4"):
            say(0, 0, "convert", f"converting {pr.get('v')} {pr.get('h')}p to h264")
            tmp = base + ".dl.conv.mp4"
            vf = f"scale=-2:'min({max_h},ih)'" if (pr.get("h") or 0) > max_h else "null"
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                                "-pix_fmt", "yuv420p", "-threads", "2", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tmp],
                               capture_output=True, text=True, errors="replace")
            if r.returncode or not os.path.exists(tmp):
                _clean(base)
                raise LinkError("The video downloaded but could not be converted to mp4 - upload the file instead. " + (r.stderr or "")[-160:])
            src = tmp
        os.replace(src, out)
        _clean(base)
        final = out
    mb = os.path.getsize(final) / 1e6
    say(int(mb * 1e6), int(mb * 1e6), "done", "")
    return dict(res, title=(info.get("title") or "")[:200], duration=(res["window"][1] - res["window"][0]) if res["window"] else (info.get("duration") or pr.get("dur")),
                vod_duration=info.get("duration"), uploader=info.get("uploader") or info.get("channel"), url=info.get("webpage_url") or url,
                id=info.get("id"), site=info.get("extractor_key") or info.get("extractor"), mb=round(mb, 1))


def info(url):
    """title / duration / size estimate of a link (one YouTube call under the lock), no download"""
    url, bad = check(url)
    if bad:
        raise LinkError(bad)
    import yt_dlp
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    yt = is_youtube(url)
    if yt:
        _block_check()
        from studio.ytlock import YtLock
        lock = YtLock()
    else:
        _public_host(url)
        lock = _nolock()
    o = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "skip_download": True, "format": _fmt(1080), "socket_timeout": 60}
    with lock, contextlib.ExitStack() as lane:
        if yt:                                             # the cookies copy is made INSIDE the YouTube lock (never beside another job's)
            _block_check()
            lane.enter_context(_lane(f"link lookup ({_ytid(url)})", heavy=False))   # a quick lane (light, wait=0) inside the lock
            _proxy_ok()
            o.update(js_runtimes={"node": {}}, remote_components=["ejs:github"])
            o = _yt_opts(o)                                # the lane's own login or a cookies.txt copy + the lane's proxy (optional)
        try:
            with yt_dlp.YoutubeDL(o) as y:
                i = y.extract_info(url, download=False) or {}
        except Exception as e:
            raise _err(e, yt)
        finally:
            _drop(o.get("cookiefile"))
    return {"title": i.get("title"), "duration": i.get("duration"), "uploader": i.get("uploader"), "type": i.get("_type", "video"),
            "est_mb": round(_est_bytes(i) / 1e6), "live": i.get("live_status")}


if __name__ == "__main__":
    from studio import progress as _progress
    _progress.live_output()                             # every line shows at once, also when the output goes to a log
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "check":
        print(check(a[1]))
    elif len(a) >= 2 and a[0] == "info":
        print(json.dumps(info(a[1]), indent=1, ensure_ascii=False))
    elif len(a) >= 3 and a[0] == "get":
        kw = {}
        if "--window" in a:
            w = a[a.index("--window") + 1].split("-", 1); kw["window"] = (_hms(w[0]), _hms(w[1]))
        if "--audio" in a:
            kw["audio_only"] = True
        print(json.dumps(download(a[1], a[2], progress=lambda d, t, ph, n: print(f"[{ph}] {d / 1e6:.0f}/{t / 1e6:.0f} MB {n}", flush=True), **kw),
                         indent=1, ensure_ascii=False))
    else:
        sys.exit(__doc__)
