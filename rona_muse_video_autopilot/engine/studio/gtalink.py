# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""GAMEPLAY FROM A LINK - one shot of the capture list taken from another creator's PUBLIC gameplay video the member pastes (the GTA 6
gameplay section, 2026-11-12, Rona: "there are public gta6 gameplay - just add an option to add the link, or let claude browse and
search for you"; his rule of 2026-11-11 stays: the member's own recordings first, other creators' gameplay only as the member's
explicit choice, credited, never pulled in silently).

  python -m studio.gta6 gameplay link <url> --cue N [--from s --to s] [--script <sid>] [--game gta6|gta5] [--member-said-yes]
      the link (YouTube watch?v= / youtu.be / shorts / live / embed / m. / music. / youtube-nocookie, with t= / start= / #t= in
      83, 83s, 1m23s, 1:23 or 1:02:03; an X post, a TikTok video, a Twitch clip or past broadcast, a Kick clip or VOD) -> ONE locked
      session of the tool's own window download (studio.linkdl: the YouTube lock + a download lane + the disk check; one page read:
      title, channel, length, upload date, availability) -> ONLY the window: --from / --to, else t-2 s .. t+20 s with a t, else
      0 .. 20 s - clamped to the video, at most 60 s -> the game's sound dropped -> a recording in My gameplay for that cue whose
      meta "creator" keeps whose it is (channel, link, title, the second it starts, via "link", checked false) + a 1-s frame sheet ->
      tagged. It WAITS FOR CLAUDE'S LOOK: LOOK at the sheet (the RIGHT moment, really that game's gameplay - not a trailer, not GTA 5
      for a GTA 6 shot -, no facecam, no channel logo / watermark, no burnt-in captions - their HUD is fine) -> `gameplay ok <gid>`
      (clean) or `gameplay remove <gid>`; until then place / pool leave it out (a page link is looked at from the GTA 6 VIDEO block).
      Then `place` uses it on its cue's lines (after the member's own recordings) in a video whose member chose other creators'
      clips (the script's consent or `optin <slug>`), credited in sources.json / CREDITS ("Gameplay: <channel> (YouTube)").
      --script: the script's consent must be there (the page's OK on the notice); else ASK the member (OPT_NOTICE) and only after
      their yes in chat add --member-said-yes - never by yourself. No --script: the one GTA script whose shot list has that shot
      (named), several = --script is asked for; none = the clip needs `optin <slug>` per video.
      Refused, in plain words: a playlist, a channel / profile, a search or home page, a site other than those five, a window over
      60 s, a members-only / private / live one, a leak / datamine (any game - #gta6leaks too), an older game's link whose title
      names GTA 6 (Lucia, Jason, Port Gellhorn ... too) or, before GTA 6's release day, a test / dev build; for GTA 6
      (studio.gtacue.gta6_check, its title): a title that says mod / fan-made / concept / remake / trailer / RP / emulator / PC /
      GTA 5 graphics, names another game (an older GTA, the 2002 Vice City, Cyberpunk, Mafia ...) or compares. GTA 6 links work
      BEFORE its release day too (2026-11-17, Rona: "open it fully ... no restriction"): its date never refuses a link - an upload
      from before the first unlock is only flagged for Claude's look (studio.gtacue.gta6_date_note, kept on the clip: creator
      "note"; most such videos are trailers, mods or fakes). Never a whole long video, never yt-dlp by hand, never a retry loop
      after a YouTube block.
  The page (My gameplay checklist -> Paste a link) calls check_request() at once (no network), then start() = the same link() in a
  background thread of the studio server (job state in library/gta6/state.json "link_<id>"; GET /api/gta6/gameplay/link/<id>) -
  always for the page's own script, whose consent the API recorded first (the member's OK in the ask box); a page job never picks
  a script or records a choice by itself.
  A link with NO shot (2026-11-17, Rona: "where is the option to add the link should be easy to see" - the Footage tab's first
  card "Get gameplay from a link", always there, with or without a GTA 6 script): the same rules, no cue and no script - the clip
  lands in My gameplay like a dropped recording (place matches it on its tags, any of the member's GTA videos) with its OWN consent
  on it (creator "ok": the member's OK on the page's notice, or that OK already on record - studio.gtacue.own_record); still
  waiting for Claude's look like every link."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import datetime as _dt, json, os, re, shutil, subprocess, tempfile, threading, time, uuid
from urllib.parse import parse_qs, urlparse

from studio.linkdl import LinkError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK_MAX = 60.0                  # s: the longest window a link gives (a shot is 6-10 s; a slow pan maybe 20)
BEFORE, AFTER = 2.0, 20.0        # the window around the link's own time (t-2 s .. t+20 s); without one: 0 .. AFTER
MIN_WIN = 2.0                    # s: the shortest window (studio.linkdl refuses less)
JOBS_KEEP = 20                   # link jobs kept in state.json (the newest)
YT_ID = re.compile(r"[A-Za-z0-9_-]{11}")
SITES = {"youtube": "YouTube", "x": "X", "tiktok": "TikTok", "twitch": "Twitch", "kick": "Kick"}
MEMBERS = ("subscriber_only", "premium_only", "needs_auth", "private")   # yt-dlp "availability" values never taken


class Refused(LinkError):
    """a link / window / video this tool does not take - str() is the plain English sentence; .why = a short code the page
    translates (gta6.link.e.<why>), .params = its values"""
    def __init__(self, why, msg, **params):
        super().__init__(msg)
        self.why, self.params = why, params


# a download failure -> the page's code, so it says it in the member's language (2026-11-12 review: yt-dlp's raw English "ERROR:
# [youtube] ...: HTTP Error 403: Forbidden" showed in the Arabic page); the raw text stays in the job's "error" for the console
_DL_GONE_RX = re.compile(r"private video|video unavailable|is not available|no longer available|has been removed|been terminated|"
                         r"does not exist|deleted|copyright|HTTP Error 404|not available in your country|geo.?restrict", re.I)
_DL_REFUSED_RX = re.compile(r"HTTP Error 403|Forbidden|HTTP Error 429|Too Many Requests|not a bot|sign in to confirm|age.?restrict|"
                            r"confirm your age|login required|cookies", re.I)


# studio.linkdl's own refusals in English (2026-11-12 verify: a stream still live on launch day, a full disk or a too-long VOD fell
# through to "dl" and showed linkdl's raw English sentence on every language's page): LIVE_MSG / "has not finished yet" (a live
# stream or a premiere: is_live / is_upcoming / post_live), "Not enough free disk space", "... h long - the most this tool ..."
_DL_LIVE_RX = re.compile(r"live right now|has not finished yet|live event|post.?live|premieres? in\b", re.I)
_DL_DISK_RX = re.compile(r"not enough free disk space|no space left on device", re.I)
_DL_LONG_RX = re.compile(r"\bh long - the most this tool", re.I)


def dl_code(msg):
    """a download error's text -> "dl_live" (a stream still live / a premiere not finished), "dl_disk" (not enough free disk space),
    "dl_long" (longer than this tool reads), "dl_gone" (private / removed / unavailable / not in this country), "dl_refused" (the
    site said no: HTTP 403 / 429, a bot or age check, a login needed) or "dl" (anything else - the page shows its raw text). The
    live / disk / long ones first: their sentences are linkdl's own and never the site's"""
    s = str(msg or "")
    return ("dl_live" if _DL_LIVE_RX.search(s) else "dl_disk" if _DL_DISK_RX.search(s) else "dl_long" if _DL_LONG_RX.search(s)
            else "dl_gone" if _DL_GONE_RX.search(s) else "dl_refused" if _DL_REFUSED_RX.search(s) else "dl")


# ------------------------------------------------------------------------------------------------ times + links (no network)
def secs(v):
    """a time -> seconds: 83 / 83.5 / "83s" / "1m23s" / "1h2m3s" / "2m" / "1:23" / "1:02:03" (None for nothing; Refused for junk)"""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if v < 0:
            raise Refused("time", f"{v} is not a time - give seconds (83), 1m23s or 1:23")
        return float(v)
    s = str(v).strip().lower()
    m = re.fullmatch(r"(?:(\d+):)?(\d{1,2}):(\d{1,2})(?:\.(\d+))?", s)
    if m:
        return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + (float("0." + m.group(4)) if m.group(4) else 0.0)
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s?)?", s)
    if m and any(m.groups()):
        return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + float(m.group(3) or 0)
    raise Refused("time", f"{v!r} is not a time - give seconds (83), 1m23s or 1:23")


