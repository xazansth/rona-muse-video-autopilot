# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LIVE CLIP WATCHER - the Twitch source (V5.1, 2026-11-17): a live Twitch channel recorded while it is live, read-only, anonymous.

streamlink 8.6.3 is used as a LIBRARY (pinned exactly in requirements.txt - the hook below depends on its HLS internals; a new version
needs tools/livewatch_selftest.py first): its real Twitch plugin resolves the channel (an anonymous playback token, no login, no
cookies, no browser), its Twitch HLS reader downloads the live playlist + segments and FILTERS THE ADS. One small hook (LiveWriter /
LiveReader, attached per stream instance) sees every segment whole and writes it into our own part files:

  rec/part_00001.ts      whole HLS segments in the source's own container (.mp4 = the fMP4 init + its fragments for fMP4 sources)
  rec/init_00001.mp4     the fMP4 init the part starts with (fMP4 sources only)
  rec/index.jsonl        one line per segment, appended only AFTER its bytes are written and flushed (the index never points at
                         unwritten bytes): {"p", "n", "o", "l", "d", "rt", "pdt", "recv"} (part, media sequence number, byte offset /
                         length in the part, EXTINF, offset in the part = EXTINF cumsum, EXT-X-PROGRAM-DATE-TIME epoch, local
                         receive time)
  rec/parts.json         {"parts": [closed parts: p, file, t0, dur, ext, n, pdt0, pdt1, bytes, q, init, init_len, why, gap_before,
                         probed], "open": the part being written | null}

