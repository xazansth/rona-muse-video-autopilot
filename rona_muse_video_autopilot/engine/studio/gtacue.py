# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CUE FINDER - a visual cue (exactly what is on screen while the narrator says a line) found in OTHER creators' YouTube gameplay
(the GTA 6 gameplay section, step 4 - 2026-11-11, Rona: footage from both sources - the member's own recordings first; other
creators' gameplay only as the member's explicit choice, credited, never pulled in silently).

  python -m studio.gta6 cuefind "<cue>" [--game gta5|gta6] [--n 5]
      YouTube search ("GTA 5 <cue>") -> per video (most relevant first, up to n): its captions with times + chapters + "most
      replayed" curve (studio.scripter.fetch, the YouTube lock) -> the second the cue is NAMED (caption windows sharing its words,
      a chapter titled with them, a replay peak nearby) -> only that window, +-10 s (studio.linkdl window download, the YouTube
      lock + a lane + the disk check) -> a frame sheet (one frame a second) -> research/gta_cues/finds/<cue>/ + finds.json.
      Every find is STUDY material: what the cue looks like, where it is, how it is framed (the capture list's WHERE / HOW).
  python -m studio.gta6 cuefind take <find id> --cue N [--from s --to s] [--script <sid>] [--game gta5] [--member-said-yes]
      the clean seconds of a find (LOOK at its sheet first: the RIGHT moment, really that game's gameplay - for GTA 6 not a trailer,
      not GTA 5 -, no facecam, no channel logo / watermark, no burnt-in captions - their HUD is fine) -> a recording in My gameplay
      for that cue, its creator kept (meta "creator": channel, url, title, seconds) - as the find's OWN game only (a GTA 5 find never
      becomes GTA 6; the game rules are applied again). `place` uses it only in a video that allows other creators' clips, credited
      in sources.json / CREDITS. --script: the script's consent must be there already (the page's OK on the notice, or a find
      request the member made on the page for that shot); else ASK the member (OPT_NOTICE) and only after their yes in chat add
      --member-said-yes - never by yourself.
  python -m studio.gta6 optin <slug | script id> on|off      (no on / off: only says the choice as it is - optin_state)
      the member's choice for THIS video (job.json options.creator_gameplay; off also takes the creator clips already placed out of
      it - drop_creator_shots: fetch fills those shots again) or for every video made from a script (its capture data; off = link /
      take never switch it back on by themselves, its find requests are cleared and its videos' placed creator clips taken out) -
      says once, in plain words, that YouTube's reused-content rules and Content ID apply, that fair use is their call and that every
      clip is credited.
  python -m studio.gta6 findshots [<sid | slug>] [--cue N] [--all] [--n 3] [--game gta5]   (2026-11-12: "find my GTA shots")
      the shots the member asked Claude to find (the page's "Let Claude find it" / "Find all my missing shots": find requests on
      the script's capture data, each with the game the page's list showed - every request runs at once, a GTA 6 one before its
      release day too: prelaunch_note) - or one cue, or every shot not recorded yet (--all; --game = which game's list, GTA 6 by default) -> cuefind on
      each cue's own words (WHAT / WHERE of the capture list) -> each find with its sheet and the exact take command. Claude LOOKS
      at every sheet (the RIGHT moment, really that game's gameplay, no facecam, no channel logo / watermark, no burnt-in captions;
      their HUD is fine) and takes only the clean seconds; a request is done once its cue has a recording. Its results are merged
      into the requests as they are at the end (the page may save or clear requests meanwhile - another process).
CONSENT (2026-11-12): other creators' clips go into the videos made from a script only with the member's OWN yes - the page's OK
on the notice (an ask box before the first link / find request), or in the console --member-said-yes / optin <script id> after
they said yes in chat to OPT_NOTICE - never as a side effect of a command: consent() records it on the script's capture data
(creator_gameplay, when, the notice shown, how). A script's consent covers the clips added FOR that script; `optin <slug>` (one
video) covers any; an explicit `optin <slug> off` / `optin <sid> off` always wins, and so does the later choice (the script's Turn
off after a video's own yes) - it takes the placed clips out again (sources.json, a GTA 6 Short's pool/gta6_pool.json): guard()
refuses a build / export that still holds one (the Shorts engine's build / render too), stale_render() a render made before
(the sound pass, app.status done, the Premiere Pro / CapCut exports). The marker is the bool "creator": true (is_creator_entry):
a Short's own source clips carry their uploader's name there and are never touched. A clip pasted as a link waits for Claude's
look (creator "checked": false until `gameplay ok <gid>`): place / pool leave it out until then.
CONSENT (V5.1, 2026-11-17 - AI-first gameplay: Claude fills every gameplay shot by itself, studio.gtafill): ONE switch per member,
"Use other creators' clips (credited)" - library/gta6/creator_consent.json (consent_p(), worked out from ROOT at call time), written
ONLY on the member's own act: the page's button (its notice kept exactly as shown: page_notice("member") = gta6.ai.notice in the
page's language), its Turn off (after an ask box), or the console after the member's own yes / no in chat:
  python -m studio.gta6 consent [on --member-said-yes | off]     (bare: only says the state - never records one)
On = every GTA video takes any checked creator clip (opt_state "member", like a video's own optin); off = a master off that voids
every OLDER on (a script's consent, a per-clip OK, a video's own optin) and takes their clips out of the videos again
(set_member_consent: drop_creator_shots, busy / stale named); the later choice wins; a video's own `optin <slug> off` still beats
everything. Old per-script consents and per-clip OKs stay valid while the switch is unchosen (no migration).
A link with NO shot (2026-11-17, the Footage tab's first card "Get gameplay from a link": Rona wanted the link option up front,
for members without a GTA 6 script too) is a clip of the member's own choosing for ANY of their GTA videos: no script, its OWN
consent on the clip (creator "ok": {t, via, notice | again, lang} - the member's OK on the page's notice, or that OK already on record
for an earlier such clip: own_record) -> opt_state "own" for a video with no explicit choice (own_any), and creator_allowed lets it
into "script" / "own" videos; an explicit off (`optin <slug> off`, its script's Turn off) still wins and takes it out.
GAME RULES (game_check): never a leak or a datamine (every game; glued forms like #gta6leaks and the members' languages too); an
older game's clip never has GTA 6 in its title (GTA 6 / VI, Vice City, Leonida, Lucia, Jason, Port Gellhorn ..., "the next GTA")
and, before GTA 6's release day, is never a test / dev build or "early footage" video. GTA 6 (the title checks): a mod / fan-made /
concept / remake / trailer / RP / FiveM / Roblox / emulator / PC (GTA 6 is on PS5 / Xbox Series only) / "GTA 5 graphics" video, a
title that names another game without GTA 6 (an older GTA - the 2002 Vice City and its Definitive Edition too -, Cyberpunk, Watch
Dogs, Mafia ...) or a comparison (vs another game, side by side) never is gameplay, and the newest uploads come first.
GTA 6 LINKS AND FINDS ARE OPEN BEFORE ITS RELEASE DAY TOO (2026-11-17, Rona: "yea open it fully, we are just two day away and mostly
they can find good videos, but it helps catch bugs anyways instead of waiting for 19, no restriction"): nothing is refused for its
date any more - before the release day a GTA 6 link / search / find request runs like any other (prelaunch_note: one plain line,
never a stop), and an upload from before the first unlock (an exact upload time before midnight of the release day in UTC+14; a day
more than a day before it - YouTube's upload day is the UTC one) is only flagged for Claude's look (gta6_date_note: most such
videos are trailers, mods or fakes - LOOK extra carefully). The title checks above, the consent, the credits, the 60-s window and
Claude's look before a clip is used (gameplay ok) all stay.

Never yt-dlp by hand and never a retry loop after a YouTube block: every YouTube call goes through the tool's locks and lanes."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import datetime as _dt, glob, json, os, re, shutil, subprocess, tempfile, time
from studio import jsonio as JIO  # noqa: E402  (files the page reads while a job thread / another process rewrites them)
from studio import statcache as SCC  # noqa: E402  (2026-11-22: copies of what studio.gta6's poll caches share - own_clips)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIND_D = os.path.join(ROOT, "research", "gta_cues", "finds")            # git-ignored: study material, never shipped
PAD = 10.0                       # s downloaded before / after the second the cue is named
WIN = 8.0                        # s of their words scored together
MIN_SCORE = 0.5                  # a window must share at least half of the cue's distinctive words (or a chapter must name them)
MAX_DUR = 3 * 3600               # a video longer than this is skipped (a stream VOD)
OPT_NOTICE = ("Other creators' gameplay in YOUR video: it is credited in the description (CREDITS), YouTube's reused-content rules "
              "and Content ID still apply (a clip can be claimed or the video limited), and whether it is fair use is your call - "
              "your own recordings never carry that risk.")   # (what Claude says in the console; the page shows its own: page_notice)
# the page's own notices - a consent the PAGE recorded keeps exactly the text it showed, in the member's language (2026-11-17 verify F4:
# the record said "in YOUR video" while the page had said "in YOUR GTA 6 videos"): "script" = a script's shots (Paste a link / Let
# Claude find it), "own" = the Footage tab's Get gameplay from a link row (a clip for no shot)
NOTICE_KEYS = {"script": "gta6.link.notice", "own": "gta6.glink.notice", "member": "gta6.ai.notice"}
# (V5.1) the member's ONE switch - what Claude says in the console (in the member's language); the page shows gta6.ai.notice
MEMBER_NOTICE = ("Claude fills the shots you have not recorded with clips from other creators' public gameplay videos and live "
                 "streams. Every clip is credited to its creator in the description, YouTube's reused-content rules and Content ID "
                 "still apply (a clip can be claimed or the video limited), and whether it is fair use is your call - your own "
                 "recordings always come first and never carry that risk. You can turn it off any time.")
SITE_NAME = {"youtube": "YouTube", "x": "X", "tiktok": "TikTok", "twitch": "Twitch", "kick": "Kick"}
GAME_NAME = {"gta6": "GTA 6", "gta5": "GTA 5", "online": "GTA Online", "sa": "GTA San Andreas", "iv": "GTA IV", "rdr2": "Red Dead Redemption 2"}
# a GTA 6 video that is no real gameplay (the title says it): a mod, a fan-made / concept / remake one, GTA 6 "in GTA 5", a trailer
# (re-upload, breakdown - the official pack has Rockstar's own), a game made in another game (Roblox, Minecraft, Fortnite, Dreams,
# FiveM / RP servers), an emulator or a console GTA 6 never came out on (2026-11-12: the reviewers' launch-week titles)
NOT_REAL_RX = re.compile(
    r"\b(?:mods?|modded|modding|fan[- ]?(?:made|film|trailer|concept|version|remake)|concept|remake|remade|recreat\w*|"
    r"unreal engine|ue ?5|(?:in|inside|into) gta ?(?:5|v)\b|gta ?(?:5|v) (?:graphics|engine|mod)|graphics mod|ray[- ]?tracing mod|"
    r"realistic (?:graphics|mod)|beta build|dev(?:elopment)? (?:build|footage)|early (?:build|footage|development)|"
    r"ai[- ]?generated|made with ai|fake|trailers?|re-?uploads?|roblox|minecraft|fortnite|dreams|five ?m|rp|role ?play\w*|emulat\w*|"
    r"ps ?[34]|playstation ?[34]|xbox ?(?:one|360)|mobile|android|iphone|pc|steam deck|nintendo)\b", re.I)   # (GTA 6: PS5 / Xbox Series only)
# letter lookarounds, not \b: the glued forms count too (#gta6leaks, GTA6LEAKED), a word inside another never does (bleak); the
# reviewers' launch-week titles in the members' languages too (es filtración / filtrado, pt vazou / vazamento, de geleakt /
# durchgesickert, nl gelekt, ar تسريب / مسرب)
LEAK_RX = re.compile(r"(?<![a-z])(?:leak(?:s|ed|er|ers|ing)?|data[- ]?min(?:e|es|ed|er|ers|ing)|filtraci[oó]n(?:es)?|filtrad[oa]s?|"
                     r"vazad[oa]s?|vazamentos?|vazou|geleakt|durchgesickert|gelekt)(?![a-z])|تسريب|مسرب", re.I)   # never used, whatever the game
# GTA 6 named in a title: "GTA 6" / "GTA VI" (glued too: gta6gameplay) or a name only GTA 6 has (never "Vice City" alone: the 2002
# game is called that too)
_SIX_ONLY = r"leonida(?: keys)?|vice beach|port gellhorn|grassrivers|ambrosia|mount kalaga|kalaga|lucia|jason duval|caminos"
SIX_TITLE_RX = re.compile(r"(?<![a-z])(?:gta|grand theft auto)\s*[:\-]?\s*(?:6(?!\d)|vi(?![a-z])|six(?![a-z]))|\b(?:" + _SIX_ONLY + r")\b", re.I)
# ...and for an older game's clip every hint of GTA 6 (studio.gta6 GTA6_RE's names, "the next GTA", Vice City not followed by Stories)
SIX_NAMES_RX = re.compile(SIX_TITLE_RX.pattern + r"|\b(?:jason|duval|next gta|gta next)\b|\brockstar['’]?s next (?:game|gta|title)\b|"
                          r"\bvice city\b(?! stories)", re.I)
# another GTA game: GTA 5 / IV / III / 2 / 1 / Online / San Andreas / Liberty City / Chinatown / the 2002 Vice City (+ Stories, the
# Definitive Edition, the trilogy) / London / Advance, Red Dead
OTHER_TITLE_RX = re.compile(r"(?<![a-z])(?:gta|grand theft auto)\s*[:\-]?\s*(?:5|v|five|iv|4|iii|3|ii|2|1|online|san andreas|liberty city|"
                            r"chinatown|vice city|london|advance|(?:the\s+)?trilogy)(?![a-z0-9])|(?<![a-z])gta(?:5|v|iv|4|iii|3|ii|2|sa|o)(?![a-z0-9])|"
                            r"\bsan andreas\b|\bred dead\b|\brdr ?2?\b|\bdefinitive edition\b|\bvice city stories\b", re.I)
# the other open-world games YouTube mixes into GTA searches (named by their game titles - never a common word: "the mafia", "a bully")
NON_GTA_RX = re.compile(r"\b(?:cyberpunk|watch ?_?dogs|saints row|sleeping dogs|just cause \d|far cry(?: \d| primal| new dawn)?|"
                        r"mafia(?::| -)? ?(?:the old country|definitive edition|ii|iii|2|3|1|trilogy)|forza horizon|forza motorsport|"
                        r"need for speed|midnight club|spider-?man|yakuza|like a dragon|assassin['’]?s creed|days gone|starfield|max payne|"
                        r"l\.?a\.? noire|sunset overdrive|dying light|test drive unlimited|crazy taxi|driver san francisco|"
                        r"(?:euro|american) truck simulator|beamng|city car driving|true crime(?:: streets| new york)|"
                        r"bully(?: scholarship| anniversary)|hitman (?:3|iii|2|ii|world of assassination|blood money|absolution)|"
                        r"infamous(?: second son| 2| first light)|the crew(?: 2| motorfest))\b", re.I)
VS_RX = re.compile(r"\b(?:comparison|compared|side[- ]by[- ]side)(?![a-z])", re.I)      # split screen / mixed footage: always
VERSUS_RX = re.compile(r"\b(?:vs|versus)(?![a-z])", re.I)          # "GTA 6 vs GTA 5" / "vs real life" (never "Lucia vs the police")
IRL_RX = re.compile(r"\b(?:real life|irl)\b", re.I)
# before GTA 6 is out a "test build" / "dev build" / "early footage" video of ANY game title is the GTA 6 leak (the 2022 one was
# "test build footage" of "Rockstar's next game") - the older-game check refuses them until the release day
BUILD_RX = re.compile(r"\b(?:test|dev(?:elopment)?|beta|alpha|early|internal|prototype|debug)[- ]?builds?\b|\bearly (?:gameplay )?footage\b|"
                      r"\bpre-?alpha\b|\bunreleased (?:footage|gameplay)\b", re.I)
SP_WEEK, SP_MONTH, SP_YEAR = "EgQIAxAB", "EgQIBBAB", "EgQIBRAB"   # YouTube search: uploaded this week / month / year + videos only


def _j(p, d=None):
    """(2026-11-17) studio.jsonio: on Windows a read that meets a rewrite is read again instead of answering d"""
    return JIO.read_json(p, d)


def _w(p, obj):
    """(2026-11-17) studio.jsonio: a temp file per process + thread + call, the replace tried again while a reader holds the file"""
    JIO.write_json(p, obj)


def _slug(s, n=40):
    return (re.sub(r"[^a-z0-9]+", "_", str(s or "").lower()).strip("_") or "cue")[:n]


def _cue_toks(cue):
    """the cue's distinctive words (stemmed like the moment search; GTA / game words and stop words out)"""
    from studio import gta6 as G
    return [t for t in dict.fromkeys(G._toks(cue)) if t not in {"gta", "gtav", "gta5", "gta6", "game", "grand", "theft", "auto"}]


def locate(cue, words, chapters=None, heat=None):
    """the second the cue is named in a video -> [(score, t, why)] best first. words = [(t, word)] (studio.mapping.vtt_words);
    chapters = [{"t", "title"}]; heat = {"step", "v"} (YouTube's most-replayed curve). A caption window of WIN s scores the
    share of the cue's words it says (stemmed); a chapter whose title shares them scores as much at its start + 2 s; a replay peak
    (>= 0.6) within 20 s adds 0.15."""
    from studio import gta6 as G
    ct = set(_cue_toks(cue))
    if not ct:
        return []
    out = []
    toks = [(t, set(G._toks(w))) for t, w in words]
    for k, (t0, ws0) in enumerate(toks):
        if not (ws0 & ct):                              # a window is anchored on a word that NAMES the cue: the hit is that second
            continue
        seen = set()
        for t, ws in toks:
            if t0 - 2.0 <= t < t0 + WIN - 2.0:            # (the words just before it count too: "the hidden UFO")
                seen |= ws
        sc = len(ct & seen) / len(ct)
        if sc >= MIN_SCORE:
            said = " ".join(w for t, w in words if t0 - 2.01 <= t < t0 + WIN - 2.0)
            out.append([sc, t0, f'their words: "{said[:90]}"'])
    for c in chapters or []:
        sc = len(ct & set(G._toks(c.get("title") or ""))) / len(ct)
        if sc >= MIN_SCORE:
            out.append([sc + 0.05, float(c.get("t") or 0) + 2.0, f'chapter "{(c.get("title") or "")[:60]}"'])
    if heat and heat.get("v") and heat.get("step"):
        peaks = [k * heat["step"] for k, v in enumerate(heat["v"]) if v >= 0.6]
        for o in out:
            if any(abs(o[1] - p) <= 20 for p in peaks):
                o[0] += 0.15; o[2] += " + a replay peak"
    out.sort(key=lambda o: (-o[0], o[1]))
    best = []
    for o in out:                                       # one hit per 30 s of their video (the window covers it)
        if all(abs(o[1] - b[1]) > 30 for b in best):
            best.append(tuple(o))
    return best


SHORT_CLIP = 240.0               # a video up to this long whose TITLE names the cue is a clip OF it (no narration to read)
SILENT_CLIP = 600.0              # ...up to this long when nobody talks over it (no captions / under QUIET_WPM) and its title names ALL the cue
QUIET_WPM = 60.0                 # caption words a minute below which a video is a silent gameplay clip, not a narrated one (~150)


def title_hit(cue, title, dur, heat=None, words=None):
    """a clip whose title names the cue (2/3 of its words at least; up to SHORT_CLIP s) - often silent, so its captions never name it
    -> [(score, t, why)]: its most-replayed second (past its first 5 %: the intro everyone watches), else about 30 % in. A clip
    nobody talks over (words given: none, or under QUIET_WPM a minute) whose title names ALL of the cue counts up to SILENT_CLIP s
    (an IGN / easter-egg clip of 4-7 min); the 1-s sheet is still looked at before anything is taken."""
    from studio import gta6 as G
    ct = set(_cue_toks(cue))
    dur = float(dur or 0)
    if not ct or not dur:
        return []
    sc = len(ct & set(G._toks(title or ""))) / len(ct)
    quiet = words is not None and len(words) / (dur / 60.0) < QUIET_WPM
    if sc < 0.66 or dur > (SILENT_CLIP if quiet and sc >= 1.0 else SHORT_CLIP):
        return []
    t = dur * 0.3
    if heat and heat.get("v") and heat.get("step"):
        ks = [i for i in range(len(heat["v"])) if i * heat["step"] >= dur * 0.05] or list(range(len(heat["v"])))
        k = max(ks, key=lambda i: heat["v"][i])
        t = k * heat["step"] + heat["step"] / 2
    t = max(0.0, min(t, dur - WIN))
    return [(round(sc * 0.8, 2), round(t, 1), f'the title names it (a {int(dur)} s clip of it{", nobody talks over it" if quiet else ""})')]


def _search_url(q, sp=None):
    from urllib.parse import quote_plus
    return f"https://www.youtube.com/results?search_query={quote_plus(q)}" + (f"&sp={sp}" if sp else "")


def search_cached(q, n, sp=None, fresh=False):
    """(V5.1, the fill's request budget) would _search(q, n, sp, fresh) be answered from the Niche Finder's 24-h cache (no YouTube)?"""
    try:
        import hashlib
        from studio import nichefinder as NF
        k = hashlib.md5(f"{_search_url(q, sp)}|{max(10, n * 3)}".encode()).hexdigest()[:16]
        return bool(NF._cached(os.path.join(NF.CACHE, "search", k + ".json"), NF.SEARCH_TTL, fresh))
    except Exception:                                     # noqa: BLE001 - unknown: counted as a request
        return False


def _search(q, n, sp=None, fresh=False):
    """YouTube search (the Niche Finder's flat search: cached, the shared YouTube lock, a block stops it) -> entries; sp = a search
    filter (SP_WEEK / SP_MONTH / SP_YEAR: uploaded this week / month / year); "ts" = the approximate upload time YouTube shows.
    fresh (V5.1, the fill's launch re-fill) = a NUMBER of seconds: a cached search older than that is read again (NF._cached reads
    True as "only what is older than 6 h")"""
    from studio import nichefinder as NF
    ents = NF._search_flat(_search_url(q, sp), max(10, n * 3), fresh=fresh) if fresh else NF._search_flat(_search_url(q, sp), max(10, n * 3))
    out = []
    for e in ents or []:
        vid = e.get("id") or e.get("vid")
        d = e.get("duration") or e.get("dur") or 0
        # 11 characters = a video id (a PL... playlist in the results is none)
        if not vid or len(str(vid)) != 11 or (d and (d < 60 or d > MAX_DUR)) or e.get("short") or "/shorts/" in str(e.get("url") or ""):
            continue
        out.append({"vid": vid, "title": e.get("title") or "", "channel": e.get("channel") or e.get("uploader") or "",
                    "duration": d, "views": e.get("views") or e.get("view_count"), "ts": e.get("ts") or e.get("timestamp")})
    return out


# ------------------------------------------------------------------------------------------------ GTA 6 before / after its release day
def launch_day():
    """GTA 6's release day (farm.json dates.launch) as a date"""
    from studio import gta6 as G
    return G._d(G.farm()["dates"]["launch"])


def launched(d=None):
    from studio import gta6 as G
    return (d or G.today()) >= launch_day()


def now():
    """the GTA 6 clocks' time (V5.1, 2026-11-17 - the release clock unlocked() and the tools' clock gates_open()): time.time().
    Tests: RONA_GTA6_NOW=<epoch s>, else a test day (RONA_GTA6_TODAY=YYYY-MM-DD) alone = noon UTC of that day"""
    v = os.environ.get("RONA_GTA6_NOW")
    if v:
        try:
            return float(v)
        except ValueError:
            pass
    d = os.environ.get("RONA_GTA6_TODAY")
    if d:
        try:
            x = _dt.date.fromisoformat(d)
            return _dt.datetime(x.year, x.month, x.day, 12, tzinfo=_dt.timezone.utc).timestamp()
        except ValueError:
            pass
    return time.time()


def unlocked(t=None):
    """GTA 6 can be played somewhere (V5.1 - the RELEASE clock): now() >= unlock_ts() = the release day's midnight in UTC+14 (2026-11-18
    10:00 UTC). launched() goes by the LOCAL date (>= 11-19): on 11-18 it is still False for nearly every member - the AI fill and the
    clip memory use this instead. Since 2026-11-17 14:45 UTC the TOOLS open earlier (gates_open); this stays the RELEASE clock"""
    return (now() if t is None else float(t)) >= unlock_ts()


GATES_TS = _dt.datetime(2026, 11, 17, 14, 45, tzinfo=_dt.timezone.utc).timestamp()


def gates_open(t=None):
    """the GTA 6 TOOLS' clock (2026-11-17 14:45 UTC, the owner: "unlock it now that way we can catch bugs instead of waiting the next
    day"): now() >= GATES_TS (tests: RONA_GTA6_NOW / RONA_GTA6_TODAY, as now()). It opens the tools before the game is out: the GTA 6
    Stream Farm card's Start (GTA 6) and its launch state, Live now's GTA 6 mode, the clip memory's GTA 6 filing (a moment from
    before the release is tagged "before_release": true), the AI fill's automatic start and normal budgets. unlocked() / unlock_ts()
    stay the RELEASE clock: the fill's re-fill passes (+2 / 6 / 12 / 24 h after the release), the search date filters, "later" for
    a shot with nothing clean, the "uploaded before GTA 6 came out: LOOK extra carefully" notes, the fake / leak / mod / trailer
    title checks and every countdown / "comes out" line"""
    return (now() if t is None else float(t)) >= GATES_TS


def prelaunch_note():
    """the one plain line before GTA 6's release day (2026-11-17, Rona: "open it fully ... no restriction" - a GTA 6 link, search or
    find request runs anyway; this is never a stop): what most "gameplay" videos before it are, and to LOOK at every clip"""
    L = launch_day().isoformat()
    return (f"GTA 6 isn't out yet (it comes out on {L}) - most 'gameplay' videos before then are trailers, mods or fakes: LOOK at "
            f"every clip's sheet extra carefully (really GTA 6 gameplay, not a trailer, a mod, a fan-made video or another game)")


def _day_of(v):
    """an upload day as YouTube / this tool writes it ("YYYYMMDD" or "YYYY-MM-DD") -> a date, else None"""
    s = str(v or "").strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        s = s.replace("-", "")
    return _ymd(s)


def gta6_date_note(upload_date=None, ts=None, slack_days=0):
    """another creator's GTA 6 video uploaded before anyone could play it (an exact upload time - ts with slack_days 0 - before
    unlock_ts(); else the upload day, YouTube's UTC one, more than a day before the release day; an approximate time - a search
    result's "2 days ago" - with slack_days of doubt) -> a plain note for Claude's look, else None. NEVER a refusal (2026-11-17: GTA 6
    links and finds are open before the release day too): most such videos are trailers, mods or fakes - LOOK extra carefully"""
    L = launch_day()
    try:
        tsf = float(ts) if ts not in (None, "") else None
    except (TypeError, ValueError):
        tsf = None
    day, approx, early = None, False, False
    if tsf is not None and not slack_days:                # the video page's exact upload time
        try:
            day, early = _dt.datetime.fromtimestamp(tsf, _dt.timezone.utc).date(), tsf < unlock_ts()
        except (OverflowError, OSError, ValueError):
            tsf = None
    if day is None and _day_of(upload_date):              # its upload day (YouTube: the UTC one)
        day = _day_of(upload_date)
        early = day < L - _dt.timedelta(days=1)
    if day is None and tsf is not None:                   # an approximate time (a search result): slack_days of doubt
        try:
            day, approx = _dt.datetime.fromtimestamp(tsf, _dt.timezone.utc).date(), True
            early = tsf + float(slack_days or 0) * 86400 < unlock_ts()
        except (OverflowError, OSError, ValueError):
            day = None
    if day is None or not early:
        return None
    return (f"uploaded {'about ' if approx else ''}on {day.isoformat()}, before GTA 6 came out ({L.isoformat()}): most such videos are "
            f"trailers, mods or fakes - LOOK extra carefully")


def unlock_ts():
    """the first second GTA 6 can be played anywhere: midnight of its release day in the first time zone (UTC+14) - an upload whose
    exact time is earlier can never be real gameplay (later ones on the release day's UTC eve can: Asia / Oceania play first)"""
    L = launch_day()
    return _dt.datetime(L.year, L.month, L.day, tzinfo=_dt.timezone(_dt.timedelta(hours=14))).timestamp()


def _ymd(v):
    if v and re.fullmatch(r"\d{8}", str(v)):
        try:
            return _dt.date(int(str(v)[:4]), int(str(v)[4:6]), int(str(v)[6:]))
        except ValueError:
            return None
    return None


def gta6_check(title="", upload_date=None, ts=None, slack_days=0, need_date=False):
    """why another creator's video can be no real GTA 6 gameplay - its TITLE -> None (it may be used) or (code, plain reason):
      leak / not_real / other_game   the title says leak / datamine (#gta6leaks, filtración ... too), mod / fan-made / concept /
                  remake / trailer / RP / FiveM / Roblox / an emulator / PC / "GTA 5 graphics" ..., names another game without GTA 6
                  (an older GTA, the 2002 Vice City, Cyberpunk, Mafia ...), or compares (vs another game / real life, side by side).
    Its date never refuses it (2026-11-17, Rona: "open it fully ... no restriction" - before the release day too): upload_date /
    ts / slack_days are only read by gta6_date_note (a note for Claude's look), need_date is kept for the old callers"""
    t = str(title or "")
    m = LEAK_RX.search(t)
    if m:
        return "leak", f"its title says \"{m.group(0)}\": a leak or a datamine is never used"
    m = NOT_REAL_RX.search(t)
    if m:
        return "not_real", (f"its title says \"{m.group(0)}\": a mod, a trailer, a fan-made / concept video, a game made in another "
                            f"game or an emulator is never real GTA 6 gameplay")
    six = SIX_TITLE_RX.search(t)
    m = OTHER_TITLE_RX.search(t) or NON_GTA_RX.search(t)
    if m and not six:
        return "other_game", f"its title names \"{m.group(0)}\", not GTA 6: another game's footage never passes as GTA 6"
    m = VS_RX.search(t) or (VERSUS_RX.search(t) if OTHER_TITLE_RX.search(t) or NON_GTA_RX.search(t) or IRL_RX.search(t) else None)
    if m:
        return "other_game", f"its title says \"{m.group(0)}\": a comparison mixes in another game's (or real life's) footage"
    return None


def gta6_refusal(title="", upload_date=None, ts=None, slack_days=0, need_date=False):
    """gta6_check's plain reason only (None: it may be used)"""
    r = gta6_check(title, upload_date, ts, slack_days, need_date)
    return r[1] if r else None


def game_check(game, title="", upload_date=None, ts=None, slack_days=0, need_date=False):
    """the rules for another creator's clip of `game` -> None (it may be used) or (code, plain reason): GTA 6 = gta6_check (its
    title); every other game: never a leak / datamine ("leak" - glued forms too: #gta6leaks), before GTA 6's release day never a test
    / dev build or "early footage" video ("leak": that is the GTA 6 leak), and never a title that names GTA 6 - GTA 6 / VI, Vice
    City, Leonida and GTA 6's places and people (Lucia, Jason, Port Gellhorn ...), "the next GTA" ("six_name": a GTA 6 video sent as
    GTA 5 - an older game's lines only ever get that game's footage)"""
    g = game or "gta6"
    if g == "gta6":
        return gta6_check(title, upload_date, ts, slack_days, need_date)
    t = str(title or "")
    m = LEAK_RX.search(t)
    if m:
        return "leak", f"its title says \"{m.group(0)}\": a leak or a datamine is never used"
    m = None if launched() else BUILD_RX.search(t)
    if m:
        return "leak", (f"its title says \"{m.group(0)}\": before GTA 6 is out, a test / dev build video is the GTA 6 leak - never "
                        f"used (take a video of the released game's gameplay)")
    m = SIX_NAMES_RX.search(t)
    if m:
        nm = GAME_NAME.get(g, g.upper())
        return "six_name", f"its title names \"{m.group(0)}\" - GTA 6, not {nm}: take a video of {nm} gameplay"
    return None


def _sp_since_launch():
    """the YouTube search filter that keeps GTA 6 results fresh after its release day: this week, this month, then this year -
    None before it (2026-11-17: searches are open then too; every video is from before the release day anyway)"""
    from studio import gta6 as G
    days = (G.today() - launch_day()).days
    if days < 0:
        return None
    return SP_WEEK if days <= 6 else SP_MONTH if days <= 30 else SP_YEAR


def _lab_sources():
    """script_lab/sources/ (studio.scripter.fetch's per-video cache: a video with its transcript.txt there is read with no request)"""
    from studio import scripter as SC
    return SC.D("sources")


def _sources(vid):
    """their captions (words with times) + chapters + replay curve + meta (studio.scripter.fetch under the YouTube lock; cached)"""
    from studio import mapping as MP, scripter as SC
    from studio.ytlock import YtLock
    with YtLock():
        d = SC.fetch(f"https://www.youtube.com/watch?v={vid}", with_channel=False)
    vtt, meta = MP._cached_vtt(vid)
    return (MP.vtt_words(vtt) if vtt else []), meta or _j(os.path.join(d, "meta.json"), {}) or {}


def _download(vid, a, b, out):
    from studio import linkdl, ytlock
    with ytlock.downloading(f"a cue find ({vid} {a:.0f}-{b:.0f} s)"):
        return linkdl.download(f"https://www.youtube.com/watch?v={vid}", out, max_h=1080, window=(a, b)) or {}


def _sheet(clip, d, k):
    from studio import mapping as MP
    tmp = tempfile.mkdtemp(prefix="rona_find_")
    try:
        frames, _cuts = MP._ffmpeg_frames(clip, tmp, every=1.0)
        sh = MP._sheets(frames, k, d, pre="find", every=1.0) if frames else []
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return [os.path.relpath(p, ROOT).replace(os.sep, "/") for p, _a, _b in sh]


def cue_dir(cue, game="gta5"):
    """the folder of a cue's finds (one game's finds per folder)"""
    cue = re.sub(r"\s+", " ", str(cue or "")).strip()
    return os.path.join(FIND_D, _slug(cue) if game == "gta5" else f"{_slug(cue)}_{game}")


def cuefind(cue, game="gta5", n=5, say=print, note=True, max_finds=None, fresh=False, budget=None, exclude=(), sp=None, prelaunch=None):
    """the module docstring -> the finds (finds.json of that cue); note=False: the caller already said the pre-launch line.
    V5.1 (studio.gtafill - every old caller passes none of these and gets exactly the old behaviour): max_finds = stop after that
    many NEW finds; fresh = a number of seconds for the search cache (_search); budget = the fill's request budget: budget.take(
    "search" | "read" | "dl") before the uncached search, each uncached caption read and each window - its BudgetOut (the budget,
    the disk, a YouTube block) ends the loop with what it has (budget.stopped = its code); exclude = video ids never read (rejected /
    already read for that shot); sp / prelaunch given = used instead of _sp_since_launch() / not launched() (the fill's ONE clock).
    It returns EVERY find of the cue's folder (it starts from finds.json)"""
    from studio import gta6 as G
    game = G.gp_game(game) or "gta6"
    cue = re.sub(r"\s+", " ", str(cue or "")).strip()
    if len(_cue_toks(cue)) < 1:
        raise SystemExit("cuefind: say what is on screen - the place / thing / action, e.g. \"the UFO on Mount Chiliad at 3 am\"")
    label = {"gta5": "GTA 5", "gta6": "GTA 6", "online": "GTA Online"}.get(game, game.upper())
    six = game == "gta6"
    pre = (not launched()) if prelaunch is None else bool(prelaunch)
    if six and pre and note:                              # (2026-11-17: open before the release day too - one plain line, no stop)
        say("[cuefind] " + prelaunch_note())
    q = f"{label} {cue}"
    d = cue_dir(cue, game)
    os.makedirs(d, exist_ok=True)
    spx = (_sp_since_launch() if sp is None else sp) if six else None
    say(f"[cuefind] YouTube: {q!r} ..." + (" (uploads since GTA 6 came out)" if six and spx else ""))
    ex = {str(x) for x in exclude or ()}
    finds, tried = (_j(os.path.join(d, "finds.json"), {}) or {}).get("finds", []), 0
    have = {(f["vid"], int(f["window"][0])) for f in finds}
    new_n = 0
    kw = {"fresh": fresh} if fresh else {}

    class _Out(Exception):
        pass

    def spend(kind):                                      # (V5.1) the fill's budget: its BudgetOut ends the loop with what it has
        if budget is None:
            return
        try:
            budget.take(kind)
        except Exception as e:                            # noqa: BLE001 - studio.gtafill.BudgetOut (blocked / budget / disk)
            if type(e).__name__ != "BudgetOut":
                raise
            budget.stopped = getattr(e, "code", "budget")
            raise _Out() from e
    try:
        if budget is not None and not search_cached(q, n, spx, fresh):
            spend("search")
        cands = (_search(q, n, spx, **kw) if six else _search(q, n, **kw))
    except _Out:
        cands = []
    ct = set(_cue_toks(cue))
    kept = []                                             # the game's rules on the titles (no leak; GTA 6: real gameplay only, an
    for e in cands:                                       # older game: never a GTA 6 video - YouTube mixes them into GTA searches)
        why = game_check(game, e["title"], None, e.get("ts"), slack_days=1)
        if why:
            say(f"[cuefind]   {e['vid']} {e['title'][:60]!r}: left out - {why[1]}")
        else:
            kept.append(e)
    if six:                                               # GTA 6: the newest first among equally named titles
        cands = sorted(kept, key=lambda e: (-len(ct & set(G._toks(e["title"]))), -float(e.get("ts") or 0)))
    else:
        cands = sorted(kept, key=lambda e: -len(ct & set(G._toks(e["title"]))))   # the titles that name it first (YouTube's order otherwise)
    for e in cands:
        if tried >= n or (max_finds is not None and new_n >= max_finds) or getattr(budget, "stopped", None):
            break
        if e["vid"] in ex:                                # (V5.1: rejected for this shot / already read for it)
            continue
        tried += 1
        try:
            if budget is not None and not os.path.exists(os.path.join(_lab_sources(), e["vid"], "transcript.txt")):
                spend("read")                             # (a new video's page read + caption track: its requests)
            words, meta = _sources(e["vid"])
        except _Out:
            break
        except (Exception, SystemExit) as x:              # noqa: BLE001 - one video's captions never stop the rest
            say(f"[cuefind]   {e['vid']}: no captions read ({str(x)[:90]})")
            if re.search(r"not a bot|429|blocked", str(x), re.I):
                say("[cuefind] YouTube blocks this PC for now - stopped (never a retry loop); try again in about an hour")
                if budget is not None:                    # (V5.1, the fill - 2026-11-17 review: only this loop stopped, so the next shot's
                    budget.stopped = "blocked"            #  search and reads met the bot check again, shot after shot: the fill's YouTube
                    try:                                  #  part stops here, noted in blocked.json as chananalyze notes a caption read's
                        from studio import nichefinder as NF   # block - the home internet: the whole PC waits ~1 h; a proxy: its lane)
                        NF._blocked(str(x).split("\n")[0])
                    except Exception:                     # noqa: BLE001 - the note is a help: the fill has stopped either way
                        pass
                break
            continue
        why = game_check(game, meta.get("title") or e["title"], meta.get("upload_date"), meta.get("timestamp"))
        if why:                                           # (the video page: its exact title)
            say(f"[cuefind]   {e['vid']}: left out - {why[1]}")
            continue
        note = gta6_date_note(meta.get("upload_date"), meta.get("timestamp")) if six else None   # (its date: a note, never a stop)
        hits = locate(cue, words, meta.get("chapters"), meta.get("heatmap"))
        if not hits:
            hits = title_hit(cue, meta.get("title") or e["title"], meta.get("duration") or e["duration"], meta.get("heatmap"), words)
        if not hits:
            say(f"[cuefind]   {e['vid']} {e['title'][:60]!r}: the cue is never named (captions / chapters)")
            continue
        sc, t, why = hits[0]
        dur = float(meta.get("duration") or e["duration"] or 0)
        a, b = max(0.0, t - PAD), (min(dur, t + WIN + PAD) if dur else t + WIN + PAD)
        if (e["vid"], int(a)) in have:
            say(f"[cuefind]   {e['vid']}: already found ({int(a)} s)")
            continue
        fid = f"{_slug(cue, 24)}-{e['vid']}-{int(a)}"
        clip = os.path.join(d, f"{e['vid']}_{int(a)}.mp4")
        try:
            spend("dl")
            got = _download(e["vid"], a, b, clip)
        except _Out:
            break
        except (Exception, SystemExit) as x:              # noqa: BLE001
            say(f"[cuefind]   {e['vid']}: the window did not download ({str(x)[:90]})")
            continue
        sheets = _sheet(clip, d, len(finds) + 1) if os.path.exists(clip) else []
        f = {"id": fid, "cue": cue, "game": game, "query": q, "vid": e["vid"], "url": f"https://www.youtube.com/watch?v={e['vid']}",
             "title": meta.get("title") or e["title"], "channel": meta.get("channel") or e["channel"], "window": [round(a, 1), round(b, 1)],
             "named_at": round(t, 1), "score": round(sc, 2), "why": why, "file": os.path.relpath(clip, ROOT).replace(os.sep, "/"),
             "sheets": sheets, "study": True, "credit": f"{meta.get('channel') or e['channel']} (YouTube)", "found": time.time(),
             "start": float((got or {}).get("window", [a])[0]) if isinstance((got or {}).get("window"), (list, tuple)) else a,
             **({"uploaded": meta["upload_date"]} if meta.get("upload_date") else {}), **({"note": note} if note else {})}
        finds.append(f)
        have.add((e["vid"], int(a)))
        new_n += 1
        say(f"[cuefind]   FOUND {fid}: {f['title'][:60]!r} ({f['channel']}) at {int(t // 60)}:{int(t % 60):02d} - {why} ({sc:.2f})"
            + (f" - {note}" if note else ""))
    _w(os.path.join(d, "finds.json"), {"cue": cue, "game": game, "query": q, "finds": finds})
    if finds:
        say(f"[cuefind] {len(finds)} find(s) in {os.path.relpath(d, ROOT)} - STUDY material. LOOK at each sheet (one frame a "
            f"second, its time on each tile): what the cue looks like, where it is, how it is framed. To USE one (only the member's "
            f"choice: the script's consent, or python -m studio.gta6 optin <slug> on for one video): python -m studio.gta6 cuefind take "
            f"<find id> --cue N --from <s> --to <s> [--script <script id>: the shot list it is for - only that script's videos take "
            f"it, and only its checklist counts it] (the clean seconds: the RIGHT moment, really {label} gameplay - no trailer, no "
            f"other game -, no facecam, no channel logo / watermark, no burnt-in captions; their HUD is fine)")
    else:
        say("[cuefind] nothing found - try other words for the cue (the place's name, the item, the action)")
    return finds


def find(fid):
    """a find by its id -> (the find, its folder)"""
    for d in (os.path.join(FIND_D, x) for x in (os.listdir(FIND_D) if os.path.isdir(FIND_D) else [])):
        for f in (_j(os.path.join(d, "finds.json"), {}) or {}).get("finds", []):
            if f.get("id") == fid:
                return f, d
    raise SystemExit(f"no find {fid!r} (python -m studio.gta6 cuefind \"<cue>\" lists them in research/gta_cues/finds/)")


def box_crop(box, w, h):
    """(V5.1) the look's box = [x, y, w, h] as FRACTIONS of the frame (the part that keeps none of a corner overlay) -> the 16:9 part
    of it, centred, in even pixels (x, y, w, h) - SystemExit when it keeps under 75 % of the frame's width (then it is not clean)"""
    try:
        bx, by, bw, bh = [float(v) for v in (box if isinstance(box, (list, tuple)) else str(box).split(","))][:4]
    except (TypeError, ValueError):
        raise SystemExit(f"--box x,y,w,h: four fractions of the frame (0-1), got {box!r}") from None
    if not (0 <= bx < 1 and 0 <= by < 1 and 0 < bw <= 1.0001 and 0 < bh <= 1.0001):
        raise SystemExit(f"--box x,y,w,h: fractions of the frame (0-1), got {box!r}")
    px, py, pw, ph = bx * w, by * h, min(bw, 1 - bx) * w, min(bh, 1 - by) * h
    if pw / ph > 16 / 9:                                  # wider than 16:9: its full height, the width centred
        nw, nh = ph * 16 / 9, ph
        px += (pw - nw) / 2
    else:                                                 # taller: its full width, the height centred
        nw, nh = pw, pw * 9 / 16
        py += (ph - nh) / 2
    if nw < 0.75 * w - 1:
        raise SystemExit(f"--box {box}: its 16:9 part keeps only {100 * nw / w:.0f} % of the frame's width (75 % at least) - not clean")
    ev = lambda v: max(2, int(v) // 2 * 2)
    return int(px) // 2 * 2, int(py) // 2 * 2, ev(nw), ev(nh)


def _wh(p):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", p],
                             capture_output=True, text=True, timeout=60).stdout.strip()
        w, h = (int(x) for x in out.split(",")[:2])
        return w, h
    except Exception:                                     # noqa: BLE001
        return None


def take(fid, cue, a=None, b=None, script=None, game=None, tag=True, say=print, member_yes=False, box=None, extra=None):
    """the module docstring -> the new recording's id (My gameplay, meta "creator"). member_yes = --member-said-yes: the member said
    yes in chat to OPT_NOTICE (only then may a script without consent get one). V5.1: box = [x, y, w, h] fractions of the frame ->
    the 16:9 part of it is kept (box_crop: refused under 75 % of the width - one corner overlay cut away); extra = merged into the
    creator meta in the SAME gameplay_add write (studio.gtafill: fill true, Claude's look)"""
    from studio import gta6 as G
    f, _d = find(fid)
    src = os.path.join(ROOT, f["file"])
    if not os.path.exists(src):
        raise SystemExit(f"{fid}: its clip is gone ({f['file']}) - run cuefind again")
    crop = None
    if box not in (None, "", []):
        wh = _wh(src)
        if not wh:
            raise SystemExit(f"{fid}: its clip's size could not be read - take it without --box")
        crop = box_crop(box, *wh)
    cid = G.cue_id(cue)
    if not cid:
        raise SystemExit("cuefind take: --cue N is needed (the capture list's shot this clip shows)")
    fg = G.gp_game(f.get("game")) or "gta6"
    g = G.gp_game(game) if game else fg
    if g != fg:                                           # a find is ITS game's footage: a GTA 5 find never becomes GTA 6
        raise SystemExit(f"cuefind take: {fid} was found as {GAME_NAME.get(fg, fg)} footage - it is never taken as "
                         f"{GAME_NAME.get(g, g)}: python -m studio.gta6 cuefind \"<what>\" --game {g} finds {GAME_NAME.get(g, g)} videos")
    why = game_check(fg, f.get("title"), f.get("uploaded"), None)   # (the rules again: its title - its date is never a stop, 2026-11-17)
    if why:
        raise SystemExit(f"cuefind take: {fid} is refused - {why[1]}")
    note = gta6_date_note(f.get("uploaded")) if fg == "gta6" else None
    if note:
        say(f"[cuefind] {fid}: {note} - take it only if its sheet shows real GTA 6 gameplay")
    mine = consent_for(script, member_yes, fcue=cid, say=say) if script else False   # never recorded as a side effect
    st = float(a) if a is not None else 0.0
    tmpd = tempfile.mkdtemp(prefix="rona_take_")
    out = os.path.join(tmpd, f"{cid}_{_slug(f['cue'], 30)}.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{st:.2f}", "-i", src] + (["-t", f"{float(b) - st:.2f}"] if b is not None else []) + \
          (["-vf", "crop={2}:{3}:{0}:{1}".format(*crop)] if crop else []) + \
          ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out]
    subprocess.run(cmd, check=True)
    t0 = float(f.get("start") or f["window"][0]) + st
    # the creator goes into the recording's ONE meta.json write (2026-11-12 review: a second write after gameplay_add - a full disk in
    # between - left another creator's clip in My gameplay as the member's own: placed in a video that never opted in, uncredited)
    try:
        gid = G.gameplay_add(out, name=f"{cid} - {f['cue'][:50]} ({f['channel']})", move=True, game=fg, cue=cid, script=script,
                             creator={"channel": f["channel"], "url": f["url"], "title": f["title"], "vid": f["vid"], "t": round(t0, 1),
                                      "find": fid, "via": "find", "site": "youtube", "checked": True,   # (Claude looked at its sheet:
                                      **({"uploaded": f["uploaded"]} if f.get("uploaded") else {}),  #  the take names its seconds)
                                      **({"crop": list(crop)} if crop else {}), **(dict(extra) if extra else {})})
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)           # (the temp folder of the take: never left behind)
    say(f"[cuefind] {fid} -> My gameplay {gid} as {cid} (creator: {f['channel']}) - " + (
        f"placed in the videos made from script {script} (the member's choice) unless one says optin off, credited" if mine else
        "placed only in a video whose member opted in (python -m studio.gta6 optin <slug> on), credited"))
    if tag:
        G.gameplay_tag(gid)
    return gid


def optin(slug, on=True, say=print):
    """the member's choice for one video: job.json options.creator_gameplay (on / off, + creator_gameplay_t: when) - says the notice
    once; off also takes the creator clips already placed out of the video (drop_creator_shots). Off wins over the script's consent;
    a later Turn off of its script wins over this video's on (opt_state). A script id instead of a project = the choice for every
    video made from that script (consent())"""
    from studio import gta6 as G
    p = os.path.join(ROOT, "projects", str(slug), "job.json")
    if not os.path.isdir(os.path.dirname(p)):
        if G.cap_exists(slug):                            # a script: the member's choice for the videos made from it
            consent(slug, on, via="console", say=say)
            return bool(on)
        raise SystemExit(f"no project or script {slug}")
    j = _j(p, {}) or {}
    o = j.setdefault("options", {})
    o["creator_gameplay"], o["creator_gameplay_t"] = bool(on), round(time.time(), 3)   # (when: a later Turn off of its script wins)
    _w(p, j)
    say(f"[gta6] {slug}: other creators' gameplay {'ALLOWED' if on else 'off'} for this video" + (f". {OPT_NOTICE}" if on else ""))
    if not on:
        try:
            drop_creator_shots(slug, say, "the member turned other creators' clips off for this video")
        except SystemExit as e:                           # (another job holds the project: guard() refuses its build until then)
            say(f"[gta6] {slug}: {e} - run python -m studio.gta6 optin {slug} off again once it is done")
    return bool(on)


def optin_state(slug):
    """`optin <slug | script id>` with no on / off: the member's choice as it is, said - never recorded (2026-11-12 review: a bare
    optin turned other creators' clips ON with no confirmation flag, and the tool's own advice printed that bare form) -> the line"""
    from studio import gta6 as G
    if os.path.isdir(os.path.join(ROOT, "projects", str(slug))):
        mode, sid = opt_state(slug)
        o = (_j(os.path.join(ROOT, "projects", str(slug), "job.json"), {}) or {}).get("options") or {}
        M = member_consent()
        since = time.strftime("%Y-%m-%d", time.localtime(M["t"])) if M["t"] else ""
        why = ("ALLOWED - this video's own choice" if mode == "video" else
               f"ALLOWED - the member's switch: other creators' clips in all their GTA videos (since {since})" if mode == "member" else
               f"ALLOWED - the member's choice for script {sid} (the clips added for it)" if mode == "script" else
               "OFF - the member turned them off for this video" if o.get("creator_gameplay") is False else
               f"OFF - the member turned them off for script {sid}" if sid and consent_off(sid) else
               f"OFF - the member's switch is off ({since})" if M["on"] is False else
               "not allowed - the member has not chosen it")
        if mode == "own":
            why = "ALLOWED - only the clips the member pasted with no shot on the page (their own OK on the notice)"
    elif G.cap_exists(slug):
        sm = script_mode(slug)
        M = member_consent()
        since = time.strftime("%Y-%m-%d", time.localtime(M["t"])) if M["t"] else ""
        why = (f"ALLOWED - the member's switch: other creators' clips in all their GTA videos (since {since})" if sm == "member" else
               "ALLOWED in the videos made from this script (the member's choice)" if sm == "script" else
               "OFF for the videos made from this script (the member turned them off)" if consent_off(slug) else
               f"OFF - the member's switch is off ({since})" if M["on"] is False else
               "not chosen by the member for this script")
    else:
        raise SystemExit(f"no project or script {slug}")
    return (f"[gta6] {slug}: other creators' gameplay {why}. Only with the member's own yes / no: python -m studio.gta6 optin {slug} "
            f"on | off")


def _main_of(slug):
    """a render part (<slug>_p3, studio.slice) -> the video it is cut from, else None: its video's parts.json counts it, or its media/
    is the video's media folder (slice's junction / link). A project of its own that only LOOKS like a part (gta_story_p2 made by
    hand, no job.json) keeps its own choice - it never inherits another video's consent (2026-11-12 review)"""
    m = re.fullmatch(r"(.+)_p(\d+)", str(slug or ""))
    if not m:
        return None
    main = m.group(1)
    P = lambda *a: os.path.join(ROOT, "projects", *a)
    if os.path.isfile(P(str(slug), "job.json")) or not os.path.isdir(P(main)):
        return None
    try:
        n = int((_j(P(main, "parts.json"), {}) or {}).get("parts") or 0)
    except (TypeError, ValueError, AttributeError):
        n = 0
    if n >= int(m.group(2)):
        return main
    media = P(str(slug), "media")
    try:
        same = os.path.isdir(media) and os.path.normcase(os.path.realpath(media)) == os.path.normcase(os.path.realpath(P(main, "media")))
    except OSError:
        same = False
    return main if same else None


def opt_state(slug):
    """-> (how other creators' gameplay is allowed in this video, the script it was made from): "video" = an explicit choice for THIS
    video (job.json options / plan.json creator_gameplay true: any checked creator clip); "script" = the consent of the script it
    was made from (job.json options.script_id: the clips added FOR that script); None = not allowed - an explicit false (`optin
    <slug> off`) beats everything, and the LATER choice wins: the member's Turn off for its script (consent off) after this video's
    own yes (job.json creator_gameplay_t; none = older) takes it away too (2026-11-12 review: the page said "only your own
    recordings" while a video that had opted in itself kept its clips). "own" (2026-11-17) = no choice for the video or its script,
    and a clip the member pasted with no shot - their own OK on it - is in My gameplay or already in this video (own_any): only
    such clips (creator_allowed).
    "member" (V5.1) = the member's ONE switch is on (member_consent) and nothing newer turned it off for this video: any checked
    creator clip, like "video". The switch's OFF voids every OLDER on (this video's own yes, its script's consent, a per-clip OK);
    a script's Turn off newer than the switch's on wins for that script's videos; a video's own explicit off beats everything"""
    slug = _main_of(slug) or slug                         # a render part (<slug>_p3): its video's choice
    P = lambda *a: os.path.join(ROOT, "projects", slug, *a)
    o = (_j(P("job.json"), {}) or {}).get("options") or {}
    pl = _j(P("plan.json"), {}) or {}
    sid = o.get("script_id") or None
    if o.get("creator_gameplay") is False or pl.get("creator_gameplay") is False:
        return None, sid
    if o.get("creator_gameplay") or pl.get("creator_gameplay"):
        try:
            vt = float(o.get("creator_gameplay_t") or 0) if o.get("creator_gameplay") else 0.0
        except (TypeError, ValueError):
            vt = 0.0
        if any(x is not None and x >= vt for x in ((_off_since(sid) if sid else None), member_off_t())):
            return None, sid                              # (its script - or the member's switch - was turned off after this video's own yes)
        return "video", sid
    return _no_choice_mode(sid, slug), sid


def _no_choice_mode(sid, slug=None):
    """opt_state's steps after the video's own choice: the member's switch (on: "member", unless its script's off is newer), the
    script's old consent (newer than the switch's off), the clips pasted with their own OK ("own"), else None"""
    M = member_consent()
    m_on = M["t"] if M["on"] is True else None
    m_off = M["t"] if M["on"] is False else None
    if m_on is not None:
        s_off = _off_since(sid) if sid else None
        return None if s_off is not None and s_off >= m_on else "member"
    if sid and script_consent(sid) and (m_off is None or (_on_since(sid) or 0) > m_off):
        return "script"
    if not (sid and consent_off(sid)) and own_any(slug):  # (a script turned off wins over the clips pasted with their own OK)
        return "own"
    return None


def script_mode(sid):
    """the mode a video made from script sid has when it made no choice of its own (opt_state's steps after the per-video ones):
    the capture list and the page use it - "member" | "script" | "own" | None"""
    return _no_choice_mode(sid or None, None)


def _on_since(sid):
    """when the member chose other creators' clips for this script (its consent's t) -> None while it is not on"""
    from studio import gta6 as G
    st = G.cap_state(sid) if sid else {}
    if st.get("creator_gameplay") is not True:
        return None
    try:
        return float((st.get("consent") or {}).get("t") or 0)
    except (TypeError, ValueError, AttributeError):
        return 0.0


# ------------------------------------------------------------------------------------------------ the member's ONE switch (V5.1)
_MC = {"k": None, "v": None}


def consent_p():
    """library/gta6/creator_consent.json - worked out from ROOT at CALL time (a suite that moves ROOT to a temp folder never reads
    this PC's real switch)"""
    return os.path.join(ROOT, "library", "gta6", "creator_consent.json")


def member_consent():
    """the member's switch "Use other creators' clips (credited)" -> {"on": True | False | None (never chosen), "t", "notice",
    "notice_key", "notice_lang", "via", "lang"} (cached on the file's mtime; a broken file = never chosen)"""
    p = consent_p()
    try:
        st = os.stat(p)
        k = (p, st.st_mtime_ns, st.st_size)
    except OSError:
        return {"on": None, "t": None, "notice": None, "notice_key": None, "notice_lang": None, "via": None, "lang": None}
    if _MC["k"] != k:
        d = _j(p, {}) or {}
        d = d if isinstance(d, dict) else {}
        on = d.get("on") if isinstance(d.get("on"), bool) else None
        try:
            t = float(d.get("t")) if on is not None else None
        except (TypeError, ValueError):
            t = None
        if not t:                                         # (a choice without its time cannot be ordered against the others: none)
            on, t = None, None
        _MC.update(k=k, v={"on": on, "t": t, **{x: (d.get(x) if on is not None else None)
                                                 for x in ("notice", "notice_key", "notice_lang", "via", "lang")}})
    return dict(_MC["v"])


def member_on():
    return member_consent()["on"] is True


def member_off_t():
    """when the member turned the switch OFF -> its t, else None (never chosen / on)"""
    M = member_consent()
    return M["t"] if M["on"] is False else None


def _projects_all():
    """every project that holds another creator's clip (a sources.json / pool entry with "creator": true, or a template copy) - the
    switch's off checks exactly these (a text look first: most projects never held one)"""
    d = os.path.join(ROOT, "projects")
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return []
    out = []
    for s in names:
        hit = False
        for f in (("sources.json",), ("pool", "gta6_pool.json")):
            try:
                with open(os.path.join(d, s, *f), encoding="utf-8", errors="replace") as fh:
                    raw = fh.read()
            except OSError:
                continue
            if re.search(r'"creator"\s*:\s*true', raw):
                hit = True
                break
        if hit or os.path.isfile(os.path.join(d, s, COPIES_F)):
            out.append(s)
    return out


def stale_renders_all():
    """every video with a render made with other creators' clips taken out since (stale_render) -> [{"slug", "title"}]"""
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "projects", "*", OPTOUT_F))):
        slug = os.path.basename(os.path.dirname(p))
        if any(stale_render(slug, v) for v in glob.glob(os.path.join(ROOT, "projects", slug, "out", "*.mp4"))):
            j = _j(os.path.join(ROOT, "projects", slug, "job.json"), {}) or {}
            out.append({"slug": slug, "title": str(j.get("title") or slug)[:80]})
    return out


def set_member_consent(on, via="page", lang=None, say=print, busy=None, stale=None):
    """record the member's switch - ONLY on their own act (the page's button / Turn off, the console after their yes / no in chat:
    never a side effect of a link, a fill or a take) -> bool(on). The record keeps the notice exactly as shown (the page's:
    page_notice("member", lang); the console's: MEMBER_NOTICE, said once) + its last 20 events, written under the capture lock with
    a STRICT read (a refused read raises: the events are never lost). Off (the later choice wins): every video that now holds a
    creator clip it may not use (creator_problem) gets drop_creator_shots - a video another job holds is added to busy, the renders
    made with them to stale (stale_renders_all) -, the running fill is cancelled and its queued shots cleared"""
    from studio import gta6 as G
    on = bool(on)
    p = consent_p()
    v = str(via or "page")[:20]
    lg = re.sub(r"[^A-Za-z-]", "", str(lang or ""))[:8] or None
    now = round(time.time(), 3)
    os.makedirs(os.path.dirname(p), exist_ok=True)       # (the lock file needs its folder)
    with G._CapLock(p):
        old = JIO.read_json(p, {}, strict=True) or {}
        old = old if isinstance(old, dict) else {}
        ev = [x for x in (old.get("events") if isinstance(old.get("events"), list) else []) if isinstance(x, dict)][-19:]
        ev.append({"on": on, "t": now, "via": v, **({"lang": lg} if lg else {})})
        rec = {"on": on, "t": now, "via": v, **({"lang": lg} if lg else {})}
        if on:
            rec.update(page_notice("member", lg) if v == "page" else {"notice": MEMBER_NOTICE, "notice_key": None, "notice_lang": "en"})
        rec["events"] = ev
        _w(p, rec)
    _MC.update(k=None, v=None)
    if on:
        say("[gta6] other creators' clips: ON - the member's switch (Claude fills their GTA shots, every clip credited)" +
            ("" if v == "page" else f". Tell the member once, in plain words, in their language: {MEMBER_NOTICE}"))
        return True
    say("[gta6] other creators' clips: OFF - the member's switch (only their own recordings and Rockstar's official footage)")
    for slug in _projects_all():                          # the later choice wins: what the videos may not use any more goes out
        try:
            if not creator_problem(slug):
                continue
            drop_creator_shots(slug, say, "the member turned other creators' clips off (the switch)")
        except SystemExit as e:                           # (a footage download holds it: guard() refuses its build until done)
            if busy is not None:
                busy.append(slug)
            say(f"[gta6] {slug}: {e} - python -m studio.gta6 consent off again once it is done")
    if stale is not None:
        try:
            stale.extend(stale_renders_all())
        except Exception:                                 # noqa: BLE001 - never breaks the off
            pass
    try:                                                  # the running fill stops between two steps; its queued shots are cleared
        from studio import gtafill as GF
        GF.on_switch_off()
    except ImportError:
        pass
    except Exception as e:                                # noqa: BLE001
        say(f"[gta6] the fill could not be stopped ({str(e)[:100]}) - it stops by itself at its next shot")
    return False


def member_state_line():
    """the switch in plain words for the console (consent / optin / the GTA 6 VIDEO block)"""
    M = member_consent()
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(M["t"])) if M["t"] else ""
    if M["on"] is True:
        return f"ON since {when} - the member's switch: other creators' clips in all their GTA videos, credited"
    if M["on"] is False:
        return f"OFF since {when} - the member's switch: only their own recordings and the official footage"
    return "NOT CHOSEN - the member has not answered the switch yet"


_ASK = object()                                           # (own_ok / creator_allowed: the switch's off read now)


def own_ok(cr, rec_script=None, off=_ASK):
    """a creator clip with the member's OWN OK on it (creator "ok": the Footage tab's link row - a clip for no shot -, or since V5.1
    a shot's link pasted with that OK) - it may go into any of their GTA videos that did not turn other creators' clips off. An OK
    older than the member's switch OFF is void (the later choice wins). A clip added under a script's consent with NO ok never
    counts (rec_script is kept for the callers). off (2026-11-22) = the switch's off time (member_off_t) as the caller already read
    it - studio.gta6 capture's cache weighs every clip against the switch its key was made of; not given: read now"""
    ok_ = (cr or {}).get("ok")
    if not ok_:
        return False
    if off is _ASK:
        off = member_off_t()
    if off is None:
        return True
    try:
        return float((ok_ if isinstance(ok_, dict) else {}).get("t") or 0) > off
    except (TypeError, ValueError):
        return False


def _own_entry_ok(e):
    """a placed entry (sources.json / a Short's pool) of a clip with the member's own OK ("own_ok": true) that still counts: its OK
    ("own_t") is newer than the switch's last off - an entry without own_t (placed before V5.1) is voided by any off"""
    if not (is_creator_entry(e) and e.get("own_ok") is True):
        return False
    off = member_off_t()
    if off is None:
        return True
    try:
        return float(e.get("own_t") or 0) > off
    except (TypeError, ValueError):
        return False


def own_clips():
    """the clips pasted with no shot and the member's own OK that are in My gameplay -> [their meta + id] (only the small meta.json
    files are read: opt_state calls it for every video with no choice). (2026-11-22) The meta.json files as studio.gta6's poll caches
    hold them (gp_metas: each parsed once per version, the folder looked at once per poll_scope) - the consent mode asked it again for
    every script on every page poll while the member's switch was not on (5 x every recording's meta.json per /api/livehunt)"""
    from studio import gta6 as G
    rows = G.gp_metas()
    shared = rows is not None
    if not shared:
        try:
            names = sorted(os.listdir(G.GP_D))
        except OSError:
            return []
        rows = ((g, _j(os.path.join(G.GP_D, g, "meta.json"))) for g in names)
    out = []
    for g, m in rows:
        if isinstance(m, dict) and own_ok(m.get("creator"), m.get("script")):
            out.append(dict(SCC.cp(m) if shared else m, id=g))
    return out


def own_any(slug=None):
    """such a clip is in My gameplay - or this video already holds one (its sources.json / a Short's pool: "own_ok": true - so a
    clip removed from My gameplay later never turns a video that uses it into one that may not)"""
    if own_clips():
        return True
    if not slug:
        return False
    reg = _j(os.path.join(ROOT, "projects", str(slug), "sources.json"), {}) or {}
    rows = list(reg.values()) if isinstance(reg, dict) else []
    return any(_own_entry_ok(e) for e in rows + pool_rows(slug))   # (V5.1: an entry whose OK the switch's off voided never counts)


def page_notice(kind, lang=None):
    """the notice exactly as the page showed it (NOTICE_KEYS[kind] in the page's language file - the member's language, English when
    that file has no such text) -> {"notice": the text, "notice_key", "notice_lang"} (OPT_NOTICE - the switch: MEMBER_NOTICE - when
    no file can be read)"""
    key = NOTICE_KEYS[kind]
    try:
        from app import i18n as I
        code = I.norm(lang) or "en"
        for c in dict.fromkeys((code, "en")):
            s = I.table(c).get(key)
            if s:
                return {"notice": s, "notice_key": key, "notice_lang": c}
    except Exception:                                     # noqa: BLE001 - a consent is never lost over a language file
        pass
    return {"notice": MEMBER_NOTICE if kind == "member" else OPT_NOTICE, "notice_key": key, "notice_lang": "en"}


def own_record(now_ok, via="page", lang=None):
    """the consent kept ON a clip pasted with no shot: the member's OK on the notice right now (now_ok - the page's ask box: the
    notice kept as the page showed it, page_notice), else their earlier OK still on record (a clip pasted that way is in My gameplay:
    "again" = when they said it) -> the record, or None (the page must ask). Never recorded as a side effect - only the API's link
    with no shot calls it"""
    rec = {"t": round(time.time(), 3), "via": str(via or "page")[:20], **({"lang": str(lang)[:8]} if lang else {})}
    if now_ok:
        return dict(rec, **page_notice("own", lang))
    # ("again" only from an OK newer than the switch's last off: own_clips() keeps only those - V5.1)
    first = [float(((g.get("creator") or {}).get("ok") or {}).get("t") or 0) for g in own_clips()
             if isinstance((g.get("creator") or {}).get("ok"), dict)]
    first = [x for x in first if x > 0]
    return dict(rec, again=round(min(first), 3)) if first else None


def _off_since(sid):
    """when the member turned other creators' clips off for this script (its consent's off.t; 0 = off, time unknown) -> None while
    it is not off"""
    from studio import gta6 as G
    st = G.cap_state(sid) if sid else {}
    if st.get("creator_gameplay") is not False:
        return None
    try:
        return float((((st.get("consent") or {}).get("off")) or {}).get("t") or 0)
    except (TypeError, ValueError, AttributeError):
        return 0.0


def opted_in(slug):
    """the member allowed other creators' gameplay in this video (opt_state: its own choice, else its script's consent)"""
    return opt_state(slug)[0] is not None


def creator_allowed(mode, sid, cr, rec_script=None, off=_ASK):
    """may this creator clip (its meta "creator", the script it was added for) go into a video whose opt_state is (mode, sid)? Never
    one nobody has looked at yet (a pasted link: checked false until `gameplay ok <gid>`); a video's own optin: any other; a script's
    consent: only the clips added for that script - and, like "own", the clips the member pasted with no shot (own_ok: their OK).
    "member" (V5.1, the member's switch on) = like "video". A pick the member's own recording of its shot retired (creator
    "retired": studio.gtafill retire) never goes in again. off = own_ok's (2026-11-22: the switch the caller already read)"""
    if not cr or (cr or {}).get("checked") is False or (cr or {}).get("retired"):
        return False
    if mode in ("video", "member"):
        return True
    if mode in ("script", "own") and (own_ok(cr, rec_script) if off is _ASK else own_ok(cr, rec_script, off=off)):
        return True
    return mode == "script" and bool(sid) and rec_script == sid


OPTOUT_F = "creator_optout.json"   # projects/<slug>/: when other creators' clips were taken out of the video (stale_render reads it)
_POOL_FILE_RX = re.compile(r"pool/gta6_\d+\.mp4")


def is_creator_entry(e):
    """a sources.json / pool/gta6_pool.json entry that IS another creator's GTA gameplay: studio.gta6 place / pool mark it with the
    bool "creator": true. studio.shorts `source` writes the uploader's NAME under "creator" (a commentary Short's own clip, credited
    its own way) - a string never counts (2026-11-12 review: two finished Shorts were refused by the exports, and the advice to take
    'the creator clips' out deleted a Short's src/)"""
    return isinstance(e, dict) and e.get("creator") is True


def pool_rows(slug):
    """a GTA 6 Short's pool list (pool/gta6_pool.json, studio.gta6 pool) -> [entries] ([] when there is none / it is broken)"""
    d = _j(os.path.join(ROOT, "projects", str(slug), "pool", "gta6_pool.json"), [])
    return [e for e in d if isinstance(e, dict)] if isinstance(d, list) else []


def pool_rel(e):
    """a pool entry's file as the Short names it: pool/<file> (pools made before 2026-11-12 wrote Windows paths: pool\\gta6_1.mp4)"""
    f = str((e or {}).get("file") or "").replace("\\", "/")
    return f if f.startswith("pool/") else ("pool/" + os.path.basename(f) if f else "")


COPIES_F = "creator_copies.json"   # projects/<slug>/: template pictures copied from a creator clip's shot (studio.srcjson.own_copy)


def creator_copies(slug):
    """the template pictures copied from another creator's clip (a "media:<shot id>" of a shot that plays one: studio.srcjson.own_copy
    notes them in creator_copies.json) that are still on disk -> {file: its note} - they are that creator's footage too: the guard
    refuses them and an opt-out takes them out with the clip (2026-11-12 review: a copy survived the opt-out, unseen)"""
    d = _j(os.path.join(ROOT, "projects", str(slug), COPIES_F), {}) or {}
    return {f: v for f, v in (d.items() if isinstance(d, dict) else []) if isinstance(f, str) and f.startswith("media/")
            and os.path.isfile(os.path.join(ROOT, "projects", str(slug), *f.split("/")))}


def _drop_copies(slug, cps):
    """take the creator-clip copies out: their files, and the template values of plan.json that show them (the template then shows
    its own shot's footage - as studio.review does for a picture with no file) -> the shot ids whose template changed"""
    P = lambda *a: os.path.join(ROOT, "projects", slug, *a)
    hit = lambda v: isinstance(v, str) and any(v.replace("\\", "/") == f or v.replace("\\", "/").endswith("/" + f) for f in cps)
    plan, changed = _j(P("plan.json"), {}) or {}, []
    for s in (plan.get("shots") if isinstance(plan, dict) else None) or []:
        tp = s.get("template") if isinstance(s, dict) else None
        if not isinstance(tp, dict):
            continue
        for k in [k for k in tp if k != "type"]:
            v = tp[k]
            if hit(v):
                tp.pop(k)
            elif isinstance(v, list) and any(hit(x) for x in v):
                tp[k] = [x for x in v if not hit(x)]
            else:
                continue
            changed.append(str(s.get("id")))
    if changed:
        _w(P("plan.json"), plan)
    for f in cps:
        try:
            os.remove(P(*f.split("/")))
        except OSError:
            pass
    cur = _j(P(COPIES_F), {}) or {}
    left = {f: v for f, v in (cur.items() if isinstance(cur, dict) else []) if f not in cps}
    try:
        _w(P(COPIES_F), left)
    except OSError:
        pass
    return sorted(set(changed), key=lambda x: (len(x), x))


def drop_creator_shots(slug, say=print, why="this video does not allow other creators' clips", only=None):
    """take every placed clip of another creator out of a video so studio.fetch fills those shots again -> what was taken out (shot
    ids + pool/<file> names): its sources.json entries marked "creator": true (is_creator_entry - never a Short's own source with an
    uploader's name), the entries that play their files, the files (only place's own media/shot_* ones), a shot's kind as it was
    before place; a GTA 6 Short's pool clips of other creators (pool/gta6_pool.json entries + their pool/gta6_N.mp4) - it names the
    shorts.json shots that played them; a template picture copied from such a shot (creator_copies: the file + the template value
    that shows it). When is recorded (creator_optout.json): a render / export made with them is refused
    afterwards (stale_render) and the renders made so far are named. `optin <slug> off`, a script's consent turned off, and place /
    pool on a video that does not allow them (2026-11-12: an opt-out after place / pool left the clips in the video and its exports).
    only (V5.1) = a predicate on the entries: only the creator entries (sources.json, pool rows - by their "gta6" moment id) it
    accepts go, with their template copies - Find another takes ONE clip out (lambda e: str(e.get("gta6") or "").startswith(f"gp_{gid}:"))"""
    P = lambda *a: os.path.join(ROOT, "projects", slug, *a)
    reg = _j(P("sources.json"), {}) or {}
    reg = reg if isinstance(reg, dict) else {}
    pick = (lambda e: True) if only is None else only
    files = {e.get("file") for e in reg.values() if is_creator_entry(e) and e.get("file") and pick(e)}
    ids = [k for k, e in reg.items() if isinstance(e, dict) and ((is_creator_entry(e) and pick(e)) or (e.get("file") and e.get("file") in files))]
    prow = pool_rows(slug)
    pcr = [pool_rel(e) for e in prow if is_creator_entry(e) and pick(e)]
    cps = creator_copies(slug)                            # (a template's copy of a creator clip's shot: theirs too)
    if only is not None:                                  # (one clip: only the copies made from ITS shots' files)
        cps = {f: v for f, v in cps.items() if isinstance(v, dict) and v.get("from") in files}
    if not ids and not pcr and not cps:
        return []
    from studio import joblock
    joblock.guard_plan(slug, doing="take other creators' clips out of the video")
    since = []                                            # when they were cut in (a render older than that never showed them)
    for f in list(files) + pcr + list(cps):
        try:
            since.append(os.path.getmtime(P(f)))
        except OSError:
            pass
    if ids:
        plan = _j(P("plan.json"), {}) or {}
        by = {str(s.get("id")): s for s in (plan.get("shots") or []) if isinstance(s, dict)}
        kinds = 0
        for k in ids:
            e = reg.pop(k)
            if e.get("kind_was") and k in by and by[k].get("kind") != e["kind_was"]:
                by[k]["kind"] = e["kind_was"]; kinds += 1
        _w(P("sources.json"), reg)
        if kinds:
            _w(P("plan.json"), plan)
        for f in files:                                   # (a file another kept shot still plays stays; only place's own media files)
            if str(f).replace("\\", "/").startswith("media/") and not any(isinstance(e, dict) and e.get("file") == f for e in reg.values()):
                try:
                    os.remove(P(f))
                except OSError:
                    pass
        say(f"[gta6] {slug}: other creators' clips taken out of shot(s) {', '.join(ids)} ({why}) - python -m studio.gta6 place {slug} "
            f"(your own gameplay / the official pack), then python -m studio.fetch {slug} fills them again")
    if pcr:
        _w(P("pool", "gta6_pool.json"), [e for e in prow if not (is_creator_entry(e) and pick(e))])
        for r in pcr:
            if _POOL_FILE_RX.fullmatch(r):
                try:
                    os.remove(P(*r.split("/")))
                except OSError:
                    pass
        # the Short's build goes too: Builder.media() cut its own copies of those pool clips into hf_short/media/ (x<n>_gta6_N.mp4),
        # and shorts.render / the Shorts exports read hf_short as it is - a build made before the opt-out rendered them again,
        # uncredited, with a fresh mtime stale_render cannot see (2026-11-12 verify). short.json first: it is the build's mark
        # (render: "build first"), so even a partly locked folder (a render running on Windows) never renders as built; shorts.build
        # empties the folder itself at its start
        try:
            os.remove(P("hf_short", "short.json"))
        except OSError:
            pass
        shutil.rmtree(P("hf_short"), ignore_errors=True)
        cfg = _j(P("shorts.json"), {}) or {}
        used = sorted({str(s.get("id") if s.get("id") is not None else k) for k, s in enumerate(cfg.get("shots") or [])
                       if isinstance(s, dict) and str(s.get("src") or "").replace("\\", "/") in pcr})
        say(f"[gta6] {slug}: other creators' clips taken out of the Short's pool: {', '.join(pcr)} ({why}) - its build (hf_short/) "
            f"is cleared with them" +
            (f" - shorts.json shot(s) {', '.join(used)} played them: give them another pool clip (python -m studio.gta6 pool {slug} "
             f"\"<words>\" cuts new ones)" if used else "") + f", then python -m studio.shorts build {slug} again before the render")
    if cps:
        tpl = _drop_copies(slug, cps)
        say(f"[gta6] {slug}: template picture(s) copied from other creators' clips taken out: {', '.join(sorted(cps))} ({why})" +
            (f" - shot(s) {', '.join(tpl)} show their own footage in that template now" if tpl else ""))
    t_in = min(since) if since else 0.0
    _note_optout(slug, t_in, ids + pcr + sorted(cps), why)
    old = sorted(os.path.relpath(f, P()).replace(os.sep, "/") for f in glob.glob(P("out", "*.mp4")) if _mtime(f) >= t_in - 2.0)
    if old:
        say(f"[gta6] {slug}: {', '.join(old[:4])}{' ...' if len(old) > 4 else ''} - a render made before this still shows them: render "
            f"the video again (then the sound pass) before it is delivered, and make a fresh Premiere Pro / CapCut export from the new "
            f"render (an export or a CapCut project made before still holds them) - app.status done / app.shorts_req add + done and "
            f"the exports refuse the old one")
    ks = stale_parts(slug)                                # (its render parts keep their own copies: the join refuses them)
    if ks:
        say(f"[gta6] {slug}: render part(s) {', '.join(map(str, ks))} were built with them - a render running now or a join of those "
            f"parts is refused: render the video again in full (python -m studio.render_parts {slug}, no --only: every part is cut "
            f"again from the cleaned plan)")
    return ids + pcr + sorted(cps)


def _mtime(p):
    try:
        return os.path.getmtime(p)
    except OSError:
        return 0.0


def _note_optout(slug, since, what, why):
    """record when other creators' clips were taken out of a video (creator_optout.json events: t, since = when they were cut in)"""
    p = os.path.join(ROOT, "projects", str(slug), OPTOUT_F)
    d = _j(p, {}) or {}
    ev = [x for x in (d.get("events") if isinstance(d, dict) else None) or [] if isinstance(x, dict)][-9:]
    ev.append({"t": round(time.time(), 3), "since": round(float(since or 0), 3), "what": list(what)[:40], "why": str(why)[:200]})
    try:
        _w(p, {"events": ev})
    except OSError:
        pass


def stale_render(slug, video):
    """a render (or the sound pass's _sd copy of it) made while the video still held other creators' clips the member then took out
    (drop_creator_shots recorded when they were cut in and taken out: creator_optout.json), or joined after it from render parts
    built before it (stale_parts) -> the plain reason, else None. The sound pass, app.status done, app.shorts_req add / done and the
    Premiere Pro / CapCut exports (the page's buttons too) refuse it: the opt-out always wins, also after the render."""
    s = str(slug or "").split(":")[0]
    if not os.path.isfile(os.path.join(ROOT, "projects", s, OPTOUT_F)):
        s = _main_of(s) or s                              # (a render part: its video's opt-outs)
    ev = _optout_events(s)
    if not ev or not video:
        return None
    vids = [str(video)]
    base = re.sub(r"_sd\d*(\.[A-Za-z0-9]+)$", r"\1", str(video))
    if base != str(video):                                # the _sd copy: the render it was made from counts too
        vids.append(base)
    for v in vids:
        try:
            mt = os.path.getmtime(v)
        except OSError:
            continue
        for x in ev:
            try:
                a, b = float(x.get("since") or 0), float(x.get("t") or 0)
            except (TypeError, ValueError):
                continue
            if a - 2.0 <= mt < b:
                when = time.strftime("%Y-%m-%d %H:%M", time.localtime(b))
                what = ", ".join(str(w) for w in (x.get("what") or [])[:8]) or "some shots"
                return (f"{os.path.basename(v)} was made before other creators' clips were taken out of this video ({what}, {when}) - it "
                        f"still shows them: render the video again (then the sound pass) and use the new render - an export of it "
                        f"(Premiere Pro / CapCut) only from the new one")
    # ...or made AFTER the opt-out from render parts built before it (a render running while the member turned them off: its parts'
    # hf/ re-encoded the clip, and the final's own mtime is new - 2026-11-12 verify). The join refuses such parts (join_problem);
    # this catches a final joined anyway (a join that was already running, an older studio)
    ks = stale_parts(s) if s == str(slug or "").split(":")[0] else []
    t_in = min((float(x.get("since") or 0) for x in ev if isinstance(x.get("since"), (int, float))), default=0.0)
    if ks and any(_mtime(v) >= t_in - 2.0 for v in vids if os.path.isfile(v)):
        return (f"{os.path.basename(str(video))} was joined from render part(s) {', '.join(map(str, ks))} built before other creators' "
                f"clips were taken out of this video - it still shows them: render the video again in full (python -m "
                f"studio.render_parts {s}, no --only: every part is cut again from the cleaned plan), then the sound pass, and use the "
                f"new render - an export of it (Premiere Pro / CapCut) only from the new one")
    return None


def _optout_events(slug):
    """a video's opt-out events (creator_optout.json: [{t, since, what, why}], drop_creator_shots) -> [] when there are none"""
    ev = _j(os.path.join(ROOT, "projects", str(slug), OPTOUT_F), {}) or {}
    return [x for x in (ev.get("events") if isinstance(ev, dict) else None) or [] if isinstance(x, dict)]


def stale_parts(slug):
    """the render parts of a video (projects/<slug>_pK, studio.slice - parts.json counts them) cut from it while it still held
    another creator's clip it does not allow now -> [K]: a part's own sources.json still lists one ("creator": true), or its
    plan.json - cut before the opt-out - shows a template copy the opt-out took out. Their hf/ (the clip re-encoded into hf/media)
    and out/part.mp4 show it until the next slice + build: drop_creator_shots cleans only the video's own folder (a render may be
    reading the parts right now - Windows locks those files, and a running render must not lose them halfway). The joins refuse
    such parts (join_problem) and a final joined from them is a stale_render (2026-11-12 verify: an opt-out during s_render shipped
    the clip, uncredited, and every later check passed). A part itself, or a video that allows the clips -> [] - a video in "own"
    mode allows only the clips the member pasted with no shot (own_ok entries): a part holding any other creator clip counts"""
    slug = str(slug or "").split(":")[0]
    if not slug or _main_of(slug):
        return []
    mode = opt_state(slug)[0]
    if mode not in (None, "own"):                         # ("own": only the clips pasted with no shot are allowed - a part holding
        return []                                         #  any other creator clip is still stale, 2026-11-17 verify F2; "member" allows)
    P = lambda *a: os.path.join(ROOT, "projects", *a)
    try:
        n = int((_j(P(slug, "parts.json"), {}) or {}).get("parts") or 0)
    except (TypeError, ValueError, AttributeError):
        n = 0
    # (a template copy's name only counts in a part cut between its cut-in and its opt-out: a later own_copy of new footage may
    #  reuse the same file name - a part sliced after the opt-out is clean by construction)
    gone = [(float(x.get("since") or 0), float(x.get("t") or 0), [str(w) for w in (x.get("what") or []) if str(w).startswith("media/")])
            for x in _optout_events(slug) if isinstance(x.get("t"), (int, float))]
    out = []
    for k in range(1, min(n, 500) + 1):
        reg = _j(P(f"{slug}_p{k}", "sources.json"), {}) or {}
        if any(is_creator_entry(e) and not (mode == "own" and _own_entry_ok(e)) for e in (reg.values() if isinstance(reg, dict) else [])):
            out.append(k)
            continue
        pp = P(f"{slug}_p{k}", "plan.json")
        mt = _mtime(pp)
        fs = [f for a, b, ws in gone if a - 2.0 <= mt < b for f in ws]
        if fs:
            try:
                txt = open(pp, encoding="utf-8").read().replace("\\\\", "/")
            except OSError:
                continue
            if any(f in txt for f in fs):
                out.append(k)
    return out


def join_problem(slug):
    """the join of a video's rendered parts (app.jobs s_join, studio.render_parts join_and_qc - before AND after it, an opt-out may
    land while it runs): the video still holds another creator's clip it may not use (creator_problem), or its parts were built
    with clips the member took out since (stale_parts) -> the plain reason, else None. Never a stop for any other reason"""
    try:
        why = creator_problem(slug)
        ks = [] if why else stale_parts(slug)
    except Exception:                                     # noqa: BLE001
        return None
    if ks:
        why = (f"render part(s) {', '.join(map(str, ks))} were built before other creators' clips were taken out of this video and "
               f"still show them - they are not joined: render the video again in full (python -m studio.render_parts {slug}, no "
               f"--only: every part is cut again from the cleaned plan; on the page: Resume builds it again)")
    return why


def stale_renders_of(sid):
    """the videos made from a script that still have a render made with other creators' clips taken out since (stale_render) ->
    [{"slug", "title"}] - the page's Turn off names them (render again before posting)"""
    out = []
    for slug in _projects_of(sid):
        vids = glob.glob(os.path.join(ROOT, "projects", slug, "out", "*.mp4"))
        if any(stale_render(slug, v) for v in vids):
            j = _j(os.path.join(ROOT, "projects", slug, "job.json"), {}) or {}
            out.append({"slug": slug, "title": str(j.get("title") or slug)[:80]})
    return out


def creator_problem(slug):
    """a video that holds another creator's clip it may not use (a sources.json / pool/gta6_pool.json entry with "creator": true -
    is_creator_entry -, the video not allowed - opt_state) -> the plain reason, else None. A video in "own" mode (no choice of its
    own, the member's clips pasted with no shot in My gameplay) allows ONLY those clips - their entries carry "own_ok": true, and a
    template copy counts as its source shot's entry; any other creator clip in it is a problem (2026-11-17 verify F2: "own" passed a
    clip whose script's consent was gone)"""
    reg = _j(os.path.join(ROOT, "projects", str(slug), "sources.json"), {}) or {}
    reg = reg if isinstance(reg, dict) else {}
    ids = [k for k, e in reg.items() if is_creator_entry(e)]
    prow = [e for e in pool_rows(slug) if is_creator_entry(e)]
    main = _main_of(slug) or slug                         # (a render part: its video's choice, its copies, and the advice names it)
    cpd = creator_copies(main)
    if not (ids or prow or cpd):
        return None
    mode = opt_state(slug)[0]
    if mode == "own":                                     # only the own_ok ones may stay (V5.1: and only while the switch's off is older)
        ids = [k for k in ids if not _own_entry_ok(reg[k])]
        prow = [e for e in prow if not _own_entry_ok(e)]
        mreg = reg if main == slug else (_j(os.path.join(ROOT, "projects", str(main), "sources.json"), {}) or {})
        mreg = mreg if isinstance(mreg, dict) else {}
        src_ok = lambda v: any(_own_entry_ok(e) and e.get("file") == (v or {}).get("from") for e in mreg.values())
        cpd = {f: v for f, v in cpd.items() if not src_ok(v if isinstance(v, dict) else {})}
        if not (ids or prow or cpd):
            return None
    elif mode is not None:
        return None
    pcr = [pool_rel(e) for e in prow]
    cps = sorted(cpd)
    what = " and ".join(x for x in ((f"shot(s) {', '.join(ids[:12])}" if ids else ""),
                                    (f"the pool clip(s) {', '.join(pcr[:6])}" if pcr else ""),
                                    (f"the template picture(s) {', '.join(cps[:6])}" if cps else "")) if x)
    why = ("this video allows only the clips the member pasted with no shot on the page (their own OK on each)" if mode == "own" else
           "this video does not allow it (the member's choice is off or was never made)")
    return (f"{what} hold other creators' gameplay, but {why}: "
            f"python -m studio.gta6 optin {main} off takes them out (then place + fetch fill those shots; a Short: pool again), or - "
            f"only with the member's yes - python -m studio.gta6 optin {main} on keeps them")


def guard(slug):
    """build / render / export: refuse a video that still holds another creator's clip it may not use (creator_problem) - an
    opt-out always wins, also after place. Never stops a build for any other reason (a broken file reads as nothing)"""
    try:
        why = creator_problem(slug)
    except Exception:                                     # noqa: BLE001
        return
    if why:
        raise SystemExit("[gta6] " + why)


def credit_line(cr):
    """the description credit of another creator's clip: "Gameplay: <channel> (YouTube)" (X / TikTok / Twitch / Kick for those)"""
    cr = cr or {}
    return f"Gameplay: {cr.get('channel') or '?'} ({SITE_NAME.get(cr.get('site') or 'youtube', 'YouTube')})"


def credit_url(cr):
    """the link credited for a creator clip: a YouTube link opens on its second (&t=), the other sites' as they are"""
    cr = cr or {}
    u = str(cr.get("url") or "")
    if not u or (cr.get("site") or "youtube") != "youtube":
        return u
    return u + ("&" if "?" in u else "?") + f"t={int(float(cr.get('t') or 0))}s"


# ------------------------------------------------------------------------------------------------ the member's choice per script
def script_consent(sid):
    """the member chose other creators' clips for the videos made from this script (its capture data: creator_gameplay true)"""
    from studio import gta6 as G
    return bool(sid) and G.cap_state(sid).get("creator_gameplay") is True


def consent_off(sid):
    """the member turned other creators' clips OFF for this script (creator_gameplay false: link / take never turn it on again by
    themselves)"""
    from studio import gta6 as G
    return bool(sid) and G.cap_state(sid).get("creator_gameplay") is False


def consent(sid, on=True, via="console", lang=None, say=print, busy=None):
    """record the member's choice for the videos made from a script on its capture data (creator_gameplay + consent {t, notice,
    via, lang}; off: + off {t, via}). Called ONLY on the member's own yes / no: the page's OK on the notice (via page), the page's
    Turn off, `optin <script id> on|off`, or consent_for() with --member-said-yes - never as a side effect of adding a clip. The notice
    is said the first time. Off also clears the script's find requests and takes the creator clips already placed out of its videos
    (drop_creator_shots) - also of a video that opted in itself before: the later choice wins (opt_state); only a video's own
    `optin <slug> on` AFTER it brings them back for that video. -> True when it is on; a script that does not exist records nothing
    (False: such a clip needs `optin <slug>` per video). busy = a list: the videos whose clips could NOT come out (another job
    downloads footage for them right now - joblock) are added to it, so the page can say so instead of "Turned off"; an off that is
    already recorded runs the take-out again (nothing recorded or said twice), so a retry cleans them once that job is done."""
    from studio import gta6 as G
    if not sid:
        return False
    st = G.cap_state(sid)
    m_off = member_off_t()
    if on and st.get("creator_gameplay") is True and st.get("consent") and (m_off is None or (_on_since(sid) or 0) > m_off):
        return True                                       # already so: nothing recorded or said again (V5.1: an on older than the
    #                                                       member's switch OFF is void - the member's new yes is recorded anew)
    again = not on and st.get("creator_gameplay") is False   # (off twice: only the take-out runs again - 2026-11-12 verify: a video
    if not again:                                         #  that was busy the first time kept its clips, and Turn off had no retry)
        now, v = time.time(), str(via or "console")[:20]
        shown = page_notice("script", lang) if v == "page" else {"notice": OPT_NOTICE}   # (the page's own text, as it showed it)
        rec = {"t": now, **shown, "via": v, **({"lang": str(lang)[:8]} if lang else {})}
        try:
            if on:
                G.cap_state_set(sid, creator_gameplay=True, consent=rec)
            else:
                G.cap_state_set(sid, creator_gameplay=False, consent=dict(st.get("consent") or {}, off={"t": now, "via": v}), find=None)
        except SystemExit:
            say(f"[gta6] no script {sid}: the choice is not recorded - other creators' clips need python -m studio.gta6 optin <slug> on per video (after the member's yes)")
            return False
        say(f"[gta6] script {sid}: other creators' clips {'ALLOWED in the videos made from it (the member chose it)' if on else 'OFF for its videos (the member chose it)'}"
            + (f". Tell the member once, in plain words: {OPT_NOTICE}" if on else ""))
    if not on:                                            # the clips already placed in its videos go out again (the later choice wins:
        for slug in _projects_of(sid):                    # a video that opted in itself before is off now too - opt_state)
            if opt_state(slug)[0] is None:
                try:
                    drop_creator_shots(slug, say, f"script {sid}: the member turned other creators' clips off")
                except SystemExit as e:                   # (busy: guard() refuses its build until optin <slug> off ran)
                    if busy is not None:
                        busy.append(slug)
                    say(f"[gta6] {slug}: {e} - python -m studio.gta6 optin {slug} off once it is done")
            elif not again:
                say(f"[gta6] {slug}: keeps other creators' clips - its own choice (optin {slug} on) came after this")
    return bool(on)


def _projects_of(sid):
    """the videos made from a script (projects/*/job.json options.script_id)"""
    d = os.path.join(ROOT, "projects")
    try:
        names = os.listdir(d)
    except OSError:
        return []
    return [s for s in names if ((_j(os.path.join(d, s, "job.json"), {}) or {}).get("options") or {}).get("script_id") == sid]


def consent_for(sid, member_yes=False, fcue=None, say=print):
    """a creator clip about to be added FOR script sid in the console (cuefind take / gameplay link --script): its consent is there
    (the page's OK on the notice, an earlier yes) -> True; the member asked Claude on the page to find that very shot (a find request
    by the page - the page asked them first) -> recorded now; member_yes (--member-said-yes: the member said yes in chat to OPT_NOTICE)
    -> recorded now; else SystemExit "ask the member first" (also when they turned it off: only their own yes turns it on again). A
    script that is not on this PC records nothing (False: the clip then needs optin <slug> on per video).
    V5.1: the member's switch ON -> True (nothing recorded: the switch covers it); the switch OFF and newer than the script's consent
    (or its page find request) -> the same ask-first SystemExit unless member_yes - no take lands in My gameplay that no video may
    use; member_yes then records the script's consent anew (newer than the off: it wins for that script - the legacy manual flow)."""
    from studio import gta6 as G
    M = member_consent()
    if M["on"] is True:
        return True
    if not sid or not G.cap_exists(sid):
        return False
    st = G.cap_state(sid)
    m_off = M["t"] if M["on"] is False else None
    if st.get("creator_gameplay") is True and (m_off is None or (_on_since(sid) or 0) > m_off):
        return True
    off = st.get("creator_gameplay") is False or m_off is not None
    fr = ((st.get("find") or {}).get(fcue) or {}) if fcue else {}
    if st.get("creator_gameplay") is not False and fr.get("by") == "page" and (m_off is None or float(fr.get("t") or 0) > m_off):
        return consent(sid, True, via="find request", say=say)
    if member_yes:
        return consent(sid, True, via="console", say=say)
    raise SystemExit(f"script {sid}: other creators' clips are {'turned OFF by the member' if off else 'not chosen by the member yet'} "
                     f"for its videos - ASK the member first, in plain words: {OPT_NOTICE} Only after their yes in chat: the same "
                     f"command with --member-said-yes (never without it)")


def _req_game(v):
    from studio import gta6 as G
    try:
        return G.gp_game((v or {}).get("game")) or "gta6"
    except SystemExit:
        return "gta6"


def find_request(sid, cues=(), on=True, missing=False, by="page", game=None):
    """the page's "Let Claude find it" (one shot) / "Find all my missing shots" (missing: every shot of the list not recorded yet)
    -> saved on the script's capture data (find: {cueNN: {t, by, game (not GTA 6 only)}}: the game of the list the page showed -
    a GTA 5 rehearsal request runs today), or cleared (on=False) -> the requests now saved"""
    from studio import gta6 as G
    g = G.gp_game(game) or "gta6"
    res = G.capture(sid, g, write_files=False)
    known = {i["cue"]: bool(i["recorded"]) for i in res["cues"]}
    known.update({x["cue"]: bool(x["recorded"]) for x in res["generic"]})
    if missing:
        cs = [i["cue"] for i in res["cues"] if not i["recorded"]]
    else:
        cs = [G.cue_id(c) for c in (cues or [])]
        bad = [str(x) for c, x in zip(cs, cues or []) if c not in known]
        if bad or not cs:
            raise SystemExit(f"no shot {', '.join(bad) or '(none given)'} in the shot list of script {sid}")
    now = time.time()

    def fn(d):
        req = dict(d.get("find") or {})
        for c in cs:
            if on:
                req[c] = {"t": now, "by": str(by or "page")[:20], **({"game": g} if g != "gta6" else {})}   # (a fresh request: Claude looks again)
            else:
                req.pop(c, None)
        d["find"] = req or None
    return dict(G.cap_update(sid, fn).get("find") or {})


def find_requests(sid, game=None):
    """the find requests of a script -> {cueNN: {t, by, game?, looked?, finds?, done}} (done = the cue has a recording of the
    request's own game); game = only that game's requests"""
    from studio import gta6 as G
    req = dict(G.cap_state(sid).get("find") or {})
    gq = G.gp_game(game) if game else None
    if gq:
        req = {c: v for c, v in req.items() if _req_game(v) == gq}
    if not req:
        return {}
    rec = {}
    for gm in {_req_game(v) for v in req.values()}:
        try:
            res = G.capture(sid, gm, write_files=False)
            rec[gm] = {i["cue"]: bool(i["recorded"]) for i in res["cues"] + res["generic"]}
        except (Exception, SystemExit):                    # noqa: BLE001 - a script without its shot list: nothing is done
            rec[gm] = {}
    return {c: dict(v, done=rec.get(_req_game(v), {}).get(c, False)) for c, v in req.items()}


_GAME_WORDS = {"gta", "gtav", "gta5", "gta6", "gtavi", "game", "grand", "theft", "auto", "hud", "minimap", "on", "off"}


def cue_query(item, cap=6):
    """a capture-list shot -> the words to look for in their videos: its WHAT (the subject: devices, framing and small words out) +
    its WHERE when that is a real place"""
    from studio import gta6 as G
    words, low = [], set()

    def add(text):
        for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", G._NAME_DROP_RX.sub(" ", str(text or ""))):
            lw = w.lower().strip("'’-")
            if lw and lw not in G._NAME_STOP and lw not in _GAME_WORDS and lw not in low:
                words.append(w.strip("'’-")); low.add(lw)
    add(item.get("what"))
    wh = str(item.get("where") or "")
    if wh and not re.match(r"^(TBD|where the line says)", wh, re.I):
        add(wh.split(" - ")[0])
    return " ".join(words[:cap])


def _take_cmd(f, cue, sid=None, game="gta6"):
    """the take command findshots prints for a find: its named second -1 s .. +7 s in the find's own clip (a suggestion: LOOK first)"""
    w = f.get("window") or [0, 0]
    ln = max(0.0, float(w[1]) - float(w[0]))
    a = max(0.0, float(f.get("named_at") or w[0]) - float(w[0]) - 1.0)
    b = min(ln, a + 8.0) if ln else a + 8.0
    return (f"python -m studio.gta6 cuefind take {f['id']} --cue {cue} --from {a:.0f} --to {b:.0f}" + (f" --script {sid}" if sid else "")
            + (f" --game {game}" if game and game != "gta6" else ""))


def _open_requests(game=None):
    """the scripts with find requests (of that game, or any) whose shot has no recording yet -> [sid] newest request first"""
    from studio import gta6 as G, scripter as SC
    out = []
    try:
        names = os.listdir(SC.D("scripts"))
    except OSError:
        return []
    for sid in names:
        req = (G.cap_state(sid).get("find") or {}) if os.path.isfile(SC.D("scripts", sid, "capture.json")) else {}
        if req:
            todo = [c for c, v in find_requests(sid, game).items() if not v.get("done")]
            if todo:
                out.append((max(float(v.get("t") or 0) for v in req.values()), sid))
    return [s for _t, s in sorted(out, reverse=True)]


def _merge_looked(sid, looked, before, game):
    """findshots' results -> the script's find requests AS THEY ARE NOW (re-read under the lock: the page - the studio server, another
    process - saves and clears requests while findshots reads YouTube for minutes): only looked / finds of the cues it searched
    change; a request the member cleared meanwhile stays cleared, one they made again meanwhile stays fresh (Claude looks again); a
    cue looked for on its own (--cue / --all, no request) gets one by the console"""
    from studio import gta6 as G
    now = time.time()

    def fn(d):
        req = dict(d.get("find") or {})
        for c, fids in looked.items():
            cur, was = req.get(c), before.get(c)
            if cur is None:
                if was is None:                           # (asked in the console: --cue / --all)
                    req[c] = {"t": now, "by": "console", **({"game": game} if game != "gta6" else {}), "looked": now, "finds": fids}
                continue                                  # cleared meanwhile (Don't look): stays cleared
            if _req_game(cur) != game or (was is not None and cur.get("t") != was.get("t")):
                continue                                  # asked again meanwhile (or for another game): Claude looks again
            req[c] = dict(cur, looked=now, finds=fids)
        d["find"] = req or None
    G.cap_update(sid, fn)


MEM_STRONG = 0.6                 # a clip memory match this good skips the YouTube search for that shot (V5.1)


def _memory_first(q, gm, c, sid, say):
    """(V5.1, 2026-11-17) the GTA 6 Stream Farm's clip memory (studio.livememory: moments of live GTA streams filed by video idea)
    is searched FIRST for a shot -> [(score, clip id, note)]; each match is printed with its sheet and the take command (the same
    consent + credit + LOOK gates as a find: python -m studio.livewatch take)"""
    try:
        from studio import livememory as LM
        rows = LM.match(q, gm, n=3)
    except Exception as e:                                # noqa: BLE001 - the memory is a help, never a blocker
        say(f"[findshots]   (the clip memory could not be read: {str(e)[:80]})")
        return []
    for sc, cid, nt in rows:
        why = ", ".join(x.get("k", "") for x in nt.get("why") or [])
        sheet = os.path.join(os.path.dirname(LM.find_clip(cid)[0] or ""), cid + "_sheet.jpg")
        say(f"  MEMORY {cid}: {nt.get('streamer')} live {str(nt.get('wall') or '')[:16]} - {why or 'filed'} (match {sc:.2f}) - "
            f"{nt.get('credit')}\n    sheet: {sheet}\n    take: python -m studio.livewatch take {cid} --cue {c}" + (f" --script {sid}" if sid else ""))
    return rows


def findshots(target=None, cue=None, all_=False, n=3, say=print, game=None):
    """the module docstring ("find my GTA shots") -> {sid or target: {cueNN: [finds]}}. Each request runs on the list of its own game
    (the page's list: GTA 6, or GTA 5 for the rehearsal); game = only that game's requests, and the list --cue / --all use (GTA 6 by
    default)"""
    from studio import gta6 as G
    gq = G.gp_game(game) if game else None
    looks = [u for u in G.unlooked() if u.get("script") and not consent_off(u["script"])]   # pasted links waiting for Claude's look (the
    #                                                     page's chip: Claude checks it) - never for a script the member turned it off for
    if target:
        targets = [str(target)]
    else:
        targets = _open_requests(gq)
        targets += [s for s in dict.fromkeys(u["script"] for u in looks) if s not in targets]
        if not targets and (cue or all_):
            cv = G.capture_view(gq)
            targets = [cv["script"]] if cv else []
        if not targets:
            say("[findshots] no shots to find: on the GTA 6 Farm page (Footage -> the \"Get gameplay from a link\" card, its list of "
                "the shots your script needs) press \"Let Claude find it\" on a shot or \"Find all my missing shots\" - or: python -m "
                "studio.gta6 findshots <script id> --all")
            return {}
    out = {}
    for tg in targets:
        sid0 = G._capture_target(tg)[2]
        req0 = dict(G.cap_state(sid0).get("find") or {}) if sid0 else {}
        for u in (u for u in looks if sid0 and u["script"] == sid0):   # the member's pasted links of this script: LOOK first
            say(f"[findshots] {tg}: a pasted link waits for your look - {u['gid']} ({u['cue'] or 'no shot'}, {u['channel']}, {u['url']}"
                + (f"; {u['note']}" if u.get("note") else "") + "): "
                f"sheet {', '.join(u['sheets'][:3]) or '(none: its tag sheet library/gta6/gameplay/' + u['gid'] + '/sheet.jpg)'} -> the RIGHT "
                f"moment, really {GAME_NAME.get(u['game'], u['game'])} gameplay (not a trailer, not another game), no facecam, no channel "
                f"logo / watermark, no burnt-in captions -> clean: python -m studio.gta6 gameplay ok {u['gid']}; else python -m studio.gta6 "
                f"gameplay remove {u['gid']} and tell the member why (other seconds or another link)")
        if cue or all_ or gq:
            games = [gq or "gta6"]
        elif not req0 and not target:                      # (here only for its pasted links: nothing to search)
            continue
        else:
            games = sorted({_req_game(v) for v in req0.values()}, key=lambda x: (x != "gta6", x)) or ["gta6"]
        for gm in games:
            res = G.capture(tg, gm, write_files=False)
            sid = res.get("script")
            items = {i["cue"]: i for i in res["cues"]}
            items.update({x["cue"]: x for x in res["generic"]})
            rec = lambda c: bool((items.get(c) or {}).get("recorded"))
            mine = {c: v for c, v in req0.items() if _req_game(v) == gm}
            label = GAME_NAME.get(gm, gm.upper())
            if cue:
                c1 = G.cue_id(cue)
                if c1 not in items:
                    raise SystemExit(f"findshots: no shot {cue} in the shot list of {tg} ({', '.join(sorted(items))})")
                todo = [c1]
            elif all_:
                todo = [i["cue"] for i in res["cues"] if not i["recorded"]]
            else:
                todo = [c for c in mine if c in items and not rec(c)]
            if not todo:
                say(f"[findshots] {tg} ({label}): nothing to find - every shot asked for has a recording")
                continue
            if gm == "gta6" and not launched():            # (2026-11-17: they run now too - one plain line, never a stop)
                say(f"[findshots] {tg}: {prelaunch_note()}")
            if sid and consent_off(sid):
                say(f"[findshots] {tg}: the member turned other creators' clips OFF for this script - nothing is looked for. Ask them "
                    f"first; only with their yes: python -m studio.gta6 optin {sid} on (or the page: Let Claude find it asks them)")
                continue
            if sid and script_mode(sid) not in ("member", "script"):
                say(f"[findshots] BEFORE a find goes into a video, ASK the member once, in plain words: {OPT_NOTICE} - only after their "
                    f"yes add --member-said-yes to the take command (it records their choice for the videos made from script {sid})")
            say(f"[findshots] {tg}: {len(todo)} shot(s) to find in other creators' {label} videos: " + ", ".join(todo))
            got, looked = {}, {}
            for c in todo:
                blocked = G._yt_blocked()
                if blocked:
                    say(f"[findshots] YouTube blocks this PC for now - stopped (never a retry loop); the requests stay saved: ask again in "
                        f"about an hour ({blocked[:80]})")
                    break
                it = items[c]
                q = cue_query(it)
                if not q:
                    say(f"[findshots] {c}: its shot names nothing to look for ({it.get('what', '')[:60]!r}) - record it, or paste a link")
                    continue
                say(f"[findshots] {c} - {str(it.get('what') or '')[:80]} -> looking for \"{q}\"")
                mem = _memory_first(q, gm, c, sid, say)            # (V5.1) the GTA 6 Stream Farm's clip memory FIRST
                if mem and mem[0][0] >= MEM_STRONG:
                    say(f"[findshots]   {c}: a strong match in the clip memory - no YouTube search for this shot (LOOK at its sheet, then take)")
                    got[c] = []
                    continue
                try:
                    fs = [f for f in cuefind(q, gm, n, say=say, note=False) if f.get("game", gm) == gm]
                except SystemExit as e:
                    say(f"[findshots]   {c}: {e}")
                    fs = []
                got[c] = fs
                looked[c] = [f["id"] for f in fs][-8:]
                for f in fs:
                    say(f"  FIND {f['id']}: \"{f['title'][:70]}\" ({f['channel']}) - named at {int(f['named_at'] // 60)}:{int(f['named_at'] % 60):02d}"
                        f" ({f.get('why', '')[:60]})" + (f" - {f['note']}" if f.get("note") else "") +
                        f"\n    sheet: {', '.join(f.get('sheets') or []) or '(none)'}\n    take: "
                        f"{_take_cmd(f, c, sid, gm)}")
            if sid and looked:
                try:
                    _merge_looked(sid, looked, mine, gm)
                except SystemExit:
                    pass
            out.setdefault(sid or tg, {}).update(got)
            if any(got.values()):
                say(f"[findshots] LOOK at every sheet (one frame a second, its time on each tile): take a find only when its seconds show "
                    f"the RIGHT moment - really {label} gameplay (not a trailer, not another game) - with no facecam, no channel logo / "
                    f"watermark and no burnt-in captions (their HUD is fine) - give --from / --to the clean seconds you SEE; a request is "
                    f"done once its shot has a recording")
    return out