def _clean(url):
    u = str(url or "").strip().strip("<>\"'")
    if u and not re.match(r"^[a-z][a-z0-9+.-]*://", u, re.I) and re.match(r"^(www\.|m\.)?[a-z0-9-]+(\.[a-z0-9-]+)+(/|$|\?)", u, re.I):
        u = "https://" + u                                  # "youtu.be/..." typed without https://
    return u


def _host(u):
    try:
        return (urlparse(u).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def _on(h, *domains):
    return any(h == d or h.endswith("." + d) for d in domains)


def _t_of(pu):
    """the link's own time: ?t= / &start= / &time_continue= / #t= (seconds, 1m23s, 1:23) -> seconds or None"""
    q = parse_qs(pu.query)
    fq = parse_qs(pu.fragment) if "=" in (pu.fragment or "") else {}
    for k in ("t", "start", "time_continue"):
        v = (q.get(k) or fq.get(k) or [None])[0]
        if v not in (None, ""):
            try:
                return secs(v)
            except Refused:
                return None
    return None


NOT_ONE = "This link does not point to ONE video - open the video itself and copy the link from the address bar (or its Share button)."
LIST_MSG = "This is a playlist, a channel or a profile - paste the link of ONE video (open the video, copy the link from the address bar)."
SITE_MSG = ("Clips come from YouTube, X, TikTok, Twitch or Kick - paste the link of one gameplay video from one of them (or record "
            "the shot yourself and drop the file).")


def parse(url):
    """a pasted link -> {"site", "url" (what is downloaded), "vid" (the site's video id), "t" (its own time, s, or None), "kind",
    "link" (as pasted, cleaned)} - no network. Refused: not a link, a playlist / channel / profile / search page, another site,
    this PC / the home network (studio.linkdl.check)."""
    from studio import linkdl
    u = _clean(url)
    if not u or len(u) > 600 or re.search(r"\s", u) or not re.match(r"^https?://", u, re.I):
        raise Refused("url", "Paste the full link of the video (it starts with https://)")
    pu, h = urlparse(u), _host(u)
    path = re.sub(r"/{2,}", "/", pu.path or "/")
    q = parse_qs(pu.query)
    if _on(h, "youtube.com", "youtu.be", "youtube-nocookie.com"):
        vid, kind = None, "video"
        if _on(h, "youtu.be"):
            vid = path.strip("/").split("/")[0]
        elif (q.get("v") or [""])[0] and path.rstrip("/") in ("/watch", ""):
            vid = q["v"][0]
        else:
            m = re.match(r"^/(shorts|live|embed|v|e)/([^/?#]+)", path)
            if m:
                vid, kind = m.group(2), {"shorts": "short", "live": "live"}.get(m.group(1), "video")
        if vid in ("videoseries", "live_stream"):         # embed placeholders, not video ids (both 11 characters, so YT_ID took them):
            raise Refused("playlist", LIST_MSG)           # a playlist / a channel's live stream (2026-11-12 verify: watch?v=videoseries)
        if not vid:
            if re.match(r"^/(feed|results|hashtag|watch_videos|gaming)(/|$)", path):
                raise Refused("url", NOT_ONE)                 # a search / feed page
            if re.match(r"^/(playlist|@|channel/|c/|user/)", path) or "list" in q or \
                    re.match(r"^/[^/]+/?$", path) and path.strip("/") not in ("", "watch"):
                raise Refused("playlist", LIST_MSG)
            raise Refused("url", NOT_ONE)
        if not YT_ID.fullmatch(vid):
            raise Refused("url", NOT_ONE)
        out = {"site": "youtube", "vid": vid, "url": f"https://www.youtube.com/watch?v={vid}", "t": _t_of(pu), "kind": kind}
    elif _on(h, "x.com", "twitter.com"):
        m = re.match(r"^/(?:([A-Za-z0-9_]{1,30})|i(?:/web)?)/status(?:es)?/(\d{5,25})(?:/(?:video|photo)/\d+)?/?$", path)
        if not m:
            raise Refused("playlist" if re.match(r"^/[A-Za-z0-9_]{1,30}/?$", path) else "url",
                          LIST_MSG if re.match(r"^/[A-Za-z0-9_]{1,30}/?$", path) else NOT_ONE)
        out = {"site": "x", "vid": m.group(2), "url": f"https://x.com/{m.group(1) or 'i'}/status/{m.group(2)}", "t": None, "kind": "post"}
    elif _on(h, "tiktok.com"):
        m = re.match(r"^/@([\w.-]{1,40})/video/(\d{6,25})/?$", path)
        short = h.split(".")[0] in ("vm", "vt") and re.match(r"^/[A-Za-z0-9]{5,20}/?$", path) or re.match(r"^/t/[A-Za-z0-9]{5,20}/?$", path)
        mv = re.match(r"^/v/(\d{6,25})(?:\.html)?/?$", path)
        if m:
            out = {"site": "tiktok", "vid": m.group(2), "url": f"https://www.tiktok.com/@{m.group(1)}/video/{m.group(2)}", "t": None, "kind": "post"}
        elif mv:
            out = {"site": "tiktok", "vid": mv.group(1), "url": f"https://www.tiktok.com/@_/video/{mv.group(1)}", "t": None, "kind": "post"}
        elif short:
            out = {"site": "tiktok", "vid": path.strip("/").split("/")[-1], "url": f"https://{h}{path}", "t": None, "kind": "post"}
        else:
            raise Refused("playlist" if re.match(r"^/@[\w.-]+/?$", path) else "url",
                          LIST_MSG if re.match(r"^/@[\w.-]+/?$", path) else NOT_ONE)
    elif _on(h, "twitch.tv", "kick.com"):
        site = "twitch" if _on(h, "twitch.tv") else "kick"
        bad = linkdl._check_stream(u)                     # one clip or one past broadcast, never a channel (= its live stream)
        if bad:
            raise Refused("playlist", bad)
        clip = bool(h.startswith("clips.") or re.search(r"/clips?/|[?&]clip=", u))
        out = {"site": site, "vid": path.strip("/").split("/")[-1][:60], "url": u.split("#")[0], "t": _t_of(pu),
               "kind": "clip" if clip else "vod"}
    else:
        raise Refused("site", SITE_MSG)
    ok, bad = linkdl.check(out["url"])                    # this PC / the home network, a link that is no web address
    if bad:
        raise Refused("url", bad)
    out["url"], out["link"] = ok, u
    return out


def window(t=None, a=None, b=None):
    """the seconds to download (before the video's length is known): --from / --to, else t-2 .. t+20 with the link's own time, else
    0 .. 20 -> (a, b). Refused: an end before the start, under MIN_WIN, over LINK_MAX."""
    a, b, t = secs(a), secs(b), secs(t)
    if a is None and b is None:
        a, b = (max(0.0, t - BEFORE), t + AFTER) if t is not None else (0.0, AFTER)
    elif b is None:
        b = a + AFTER
    elif a is None:
        a = max(0.0, b - AFTER)
    if b - a < MIN_WIN:
        raise Refused("order", f"The end ({b:g} s) must come at least {MIN_WIN:g} s after the start ({a:g} s).", a=a, b=b)
    if b - a > LINK_MAX + 1e-6:
        raise Refused("too_long", f"A clip is at most {LINK_MAX:g} seconds (this one is {b - a:g} s) - give a shorter from / to: "
                                  f"a shot is 6-10 s, a slow pan maybe 20.", n=int(LINK_MAX), got=round(b - a))
    return round(a, 2), round(b, 2)


def _upload_ts(info):
    """the page's exact upload time (yt-dlp timestamp / release_timestamp, epoch s) or None"""
    for k in ("timestamp", "release_timestamp"):
        try:
            v = (info or {}).get(k)
            if v not in (None, ""):
                return float(v)
        except (TypeError, ValueError):
            continue
    return None


def _upload_day(info):
    """the upload day (yt-dlp's upload_date - YouTube's is the UTC day -, else the timestamp's UTC day) or None"""
    d = str((info or {}).get("upload_date") or "")
    if re.fullmatch(r"\d{8}", d):
        try:
            return _dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))
        except ValueError:
            pass
    ts = _upload_ts(info)
    try:
        return _dt.datetime.fromtimestamp(ts, _dt.timezone.utc).date() if ts is not None else None
    except (OverflowError, OSError, ValueError):
        return None