THE CLOCK ("rec seconds") = the recording without ad breaks / drops: a part's t0 = the sum of the earlier parts' durations (ffprobe's
once a part is closed - what ffmpeg's concat later produces; the EXTINF sum until then); a segment's rec time = t0(part) + rt. Chat and
moments are placed by Twitch's OWN clocks (a message's tmi-sent-ts against the segments' PROGRAM-DATE-TIME: Clock.rec_of_wall), never
by this PC's clock. A segment without PROGRAM-DATE-TIME (not Twitch): the previous one's + its EXTINF, else the receive time - 6 s.

Parts rotate on: the first segment, a reconnect (a new session), a discontinuity, an ad break, a new fMP4 init, a quality change, a
time jump inside a session (segments missed: a "drop"), or PART_S (60 s) of content. A rotation closes the part (its dur is probed by
the watcher's probe thread). Resume after a crash: the open part is cut back to the end of its last indexed segment (the index is
authoritative) and closed with why "crash"; numbering, the clock and the dedupe go on from the files.

Twitch, and YouTube Live (unlocked 2026-11-18 after its real live test - YT_LIVE_UNLOCKED below; RONA_LIVE_YT_OFF=1 locks it again):
a YouTube live (a /live URL, a channel's /@handle/live or /channel/UC.../live, a watch?v= / youtu.be / /live/<id> link of a live
video) through streamlink's own YouTube plugin (8.6.3, anonymous: the watch page + YouTube's player API, no login, no cookies, no API
key of ours) - its HLS live (MPEG-TS, 5 s segments, one PROGRAM-DATE-TIME a playlist, no ads in the playlist) read by streamlink's
GENERIC HLS reader with the same hook as Twitch's. Its page reads (a resolve, a title refresh) hold the studio's YouTube lock
(studio.ytlock: one YouTube session at a time on this PC); the segments, like a viewer's player, do not. A watch started from a
channel follows the channel (a stream it restarts within the grace is the same watch, like Twitch); a watch started from a video
link stays on that video. The "category" of a YouTube watch is the GAME YouTube shows on the video (its box-art chip: "Grand Theft
Auto VI"), never YouTube's own category ("Gaming") - none shown = no category (the GTA rules then read the title). Kick: out (a
developer app / a browser for its bot check). Read-only by construction: no account, no cookies, no token, streamlink's web browser
OFF (a channel that demands Twitch's client-integrity check fails in plain words - we never pass that check with a browser).

yt_live_info(page) = Live now's light check of a YouTube channel (studio.livehunt): its /live page alone - its live video's watch
page when live (isLive, liveBroadcastDetails.isLiveNow + the real startTimestamp), its channel page when not; anything else = unknown.

TEST SEAMS (read only when set; none exists on a member's PC): RONA_LIVE_HLS_URL (a media playlist, "{login}" filled in: the stream is
built from it with TwitchHLSStream's class - the real Twitch HLS parser, ad filter and writer run; no Twitch API at all; a YouTube
watch: streamlink's generic HLSStream), RONA_LIVE_YT_TEST=1 (the tester switch: YouTube Live on while it is locked),
RONA_LIVE_META_FILE (meta JSON {title, category, author, id}, "{login}" filled in, re-read at every refresh), RONA_LIVE_OFFLINE_FILE
(while it exists: offline; "{login}" filled in), RONA_LIVE_NO_STREAMLINK=1 (ready() false), RONA_LIVE_PART_S (part length),
RONA_LIVE_NET_GUARD=1 (net_guard(): every connection but 127.0.0.1 / ::1 refused and written to live/net_refused.txt)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import bisect, json, logging, os, random, re, socket, threading, time

PIN = "8.6.3"
PART_S = 60.0
RESERVED = {"directory", "settings", "subscriptions", "inventory", "wallet", "drops", "p", "search", "downloads", "jobs", "turbo",
            "prime", "store", "friends", "messages", "payments", "popout", "embed", "moderator", "broadcast", "u", "videos", "clip",
            "clips", "following", "login", "signup", "logout", "team", "event", "collections", "user", "dashboard", "products",
            "privacy", "terms", "legal", "help", "creatorcamp", "bits", "partners", "ads", "safety", "security", "redeem", "giftcard",
            "activate", "notifications", "explore", "directory_following"}
QUALITY = {"720p60": ["720p60", "720p", "best"], "480p": ["480p", "lower", "worst"], "best": ["best"],
           "1080p60": ["1080p60", "1080p", "720p60", "best"]}
TARGET = {"720p60": (720, 60), "480p": (480, 30), "best": (1080, 60), "1080p60": (1080, 60)}   # (height, fps) each quality asks for
SYNONYMS = ("best", "worst", "best-unfiltered", "worst-unfiltered")                          # streamlink's own names for a variant
GB_HOUR = {"480p": 0.7, "720p60": 1.6, "best": 3.5, "1080p60": 3.2}   # the page's size estimate until the measured kbps is known
BACKOFF = (2, 5, 10, 20, 30)                                   # s between video reconnects (+-20 %)
LOG = logging.getLogger("rona.livesrc")
YT_LIVE_UNLOCKED = True         # YouTube Live: ON for every member (2026-11-18, the owner's OK after its real live test: 3 GTA 6
#                                 lives watched at once, 21-30 min each - rona-admin status/2026-11-18-youtube-live-watch.md)
YT_TEST_ENV = "RONA_LIVE_YT_TEST"   # =1: the tester switch (a test PC / the suites) - YouTube watches on even when locked
YT_OFF_ENV = "RONA_LIVE_YT_OFF"     # =1: the kill switch - YouTube Live locked again on this PC (the suites' locked checks; support,
#                                   if YouTube ever breaks it: the cards say "coming soon" again, Twitch goes on)
SITES = ("twitch", "youtube")


def yt_unlocked():
    """YouTube Live may be watched: unlocked for everyone, or the tester switch is on - never under the kill switch"""
    if os.environ.get(YT_OFF_ENV) == "1":
        return False
    return bool(YT_LIVE_UNLOCKED) or os.environ.get(YT_TEST_ENV) == "1"


class Offline(Exception):
    """the channel is not live (no streams)"""


class SourceError(Exception):
    """the channel could not be read: .code (integrity | error | gone) + plain words"""
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def part_s():
    try:
        return max(2.0, float(os.environ.get("RONA_LIVE_PART_S") or PART_S))
    except ValueError:
        return PART_S


def _seam(name, login=""):
    v = os.environ.get(name)
    return v.replace("{login}", login or "") if v else None


# ------------------------------------------------------------------------------------------------ the channel the member typed
_LOGIN = re.compile(r"[A-Za-z0-9_]{3,25}")


def parse_channel(text):
    """what the member typed -> (login, None) | (None, code). Accepts "name", "@name", "twitch.tv/name", "https://www.twitch.tv/name",
    m. / www. hosts, a trailing slash or ?query. Codes: empty, vod_link (a past broadcast / a clip: Paste a link takes those),
    kick, youtube, not_twitch (another site), bad_name (not a Twitch login: a Twitch page that is no channel, wrong characters)"""
    s = (text or "").strip()
    if not s:
        return None, "empty"
    s = s.strip("<>\"' ")
    low = s.lower()
    if re.match(r"^(https?://)?([\w-]+\.)*(kick\.com)(/|$)", low):
        return None, "kick"
    if re.match(r"^(https?://)?([\w-]+\.)*(youtube\.com|youtu\.be)(/|$)", low):
        return None, "youtube"
    m = re.match(r"^(?:https?://)?((?:[\w-]+\.)*[\w-]+\.[a-z]{2,})(/[^?#]*)?(?:[?#].*)?$", low)
    if m:
        host, path = m.group(1), (m.group(2) or "/")
        if not (host == "twitch.tv" or host.endswith(".twitch.tv")):
            return None, "not_twitch"
        if host.startswith("clips."):
            return None, "vod_link"
        bits = [b for b in path.split("/") if b]
        if not bits:
            return None, "bad_name"
        if bits[0] in ("videos", "clip", "clips") or (len(bits) > 1 and bits[1] in ("v", "video", "videos", "clip", "clips")):
            return None, "vod_link"
        if host not in ("twitch.tv", "www.twitch.tv", "m.twitch.tv", "go.twitch.tv"):
            return None, "bad_name"
        name = bits[0]
        if len(bits) > 1 and bits[1] not in ("", "about", "schedule", "home", "chat"):
            return None, "bad_name"
    else:
        name = s.lstrip("@")
        if "/" in name or " " in name:
            return None, "bad_name"
    if not _LOGIN.fullmatch(name) or name.lower() in RESERVED:
        return None, "bad_name"
    return name.lower(), None


_YT_ID = re.compile(r"[A-Za-z0-9_-]{11}")
_YT_HANDLE = re.compile(r"@[A-Za-z0-9._-]{3,30}")
_YT_UC = re.compile(r"UC[A-Za-z0-9_-]{22}")


def parse_youtube(text):
    """a YouTube live link -> (key, None) | (None, code). key = "@handle" (a channel: youtube.com/@name, /@name/live, /@name/streams),
    "UC..." (youtube.com/channel/UC.../live) or "v:<id>" (a video: watch?v=, youtu.be/, /live/<id>, /shorts/ refused, an /embed/<id>).
    Codes: bad_name (a YouTube page that is no channel / video: a playlist, a search, /results, /c/ or /user/ names), clip
    (youtube.com/clip/: a clip is no live)"""
    s = (text or "").strip().strip("<>\"' ")
    m = re.match(r"^(?:https?://)?((?:[\w-]+\.)*(?:youtube\.com|youtu\.be))(/[^?#]*)?(\?[^#]*)?(?:#.*)?$", s, re.I)
    if not m:
        return None, "bad_name"
    host, path, query = m.group(1).lower(), m.group(2) or "/", m.group(3) or ""
    bits = [b for b in path.split("/") if b]
    if host.endswith("youtu.be"):
        return (f"v:{bits[0]}", None) if bits and _YT_ID.fullmatch(bits[0]) else (None, "bad_name")
    if host.startswith("music."):
        return None, "bad_name"
    if bits[:1] == ["watch"]:
        v = re.search(r"(?:^\?|&)v=([A-Za-z0-9_-]{11})(?:&|$)", query)
        return (f"v:{v.group(1)}", None) if v else (None, "bad_name")
    if bits[:1] in (["live"], ["embed"]) and len(bits) >= 2 and _YT_ID.fullmatch(bits[1]):
        return f"v:{bits[1]}", None
    if bits[:1] == ["clip"]:
        return None, "clip"
    if bits and _YT_HANDLE.fullmatch(bits[0]) and (len(bits) == 1 or bits[1] in ("live", "streams", "featured", "videos")):
        return bits[0].lower(), None
    if len(bits) >= 2 and bits[0] == "channel" and _YT_UC.fullmatch(bits[1]) and (len(bits) == 2 or bits[2] in ("live", "streams")):
        return bits[1], None
    return None, "bad_name"


def parse_source(text):
    """what the member typed -> (site, key, None) | (None, None, code): a Twitch channel (parse_channel - its codes), or a YouTube
    live (parse_youtube) - code "youtube_locked" while YouTube Live is locked (yt_unlocked() false: the page shows "coming soon")"""
    key, code = parse_channel(text)
    if key:
        return "twitch", key, None
    if code != "youtube":
        return None, None, code
    if not yt_unlocked():
        return None, None, "youtube_locked"
    key, code = parse_youtube(text)
    return ("youtube", key, None) if key else (None, None, code)


def channel_url(login, site="twitch"):
    """the page a watch reads: Twitch's channel, or a YouTube channel's /live page (a video key: its watch page)"""
    if site != "youtube":
        return f"https://www.twitch.tv/{login}"
    k = str(login or "")
    if k.startswith("v:"):
        return f"https://www.youtube.com/watch?v={k[2:]}"
    if k.startswith("UC"):
        return f"https://www.youtube.com/channel/{k}/live"
    return f"https://www.youtube.com/{k if k.startswith('@') else '@' + k}/live"


# ------------------------------------------------------------------------------------------------ streamlink: ready, session, resolve
def _streamlink():
    """THE way this module imports streamlink (every function below calls it before its own streamlink import) -> the streamlink
    package. studio.urlorder.ensure() first: yt-dlp's urllib3 patch goes BEFORE streamlink's, and a process that loaded them the
    other way round is repaired (2026-11-17: streamlink first + a later yt-dlp import = every requests call of the process failed
    with "object has no attribute 'sub'" - Live now, cloud render, photo downloads ... until a restart). No other module imports
    streamlink (tools/urlorder_selftest.py checks it)"""
    try:
        from studio import urlorder
        urlorder.ensure()
    except Exception:                                     # noqa: BLE001 - never a blocker (ensure() itself never raises)
        pass
    import streamlink
    return streamlink


def ready(site="twitch"):
    """(True, "") when the pinned streamlink and the classes the hook needs are here; else (False, plain words)"""
    if site == "youtube":
        ok, why = ready("twitch")                         # (the same pinned streamlink: its generic HLS classes + its YouTube plugin)
        if not ok:
            return ok, why
        if not yt_unlocked():
            return False, "YouTube lives cannot be watched yet - coming soon"
        try:
            _streamlink()                                 # (this function's own guard: yt-dlp's urllib3 patch first - studio.urlorder)
            with _PLUGIN_LOCK:
                from streamlink.plugins import youtube as YT
                from streamlink.stream.hls import hls as H
        except Exception:                                 # noqa: BLE001
            return False, f"the live watcher needs streamlink {PIN} - tell Claude: update (it installs what the studio needs)"
        if not (hasattr(YT.YouTube, "_get_res") and hasattr(H.HLSStreamWriter, "_write_plain") and hasattr(H, "HLSStreamReader")):
            return False, f"the live watcher needs streamlink {PIN} (its YouTube plugin changed) - tell Claude: update"
        return True, ""
    if os.environ.get("RONA_LIVE_NO_STREAMLINK") == "1":
        return False, "the live watcher needs streamlink 8.6.3 - tell Claude: update (it installs what the studio needs)"
    try:
        streamlink = _streamlink()
        from streamlink.plugins import twitch as TW
        from streamlink.stream.hls import hls as H
    except Exception:                                     # noqa: BLE001
        return False, "the live watcher needs streamlink 8.6.3 - tell Claude: update (it installs what the studio needs)"
    if getattr(streamlink, "__version__", "") != PIN:
        return False, (f"the live watcher needs streamlink {PIN} (this PC has {getattr(streamlink, '__version__', '?')}) - tell "
                       f"Claude: update")
    need = [hasattr(TW, "TwitchHLSStreamReader"), hasattr(TW, "TwitchHLSStreamWriter"), hasattr(TW, "TwitchHLSStream"),
            hasattr(TW.TwitchHLSStreamWriter, "write"), hasattr(TW.TwitchHLSStreamWriter, "should_filter_segment"),
            hasattr(H.HLSStreamWriter, "_write_plain"), hasattr(H.HLSStreamWriter, "_write_decrypt")]
    if not all(need):
        return False, f"the live watcher needs streamlink {PIN} (its HLS writer changed) - tell Claude: update"
    return True, ""


def session():
    """a streamlink session for one watch: never a browser, no cookies / proxy / API headers / OAuth (never the member's account)"""
    s = _streamlink().Streamlink(plugins_lazy=True)
    for k, v in (("webbrowser", False), ("no-plugin-cache", True), ("hls-live-edge", 3), ("hls-live-restart", True),
                 ("stream-segment-threads", 1), ("stream-segment-attempts", 3), ("stream-segment-timeout", 10.0),
                 ("stream-timeout", 60.0), ("http-timeout", 20.0), ("ringbuffer-size", 16 * 1024 * 1024)):
        s.set_option(k, v)
    return s


# streamlink's lazy plugin loader puts a NEW, EMPTY module into sys.modules["streamlink.plugins.twitch"] and only then runs it - once
# per session. A thread importing from that module meanwhile gets "cannot import name 'TwitchHLSStream'" (2026-11-17 live test: the
# recorder's resolve() and the title thread's new session at the first connect). Every plugin load / import of ours holds this lock,
# and a watch makes ONE session, warmed (its plugin loaded) before its threads start
_PLUGIN_LOCK = threading.RLock()


def warm(sess, login="", site="twitch"):
    """the site's plugin loaded into this session ONCE, before any thread uses it (no request: the URL is only matched) -> sess"""
    _streamlink()
    with _PLUGIN_LOCK:
        try:
            if site == "youtube":
                sess.resolve_url_no_redirect(channel_url(login or "@youtube", "youtube"))
                import streamlink.plugins.youtube             # noqa: F401
            else:
                sess.resolve_url_no_redirect(channel_url(login or "twitch"))
                import streamlink.plugins.twitch              # noqa: F401
        except Exception as e:                                # noqa: BLE001 - resolve() says what is wrong, in plain words
            LOG.warning("the %s plugin was not loaded ahead: %s", site, e)
    return sess


def _said(e, n=160):
    """an exception's words for live.log: one line, masked (no signed URL, token or IP)"""
    from studio import livescrub
    return livescrub.scrub(e)[:n]


def _height(name):
    m = re.fullmatch(r"(\d{3,4})p(\d{2,3})?(?:_alt\d?)?", str(name or ""))
    return (int(m.group(1)), int(m.group(2) or 30)) if m else None


def _videos(names):
    """the names of real video variants - Twitch's own ("720p60", "480p30", "720p60_alt", "chunked" = the source of a channel without
    transcodes) - never audio_only, never streamlink's best / worst synonyms, never a portrait variant ("854p30_portrait": Twitch's
    dual format - streamlink keeps it out of best / worst too; once resolve() gave it its size, pick() took it for the watch)"""
    return [n for n in names if n not in SYNONYMS and not str(n).startswith("audio") and not str(n).endswith("_portrait")]


def pick(names, quality, sizes=None):
    """the stream name to record from the names Twitch offers: the quality's list in order; "best" never above 1080p60. A wanted
    size matches by its HEIGHT, then its frame rate ("480p" = 480 lines at 30 fps): streamlink 8.6.3 names Twitch's variants by
    their STABLE-VARIANT-ID, which may carry the frame rate ("480p30") - an exact-name match fell through to "worst" (160p).
    sizes = {name: "1080p60"} for variants whose name carries no size (Twitch's source "chunked": resolve() reads its size from the
    playlist) - so the source counts at its own size. "lower" = the closest lower quality (480p missing: 360p, never 160p while
    360p is there). Nothing of the list offered (the 2026-11-17 verifier: a LIVE channel without transcodes offers only its source
    "chunked" + audio_only - this returned None, the watch waited out its grace as if the stream were offline and ended "Nothing was
    recorded"): the closest lower quality, then streamlink's own "best" (the source; resolve() names the variant behind it). Never
    audio_only for video: None only when the channel offers no video at all"""
    sizes = sizes or {}

    def hgt(n):
        return _height(n) or _height(sizes.get(n))
    vids = _videos(names)
    sized = [n for n in vids if hgt(n)]
    tgt = TARGET.get(quality) or TARGET["720p60"]
    for want in QUALITY.get(quality) or QUALITY["720p60"]:
        if want == "best":
            ok = [n for n in sized if hgt(n)[0] <= 1080]
            if ok:
                return max(ok, key=hgt)
        elif want == "lower":
            lo = [n for n in sized if hgt(n)[0] < tgt[0]]
            if lo:
                return max(lo, key=hgt)
        elif want == "worst":
            if sized:
                return min(sized, key=hgt)
        elif want in vids:
            return want
        else:
            hw = _height(want)
            same = [n for n in sized if hw and hgt(n)[0] == hw[0]]
            if same:                                      # (the frame rate asked for first, else the nearest; the plain name first)
                return min(same, key=lambda n: (abs(hgt(n)[1] - hw[1]), n != f"{hw[0]}p{hw[1]}", n))
    lo = [n for n in sized if hgt(n)[0] <= tgt[0]]
    if lo:
        return max(lo, key=hgt)                           # (the closest lower quality)
    if vids and "best" in names:
        return "best"                                     # (streamlink's own best: the source, or a size above 1080p60)
    return max(vids, key=lambda n: hgt(n) or (0, 0)) if vids else None


def quality_note(quality, got, px=None):
    """plain words (live.log + status, English) when the variant recorded is not the quality the member chose -> str | None.
    got = the variant's name, px = its own size + frame rate from Twitch's playlist ("1080p60" - a source named "chunked" has no
    size in its name)"""
    h = _height(got) or _height(px)
    tgt = TARGET.get(quality) or TARGET["720p60"]
    if h and (h[0] <= 1080 if quality == "best" else (h[0] == tgt[0] and (quality == "480p" or h[1] == tgt[1]))):
        return None
    if quality == "best":
        return "this channel offers only its source - recording it" if not _height(got) else \
            f"this channel offers nothing up to 1080p60 - recording {got} instead"
    return f"this channel offers no {quality} - recording " + (f"{got} instead" if _height(got) else "its source instead")


def _px(stream, name=None):
    """the size + frame rate of the variant a stream reads ("1080p60"), from Twitch's multivariant playlist -> str | None (its
    playlist: the one with the stream's URL - of two with the same URL, the one named like the variant)"""
    try:
        url = (getattr(stream, "args", None) or {}).get("url")
        pls = [pl for pl in getattr(getattr(stream, "multivariant", None), "playlists", None) or [] if not pl.is_iframe and pl.uri == url]
        pl = next((p for p in pls if name and str(p.get_name() or "").lower() == name), pls[0] if pls else None)
        return pl.get_name_pixels(with_framerate=True) if pl else None
    except Exception:                                     # noqa: BLE001 - a label only, never a blocker
        return None


def _meta_file(login):
    f = _seam("RONA_LIVE_META_FILE", login)
    if not f:
        return None
    try:
        d = json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    return {k: d.get(k) for k in ("id", "title", "author", "category")}


def yt_game(html):
    """the game YouTube shows on a video's page (its box-art chip: "Grand Theft Auto VI") from the page's ytInitialData -> str | None.
    Never YouTube's own category ("Gaming"): that is no game"""
    m = re.search(r"var\s+ytInitialData\s*=\s*({.*?})\s*;\s*</script>", html or "", re.DOTALL)
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
    except ValueError:
        return None
    stack = [data]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            r = x.get("richMetadataRenderer")
            if isinstance(r, dict) and "BOX_ART" in str(r.get("style") or ""):
                t = r.get("title") or {}
                txt = t.get("simpleText") or "".join(str(u.get("text") or "") for u in t.get("runs") or [] if isinstance(u, dict))
                if txt.strip():
                    return txt.strip()
            stack.extend(x.values())
        elif isinstance(x, list):
            stack.extend(x)
    return None


_YT_PR = re.compile(r"var\s+ytInitialPlayerResponse\s*=\s*({.*?});\s*var\s+\w+\s*=", re.DOTALL)   # (streamlink 8.6.3's own pattern)
_YT_CANON = re.compile(r'<link\s+rel="canonical"\s+href="([^"]+)"')


def _iso_ts(v):
    try:
        import datetime as _dt
        return _dt.datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return None


def yt_live_info(html):
    """a YouTube channel's /live page (or a video's watch page), as a logged-out viewer gets it -> {"live": True | False | None, "id",
    "title", "author", "category", "start"}. Read on the real pages (2026-11-18): a channel live now answers its live video's watch
    page (canonical watch?v=, ytInitialPlayerResponse: videoDetails.isLive + microformat liveBroadcastDetails {isLiveNow,
    startTimestamp}); a channel that is not live answers its own channel page (canonical /channel/UC..., no player response).
    live True = playing live now (isLive, not upcoming, isLiveNow not false, playability OK); False = the channel's page, or a video
    that is not live now (upcoming, ended, a sign-in wall: the watcher never signs in); None = neither (a consent / bot-check page, a
    change of YouTube's pages) - never "offline". category = the game chip (yt_game), never YouTube's own "Gaming"; start = the
    broadcast's real start (epoch s) | None"""
    out = {"live": None, "id": None, "title": None, "author": None, "category": None, "start": None}
    html = html or ""
    m = _YT_PR.search(html)
    if m:
        try:
            pr = json.loads(m.group(1))
        except ValueError:
            pr = None
        if isinstance(pr, dict):
            vd = pr.get("videoDetails") if isinstance(pr.get("videoDetails"), dict) else {}
            ps = pr.get("playabilityStatus") if isinstance(pr.get("playabilityStatus"), dict) else {}
            mf = ((pr.get("microformat") or {}).get("playerMicroformatRenderer") or {}) if isinstance(pr.get("microformat"), dict) else {}
            lb = mf.get("liveBroadcastDetails") if isinstance(mf.get("liveBroadcastDetails"), dict) else {}
            vid = vd.get("videoId") if isinstance(vd.get("videoId"), str) and re.fullmatch(r"[A-Za-z0-9_-]{11}", vd["videoId"]) else None
            if vid:
                live = bool(vd.get("isLive")) and not vd.get("isUpcoming") and lb.get("isLiveNow") is not False \
                    and ps.get("status") == "OK"
                out.update(live=live, id=vid, title=str(vd.get("title") or "")[:200] or None,
                           author=str(vd.get("author") or "")[:80] or None, category=yt_game(html) if live else None,
                           start=_iso_ts(lb.get("startTimestamp")) if live else None)
                return out
    c = _YT_CANON.search(html)
    if c and re.match(r"https://www\.youtube\.com/(channel/UC[A-Za-z0-9_-]{22}|@[^/?#\"]+)/?$", c.group(1)) and "ytInitialData" in html:
        out["live"] = False                               # (the channel's own page: nothing live on it now)
    return out


def _yt_plugin():
    """streamlink's YouTube plugin with ONE change: the page it read is kept (rona_res) - the game chip comes from it, no 2nd read"""
    if "yt" in _HOOK:
        return _HOOK["yt"]
    _streamlink()
    with _PLUGIN_LOCK:
        from streamlink.plugins.youtube import YouTube

    class LiveYouTube(YouTube):
        def _get_res(self, url):
            res = super()._get_res(url)
            self.rona_res = res
            return res
    _HOOK["yt"] = LiveYouTube
    return LiveYouTube


def _resolve_yt(sess, key, quality):
    """resolve() of a YouTube live: the page + the player API under the YouTube lock (one session at a time on this PC) -> the same
    tuple; Offline when the channel / video is not live now (offline, upcoming, ended: no HLS live), SourceError for a page that
    needs a login (age / members-only / private) or is gone"""
    _streamlink()                                         # (yt-dlp's urllib3 patch before streamlink's - studio.urlorder)
    from streamlink.exceptions import NoStreamsError, PluginError
    from streamlink.stream.hls import HLSStream
    from studio.ytlock import YtLock
    try:
        with YtLock():
            plugin = _yt_plugin()(sess, channel_url(key, "youtube"))
            streams = plugin.streams() or {}
            html = getattr(getattr(plugin, "rona_res", None), "text", "") or ""
    except NoStreamsError:
        raise Offline() from None
    except PluginError as e:
        low = str(e).lower()
        if any(w in low for w in ("sign in", "login", "members", "private", "age", "protected")):
            raise SourceError("integrity", "YouTube asks for a sign-in to watch this live (age-restricted, members-only or private) "
                                           "- the watcher never signs in, so it cannot be watched live") from None
        if any(w in low for w in ("not available", "unavailable", "removed", "does not exist", "terminated")):
            raise SourceError("gone", "this YouTube video or channel is not available") from None
        raise SourceError("error", f"YouTube did not answer for this live ({_said(e, 120)})") from None
    hls = {n: s for n, s in streams.items() if isinstance(s, HLSStream)}
    if not hls:
        raise Offline()                                   # (not live now: offline, upcoming, or the live ended - a VOD has no HLS live)
    name = pick(list(hls), quality)
    if not name:
        raise Offline()
    real = name if name not in SYNONYMS else next((n for n in hls if n not in SYNONYMS and hls[n] is hls[name]), name)
    px = _px(hls[name], real) or (real if _height(real) else None)
    meta = {}
    for k in ("id", "title", "author"):
        try:
            meta[k] = getattr(plugin, f"get_{k}")()
        except Exception:                                 # noqa: BLE001 - metadata is a help, never a blocker
            meta[k] = None
    meta["category"] = yt_game(html)                      # (the game on the video, never YouTube's "Gaming")
    return hls[name], real, meta, {"px": px, "note": quality_note(quality, real, px)}


def resolve(sess, login, quality, site="twitch"):
    """-> (stream, variant name, meta {id, title, author, category}, how {px, note}); raises Offline / SourceError. The variant
    name is the real one ("chunked" when streamlink's best stands for the source); how.px = its size + frame rate from Twitch's
    playlist, how.note = plain words when it is not the quality chosen (None when it is). The test seams replace the Twitch API
    with a fake playlist (the real Twitch HLS classes still read it; a YouTube watch: streamlink's generic HLS classes)"""
    _streamlink()
    from streamlink.exceptions import NoPluginError, NoStreamsError, PluginError
    with _PLUGIN_LOCK:                                    # (never while another session's lazy loader holds the module half made)
        from streamlink.plugins.twitch import TwitchHLSStream
    off = _seam("RONA_LIVE_OFFLINE_FILE", login)
    if off and os.path.exists(off):
        raise Offline()
    url = _seam("RONA_LIVE_HLS_URL", login)
    if url:
        if site == "youtube":
            from streamlink.stream.hls import HLSStream
            return HLSStream(sess, url), "test", _meta_file(login) or {}, {"px": None, "note": None}
        return TwitchHLSStream(sess, url), "test", _meta_file(login) or {}, {"px": None, "note": None}
    if site == "youtube":
        return _resolve_yt(sess, login, quality)
    try:
        with _PLUGIN_LOCK:
            _, cls, url = sess.resolve_url_no_redirect(channel_url(login))
        plugin = cls(sess, url, options={"low-latency": False, "supported-codecs": ["h264"], "api-header": None,
                                         "access-token-param": None, "force-client-integrity": False,
                                         "purge-client-integrity": False})
        streams = plugin.streams()
    except NoStreamsError:
        raise Offline() from None
    except NoPluginError:
        raise SourceError("gone", "this is not a Twitch channel the watcher can read") from None
    except PluginError as e:
        low = str(e).lower()
        if "integrity" in low or "unauthorized" in low or "forbidden" in low:
            raise SourceError("integrity", "Twitch asks for a browser check on this channel - the watcher never runs a browser to "
                                           "pass it, so this channel cannot be watched live") from None
        raise SourceError("error", f"Twitch did not answer for this channel ({_said(e, 120)})") from None
    if not streams:
        raise Offline()
    audio = streams.get("audio_only")                     # (a best / worst that stands for the sound only is never picked for video)
    sizes = {n: _px(s, n) for n, s in streams.items() if n in _videos([n]) and not _height(n)}   # (the source: its size from the playlist)
    name = pick([n for n in streams if not (n in SYNONYMS and audio is not None and streams[n] is audio)], quality, sizes)
    if not name:
        raise Offline()                                   # (no video at all: waited for like an offline stream)
    real = name if name not in SYNONYMS else next((n for n in streams if n not in SYNONYMS and streams[n] is streams[name]), name)
    px = _px(streams[name], real)
    meta = {}
    for k in ("id", "title", "author", "category"):
        try:
            meta[k] = getattr(plugin, f"get_{k}")()
        except Exception:                                 # noqa: BLE001 - metadata is a help, never a blocker
            meta[k] = None
    return streams[name], real, meta, {"px": px, "note": quality_note(quality, real, px)}


def meta_refresh(sess, login, site="twitch"):
    """the channel's title / category now (a new plugin instance: GQL inside streamlink, errors -> None; YouTube: the page + player
    API again under the YouTube lock - its game chip as the category)"""
    m = _meta_file(login)
    if m is not None or _seam("RONA_LIVE_HLS_URL", login):
        return m or {}
    if site == "youtube":
        try:
            return _resolve_yt(sess, login, "480p")[2]
        except Exception:                                 # noqa: BLE001 - offline / an error: no title this time
            return {}
    try:
        with _PLUGIN_LOCK:
            _, cls, url = sess.resolve_url_no_redirect(channel_url(login))
        plugin = cls(sess, url, options={"low-latency": False, "supported-codecs": ["h264"]})
        return {k: getattr(plugin, f"get_{k}")() for k in ("id", "title", "author", "category")}
    except Exception:                                     # noqa: BLE001
        return {}


# ------------------------------------------------------------------------------------------------ the hook (verified on 8.6.3)
_HOOK = {}


def hook_classes():
    """(LiveWriter, LiveReader): Twitch's own writer / reader with ONE change - every segment (and every fMP4 map) is handed WHOLE to
    the stream's rona_sink (begin / data / end with success, ad for a filtered ad segment). 8.6.3: HLSStreamWriter.put() queues
    (segment, future, is_map) - the map goes through write() with data[0] True; _write_plain / _write_decrypt return the success
    that _write() swallows (a download that broke mid-segment -> end(ok=False): its bytes are cut off again). The tee on the ring
    buffer keeps streamlink's own buffer intact (pause / resume over ads, its read timeout)."""
    return _hook("twitch")


def _hook(site):
    """(LiveWriter, LiveReader) on the site's own HLS classes - Twitch's (its ad filter) or streamlink's generic ones (YouTube: no
    ads in its live playlist; should_filter_segment is the generic one, never true for us)"""
    if site in _HOOK:
        return _HOOK[site]
    _streamlink()
    with _PLUGIN_LOCK:
        if site == "youtube":
            from streamlink.stream.hls.hls import HLSStreamReader as BaseReader, HLSStreamWriter as BaseWriter
        else:
            from streamlink.plugins.twitch import TwitchHLSStreamReader as BaseReader, TwitchHLSStreamWriter as BaseWriter

    class LiveWriter(BaseWriter):
        def _write_plain(self, segment, response):
            ok = super()._write_plain(segment, response)
            self.rona_ok = ok
            return ok

        def _write_decrypt(self, segment, response, key):
            ok = super()._write_decrypt(segment, response, key)
            self.rona_ok = ok
            return ok

        def write(self, segment, result, *data):
            sink = self.reader.rona_sink
            is_map = bool(data and data[0])
            if self.should_filter_segment(segment):
                try:
                    sink.ad(segment, is_map)
                except Exception as e:                    # noqa: BLE001
                    LOG.warning("ad note failed: %s", e)
                return super().write(segment, result, *data)
            self.rona_ok = False
            sink.begin(segment, is_map)
            try:
                return super().write(segment, result, *data)
            finally:
                sink.end(segment, is_map, bool(self.rona_ok))

    class LiveReader(BaseReader):
        __writer__ = LiveWriter

        def __init__(self, stream, *a, **k):
            self.rona_sink = stream.rona_sink               # set BEFORE open(): the writer thread starts inside open()
            super().__init__(stream, *a, **k)
            orig, sink = self.buffer.write, self.rona_sink

            def tee(chunk):
                sink.data(chunk)
                return orig(chunk)
            self.buffer.write = tee

    _HOOK[site] = (LiveWriter, LiveReader)
    return LiveWriter, LiveReader


def attach(stream, sink, site="twitch"):
    """the hook on ONE stream instance (dunder names are not mangled: HLSStream.open() reads self.__reader__)"""
    _, reader = _hook(site)
    stream.rona_sink = sink
    stream.__reader__ = reader
    return stream


# ------------------------------------------------------------------------------------------------ small file helpers
def _rj(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def wj(p, obj):
    """JSON written whole (temp + rename; a reader holding the old file open on Windows: tried again)"""
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.{threading.get_ident() % 100000}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    for i in range(40):
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            time.sleep(0.05)
    os.replace(tmp, p)


def ensure_nl(path):
    """an append-only JSON-lines file (rec/index.jsonl, chat_live.jsonl) whose last line was cut - a power loss / a blue screen in the
    middle of a write - gets its "\\n" back before the next append: else the next line is glued onto the cut one and BOTH are lost
    (and every later chat tombstone {"drop": k} points one message off). The cut line stays a line of its own that readers skip"""
    try:
        with open(path, "rb+") as fh:
            fh.seek(0, os.SEEK_END)
            if not fh.tell():
                return
            fh.seek(-1, os.SEEK_END)
            if fh.read(1) != b"\n":
                fh.seek(0, os.SEEK_END)
                fh.write(b"\n")
    except OSError:
        pass


def read_index(rec_dir):
    """rec/index.jsonl -> [lines] (a half-written last line skipped)"""
    out = []
    try:
        with open(os.path.join(rec_dir, "index.jsonl"), encoding="utf-8") as fh:
            for ln in fh:
                try:
                    d = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(d, dict) and "p" in d and "o" in d and "l" in d:
                    out.append(d)
    except OSError:
        pass
    return out


# ------------------------------------------------------------------------------------------------ the clock
class Clock:
    """rec seconds <-> Twitch wall time over the index + the parts' durations. Built live by PartWriter, or from disk (load())"""

    def __init__(self):
        self.segs = []                                    # index lines in order
        self.pdts = []                                    # their pdt (sorted: the PDT dedupe keeps it increasing)
        self.dur = {}                                     # part -> its duration (ffprobe's, else the EXTINF sum)
        self.order = []                                   # part numbers in order
        self.final = set()                                # closed parts (their dur is set, never grown by a segment)
        self._t0 = None

    @classmethod
    def load(cls, rec_dir):
        c = cls()
        pj = _rj(os.path.join(rec_dir, "parts.json"), {}) or {}
        for e in pj.get("parts") or []:
            c.set_part(e["p"], float(e.get("dur") or e.get("ext") or 0))
        for ln in read_index(rec_dir):
            c.add(ln)
        return c

    def set_part(self, p, dur, final=True):
        if p not in self.dur:
            self.order.append(p)
        self.dur[p] = float(dur)
        if final:
            self.final.add(p)
        self._t0 = None

    def drop_part(self, p):
        self.order = [q for q in self.order if q != p]
        self.dur.pop(p, None)
        self.final.discard(p)
        self._t0 = None

    def add(self, ln):
        if self.pdts and ln["pdt"] <= self.pdts[-1]:
            return
        self.segs.append(ln)
        self.pdts.append(ln["pdt"])
        if ln["p"] not in self.dur:
            self.order.append(ln["p"])
            self.dur[ln["p"]] = 0.0
        if ln["p"] not in self.final:                     # the open part grows with its segments
            self.dur[ln["p"]] = max(self.dur[ln["p"]], ln["rt"] + ln["d"])
        self._t0 = None

    def t0(self, p):
        if self._t0 is None:
            acc, m = 0.0, {}
            for q in self.order:
                m[q] = acc
                acc += self.dur.get(q, 0.0)
            self._t0 = m
        return self._t0.get(p, 0.0)

    def seg_rec(self, s):
        return self.t0(s["p"]) + s["rt"]

    def length(self):
        if not self.segs:
            return 0.0
        s = self.segs[-1]
        return self.seg_rec(s) + s["d"]

    def rec_of_wall(self, w):
        """Twitch wall time -> (rec seconds, flag): flag None (inside), "gap" (an ad break / a drop: the next segment's start),
        "before" (None), "after" (extrapolated - for the live display only)"""
        if not self.segs or w is None:
            return None, "before"
        i = bisect.bisect_right(self.pdts, w) - 1
        if i < 0:
            return None, "before"
        s = self.segs[i]
        end = s["pdt"] + s["d"]
        if w < end:
            return self.seg_rec(s) + (w - s["pdt"]), None
        if i == len(self.segs) - 1:
            return self.seg_rec(s) + s["d"] + (w - end), "after"
        nx = self.segs[i + 1]
        if nx["pdt"] - end <= 0.5:                        # (no real gap: PDT rounding between two segments)
            return min(self.seg_rec(s) + s["d"] + (w - end), self.seg_rec(nx)), None
        return self.seg_rec(nx), "gap"

    def wall_of_rec(self, t):
        """rec seconds -> Twitch wall time (None before the first segment)"""
        if not self.segs:
            return None
        recs = [self.seg_rec(s) for s in self.segs]
        i = bisect.bisect_right(recs, t) - 1
        if i < 0:
            return None
        s = self.segs[i]
        return s["pdt"] + (t - recs[i])

    def gaps(self, parts):
        """[[rec t, seconds, "ad" | "drop"]] from the parts' gap_before"""
        out = []
        for e in parts:
            g = e.get("gap_before") or [0.0, None]
            if g and g[1] and g[0] > 0.5:
                out.append([round(self.t0(e["p"]), 2), round(float(g[0]), 1), g[1]])
        return out


# ------------------------------------------------------------------------------------------------ the part writer (the sink)
class PartWriter:
    """the sink the hook writes into (streamlink's writer thread calls begin / data / end / ad; plain file I/O only). on_close(entry):
    a part was closed (the probe thread takes it); on_segment(line): a segment is indexed (the cutter may wait on it)"""

    def __init__(self, rec_dir, on_close=None, on_segment=None, part_len=None):
        self.d = rec_dir
        os.makedirs(rec_dir, exist_ok=True)
        self.lock = threading.RLock()
        self.on_close, self.on_segment = on_close, on_segment
        self.part_len = part_len or part_s()
        self.parts, self.open, self.cur = [], None, None
        self.last_pdt = self.last_end = self.last_n = None
        self.init, self.init_id, self.init_buf = None, 0, None
        self.flags, self.ad_seen, self.ad_now, self.ad_since = [], False, False, None
        self.q = None
        self.clock = Clock()
        self.segs_n, self.bytes = 0, 0
        self.closed = False                               # close() ran: a late segment of streamlink's writer thread is dropped
        self.resumed = self._load()
        ensure_nl(os.path.join(rec_dir, "index.jsonl"))   # (a line cut by a power loss never swallows the next segment's line)
        self._ix = open(os.path.join(rec_dir, "index.jsonl"), "a", encoding="utf-8")

    # ---- resume
    def _load(self):
        pj = _rj(os.path.join(self.d, "parts.json"), {}) or {}
        self.parts = [e for e in pj.get("parts") or [] if isinstance(e, dict) and "p" in e]
        idx = read_index(self.d)
        known = {e["p"] for e in self.parts}
        op = pj.get("open") or None
        crashed = False
        if op and op.get("p") not in known:
            mine = [s for s in idx if s["p"] == op["p"]]
            path = os.path.join(self.d, op["file"])
            if mine:
                end = max(s["o"] + s["l"] for s in mine)
                try:
                    with open(path, "r+b") as fh:
                        fh.truncate(end)
                except OSError:
                    pass
                ext = sum(s["d"] for s in mine)
                self.parts.append({"p": op["p"], "file": op["file"], "t0": 0.0, "dur": round(ext, 3), "ext": round(ext, 3),
                                   "n": [mine[0]["n"], mine[-1]["n"]], "pdt0": mine[0]["pdt"], "pdt1": mine[-1]["pdt"] + mine[-1]["d"],
                                   "bytes": end, "q": op.get("q"), "init": op.get("init"), "init_len": op.get("init_len", 0),
                                   "why": "crash", "gap_before": op.get("gap_before") or [0.0, None], "probed": False})
                crashed = True
            else:
                try:
                    os.remove(path)
                except OSError:
                    pass
        known = {e["p"] for e in self.parts}
        good = [s for s in idx if s["p"] in known]
        if len(good) != len(idx):                         # lines of a part that never closed and had no bytes: dropped
            with open(os.path.join(self.d, "index.jsonl"), "w", encoding="utf-8") as fh:
                for s in good:
                    fh.write(json.dumps(s) + "\n")
        for e in self.parts:
            self.clock.set_part(e["p"], float(e.get("dur") or e.get("ext") or 0))
        for s in good:
            self.clock.add(s)
        if good:
            self.last_pdt, self.last_end, self.last_n = good[-1]["pdt"], good[-1]["pdt"] + good[-1]["d"], good[-1]["n"]
        self.segs_n = len(good)
        self.bytes = sum(max(0, int(e.get("bytes") or 0) - int(e.get("init_len") or 0)) for e in self.parts)   # (segments only, as live)
        if self.parts:
            last = self.parts[-1]
            if last.get("init"):
                try:
                    self.init = open(os.path.join(self.d, last["init"]), "rb").read()
                except OSError:
                    self.init = None
            self.q = last.get("q")
        self._t0s()
        self._save()
        return crashed

    def _next_p(self):
        return max([e["p"] for e in self.parts] + [0]) + 1

    def _t0s(self):
        acc = 0.0
        for e in self.parts:
            e["t0"] = round(acc, 3)
            acc += float(e.get("dur") or e.get("ext") or 0)
        return acc

    def _save(self):
        op = None
        if self.open:
            op = {k: self.open[k] for k in ("p", "file", "q", "init", "init_len", "gap_before")}
            op["t0"] = round(self._t0s(), 3)
        else:
            self._t0s()
        try:
            wj(os.path.join(self.d, "parts.json"), {"parts": self.parts, "open": op})
        except OSError as e:                              # (Windows: a reader held parts.json past wj's retries) - the next save
            LOG.warning("parts.json not written this time: %s", e)   # writes it; never an error in streamlink's writer thread

    # ---- the recorder's notes
    def new_session(self, q):
        """a (re)open of the stream: the next segment starts a new part"""
        with self.lock:
            if self.q is not None and q != self.q:
                self.flags.append("quality")
            self.q = q
            self.flags.append("reconnect" if (self.parts or self.open) else "start")

    def session_end(self, why="reconnect"):
        """the reader ended (a drop, offline, a stop): the open part closes now (it gets probed)"""
        with self.lock:
            if self.open:
                self._close(why)

    # ---- the hook's calls (streamlink's writer thread: an exception there would end that thread - and the recording - so each
    #      call keeps its own errors: the segment is dropped, the next one goes on)
    def begin(self, seg, is_map):
        with self.lock:
            if self.closed:                               # (after close(): a segment streamlink still hands over never opens a part)
                self.cur = {"skip": True}
                return
            try:
                self._begin(seg, is_map)
            except Exception as e:                        # noqa: BLE001
                LOG.warning("a segment was not recorded (begin): %s", e)
                self.cur = {"skip": True}

    def _begin(self, seg, is_map):
        if is_map:
            self.init_buf, self.cur = bytearray(), {"map": True}
            return
        recv = time.time()
        pdt = seg.date.timestamp() if getattr(seg, "date", None) else None
        if pdt is None:
            pdt = (self.last_end if (self.last_n is not None and seg.num == self.last_n + 1 and self.last_end) else recv - 6.0)
        if self.last_pdt is not None and pdt <= self.last_pdt + 0.25:
            self.cur = {"skip": True}                     # a segment recorded already (hls-live-restart after a reconnect)
            return
        why = None
        if self.open is None:
            why = self.flags[0] if self.flags else "start"
        elif self.flags:
            why = self.flags[0]
        elif self.ad_seen:
            why = "ad"
        elif getattr(seg, "discontinuity", False):
            why = "disc"
        elif self.open.get("init_id") != self.init_id:
            why = "map"
        elif self.last_end is not None and pdt - self.last_end > 1.0:
            why = "drop"
        elif self.open["ext"] >= self.part_len:
            why = "length"
        if why:
            self._rotate(why, pdt)
        self.cur = {"o": self.open["pos"], "pdt": pdt, "recv": recv, "d": float(seg.duration or 0), "n": seg.num}

    def data(self, chunk):
        with self.lock:
            cur = self.cur
            if not cur or cur.get("skip") or cur.get("bad"):
                return
            if cur.get("map"):
                self.init_buf += chunk
                return
            if self.open:
                try:
                    self.open["fh"].write(chunk)
                    self.open["pos"] += len(chunk)
                except Exception as e:                    # noqa: BLE001 - a full disk: this segment is cut off again in end()
                    LOG.warning("a segment was not recorded (write): %s", e)
                    cur["bad"] = True

    def end(self, seg, is_map, ok):
        with self.lock:
            cur, self.cur = self.cur, None
            try:
                line = self._end(cur, ok)
            except Exception as e:                        # noqa: BLE001
                LOG.warning("a segment was not recorded (end): %s", e)
                line = None
        if line and self.on_segment:
            try:
                self.on_segment(line)
            except Exception as e:                        # noqa: BLE001
                LOG.warning("on_segment: %s", e)

    def _end(self, cur, ok):
        """the segment's bytes are written: flushed, then its index line (the index never points at unwritten bytes) -> the line"""
        if not cur or cur.get("skip"):
            return None
        if cur.get("map"):
            b = bytes(self.init_buf or b"")
            if ok and b and b != self.init:
                self.init, self.init_id = b, self.init_id + 1
            self.init_buf = None
            return None
        op = self.open
        if not op:
            return None
        if not ok or cur.get("bad"):                      # the download broke mid-segment (or the disk refused it): its bytes never count
            op["fh"].seek(cur["o"])
            op["fh"].truncate()
            op["pos"] = cur["o"]
            return None
        op["fh"].flush()
        ln = op["pos"] - cur["o"]
        if ln <= 0 or cur["d"] <= 0:
            return None
        line = {"p": op["p"], "n": cur["n"], "o": cur["o"], "l": ln, "d": round(cur["d"], 3), "rt": round(op["ext"], 3),
                "pdt": round(cur["pdt"], 3), "recv": round(cur["recv"], 3)}
        self._ix.write(json.dumps(line) + "\n")
        self._ix.flush()
        op["ext"] += cur["d"]
        op["segs"] += 1
        op["n"] = [op["n"][0] if op["n"] else cur["n"], cur["n"]]
        op["pdt1"] = cur["pdt"] + cur["d"]
        self.last_pdt, self.last_end, self.last_n = cur["pdt"], cur["pdt"] + cur["d"], cur["n"]
        self.ad_seen = self.ad_now = False
        self.ad_since = None
        self.segs_n += 1
        self.bytes += ln
        self.clock.add(line)
        return line

    def ad(self, seg, is_map):
        with self.lock:
            self.ad_seen = self.ad_now = True
            if self.ad_since is None:
                self.ad_since = seg.date.timestamp() if getattr(seg, "date", None) else time.time()

    # ---- parts
    def _rotate(self, why, pdt):
        if self.open:
            self._close(why)
        p = self._next_p()
        ext = ".mp4" if self.init else ".ts"
        fn = f"part_{p:05d}{ext}"
        fh = open(os.path.join(self.d, fn), "wb")
        pos, init_fn = 0, None
        if self.init:
            init_fn = f"init_{p:05d}.mp4"
            with open(os.path.join(self.d, init_fn), "wb") as ih:
                ih.write(self.init)
            fh.write(self.init)
            pos = len(self.init)
        gap = (pdt - self.last_end) if self.last_end is not None else 0.0
        gb = [round(gap, 3), "ad" if self.ad_seen else "drop"] if gap > 0.5 else [0.0, None]
        self.open = {"p": p, "file": fn, "fh": fh, "pos": pos, "ext": 0.0, "segs": 0, "n": None, "q": self.q, "init": init_fn,
                     "init_len": pos, "init_id": self.init_id, "gap_before": gb, "pdt0": pdt, "pdt1": pdt}
        self.flags = []
        self.clock.set_part(p, 0.0, final=False)
        self._save()

    def _close(self, why):
        op, self.open = self.open, None
        try:
            op["fh"].flush()
            op["fh"].close()
        except OSError:
            pass
        if not op["segs"]:
            for f in (op["file"], op.get("init")):
                if f:
                    try:
                        os.remove(os.path.join(self.d, f))
                    except OSError:
                        pass
            self.clock.drop_part(op["p"])
            self._save()
            return
        e = {"p": op["p"], "file": op["file"], "t0": 0.0, "dur": round(op["ext"], 3), "ext": round(op["ext"], 3), "n": op["n"],
             "pdt0": round(op["pdt0"], 3), "pdt1": round(op["pdt1"], 3), "bytes": op["pos"], "q": op["q"], "init": op["init"],
             "init_len": op["init_len"], "why": why, "gap_before": op["gap_before"], "probed": False}
        self.parts.append(e)
        self.clock.set_part(e["p"], e["dur"])
        self._save()
        if self.on_close:
            try:
                self.on_close(dict(e))
            except Exception as ex:                       # noqa: BLE001
                LOG.warning("on_close: %s", ex)

    def set_dur(self, p, dur):
        """the probe thread's ffprobe duration of a closed part -> parts.json + the clock"""
        with self.lock:
            for e in self.parts:
                if e["p"] == p:
                    e["dur"], e["probed"] = round(float(dur), 3), True
                    self.clock.set_part(p, e["dur"])
                    break
            self._save()

    def mark_gone(self, ps):
        """(GTA rolling buffer) these closed parts' files were deleted: parts.json says so (their times stay in the clock)"""
        with self.lock:
            for e in self.parts:
                if e["p"] in ps:
                    e["gone"] = True
            self._save()

    def close(self, why="stop"):
        with self.lock:
            self.closed = True                            # (a segment streamlink's writer thread still hands over is dropped)
            if self.open:
                self._close(why)
            try:
                self._ix.close()
            except OSError:
                pass

    def state(self):
        """the heartbeat's numbers. bytes = every indexed segment's bytes ONCE: self.bytes already holds the open part's segments
        (2026-11-17 live test: the open part's bytes were added on top - MB too high by a part, kbps 0.8x / 1.2x the real rate)"""
        with self.lock:
            return {"rec_s": round(self.clock.length(), 1), "segs": self.segs_n, "parts": len(self.parts) + (1 if self.open else 0),
                    "bytes": self.bytes, "ad": self.ad_now, "last_recv": (self.clock.segs[-1]["recv"] if self.clock.segs else None)}


# ------------------------------------------------------------------------------------------------ the recorder (one thread)
class Recorder:
    """resolve -> open (hooked) -> read + discard until the reader ends -> reconnect (backoff + jitter, a fresh resolve each time =
    a new access token); offline -> "waiting" until the grace ends -> done("offline"). report(state, **info) is called on every
    change; stop() ends it from another thread at once (the reader is closed)"""

    def __init__(self, login, quality, writer, report, grace_s=600.0, start_grace_s=None, site="twitch"):
        self.login, self.quality, self.w, self.report = login, quality, writer, report
        self.site = site if site in SITES else "twitch"
        self.grace_s = grace_s
        self.start_grace_s = max(grace_s, start_grace_s if start_grace_s is not None else grace_s)   # nothing recorded yet: the
        #                                                 streamer may go live late (a watch started before the stream - 60 min)
        self.stop_ev = threading.Event()
        self.fd = None
        self.state, self.why, self.q_got, self.meta = "starting", None, None, {}
        self.q_how = {}                                   # {px, note}: the variant's own size + why it is not the quality chosen
        self.offline_since = None
        self.reconnects = []
        self.sess = None

    def stop(self):
        self.stop_ev.set()
        fd = self.fd
        if fd is not None:
            try:
                fd.close()
            except Exception:                             # noqa: BLE001
                pass

    def _set(self, state, **kw):
        self.state = state
        try:
            self.report(state, **kw)
        except Exception as e:                            # noqa: BLE001
            LOG.warning("report: %s", e)

    def run(self):
        k = 0
        self.sess = self.sess or warm(session(), self.login, self.site)   # (the watch made + warmed it before its threads)
        while not self.stop_ev.is_set():
            try:
                stream, q, meta, how = resolve(self.sess, self.login, self.quality, self.site)
            except Offline:
                now = time.time()
                if self.offline_since is None:
                    self.offline_since = now
                g = self.grace_s if self.w.segs_n else self.start_grace_s     # (before its first second: the start grace)
                if now - self.offline_since >= g:
                    self.why = "offline"
                    self._set("ended", why="offline")
                    return
                self._set("waiting", until=self.offline_since + g)
                self.stop_ev.wait(5.0 if g < 120 else 15.0 if now - self.offline_since < 600 else 30.0)   # (gentle when it waits long)
                continue
            except SourceError as e:
                if e.code in ("integrity", "gone"):
                    self.why = f"error:{e.code}"
                    self._set("ended", why=self.why, msg=_said(e, 300))
                    return
                self._set("reconnecting", msg=_said(e, 300))
                self.stop_ev.wait(self._backoff(k))
                k += 1
                continue
            except Exception as e:                        # noqa: BLE001 - a network fault: try again
                self._set("reconnecting", msg=_said(e))
                self.stop_ev.wait(self._backoff(k))
                k += 1
                continue
            self.offline_since = None
            self.q_got, self.meta, self.q_how = q, meta or self.meta, how or {}
            attach(stream, self.w, self.site)
            self.w.new_session(q)
            got = 0
            try:
                self.fd = stream.open()
                self._set("recording", q_got=q, meta=self.meta, q_px=self.q_how.get("px"), q_note=self.q_how.get("note"))
                while not self.stop_ev.is_set():
                    try:
                        b = self.fd.read(65536)
                    except OSError:                       # streamlink's read timeout (no data for stream-timeout s)
                        break
                    if not b:
                        break
                    got += len(b)
            except Exception as e:                        # noqa: BLE001
                LOG.warning("stream: %s", e)
            finally:
                fd, self.fd = self.fd, None
                if fd is not None:
                    try:
                        fd.close()
                    except Exception:                     # noqa: BLE001
                        pass
                self.w.session_end("stop" if self.stop_ev.is_set() else "reconnect")
            if self.stop_ev.is_set():
                break
            if got:
                k = 0
            self.reconnects = [t for t in self.reconnects if time.time() - t < 3600] + [time.time()]
            self._set("reconnecting", n=len(self.reconnects))
            self.stop_ev.wait(self._backoff(k))
            k += 1
        self._set("stopped")

    @staticmethod
    def _backoff(k):
        s = BACKOFF[min(k, len(BACKOFF) - 1)]
        f = float(os.environ.get("RONA_LIVE_BACKOFF_X") or 1.0)    # (tests: faster)
        return s * f * random.uniform(0.8, 1.2)


# ------------------------------------------------------------------------------------------------ the test guard (children too)
_LOCAL = ("127.0.0.1", "::1", "localhost", "", None)


def net_guard(note_path):
    """RONA_LIVE_NET_GUARD=1: every connection / name lookup but this PC's own refused and written to note_path"""
    real_connect, real_gai = socket.socket.connect, socket.getaddrinfo

    def note(host):
        try:
            with open(note_path, "a", encoding="utf-8") as fh:
                fh.write(f"{host}\n")
        except OSError:
            pass

    def connect(self, addr, _real=real_connect):
        host = addr[0] if isinstance(addr, tuple) else addr
        if host not in _LOCAL:
            note(host)
            raise OSError(f"livewatch test: no network ({host})")
        return _real(self, addr)

    def gai(host, *a, _real=real_gai, **k):
        if host not in _LOCAL:
            note(host)
            raise socket.gaierror(f"livewatch test: no network ({host})")
        return _real(host, *a, **k)

    socket.socket.connect, socket.getaddrinfo = connect, gai