def check_request(url, cue, a=None, b=None, game=None, shotless=False):
    """everything the page's Add can be told at once, no network: the link (parse), the cue, the window, the game (a GTA 6 link before
    its release day is fine too - 2026-11-17, Rona: "open it fully ... no restriction"; the page shows one plain line instead) ->
    {"site", "url", "vid", "t", "kind", "link", "cue", "a", "b", "game"} (+ "shotless": True - the Footage tab's link row: no cue at
    all, whatever cue is given)"""
    from studio import gta6 as G
    try:
        g = G.gp_game(game) or "gta6"
    except SystemExit as e:
        raise Refused("game", str(e))
    cid = None if shotless else G.cue_id(cue)
    if not cid and not shotless:
        raise Refused("cue", "Pick the shot this clip shows (--cue N: the capture list's cueNN)")
    p = parse(url)
    a, b = window(p["t"], a, b)
    return dict(p, cue=cid, a=a, b=b, game=g, **({"shotless": True} if shotless else {}))


# ------------------------------------------------------------------------------------------------ the download (one locked session)
def _download(p, out, a, b, vet, progress=None):
    """ONLY the window of the link -> out (studio.linkdl's window download: YouTube = the YouTube lock + a lane + the disk check, the
    page read and the window in ONE session; Twitch / Kick = one stream download at a time; X / TikTok = no lock). vet(info) runs on
    the page it read before any media comes."""
    from studio import linkdl, ytlock
    with ytlock.downloading(f"a gameplay link ({p.get('vid') or p['site']} {a:.0f}-{b:.0f} s)", team=p.get("site") == "youtube"):
        return linkdl.download(p["url"], out, progress=progress, max_h=1080, max_s=LINK_MAX + 10, window=(a, b), vet=vet) or {}


def _clock(t):
    """seconds -> m:ss (h:mm:ss from an hour)"""
    t = max(0, int(float(t or 0) + 0.05))
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def _sheet(clip, d):
    """a 1-s frame sheet of the clip (what Claude LOOKS at: facecam, logo / watermark, burnt-in captions) -> its paths, relative"""
    from studio import gtacue as GC
    try:
        os.makedirs(d, exist_ok=True)
        return GC._sheet(clip, d, 1)
    except (Exception, SystemExit) as e:                  # noqa: BLE001 - a sheet is a help, never a blocker
        print(f"[gta6] link: no frame sheet ({str(e)[:100]})")
        return []


def cue_scripts(cid):
    """the long-form GTA scripts of this PC whose shot list has this shot (cueNN; a filler gen01-04 is on every list) -> [sid]
    newest first"""
    from studio import gta6 as G, scripter as SC
    d, out = SC.D("scripts"), []
    try:
        names = os.listdir(d)
    except OSError:
        return []
    for sid in names:
        m = G._j(os.path.join(d, sid, "meta.json"))
        if not isinstance(m, dict) or not str(m.get("catalog") or "").startswith("gta6:") or m.get("short") \
                or not (m.get("cues") or {}).get("captures"):
            continue
        if not str(cid).startswith("gen"):
            try:
                if cid not in {i["cue"] for i in G.capture(sid, write_files=False)["cues"]}:
                    continue
            except (Exception, SystemExit):               # noqa: BLE001 - a script without its shot list
                continue
        out.append((m.get("created") or 0, sid))
    return [s for _t, s in sorted(out, reverse=True)]


def link(url, cue, a=None, b=None, script=None, game=None, tag=True, say=print, progress=None, via="console", lang=None,
         member_yes=False, own=None):
    """the module docstring -> {"gid", "cue", "channel", "title", "url", "t", "seconds", "site", "sheets", "credit"}. member_yes =
    --member-said-yes (the member said yes in chat to the notice - only then may a script without consent get it). own = a link
    with NO shot (cue None): the consent kept on the clip (studio.gtacue.own_record - the member's OK on the page's notice, or
    that OK on record): no script, any of their GTA videos that did not turn other creators' clips off"""
    from studio import gta6 as G, gtacue as GC
    shotless = cue in (None, "") and own is not None
    req = check_request(url, cue, a, b, game, shotless=shotless)
    cid, a, b, g = req["cue"], req["a"], req["b"], req["game"]
    own_ok_ = isinstance(own, dict) and own.get("t") and (own.get("notice") or own.get("again") or own.get("member"))
    if shotless:                                          # (the Footage tab's link row: the member's own OK, never a script's)
        script = None
        if not own_ok_:
            raise Refused("consent", "Your OK for other creators' clips is missing - press Add again (the page asks you once).")
    elif via == "page":                                   # the page's own script, whose consent the API recorded (the member's OK) -
        if not script or not (own_ok_ or GC.script_consent(script)):   # or (V5.1) the clip's own OK (the switch / the per-clip OK)
            raise Refused("consent", "The script's choice is missing - press Paste a link again (the page asks you once).")
    else:
        if not script:                                    # the one GTA script whose shot list has this shot - said; several: ask
            cands = cue_scripts(cid)
            if len(cands) > 1:
                raise Refused("script", f"{len(cands)} GTA scripts on this PC have a shot {cid} - say which one: --script <sid> "
                                        f"(the newest: {', '.join(cands[:3])})")
            if cands:
                script = cands[0]
                say(f"[gta6] link: {cid} of script {script}'s shot list (the only GTA script with that shot; --script <sid> for another)")
        if script:
            try:                                          # the member's own yes only: their consent, or --member-said-yes
                GC.consent_for(script, member_yes, fcue=cid, say=say)
            except SystemExit as e:
                raise Refused("consent", str(e))
        else:
            say("[gta6] link: no GTA script has this shot - this clip goes into a video only after python -m studio.gta6 optin <slug> on (the member's yes)")
    seen = {}

    def vet(info):                                        # the page this session read: refuse before any media is downloaded
        seen.update(info or {})
        if str((info or {}).get("availability") or "") in MEMBERS:
            raise Refused("members", "This video is members-only or private - paste a public one.")
        day = _upload_day(info)                           # the game's rules on its title (studio.gtacue.game_check): no leak; GTA 6 =
        why = GC.game_check(g, (info or {}).get("title") or "", day.strftime("%Y%m%d") if day else None, _upload_ts(info))
        if why:                                           # no mod / trailer / other game; an older game: never a GTA 6 video
            raise Refused(why[0], why[1], date=day.isoformat() if day else "", launch=GC.launch_day().isoformat(),
                          game=GC.GAME_NAME.get(g, g))
        dur = float((info or {}).get("duration") or 0)
        aa, bb = a, b
        if dur:
            if aa >= dur - 0.5:
                raise Refused("after_end", f"The video is only {_clock(dur)} long - the clip starts at {_clock(aa)}.",
                              dur=round(dur), a=round(aa))
            bb = min(bb, dur)
            if bb - aa < MIN_WIN:
                aa = max(0.0, bb - MIN_WIN)
        return aa, bb

    os.makedirs(G.GP_D, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="_link_", dir=G.GP_D)   # (no meta.json: gameplay_list never lists it; same disk as the recording)
    try:
        raw = os.path.join(tmp, "raw.mp4")
        say(f"[gta6] link: {SITES[req['site']]} {req.get('vid') or ''} - downloading only {_clock(a)}-{_clock(b)} ...")
        got = _download(req, raw, a, b, vet, progress) or {}
        if not os.path.exists(raw):
            raise Refused("dl", "The download finished but no clip came - send the link again, or record the shot yourself.")
        w = (got.get("window") if isinstance(got.get("window"), (list, tuple)) else None) or [a, b]
        a2, b2 = float(w[0]), float(w[1])
        want = max(MIN_WIN, b2 - a2)
        fdur = G._dur(raw)
        extra = fdur - want if fdur > want + 0.5 else 0.0     # (a window starts on the keyframe before a: those seconds go)
        clip = os.path.join(tmp, f"{cid}_link.mp4" if cid else "link.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{extra:.2f}", "-i", raw, "-t", f"{want:.2f}", "-an", "-c:v", "libx264",
                        "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", clip], check=True,
                       capture_output=True)
        info = dict(seen, **{k: v for k, v in got.items() if v not in (None, "")})
        chan = str(info.get("channel") or info.get("uploader") or info.get("uploader_id") or "?")[:80]
        title = str(info.get("title") or "")[:200]
        src_url = req["url"] if req["site"] == "youtube" else str(info.get("webpage_url") or info.get("url") or req["url"])
        if not src_url.startswith("http"):
            src_url = req["url"]
        note = GC.gta6_date_note(_upload_day(info).strftime("%Y%m%d") if _upload_day(info) else None, _upload_ts(info)) if g == "gta6" else None
        cr = {"channel": chan, "url": src_url, "title": title, "vid": str(info.get("id") or req.get("vid") or "")[:60], "t": round(a2, 1),
              "via": "link", "site": req["site"], "link": req["link"][:600], "checked": False,   # (nobody has looked at it yet: gameplay ok)
              **({"uploaded": _upload_day(info).isoformat()} if _upload_day(info) else {}),
              **({"note": note} if note else {}),         # (its date - uploaded before GTA 6 came out: a note for Claude's look, never a stop)
              **({"ok": dict(own)} if own_ok_ else {})}   # (the member's own OK, kept on the clip - studio.gtacue.own_ok; V5.1: a shot's
    #                                                       link too: the switch's {member} or the per-clip OK)
        # the creator is in the recording's ONE meta.json write (2026-11-12 review: written second, a full disk in between left their
        # clip in My gameplay as the member's own - placed in videos that never opted in, uncredited)
        gid = G.gameplay_add(clip, name=(f"{cid} - " if cid else "") + f"{title[:50] or SITES[req['site']]} ({chan})", move=True,
                             game=None if g == "gta6" else g, cue=cid, script=script, creator=cr, shotless=shotless)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    mp = os.path.join(G.GP_D, gid, "meta.json")
    m = G._j(mp, {}) or {}
    sheets = _sheet(os.path.join(G.GP_D, gid, m.get("file") or "clip.mp4"), os.path.join(G.GP_D, gid, "sheets"))
    secs_ = float(m.get("seconds") or 0)
    tall = False
    try:
        wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                             os.path.join(G.GP_D, gid, m.get("file") or "clip.mp4")], capture_output=True, text=True, timeout=60).stdout.strip()
        ww, hh = (int(x) for x in wh.split(",")[:2])
        tall = hh > ww
    except Exception:                                     # noqa: BLE001
        pass
    say(f"[gta6] link -> My gameplay {gid} " + (f"as {cid}" if cid else "(no shot: place matches it like a dropped recording, in any "
        "GTA video that did not turn other creators' clips off)") + f": {secs_:.0f} s of \"{title[:70]}\" ({chan}, {SITES[req['site']]}) "
        f"from {_clock(a2)} - credited: {GC.credit_line(cr)}" + (" - a vertical clip: the video crops it to 16:9" if tall else ""))
    if (m.get("creator") or {}).get("note"):
        say(f"[gta6] {gid}: {m['creator']['note']}")
    say(f"[gta6] LOOK at its sheet ({', '.join(sheets) or f'none - its tag sheet: library/gta6/gameplay/{gid}/sheet.jpg'}; one frame a "
        f"second): the RIGHT moment, really {GC.GAME_NAME.get(g, g)} gameplay (not a trailer, not another game), no facecam, no channel "
        f"logo / watermark, no burnt-in captions (their HUD is fine). Clean: python -m studio.gta6 gameplay ok {gid} (place leaves it "
        f"out until then); else python -m studio.gta6 gameplay remove {gid}, then other seconds (--from / --to) or another link")
    if tag:
        G.gameplay_tag(gid, say=say)
    return {"gid": gid, "cue": cid, "channel": chan, "title": title, "url": src_url, "t": round(a2, 1), "seconds": round(secs_, 1),
            "site": req["site"], "sheets": sheets, "credit": GC.credit_line(cr)}


# ------------------------------------------------------------------------------------------------ the page's background jobs
def _quiet(*_a, **_k):
    pass


def jobs(n=JOBS_KEEP):
    """the newest link jobs (state.json "link_<id>"), newest first: {id, status running|done|error|stopped, stage, cue, script, site,
    url, a, b, error, code, params, gid, channel, title, at (the second it starts in their video), t (its last change), started}"""
    from studio import gta6 as G
    st, seen = G._st(), {}                                # (2026-11-22: every link job from this one read - a G.job() each parsed
    out = [dict(G.job_of(st, k, seen), id=k[5:]) for k in st if k.startswith("link_")]   # state.json again, the page's every poll)
    return sorted(out, key=lambda j: -(j.get("started") or j.get("t") or 0))[:n]


def job(jid):
    from studio import gta6 as G
    if not re.fullmatch(r"[0-9a-f]{6,24}", str(jid or "")):
        return None
    j = G.job("link_" + jid)
    return dict(j, id=jid) if j else None


def busy(cue, script=None, url=None):
    """a link of this shot is still downloading (a link with no shot: one of the same video - two different videos may load at
    once) -> its job, else None"""
    return next((j for j in jobs() if j.get("status") == "running" and j.get("cue") == cue and (j.get("script") or None) == (script or None)
                 and (cue or url is None or j.get("url") == url)), None)


def _prune():
    from studio import gta6 as G
    with G._state_lock():                                 # (2026-11-17: this process's threads AND the other processes - studio.jsonio)
        st = G._st(strict=True)
        ks = sorted((k for k in st if k.startswith("link_")), key=lambda k: -((st[k] or {}).get("started") or (st[k] or {}).get("t") or 0))
        old = [k for k in ks[JOBS_KEEP - 1:] if (st[k] or {}).get("status") != "running"]
        if old:
            for k in old:
                st.pop(k, None)
            G._w(G.STATE_P, st)


def start(req, script=None, lang=None, own=None):
    """the page's Add: check_request()'s answer -> a background download in this process (thread gta6-link-<id>: a studio restart
    waits for it) -> the job id at once. own = a link with no shot (req "shotless"): the consent kept on its clip"""
    from studio import gta6 as G
    _prune()
    jid = uuid.uuid4().hex[:10]
    shotless = bool(req.get("shotless"))
    G._job("link_" + jid, status="running", stage="queue", started=time.time(), pid=os.getpid(), cue=req["cue"],
           script=None if shotless else script, site=req["site"], url=req["url"], link=req["link"][:600], a=req["a"], b=req["b"],
           game=req["game"], error="", code="", **({"shotless": True} if shotless else {}))
    threading.Thread(target=_run, args=(jid, req, None if shotless else script, lang, own), daemon=True,   # (V5.1: a shot's link carries
                     name=f"gta6-link-{jid}").start()                                                     #  its own OK too)
    return jid


def _run(jid, req, script, lang, own=None):
    from studio import gta6 as G
    J = lambda **kv: G._job("link_" + jid, **kv)
    last = [0.0]

    def prog(done, total, phase, note=""):
        now = time.time()
        if phase == "download" and now - last[0] < 2.0:
            return
        last[0] = now
        J(stage=phase, done=int(done or 0), total=int(total or 0))
    try:
        r = link(req["link"], req["cue"], req["a"], req["b"], script, req["game"], tag=False, say=_quiet, progress=prog, via="page",
                 lang=lang, own=own)
        J(stage="tag", gid=r["gid"], channel=r["channel"], title=r["title"])
        try:
            G.gameplay_tag(r["gid"], say=_quiet)
        except BaseException as e:                         # noqa: BLE001 - the recording's own row shows a tagging error
            print(f"[gta6] link {jid}: tagging failed ({str(e)[:120]})")
        J(status="done", stage="done", at=r["t"], **{k: r[k] for k in ("gid", "channel", "title", "url", "seconds", "credit")})   # (t = the job's own clock)
    except Refused as e:
        J(status="error", error=str(e)[:400], code=e.why, params=e.params)
    except LinkError as e:
        J(status="error", error=str(e)[:400], code=dl_code(e))
    except BaseException as e:                             # noqa: BLE001 - the page shows it
        J(status="error", error=(str(e) or type(e).__name__)[:300], code=dl_code(e))
