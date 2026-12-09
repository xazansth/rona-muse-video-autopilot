# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""CHANNEL AUTOPILOT (Ideation -> Autopilot, http://localhost:8765/ideation#autopilot): runs a member's faceless channel by itself -
idea -> script -> voice-over in THEIR cloned voice -> render in THEIR style -> a "ready to download" card with a publish kit. 1 or 2 videos
a day, no approval step: it learns from the channel's own numbers and keeps changing the angle while uploads flop. The member posts by
hand - this module never uploads anything to YouTube and never logs in.

  python -m studio.autopilot status                     settings, what runs now, what it waits for, today's count
  python -m studio.autopilot setup <channel link | @handle> --style <style id> --voice clone:<id> [--per-day 1|2] [--render page|claude] [--no-sfx]
  python -m studio.autopilot setup <channel> --shorts [--format auto|fact|story|list|explainer|3d|stickman|style:<id>] --voice clone:<id> [--per-day 1|2] [--no-sfx]
                                                        (--no-sfx = the page's "Without sound effects": voice + music only, no sound
                                                        effects; default = with sound effects)
                                                        (style:<id> = one of the member's saved short styles, Shorts Studio -> My short styles)
  python -m studio.autopilot todo                       what waits for the Claude console ("make my autopilot videos"), with the steps
  python -m studio.autopilot done <run id> <projects-relative mp4>   a video the console finished by hand -> its ready card
  python -m studio.autopilot setup <channel link | @handle> --tracker-only   the TRACKER alone: views, why it worked, what works - no
                                                        style, no voice, no videos made (turn Autopilot on later in setup)
  python -m studio.autopilot on | off                   start / pause the loop (the settings stay)
  python -m studio.autopilot tracking on | off          the views check every 6 h (on by itself after any setup; runs while the loop
                                                        is paused too - one YouTube request per check)
  python -m studio.autopilot track [--force]            read the channel's uploads (ONE flat list, YouTube lock) and snapshot views
  python -m studio.autopilot report [--n 20]            every upload: views at +24 h / +7 d / now, x the channel median, why it worked / didn't
  python -m studio.autopilot ideas [--n 10]             the next ideas, ranked (no YouTube call), after the NEXT line: the video a step
                                                        makes next, or "no video is made now" and why (tracker only, paused, the 2nd
                                                        channel) with the best idea
  python -m studio.autopilot idea "<subject>" --why "<the numbers behind it>" [--ref <link>]   CLAUDE'S OWN PICK for this channel
                                                        (the AI assistant's "a video like your best ones": a story Claude researched
                                                        when none of the niche's ideas looks like the channel's own hits) - it goes
                                                        first on the queue; idea --drop <key> takes it off (so does the page's Cancel)
  python -m studio.autopilot notes                      the learned "what works on this channel" notes (every idea reads them)
  python -m studio.autopilot notes --path               the notes.md file of the Autopilot channel (--channel: that one) - edit "## Your notes" there
  python -m studio.autopilot thumbs [--now]             the thumbnail check (studio/apthumbs.py): each upload's thumbnail vs the niche
                                                        winners' - by this PC's Claude (auto mode), else "check my thumbnails" in a tab
  python -m studio.autopilot studio <export.zip | Table data.csv | pasted.txt>   the member's YouTube Studio export (impressions, CTR,
                                                        average view duration, retention per video) -> the why-lists + the notes;
                                                        studio --forget removes it (everything keeps working on public views)
  python -m studio.autopilot tick                       one step of the loop (the studio page runs it every few minutes by itself; a
                                                        console step never starts a voice-over / sound pass / render: it wakes the studio)
  python -m studio.autopilot kick                       move the video in the making on NOW (files only, safe in the console): a saved
                                                        script -> the voice-over in the studio; no studio running = it is started.
                                                        `scripter save` of an Autopilot request does this by itself
  python -m studio.autopilot start [now | at HH:MM [--until HH:MM] | idle] [--claude on|off] [--swap on|off]   WHEN a new video
                                                        starts (now = as soon as the day allows, as before; at 00:00 = in a window from
                                                        that time on this PC's clock until --until, 8 h by default, wrapping past midnight
                                                        - "start my videos at midnight"; idle = when the PC is free: no keyboard or mouse
                                                        for 15 min, no video being made) + the NIGHT SHIFT (--claude on - "work on my
                                                        videos while I sleep"; a start time alone never turns it on: in that window the
                                                        studio starts the member's own Claude Code by itself for what waits for the
                                                        console - the video's script, "make my autopilot videos", the thumbnail check -
                                                        with only the studio's own scoped tools, 2 starts a job a window, 6 h a run at
                                                        most; its words in library/autopilot/night.log) + the SWAP TEST (--swap on, and
                                                        only once the owner releases it: an upload 1-4 days old at under 0.6x the
                                                        channel's normal - Claude asks the member for THAT video before a new title /
                                                        thumbnail). All off / "now" until the member chooses
  python -m studio.autopilot night [stop]               the night shift: on?, Claude working now?, the last run, this window's starts,
                                                        what it would do next, night.log; stop = stop the run that is going
  python -m studio.autopilot swap                       the swap test: uploads due (the member's yes or not yet) + each swap's lift
                                                        over the channel's normal before vs after; swap <video id> yes | done --title
                                                        "<new>" [--thumb] [--old-thumb <file>] | revert
  python -m studio.autopilot runs                       videos in the making + the ready ones
  python -m studio.autopilot kit <run id>               the publish kit of a finished video (titles, description, tags, thumbnail)
  python -m studio.autopilot posted <run id> <youtube link>   link a ready video to its upload (else it is matched by its title)
  python -m studio.autopilot channels                   the tracked channels (max 2) with their status dot in words + what pauses them
  python -m studio.autopilot channel add <link>          track a 2nd channel of the member's own (needs a download proxy: read on a proxy lane)
  python -m studio.autopilot channel remove <cid|@handle>   stop tracking it (its numbers stay on this PC: adding it again brings them back)
  python -m studio.autopilot channel use <cid|@handle>   Full Autopilot makes the videos for that channel instead (one channel at a time)
  --channel <cid|@handle> on track / report / notes / studio / tracking / ideas = that channel (default: the Autopilot channel)
  (studio/aptrack.py: the 2nd channel, the pause while clips are sourced, the status dot - GET /api/autopilot/status)

HAND-OFF (Rona's report 2026-10-26: "the script was done but never processed until I asked Claude"): the run-making part (files
only) runs under MAKE_LOCK in a step, in the studio's loop within LOOP_POLL s of a kick / wake, and in kick() right inside
`scripter save` of an Autopilot request (tagged "autopilot" on the request; any process): a saved FORMAT creates the video's own
script request before the save returns (one "process my script requests" round writes both; `scripter next` waits up to 5 min when
the request comes a moment later - expect.json), a saved SCRIPT moves the run to the voice-over at once. The voice-over, the sound
pass and the page render run ONLY in the studio (a console process would end and take them with it): the console touches kick.json,
the studio's loop (heartbeat loop.json) takes its making step within seconds; no studio running and the video needs one = kick()
starts it (like `python -m app.open --pane`) - also right after a saved format when no idea passed the faceless check yet (only the
studio reads the next ideas' transcripts; `next` then waits for the request while it starts). Each finished voice-over / sound
pass / Autopilot render wakes the next step.
A script request left on "running" with no save for 45 min (or whose auto-mode process is gone) goes back to the queue.
THE LOOP (tick(): one step at a time, a file lock so two studios / a console tick never run it twice; the video in the making
moves FIRST, then the YouTube reads, then a new video may start; in the studio the full step runs every 2 min in its own thread):
  1. track - every 6 h: ONE flat list of the channel's uploads (nichefinder.light_channel, the shared YouTube lock, >= 4 s gaps, stops at
     the first block - blocked.json); a new upload's exact publish time from its watch page (max 3 a track, cached). Views are snapshotted
     each track: +24 h / +7 d are read from the snapshots (interpolated; "about" when the PC was off around that time). Never while
     clips are sourced / a video downloads (aptrack.sourcing(): it waits and resumes by itself, one channel a tick, >= 5 min apart).
  2. learn - x = views / the channel's median (settled uploads >= 4 days old), x24 = views at +24 h / the median +24 h of earlier tracked
     uploads; word lifts, title families, length, weekday -> notes.json + notes.md (a "## Your notes" part the member / Claude can edit and
     that every idea reads). The angle: after 2 Autopilot uploads in a row under 0.7x, the next family that wins in the niche is tried
     (studio.nichefinder FAMILIES); an upload at 1x+ keeps the angle that made it.
  3. one run at a time, max per_day a day (local date): idea -> catalogue (once: a Script Reaper format of the channel's best upload, or
     of the niche's best winner for a new channel) -> script (Script Reaper write request; auto mode = headless `claude -p --model sonnet`
     when this PC's claude is logged in, else it waits for "process my script requests") -> voice-over (scripter.voice with the member's
     cloned voice: never another voice; one voice engine per PC) -> render (scripter.to_video -> a normal My videos request in the chosen
     style; render "page" = the studio's own pipeline runs it with auto approve; "claude" = it waits for the Claude console: "make my
     autopilot videos" - always for a member's style from a drawn channel nobody decided: styles() "page" False with its "why", a run
     set up on "page" goes to the console at its render step, app.jobs s_plan stops one already queued; 2026-11-15 check) -> sound
     (page renders: the build runs with the engines' automatic sounds off, then
     `studio.sounddesign auto <slug> <video>` in its own process -> <video>_sd.mp4 at -14 LUFS (state "sfx" false = the member chose
     "Without sound effects": `auto ... --no-sfx` = voice + music only, still mastered; the run carries "sfx" and its request
     options.sfx / target.json "sfx"); failed twice = the raw render is delivered and its card says why; claude renders: the
     console's own sound pass, or its no-sfx final) -> ready: the video + the publish kit (kit.json, from the script's TITLES / THUMBNAIL / DESCRIPTION / TAGS).
     Before a voice-over or a render: max 3 heavy jobs on this PC (running / queued requests + voice jobs), else it waits.
  2 a day needs >= 1 download proxy (studio.netproxy lanes): two videos of footage downloads a day through one home IP gets it blocked.
SHORTS (setup --shorts, the page's Long-form / Shorts choice): the same loop for 9:16 Shorts. Ideas = the niche's SHORTS winners
(My feeds items that are Shorts + up to 3 competitors' Shorts outliers, refresh_shorts_winners once a day; a long-form winner's subject
when no Shorts winner is known); the script = a Script Reaper Short (seconds=auto: the length MEASURED from the idea's competitor
channel's Shorts outliers, never a fixed length; one story-tied CTA allowed as the last line; shortslint runs on it); no separate
voice-over (the Shorts engine speaks it in the member's clone: voice_pick in target.json / the request); render is ALWAYS the Claude
console (no Shorts engine can cut a Short without Claude writing shots.json / scene.json): `todo` lists them, the console makes them,
`done <run> <mp4>` (or an out/short_sd.mp4 / a request's done) -> the ready card with the VERTICAL kit (title, 2 variants, description,
3-5 hashtags with #shorts first, tags, a cover-frame note). The tracker reads the channel's Shorts tab too: Shorts are only compared with
Shorts (their own median, curve, winners), long-form only with long-form.
SAVED SHORT STYLES (format "style:<id>", app/short_saved.py): the member's competitor format saved in Shorts Studio. The catalogue is
the built-in format of the style's engine, the script request carries the style's beat map / pace / ending in its notes and the
style's measured length as its seconds; the project gets the recipe (a Shorts Studio request: options.short_style -> `app.shorts_req
show` prints the SAVED STYLE block; a plain project: target.json "short_style" + style.json + the look in shorts.json via apply-style);
`todo` tells the console to follow it. A deleted style stops that run with the reason (never another format by itself).
IDEAS = the winners of My feeds (studio.nichefeed: x >= 2 the feed median, or the best by views / hour), minus the subjects the channel
already covered (its own titles + earlier Autopilot ideas), ranked by views / hour + x + what THIS channel's audience responded to (word
lifts, title families) + the current angle. Ideas are subjects, never a competitor's title or script.
FACELESS CHECK (faceless.json, 3 cached transcripts a step; FACECAM WINNERS, Rona 2026-11-10: "if it works for them we can rematch
in faceless style"): "host" = a creator's OWN LIFE (a first-person title like "I bought...", or a host-voiced transcript with personal
wording: "my wife / my house / my kids", "I bought / we moved") - never an idea, and 2+ of them make their channel a host; "facecam" =
a creator on camera with commentary / news / a breakdown (TGG, Hollow) - an idea (the writer remakes its subject FACELESS: narration +
footage, never their face, words or opinions as facts) and a yardstick everywhere except the thumbnail yardsticks (the thumbnail
check, studio.thumbnail winners: a face thumbnail is no model for a faceless one); "faceless" = narrated; "unclear". An older "host"
entry is re-kinded once from its cached transcript (no YouTube); personal ones stay host.
YOUTUBE STUDIO NUMBERS (optional, studio.json): the member drops their Studio export (Analytics -> Advanced mode -> Content -> Export ->
CSV; studio/studiocsv.py reads the ZIP / the CSV / a pasted table in 6 languages). Per upload: CTR against the member's own median and the
normal band for that many impressions (nichefinder CTR_SCALE) - low = a title / thumbnail problem; average % viewed (AVD) against their
own uploads of a similar length and nichefinder AVD_SCALE (Shorts: stayed to watch %) - low = a hook / script problem; few impressions
with normal CTR + retention = the topic was not pushed. learn() adds the CTR words, the low / high CTR and retention uploads to the notes
every script and idea reads. Without an export everything works on public views as before.
Data: library/autopilot/ (git-ignored, this PC only): state.json, track.json, notes.json, notes.md, studio.json, runs/<rid>.json.
Each tracked channel keeps its own track.json / notes.md / notes.json / studio.json in ITS folder: state.json "channels"[i].dir ("" =
library/autopilot itself - the first channel ever; else channels/<cid>/ - a 2nd channel, or a new channel set up in Change settings,
which then is the Autopilot channel). The first channel's files never move; a removed channel goes to "archived" with its folder, and
comes back to it. `notes --path` prints the Autopilot channel's notes.md. on_channel(cid) = this thread works on that channel's files.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import contextlib, errno, glob, hashlib, json, math, os, re, statistics, sys, threading, time
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import jsonio as JIO  # noqa: E402  (files the page reads while the loop / a page thread / the console rewrite them)
D = os.environ.get("RONA_AUTOPILOT_DIR") or os.path.join(ROOT, "library", "autopilot")      # the env var: tests / a dry run elsewhere
PROJ = os.path.join(ROOT, "projects")
STATE, TRACK, NOTES_J, NOTES_MD, RUNS = (os.path.join(D, f) for f in ("state.json", "track.json", "notes.json", "notes.md", "runs"))
STUDIO = os.path.join(D, "studio.json")          # the member's YouTube Studio export (their own numbers, this PC only)
SHORTS_WIN = os.path.join(D, "shorts_winners.json")  # the niche's Shorts outliers (competitor channels' Shorts tabs), read once a day
TICK_LOCK = os.path.join(D, ".tick.lock")
MAKE_LOCK = os.path.join(D, ".make.lock")          # the run-making part (files only): a step, kick() and the studio's wake share it
KICK_J = os.path.join(D, "kick.json")               # touched by kick() in any process: the studio's loop takes a making step at once
LOOP_J = os.path.join(D, "loop.json")               # the studio loop's heartbeat {pid, at}: is the studio running its Autopilot loop?
EXPECT_J = os.path.join(D, "expect.json")           # "the video's own script request comes in a moment": `scripter next` waits for it
DAY = 86400.0
TRACK_IDLE = 20 * 60                 # with a download proxy AND nothing being made on the PC: the views every 20 min
TRACK_FAST = 3600                    # with a download proxy (netproxy lanes): the channel every hour, the YouTube reads ride the proxy
TRACK_EVERY = 6 * 3600              # one flat list of the channel every 6 h (the Niche Finder re-reads nothing younger: FRESH_MIN_AGE)
INFO_PER_TRACK = 3                  # watch pages of NEW uploads per track (their exact publish time)
MAX_HEAVY = 3                       # heavy jobs on this PC (renders, footage downloads, voice-overs) before Autopilot waits
FLOP_X, WIN_X, OUTLIER_X = 0.7, 1.5, 2.0
FLOPS_TO_TURN = 2                   # Autopilot uploads in a row under FLOP_X before the angle changes
LOOP_EVERY = 120                    # s between two loop ticks in the studio page (the YouTube reads: views, feeds, idea checks)
LOOP_POLL = 3                       # s: the studio's loop looks this often for a saved script / a finished voice-over, render, sound pass
LOOP_BUSY_RETRY = 10                # s: a step that found another step running is tried again this soon (never LOOP_EVERY later)
LOOP_BEAT = 15                      # s between two heartbeats of the studio's loop (loop.json)
LOOP_ALIVE = 60                     # s: an older heartbeat = the studio's Autopilot loop is not running
EXPECT_S = 300                      # s `scripter next` waits for the video's script request Autopilot is about to create
SCRIPT_RECHECK = 6 * 3600           # s before "is claude logged in?" is asked again
NEED_PROXY = ("2 videos a day needs at least one download proxy (studio page -> the top of HOME -> Download proxies). With only your home "
              "internet, two videos a day of footage downloads gets your IP blocked by YouTube. Add a proxy, or pick 1 video a day.")
SHORT_FORMATS = {"auto": "the writer picks (fact, story, list or explainer)", "fact": "Fact", "story": "Story", "list": "List / countdown",
                 "explainer": "Explainer", "3d": "3D explainer", "stickman": "Stickman"}
SHORTS_BY_HAND = ("Shorts are edited in the Claude console: no Shorts engine can cut a Short by itself yet, so each one waits for "
                  "\"make my autopilot videos\" in a Claude tab (script, measured length and request are ready).")
NEED_VOICE = ("Autopilot speaks in YOUR voice: add your own voice first (Ideation -> My voices -> + Add my voice), then pick it here. "
              "It cannot start without one.")
_STOP = set("""a an the and or of to in on for with without from by at is are was were be been it its this that these those you your i me
my we our they them their he she his her not no yes do does did how why what when where who which will would can could should just than
then so if as vs into over under out up down about after before more most very new best top first last one two three four five six seven
eight nine ten every all any some only ever never really video videos official full part ep episode shorts short here there s t""".split())
_THREADS = {}                        # run id -> the thread doing its script / voice step (this process)
_LOOP = {"t": None, "stop": threading.Event(), "wake": threading.Event(), "serving": threading.Event(), "tick": None, "next": 0.0}
BUSY = "another Autopilot step is running on this PC"
_say = lambda m: print(m, flush=True)


# ------------------------------------------------------------------ files
# (2026-11-17) Through studio.jsonio: the page polls state.json / track.json / notes.md while the studio's loop, the page's own
# requests, aptrack and the Claude console's steps rewrite them. On Windows a read that met a replace failed (PermissionError) and
# _j answered {} - a caller's `st = state(); st[k] = v; _save_state(st)` then saved {k: v} over the member's whole setup (channel,
# mode, style, voice, queue, the 2nd channel...); the temp name <file>.<pid>.tmp was one per process (two threads wrote into one
# temp file). The race test (tools/jsonio_selftest.py 5): 521 failed writes, 4,959 wiped reads, 1,393 lost updates in 2.5 s.
def _j(p, d=None, strict=False):
    """the file's JSON, or d (missing / broken). Windows: a read that meets a rewrite is read again (~0.4 s); strict = the read of a
    read-modify-write - one that stays refused raises instead of answering d (d written back would replace the whole file)"""
    return JIO.read_json(p, d, strict=strict)


def _w(p, o):
    """o -> p: its own temp file (process + thread + call), the replace tried again for ~2 s while a reader holds p (Windows), then
    the real error raised - the old file stays as it was"""
    JIO.write_json(p, o)


class _Unread(dict):
    """state.json as a read that stayed refused gives it (Windows: it was being replaced for ~0.4 s): empty for the page that polls,
    never saved - _save_state refuses it, so `st = state(); st[k] = v; _save_state(st)` can no longer put one key over the setup"""


def _read_state(strict=False):
    try:
        raw = _j(STATE, {}, strict=True)
    except OSError:
        if strict:
            raise
        return _Unread()
    return raw if isinstance(raw, dict) else {}


@contextlib.contextmanager
def _state_lock():
    """one read-modify-write of state.json at a time: this process's threads (the studio's loop, the page's requests, aptrack) on a
    lock per file, the other processes (the Claude console's steps) on its OS lock - studio.jsonio.locked, re-entrant in one thread"""
    with JIO.locked(STATE):
        yield


@contextlib.contextmanager
def _state_edit():
    """with _state_edit() as st: change st - saved when the block ends (nothing when it raises). Read under _state_lock() and
    strictly: a read that stays refused raises - the caller fails loudly, state.json untouched. Inside on_channel(<the 2nd
    channel>) st is that channel's view (saved through _save_ctx, as before)"""
    with _state_lock():
        st = state(strict=True)
        yield st
        _save_state(st)


def state(strict=False):
    """state.json; inside on_channel(<the 2nd channel>) the same dict seen from that channel (its channel, tracking, kind, angle;
    mode "tracker" - it is never the channel Autopilot makes videos for). A read that stays refused: strict (_state_edit) raises,
    else an empty _Unread (the page shows that poll as not set up; it is never saved)"""
    raw = _read_state(strict)
    rec = _ctx_rec(raw)
    if not rec:
        return raw
    v = _ctx_view(raw, rec)
    return _Unread(v) if isinstance(raw, _Unread) else v


def _save_state(st):
    if isinstance(st, _Unread):
        raise PermissionError(errno.EACCES, "Autopilot's settings (state.json) could not be read just now - another step was "
                                            "rewriting them; nothing was saved over them, the next step tries again", STATE)
    with _state_lock():
        rec = _ctx_rec()
        if rec:                                        # the 2nd channel's view: its own keys go to its record, the rest as usual
            return _save_ctx(st, rec)
        st["updated"] = time.time()
        _w(STATE, st)
        _CHC.pop("v", None)
        _CHC["last"] = dict(st)


def track_data(strict=False):
    """the channel's track.json (its whole history: every upload's view snapshots). strict = the read of a read-modify-write: a read
    that stays refused raises - an empty history written back would lose every snapshot (2026-11-17)"""
    p = _cf("track.json")
    return _j(p, {"videos": {}, "fetched": 0}, strict=strict) or {"videos": {}, "fetched": 0}


# ------------------------------------------------------------------ the tracked channels (the Autopilot channel + one more)
CH_DIR = "channels"                  # a 2nd channel's files: <D>/channels/<cid>/ (the first channel's files stay where they always were)
MAX_CHANNELS = 2
_CH_KEYS = {"channel", "mode", "on", "tracking", "kind", "short_format", "short_style_name", "angle", "queue", "last_track", "track_error",
            "catalog", "catalog_rid", "catalog_from", "catalog_error", "catalog_failed_at", "paused_reason", "paused_style", "claude_ideas"}
STASH_KEYS = ("catalog", "catalog_rid", "catalog_from", "catalog_error", "catalog_failed_at", "angle", "queue",   # per channel, kept on
              "claude_ideas")    # a switch (claude_ideas: Claude's own picks - 2026-11-22 review: global, they went into the 2nd channel's
#                                  ideas, and after a switch Full Autopilot made channel A's researched story on channel B)
_CID_RX = re.compile(r"UC[\w-]{22}")
_CTX = threading.local()             # .cid = the channel this thread works on (None = the Autopilot channel)
_CHC = {}                            # "v": state.json as last read for channels() (mtime + size), "last": the state this process read
#                                      or saved last (read-only)


def _raw_state():
    """state.json for channels() and the folder of each channel's files (read-only, cached while its mtime + size stay). A read that
    stays refused (Windows: a replace under way) is never cached: the state this process read or saved last stands in - an empty
    one was cached until the next write (no channels on the page, the Autopilot channel's track.json / notes looked for in the
    wrong folder: _cdir)"""
    try:
        s = os.stat(STATE)
        k = (s.st_mtime_ns, s.st_size)
    except FileNotFoundError:
        return {}
    except OSError:
        return _CHC.get("last") or {}
    v = _CHC.get("v")                                  # one (key, dict) tuple: threads never see a key without its dict
    if not v or v[0] != k:
        raw = _read_state()
        if isinstance(raw, _Unread):
            return _CHC.get("last") or raw
        v = (k, raw)
        _CHC["v"], _CHC["last"] = v, raw
    return v[1]


def channels(st=None):
    """the tracked channels, the Autopilot channel first: [{cid, link, name, subs, handle, dir, tracking, lane, added, kind}] (max 2).
    An old single-channel state.json reads as one channel with dir "" (its files stay where they are) - nothing is written on read."""
    raw = st if st is not None else _raw_state()
    ch = raw.get("channel") or {}
    if not ch.get("cid"):
        return []
    lst = [dict(c) for c in raw.get("channels") or [] if isinstance(c, dict) and c.get("cid")]
    ap = next((c for c in lst if c["cid"] == ch["cid"]), None)
    if ap is None:                                     # an old state, or a channel set up by an older studio
        old = next((dict(c) for c in raw.get("archived") or [] if isinstance(c, dict) and c.get("cid") == ch["cid"]), {})
        used = {c.get("dir") or "" for c in lst}
        ap = dict(old, dir=old.get("dir") if "dir" in old else ("" if "" not in used else f"{CH_DIR}/{ch['cid']}"))
        ap.pop("removed", None)
        lst.insert(0, ap)
    ap.update({k: ch.get(k) for k in ("link", "cid", "name", "subs", "handle")}, tracking=raw.get("tracking", True) is not False, lane=0)
    ap.setdefault("dir", "")
    ap.setdefault("added", raw.get("created"))
    return [ap] + [c for c in lst if c is not ap and c["cid"] != ap["cid"]][:MAX_CHANNELS - 1]


def own_cids(st=None):
    """every channel of the member's own on this PC (tracked + archived): never a niche winner, never a length reference"""
    raw = st if st is not None else _raw_state()
    return {c["cid"] for c in channels(raw)} | {c.get("cid") for c in raw.get("archived") or [] if isinstance(c, dict) and c.get("cid")}


def _rec_of(cid, raw=None):
    """(the record of that channel, is it the Autopilot channel) - an archived one is found too ({"archived": True})"""
    raw = raw if raw is not None else _raw_state()
    lst = channels(raw)
    for i, c in enumerate(lst):
        if c["cid"] == cid:
            return c, i == 0
    old = next((c for c in raw.get("archived") or [] if isinstance(c, dict) and c.get("cid") == cid), None)
    return (dict(old, archived=True), False) if old else (None, False)


class on_channel:
    """with on_channel(cid): track.json, notes, the Studio export and state() of THIS thread are that channel's (None / the Autopilot
    channel's cid = exactly as before). A cid that is not a channel id is refused (it becomes a folder name)."""

    def __init__(self, cid):
        cid = (cid or "").strip() or None
        if cid and not _CID_RX.fullmatch(cid):
            raise SystemExit(f"not a channel id: {cid[:40]}")
        self.cid = cid

    def __enter__(self):
        self.old = getattr(_CTX, "cid", None)
        _CTX.cid = self.cid
        return self

    def __exit__(self, *a):
        _CTX.cid = self.old


def _ctx_cid():
    return getattr(_CTX, "cid", None)


def _ctx_rec(raw=None):
    """the record of the channel this thread works on when it is NOT the Autopilot channel, else None"""
    cid = _ctx_cid()
    if not cid:
        return None
    rec, is_ap = _rec_of(cid, raw)
    if is_ap:
        return None
    return rec or {"cid": cid, "dir": f"{CH_DIR}/{cid}", "unknown": True}


def _dir_of(rec):
    d = (rec or {}).get("dir") or ""
    return os.path.join(D, *d.split("/")) if d else D


def _cdir():
    """the folder of this thread's channel (on_channel), else of the Autopilot channel (D for the first channel ever)"""
    cid = _ctx_cid()
    if cid:
        rec, _ = _rec_of(cid)
        return _dir_of(rec or {"dir": f"{CH_DIR}/{cid}"})
    lst = channels()
    return _dir_of(lst[0]) if lst else D


def _cf(name):
    return os.path.join(_cdir(), name)


def _content_kind(tr):
    """what a channel posts, from its own tracked uploads: "shorts" / "long" (None = too few uploads to say)"""
    vs = list((tr.get("videos") or {}).values())
    if len(vs) < 3:
        return None
    sh = sum(1 for v in vs if v.get("short"))
    return "shorts" if sh > len(vs) - sh else "long"


def _ctx_view(raw, rec):
    tr = _j(os.path.join(_dir_of(rec), "track.json"), {}) or {}
    v = {k: x for k, x in raw.items() if k not in _CH_KEYS}
    v.update(channel={k: rec.get(k) for k in ("link", "cid", "name", "subs", "handle")}, mode="tracker", on=False, queue=[],
             tracking=rec.get("tracking", True) is not False and not rec.get("archived"),
             kind=_content_kind(tr) or rec.get("kind") or "long", last_track=tr.get("last_track"))
    if rec.get("angle"):
        v["angle"] = rec["angle"]
    if tr.get("err"):
        v["track_error"] = tr["err"]
    return v


def _save_ctx(st, rec):
    with _state_lock():                                # (2026-11-17) the state read again under the lock, strictly: never {} saved
        raw = _read_state(strict=True)                 # with the 2nd channel's keys over the whole setup
        for k, x in st.items():
            if k not in _CH_KEYS and k != "updated":
                raw[k] = x
        lst = channels(raw)
        tgt = next((c for c in lst[1:] if c["cid"] == rec["cid"]), None) or \
            next((c for c in raw.get("archived") or [] if isinstance(c, dict) and c.get("cid") == rec["cid"]), None)
        if tgt is not None:
            if "tracking" in st:
                tgt["tracking"] = st.get("tracking") is not False
            for k in ("angle", "kind"):
                if st.get(k):
                    tgt[k] = st[k]
        if lst:
            raw["channels"] = lst
        raw["updated"] = time.time()
        _w(STATE, raw)
        _CHC.pop("v", None)
        _CHC["last"] = dict(raw)


def run_get(rid):
    return _j(os.path.join(RUNS, os.path.basename(rid) + ".json"))


_TT_DUE = set()                     # (video-time item 13) runs just made ready: their video's time table is written once saved


def run_put(r):
    if "updated" not in r and not r.get("cid"):        # a new run: the channel it is made for (the Autopilot channel right now)
        r["cid"] = (_raw_state().get("channel") or {}).get("cid")
    r["updated"] = time.time()
    _w(os.path.join(RUNS, r["id"] + ".json"), r)
    if r.get("id") in _TT_DUE:                          # (a run just made ready: its video's time table - script -> ready - written)
        _TT_DUE.discard(r["id"])
        try:
            from studio import timetable as TT
            if r.get("slug"):
                TT.write_table(r["slug"], os.path.join(PROJ, r["slug"]))
        except Exception:                              # noqa: BLE001 - the time table never stops a run
            pass
    return r


def _run_cid(r):
    """the channel a run was made for; runs from before two channels = the first channel's (its files are in D itself)"""
    if r.get("cid"):
        return r["cid"]
    raw = _raw_state()
    first = next((c for c in channels(raw) + list(raw.get("archived") or []) if isinstance(c, dict) and not c.get("dir")), None)
    return (first or {}).get("cid") or (raw.get("channel") or {}).get("cid")


def runs():
    out = []
    if os.path.isdir(RUNS):
        for f in os.listdir(RUNS):
            if f.endswith(".json"):
                r = _j(os.path.join(RUNS, f))
                if r and r.get("id"):
                    out.append(r)
    return sorted(out, key=lambda r: -r.get("created", 0))


def _log(r, msg):
    r.setdefault("log", []).append([round(time.time()), str(msg)[:300]])
    r["log"] = r["log"][-40:]
    r["detail"] = str(msg)[:300]


def _today(t=None):
    return time.strftime("%Y-%m-%d", time.localtime(t or time.time()))


# ------------------------------------------------------------------ text helpers
def words(t):
    return {w for w in re.findall(r"[a-z][a-z0-9']{2,}", (t or "").lower()) if w not in _STOP and not w.isdigit()}


# title FORMAT words ("the rise and fall of", "the dark truth about", "how ... actually works"): they say how a video is packaged, not
# what it is about - two "rise and fall" videos on different companies are different subjects
FORMAT_WORDS = set("""rise fall dark truth secret secrets untold history entire full complete explained explain explaining actually work works
working real reason inside ranked ranking versus evolution timeline mystery mysteries solved facts fact nobody anymore happened happens
happen story stories behind biggest greatest worst insane crazy shocking incredible things ways reasons why""".split())


def subject_words(t):
    return words(t) - FORMAT_WORDS


def similar(a, b):
    """0-1: how much two titles share their SUBJECT words (format words left out; Jaccard; 3+ shared words = the same subject)"""
    A, B = subject_words(a), subject_words(b)
    if not A or not B:
        return 0.0
    k = len(A & B)
    return 1.0 if k >= 3 else k / len(A | B)


def family(t):
    from studio import nichefinder as NF
    low = (t or "").lower()
    return next((nm for nm, rx, _, _ in NF.FAMILIES if re.search(rx, low)), None)


def _template(fam):
    from studio import nichefinder as NF
    return next((tp for nm, _, tp, _ in NF.FAMILIES if nm == fam), None)


def _med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def _mmss(s):
    if not s:
        return "?"
    s = int(round(s))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def _fmt(n):
    if n is None:
        return "-"
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.1f}K" if n >= 1e3 else str(int(n))


# ------------------------------------------------------------------ what the PC has (voice, proxies, styles, heavy jobs)
def my_voices():
    """the member's own cloned voices (My voices) as picker values clone:<id> - Autopilot never uses a free / stock voice"""
    try:
        from studio import voices as V
        return [{"id": "clone:" + v["id"], "name": v.get("name") or v["id"], "language": v.get("language")} for v in V.list_voices()]
    except Exception:
        return []


OWN = "own"                           # the member records / uploads the voice-over on the run's card (our voice engine is not their voice)
OWN_NAME = "your own voice-over (you upload it)"


def voice_ok(v):
    v = str(v or "")
    if v == OWN:
        return True
    if not v.startswith("clone:"):
        return False
    return any(x["id"] == v for x in my_voices())


def track_every():
    """how often the channel is read: on a download proxy every 20 min while nothing is being made (no Autopilot video in progress,
    no heavy job), hourly while one is; every 6 h on the member's home IP (never get it flagged)"""
    if not proxy_lanes():
        return TRACK_EVERY
    from studio import aptrack                         # two channels on ONE proxy: each read half as often (the proxy never more than now)
    return (TRACK_IDLE if not active_run() and heavy_jobs() == 0 else TRACK_FAST) * aptrack.share_factor()


def proxy_lanes():
    """download lanes that are real proxies (studio.netproxy) - 2 videos a day needs at least one"""
    try:
        from studio import netproxy
        return sum(1 for l in netproxy.lanes() if l.get("proxy"))
    except Exception:
        return 0


def styles():
    """the long-form catalog styles; "page" = the studio's automatic planner can make it, else only the Claude console can ("why":
    a member's style from a drawn channel nobody decided - _drawn_why, 2026-11-15 check)"""
    try:
        from studio import styles as S
        out = []
        for s in S.available():
            if "long" not in (s.get("formats") or ["long"]):
                continue
            pl = s.get("planner") or ""
            auto = not (s.get("builder") or s.get("engine") or "NOT the automatic planner" in pl or "timed scene list" in pl)
            why = _drawn_why(s["id"]) if auto and s.get("user") else ""
            out.append({"id": s["id"], "name": s["name"], "niche": s.get("niche"), "page": auto and not why, "mine": bool(s.get("user")),
                        **({"why": why} if why else {})})
    except Exception:
        out = []
    return out + stickman_styles()


def _drawn_why(style):
    """(2026-11-15 check of d1498e0: a member's catalog style measured drawn was page-rendered into stock footage - the DRAWN STYLE
    question was only a log line nobody read) the plain reason its videos never go through the studio's automatic planner: a
    member's style measured drawn that nobody decided (or whose drawn look the member chose) - its videos go to the Claude console,
    whose app.status show asks once: its drawn look, or keep it as a catalog style (studio.reapchannel drawn_page_why). "" for a
    style kept as a catalog style (--keep / --commentary / --filmed), a filmed / unmeasured / built-in one, a stickman look (as before)"""
    if not style or ":" in str(style):
        return ""
    try:
        from studio import reapchannel as RC
        return RC.drawn_page_why(style)
    except Exception:                                   # noqa: BLE001 - never stops the page or a step
        return ""


def _style_id(fmt):
    """"style:<id>" (a saved short style as an Autopilot Shorts format) -> <id>, else None"""
    return fmt[6:] if isinstance(fmt, str) and fmt.startswith("style:") and len(fmt) > 6 else None


def short_styles():
    """the member's saved short styles (Shorts Studio -> My short styles, app/short_saved.py) as Shorts formats style:<id>, then the
    shipped pack short styles (the Instagram styles ig_*: "pack": true)"""
    try:
        from app import short_saved as SSV
        cs = sorted(SSV.cards(), key=lambda c: bool(c.get("pack")))
        return [{"id": "style:" + c["id"], "name": ("Instagram · " if c.get("pack") else "My style · ") + c["name"], "engine": c["engine"],
                 "engine_name": c["engine_name"], "seconds": c["seconds"], "pack": bool(c.get("pack"))} for c in cs]
    except Exception:
        return []


def stickman_styles():
    """long-form stickman (V3.5): every Stickman Studio look as "stickman:<look>" - the built-in looks + the member's cloned looks.
    Only the Claude console animates a stickman video, so these always render "claude" (a Stickman Studio request, 16:9)"""
    try:
        from studio.flags import v35
        if not v35():
            return []
        from studio.stickman import themes as T
        looks = list(T.ordered()) + [(k, th) for k, th in T.user_themes().items() if k not in T.THEMES]
        return [{"id": "stickman:" + k, "name": "Stickman · " + th.get("name", k), "niche": th.get("niche"), "page": False,
                 "mine": bool(th.get("user")), "stickman": True} for k, th in looks]
    except Exception:
        return []


def _sfx_bool(v):
    """the setup's "Sound effects" choice -> True (with, the default) / False (without: voice + music only)"""
    from studio.sounddesign import sfx_value
    return sfx_value(v) is not False


def _mark_sfx(r, j):
    """the run's "Sound effects" choice goes WITH its request: job.json options.sfx (saved by _hand_over / jobs.save) or, for a plain
    Shorts project (no job.json), target.json "sfx" - so `show`, `todo`, studio.sounddesign.sfx_on and the build env all see it.
    A run from before the choice (no "sfx" key) changes nothing."""
    if "sfx" not in r or not (j or {}).get("slug"):
        return
    if j.get("id"):
        j.setdefault("options", {})["sfx"] = bool(r["sfx"])
        return
    from app import jobs
    tp = os.path.join(jobs.PROJ, j["slug"], "target.json")
    with JIO.locked(tp):                               # (2026-11-17: read strictly under its lock - never a target.json from nothing)
        tj = _j(tp, {}, strict=True) or {}
        tj["sfx"] = bool(r["sfx"])
        _w(tp, tj)


def _stickman_request(r, st):
    """the voiced script -> a Stickman Studio request (16:9, the run's look, the member's clone voice-over + its word times), waiting
    for the Claude console ("make my autopilot videos" -> app.stickman_req). Returns the job like scripter.to_video."""
    import shutil
    from app import stickman_req as SQ, jobs
    from studio import scripter as SC
    from studio.stickman import themes as T
    look = r["style"].split(":", 1)[1]
    th = T.get(look)
    if not th:
        raise SystemExit(f"the stickman look '{look}' is not on this PC any more - pick another style in Autopilot")
    md = open(SC.D("scripts", r["sid"], "script.md"), encoding="utf-8").read()
    text = SC.narration(md)
    kit = r.get("kit") or {}
    opts = {"aspect": "16:9", "look": look, "look_name": th.get("name", look), "look_user": bool(th.get("user")), "format": "explainer",
            "idea": kit.get("title") or "", "script": text, "voice": "own", "language": st.get("language") or "English",
            "own_audio": "audio/own_voice.mp3", "sfx": r.get("sfx") is not False,
            "notes": "Autopilot video: the voice-over (the member's clone) and its word times are ready in audio/ - build the scene on them, "
                     "never re-voice it.", "rules": ""}
    j = SQ.new_request(kit.get("title") or f"Stickman · {th.get('name', look)}", opts)
    d = os.path.join(jobs.PROJ, j["slug"])
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    shutil.copy(SC.D("scripts", r["sid"], "voice.mp3"), os.path.join(d, "audio", "own_voice.mp3"))
    wj = SC.D("scripts", r["sid"], "voice.words.json")
    if os.path.exists(wj):
        shutil.copy(wj, os.path.join(d, "audio", "own_voice.words.json"))
    open(os.path.join(d, "script.txt"), "w", encoding="utf-8").write(text)
    return j


def heavy_jobs():
    """heavy jobs on this PC right now: requests running / queued / downloading (any kind, page or Claude console), a Fast export
    rendering its graphics + a voice job.
    In the studio a request its own pipeline runs is counted from memory (a studio restart marks the ones it cut off "interrupted";
    their job.json may still say "running" - never a heavy job that nothing runs)."""
    n, now = 0, time.time()
    pj = PROJ
    mem = getattr(sys.modules.get("app.jobs"), "JOBS", None) or {}
    try:
        names = os.listdir(pj)
    except OSError:
        names = []
    for s in names:
        try:                                            # a Fast export rendering this video's graphics (its lock: a heartbeat every 15 s)
            if now - os.path.getmtime(os.path.join(pj, s, "out", "fast", "export.lock")) < 90:
                n += 1
                continue
        except OSError:
            pass
        p = os.path.join(pj, s, "job.json")
        try:
            if now - os.path.getmtime(p) > 12 * 3600:      # a request nobody touched for 12 h is not running any more
                continue
        except OSError:
            continue
        j = _j(p) or {}
        status = j.get("status")
        m = mem.get(j.get("id")) if j.get("id") else None
        if m is not None and (j.get("options") or {}).get("runner") != "claude":
            status = m.get("status")                   # this studio's own pipeline: its memory is the truth
        elif status == "running" and os.path.isfile(os.path.join(pj, s, "out", "cloud", "state.json")):
            try:                                       # a cloud render whose process is gone (a crash): written down as interrupted
                from studio import cloud as CL         # (studio/cloud.py state()) - never a heavy job nothing runs
                if CL.state(s).get("crashed"):
                    status = (_j(p) or {}).get("status")
            except Exception:                          # noqa: BLE001
                pass
        if status in ("running", "queued", "downloading"):
            n += 1
    if any(t.is_alive() and (t.name.startswith(("scripts-voice-", "autopilot-voice-"))) for t in threading.enumerate()):
        n += 1
    return n


# ------------------------------------------------------------------ setup
def mode(st=None):
    """"tracker" (the channel's numbers only, no videos made) or "autopilot" (the loop too); old states: autopilot when a voice is set"""
    st = st if st is not None else state()
    return st.get("mode") or ("autopilot" if st.get("voice") else "tracker")


def tracking(st=None):
    """is the views check on? (after any setup, until the member turns it off; independent of the loop being paused)"""
    st = st if st is not None else state()
    return bool(st.get("channel")) and st.get("tracking", True) is not False


def _channel_link(link):
    link = (link or "").strip()
    if not re.search(r"(youtube\.com|youtu\.be)/|^@[\w.\-]+$|^UC[\w-]{22}$", link):
        raise SystemExit("Paste YOUR YouTube channel link (youtube.com/@yourchannel)")
    return link


def _read_channel(link, cb=None):
    """the member's channel, read once (YouTube lock) -> (channel dict, cid) - a channel with no public upload is fine (tracked from 0)"""
    from studio import nichefinder as NF
    c = NF.fetch_channel(link, cb=cb) or {}
    cid = c.get("id") or NF.resolve(link)
    if not cid:
        raise SystemExit("Could not find that channel on YouTube - check the link (youtube.com/@yourchannel)")
    return c, cid


def _channel_now(link, cb=None):
    """setup's read of the member's channel -> (channel dict, cid, read?). While clips are being sourced (studio/aptrack.py: the
    tracker's pause) nothing is read: a channel tracked here already (or archived) keeps its saved record, a new one is refused in
    plain words - try again after the download"""
    from studio import aptrack
    g = aptrack.gate()
    if g:
        raw = _raw_state()
        known = aptrack._find(link, channels(raw) + [c for c in raw.get("archived") or [] if isinstance(c, dict)])
        if known and known.get("cid"):
            return {"id": known["cid"], "name": known.get("name"), "subs": known.get("subs"), "handle": known.get("handle")}, known["cid"], False
        raise SystemExit(aptrack.wait_words(g, "setting up a new channel"))
    c, cid = _read_channel(link, cb)
    return c, cid, True


def _new_channel(old, cid):
    """another channel than before: the 2nd tracked channel becomes the Autopilot channel (its history, notes and format come back),
    or a new channel starts its own history in channels/<cid>/ - the old one is archived with its files (adding it again restores it)"""
    if (old.get("channel") or {}).get("cid") == cid:
        return
    from studio import aptrack
    aptrack.switch_in(old, cid)


def setup_tracker(link, cb=None, own=False):
    """the TRACKER alone: the member's channel link only (no style, no voice, nothing made) -> the dashboard: views at +24 h / +7 d,
    x the channel median, why it worked / didn't, the learned notes and the next ideas. Autopilot can be turned on later (setup).
    own=True (Link your channel): the channel's feed in My feeds is its own, named after it (_ensure_feed)."""
    link = _channel_link(link)
    c, cid, read = _channel_now(link, cb)
    with _state_lock():                                # (2026-11-17) read strictly under the lock: never a setup over a state it could
        old = state(strict=True)                       # not read (the 2nd channel, the archived ones, the queue...)
        _new_channel(old, cid)
        st = dict(old, channel={"link": link, "cid": cid, "name": c.get("name"), "subs": c.get("subs"), "handle": c.get("handle")},
                  mode="tracker", on=False, tracking=True, created=old.get("created") or time.time())
        st.pop("paused_reason", None)
        _save_state(st)
    if read:
        _seed_track(c)
    return st, _ensure_feed(link, cid, own=own)


def setup(link, style, voice, per_day=1, render="page", cb=None, kind="long", short_format="auto", sfx=True):
    """the member's channel + Long-form (their style) or Shorts (a Shorts format) + their cloned voice + 1 or 2 a day + with or without
    sound effects (sfx False = "Without sound effects": voice + music only). Reads the channel once (YouTube lock). Shorts always go to
    the Claude console (SHORTS_BY_HAND)."""
    link = _channel_link(link)
    if not voice_ok(voice):
        raise SystemExit(NEED_VOICE)
    kind = "shorts" if kind == "shorts" else "long"
    if voice == OWN and kind == "shorts":
        raise SystemExit("Your own voice-over works for long-form videos. Shorts are spoken by the Shorts engine: pick one of My voices.")
    fmt = (short_format if short_format in SHORT_FORMATS else "auto") if kind == "shorts" else None
    ssid = _style_id(short_format) if kind == "shorts" else None
    if ssid:                                           # one of the member's saved short styles (Shorts Studio -> My short styles)
        from app import short_saved as SSV
        err = SSV.problem(ssid)
        if err:
            raise SystemExit(err)
        fmt = "style:" + ssid
        ss_name = (SSV._read(ssid) or {}).get("name") or ssid
        st_, style = {"name": "Shorts - My style · " + ss_name, "page": False}, None
    elif kind == "shorts":
        st_, style = {"name": "Shorts - " + SHORT_FORMATS[fmt], "page": False}, None
    else:
        st_ = next((s for s in styles() if s["id"] == style), None)
        if not st_:
            raise SystemExit(f"unknown style '{style}' - pick one of the catalog styles")
    per_day = 2 if str(per_day) == "2" else 1
    if per_day == 2 and proxy_lanes() < 1:
        raise SystemExit(NEED_PROXY)
    render = "claude" if kind == "shorts" or render == "claude" or not st_["page"] else "page"
    c, cid, read = _channel_now(link, cb)
    vname = OWN_NAME if voice == OWN else next((v["name"] for v in my_voices() if v["id"] == voice), voice)
    with _state_lock():                                # (2026-11-17) read strictly under the lock: never a setup over a state it could
        old = state(strict=True)                       # not read (the 2nd channel, the archived ones, the queue...)
        _new_channel(old, cid)
        if (old.get("kind") or "long") != kind or old.get("short_format") != fmt:   # another kind / format: a new script format + angle
            for k in ("catalog", "catalog_rid", "catalog_from", "catalog_error", "catalog_failed_at", "angle"):
                old.pop(k, None)
        st = dict(old, channel={"link": link, "cid": cid, "name": c.get("name"), "subs": c.get("subs"), "handle": c.get("handle")},
                  style=style, style_name=st_["name"], voice=voice, voice_name=vname, per_day=per_day, render=render,
                  mode="autopilot", kind=kind, short_format=fmt, on=True, tracking=True, created=old.get("created") or time.time(),
                  sfx=_sfx_bool(sfx))
        st.pop("paused_reason", None); st.pop("paused_style", None); st.pop("short_style_name", None)
        if ssid:
            st["short_style_name"] = ss_name
        _save_state(st)
    if read:
        _seed_track(c)
    feeds_note = _ensure_feed(link, cid)
    if st_.get("why"):                                 # (2026-11-15 check) a member's style from a drawn channel: why the console makes it
        feeds_note = f"{feeds_note} {st_['why']}.".strip()
    return st, feeds_note


def _upd(tr, v, short, seen_at, seeded=False, pos=None):
    """one upload of the channel's Videos or Shorts tab -> its tracker record (+ a view snapshot, at most one per 30 min)"""
    if not v.get("id") or v.get("live") in ("is_live", "is_upcoming"):
        return None
    new = v["id"] not in tr["videos"]
    rec = tr["videos"].setdefault(v["id"], {"id": v["id"], "first_seen": seen_at, "snaps": []})
    if seeded and new:
        rec["seeded"] = True                           # it existed before Autopilot watched: its age is unknown until read
    rec.update(title=v.get("title") or rec.get("title"), dur=v.get("dur") or rec.get("dur"), short=short)
    if pos is not None:
        rec["tab_pos"] = pos
    if not rec.get("ts_exact") and v.get("ts"):
        rec["ts"] = v["ts"]
    if v.get("views") is not None and (not rec["snaps"] or seen_at - rec["snaps"][-1][0] > 1800):
        rec["snaps"].append([round(seen_at), int(v["views"])])
        rec["snaps"] = rec["snaps"][-200:]
    return rec


def _seed_track(c):
    """the channel read at setup = the first snapshot (0 extra calls): its Videos tab and its Shorts tab. Its history is read strictly
    under its lock (2026-11-17): a read that stays refused raises - never an empty history written over the channel's snapshots"""
    p = _cf("track.json")
    with JIO.locked(p):
        tr = track_data(strict=True)
        now = c.get("fetched") or time.time()
        for tab, short in (("videos", False), ("shorts", True)):
            for i, v in enumerate(c.get(tab) or []):
                _upd(tr, v, short, now, seeded=True, pos=i)
            if c.get(tab) is not None:
                tr["read_" + tab] = True
        tr["fetched"] = now
        _w(p, tr)


def _ensure_feed(link, cid, own=False):
    """Autopilot reads the niche's winners from My feeds: no section yet -> the member's own channel becomes one (its refresh finds the
    niche through YouTube's recommendations). own=True (Link your channel, 2026-11-22 - the owner's test: two older feeds of another
    niche (aviation) gave a yacht channel an aviation first video): the channel gets a feed of its OWN (seeded by it, named after it)
    also when the PC has feeds already; feeds of another niche then stay for research, never picked first (niche_winners). Returns a
    plain note for the page."""
    try:
        from studio import nichefeed as NFD
        ss = NFD.sections()
        if own and cid and any(s.get("cid") == cid for s in ss):
            return f"Autopilot reads the winners of your {len(ss)} niche feed(s) in My feeds - your channel's own feed first."
        if ss and not own:
            return f"Autopilot reads the winners of your {len(ss)} niche feed(s) in My feeds."
        if len(ss) >= NFD.MAX_SECTIONS:
            return (f"My feeds is full ({len(ss)} feeds): remove one there so your channel gets a feed of its own - Autopilot then picks "
                    "from your channel's own niche first.")
        from studio import aptrack
        if aptrack.gate():                             # adding a feed reads YouTube: never while clips are being downloaded
            return ("Add your channel and 1-4 competitors in My feeds once the clips being downloaded now are done - Autopilot reads "
                    "its ideas there.")
        sec = NFD.add(link) if own else NFD.add(link, name="My channel's niche")   # (own: named after the channel)
        try:
            NFD.refresh_bg([sec["id"]], force=True)
        except Exception:
            pass
        return ("Your channel got its own feed in My feeds, so Autopilot watches your niche first. Add 1-4 competitor channels there "
                "too: more winners = better ideas." if own else
                "Your channel was added to My feeds so Autopilot can watch your niche. Add 1-4 competitor channels there too: "
                "more winners = better ideas.")
    except SystemExit as e:
        return str(e)
    except Exception as e:
        return f"Could not add your channel to My feeds ({str(e)[:120]}) - add a competitor there yourself."


def set_on(on):
    with _state_edit() as st:
        if not st.get("channel"):
            raise SystemExit("set up Autopilot first (your channel, style and voice)")
        if on and mode(st) == "tracker":
            raise SystemExit("The tracker is on alone: to make videos too, open Change settings, pick Full Autopilot, your style and your voice.")
        if on and not voice_ok(st.get("voice")):
            raise SystemExit(NEED_VOICE)
        st["on"] = bool(on)
        st.pop("paused_reason", None)
    if not on and _night().get("prompt") != "process my script requests":   # (C5; the review: a pause lets the video's own script
        with contextlib.suppress(Exception):                                      #  run finish, as night_step does)
            night_stop("Autopilot was turned off")
    return st


def set_tracking(on):
    with _state_edit() as st:
        if not st.get("channel"):
            raise SystemExit("paste your channel link first (Track my channel)")
        st["tracking"] = bool(on)
    return st


# ------------------------------------------------------------------ tracker
def track(force=False, cb=None):
    """ONE flat list of the channel's uploads (shared YouTube lock) -> a view snapshot per upload; exact publish times of new uploads"""
    from studio import nichefinder as NF, aptrack
    st = state(strict=True)                            # (a refused read: its own error, never "set up Autopilot first" on the dot)
    cid = (st.get("channel") or {}).get("cid")
    if not cid:
        raise SystemExit("set up Autopilot first")
    now = time.time()
    if not force and now - max(st.get("last_track") or 0, track_data().get("last_track") or 0) < track_every():
        return track_data()
    aptrack.check()                                    # clips are being sourced / a video downloads: never read YouTube now (TrackPaused)
    rec = _ctx_rec()
    if rec:                                            # the 2nd channel: always on its proxy lane, never the home internet
        from studio import netproxy
        if netproxy._cur() is None:
            return aptrack._read_2nd(rec, lambda: track(force=True, cb=cb))
    NF._check_block()                                  # YouTube blocks this PC: wait (raises YtBlocked with the plain message)
    c = _yt_read(lambda: _light(NF, cid, "videos", cb))
    if not c:
        raise RuntimeError("could not read your channel's uploads (a failed read) - it tries again by itself after the usual gap")
    cs = _yt_read(lambda: _light(NF, cid, "shorts", cb)) if _wants_shorts(st, c) else None   # the Shorts tab: no Shorts there = nothing to read
    tr = track_data(strict=True)                       # (2026-11-17) its whole history: a read that stays refused raises, never wiped
    seen_at = c.get("fetched") or now
    # an upload never seen before is NEW only when its tab was read before and it sits near the top (a tab read for the first time -
    # Shorts on an older setup, a channel that just started Shorts - or one deep in the list = it existed already: age unknown till read)
    def first_read(lst, short):                        # never read, or 5+ unknown uploads on a tab we knew none of (an empty read before)
        if not tr.get("read_" + ("shorts" if short else "videos")):
            return True
        known = any(bool(x.get("short")) == short for x in tr["videos"].values())
        return not known and sum(1 for v in lst if v.get("id") and v["id"] not in tr["videos"]) >= 5
    vl, sl = c.get("videos") or [], (cs or {}).get("shorts") or []
    fv, fs = first_read(vl, False), first_read(sl, True)
    for i, v in enumerate(vl):
        _upd(tr, v, False, seen_at, seeded=fv or i >= 10, pos=i)
    tr["read_videos"] = True
    for i, v in enumerate(sl):
        _upd(tr, v, True, (cs or {}).get("fetched") or seen_at, seeded=fs or i >= 10, pos=i)
    if cs is not None:
        tr["read_shorts"] = True
    asked = 0                                          # exact publish time of the newest uploads (their watch page, cached);
    def newest(r):                                     # a Shorts tab has no dates: its order on the tab says which are new
        return (0 if r.get("ts") else 1, -(r.get("ts") or 0), r.get("tab_pos", 999))
    for rec in sorted(tr["videos"].values(), key=newest):
        if asked >= INFO_PER_TRACK:
            break
        if rec.get("ts_exact") or (rec.get("ts") and now - rec["ts"] > 10 * DAY) or rec.get("tab_pos", 0) > 24 \
                or (not rec.get("ts") and rec.get("info_tried", 0) >= 2):
            continue
        rec["info_tried"] = rec.get("info_tried", 0) + 1
        try:
            info = _yt_read(lambda: NF.video_info(rec["id"], cb=cb)) or {}
        except (NF.YtBlocked, aptrack.TrackPaused):
            raise
        except Exception:
            info = {}
        asked += 1
        if info.get("ts"):
            rec.update(ts=info["ts"], ts_exact=True)
        if info.get("keywords"):
            rec["keywords"] = info["keywords"][:20]
        if info.get("dur"):
            rec["dur"] = info["dur"]
    tr["fetched"] = seen_at
    tr["subs"] = c.get("subs") or tr.get("subs")
    if cs is not None:
        tr["shorts_tab"], tr["shorts_checked"] = not cs.get("missing"), time.time()
    tr["last_track"] = now                              # this channel's own read time / problem (the status dot reads them)
    tr.pop("err", None); tr.pop("err_at", None); tr.pop("block", None)
    _match_posted(tr)
    _w(_cf("track.json"), tr)
    with _state_edit() as st:
        st["last_track"] = now; st.pop("track_error", None)
    aptrack.mark_read()
    return tr


def _yt_read(fn):
    """one read of the views check: under the PC-wide YouTube lock, with the sourcing pause checked again right before it goes out
    (fresh signals: a footage fetch / a download that started during this check stops the rest of it - TrackPaused)"""
    from studio import nichefinder as NF, aptrack
    with NF._lock():
        aptrack.check(fresh=True)
        return fn()


def _light(NF, cid, tab, cb=None):
    """one flat list of a channel tab: the dict, or {"videos": [], "shorts": [], "missing": True} when the channel has no such tab
    (0 public uploads, only private videos) - a channel with nothing public yet is tracked from 0, never an error; None = a failed
    read; a deleted / terminated channel stops with plain words"""
    c = NF.light_channel(cid, tab, fresh=track_every(), cb=cb)
    if c:
        return c
    lf = _j(os.path.join(NF.CACHE, "light", f"{cid}-{tab}.json")) or {}
    if lf.get("missing_tab"):
        return {"videos": [], "shorts": [], "fetched": lf.get("fetched") or time.time(), "missing": True}
    try:
        gone = NF._gone_record(cid)
    except Exception:
        gone = None
    if gone:
        nm = (state().get("channel") or {}).get("name")
        raise SystemExit(f"Your channel{' ' + nm if nm else ''} can no longer be found on YouTube (deleted, renamed or terminated) - "
                         "check the link in Change settings")
    return None


def _wants_shorts(st, c=None):
    """read the Shorts tab too? on a Shorts Autopilot, when the channel has Shorts (one extra list every 6 h), else once a week (a
    channel that starts posting Shorts is noticed)"""
    tr = track_data()
    if st.get("kind") == "shorts" or tr.get("shorts_tab") or any(v.get("short") for v in tr["videos"].values()):
        return True
    return time.time() - (tr.get("shorts_checked") or 0) > 7 * DAY


def _match_posted(tr):
    """a ready Autopilot video the member posted = an upload whose title matches its main title or one of the A/B variants (only the
    videos made for THIS channel)"""
    me = (state().get("channel") or {}).get("cid")
    ready = [r for r in runs() if r.get("stage") == "ready" and not (r.get("posted") or {}).get("vid") and _run_cid(r) == me]
    taken = {v.get("autopilot") for v in tr["videos"].values() if v.get("autopilot")}
    for r in ready:
        kit = r.get("kit") or {}
        cands = [kit.get("title")] + list(kit.get("variants") or [])
        best, bv, used = 0, None, None
        for v in tr["videos"].values():
            if v.get("autopilot") or (v.get("ts") or v.get("first_seen") or 0) < r.get("created", 0) - DAY:
                continue
            for i, t in enumerate(cands):
                s = similar(t, v.get("title"))
                if t and s > best:
                    best, bv, used = s, v, i
        if bv and best >= .6 and r["id"] not in taken:
            bv["autopilot"] = r["id"]
            r["posted"] = {"vid": bv["id"], "title": bv.get("title"), "variant": "main" if used == 0 else f"A/B {used}", "at": time.time(),
                           "by": "title match"}
            _log(r, f"posted on YouTube as \"{bv.get('title')}\"")
            run_put(r)


def posted(rid, link):
    from studio import nichefinder as NF
    r = run_get(rid)
    if not r:
        raise SystemExit(f"no run {rid}")
    vid = NF._vid(link) or (link if re.fullmatch(r"[\w-]{11}", link or "") else None)
    if not vid:
        raise SystemExit("paste the YouTube link of the upload")
    rc = _run_cid(r)
    with on_channel(rc if rc and _rec_of(rc)[0] else None):     # the tracker file of the channel this video was made for
        p = _cf("track.json")
        with JIO.locked(p):                            # (read strictly under its lock: never an empty history written back)
            tr = track_data(strict=True)
            rec = tr["videos"].setdefault(vid, {"id": vid, "first_seen": time.time(), "snaps": [], "title": (r.get("kit") or {}).get("title")})
            rec["autopilot"] = rid
            r["posted"] = {"vid": vid, "title": rec.get("title"), "at": time.time(), "by": "member"}
            _w(p, tr)
        run_put(r)
    return r


def views_at(snaps, t, tol):
    """views at time t from the snapshots: interpolated between the two around it (when they are close enough), else the nearest
    one within tol s -> (views, exact?) or (None, False)"""
    if not snaps:
        return None, False
    snaps = sorted(snaps)
    before = [s for s in snaps if s[0] <= t]
    after = [s for s in snaps if s[0] >= t]
    if before and after:
        a, b = before[-1], after[0]
        if b[0] == a[0]:
            return a[1], True
        if b[0] - a[0] <= 2 * tol:
            return round(a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0])), abs(b[0] - a[0]) <= tol
    near = min(snaps, key=lambda s: abs(s[0] - t))
    return (near[1], False) if abs(near[0] - t) <= tol else (None, False)


def report(tr=None, now=None):
    """every tracked upload with its numbers + the channel medians: [{id, title, ts, age_d, dur, views, v24, v7, x, x24, verdict, autopilot}]"""
    tr = tr or track_data()
    now = now or tr.get("fetched") or time.time()
    rows = []
    for v in tr["videos"].values():
        if not v.get("snaps"):
            continue
        pub = v.get("ts") or (None if v.get("seeded") else v.get("first_seen"))   # a Short read at setup has no date until its page
        cur = sorted(v["snaps"])[-1][1]
        v24, e24 = views_at(v["snaps"], pub + DAY, 12 * 3600) if pub and now - pub >= DAY else (None, False)
        v7, e7 = views_at(v["snaps"], pub + 7 * DAY, 2 * DAY) if pub and now - pub >= 7 * DAY else (None, False)
        rows.append({"id": v["id"], "title": v.get("title"), "ts": pub, "ts_exact": bool(v.get("ts_exact")), "age_d": round((now - pub) / DAY, 1) if pub else None,
                     "settled": bool(pub and now - pub >= 4 * DAY) or (not pub and bool(v.get("seeded"))),
                     "dur": v.get("dur"), "views": cur, "v24": v24, "v24_about": v24 is not None and not e24, "v7": v7, "v7_about": v7 is not None and not e7,
                     "autopilot": v.get("autopilot"), "short": _is_short(v),
                     "spark": [s[1] for s in sorted(v["snaps"])][-24:], "pts": _pts(v)})
    meds = {}                                          # Shorts are only compared with Shorts, long-form only with long-form
    for k in (False, True):
        rk = [r for r in rows if r["short"] == k]
        meds[k] = (_med([r["views"] for r in rk if r["settled"]]) or _med([r["views"] for r in rk]),
                   _med([r["v24"] for r in rk if r["v24"] is not None]), sum(1 for r in rk if r["v24"] is not None))
    med, med24, n24 = meds[False]
    cvs = {False: curve(tr, False), True: curve(tr, True)}
    for r in rows:
        m_, m24, k24 = meds[r["short"]]
        nm = _normal_at(cvs[r["short"]], (r["age_d"] or 0) * 24) if r.get("age_d") is not None else None
        r["vs_normal"] = round(r["views"] / nm, 2) if nm else None          # views now / the channel's normal at this age
        r["x"] = round(r["views"] / m_, 2) if m_ and r["settled"] else None
        r["x24"] = round(r["v24"] / m24, 2) if m24 and r["v24"] is not None and k24 >= 3 else None
        p = perf(r)
        r["perf"] = p
        r["verdict"] = ("too early" if p is None else "outlier" if p >= OUTLIER_X else "worked" if p >= WIN_X else "flopped" if p < FLOP_X else "normal")
    rows.sort(key=lambda r: -(r["ts"] or 0))
    return {"rows": rows, "median": med, "median24": med24, "fetched": tr.get("fetched"), "subs": tr.get("subs"),
            "median_short": meds[True][0], "median24_short": meds[True][1], "curve": cvs[False], "curve_short": cvs[True]}


CURVE_H = [1, 3, 6, 12, 24, 48, 72, 120, 168, 336, 720, 1440, 2160]   # ages (hours) of the channel's normal curve


def _pub(v):
    """the publish time: read, or the first time Autopilot saw it - never that for an upload that existed before (seeded, no date yet)"""
    return v.get("ts") or (None if v.get("seeded") else v.get("first_seen"))


def _pts(v, n=40):
    """the upload's own views over time: [[age in hours, views], ...] (at most n points, the first and the last kept)"""
    pub = _pub(v)
    if not pub:
        return []
    ps = [[round(max(0.0, (t - pub) / 3600), 1), int(x)] for t, x in sorted(v.get("snaps") or []) if t >= pub - 3600]
    if len(ps) > n:
        step = (len(ps) - 1) / (n - 1)
        ps = [ps[round(i * step)] for i in range(n)]
    return ps


def curve(tr=None, short=False):
    """the channel's NORMAL curve: at each age in CURVE_H the median views of its uploads at that age (+ the middle half lo / hi when
    4+ uploads were measured there), from the view snapshots - read only where an upload had a snapshot close to that age (the first
    3 days only from uploads with an exact publish time). [{h, med, lo, hi, n}], ages with < 2 uploads left out; cumulative views
    never go down, so each median is at least the one before it."""
    tr = tr or track_data()
    out, floor = [], 0
    vids = [v for v in tr["videos"].values() if v.get("snaps") and _pub(v) and _is_short(v) == bool(short)]
    for h in CURVE_H:
        vals = []
        for v in vids:
            if h <= 72 and not v.get("ts_exact"):
                continue
            x, _ = views_at(v["snaps"], _pub(v) + h * 3600, max(1800, h * 3600 * .25))
            if x is not None:
                vals.append(x)
        if len(vals) < 2:
            continue
        vals.sort()
        q = lambda f: vals[min(len(vals) - 1, int(round(f * (len(vals) - 1))))]
        med = max(floor, statistics.median(vals)); floor = med
        out.append({"h": h, "med": round(med), "lo": q(.25) if len(vals) >= 4 else None, "hi": q(.75) if len(vals) >= 4 else None, "n": len(vals)})
    return out


def _normal_at(cv, h):
    """the normal curve's views at age h hours (log-age interpolation between its points; None outside them)"""
    if not cv or h is None:
        return None
    for a, b in zip(cv, cv[1:]):
        if a["h"] <= h <= b["h"]:
            f = (math.log(h) - math.log(a["h"])) / (math.log(b["h"]) - math.log(a["h"])) if h > 0 else 0
            return a["med"] + (b["med"] - a["med"]) * f
    return cv[0]["med"] if abs(h - cv[0]["h"]) <= cv[0]["h"] * .25 else cv[-1]["med"] if abs(h - cv[-1]["h"]) <= cv[-1]["h"] * .25 else None


def _is_short(v):
    """a Short: read from the channel's Shorts tab when known, else by its length (YouTube Shorts run up to 3 min)"""
    if v.get("short") is not None:
        return bool(v["short"])
    return bool(v.get("dur") and v["dur"] <= 60)


def perf(r):
    """the number a verdict uses: x at 7 d+ (settled), else x at 24 h, else x now once 4 days old (an upload older than Autopilot's
    first look, with no date read yet, counts as settled)"""
    if r.get("x") is not None and ((r.get("age_d") or 0) >= 7 or r.get("age_d") is None):
        return r["x"]
    if r.get("x24") is not None:
        return r["x24"]
    return r.get("x")


# ------------------------------------------------------------------ niche winners (My feeds)
GENERIC = set("""new most world can't cant could would will just every ever biggest largest giant huge million billion dollar dollars
thousand year years day days time first last best worst top built build building builds make made man men people industry insane
entire forever really here inside full world's america china japan everything nobody someone what's thing has now next done
know get got going way""".split())
OFF_NICHE_FEED = .3                   # a feed with under 30 % on-topic items tracks another niche: skipped whole, never cleaned
TOPIC_MIN_WINNERS = 5                # fewer on-topic winners than this: the filter would starve the ideas - keep them all
TOPIC_MIN = 4                         # fewer own uploads than this: too little to know the channel's subjects - no filter
FIT_VOCAB_MIN = 3                     # Link your channel: fewer own niche words than this = too little to judge other feeds' winners one
                                      # by one (a new channel, titles words() cannot read): its own feed's winners come first instead
NFIT_RANK = {"own": 0, "fit": 0, "unknown": 1, "later": 2, "other": 3}   # niche_winners' "nfit" (Link-linked channels only), in
                                      # this order; "later" / "other" are listed, never picked or made (nfit_ok); a Link-linked
                                      # channel's videos come from tier 0 only - "unknown" is listed after it, never made (_choose)
FIT_GENERIC = set("like likes liked tour toured long longer longest change changed ultimate range".split())   # (the owner's real
#                                     data: generic words that became "distinctive" niche words - Link's judging only, never topic_words)
OWN_WAIT_S = 3 * 3600                 # a linked channel's own feed never read: the other feeds' winners wait this long at most, then they
                                      # are judged by the channel's uploads (the re-review: "later" waited forever after a failed read)
OWN_READ_S = 30 * 60                  # a read of it that started longer ago than this died: no more "being read now" (the final review
                                      # 2026-11-23; a backstop - a failed NFD.refresh now leaves its words, never its "reading" entry)


def nfit_ok(w):
    """a winner that may be the next video / be made (Link your channel's niche fit: never another niche's, never one waiting for the
    channel's own feed to be read); no "nfit" (every other member) = always"""
    return (w or {}).get("nfit") not in ("other", "later")


def _stem(w):
    w = w.replace("’", "'")
    w = w[:-2] if w.endswith("'s") else w
    return w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w


def topic_words():
    """the channel's own subjects {stemmed word: weight}: content words in 2+ of its upload titles (weight = how many; 3+ = a core
    subject) + the member's own notes (core) - never format / hype words. Empty = not enough uploads yet (everything is on topic)"""
    vids = [v for v in (track_data().get("videos") or {}).values() if v.get("title")]
    if len(vids) < TOPIC_MIN:
        return {}
    c = Counter()
    for v in vids:
        c.update({_stem(w) for w in words(v["title"])})
    tw = {w: k for w, k in c.items() if k >= 2 and w not in GENERIC and w not in FORMAT_WORDS and len(w) > 2}
    try:
        mine = _notes_md().split("## Your notes", 1)[1]
        for line in mine.splitlines():
            if line.strip() and not line.strip().startswith("("):          # the placeholder line is not the member's words
                tw.update({_stem(w): 9 for w in words(line) if w not in GENERIC and w not in FORMAT_WORDS})
    except (OSError, IndexError):
        pass
    return tw


def on_topic(title, tw):
    """on the channel's subjects: one CORE word (3+ of its titles, or the member's notes) or two topic words; a word counts inside a
    longer one ("skyscraper" = sky)"""
    if not tw:
        return True
    hit = {}
    for w in {_stem(x) for x in words(title)}:
        for t, k in tw.items():
            if w == t or (len(t) >= 4 and t in w):
                hit[t] = k
    return any(k >= 3 for k in hit.values()) or len(hit) >= 2


def touches_topic(title, tw):
    """any word in common with the channel's subjects at all"""
    return not tw or any(w == t or (len(t) >= 4 and t in w) for w in {_stem(x) for x in words(title)} for t in tw)


def _other_topics():
    """the subjects of the member's OTHER tracked channel (feed cleaning never hides what fits one of their channels)"""
    me = (state().get("channel") or {}).get("cid")
    out = []
    for c in channels():
        if c["cid"] != me:
            with on_channel(c["cid"]):
                out.append(topic_words())
    return out


# ------------------------------------------------------------------ faceless check: a creator's OWN LIFE is no faceless idea
# FACECAM WINNERS (Rona 2026-11-10): "facecam channels are cooking ... if it works for them we can rematch in faceless style" - a
# facecam creator's commentary / news / breakdown video is proof its SUBJECT works: it is an idea (remade faceless: narration +
# footage, never their face, words or opinions as facts) and a yardstick. Only a PERSONAL video ("I bought my dream house", "my
# wife and kids") is a "host" - dropped. Before, every host-voiced transcript was "host" (measured 2026-11-10 on this PC): TGG's
# datamine video (I 2.33 / we 2.07 per 100 words), Hollow's PS5 Pro video (2.28 / 0.95), even GrandGecko's FACELESS 2M-view guide
# (1.4 / 0.22: "I'll get to that later") - all dropped.
FACELESS_J = os.path.join(D, "faceless.json")
FACELESS_V = 2                        # faceless.json "v": measured under the 2026-11-10 rule (an older "host" entry is re-kinded once)
ON_CAMERA = ("host", "facecam")       # a creator on camera: never a thumbnail yardstick (a face is no model for a faceless thumbnail)
FP_I = re.compile(r"\b(i|i'm|i've|i'll|i'd|me|my|mine|myself)\b")
FP_WE = re.compile(r"\b(we|we're|we've|we'll|our|us|ourselves)\b")
HOST_TITLE = re.compile(r"^\s*(i|i'm|i've|we|we're|we've|my|our)\b|\b(i bought|we bought|i tried|i spent|i built|we built|my new|vlog)\b", re.I)
# PERSONAL wording (a creator's own life), measured 2026-11-10 on this PC - the 41 cached Script Reaper transcripts + 29 talking-head
# Shorts in research/headcast: "my / our <life noun>" 0-0.65 per 1,000 words on every commentary, news, tutorial and narrated video
# (TGG 0, Hollow 0, GrandGecko 0.14 "my whole family", a football doc quoting Ferguson's "my job / my family" 0.65), personal stories
# 5.3-12 (Diary of a CEO "my mom", a Chris Williamson Short "my brother"); ONE stray "my home" in a 293-word credit-card tier Short
# = 3.4 -> 2 hits at least. "in my life" / "my whole life" are idioms (2 of the 6 noun hits there: quotes). "our friends at <sponsor>"
# is a sponsor read, not a friend. The verbs: 0-0.36 per 1,000 everywhere - never got / made / went / took ("we got a new trailer",
# "I made a short about this" are news / channel words).
PERSONAL_NOUN = re.compile(
    r"\b(?:my|our) (?:own |new |old |first |dream |little |whole |two |three |beautiful |lovely |cheap |tiny |big |younger |older "
    r"|eldest |youngest |best |current |entire )?(?:wife|husband|girlfriend|boyfriend|fianc[eé]e?|son|daughter|kids?|child|children"
    r"|bab(?:y|ies)|family|mom|mum|mommy|mummy|mother|dad|daddy|father|brother|sister|grandma|grandpa|grandmother|grandfather|parents"
    r"|in-laws|wedding|house|home|apartment|flat|room|bedroom|kitchen|garden|backyard|yard|car|garage|dog|cat|puppy|kitten|pets?|life"
    r"|job|boss|friends(?! (?:over )?at\b)|neighbou?rs?|landlord|rent|mortgage|salary|savings)\b")
PERSONAL_IDIOM = re.compile(r"\b(?:in|of|for) (?:my|our) (?:whole |entire )?life\b|\b(?:my|our) (?:whole|entire) life\b")
PERSONAL_VERB = re.compile(r"\b(?:i|we)(?:'ve| have)?(?: just| finally| actually| recently)? (?:bought|moved|quit|visited|renovated"
                           r"|rented|sold|travell?ed|stayed|cooked|flew|drove|spent|tried)\b")
PERSONAL_NOUNS, PERSONAL_VERBS, PERSONAL_MIN = 1.5, 3.0, 2      # per 1,000 words, and at least 2 hits = a creator's own life
SCRIPT_CHECKS_PER_TICK = 3            # transcripts read per tick (one light YouTube read each, cached forever)
IDEA_POOL, IDEA_TOP = 60, 12          # the next ideas a making step chooses from / the best of them (their scripts are read first)
FACECAM_WHY = "a facecam creator's video: its subject remade faceless (narration + footage, no host)"


def script_kind(text):
    """a transcript -> (kind, stats). "host" = a creator's OWN LIFE on camera ("this is MY house, which I bought", "my wife and kids"):
    never an idea | "facecam" = a creator on camera with commentary / news / a breakdown ("hey guys", "I think", "we got a new
    trailer"): an idea, its subject remade faceless | "faceless" = narrated ("in 2013 a steel bridge was opened") | "unclear".
    Host-voiced = I / me / my >= 1 per 100 words or I + we >= 2 (owner test 2026-10-24: a host 1.7 + 3.4, faceless narration 0.2-0.5
    + 0.03-0.15); personal = PERSONAL_NOUN >= PERSONAL_NOUNS or PERSONAL_VERB >= PERSONAL_VERBS per 1,000 words (2+ hits each): a
    host-voiced or in-between transcript with it is "host" - a narrated one stays faceless whatever it quotes ("my family didn't want
    to go", a manager's interview in a football doc). stats: {"i", "we" (per 100 words), "words", "personal" (life nouns per 1,000),
    "pverbs" (life verbs per 1,000)}"""
    t = (text or "").lower().replace("’", "'")
    n = len(t.split())
    if n < 150:
        return "unclear", {}
    i_, we = 100 * len(FP_I.findall(t)) / n, 100 * len(FP_WE.findall(t)) / n
    pn, pv = len(PERSONAL_NOUN.findall(PERSONAL_IDIOM.sub(" ", t))), len(PERSONAL_VERB.findall(t))
    personal = (pn >= PERSONAL_MIN and 1000 * pn / n >= PERSONAL_NOUNS) or (pv >= PERSONAL_MIN and 1000 * pv / n >= PERSONAL_VERBS)
    hosted = i_ >= 1.0 or i_ + we >= 2.0
    narrated = not hosted and i_ < .7 and we < .8
    kind = "faceless" if narrated else "host" if personal else "facecam" if hosted else "unclear"
    return kind, {"i": round(i_, 2), "we": round(we, 2), "words": n, "personal": round(1000 * pn / n, 2),
                  "pverbs": round(1000 * pv / n, 2)}


_FD_LOCK = threading.Lock()
_FD_SIG = {}                          # faceless.json path -> (mtime, size) after this process's last re-kind pass: none while unchanged


def faceless_data():
    """faceless.json {video id: {kind, cid, title, at, i, we, words, personal, pverbs, v}}; an older "host" entry is re-kinded first"""
    fd = _j(FACELESS_J, {}) or {}
    if any(isinstance(v, dict) and v.get("kind") == "host" and (v.get("v") or 0) < FACELESS_V for v in fd.values()):
        try:
            fd = _rekind_hosts(fd)
        except Exception:                              # never a reason for a feed, an idea list or the page to fail: the old verdicts
            pass
    return fd


def _rekind_hosts(fd):
    """once per entry ("v"): a "host" verdict from before 2026-11-10 (then every host-voiced transcript was one) is measured again on
    its CACHED transcript (script_lab/sources/<id>/transcript.txt - no YouTube): a personal one stays "host", commentary / news / a
    breakdown becomes "facecam". No cached transcript: the old verdict stays, unmarked - it never makes its channel a host, and it is
    re-kinded once the transcript is on this PC (tried again when faceless.json changes or the studio restarts)"""
    try:
        s = os.stat(FACELESS_J); sig = (s.st_mtime_ns, s.st_size)
    except OSError:
        sig = None
    if sig is not None and _FD_SIG.get(FACELESS_J) == sig:      # this process found nothing more to re-kind in this very file
        return fd
    from studio import scripter as SC
    with _FD_LOCK, JIO.locked(FACELESS_J):             # one at a time (the studio's loop + the page + the console); read again under it,
        fd, n = _j(FACELESS_J, {}, strict=True) or {}, 0   # strictly (a refused read: faceless_data keeps the verdicts it read)
        for k, e in list(fd.items()):
            if not (isinstance(e, dict) and e.get("kind") == "host" and (e.get("v") or 0) < FACELESS_V):
                continue
            try:
                kind, m = script_kind(open(SC.D("sources", k, "transcript.txt"), encoding="utf-8").read())
            except (OSError, ValueError):
                continue
            if kind == "unclear":                      # an empty / cut cache says nothing new: the old verdict stays
                continue
            fd[k] = {**e, "kind": kind, **m, "v": FACELESS_V, **({"was": "host"} if kind != "host" else {})}
            n += 1
        if n:
            _w(FACELESS_J, fd)
        try:
            s = os.stat(FACELESS_J); _FD_SIG[FACELESS_J] = (s.st_mtime_ns, s.st_size)
        except OSError:
            pass
    return fd


def video_kind(it, fd=None):
    """"host" (a creator's own life: dropped) | "facecam" (a creator on camera with commentary / news / a breakdown: an idea, remade
    faceless) | "faceless" | "unclear" | None (not checked yet) for a feed item: its transcript's verdict, else a first-person title
    ("I bought...") = host, else a channel with 2+ PERSONAL host videos (measured under this rule: "v") = host - facecam videos never
    make a channel a host"""
    fd = fd if fd is not None else faceless_data()
    v = fd.get(it.get("id")) or {}
    if v.get("kind") in ("host", "facecam", "faceless"):
        return v["kind"]
    if HOST_TITLE.search(it.get("title") or ""):
        return "host"
    if it.get("cid") and sum(1 for x in fd.values() if isinstance(x, dict) and x.get("cid") == it["cid"] and x.get("kind") == "host"
                             and (x.get("v") or 0) >= FACELESS_V) >= 2:
        return "host"
    return v.get("kind")


def check_scripts(items, limit=SCRIPT_CHECKS_PER_TICK):
    """read the transcripts of the next idea candidates not checked yet (Script Reaper's fetch: cached in script_lab/sources, so the
    script it writes later reads the same file) -> faceless.json. Max `limit` reads; stops at the first YouTube error"""
    from studio import scripter as SC
    fd, n, new = faceless_data(), 0, {}
    for it in items:
        if n >= limit:
            break
        old = fd.get(it.get("id"))                     # a read that failed (a block, no captions) is tried again after 6 h, never in a loop
        if (old and not (old.get("kind") == "unclear" and old.get("error") and time.time() - (old.get("at") or 0) > SCRIPT_RECHECK)) \
                or HOST_TITLE.search(it.get("title") or ""):
            continue
        n += 1
        try:
            d = SC.fetch(f"https://youtu.be/{it['id']}", with_channel=False)
            kind, m = script_kind(open(os.path.join(d, "transcript.txt"), encoding="utf-8").read())
        except BaseException as e:                         # a block / no captions: unclear, never retried in a loop
            kind, m = "unclear", {"error": str(e)[:120]}
            new[it["id"]] = {"kind": kind, "cid": it.get("cid"), "at": time.time(), **m}
            break
        new[it["id"]] = {"kind": kind, "cid": it.get("cid"), "title": (it.get("title") or "")[:90], "at": time.time(), **m,
                         "v": FACELESS_V}          # with the personal stats (host = a creator's own life, facecam = the rest)
    with _FD_LOCK, JIO.locked(FACELESS_J):             # (2026-11-17) the new verdicts go into faceless.json as it is NOW, read strictly:
        cur = _j(FACELESS_J, {}, strict=True)          # a read that failed at the start never wipes every verdict measured before
        cur = cur if isinstance(cur, dict) else {}
        cur.update(new)
        _w(FACELESS_J, cur)
    return n


def _hide_off_topic(NFD, sid, it):
    try:
        NFD.hide(sid, it["id"])
    except Exception:
        pass


def _link_fit(cid):
    """the niche-fit rules of niche_winners / ideas (2026-11-22) are for a channel linked through Link your channel only: Link off, or
    a channel never linked there, ranks exactly as before (the release review: never a new ranking rule for those members)"""
    if not cid:
        return False
    try:
        from studio import aplink as LK, flags as FL
        d = LK.data()
        return bool(FL.link() and d.get("linked") and d.get("cid") == cid)
    except Exception:                                  # noqa: BLE001 - (no Link data / module: the rules stay off)
        return False


def _fit_stems(title):
    return {s for s in (_stem(w) for w in words(title) if w not in FIT_GENERIC)
            if len(s) > 2 and s not in GENERIC and s not in FORMAT_WORDS and s not in FIT_GENERIC}


def _niche_vocab(own_titles, other_titles):
    """the words to judge each winner by (2026-11-22, the owner's real data: a mixed feed shared 8 niche words with a yacht channel's
    own feed while its Learjet videos drew 47k views / hour) -> ({the channel's OWN niche word: 2 = distinctive (2x as common in its
    own titles) / 1 = shared}, {the OTHER feeds' own words}). Own = stems
    in 2+ of the channel's own titles - its read own feed + its uploads that did NOT flop (a flop's subject never counts) - at least as
    common there as in the other feeds' titles ("crash" next to an aviation feed is not a yacht word). Theirs = stems in 3+ of the
    other feeds' titles, 3x as common there as in the own titles (one shared word never ranks a plane crash with the channel)."""
    oc, xc = Counter(), Counter()
    for t in own_titles:
        oc.update(_fit_stems(t))
    for t in other_titles:
        xc.update(_fit_stems(t))
    n_o, n_x = max(1, len(own_titles)), max(1, len(other_titles))
    own = {s: 2 if k / n_o >= 2 * xc[s] / n_x else 1 for s, k in oc.items() if k >= 2 and k / n_o >= xc[s] / n_x}
    return own, {s for s, k in xc.items() if k >= 3 and k / n_x >= 3 * oc[s] / n_o and s not in own}


def _item_fit(title, own, theirs, near=None, thin=False):
    """"fit" = one distinctive niche word of the channel or two of its niche words, and more of them than of the other feeds' words
    ("storm", as common beside a plane crash feed, never lifts "The Storm That Brought Down Flight 447"): ranked with its own feed's
    winners. "other" = no word of the channel's niche words nor of its best uploads' subjects (near - the re-review 2026-11-22: all 12
    Learjet videos beside the owner's yacht channel): another niche's video - listed, never picked or made. Else "unknown" - kept,
    ranked after them (thin: too few own niche words to call anything "fit"). near=None: "fit" / "unknown" only (as before)"""
    st = _fit_stems(title)
    if near is not None and not (st & near):
        return "other"
    if thin:
        return "unknown"
    hit = [s for s in st if s in own]
    return "fit" if sum(own[s] for s in hit) >= 2 and len(hit) > len(st & theirs) else "unknown"


def _own_feed_state(NFD, s):
    """Link your channel: the linked channel's own feed in My feeds -> "missing" (none yet: the clips being downloaded, My feeds full,
    or not added yet), "reading" (its refresh runs now), "unread" (never read, added under OWN_WAIT_S ago, no failed read), "failed"
    (never read: its read failed, or it waited OWN_WAIT_S), "read" (the re-review 2026-11-22: "later" waited forever after any read)"""
    if s is None:
        return "missing"
    r = NFD._RUN.get(s["id"]) or {}
    if "pct" in r and not r.get("error") and time.time() - float(r.get("started") or time.time()) < OWN_READ_S:
        return "reading"                               # (a dead read's entry: never "reading" for good - OWN_READ_S)
    if s.get("refreshed"):
        return "read"
    if r.get("error") or time.time() - float(s.get("created") or 0) >= OWN_WAIT_S:
        return "failed"
    return "unread"


class _LinkJudge:
    """Link your channel's niche fit for ONE niche_winners pass (that channel only - _link_fit): call(title, own_feed) -> nfit.
    .state = its own feed (_own_feed_state); .wait = the other feeds' winners wait ("later") - only while the own feed was never read
    or is being read (or is missing), or when there is nothing to judge the niche by; else each winner is judged by itself against
    the channel's niche words - its read own feed + its uploads that did not flop (a read that found nothing: the uploads alone) - and
    its best uploads' subjects (near: "other" shares none of them); .feed_wait = the first of those: its own feed's read is still to
    come (_catalog's built-in Shorts format waits for that only); .thin = too few niche words to call anything "fit"; .items = its
    own feed holds usable winners; .name = that feed's name (link_reason's words)"""

    def __init__(self, NFD, mine, feeds, short, rep):
        own_items = [it for s, its in feeds if s is mine for it in its]
        self.name, self.state, self.items = (mine or {}).get("name") or "", _own_feed_state(NFD, mine), bool(own_items)
        full = mine is None and len(feeds) >= NFD.MAX_SECTIONS   # (My feeds full: its own feed cannot come - the uploads judge)
        self.wait = not own_items and self.state in ("missing", "reading", "unread") and not full
        self.feed_wait = self.wait                     # (its own feed's read is still to come - never "nothing to judge by" below:
        #                                                a young Shorts channel's long-form own feed holds no Short; 2026-11-23 review)
        self.vocab, self.theirs, self.near = {}, set(), set()
        if not self.wait:
            try:
                rep = rep if rep is not None else report()
                ups = [r["title"] for r in rep.get("rows") or [] if r.get("title") and r.get("verdict") != "flopped"]
            except Exception:                          # noqa: BLE001 - (no report: the read own feed alone)
                rep, ups = {}, []
            self.vocab, self.theirs = _niche_vocab([it["title"] for it in own_items if it.get("title")] + ups,
                                                   [it["title"] for s, its in feeds if s is not mine for it in its if it.get("title")])
            self.near = set(self.vocab) | set(_best_words(rep, short))
            self.wait = not self.near                  # (an empty read and no uploads to read the niche from: every other winner waits)
        self.thin, self.rep = len(self.vocab) < FIT_VOCAB_MIN, rep

    def __call__(self, title, own_feed):
        if own_feed:
            return "own"
        return "later" if self.wait else _item_fit(title, self.vocab, self.theirs, self.near, self.thin)

    def tag(self, it, own_feed):
        f = self(it.get("title"), own_feed)
        return dict(it, nfit=f, **({"nfit_thin": True} if f == "unknown" and self.thin else {}))


def _short_fit(lj, w, mine):
    """Link your channel: a competitor's Short (shorts_winners.json - it never passes the feeds' topic filter) judged by the channel's
    LONG-form niche words (lj; a feed's few Shorts say little), and one that fits stays "unknown" - listed, never made - unless its
    channel is one of the own feed's niche channels (the 03:10 review: "What if the ocean..." as a yacht channel's first Short)"""
    t = lj.tag(w, False)
    if t["nfit"] == "fit" and w.get("cid") not in set((mine or {}).get("channels") or []):
        t = dict(t, nfit="unknown", nfit_cap=True)
    return t


_LINK_LAST = {}              # (cid, short) -> the last niche_winners pass's _LinkJudge (link_reason says from it why nothing is made)


def niche_winners(exclude_cid=None, n=60, short=False, hide=True, rep=None):
    """the winners My feeds found in the member's niches: x >= 2 the feed's median VPH first, then the best by views / hour.
    short=True: the niche's SHORTS winners instead (feed items that are Shorts + the competitors' Shorts outliers, shorts_winners.json)
    - Shorts are only ever compared with Shorts, long-form with long-form. hide=False: a read only (studio.thumbnail winners) - the
    drifted-off items are skipped, never hidden from the feed. rep = the channel's report() when the caller has it (one read a poll).
    Link your channel (that channel only): every winner gets its "nfit" (_LinkJudge) and the order puts the channel's niche first"""
    try:
        from studio import nichefeed as NFD
        secs = NFD.sections()
    except Exception:
        secs = []
    pool = {}
    own = own_cids() | {exclude_cid} - {None}             # every channel of the member's own (2 tracked channels: neither is a winner)
    tw = topic_words()
    link = _link_fit(exclude_cid)                      # (Link your channel's niche-fit rules: that channel only - 2026-11-22)
    mine = next((s for s in secs if s.get("cid") == exclude_cid), None) if link else None   # its OWN feed (_ensure_feed own=True)
    raw = [(s, NFD.feed(s["id"]).get("items") or []) for s in secs]
    use = lambda it, sh: not (it.get("cid") and it["cid"] in own or it.get("prox") == "far" or bool(it.get("short")) != bool(sh))  # noqa: E731
    feeds = [(s, [it for it in its if use(it, short)]) for s, its in raw]
    judge = _LinkJudge(NFD, mine, feeds, short, rep) if link else None   # (Link off / not linked: no "nfit" - the old ranking)
    if link:
        _LINK_LAST[(exclude_cid, bool(short))] = judge
    if short:
        sw = [w for w in (_j(SHORTS_WIN, {}) or {}).get("items") or [] if w.get("cid") not in own]
        lj = _LinkJudge(NFD, mine, [(s, [it for it in its if use(it, False)]) for s, its in raw], False,
                        judge.rep if judge.rep is not None else rep) if judge and sw else None   # (Link: the LONG-form niche words)
        for w in sw:
            pool[w["id"]] = _short_fit(lj, w, mine) if lj else dict(w)   # (competitors' Shorts judged too - _short_fit)
    cand, off, other = [], [], []                          # (section, item) on the channel's subjects / drifted off them / other niches' feeds
    for s, items in feeds:
        if judge:
            items = [judge.tag(it, s is mine) for it in items]
        on = [it for it in items if on_topic(it.get("title"), tw)]
        if s is not mine and tw and items and len(on) < OFF_NICHE_FEED * len(items):   # (its own feed IS the channel's niche)
            other += [(s, it) for it in items]         # a feed of ANOTHER niche (kept for research): not this channel's
            continue                                   # yardstick, never touched
        cand += [(s, it) for it in on]
        off += [(s, it) for it in items if it not in on]
    if tw and len({it["id"] for _, it in cand}) < TOPIC_MIN_WINNERS:
        cand, off = cand + off + other, []                 # too few winners share the channel's subjects (a new channel / a pivot): no filter
    otw = _other_topics() if off and hide else []         # a 2nd tracked channel's subjects: never hide what fits IT
    for s, it in (off if hide else []):                    # YouTube's "up next" drifted off the channel's subjects (buses next to castles): never an
        if not touches_topic(it.get("title"), tw) and not any(touches_topic(it.get("title"), t) for t in otw):   # idea or a yardstick;
            _hide_off_topic(NFD, s["id"], it)              # NOTHING in common = hidden from the feed too (one weak shared word, like "ship": only skipped)
    fdh = faceless_data()
    for s, it in cand:
        if video_kind(it, fdh) == "host":               # a creator's own life: never a faceless channel's yardstick or idea (a facecam
            continue                                   # commentary / news video IS one - Rona 2026-11-10: its subject works)
        k = it["id"]
        if k not in pool or ((NFIT_RANK.get(it.get("nfit"), 0), -(it.get("score") or 0))
                             < (NFIT_RANK.get(pool[k].get("nfit"), 0), -(pool[k].get("score") or 0))):
            pool[k] = dict(it, section=s.get("name"))
    out = sorted(pool.values(), key=lambda x: (NFIT_RANK.get(x.get("nfit"), 0), -(1 if (x.get("xn") or 0) >= OUTLIER_X else 0),
                                                -(x.get("vph") or 0), -(x.get("xn") or 0)))   # (no "nfit" = exactly the old order)
    return out[:n]


def refresh_shorts_winners(st=None, force=False, max_channels=3):
    """the niche's Shorts outliers: the Shorts tab of up to 3 competitor channels from My feeds (scripter.channel_short_outliers:
    one flat list + their lengths, YouTube lock, cached 3 days) -> shorts_winners.json, at most once a day. Never the member's own
    channel. -> the number of winners"""
    st = st or state()
    old = _j(SHORTS_WIN, {}) or {}
    if not force and time.time() - (old.get("at") or 0) < DAY:
        return len(old.get("items") or [])
    own = own_cids() | {(st.get("channel") or {}).get("cid")}
    try:
        from studio import nichefeed as NFD
        secs = NFD.sections()
    except Exception:
        secs = []
    cids = []
    for sec in secs:
        for cid in [sec.get("cid")] + list(sec.get("channels") or []):
            if cid and cid not in own and cid not in cids:
                cids.append(cid)
    from studio import scripter as SC
    items, read, errs = [], 0, []
    for cid in cids:
        if read >= max_channels:
            break
        try:
            c = SC.channel_short_outliers(f"https://www.youtube.com/channel/{cid}")
        except Exception as e:
            errs.append(str(e)[:120]); continue
        read += 1
        if not c.get("shorts"):
            continue
        for o in c.get("outliers") or []:
            if o.get("id"):
                items.append({"id": o["id"], "title": o.get("title"), "xn": o.get("x"), "secs": o.get("s"), "views": o.get("views"),
                              "cid": cid, "channel": next((x.get("name") for x in secs if x.get("cid") == cid), None) or "a niche channel",
                              "short": True, "fallback": bool(c.get("fallback")), "vph": None})
    _w(SHORTS_WIN, {"at": time.time(), "items": items, "channels": read, "errors": errs[:3]})
    return len(items)


def _winner_stats(ws):
    ws = ws or []
    top = [w for w in ws if (w.get("xn") or 0) >= OUTLIER_X] or ws[:12]
    fams = Counter(f for f in (family(w.get("title")) for w in top) if f)
    return {"n": len(top), "secs": _med([w.get("secs") for w in top]), "title_words": _med([len((w.get("title") or "").split()) for w in top]),
            "numbers": round(sum(1 for w in top if re.search(r"\d", w.get("title") or "")) / max(1, len(top)), 2),
            "questions": round(sum(1 for w in top if "?" in (w.get("title") or "")) / max(1, len(top)), 2),
            "families": fams.most_common(6), "top": top}


# ------------------------------------------------------------------ the member's YouTube Studio export (their own numbers)
STUDIO_KEYS = ("impressions", "ctr", "avd", "pct", "stayed", "views", "watch_h", "subs", "dur", "published")
MIN_IMP = 500                        # impressions before a CTR says anything


def studio_data():
    return _j(_cf("studio.json"), {}) or {}


def _norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def import_studio(data, name=""):
    """the member's Studio export (bytes / text / a path) -> studio.json, merged per video with what was there (newer wins).
    Rows are matched to the tracked uploads by video id (the Content column), else by title. -> a plain summary dict."""
    from studio import studiocsv
    res = studiocsv.parse(data, name)                  # SystemExit with the plain-words reason when it is not a Studio export
    tr = track_data(strict=True)                       # (2026-11-17: read strictly - a refused read is its own error, never "no match")
    by_title = {_norm_title(v.get("title")): k for k, v in tr["videos"].items() if v.get("title")}
    sp = _cf("studio.json")
    with JIO.locked(sp):                               # (the exports merged before, read strictly under its lock: never lost to a
        return _import_studio(res, name, tr, by_title, sp)   # refused read)


def _import_studio(res, name, tr, by_title, sp):
    """import_studio's merge into studio.json (under its lock)"""
    sd = _j(sp, {}, strict=True) or {}
    vids = sd.get("videos") or {}
    now = time.time()
    matched, unmatched, kept = 0, [], 0
    for r in res["rows"]:
        vid = r.get("id")
        if not vid and r.get("title"):
            vid = by_title.get(_norm_title(r["title"]))
            if not vid:
                best = max(((similar(r["title"], v.get("title")), k) for k, v in tr["videos"].items() if v.get("title")), default=(0, None))
                vid = best[1] if best[0] >= .8 else None
        if not vid:
            unmatched.append(r.get("title") or "?")
            continue
        rec = dict(vids.get(vid) or {})
        rec.update({k: r[k] for k in STUDIO_KEYS if r.get(k) is not None})
        rec.update(title=r.get("title") or rec.get("title") or (tr["videos"].get(vid) or {}).get("title"), at=now, period=res.get("period"))
        vids[vid] = rec
        if vid in tr["videos"]:
            matched += 1
        else:
            kept += 1
    if not matched and not kept:
        raise SystemExit("None of the videos in that export could be matched to your channel's uploads (no video ids, and no title "
                         "matched). Export with the Content column (Advanced mode -> Content), or check it is the right channel.")
    sd.update(videos=vids, imported=now, source=name or res["source"], columns=res["columns"], unmatched=len(unmatched), period=res.get("period"))
    _w(sp, sd)
    miss = [k for k in ("impressions", "ctr", "avd", "pct") if k not in res["columns"]]
    return {"matched": matched, "other": kept, "unmatched": len(unmatched), "columns": res["columns"], "missing": miss,
            "period": res.get("period"),
            "note": (f"Read {matched} of your tracked uploads" + (f" (period {res['period']})" if res.get("period") else "")
                     + (f" (+{kept} older ones for your averages)" if kept else "")
                     + (f"; {len(unmatched)} rows had no video id and no matching title" if unmatched else "")
                     + (". Missing columns: " + ", ".join(miss) + " - add them in Advanced mode (the + next to the metrics) and export again"
                        if miss else ". CTR and retention are now in every why-list."))}


def forget_studio():
    p = _cf("studio.json")
    if os.path.exists(p):
        os.remove(p)


# ------------------------------------------------------------------ the full loop (handoff 2026-11-20-autopilot-full-loop)
# read the channel -> pick the next video (with ONE reason in this channel's own numbers) -> make it -> post it. The studio's code never
# opens a browser, never logs in to YouTube: the member's OWN Claude reads YouTube Studio in the member's own signed-in browser (the
# autopilot skill's "Read my Studio numbers": Studio's own export, then `studio --latest` = the same import as a dropped file) and posts
# from the upload queue (the youtube-post skill). Both are the member's switches, off until they turn them on: studio/videopost.py
# answers "read" (Claude may read my Studio numbers) and "auto" (Autopilot's videos that get ready after it went on go on the upload
# queue - videopost.queue(), auto_at).
STUDIO_EVERY = 7 * 86400          # the member let Claude read their Studio numbers: due again a week after the last import
STUDIO_LATEST_H = 2               # `studio --latest`: an export saved in the Downloads folder within the last 2 hours


def latest_export(folder=None, hours=STUDIO_LATEST_H):
    """the newest YouTube Studio export Claude's Export click just saved: a .zip / .csv in the member's Downloads folder (folder = another
    one) changed in the last `hours`, newest first, the first one studiocsv reads as a Studio export -> its path, else SystemExit with
    what to do"""
    from studio import studiocsv
    d = folder or os.path.join(os.path.expanduser("~"), "Downloads")
    for p in latest_files(d, hours):
        try:
            studiocsv.parse(p, os.path.basename(p))
            return p
        except (Exception, SystemExit):                # noqa: BLE001 - another download (not a Studio export, a locked, broken or
            continue                                   # encrypted file): skipped, never the end of the scan
    raise SystemExit(f"No YouTube Studio export saved in {d} in the last {hours} h. In YouTube Studio: Analytics -> Advanced mode -> "
                     "Content -> Export current view -> Comma-separated values (.csv), then run this again.")


def latest_files(folder, hours=STUDIO_LATEST_H):
    """the .zip / .csv files of a folder changed in the last `hours`, newest first - only those small enough to be a Studio export
    (studiocsv.MAX_BYTES, by their size on disk: 2026-11-22 review - a multi-GB footage or pack ZIP in the Downloads folder was read
    whole before the size check); a file the folder listing cannot stat is left out"""
    from studio import studiocsv
    now, cands = time.time(), []
    for p in glob.glob(os.path.join(folder, "*.zip")) + glob.glob(os.path.join(folder, "*.csv")):
        try:
            m, size = os.path.getmtime(p), os.path.getsize(p)
        except OSError:
            continue
        if now - m <= hours * 3600 and size <= studiocsv.MAX_BYTES:
            cands.append((m, p))
    return [p for _, p in sorted(cands, reverse=True)]


def next_pick(st, ids, rep, sd=None, nt=None, fd=None):
    """the video Autopilot makes next - the member's first pick still available ("Make this video"), else the best idea - and ONE
    reason in THIS channel's numbers when it has them: its title family kept viewers longer / got more clicks in the member's YouTube
    Studio numbers (2+ videos each side, 1.15x+), else it got more views here (notes' families, 2+ videos, 1.2x+), else the winner's
    own lift in the niche (2x+). -> {key, subject, picked, claude, queued, angle, family, why: {kind: ret | ctr | views | niche, n,
    family, x, channel} | None} or None (no idea)
    (2026-11-22 review) "the best idea" = the one the making step itself takes, _choose() over the same ideas (never an unchecked or
    "unclear" one while a checked one is there); a queued pick of Claude's own is "claude", never "picked" (= the member's); "queued" =
    the queue's pick - tracker-only makes nothing else (2026-11-23). Nothing checked yet: the idea whose script the step reads next,
    never an "unclear" one (2026-11-23 release blockers: the ids[0] fallback named one, and Autopilot never makes it) - none = None
    (Link your channel: link_reason says why; never another niche's video - _choose reads the channel's own tier only)"""
    if not ids:
        return None
    by = {i["key"]: i for i in ids}
    pick = next((by[k] for k in (st.get("queue") or []) if k in by), None)
    best, unread = (None, []) if pick else _choose(ids[:IDEA_POOL], faceless_data() if fd is None else fd)
    i = pick or best or next((x for x in unread if x.get("kind") != "unclear"), None)
    if not i:
        return None
    f, why = i.get("family"), None
    if f:
        rows = [r for r in (rep or {}).get("rows") or [] if bool(r.get("short")) == bool(i.get("short"))]
        fam = [r for r in rows if family(r.get("title") or "") == f]
        oth = [r for r in rows if r not in fam]
        vids = (sd or {}).get("videos") or {}
        for kind, key in (("ret", "pct"), ("ctr", "ctr")):
            a = [(vids.get(r["id"]) or {}).get(key) for r in fam]
            b = [(vids.get(r["id"]) or {}).get(key) for r in oth]
            a, b = [x for x in a if x is not None], [x for x in b if x is not None]
            if len(a) >= 2 and len(b) >= 2 and (_med(b) or 0) > 0 and _med(a) / _med(b) >= 1.15:
                why = {"kind": kind, "n": len(a), "family": f, "x": round(_med(a) / _med(b), 1)}
                break
        if not why:
            fx = {ff: (x, k) for ff, x, k in (nt or {}).get("families") or []}
            if f in fx and fx[f][1] >= 2 and fx[f][0] >= 1.2:
                why = {"kind": "views", "n": fx[f][1], "family": f, "x": round(fx[f][0], 1)}
    if not why and (i.get("xn") or 0) >= 2:
        why = {"kind": "niche", "x": i["xn"], "channel": i.get("ref_channel") or ""}
    claude = i.get("kind") == "claude"                 # (Claude's own pick is queued too: it is never shown as "your pick")
    return {"key": i["key"], "subject": i["subject"], "picked": bool(pick) and not claude, "claude": claude, "queued": bool(pick),
            "angle": i.get("angle"), "family": f, "why": why}


def next_words(st, nx):
    """the console's NEXT line (`ideas`) = the Next video card in words: "makes next" only while Full Autopilot is on, or for a queued
    pick a step can make (tracker-only and a paused Autopilot make the queue's picks only, once a style and a voice are saved); else
    "no video is made now", why, and the best idea as a suggestion (2026-11-23 release blockers: it said "the video Autopilot makes
    next" in tracker-only mode and on the 2nd tracked channel, where nothing is made)"""
    who = " - the member's pick" if nx.get("picked") else " - Claude's own pick" if nx.get("claude") else ""
    subj = (nx.get("subject") or "")[:90]
    loop = _loop_mode(st)
    if loop is True or (loop and nx.get("queued")):
        return f"NEXT (the video Autopilot makes next): {subj}{who}"
    if _ctx_rec():
        why = (f"Autopilot makes the videos for {(_raw_state().get('channel') or {}).get('name') or 'your other channel'}, not this "
               "one - \"Make videos for this channel instead\" first")
    elif nx.get("queued"):
        why = "it needs a style and a voice saved first: Change settings"
    elif mode(st) == "tracker":
        why = "tracker only: a video is made only when the member presses Make this video on an idea"
    else:
        why = "Autopilot is paused: it makes the next one once it is on again, or an idea the member picks with Make this video"
    return f"NEXT: no video is made now ({why}) - {'queued' if nx.get('queued') else 'the best idea'}: {subj}{who}"


def studio_due(sd=None, a=None):
    """the member lets Claude read their YouTube Studio numbers (answers "read") and none were read yet, or the last import is
    STUDIO_EVERY old: `status` says DUE and the Autopilot page's Studio box shows a Due line (the weekly reminder What's new promises)"""
    if a is None:
        try:
            from studio import videopost as VP
            a = VP.answers()
        except Exception:                              # noqa: BLE001 - no answers file: nothing is due
            return False
    if not a.get("read"):
        return False
    at = (studio_data() if sd is None else sd).get("imported")
    return not at or time.time() - at >= STUDIO_EVERY


def loop_lines(st):
    """the console's lines for the member's own switches (status): Post on YouTube (answers "auto") and Claude reading their YouTube
    Studio numbers (answers "read": due STUDIO_EVERY after the last import)"""
    try:
        from studio import videopost as VP
        a = VP.answers()
    except Exception:                                  # noqa: BLE001 - status works without it
        return []
    out = []
    if st.get("channel") and mode(st) == "autopilot":
        out.append("post on YouTube: ON (the member's switch) - this channel's videos that got ready after it went on go on the upload "
                   "queue: `python -m studio.videopost queue` (an older one WAITS FOR THE MEMBER'S YES), then post them with the "
                   "youtube-post skill (\"post my videos\")" if a.get("auto") else
                   "post on YouTube: off (the member's switch on the Autopilot page) - ready videos wait for the member or \"Upload it for me\"")
    sd = studio_data()
    at = sd.get("imported")
    when = f"last read {int((time.time() - at) // 86400)} day(s) ago" if at else "never read"
    if a.get("read"):
        due = studio_due(sd, a)
        out.append(f"YouTube Studio numbers: Claude reads them (the member's switch), {when}" + (
            " - DUE: the autopilot skill's \"Read my Studio numbers\" steps, then `python -m studio.autopilot studio --latest`" if due else ""))
    elif st.get("channel"):
        out.append(f"YouTube Studio numbers: {when}; Claude reads them only once the member turns it on (the Studio box on the "
                   "Autopilot page, or their own words: `python -m studio.videopost answers --read on`)")
    return out


def _studio_short(vid, rec, tr):
    v = (tr or {}).get("videos", {}).get(vid)
    if v:
        return _is_short(v)
    d = rec.get("dur")
    return bool(d and (d <= 60 or d <= 180 and rec.get("stayed") is not None))


def studio_stats(sd=None, tr=None, short=False):
    """the member's own medians from the export (one kind: Shorts or long-form): ctr (uploads with MIN_IMP+ impressions), pct, avd,
    stayed, impressions, n"""
    sd = sd if sd is not None else studio_data()
    tr = tr or track_data()
    rs = [r for k, r in (sd.get("videos") or {}).items() if _studio_short(k, r, tr) == bool(short)]
    return {"n": len(rs), "ctr": _med([r.get("ctr") for r in rs if (r.get("impressions") or 0) >= MIN_IMP]),
            "n_ctr": sum(1 for r in rs if r.get("ctr") is not None and (r.get("impressions") or 0) >= MIN_IMP),
            "pct": _med([r.get("pct") for r in rs]), "avd": _med([r.get("avd") for r in rs]), "stayed": _med([r.get("stayed") for r in rs]),
            "impressions": _med([r.get("impressions") for r in rs])}


def _pct_ref(rec, sd, tr, short):
    """the member's usual % viewed for an upload this long: their uploads of a similar length (0.6-1.6x, 3+) else all of that kind"""
    d = rec.get("dur")
    rs = [r for k, r in (sd.get("videos") or {}).items() if _studio_short(k, r, tr) == short and r.get("pct") is not None]
    near = [r["pct"] for r in rs if d and r.get("dur") and .6 <= r["dur"] / d <= 1.6]
    return (_med(near), "uploads of a similar length") if len(near) >= 3 else (_med([r["pct"] for r in rs]), "uploads") if len(rs) >= 3 else (None, "")


def studio_why(vid, row, sd=None, tr=None, stats=None):
    """the Studio part of the why-list: clicks (CTR = title / thumbnail), retention (hook / script), reach (impressions)"""
    from studio import nichefinder as NF
    sd = sd if sd is not None else studio_data()
    rec = (sd.get("videos") or {}).get(vid)
    if not rec:
        return []
    tr = tr or track_data()
    short = bool(row.get("short")) if row else _studio_short(vid, rec, tr)
    stt = stats or studio_stats(sd, tr, short)
    out, low_ctr, low_ret = [], False, False
    imp, ctr = rec.get("impressions"), rec.get("ctr")
    if ctr is not None:
        b = NF._band_of(imp)
        band = f"normal at this scale {b[1]:g}-{b[2]:g} %"
        if imp is not None and imp < MIN_IMP:
            out.append({"k": "clicks", "good": None, "text": f"CTR {ctr:g} % on only {_fmt(imp)} impressions - too few to judge yet"})
        else:
            ref = stt["ctr"] if stt.get("n_ctr", 0) >= 3 else None
            low = ctr < b[3] or (ref and ctr < .75 * ref) or (not ref and ctr < b[1])
            high = (ref and ctr >= 1.25 * ref and ctr >= b[1]) or (not ref and ctr >= b[2])
            vs = (f"your usual {ref:.1f} %" if ref else "") + ("; " if ref else "") + band
            low_ctr = bool(low)
            out.append({"k": "clicks", "good": False if low else True if high else None,
                        "text": f"CTR {ctr:g} % on {_fmt(imp)} impressions ({vs})" + (" - fewer people clicked: a title / thumbnail problem" if low else
                                " - people clicked more than usual: the title / thumbnail worked" if high else " - normal clicks")})
    if short and rec.get("stayed") is not None:
        ref = stt.get("stayed")
        st_ = rec["stayed"]
        low, high = bool(ref and st_ < ref - 8), bool(ref and st_ >= ref + 8)
        low_ret = low
        out.append({"k": "retention", "good": False if low else True if high else None,
                    "text": f"{st_:g} % stayed to watch" + (f" (your usual {ref:.0f} %)" if ref else "") + (" - most swiped away: the first second / hook lost them" if low
                            else " - more viewers stayed than usual: the hook worked" if high else "")})
    elif rec.get("pct") is not None or rec.get("avd") is not None:
        d = rec.get("dur") or (row or {}).get("dur")
        pct = rec.get("pct") if rec.get("pct") is not None else (round(100 * rec["avd"] / d, 1) if d and rec.get("avd") else None)
        if pct is not None:
            ref, what = _pct_ref(dict(rec, dur=d), sd, tr, short)
            ln = (d or 0) / 60
            lo, hi, low_below, fine_min = next((x[1], x[2], x[3], x[4]) for x in NF.AVD_SCALE if ln < x[0])
            mins = (rec.get("avd") or (pct * d / 100 if d else 0)) / 60
            fine = bool(fine_min and mins >= fine_min)
            low = not fine and ((ref and pct < .8 * ref) or (not ref and d and pct < low_below))
            high = (ref and pct >= 1.15 * ref) or (not ref and d and pct >= hi)
            low_ret = bool(low)
            seen = (f"{_mmss(rec['avd'])} of {_mmss(d)} watched ({pct:g} %)" if rec.get("avd") and d else f"{pct:g} % watched on average")
            out.append({"k": "retention", "good": False if low else True if high else None,
                        "text": seen + (f" vs your usual {ref:.0f} % on {what}" if ref else (f"; usual for this length {lo}-{hi} %" if d else ""))
                                + (" - viewers left early: a hook / script problem" if low else " - viewers stayed longer than usual: the hook and script held"
                                   if high else "")})
    if imp is not None and stt.get("impressions") and not low_ctr and not low_ret and (row or {}).get("verdict") == "flopped" \
            and imp < .4 * stt["impressions"]:
        out.append({"k": "reach", "good": False, "text": f"YouTube showed it to few people ({_fmt(imp)} impressions vs your usual {_fmt(stt['impressions'])}) "
                                                         "while clicks and retention were normal - the topic was not pushed"})
    return out


def _studio_notes(sd, tr):
    """the export's lessons for notes.json: medians, the CTR words, the uploads that lost on packaging vs on the hook / script"""
    vids = sd.get("videos") or {}
    if not vids:
        return None
    out = {"imported": sd.get("imported"), "source": sd.get("source")}
    for short in (False, True):
        stt = studio_stats(sd, tr, short)
        if not stt["n"]:
            continue
        rs = [(k, r) for k, r in vids.items() if _studio_short(k, r, tr) == short]
        ck = [(r["ctr"] / stt["ctr"], r.get("title") or k) for k, r in rs if r.get("ctr") is not None and stt.get("ctr")
              and (r.get("impressions") or 0) >= MIN_IMP]
        key = "pct" if not short else "stayed"
        rk = [(r[key] / stt[key], r.get("title") or k) for k, r in rs if r.get(key) is not None and stt.get(key)]
        lift = defaultdict(list)
        for x, t in ck:
            for w in words(t):
                lift[w].append(math.log(max(x, .05)))
        cw = sorted(((w, sum(v) / len(v), len(v)) for w, v in lift.items() if len(v) >= 2), key=lambda x: -x[1])
        out["short" if short else "long"] = {
            "n": stt["n"], "ctr": stt["ctr"], "pct": stt["pct"], "avd": stt["avd"], "stayed": stt["stayed"],
            "high_ctr": [t for x, t in sorted(ck, key=lambda x: -x[0])[:3] if x >= 1.2], "low_ctr": [t for x, t in sorted(ck)[:3] if x <= .8],
            "high_ret": [t for x, t in sorted(rk, key=lambda x: -x[0])[:3] if x >= 1.15], "low_ret": [t for x, t in sorted(rk)[:3] if x <= .85],
            "ctr_words": [[w, round(math.exp(v), 2), k] for w, v, k in cw[:6] if v > .05]}
    return out


# ------------------------------------------------------------------ why it worked / why it didn't
def why(row, rep, ws, wstats=None, run=None, sd=None, sstats=None):
    """the reasons behind one upload, against the niche's winners and the channel's own uploads:
    [{"k": topic|title|clicks|length|hook|retention|reach|thumbnail|timing, "good": True|False|None, "text"}]
    (clicks / retention / reach only with the member's YouTube Studio export)"""
    wstats = wstats or _winner_stats(ws)
    st_items = studio_why(row["id"], row, sd, stats=sstats) if row.get("id") else []
    sti = {w["k"]: w for w in st_items}
    out, t = [], row.get("title") or ""
    # topic: do the niche's winners cover this subject?
    cover = sorted(((similar(t, w.get("title")), w) for w in wstats["top"]), key=lambda x: -x[0])
    hits = [w for s, w in cover if s >= .25]
    if hits:
        b = hits[0]
        out.append({"k": "topic", "good": True, "text": f"{len(hits)} niche winner(s) cover this subject (best: \"{b.get('title')}\", "
                                                         f"{b.get('xn') or '?'}x its feed)"})
    else:
        out.append({"k": "topic", "good": False if row.get("verdict") == "flopped" else None,
                    "text": "no winner in your feeds covers this subject - a new subject is a gamble until the niche proves it"})
    # title: shape against the winners
    nw, fam = len(t.split()), family(t)
    wf = [f for f, _ in wstats["families"]]
    bits, good = [f"{nw} words (winners ~{int(wstats['title_words'] or 0)})"], None
    if fam and fam in wf[:3]:
        bits.append(f"a \"{fam}\" title like the winners"); good = True
    elif wf:
        bits.append(f"winners use \"{wf[0]}\"" + (f" (yours: \"{fam}\")" if fam else " (yours: no clear format)")); good = False
    if wstats["numbers"] >= .5 and not re.search(r"\d", t):
        bits.append(f"{int(wstats['numbers'] * 100)} % of winners have a number, yours has none"); good = False if good is None else good
    out.append({"k": "title", "good": good, "text": "; ".join(bits)})
    if "clicks" in sti:
        out.append(sti["clicks"])
    # length
    d, wd = row.get("dur"), wstats.get("secs")
    own = _med([r["dur"] for r in rep["rows"] if (r.get("perf") or 0) >= WIN_X and r.get("dur") and bool(r.get("short")) == bool(row.get("short"))])
    if d and (wd or own):
        ref = own or wd
        rel = d / ref
        out.append({"k": "length", "good": True if .75 <= rel <= 1.35 else False,
                    "text": f"{_mmss(d)} vs " + (f"your hits {_mmss(own)}" if own else "") + (" / " if own and wd else "")
                            + (f"niche winners {_mmss(wd)}" if wd else "") + (" - in the range that works" if .75 <= rel <= 1.35 else
                                                                             " - shorter than what works" if rel < .75 else " - longer than what works")})
    else:
        out.append({"k": "length", "good": None, "text": "length not known yet"})
    # hook (only known for videos Autopilot wrote)
    if run and run.get("hook"):
        out.append({"k": "hook", "good": None, "text": f"opened with: \"{run['hook'][:160]}\""})
    else:
        out.append({"k": "hook", "good": None, "text": "not measured (Autopilot did not write this one - it does not read transcripts)"})
    for k in ("retention", "reach"):
        if k in sti:
            out.append(sti[k])
    # thumbnail: scored against the niche winners' thumbnails (studio/apthumbs.py: measured + the member's Claude)
    from studio import apthumbs
    out.append(apthumbs.why_item(row.get("id"), ((run or {}).get("kit") or {}).get("thumbnail"), bool(row.get("short"))))
    # timing: weekday + hour against the channel's own best weekday
    if row.get("ts") and row.get("ts_exact"):
        lt = time.localtime(row["ts"])
        days = defaultdict(list)
        for r in rep["rows"]:
            if r.get("ts") and r.get("perf") is not None and bool(r.get("short")) == bool(row.get("short")):
                days[time.strftime("%A", time.localtime(r["ts"]))].append(r["perf"])
        best = max(((k, _med(v)) for k, v in days.items() if len(v) >= 2), key=lambda kv: kv[1], default=None)
        wd_ = time.strftime("%A", lt)
        txt = f"posted {wd_} {time.strftime('%H:%M', lt)}"
        if best and best[0] != wd_:
            txt += f"; your uploads do best on {best[0]} ({best[1]:.1f}x)"
        out.append({"k": "timing", "good": (best[0] == wd_) if best else None, "text": txt})
    else:
        out.append({"k": "timing", "good": None, "text": "exact publish time not read yet (it is read for new uploads)"})
    return out


# ------------------------------------------------------------------ learning: what works on THIS channel
def learn(rep=None, ws=None):
    """notes.json + notes.md from the tracked uploads: word lifts, families, length, weekday, the angle state, Autopilot vs own picks"""
    rep = rep or report()
    st = state()
    if isinstance(st, _Unread):                        # (2026-11-17 verifier) its read stayed refused: nothing learned from an empty
        return notes()                                 # state - _angle_update saved the default angle over the one being tried
    short = st.get("kind") == "shorts"                 # learn from the kind Autopilot makes (Shorts never mixed with long-form)
    ws = ws if ws is not None else niche_winners((st.get("channel") or {}).get("cid"), short=short)
    rows = [r for r in rep["rows"] if r.get("perf") is not None and bool(r.get("short")) == short]
    lift = defaultdict(list)
    for r in rows:
        for w in words(r["title"]):
            lift[w].append(math.log(max(r["perf"], .05)))
    wl = sorted(((w, sum(v) / len(v), len(v)) for w, v in lift.items() if len(v) >= 2), key=lambda x: -x[1])
    fam = defaultdict(list)
    for r in rows:
        fam[family(r["title"]) or "other"].append(r["perf"])
    fams = sorted(((f, _med(v), len(v)) for f, v in fam.items() if len(v) >= 2), key=lambda x: -x[1])
    hits = [r for r in rows if r["perf"] >= WIN_X]
    flops = [r for r in rows if r["perf"] < FLOP_X]
    days = defaultdict(list)
    for r in rows:
        if r.get("ts_exact"):
            days[time.strftime("%A", time.localtime(r["ts"]))].append(r["perf"])
    best_day = max(((k, _med(v)) for k, v in days.items() if len(v) >= 2), key=lambda kv: kv[1], default=None)
    ap = [r for r in rows if r.get("autopilot")]
    own = [r for r in rows if not r.get("autopilot")]
    angle = _angle_update(st, rep, ws)
    n = {"updated": time.time(), "n": len(rows), "kind": "shorts" if short else "long",
         "median": rep.get("median_short") if short else rep.get("median"),
         "pull": [[w, round(math.exp(s), 2), k] for w, s, k in wl[:8] if s > 0],
         "flop_words": [[w, round(math.exp(s), 2), k] for w, s, k in wl[::-1][:6] if s < 0],
         "families": [[f, round(x, 2), k] for f, x, k in fams],
         "hit_len": _med([r["dur"] for r in hits if r.get("dur")]), "flop_len": _med([r["dur"] for r in flops if r.get("dur")]),
         "best_day": list(best_day) if best_day else None,
         "scoreboard": {"autopilot": {"n": len(ap), "median_x": _med([r["perf"] for r in ap])},
                        "own": {"n": len(own), "median_x": _med([r["perf"] for r in own])}},
         "angle": angle, "studio": _studio_notes(studio_data(), track_data())}
    _w(_cf("notes.json"), n)
    _assist("update", rep)                             # the AI assistant tab (BETA): the lessons due now - nothing while it is off
    _write_md(n, _winner_stats(ws) if ws else None)
    return n


def _assist(fn, *a):
    """the AI assistant tab (BETA, studio/aiassist.py - ON for every member since 2026-11-25, off only on a PC that turned it off:
    studio/flags.py assistant()): its lessons (update), the scripts' brief lines (brief_lines) and notes.md's part (md_lines). Never
    stops Autopilot: any error = nothing."""
    try:
        from studio import aiassist
        return getattr(aiassist, fn)(*a)
    except Exception:                                  # noqa: BLE001
        return {"brief_lines": "", "md_lines": []}.get(fn)


def _angle_update(st, rep, ws):
    """change the angle after FLOPS_TO_TURN Autopilot flops in a row; keep it while uploads hold 1x+"""
    a = dict(st.get("angle") or {"name": None, "status": "follow the winners", "tried": {}, "since": time.time()})
    short = st.get("kind") == "shorts"
    ap = sorted([r for r in rep["rows"] if r.get("autopilot") and r.get("perf") is not None and bool(r.get("short")) == short],
                key=lambda r: -(r["ts"] or 0))
    cur = [r for r in ap if (run_get(r["autopilot"]) or {}).get("angle") == a.get("name")]
    if cur:
        last = cur[0]["perf"]
        streak = 0
        for r in cur:
            if r["perf"] < FLOP_X:
                streak += 1
            else:
                break
        if last >= 1:
            a["status"] = "working"
        if streak >= FLOPS_TO_TURN and a.get("checked") != cur[0]["id"]:
            a.setdefault("tried", {})[a.get("name") or "follow the winners"] = round(_med([r["perf"] for r in cur[:streak]]) or 0, 2)
            nxt = _next_angle(a, ws)
            a.update(name=nxt, status="trying a new angle", since=time.time(), checked=cur[0]["id"],
                     why=f"the last {streak} Autopilot uploads in this angle stayed under {FLOP_X}x - trying \"{nxt or 'the winners as they are'}\"")
    with _state_edit() as st2:
        st2["angle"] = a
    return a


def _next_angle(a, ws):
    """the next title family to try: what wins in the niche (weighted by x), not yet flopped here; all tried -> start over"""
    tried = set((a.get("tried") or {}).keys())
    sc = Counter()
    for w in ws or []:
        f = family(w.get("title"))
        if f:
            sc[f] += 1 + min(6, w.get("xn") or 0)
    from studio import nichefinder as NF
    order = [f for f, _ in sc.most_common()] + [f for f in NF.FAMILY_DEFAULT if f not in sc]
    for f in order:
        if f not in tried and f != a.get("name"):
            return f
    a["tried"] = {}
    return order[0] if order else None


def _write_md(n, wst):
    """notes.md: the measured part (rewritten every time) + "## Your notes" (kept: the member / Claude add what they know).
    (2026-11-17) Written whole through studio.jsonio (it was rewritten in place: the page - or this very rewrite - could read it half
    written and lose the member's notes), under the file's lock with the page's Save, the old notes read strictly"""
    nm = _cf("notes.md")
    L = ["# What works on this channel (Autopilot - measured, rewritten after every track)", "",
         f"{'Shorts' if n.get('kind') == 'shorts' else 'Uploads'} measured: {n['n']} · channel median: {_fmt(n.get('median'))} views", ""]
    if n["pull"]:
        L.append("- Title words that pull: " + ", ".join(f"{w} ({x}x, {k} uploads)" for w, x, k in n["pull"]))
    if n["flop_words"]:
        L.append("- Title words that flop: " + ", ".join(f"{w} ({x}x)" for w, x, k in n["flop_words"]))
    if n["families"]:
        L.append("- Title formats here: " + ", ".join(f"{f} {x}x ({k})" for f, x, k in n["families"]))
    if n.get("hit_len"):
        L.append(f"- Hits run {_mmss(n['hit_len'])}" + (f", flops {_mmss(n['flop_len'])}" if n.get("flop_len") else ""))
    if n.get("best_day"):
        L.append(f"- Best publish day: {n['best_day'][0]} ({n['best_day'][1]:.1f}x)")
    a = n.get("angle") or {}
    L.append(f"- Angle now: {a.get('name') or 'follow the niche winners'} ({a.get('status')})" + (f" - {a['why']}" if a.get("why") else ""))
    if a.get("tried"):
        L.append("- Angles that flopped here: " + ", ".join(f"{k} ({v}x)" for k, v in a["tried"].items()))
    sb = n["scoreboard"]
    if sb["autopilot"]["n"]:
        L.append(f"- Autopilot uploads: {sb['autopilot']['n']}, median {sb['autopilot']['median_x'] or 0:.2f}x · your own picks: "
                 f"{sb['own']['n']}, median {sb['own']['median_x'] or 0:.2f}x")
    so = n.get("studio") or {}
    for kind, lab in (("long", "videos"), ("short", "Shorts")):
        x = so.get(kind)
        if not x:
            continue
        L += ["", f"## Your YouTube Studio numbers - {lab} ({x['n']} uploads, export read {time.strftime('%Y-%m-%d', time.localtime(so.get('imported') or 0))})"]
        L.append(f"- Usual CTR {x['ctr']:.1f} %" if x.get("ctr") is not None else "- CTR: not in the export")
        if kind == "long" and x.get("pct") is not None:
            L[-1] += f" · usual % viewed {x['pct']:.0f} %" + (f" (average view duration {_mmss(x['avd'])})" if x.get("avd") else "")
        if kind == "short" and x.get("stayed") is not None:
            L[-1] += f" · usual stayed to watch {x['stayed']:.0f} %"
        if x.get("high_ctr"):
            L.append("- Most clicked (packaging that works): " + " | ".join(t[:70] for t in x["high_ctr"]))
        if x.get("low_ctr"):
            L.append("- Least clicked (title / thumbnail problem): " + " | ".join(t[:70] for t in x["low_ctr"]))
        if x.get("high_ret"):
            L.append("- Kept viewers longest (hooks / scripts that work): " + " | ".join(t[:70] for t in x["high_ret"]))
        if x.get("low_ret"):
            L.append("- Lost viewers early (hook / script problem): " + " | ".join(t[:70] for t in x["low_ret"]))
        if x.get("ctr_words"):
            L.append("- Title words with a high CTR here: " + ", ".join(f"{w} ({v}x)" for w, v, k in x["ctr_words"]))
    if wst and wst.get("n"):
        L += ["", "## The niche's " + ("Shorts winners (competitors' Shorts outliers)" if n.get("kind") == "shorts" else "winners (My feeds)"),
              f"- {wst['n']} winners, median length {_mmss(wst.get('secs'))}, ~{int(wst.get('title_words') or 0)} words a title, "
              f"{int(wst['numbers'] * 100)} % with a number, {int(wst['questions'] * 100)} % questions",
              "- Their formats: " + ", ".join(f"{f} ({k})" for f, k in wst["families"])]
    L += _assist("md_lines") or []                     # the AI assistant tab's lessons (only while it is on)
    with JIO.locked(nm):                               # (one rewrite at a time: this one, the page's Save of "Your notes")
        old = JIO.read_text(nm, "", strict=True, errors="replace")   # (a byte from a hand edit: a mark, never the notes dropped)
        m = re.search(r"^## Your notes\s*\n(.*)\Z", old, re.S | re.M)
        keep = m.group(1).strip() if m else ""
        JIO.write_text(nm, "\n".join(L + ["", "## Your notes", keep or "(write here what you know about your audience - every next "
                                                                         "idea reads it)"]) + "\n")


def notes():
    return _j(_cf("notes.json"), {}) or {}


def set_member_notes(text):
    """the page's Save of "Your notes" (2026-11-17: written whole, under the file's lock with learn's rewrite, read strictly)"""
    nm = _cf("notes.md")
    with JIO.locked(nm):
        old = JIO.read_text(nm, None, strict=True, errors="replace")
        base = re.split(r"^## Your notes\s*$", "# What works on this channel\n" if old is None else old, flags=re.M)[0].rstrip()
        JIO.write_text(nm, base + "\n\n## Your notes\n" + (text or "").strip()[:4000] + "\n")


def _notes_md():
    """notes.md as the page shows it ("" = none yet; Windows: a read that meets a rewrite is read again)"""
    return JIO.read_text(_cf("notes.md"), "", errors="replace") or ""


def _member_notes():
    m = re.search(r"^## Your notes\s*\n(.*)\Z", _notes_md(), re.S | re.M)
    t = m.group(1).strip() if m else ""
    return "" if t.startswith("(write here") else t


# ------------------------------------------------------------------ idea engine
def _best_words(rep, short=False):
    """the subjects of the channel's own BEST uploads (x >= 1.5 its median, the top 10 of that kind) -> {stem: weight}: an idea that
    shares them fits THIS channel (2026-11-22, the owner's test: aviation news beat a yacht channel's own niche on views / hour alone;
    the channel's one aviation upload, a flop, never counts)"""
    rows = [r for r in (rep or {}).get("rows") or []
            if r.get("title") and bool(r.get("short")) == bool(short) and (r.get("x") or 0) >= 1.5]
    c = Counter()
    for r in sorted(rows, key=lambda r: -r["x"])[:10]:
        for w in {_stem(x) for x in words(r["title"])}:
            if len(w) > 2 and w not in GENERIC and w not in FORMAT_WORDS:
                c[w] += math.log(r["x"])
    return {w: round(min(2.0, k), 2) for w, k in c.items()}


def ideas(n=10, rep=None, ws=None):
    """the next ideas: niche winners - subjects already done here, ranked by views / hour, x, this channel's word lifts + families, the
    current angle. Each: {key, subject, ref, ref_channel, xn, vph, angle, score, why, topic}"""
    st = state()
    cid = (st.get("channel") or {}).get("cid")
    short = st.get("kind") == "shorts"
    rep = rep or report()
    ws = ws if ws is not None else niche_winners(cid, short=short, rep=rep)
    if short and sum(1 for w in ws if nfit_ok(w) and not NFIT_RANK.get(w.get("nfit"), 0)) < 3:   # few Shorts winners known yet
                                                       # (Link: that can be made): a subject that wins long-form, told as a Short
        ws = list(ws) + [dict(w, from_long=True) for w in niche_winners(cid, rep=rep)][:20]
    nt = notes()
    done = [r["title"] for r in rep["rows"] if r.get("title")]
    done += [((r.get("idea") or {}).get("subject")) for r in runs()]
    used = {(r.get("idea") or {}).get("key") for r in runs()}
    pull = {w: x for w, x, _ in nt.get("pull") or []}
    flopw = {w: x for w, x, _ in nt.get("flop_words") or []}
    famx = {f: x for f, x, _ in nt.get("families") or []}
    ctrw = {w: x for w, x, _ in (((nt.get("studio") or {}).get("long") or {}).get("ctr_words") or [])}
    angle = (nt.get("angle") or st.get("angle") or {}).get("name")
    flopped = set(((nt.get("angle") or {}).get("tried") or {}).keys())
    fitw = _best_words(rep, short) if _link_fit(cid) else {}   # (Link your channel only: the others rank exactly as before)
    out, queued = [], set(st.get("queue") or [])
    # Claude's own researched picks (add_idea): first, until their video is made - this channel's only (each pick names its channel,
    # older ones none - 2026-11-22) and only while on THIS channel's queue (2026-11-23 release blockers: an older pick with no channel
    # named, or one an older Cancel only took off the queue, stayed first - checked, score 99 - so _choose took it and Full Autopilot
    # made a cancelled video, or another channel's)
    for c in st.get("claude_ideas") or []:
        if c.get("cid") and c["cid"] != cid:
            continue
        if c.get("key") in queued and c["key"] not in used and c.get("subject"):
            out.append({"key": c["key"], "subject": c["subject"], "ref": c.get("ref") or "", "ref_channel": "Claude", "xn": None, "vph": None,
                        "secs": None, "angle": None, "score": 99.0, "why": [c.get("why") or "Claude's pick for this channel"],
                        "short": short, "ref_cid": None, "checked": True, "kind": "claude", "family": family(c["subject"])})
    fd = faceless_data()
    for w in ws:
        t = w.get("title") or ""
        if w["id"] in used:
            continue
        vk = video_kind(w, fd)
        if vk == "host":                               # a creator's own life ("I bought my dream house"): not a faceless video to make
            continue
        dup = max((similar(t, d) for d in done if d), default=0)
        if dup >= .5:
            continue
        ww = words(t)
        f = family(t)
        sc = math.log10((w.get("vph") or 0) + 10) + .35 * min(6, w.get("xn") or 0)
        why_ = [f"{w.get('xn') or '?'}x its feed, {_fmt(w.get('vph'))} views/hour ({w.get('channel') or 'a niche channel'})"]
        fh = sorted({_stem(k) for k in ww} & set(fitw), key=lambda k: -fitw[k])
        if fh:                                         # its subject is the one of the channel's own best uploads (2026-11-22)
            sc += .6 * min(2.5, sum(fitw[k] for k in fh))
            why_.append("like your best uploads: " + ", ".join(fh[:3]))
        if w.get("nfit") == "other":                   # (Link your channel: ranked after the channel's niche - the order below)
            why_.append("another niche's video (no word of your niche or of your best uploads): shown, never picked or made")
        elif w.get("nfit") == "unknown":
            why_.append("a Short of a channel outside your niche's own channels (it shares your niche's words): listed after your "
                        "niche's Shorts, never made" if w.get("nfit_cap") else
                        "from a feed beside your channel's own - too few of your own titles yet to judge it: listed after your own "
                        "feed's winners, never made" if w.get("nfit_thin") else
                        "from a feed beside your channel's own - it shares too few of your niche's words: listed after your own feed's "
                        "winners, never made")
        elif w.get("nfit") == "later":
            why_.append("waits until your channel's own feed is read (it says what your niche is): shown, not picked yet")
        lp = [k for k in ww if k in pull]
        if lp:
            sc += .4 * sum(math.log(pull[k]) for k in lp)
            why_.append("your audience clicks: " + ", ".join(lp))
        lc = [k for k in ww if k in ctrw]
        if lc:
            sc += .3 * sum(math.log(ctrw[k]) for k in lc)
            why_.append("words with a high CTR in your Studio numbers: " + ", ".join(lc))
        lf = [k for k in ww if k in flopw]
        if lf:
            sc += .4 * sum(math.log(flopw[k]) for k in lf)
            why_.append("words that flopped here: " + ", ".join(lf))
        if f and f in famx:
            sc += .5 * math.log(max(famx[f], .1))
            why_.append(f"\"{f}\" titles do {famx[f]}x here")
        if f and f in flopped:
            sc -= .6
        use_angle = angle if angle and angle != f else None
        if angle and angle == f:
            sc += .5; why_.append(f"fits the current angle \"{angle}\"")
        if dup >= .25:
            sc -= .5; why_.append("close to a subject you already covered - written from a new side")
        if (w.get("age_days") or 99) <= 7:
            sc += .3; why_.append("trending this week")
        if w.get("from_long"):
            sc -= .3; why_.append("a long-form winner's subject, told as a Short (no Shorts winner known yet)")
        if vk == "faceless":
            why_.append("faceless: its script is narrated (checked)")
        elif vk == "facecam":                          # Rona 2026-11-10: "if it works for them we can rematch in faceless style"
            why_.append(FACECAM_WHY)
        elif vk is None:
            sc -= .3; why_.append("script not checked yet (faceless or a host? read next step)")
        out.append({"key": w["id"], "subject": t, "ref": f"https://youtu.be/{w['id']}", "ref_channel": w.get("channel"), "xn": w.get("xn"),
                    "vph": w.get("vph"), "secs": w.get("secs"), "angle": use_angle, "score": round(sc, 3), "why": why_,
                    "short": bool(w.get("short")), "ref_cid": w.get("cid"), "checked": vk in ("faceless", "facecam"), "kind": vk,
                    "nfit": w.get("nfit"), "family": f})
    out.sort(key=lambda x: (NFIT_RANK.get(x.get("nfit"), 0), -x["score"]))   # (Link: the channel's niche first - a 47k views / hour
    return out[:n]                                                          #  video it cannot judge never outranks its own feed's;
                                                                            #  no "nfit" = by score, exactly as before)


def _topic(idea):
    if idea.get("kind") == "claude":                   # Claude's own researched pick (add_idea): a real story, its reason in the numbers
        why = (idea.get("why") or [""])[0]             # (whole - 2026-11-22: cut at 300 characters it lost the story's own facts, and
        ref = (idea.get("ref") or "").strip()          #  the source Claude found never reached the researchers)
        return (f"Claude's own pick for this channel, researched from its numbers: \"{idea['subject']}\""
                + (f" (why: {why})" if why else "")
                + (f". ITS SOURCE, found while picking it - read it first: {ref}" if ref else "")
                + ". A REAL story: every fact from the sources found while researching it (say who reported it), never a guess; the "
                  "title in the shape of the channel's own hits")
    t = (f"the subject of this proven winner in the niche: \"{idea['subject']}\" ({idea.get('ref_channel') or 'a niche channel'}, "
         f"{idea.get('xn') or '?'}x its feed). Make OUR OWN video on that subject - a new title, our own structure and words, "
         f"never its title or script")
    if idea.get("kind") == "facecam":                  # FACECAM WINNERS (Rona 2026-11-10): proof the SUBJECT works, remade faceless
        t += (". It is a FACECAM creator's video (a host on camera): make ours FACELESS - narration + footage, no host on camera; "
              "never their face, their words or their opinions as facts (what they show or read from an official source is usable - "
              "say who found it; a claim only they make is a rumour - say who claims it)")
    if idea.get("angle"):
        t += f". ANGLE (the channel is changing angle because recent uploads flopped): a \"{idea['angle']}\" video - title shape like \"{_template(idea['angle'])}\""
    return t


def _brief(st, idea, ws):
    """the notes every script gets: what works here (measured + the member's own notes), what wins in the niche, the publish kit rules"""
    n = notes()
    wst = _winner_stats(ws) if ws else None
    L = ["CHANNEL AUTOPILOT - this video is for the member's channel " + str((st.get("channel") or {}).get("name") or "") + "."]
    if n.get("pull"):
        L.append("Title words this channel's viewers click: " + ", ".join(w for w, _, _ in n["pull"][:6]) + ".")
    if n.get("flop_words"):
        L.append("Avoid (flopped here): " + ", ".join(w for w, _, _ in n["flop_words"][:4]) + ".")
    if n.get("families"):
        L.append("Title formats here: " + ", ".join(f"{f} {x}x" for f, x, _ in n["families"][:4]) + ".")
    if wst and wst.get("top"):
        L.append("Winning titles in the niche (their SHAPE only, never copy): " + " | ".join((w.get("title") or "")[:80] for w in wst["top"][:5]))
    so = (n.get("studio") or {}).get("long") or {}
    if so.get("high_ctr") or so.get("low_ctr"):
        L.append(f"Packaging (the member's YouTube Studio: usual CTR {so.get('ctr') or 0:.1f} %): most clicked here: "
                 + " | ".join(t[:60] for t in so.get("high_ctr") or []) + ("; least clicked: " + " | ".join(t[:60] for t in so["low_ctr"]) if so.get("low_ctr") else "") + ".")
    if so.get("low_ret") or so.get("high_ret"):
        L.append(f"Retention (usual {so.get('pct') or 0:.0f} % viewed): videos that kept viewers: " + " | ".join(t[:60] for t in so.get("high_ret") or [])
                 + ("; videos that lost them early (do NOT open like these): " + " | ".join(t[:60] for t in so["low_ret"]) if so.get("low_ret") else "")
                 + ". Deliver the title's promise in the first 15 seconds.")
    al = _assist("brief_lines")                        # the AI assistant tab (only while it is on): the lessons' double-down lines +
    if al:                                             # the audience line of the extra YouTube Studio tables
        L.append(al[:520])
    mn = _member_notes()
    if mn:
        L.append("The member's own notes: " + mn[:600])
    if st.get("kind") == "shorts":
        kit = ("SHORTS: ONE story-tied call to action is allowed, only as the very LAST line, as ONE ask (e.g. \"Comment which one "
               "you'd pick.\" or \"Subscribe if you guessed it before the end.\" - never a question AND a CTA, never like / subscribe / "
               "follow for more). PUBLISH KIT (vertical): # = the title (60 characters or "
               "fewer, no #shorts in it); TITLES = 2 variants; DESCRIPTION = 1-2 lines then 3-5 hashtags on its last line (#shorts first); "
               "TAGS on one line.")
    else:
        kit = ("PUBLISH KIT: # = the main title; TITLES = 3 A/B variants each with a DIFFERENT hook mechanic (curiosity gap, number, "
               "contrast); THUMBNAIL = \"2-3 WORDS\" | a 4-5 word hook | the one subject at its most dramatic moment, one warm "
               "light against cold colours | circle: the detail; DESCRIPTION and TAGS in their sections. Titles under 70 characters.")
    return (" ".join(L)[:1900 - len(kit) - 1] + " " + kit).strip()          # the kit rules always survive the cut


def _length_ref(st, idea):
    """where a Short's length is measured: the competitor channel the idea comes from (its Shorts outliers), else the niche's
    best Shorts channel, else a My feeds competitor - never a fixed length, never the member's own channel"""
    own = own_cids() | {(st.get("channel") or {}).get("cid")}
    if idea.get("short") and idea.get("ref_cid") and idea["ref_cid"] not in own:
        return f"https://www.youtube.com/channel/{idea['ref_cid']}"
    sw = [w for w in (_j(SHORTS_WIN, {}) or {}).get("items") or [] if w.get("cid") and w["cid"] not in own]
    if sw:
        return f"https://www.youtube.com/channel/{sw[0]['cid']}"
    try:
        from studio import nichefeed as NFD
        c = next((x.get("cid") for x in NFD.sections() if x.get("cid") and x["cid"] not in own), None)
    except Exception:
        c = None
    return f"https://www.youtube.com/channel/{c}" if c else None


def _minutes(rep, ws):
    """the target length: this channel's hits, else the niche winners, else 10 min (Rona's rule: measured, never a fixed length)"""
    own = _med([r["dur"] for r in rep["rows"] if (r.get("perf") or 0) >= WIN_X and r.get("dur") and not r.get("short")])
    ref = own or (_winner_stats(ws).get("secs") if ws else None) or 600
    return max(3, min(40, int(round(ref / 60))))


# ------------------------------------------------------------------ the run (one video): idea -> catalogue -> script -> voice -> render -> ready
STAGES = ["idea", "script", "voice", "render", "sound", "ready"]
ACTIVE = ("script", "voice", "render", "sound")          # a run in the making (one at a time)
SOUND_TRIES = 2                     # sound-pass attempts before the raw render is delivered (with the reason on its card)
SOUND_TIMEOUT = 3600                # s for one sound pass (a 20-min video mixes in a few minutes)


NEED_SETUP = ("To make videos, Autopilot needs your style and your voice: open Change settings, pick Full Autopilot, your style and "
              "a voice (or \"I'll add the voice-over myself\") - your tracking keeps running.")


def can_make(st=None):
    """style (or Shorts) + a usable voice saved: an idea can become a video, even in tracker-only mode (the member's own pick). Never
    inside on_channel(<the 2nd tracked channel>): its view carries the Autopilot channel's style and voice, but Autopilot makes the
    videos for ONE channel (make_idea refuses there - 2026-11-22 review: its dashboard showed the posting switch)"""
    if _ctx_rec():
        return False
    st = st if st is not None else state()
    return bool(st.get("channel")) and (bool(st.get("style")) or st.get("kind") == "shorts") and voice_ok(st.get("voice"))


def make_idea(key):
    """the member pressed "Make this video" on an idea: it is queued and starts at the next step (one video at a time; a member's
    pick never waits for the daily count). -> the queue"""
    st = state()
    if _ctx_rec():                                     # the 2nd tracked channel: Autopilot makes the videos for ONE channel
        raise SystemExit(f"Autopilot makes the videos for {(_raw_state().get('channel') or {}).get('name') or 'your other channel'}. "
                         "To make videos for this channel, press \"Make videos for this channel instead\" first.")
    if not can_make(st):
        raise SystemExit(NEED_SETUP)
    if not any(i["key"] == key for i in ideas(200)):
        raise SystemExit("that idea is not in the list any more (already made, or a creator's personal video) - pick another one")
    with _state_edit() as st:                          # (the queue as it is now: a pick saved meanwhile stays)
        st["queue"] = q = [k for k in (st.get("queue") or []) if k != key] + [key]
    return q


CLAUDE_IDEAS_MAX = 5                   # Claude's own researched picks kept at once (the newest first)
WHY_MAX = 1200                         # a pick's reason, kept whole up to this (the numbers + the story's facts it found)


def add_idea(subject, why="", ref=None):
    """CLAUDE'S OWN PICK (the AI assistant; 2026-11-20, the owner of the builder PC: "you shouldn't ask me for a video, you are the one
    that is analysing ... you shouldn't be guessing, you are the assistant"). When none of the niche's ideas looks like the channel's
    own hits, the member's Claude researches a story in their mould (its proven demand on YouTube, both channels' lists, the facts)
    and adds it here with the numbers behind it. It is an idea like the niche's ones (Make this video, the queue, one run), listed
    first and queued first: the member's words to their Claude are the pick - an idea only while it is on the queue, so the page's
    Cancel (unqueue) drops it. -> its key ("cl-" + 10 hex)
    Part of the AI assistant tab (BETA, ON for every member since 2026-11-25): where it is turned off on this PC (studio/flags.py
    assistant()) it stops with a plain-words SystemExit - nothing is added (drop_idea still takes an older pick off)."""
    from studio.flags import assistant
    if not assistant():
        raise SystemExit("Claude's own pick is part of the AI assistant tab (BETA), which is turned off on this PC. Meanwhile: "
                         "\"Make this video\" on one of Autopilot's ideas (python -m studio.autopilot ideas).")
    subject = re.sub(r"\s+", " ", subject or "").strip()
    if not 8 <= len(subject) <= 200:
        raise SystemExit("the idea needs a subject of 8 to 200 characters (the video's working title)")
    if _ctx_rec():                                     # the 2nd tracked channel: Autopilot makes the videos for ONE channel
        raise SystemExit(f"Autopilot makes the videos for {(_raw_state().get('channel') or {}).get('name') or 'your other channel'}. "
                         "To make videos for this channel, press \"Make videos for this channel instead\" first.")
    key = "cl-" + hashlib.sha1(subject.lower().encode("utf-8")).hexdigest()[:10]
    if key in {(r.get("idea") or {}).get("key") for r in runs()}:
        raise SystemExit("that idea was made already - its video is in the runs")
    why = re.sub(r"\s+", " ", why or "").strip()
    if len(why) > WHY_MAX:                             # (a researched pick's reason holds the story's facts: cut at a word, said)
        why = why[:WHY_MAX].rsplit(" ", 1)[0] + " ..."
    rec = {"key": key, "subject": subject, "why": why, "ref": (ref or "").strip()[:300], "added": time.time()}
    with _state_edit() as st:                          # (the queue as it is now: a pick saved meanwhile stays, behind this one)
        rec["cid"] = (st.get("channel") or {}).get("cid")   # the channel it was researched for (ideas() lists it there only)
        st["claude_ideas"] = ([rec] + [i for i in st.get("claude_ideas") or [] if i.get("key") != key])[:CLAUDE_IDEAS_MAX]
        st["queue"] = [key] + [k for k in st.get("queue") or [] if k != key]
    return key


def drop_idea(key):
    """take one of Claude's own picks off (the list and the queue) -> True when it was there"""
    with _state_edit() as st:
        had = any(i.get("key") == key for i in st.get("claude_ideas") or [])
        st["claude_ideas"] = [i for i in st.get("claude_ideas") or [] if i.get("key") != key]
        st["queue"] = [k for k in st.get("queue") or [] if k != key]
    return had


def unqueue(key):
    """an idea off the queue (the page's Cancel - DELETE /api/autopilot/idea/<key>/make -, and the making step once its run exists)
    -> the queue. A pick of Claude's own (add_idea) is dropped with it (2026-11-23 release blockers: off the queue alone it stayed
    first in the ideas, checked, at score 99 - _choose took it and Full Autopilot made the very video the member had cancelled); a
    run keeps its whole idea"""
    with _state_edit() as st:
        st["queue"] = [k for k in (st.get("queue") or []) if k != key]
        if any(i.get("key") == key for i in st.get("claude_ideas") or []):
            st["claude_ideas"] = [i for i in st["claude_ideas"] if i.get("key") != key]
    return st["queue"]


def _next_queued(rep, ws):
    """the first queued idea still available (made / gone ones leave the queue)"""
    st = state()
    q = st.get("queue") or []
    if not q:
        return None
    avail = {i["key"]: i for i in ideas(200, rep, ws)}
    keep = [k for k in q if k in avail]
    if keep != q:
        with _state_edit() as st:                      # (the queue as it is now: a pick the page added meanwhile stays)
            st["queue"] = [k for k in (st.get("queue") or []) if k in avail or k not in q]
    return avail[keep[0]] if keep else None


def _new_run(st, idea, rep, ws):
    rid = time.strftime("%m%d%H%M") + "-" + (re.sub(r"[^a-z0-9]+", "-", idea["subject"].lower()).strip("-")[:28] or "video")
    short = st.get("kind") == "shorts"
    r = {"id": rid, "created": time.time(), "day": _today(), "stage": "script", "idea": idea, "angle": idea.get("angle"),
         "style": st.get("style"), "voice": st.get("voice"), "render": "claude" if short else st.get("render", "page"),
         "kind": "shorts" if short else "long", "short_format": st.get("short_format") if short else None,
         "minutes": None if short else _minutes(rep, ws), "length_ref": _length_ref(st, idea) if short else None,
         "brief": _brief(st, idea, ws), "sfx": st.get("sfx") is not False}     # the member's "Sound effects" choice goes with the run
    _log(r, f"idea: {idea['subject'][:90]}" + (f" (angle: {idea['angle']})" if idea.get("angle") else ""))
    _renderer_start_check(r)
    _lanes_start_check(r)                              # (2026-11-28) the download proxies' test, in the background
    return run_put(r)


def _renderer():
    """studio.renderer for a run's renderer checks - None in a dry-run / test world (RONA_AUTOPILOT_DIR, RONA_NO_AUTOPILOT,
    RONA_AP_NO_START: _may_start_studio's signals) on the tool's own folder: such a run never checks nor repairs the member's real
    renderer (a test's fake renderer root still is checked)"""
    try:
        from studio import renderer as RR
    except Exception:                                   # noqa: BLE001
        return None
    if not _may_start_studio() and os.path.normcase(os.path.abspath(RR.ROOT)) == os.path.normcase(os.path.abspath(RR.CODE)):
        return None
    return RR


def _renderer_start_check(r):
    """(the video-time study, item 2, 2026-11-23) the renderer is checked when the video STARTS, not after its voice-over (the owner's
    render request failed its pre-start check at 17:56, after a 56-min voice-over): HyperFrames missing / an empty node_modules is
    put back in the background now (studio.renderer: npm ci from the lock file, a few minutes) while the script and the voice-over
    are made - the render step waits for it if it still runs. Never stops the run here"""
    RR = _renderer()
    try:
        st = RR.ensure(why=f"autopilot {r['id']}", retry=True) if RR else {"state": "ok"}
    except Exception:                                   # noqa: BLE001
        return
    if st["state"] == "running":
        _log(r, ("the renderer's headless Chrome is" if st.get("what") == ["chrome"] else "the renderer (HyperFrames) is")
             + f" missing - it is installed in the background now ({RR.ABOUT}), while the script and the voice-over are made")
    elif st["state"] not in ("ok", "off"):              # ("off": not repaired here on purpose - the request's own checks say it)
        _log(r, st["line"])


def _lanes_start_check(r):
    """(the owner's decision, 2026-11-28 - handoffs/2026-11-22-video-time.md item 1) the download proxies are tested when the video
    STARTS (studio.lanecheck: in the background, while the script and the voice-over are made - locked until its real run:
    RONA_LANE_TEST; never in their way, the video is never held): a lane that failed its last test rings the bell and shows on the
    card by itself, and its log says it (two lines, each under the log's 300 characters). No proxy lane at all: the run keeps the
    time 2 download lanes would save on it (r["lanes_tip"]: its card here until its render, then its request's in My videos), said
    once in its log. Never for a Short, a Stickman look, nor in a dry-run / test world (_may_start_studio)"""
    if r.get("kind") == "shorts" or str(r.get("style") or "").startswith("stickman:") or not _may_start_studio():
        return
    try:
        from studio import lanecheck as LC
        lr = LC.at_start(f"autopilot {r['id']}", secs=r["minutes"] * 60 if r.get("minutes") else None, style=r.get("style"))
    except Exception:                                   # noqa: BLE001 - never stops the run
        return
    if lr.get("tip") is not None:
        r["lanes_tip"] = lr["tip"]
    keep = r.get("detail")
    for ln in lr.get("log") or []:
        _log(r, "[lanes] " + ln)
    if keep is not None:
        r["detail"] = keep                              # (its card's own line says it: the detail stays the run's step)


def _renderer_gate(r, short):
    """(the owner's channel-workflow test, item 6, 2026-11-23) a page render about to be requested while the renderer is missing:
    it WAITS for the repair studio.renderer runs in the background ("waiting: installing the renderer"), then goes on by itself -
    never a failed run. A repair that failed stops the run with its one line (why + the command); the first look tries a failed one
    once more (RETRY_S after it ended), a failure while it waits is final (never a loop). -> the run when it waits / stopped, None
    = go on (also for the Claude console's renders and Stickman requests: the console runs its own checks)"""
    if r.get("render") != "page" or short or str(r.get("style") or "").startswith("stickman:"):
        return None
    RR = _renderer()
    if RR is None:
        return None
    try:
        st = RR.ensure(why=f"autopilot render {r['id']}", retry=not r.get("renderer_wait"))
    except Exception:                                   # noqa: BLE001 - the pipeline's own check says it then
        return None
    if st["state"] == "running":
        if not r.get("renderer_wait"):
            r["renderer_wait"] = time.time()
            _log(r, "waiting: " + ("the renderer's headless Chrome" if st.get("what") == ["chrome"] else "the renderer (HyperFrames)")
                 + f" is being installed ({RR.ABOUT}) - the render starts by itself")
        r["detail"] = RR.WAITING
        return run_put(r)
    r.pop("renderer_wait", None)
    if st["state"] in ("ok", "off"):                    # ("off": this folder is not repaired by itself on purpose - RONA_NO_RENDERER_
        return None                                     #  REPAIR, a builder's test run: the request's own checks say what is missing)
    return _fail(r, st["line"], keep=600)               # (a renderer line is whole on the card: 575 characters at most, its command last)


def active_run():
    """the run in the making that moves on now. Two can be in the making (Retry on an older failed card while a newer one runs):
    the one furthest along goes first, the older on a tie. Before, the NEWEST went first: a newer run waiting for its script
    (the console) held an older one that only needed its sound pass - for hours (2026-10-31: a finished render sat 6 h)."""
    act = [r for r in runs() if r.get("stage") in ACTIVE]
    return min(act, key=lambda r: (-ACTIVE.index(r["stage"]), r.get("created", 0))) if act else None


def _quota(st):
    """videos this loop may still start today -> (left, why)"""
    per = 2 if st.get("per_day") == 2 else 1
    note = None
    if per == 2 and proxy_lanes() < 1:
        per, note = 1, NEED_PROXY
    sr = start_rule(st)
    if sr["when"] == "at" and _mins(sr["at"]) > _mins(sr["until"]):   # (the review: a window across midnight counts per WINDOW -
        wk = window_key(sr)                                           #  two the first night, then every start drifted to 00:00)
        today = [r for r in runs() if window_key(sr, r.get("created") or 0) == wk]
    else:
        today = [r for r in runs() if r.get("day") == _today()]
    made = sum(1 for r in today if r.get("stage") != "error")
    fails = sum(1 for r in today if r.get("stage") == "error")
    if fails >= 2:
        return 0, "2 videos failed today - Autopilot tries again tomorrow (see the errors on the cards)"
    return max(0, per - made), note


# ------------------------------------------------------------------ the start rule + the night shift + the swap test (2026-11-22)
# The builder PC's owner: "an option where you automatically start working on the video - right now when the PC is free, or at
# midnight while I sleep - it will depend on the member" and "if the title and thumbnail weren't performing you will still change
# them to test". All three are the member's own settings, OFF / "now" until they choose (the studio behaves as before); the swap test
# also waits for the owner's release switch (studio/flags.py swap - the release review C14) and asks the member for each video.
START_WHEN = ("now", "at", "idle")     # now = as soon as the day allows (as before) · at HH:MM = in a window from that local time · idle
IDLE_MIN = 15 * 60                     # "free" = no keyboard or mouse for this long, and no video being made on the PC
WINDOW_H = 8                           # start at HH:MM with no "until": the window lasts this long, wrapping past midnight (C2)
NIGHT_J = os.path.join(D, "night.json")    # {pid, at, prompt, why, runs, exit, killed, ended, jobs: {prompt: {window, tries, ...}}, probe}
NIGHT_LOG = os.path.join(D, "night.log")
NIGHT_MAX = 6 * 3600                   # a night run still going after this is stopped (a watchdog thread holds it - C12)
NIGHT_TRIES = 2                        # starts of one prompt in one window at most; a stopped run: none more in it (C3)
NIGHT_PROBE_S = 6 * 3600               # Claude Code did not answer its test prompt: the night shift asks again after this (C6)
PROC_SKEW_S = 10                       # a night record's pid is that run only when its process started within this of the record (C1)
NIGHT_DENY = ["Edit(studio/autoupdate.py)", "Write(studio/autoupdate.py)", "Edit(rona_license.py)", "Write(rona_license.py)",
              "Edit(rona-license.key)", "Write(rona-license.key)", "Edit(.env)", "Write(.env)", "Edit(.claude/**)", "Write(.claude/**)",
              "Edit(.git/**)", "Write(.git/**)", "Bash(git push:*)", "Bash(git commit:*)", "Bash(git reset:*)", "Bash(git checkout:*)",
              "Read(.env)", "Read(rona-license.key)", "Read(rona-license.root)", "Read(.rona-device.json)",           # (the review: its own reads stay off the keys)
              "Edit(studio/__init__.py)", "Write(studio/__init__.py)", "Edit(app/__init__.py)", "Write(app/__init__.py)",
              "Edit(licenses/**)", "Write(licenses/**)", "Edit(.autoupdate/**)", "Write(.autoupdate/**)", "Edit(.rona-device.json)",
              "Write(.rona-device.json)", "Edit(CLAUDE.md)", "Write(CLAUDE.md)", "Edit(AGENTS.md)", "Write(AGENTS.md)"]
NIGHT_REVOKE = ("autoupdate", "rona_license", "pip install", "gpu_setup", "git pull", "gh auth", "gh api")   # the member's standing
#                                        allow rules that never reach a night run: an update, installing a licence, pip, a login (C16)
NIGHT_SYS = ("You are Autopilot's night shift: the studio started you on this PC and nobody is at it. Do the job you were started "
             "for (its videos: python -m studio.autopilot todo lists them), ask nothing, never post or change a published video, never "
             "run night stop, never install, update or log in to anything - an update is the member's; if the licence check does not "
             "print LICENSE OK, or a studio command says the licence is not valid, stop. Otherwise carry on with "
             "the job. Stop when it is done.")      # (the review: the run knows it IS the night shift - its todo is its own job)
SWAP_X = 0.6                           # swap test: views under 0.6x the channel's normal at the same age ...
SWAP_AGE = (1.0, 4.0)                  # ... between 1 and 4 days after the upload -> a new title / thumbnail is offered (the member's yes)
_HHMM = re.compile(r"([01]?\d|2[0-3]):([0-5]\d)")
_NIGHT_P = {}                          # pid -> the Popen this studio process started (C1: poll() = the exact exit, the zombie reaped)
_CAFF, _CAFF_HOLD, _CAFF_LOCK = {}, set(), threading.Lock()   # (a Mac: one caffeinate while any caller keeps the PC awake)


def _mins(hhmm):
    h, m = map(int, str(hhmm).split(":"))
    return h * 60 + m


def _hhmm(mins):
    mins %= 1440
    return f"{mins // 60:02d}:{mins % 60:02d}"


def start_rule(st=None):
    """the member's start rule -> {"when": now|at|idle, "at": "HH:MM", "until": "HH:MM" (at + WINDOW_H unless the member said), "claude":
    the night shift on?, "swap": the swap test on? (it also needs the owner's release switch: swap_on())}"""
    st = st if st is not None else state()
    r = dict(st.get("start") or {})
    at = r.get("at") if _HHMM.fullmatch(str(r.get("at") or "")) else "00:00"
    until = r.get("until") if _HHMM.fullmatch(str(r.get("until") or "")) else _hhmm(_mins(at) + WINDOW_H * 60)
    return {"when": r.get("when") if r.get("when") in START_WHEN else "now", "at": at, "until": until, "claude": bool(r.get("claude")),
            "swap": bool(r.get("swap"))}


def swap_on(r=None):
    """the swap test runs: the owner's release switch (studio/flags.py swap, OFF - the release review C14) AND the member's setting"""
    try:
        from studio import flags as FL
        released = FL.swap()
    except Exception:                                  # noqa: BLE001
        released = False
    return bool(released and (r or start_rule())["swap"])


def in_window(r, now=None):
    """the start rule's window holds this local time? "at" = from `at` until `until`, wrapping past midnight (C2: "at 00:00" was a
    lower bound that never blocked - the midnight night shift ran Claude at any hour); now / idle = always"""
    if r["when"] != "at":
        return True
    lt = time.localtime(now or time.time())
    t, a, u = lt.tm_hour * 60 + lt.tm_min, _mins(r["at"]), _mins(r["until"])
    if a == u:
        return True
    return a <= t < u if a < u else (t >= a or t < u)


def window_key(r, now=None):
    """the window `now` is in (C3: a prompt's starts count per window): "at" - the date its window opened (after midnight in a window
    that opened the evening before: that evening's date); now / idle - the calendar day"""
    now = now or time.time()
    if r["when"] == "at" and _mins(r["at"]) > _mins(r["until"]):
        lt = time.localtime(now)
        if lt.tm_hour * 60 + lt.tm_min < _mins(r["until"]):
            now -= DAY
    return time.strftime("%Y-%m-%d", time.localtime(now))


def set_start(when=None, at=None, claude=None, swap=None, until=None):
    """change the start rule (any part of it) -> the new rule. at / until = "HH:MM" (24 h, the PC's own clock; no until = at + WINDOW_H).
    Turning the night shift off stops a run that is going (C5)"""
    if when is not None and when not in START_WHEN:
        raise SystemExit("start: now, at HH:MM [--until HH:MM] or idle")
    fix = {}
    for k, v in (("at", at), ("until", until)):
        if v is not None:
            m = _HHMM.fullmatch(str(v).strip())
            if not m:
                raise SystemExit(f"the {'start' if k == 'at' else 'end'} time is HH:MM on a 24-hour clock - 00:00 for midnight, 23:30, 06:00")
            fix[k] = f"{int(m.group(1)):02d}:{m.group(2)}"
    if when == "at" and "at" not in fix and not (state().get("start") or {}).get("at"):
        raise SystemExit("start at HH:MM - say which time (00:00 for midnight)")
    with _state_edit() as st:
        raw = dict(st.get("start") or {})
        if when is not None:
            raw["when"] = when
        if "at" in fix and "until" not in fix:           # (the review: an old --until equal to the new start made the window all day)
            raw.pop("until", None)
        raw.update(fix)
        if claude is not None:
            raw["claude"] = bool(claude)
        if claude and (raw.get("when") or "now") == "now":   # (the review: "while I sleep" with no start time ran Claude at any hour:
            raw["when"] = "at"                               #  the night shift works in a window - midnight, 8 h, unless said)
            raw["at"] = fix.get("at") or "00:00"   # (the review: never an old start time left from before `start now`)
            if "until" not in fix:
                raw.pop("until", None)
        if swap is not None:
            raw["swap"] = bool(swap)
        st["start"] = raw
        r = start_rule(st)
        if "until" in fix and r["until"] == r["at"]:   # (the review: an --until said alone too - nothing is saved)
            raise SystemExit("the end time must differ from the start time (no --until = 8 hours from the start)")
    if claude is False:
        night_stop("the member turned the night shift off")
    return r


def start_words(r=None):
    """the start rule in plain words (status, the page)"""
    r = r or start_rule()
    w = {"now": "as soon as the day allows", "at": f"between {r['at']} and {r['until']} (this PC's clock)",
         "idle": f"when the PC is free (no keyboard or mouse for {IDLE_MIN // 60} min, no video being made)"}[r["when"]]
    sw = "ON" if swap_on(r) else "on, not released yet" if r["swap"] else "off"
    return f"new videos start {w} · night shift (Claude works by itself): {'ON' if r['claude'] else 'off'} · title / thumbnail swap test: {sw}"


def user_idle_s():
    """seconds since the last keyboard or mouse input on this PC (Windows: GetLastInputInfo, macOS: the HID idle time) - None when it
    cannot be read (then only "no video being made" decides). A video playing or a presentation does not count: only keyboard and
    mouse (C18 - the words say exactly that)"""
    try:
        if os.name == "nt":
            import ctypes

            class _LII(ctypes.Structure):
                _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
            li = _LII(); li.cbSize = ctypes.sizeof(_LII)
            if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li)):
                return None
            return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0   # (the tick count wraps after 49 days)
        if sys.platform == "darwin":
            import subprocess
            out = subprocess.run(["ioreg", "-c", "IOHIDSystem"], capture_output=True, text=True, timeout=10).stdout
            m = re.search(r'"HIDIdleTime"\s*=\s*(\d+)', out)
            return int(m.group(1)) / 1e9 if m else None
    except Exception:                                   # noqa: BLE001 - never what stops a step
        return None
    return None


def start_ok(st=None, now=None):
    """may a NEW video start now under the member's start rule? -> (True, "") or (False, the plain-words why)"""
    r = start_rule(st)
    if r["when"] == "at":
        if not in_window(r, now):
            return False, (f"today's video starts between {r['at']} and {r['until']} (your start time - `python -m studio.autopilot start "
                           "now` starts videos as soon as the day allows)")
    elif r["when"] == "idle":
        if heavy_jobs() > 0:
            return False, "the next video starts when the PC is free (a video is being made on it right now)"
        idle = user_idle_s()
        if idle is not None and idle < IDLE_MIN:
            return False, f"the next video starts when the PC is free (no keyboard or mouse for {IDLE_MIN // 60} min)"
    return True, ""


def _keep_awake(on, who):
    """Windows: the PC stays awake while the calling thread holds it (a closed lid still sleeps) - the night run's watchdog thread and
    the studio loop while a video started at the member's time is made (C18). A Mac: one caffeinate while any caller holds it -
    `who` names the caller ("step" = every Autopilot step, ("night", pid) = a night run's watchdog), never its thread: every step
    runs in a new thread, so its id never let go (the review)"""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))
        except Exception:                              # noqa: BLE001
            pass
    elif sys.platform == "darwin":                     # (the review: a Mac kept nothing awake - caffeinate while a caller holds it)
        import subprocess
        with _CAFF_LOCK:
            (_CAFF_HOLD.add if on else _CAFF_HOLD.discard)(who)
            p = _CAFF.get("p")
            if _CAFF_HOLD and (p is None or p.poll() is not None):
                with contextlib.suppress(OSError):
                    _CAFF["p"] = subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())], stdin=subprocess.DEVNULL,
                                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            elif not _CAFF_HOLD and p is not None:
                with contextlib.suppress(OSError):
                    p.terminate()
                _CAFF.pop("p", None)


def _waits_window():
    """(the review) a start time is set and Autopilot is on: the PC is kept awake outside the window - the next window's video is
    always still to come (a window that does not cross midnight counts by calendar day: after the night's video its count stayed
    0 all evening, the PC slept and every other night was missed) - and inside it until its video starts (on a default sleep
    timer the midnight start never came)"""
    try:
        st = state()
        sr = start_rule(st)
        return sr["when"] == "at" and _loop_mode(st) is True and (not in_window(sr) or _quota(st)[0] > 0)
    except Exception:                                  # noqa: BLE001
        return False


def _night():
    return _j(NIGHT_J, {}) or {}


def _night_put(**kw):
    with JIO.locked(NIGHT_J):
        n = _night()
        n.update(kw)
        _w(NIGHT_J, n)
    return n


def _night_log(text):
    with contextlib.suppress(OSError):
        os.makedirs(D, exist_ok=True)
        with open(NIGHT_LOG, "a", encoding="utf-8", errors="replace") as fh:
            fh.write(f"===== {time.strftime('%Y-%m-%d %H:%M:%S')} {text}\n")


def _night_proc(n):
    """the night record's process, verified (C1) -> "own" (this studio started it: its Popen says it still runs), "verified" (an earlier
    studio's: alive AND started within PROC_SKEW_S of the record - Windows gives a dead process's id to a new one), None (gone, or a
    pid another program got meanwhile: never touched)"""
    pid = n.get("pid")
    if not pid:
        return None
    p = _NIGHT_P.get(int(pid))
    if p is not None:
        return "own" if p.poll() is None else None
    from studio.joblock import _alive
    if not _alive(int(pid)):
        return None
    t0 = _proc_started(int(pid))
    if t0 is None:                                     # (the review: alive, its start unreadable here - never cleared, never killed
        return "unverified"                            #  from here: the studio that started it stops it)
    return "verified" if abs(t0 - float(n.get("at") or 0)) <= PROC_SKEW_S else None


def _night_ended(n, rc=None, killed=False, why=""):
    """a night run is over: pid None + how it ended (its exit code, stopped or not), its job's record too (C1 / C3)"""
    jobs = dict(n.get("jobs") or {})
    j = dict(jobs.get(n.get("prompt") or "") or {})
    j.update(exit=rc, killed=bool(killed), ended=time.time())
    jobs[n.get("prompt") or ""] = j
    _night_put(pid=None, exit=rc, killed=bool(killed), ended=time.time(), jobs=jobs, stop_why=why or None)


def night_running():
    """the night shift's Claude run still going -> its record, or None. A gone process - or a pid the PC gave to another program - is
    cleared at once with its exit code (C1: the dead pid stayed in night.json forever)"""
    n = _night()
    if not n.get("pid"):
        return None
    if _night_proc(n):
        return n
    p = _NIGHT_P.pop(int(n["pid"]), None)
    _night_ended(n, p.poll() if p is not None else None)
    return None


def night_stop(why="stopped by the member"):
    """stop the night shift's run that is going - its whole process tree, only once its pid is verified (C1 / C5 / C12) -> a line"""
    n = _night()
    pr = _night_proc(n) if n.get("pid") else None
    if not pr:
        night_running()                                # (gone already: cleared with its exit)
        return "night shift: no Claude run is going"
    if pr == "unverified":                             # (the review: a console that cannot verify it asks the studio that started it)
        _night_put(stop_req=time.time(), stop_req_why=str(why)[:120])
        return "night shift: the studio is asked to stop Claude's run - it stops it within a minute"
    pid = int(n["pid"])
    from studio import headless as HL
    p = _NIGHT_P.pop(pid, None)
    import types
    HL._kill_tree(p if p is not None else types.SimpleNamespace(pid=pid, kill=lambda: None))
    _night_ended(n, None, killed=True, why=why)
    _night_log(f"night shift stopped ({why}) - it was on \"{n.get('prompt')}\"")
    return f"night shift: Claude's run on \"{n.get('prompt')}\" was stopped ({why})"


def _night_watch(p):
    """the watchdog of ONE night run (its own thread, holding the Popen): the PC kept awake while it works, the run stopped after
    NIGHT_MAX even when the studio's ticks stop (C12), its exit written the moment it ends (C1)"""
    import subprocess
    _keep_awake(True, ("night", p.pid))
    try:
        try:
            rc = p.wait(timeout=NIGHT_MAX)
            killed = False
        except subprocess.TimeoutExpired:
            from studio import headless as HL
            HL._kill_tree(p)
            rc, killed = None, True
        n = _night()
        if n.get("pid") == p.pid:
            _NIGHT_P.pop(p.pid, None)
            _night_ended(n, rc, killed=killed, why=f"still going after {NIGHT_MAX // 3600} h" if killed else "")
            if killed:
                _night_log(f"night shift stopped: still on \"{n.get('prompt')}\" after {NIGHT_MAX // 3600} h")
    except Exception:                                  # noqa: BLE001 - a watchdog never raises
        pass
    finally:
        _keep_awake(False, ("night", p.pid))


def _script_waiting(rq):
    from studio import scripter as SC
    q = SC._j(SC.D("requests", (rq.get("script_rid") or "-") + ".json")) or {}
    return q.get("status") == "waiting"


def _thumbs_waiting():
    """a thumbnail batch waits for Claude (apthumbs.pending - C4: the status line's text fed the trigger with the night shift's own line)"""
    try:
        from studio import apthumbs
        b = apthumbs.pending()
        return bool(b and b.get("status") == "waiting")
    except Exception:                                  # noqa: BLE001
        return False


def night_due(st=None):
    """the night shift's next job -> (the prompt for the member's Claude, why) or (None, why not - a why starting "night shift:" is
    said on the status line). It runs only when the member turned it on, their start rule's window / a free PC allows it NOW (C2),
    Autopilot is on (C5 - a paused one only finishes the video in the making's own script), no night run is going, the job did not
    run NIGHT_TRIES times or get stopped in this window (C3), Claude Code answered its last test prompt (C6), and something waits
    for the Claude console: the video in the making's script, a video to make ("make my autopilot videos" - never a swap: C7), the
    thumbnail check"""
    st = st if st is not None else state()
    r = start_rule(st)
    if not r["claude"]:
        return None, "night shift off"
    if r["when"] not in ("at", "idle"):                # (the review: never at any hour - it works in the start window or a free PC)
        return None, "night shift: it works in your start window - say start my videos at midnight (or when my PC is free)"
    if night_running():
        return None, "Claude is already working (night shift)"
    ok, why = start_ok(st)
    if not ok:
        return None, why
    rq = active_run()
    console_step = bool(rq and rq.get("stage") == "script" and not _scripts_auto(st, ask=False) and _script_waiting(rq))
    if _loop_mode(st) is not True and not console_step:
        return None, "Autopilot is paused or off - the night shift waits"
    if console_step:
        prompt, why = "process my script requests", "the video's script waits to be written"
    elif _loop_mode(st) is True and todo():
        prompt, why = "make my autopilot videos", "a video waits for the Claude console"
    elif _loop_mode(st) is True and _thumbs_waiting():
        prompt, why = "check my thumbnails", "the thumbnail check waits for Claude"
    else:
        return None, "nothing waits for Claude"
    n = _night()
    pr = n.get("probe") or {}
    if pr.get("ok") is False and time.time() - (pr.get("at") or 0) < NIGHT_PROBE_S:
        return None, ("night shift: Claude Code did not answer on this PC (not logged in?) - log in once (type claude in a terminal); it "
                      "asks again by itself")
    j = (n.get("jobs") or {}).get(prompt) or {}
    if j.get("window") == window_key(r) and (j.get("killed") or int(j.get("tries") or 0) >= NIGHT_TRIES):
        return None, (f"night shift: \"{prompt}\" ran {int(j.get('tries') or 0)} time(s) in this window"
                      + (" and was stopped" if j.get("killed") else "") + " - it waits for the next window")
    return prompt, why


def _settings_allow():
    """the studio's own allow rules (.claude/settings.json permissions.allow) - [] when unreadable"""
    with contextlib.suppress(OSError, ValueError, AttributeError):
        return list(((json.load(open(os.path.join(ROOT, ".claude", "settings.json"), encoding="utf-8")) or {}).get("permissions") or {})
                    .get("allow") or [])
    return []


def night_allow():
    """the night run's tools: the studio's own allow rules (.claude/settings.json - its python commands, ffmpeg, git reads, writing in
    projects / scripts / styles / library) minus NIGHT_REVOKE, + reading files (C16: bare tool names allowed any command and any file,
    unattended). Anything else is refused - nobody can answer a permission question at night"""
    rules = [x for x in _settings_allow() if not any(w in x for w in NIGHT_REVOKE)]
    return rules + ["Read", "Glob", "Grep", "TodoWrite", "WebSearch", "WebFetch", "Edit(script_lab/**)", "Write(script_lab/**)",
                    "Edit(projects/**)", "Write(projects/**)"]


def night_deny():
    """the night run's refusals: the protected files + git writes (NIGHT_DENY), git pull, and every standing allow rule NIGHT_REVOKE
    names - Claude Code also loads .claude/settings.json itself, so leaving them out of --allowedTools alone would not refuse them
    (C16); a pip rule is refused for any pip command of that python"""
    out = list(NIGHT_DENY) + ["Bash(git pull:*)", "PowerShell(git pull:*)"]
    for x in _settings_allow():
        if any(w in x for w in NIGHT_REVOKE):
            if "rona_license" in x:                       # (the review: CLAUDE.md's gate runs `rona_license.py check` first - only
                if re.search(r" rona_license\.py:\*\)$", x):   #  installing a licence is refused; check / checkin / device stay)
                    x = re.sub(r" rona_license\.py:\*\)$", " rona_license.py install:*)", x)
                elif " install" not in x:
                    continue
            x = re.sub(r" -m pip install[^:)]*:\*\)$", " -m pip:*)", x)
            if x not in out:
                out.append(x)
    return out


def _night_env():
    """the night run's environment: the member's own Claude login (never an API key) and none of the studio's keys - every name in .env
    is dropped too (C16: the unattended run never gets the member's voice / Gemini / proxy keys)"""
    drop = {"ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"}
    with contextlib.suppress(OSError):
        from studio import netproxy as NP
        for ln in open(NP.ENV_FILE, encoding="utf-8", errors="replace"):
            k = ln.split("=", 1)[0].strip()
            if "=" in ln and k and not k.startswith("#"):
                drop.add(k)
    return {k: v for k, v in os.environ.items() if k not in drop}


def night_start(prompt, why=""):
    """start the member's Claude Code by itself in the studio folder (their own login, never an API key): `claude -p <prompt>` with only
    the studio's own scoped tools (night_allow; night_deny: the protected files, an update, pip, a login refused - C16), after a fresh test prompt of that very command
    (C6), its words in library/autopilot/night.log, a watchdog thread holding it (C12). -> a status line"""
    import subprocess
    from studio import headless as HL
    x = HL.exe()
    if not x:
        return "night shift: Claude Code is not installed on this PC"
    try:
        HL.run("Reply with the word OK and nothing else.", timeout=120)
        _night_put(probe={"at": time.time(), "ok": True})
    except Exception as e:                             # noqa: BLE001 - not logged in / no answer: recorded, asked again in 6 h
        _night_put(probe={"at": time.time(), "ok": False, "why": str(e)[:160]})
        _night_log(f"night shift NOT started (\"{prompt}\"): Claude Code did not answer a test prompt - {str(e)[:160]}")
        return ("night shift: Claude Code did not answer on this PC (not logged in?) - log in once (type claude in a terminal); it asks "
                "again by itself")
    os.makedirs(D, exist_ok=True)
    _night_log(f"night shift: {prompt} ({why})")
    log = open(NIGHT_LOG, "a", encoding="utf-8", errors="replace")
    tok = os.urandom(16).hex()                         # (the review: the run carries its own token - its todo / night are its job's)
    p = subprocess.Popen([x, "-p", prompt, "--append-system-prompt", NIGHT_SYS, "--allowedTools", *night_allow(), "--disallowedTools",
                          *night_deny()], cwd=ROOT, env=dict(_night_env(), RONA_NIGHT_RUN=tok),
                         stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                         creationflags=0x08000000 if os.name == "nt" else 0, start_new_session=os.name != "nt")
    log.close()
    _NIGHT_P[p.pid] = p
    r, n = start_rule(), _night()
    jobs = dict(n.get("jobs") or {})
    j = dict(jobs.get(prompt) or {})
    if j.get("window") != window_key(r):
        j = {"window": window_key(r), "tries": 0}
    j.update(tries=int(j.get("tries") or 0) + 1, last=time.time(), exit=None, killed=False)
    jobs[prompt] = j
    runs_ = ([x_["run"] for x_ in todo()] if prompt == "make my autopilot videos" else
             [active_run()["id"]] if prompt == "process my script requests" and active_run() else [])
    _night_put(pid=p.pid, at=time.time(), prompt=prompt, why=why, runs=runs_, exit=None, killed=False, ended=None, jobs=jobs,
               stop_why=None, tok=tok, stop_req=None)
    threading.Thread(target=_night_watch, args=(p,), name="night-watchdog", daemon=True).start()
    return f"night shift: Claude started by itself - \"{prompt}\" ({why})"


def night_step(st=None):
    """the studio loop's night-shift part (in the studio only): a run past NIGHT_MAX (one an earlier studio started: no watchdog here)
    or one going while Autopilot is paused / off is stopped (C5); a due job starts Claude -> status lines"""
    st = st if st is not None else state()
    n = night_running()
    if n:
        if n.get("stop_req"):                          # (a console that could not verify it asked: its own studio stops it)
            _night_put(stop_req=None)
            return [night_stop(n.get("stop_req_why") or "stopped by the member")]
        if time.time() - (n.get("at") or 0) > NIGHT_MAX:
            return [night_stop(f"still going after {NIGHT_MAX // 3600} h - night.log says where")]
        if _loop_mode(st) is not True and n.get("prompt") != "process my script requests":
            return [night_stop("Autopilot was paused or turned off")]
        return []
    prompt, why = night_due(st)
    if prompt:
        return [night_start(prompt, why)]
    return [why] if why.startswith("night shift:") else []


def night_card():
    """the page's line while the night shift's Claude works (C12) -> {since, prompt} or None"""
    n = night_running()
    return {"since": n.get("at"), "prompt": n.get("prompt")} if n else None


def night_making(run_id):
    """the night shift's run that holds this video now -> since when (epoch s), or None (C12: the console's list and the page say
    "Claude's night shift is making it" instead of sending the member to make the same video)"""
    n = night_running()
    return n.get("at") if n and run_id in (n.get("runs") or []) and not _own_night_run(n) else None


def _own_night_run(n=None):
    """(the review) this process runs INSIDE the night shift's own Claude run - its token in RONA_NIGHT_RUN: its todo / night / swaps
    are its job's (never "the night shift is making it", never a swap, never a verdict marked told)"""
    t = os.environ.get("RONA_NIGHT_RUN")
    return bool(t) and t == (n if n is not None else _night()).get("tok")


def swap_due(rep=None, tr=None):
    """the swap test: long-form uploads 1-4 days old (by the CLOCK - C8: a stalled tracker froze their age) running under SWAP_X x the
    channel's normal at the same age (vs_normal first, the first day's x24 only when there is none - C9: a recovered upload kept its
    first-day number), never swapped -> [{id, title, x, age_d, alt_titles, run, yes}] (alt_titles = the run's own A/B variants;
    yes = the member said yes for THAT video - C14). Empty while the swap test is off (the owner's release switch + the member's
    setting) or the tracker's last read is older than 2x its rhythm"""
    if not swap_on():
        return []
    tr = tr or track_data()
    if tr.get("fetched") and time.time() - float(tr["fetched"]) > 2 * track_every():
        return []
    rep = rep or report()
    out = []
    for r in rep.get("rows") or []:
        if r.get("short") or not r.get("ts"):
            continue
        age = (time.time() - float(r["ts"])) / DAY
        if not SWAP_AGE[0] <= age <= SWAP_AGE[1]:
            continue
        v = (tr.get("videos") or {}).get(r["id"]) or {}
        if v.get("swaps"):
            continue
        x = r.get("vs_normal") if r.get("vs_normal") is not None else r.get("x24")
        if x is None or x >= SWAP_X:
            continue
        kit = (run_get(v["autopilot"]) or {}).get("kit") or {} if v.get("autopilot") else {}
        out.append({"id": r["id"], "title": r.get("title"), "x": x, "age_d": round(age, 1), "run": v.get("autopilot"),
                    "alt_titles": [t for t in kit.get("variants") or [] if t and t != r.get("title")][:2], "yes": bool(v.get("swap_yes"))})
    return out


def swap_yes(vid):
    """the member said yes to a new title + thumbnail for THAT upload (C14: never a change without it)"""
    p = _cf("track.json")
    with JIO.locked(p):
        tr = track_data(strict=True)
        v = (tr.get("videos") or {}).get(vid)
        if not v:
            raise SystemExit(f"{vid} is not one of the tracked uploads (python -m studio.autopilot report)")
        v["swap_yes"] = time.time()
        _w(p, tr)
    return v


def swaps():
    """the swap test's own list for the console and the page (C7: never in todo() - not a video for the Claude console, and no night
    run takes it): each due upload with what to do now - ask the member (no yes yet), or the change (their yes). The finished swaps'
    verdicts: swap_results(mark=True) - `todo` and `swap` show each once (C15)"""
    if _own_night_run():                               # (the review: never in a night-shift run)
        return []
    out = []
    try:
        for s in swap_due():
            ask = (f"\"{s['title']}\" is at {s['x']}x its normal after {s['age_d']} days - try a new title + thumbnail?")
            alt = s["alt_titles"][0] if s["alt_titles"] else None
            how = (f"ASK THE MEMBER FIRST: {ask} Their yes: `python -m studio.autopilot swap {s['id']} yes`" if not s["yes"] else
                   f"SWAP TEST (the member said yes): https://youtu.be/{s['id']} - in YouTube Studio change its title"
                   + (f" to \"{alt}\" (its own A/B variant)" if alt else " (write one in the shape of the channel's hits)")
                   + " and its thumbnail (a new one with the thumbnail tool), the youtube-post skill's \"Change a title / thumbnail\" steps "
                   f"(keep the first thumbnail's file); then `python -m studio.autopilot swap {s['id']} done --title \"<new title>\" --thumb`")
            out.append({"id": s["id"], "kind": "swap", "title": s["title"], "yes": s["yes"], "how": how})
    except Exception:                                  # noqa: BLE001 - the swap list never stops anything
        pass
    return out


def swap_done(vid, new_title=None, thumb=False, old_thumb=None):
    """record a swap the member's Claude made in YouTube Studio (title and / or thumbnail): the views and the snapshot's OWN time (C10),
    the lift over the channel's normal before it (C15), the first title and thumbnail kept for `swap <id> revert` (the kit's thumbnail
    for an Autopilot video, else the file the member gave)"""
    if not new_title and not thumb:
        raise SystemExit("say what changed: --title \"<the new title>\" and / or --thumb")
    rep = report()
    row = next((r for r in rep.get("rows") or [] if r.get("id") == vid), {})
    p = _cf("track.json")
    with JIO.locked(p):
        tr = track_data(strict=True)
        v = (tr.get("videos") or {}).get(vid)
        if not v:
            raise SystemExit(f"{vid} is not one of the tracked uploads (python -m studio.autopilot report)")
        snaps = sorted(v.get("snaps") or [])
        kit = (run_get(v["autopilot"]) or {}).get("kit") or {} if v.get("autopilot") else {}
        v.setdefault("swaps", []).append({"at": time.time(), "old_title": v.get("title"), "new_title": new_title, "thumb": bool(thumb),
                                          "views": snaps[-1][1] if snaps else None, "views_t": snaps[-1][0] if snaps else None,
                                          "x_before": row.get("vs_normal"), "age_h": ((snaps[-1][0] if snaps else time.time()) - float(row["ts"])) / 3600 if row.get("ts") else None,
                                          "old_thumb": old_thumb or kit.get("thumbnail") or None})
        if new_title:
            v["title"] = new_title
        _w(p, tr)
    return v["swaps"][-1]


def swap_revert(vid):
    """put the first title / thumbnail back (C15): the steps for the member's Claude + recorded -> {title, thumb, steps}"""
    p = _cf("track.json")
    with JIO.locked(p):
        tr = track_data(strict=True)
        v = (tr.get("videos") or {}).get(vid)
        if not v or not v.get("swaps"):
            raise SystemExit(f"{vid} has no swap to put back (python -m studio.autopilot swap)")
        s = v["swaps"][-1]
        if s.get("reverted"):
            raise SystemExit(f"{vid}'s first title / thumbnail is back already")
        s["reverted"] = time.time()
        if s.get("old_title"):
            v["title"] = s["old_title"]
        _w(p, tr)
    steps = (f"in YouTube Studio -> Content -> https://youtu.be/{vid} -> Details: the title back to \"{s.get('old_title')}\""
             + (f", the thumbnail back to the first one ({s['old_thumb']})" if s.get("thumb") and s.get("old_thumb") else
                ", the thumbnail back to the first one (ask the member for its file)" if s.get("thumb") else "") + " -> Save")
    return {"title": s.get("old_title"), "thumb": s.get("old_thumb"), "steps": steps}


def swap_results(tr=None, rep=None, mark=False):
    """each swap judged against the channel's NORMAL curve at the same ages (C15: views / hour fell by themselves as an upload ages, so
    "no better" was the usual verdict): the lift over normal in the 24 h before it vs the lift since it, the views counted from the
    snapshot's own time (C10) -> [{id, title, at, before, after, verdict, told}]. mark = each verdict shown once (the console / the bell)"""
    mark = mark and not _own_night_run()               # (the review: a night run never spends the member's one look at a verdict)
    tr = tr or track_data()
    cv = curve(tr, False)
    out, changed = [], False
    for v in (tr.get("videos") or {}).values():
        for s in v.get("swaps") or []:
            if s.get("reverted"):
                continue
            snaps = sorted(v.get("snaps") or [])
            t0, b1, h0 = s.get("views_t") or s["at"], s.get("views"), s.get("age_h")
            b0, _ = views_at(snaps, t0 - DAY, 12 * 3600)
            later = [x for x in snaps if x[0] > t0 + 3600]
            lift = lambda dv, h_a, h_b: (dv / (_normal_at(cv, h_b) - _normal_at(cv, h_a))   # noqa: E731
                                         if h_a and h_b and _normal_at(cv, h_a) is not None and _normal_at(cv, h_b) is not None
                                         and _normal_at(cv, h_b) > _normal_at(cv, h_a) else None)
            before = lift(b1 - b0, h0 - 24, h0) if b0 is not None and b1 is not None and h0 else None
            after = (lift(later[-1][1] - b1, h0, h0 + (later[-1][0] - t0) / 3600) if later and b1 is not None and h0 else None)
            if after is None or (later[-1][0] - t0) < 12 * 3600:
                verdict = "too early"
            elif before is None or before <= 0:
                verdict = "too few views before it to compare"
            elif after >= before * 1.1:
                verdict = "better - keep it"
            else:
                verdict = f"no better - put the first one back: python -m studio.autopilot swap {v['id']} revert"
            told = bool(s.get("told"))
            if mark and verdict != "too early" and not told:
                s["told"], changed = time.time(), True
            out.append({"id": v["id"], "title": v.get("title"), "at": s["at"], "before": before, "after": after, "verdict": verdict,
                        "told": told})
    if changed:
        p = _cf("track.json")
        with JIO.locked(p):
            tr2 = track_data(strict=True)
            for v in (tr2.get("videos") or {}).values():
                for s in v.get("swaps") or []:
                    hit = next((x for x in (tr.get("videos") or {}).get(v.get("id"), {}).get("swaps") or [] if x.get("at") == s.get("at")), {})
                    if hit.get("told") and not s.get("told"):
                        s["told"] = hit["told"]
            _w(p, tr2)
    return out


def _scripts_auto(st, ask=True):
    """is headless Claude (scripter auto mode) available? asked at most every 6 h (one tiny claude -p call, up to 90 s). ask=False =
    the last answer only (a making step, a kick after a save: never a claude call there)"""
    from studio import scripter as SC
    a = st.get("script_auto") or {}
    if ask and time.time() - (a.get("at") or 0) > SCRIPT_RECHECK:
        ok = SC.auto_ok()
        with _state_edit() as st:
            st["script_auto"] = {"ok": ok, "at": time.time()}
        return ok
    return bool(a.get("ok"))


def _run_script_request(rid_req, auto, in_server=True):
    """start the Script Reaper writer for one request: the page's own worker when this is the studio, else headless claude here.
    A console process (in_server False) never starts it: the thread would die with the process and leave the request on
    "Sonnet is writing" - the studio's loop (woken by kick()) starts it."""
    from studio import scripter as SC
    if not auto:
        return
    m = sys.modules.get("app.scripts_api")
    if m is not None:
        if not m.STATE.get("busy"):
            threading.Thread(target=m._run_auto, daemon=True, name="autopilot-script").start()
        return
    if not in_server:
        return
    t = _THREADS.get(rid_req)
    if t and t.is_alive():
        return
    t = threading.Thread(target=lambda: _quiet(SC.auto, rid_req), daemon=True, name=f"autopilot-script-{rid_req}")
    _THREADS[rid_req] = t; t.start()


def _quiet(f, *a):
    try:
        f(*a)
    except BaseException:
        pass


def _then_wake(f, *a):
    """a voice-over (its own thread in the studio): when it ends, the studio's loop takes the next step at once"""
    try:
        f(*a)
    except BaseException:
        pass
    finally:
        wake("voice-over finished")


STUDIO_DOES = ("next: {what} - the studio starts it within seconds (it runs only inside the studio, so keep the studio running: "
               "python -m app.open --pane)")


def _tag_request(rq, tag):
    """mark a Script Reaper request as Autopilot's (the run id, or "catalog"): its save moves Autopilot on at once (scripter.save ->
    after_save -> kick)"""
    from studio import scripter as SC
    rq["autopilot"] = tag
    SC._w(SC.D("requests", rq["id"] + ".json"), rq)
    return rq


def _stale_request(rq, auto):
    """an Autopilot request left on "running" without a save (a closed tab, a writer that stopped, a studio that stopped during
    `claude -p`) goes back to "waiting" after scripter.STALE_S (or at once when its auto-mode process is gone) -> True when put back"""
    from studio import scripter as SC
    if rq.get("status") != "running" or not SC.is_stale(rq):
        return False
    SC.requeue(rq["id"], "it was being written for a long time without being saved")
    return True


def _catalog(st, rep, ws, auto, in_server=True):
    """the channel's script format (once): a Script Reaper catalogue of its best upload (+ its top outliers), or of the niche's best
    winner when the channel is new -> st["catalog"] (None while it is being written). Link your channel (the winners carry "nfit"):
    that winner is one of the channel's OWN niche (NFIT_RANK 0 - the 03:10 review: it came from another niche's video); none yet
    = it waits (a Short: the built-in Shorts format once nothing waits for the own feed's read) - link_reason says why"""
    from studio import scripter as SC
    if st.get("catalog") and (st["catalog"].startswith("builtin:") or os.path.exists(SC._catalog_path(st["catalog"]))):
        return st["catalog"]
    rid = st.get("catalog_rid")
    if rid:
        rq = SC._j(SC.D("requests", rid + ".json")) or {}
        if rq.get("status") == "done" and (rq.get("result") or {}).get("catalog"):
            with _state_edit() as st:
                st["catalog"] = rq["result"]["catalog"]; st.pop("catalog_rid", None)
            return st["catalog"]
        if rq.get("status") == "error":
            with _state_edit() as st:
                st.pop("catalog_rid", None); st["catalog_error"] = rq.get("detail"); st["catalog_failed_at"] = time.time()
            return None
        if _stale_request(rq, auto):
            rq["status"] = "waiting"
        if rq.get("status") == "waiting":
            _run_script_request(rid, auto, in_server)
        return None
    if time.time() - (st.get("catalog_failed_at") or 0) < SCRIPT_RECHECK:     # a failed format is asked again after 6 h, never in a loop
        return None
    short = st.get("kind") == "shorts"
    ssid = _style_id(st.get("short_format")) if short else None
    if ssid:                                           # a saved short style IS the format: the built-in format of its engine + its notes
        from app import short_saved as SSV
        if SSV.problem(ssid):                          # deleted: tick() pauses with the reason (never a catalogue for a missing style)
            return None
        cat_ = "builtin:" + SSV.script_format(ssid)
        from_ = f"your saved short style '{(SSV._read(ssid) or {}).get('name') or ssid}'"
        with _state_edit() as st:
            st["catalog"], st["catalog_from"] = cat_, from_
        return st["catalog"]
    best = sorted([r for r in rep["rows"] if bool(r.get("short")) == short and (r.get("x") or 0) > 0], key=lambda r: -(r.get("x") or 0))
    link = (lambda vid: f"https://www.youtube.com/shorts/{vid}") if short else (lambda vid: f"https://youtu.be/{vid}")
    fcam = ""
    own_ws = [w for w in ws if not NFIT_RANK.get(w.get("nfit"), 0)]   # (Link: the channel's own niche only; no "nfit" = every winner)
    cid = (st.get("channel") or {}).get("cid")
    lj = _LINK_LAST.get((cid, short)) if _link_fit(cid) else None   # (Link: this step's niche_winners pass - its own feed's state)
    if len(best) >= 3:
        url, why_ = link(best[0]["id"]), "your best " + ("Short" if short else "upload")
    elif own_ws:                                       # a narrated winner's format first (a facecam creator's own talk is no faceless
        fd = faceless_data()                           # narration format); only facecam winners in the top: the best one, told faceless
        src = next((w for w in own_ws[:IDEA_TOP] if video_kind(w, fd) != "facecam"), own_ws[0])
        if video_kind(src, fd) == "facecam":
            fcam = (" - a FACECAM creator's video: learn its structure, hooks and pacing; the member's channel is FACELESS (narration + "
                    "footage, no host on camera), so its voice is a narrator's, never the creator's own talk or opinions")
        url, why_ = link(src["id"]), "the niche's best " + ("Short" if short else "winner") + f" (your channel has fewer than 3 {'Shorts' if short else 'uploads'})"
    elif short and not (lj.feed_wait if lj is not None else any(w.get("nfit") == "later" for w in ws)):   # no Short to learn
        #                                              from yet: the built-in Shorts format (the writer's playbook) - Link: not while
        #                                              its own feed's read is still to come (2026-11-23 review: "nothing to judge the
        #                                              niche by" - a read own feed of long-form videos, no Shorts uploads yet - waited
        #                                              for good: no Short was ever made, so the uploads that end it never came)
        with _state_edit() as st:
            st["catalog"] = "builtin:" + (st.get("short_format") if st.get("short_format") not in (None, "auto") else "fact")
            st["catalog_from"] = "the built-in Shorts format (no Shorts in your niche yet - add a competitor with Shorts in My feeds)"
        return st["catalog"]
    else:
        return None
    rq = _tag_request(SC.new("catalog", url=url, channel="3" if len(best) >= 3 else "", niche=(st.get("channel") or {}).get("name") or "",
                             notes=f"Channel Autopilot: the format of {why_}, for the member's own channel{fcam}",
                             own="1" if len(best) >= 3 else None), "catalog")   # (its own upload: never its fact-check yardstick)
    with _state_edit() as st:
        st["catalog_rid"] = rq["id"]; st["catalog_from"] = why_
    _run_script_request(rq["id"], auto, in_server)
    return None


def voice_made(r, meta=None):
    """the run's voice-over is made - ONE rule for the voice step and aplink `look` (the 22:58 review, low 1): voice.mp3 in the run's
    own voice (meta voice_pick), or the member's OWN recording of its script (scripter._own_recording: uploaded on the Script Reaper
    page - meta voice "uploaded" - or on the run's card): never spoken over"""
    from studio import scripter as SC
    if not r.get("sid"):
        return False
    meta = (SC._j(SC.D("scripts", r["sid"], "meta.json"), {}) or {}) if meta is None else meta
    return bool(os.path.exists(SC.D("scripts", r["sid"], "voice.mp3")) and meta.get("voice_pick") == r.get("voice")
                or SC._own_recording(r["sid"], meta))


def voice_speaking(r):
    """the run's voice-over is being spoken right now - ONE rule for the voice step and aplink `look` (the 22:58 review, low 2: the
    step counted 120 s, look 600 - in between look said "being spoken now" while the step started the OLD voice again): the run's
    own autopilot-voice thread here, or scripter._voice_busy (the page's voice thread; any process: a voice_status that moved in the
    last scripter.VOICE_FRESH_S)"""
    from studio import scripter as SC
    t = _THREADS.get(r.get("id"))
    return bool(t is not None and t.is_alive() and t.name.startswith("autopilot-voice")) or bool(r.get("sid") and SC._voice_busy(r["sid"]))


def advance(r, auto, in_server=False):
    """move a run on: a step that finished at once (the script was saved, the voice-over is there) goes straight to the next one"""
    for _ in range(4):
        was = r.get("stage")
        r = _step(r, auto, in_server)
        if r.get("stage") == was or r.get("stage") not in ACTIVE:
            return r
    return r


def _step(r, auto, in_server=False):
    """one step of a run (never blocks for long: the script / voice / render run in their own thread or job)"""
    from studio import scripter as SC
    st = state(strict=True)                            # (its format / style / voice drive the run: a refused read fails the step, never
    short = r.get("kind") == "shorts"                  # a step on an empty state - 2026-11-17)
    if r["stage"] == "script":
        if not r.get("script_rid"):
            ssid = _style_id(r.get("short_format")) if short else None
            if ssid:                                   # a saved short style: its format, beat map and measured length
                from app import short_saved as SSV
                err = SSV.problem(ssid, name=st.get("short_style_name"))
                if err:
                    return _fail(r, err)
                rec = SSV.copy_of(ssid) or {}
                r["style_copy"] = rec                  # the run carries the recipe: deleting the style mid-run never breaks it
                sec = (rec.get("length") or {}).get("seconds")
                a = {"catalog": st["catalog"], "topic": _topic(r["idea"]), "seconds": str(sec) if sec else "auto",
                     "notes": (r.get("brief", "") + " " + SSV.script_notes(ssid)).strip(), "format": SSV.script_format(ssid)}
                if not sec and ((rec.get("source") or {}).get("channel_url") or r.get("length_ref")):
                    a["ref"] = (rec.get("source") or {}).get("channel_url") or r.get("length_ref")
                rq = SC.new("write", **a)
                _log(r, f"Short script requested in your saved short style '{rec.get('name') or ssid}' "
                        f"({a['seconds']} s, format {a['format']}, its beat map)")
            elif short:                                # a Short: length measured from the niche's competitor outliers (seconds=auto)
                a = {"catalog": st["catalog"], "topic": _topic(r["idea"]), "seconds": "auto", "notes": r.get("brief", "")}
                if r.get("short_format") not in (None, "auto"):
                    a["format"] = r["short_format"]
                if r.get("length_ref"):
                    a["ref"] = r["length_ref"]
                rq = SC.new("write", **a)
                _log(r, f"Short script requested (length measured from {r.get('length_ref') or 'the format default - no competitor Shorts known'}, "
                        f"format {r.get('short_format') or 'auto'})")
            else:
                rq = SC.new("write", catalog=st["catalog"], topic=_topic(r["idea"]), minutes=str(r.get("minutes") or 10), notes=r.get("brief", ""))
                _log(r, f"script requested ({r.get('minutes')} min, format {st['catalog']})")
            _tag_request(rq, r["id"])
            r["script_rid"] = rq["id"]
            run_put(r)
        rq = SC._j(SC.D("requests", r["script_rid"] + ".json")) or {}
        if _stale_request(rq, auto):                   # left on "running" with no save: back in the queue, the card says so
            rq["status"] = "waiting"
            _log(r, "the script was being written for a long time without being saved - it is back in the queue")
            r["requeued_at"] = time.time()
        if rq.get("status") == "done" and (rq.get("result") or {}).get("script"):
            r["sid"] = rq["result"]["script"]
            md = SC._script_text(r["sid"])
            mp = SC.D("scripts", r["sid"], "meta.json")
            meta = SC._j(mp, {}, strict=True) or {}    # (2026-11-17: a refused read fails this step - never a kit / meta.json from nothing)
            r["kit"] = kit_from_short(md, meta) if short else kit_from_script(md)
            r["hook"] = (re.split(r"(?<=[.!?])\s", SC.narration(md).strip(), 1) or [""])[0][:200]
            if short:                                  # the Shorts engine speaks it itself in the member's voice (target.json / the
                with SC._edit(mp) as meta:             # request carry voice_pick): no separate voice-over here
                    meta["voice_pick"] = r["voice"]
                r["seconds"] = meta.get("seconds")
                r["stage"] = "render"; _log(r, f"Short script ready: {r['kit'].get('title')} ({meta.get('seconds') or '?'} s, "
                                               f"{meta.get('format') or 'auto'} format)")
            else:
                r["stage"] = "voice"; _log(r, f"script ready: {r['kit'].get('title')}")
        elif rq.get("status") == "error":
            return _fail(r, f"the script failed: {rq.get('detail')}")
        elif rq.get("status") == "waiting":
            _run_script_request(r["script_rid"], auto, in_server)
            again = time.time() - (r.get("requeued_at") or 0) < 3600
            r["detail"] = ("Claude writes the script (auto mode)" if auto else
                           ("the script was being written for a long time without being saved - it is back in the queue: " if again else
                            "waiting for the script: ")
                           + "say \"process my script requests\" in a Claude tab (or log in to Claude Code once so it runs by itself)")
        elif rq.get("status") == "running":            # a writer has it (a Claude tab / the background agent / auto mode)
            mins = int((time.time() - (rq.get("updated") or rq.get("created") or time.time())) // 60)
            r["detail"] = ("Claude is writing the script" + (f" ({mins} min so far)" if mins >= 2 else "")
                           + (f" - the last save did not work: {rq['save_error'][:120]}" if rq.get("save_error") else "")
                           + " - the voice-over starts by itself as soon as it is saved")
        return run_put(r)
    if r["stage"] == "voice":
        if not os.path.isfile(SC.D("scripts", r["sid"], "script.md")):   # removed on the Script Reaper page: no voice-over loop
            return _fail(r, f"its script was removed from the Script Reaper page (in Claude: python -m studio.scripter "
                            f"restore-script {r['sid']} brings it back, then Try again)")
        meta = SC._j(SC.D("scripts", r["sid"], "meta.json"), {}) or {}
        if voice_made(r, meta):                        # (the member's own recording too: never spoken over)
            page = meta.get("voice") == "uploaded" and meta.get("voice_pick") != OWN    # (uploaded on the Script Reaper page)
            r["stage"] = "render"
            _log(r, "voice-over ready (" + ("your own recording, uploaded on the Script Reaper page" if page else
                                            meta.get("voice_label") or r["voice"]) + ")")
            return run_put(r)
        if r["voice"] == OWN:                          # the member reads the script and uploads it on the card (add_voice)
            r["detail"] = "waiting for YOUR voice-over: read the script out loud and upload it on this card"
            return run_put(r)
        if voice_speaking(r):                          # this process or another one speaks it right now: never a 2nd one
            r["detail"] = "voice-over: " + (meta.get("voice_status") or "speaking")
            return run_put(r)
        if meta.get("voice_error") and r.get("voice_tries", 0) >= 1:
            return _fail(r, f"the voice-over failed: {meta['voice_error']}")
        if not voice_ok(r["voice"]):                   # a voice list that failed to load for a moment never fails the video: it waits
            r["detail"] = NEED_VOICE; return run_put(r)
        if not in_server:                              # only the studio makes it: a console step ends at once and would take the
            r["detail"] = STUDIO_DOES.format(what="the voice-over")      # voice-over with it (nothing recorded, started again and again)
            return run_put(r)
        if heavy_jobs() >= MAX_HEAVY:
            r["detail"] = f"waiting: {MAX_HEAVY} heavy jobs already run on this PC"; return run_put(r)
        r["voice_tries"] = r.get("voice_tries", 0) + 1
        t = threading.Thread(target=_then_wake, args=(SC.voice, r["sid"], r["voice"]), daemon=True, name=f"autopilot-voice-{r['id']}")
        _THREADS[r["id"]] = t; t.start()
        vn = OWN_NAME if r["voice"] == OWN else next((v["name"] for v in my_voices() if v["id"] == r["voice"]), r["voice"])
        _log(r, f"voice-over started in {vn}")         # (the RUN's own voice: aplink look may have switched the state's since)
        return run_put(r)
    if r["stage"] == "render":
        from app import jobs
        if not r.get("slug"):
            if heavy_jobs() >= MAX_HEAVY:
                r["detail"] = f"waiting: {MAX_HEAVY} heavy jobs already run on this PC"; return run_put(r)
            why = _drawn_why(r.get("style")) if r.get("render") == "page" and not short else ""
            if why:                                    # (2026-11-15 check) a member's style from a drawn channel nobody decided (measured
                r["render"] = "claude"                 # after setup): never the automatic planner - the console asks the member once
                _log(r, f"{why} - Autopilot hands this video to the Claude console")
            held = _renderer_gate(r, short)            # (2026-11-23) a renderer being repaired: wait for it, never a failed run
            if held is not None:
                return held
            try:
                j = (_stickman_request(r, st) if str(r.get("style") or "").startswith("stickman:")
                     else SC.to_video(r["sid"], r["style"], (r.get("kit") or {}).get("title")))
            except SystemExit as e:
                return _fail(r, f"could not send it to the editor: {e}")
            r["slug"], r["job_id"] = j["slug"], j.get("id")       # a fact / story / list Short is a plain project (no job.json)
            _attach_short_style(r, j)
            _mark_sfx(r, j)
            if r.get("lanes_tip") and j.get("id"):    # (2026-11-28) no download proxy: the time 2 lanes would save goes WITH its
                j["lanes_tip"] = r["lanes_tip"]       # request (its card in My videos - saved by _hand_over)
            if j.get("id"):
                _hand_over(r, j, in_server)
            else:
                _w(os.path.join(jobs.PROJ, j["slug"], "autopilot.json"), {"run": r["id"], "kit": r.get("kit"), "voice": r["voice"]})
            _log(r, f"render requested in {st.get('style_name') or r['style']} ({'the studio renders it' if r['render'] == 'page' else 'waits for the Claude console'})")
            return run_put(r)
        jp = os.path.join(jobs.PROJ, r["slug"], "job.json")
        j = jobs.load_json(jp, {}) or {}
        if short and not j.get("video"):               # a Short the console finished: its sound-passed file (or `done <run> <video>`)
            got = _short_out(r["slug"], r.get("created") or 0)
            if got:
                j = dict(j, status="done", video=got)
            elif not j:
                r["detail"] = "waiting for the Claude console: say \"make my autopilot videos\" (" + SHORTS_BY_HAND.split(":")[0] + ")"
                return run_put(r)
        mem = jobs.JOBS.get(r.get("job_id")) if in_server else None
        if mem and (mem.get("options") or {}).get("runner") == "autopilot" and mem.get("status"):
            if mem.get("status") in ("error", "cancelled") and j.get("status") == "interrupted":
                jobs.JOBS[r["job_id"]] = j             # (2026-11-15) a Try again from the console resumed it on disk: that wins
            else:
                j = mem                                # this server runs it: memory is the truth (job.json is saved per stage; a
            #                                            request a studio restart cut off is "interrupted" here -> resumed below)
        if j.get("status") == "done" and j.get("video"):
            r.pop("resume", None)                      # (a Try again on a finished render: done with - 2026-11-15 review)
            if r["render"] == "page":                  # the studio rendered it with its automatic sounds off: the sound pass comes next
                r["video_raw"] = j["video"]; r["stage"] = "sound"; _log(r, "render done - sound pass next")
            else:                                      # the Claude console ran its own sound pass (the sound-design skill: every video)
                why = _cards_problem(r, j["video"])    # (2026-11-23: never ready with a dark text card where footage should be)
                if why:
                    return _fail(r, why)
                r["video"] = j["video"]; _ready_now(r); _real_chapters(r)
                _log(r, "ready to download")
        elif j.get("status") in ("error", "cancelled"):
            err_ = str(j.get('error') or j.get('status'))
            return _fail(r, f"the render stopped: {err_}", keep=640 if "RENDERER:" in err_ else 400)   # (a renderer line: whole)
        elif j.get("status") in ("interrupted", "waiting") and r["render"] == "page" and in_server:
            how = r.pop("resume", None)                # (Try again on its own project: _resume)
            if j.get("status") == "waiting":           # (read before _enqueue makes it "queued")
                msg = "the studio renders it now"
            elif not how:
                msg = "render resumed after a studio restart"
            elif ((j.get("stages") or {}).get("fetch") or {}).get("status") == "done":
                msg = "render resumed - Try again carries on with its plan and footage"
            else:                                      # (2026-12-01: a footage step that stopped too; 2026-12-02 review: the
                msg = ("render resumed - Try again carries on with its plan: "   # words follow the shots it found - none yet too)
                       + _search_words(_shots_found(r["slug"])))
            _enqueue(j)                                # made by a console tick, or cut off by a studio restart (done stages are skipped)
            _log(r, msg)
        else:
            stg = (j.get("stages") or {}).get(j.get("stage") or "", {})
            r["detail"] = (f"render: {stg.get('label') or j.get('stage') or j.get('status')} {stg.get('pct') or 0}%"
                           + (f" - {stg['detail']}" if stg.get("detail") else "")) if j.get("status") != "waiting" else \
                ("waiting for the Claude console: say \"make my autopilot videos\"" if r["render"] == "claude" else "queued")
        return run_put(r)
    if r["stage"] == "sound":
        return _sound_step(r, in_server)
    return r


_SOUND = {}                          # run id -> {"out": path} | {"error": text} from the sound thread (this process)


def sound_pass(slug, video, no_sfx=False):
    """`python -m studio.sounddesign auto <slug> <video>` (rule-based cues -> check -> mix at -14 LUFS) -> the <video>_sd.mp4 path.
    no_sfx (the member chose "Without sound effects") adds --no-sfx: voice + music only, still mastered to -14 LUFS.
    A render built WITH the engine's own sounds (a page job without options.sound_pass - app.jobs.env turns them off for every
    Autopilot request now): auto finds them on the part pages and mixes voice + music only, never a 2nd layer (it says why in
    sound/cues.json - _engine_kept - and the ready card says it too).
    Its own process: a crash or a long mix never touches the studio; the log goes to projects/<slug>/sound/autopilot_sound.log."""
    import subprocess
    from app import jobs
    out = os.path.splitext(video)[0] + "_sd.mp4"
    os.makedirs(os.path.join(jobs.PROJ, slug, "sound"), exist_ok=True)
    lp = os.path.join(jobs.PROJ, slug, "sound", "autopilot_sound.log")
    with open(lp, "w", encoding="utf-8") as lf:
        p = subprocess.run([sys.executable, "-m", "studio.sounddesign", "auto", slug, video] + (["--no-sfx"] if no_sfx else []),
                           cwd=ROOT, env=jobs.env(), stdout=lf,
                           stderr=subprocess.STDOUT, timeout=SOUND_TIMEOUT, creationflags=0x08000000 if os.name == "nt" else 0)
    if p.returncode or not os.path.isfile(out):
        tail = [l.strip() for l in open(lp, encoding="utf-8", errors="replace").read().splitlines() if l.strip()][-2:]
        raise RuntimeError(" / ".join(tail)[:300] or f"the sound pass stopped (exit {p.returncode})")
    return out


def _real_chapters(r):
    """a long video that is ready: its kit description's chapter lines get the times of the REAL voice-over (studio.chapters - the
    script's chapter times are the writer's guess: 1:53 written was 1:57 spoken); a Short / no chapters: the kit stays as it was"""
    if r.get("kind") == "shorts" or not r.get("slug") or not (r.get("kit") or {}).get("description"):
        return
    try:
        from studio import chapters as CH
        c = CH.write(r["slug"], say=lambda *_: None)
        if c.get("text"):
            r["kit"]["description"] = CH.into_description(r["kit"]["description"], c["text"])[:4900]
            _log(r, f"chapters timed on the voice-over ({len(c['chapters'])})")
    except (Exception, SystemExit) as e:
        _log(r, f"chapters: kept the script's ({str(e)[:120]})")


def _ready_now(r):
    """the run is ready (again) now: stage "ready", ready_at = now. A run that was ready before (the Claude console remade its video
    and finished it again with `done`) keeps its FIRST ready time in ready_first (2026-11-23 review: Post on YouTube's upload setting
    took such a video, ready before the member turned the setting on, for a new one and queued it with no yes - videopost.queue)"""
    t = r.get("ready_at")
    if isinstance(t, (int, float)) and not isinstance(t, bool) and "ready_first" not in r:
        r["ready_first"] = t
    r["stage"] = "ready"; r["ready_at"] = time.time()
    _TT_DUE.add(r.get("id"))                            # (video-time item 13: its time table, once the run is saved - run_put)


def _cards_problem(r, video):
    """(2026-11-23, the owner's yacht video: 34 shots showed a dark card with the planner's search note on it) the final card gate
    (studio/cardgate.py) on a video about to be ready -> why it is not ready, or None. The check itself failing never holds a video"""
    slug = r.get("slug")
    try:
        from studio import cardgate as CG
        v = CG.verdict(slug, video) if slug else None
    except Exception:                                    # noqa: BLE001
        return None
    if not v or not v["hard"]:
        return None
    n = len({i for x in v["hard"] if not str(x.get("why", "")).startswith("stale") for i in (x.get("ids") or [x.get("id")])
             if i is not None})
    return (f"not ready - {n} shot{'s' if n != 1 else ''} show{'s' if n == 1 else ''} a text card where footage should be (Claude: "
            f"python -m studio.cardgate {slug})" if n else
            f"not ready - the video file was made from an older render (Claude: python -m studio.cardgate {slug})")


def _ready(r, video, msg):
    why = _cards_problem(r, video)                       # (2026-11-23: never ready with a dark text card where footage should be)
    if why:
        return _fail(r, why)
    r["video"] = video; _ready_now(r); r.pop("detail", None)
    _real_chapters(r)
    _log(r, msg)
    return run_put(r)


def _engine_kept(slug):
    """the sound pass found the engine's own effects in the render (built without RONA_NO_AUTO_SFX=1) and mixed voice + music only:
    the reason it wrote in sound/cues.json, or None"""
    from app import jobs
    try:
        d = json.load(open(os.path.join(jobs.PROJ, slug, "sound", "cues.json"), encoding="utf-8"))
        why = str(((d.get("auto") or {}) if isinstance(d, dict) else {}).get("no_sfx") or "")
    except (OSError, ValueError):
        return None
    return why if why.startswith("the render already has") else None


def _sound_step(r, in_server=True):
    """page renders: the automatic sound pass (studio.sounddesign auto) on the rendered video -> the ready card gets <video>_sd.mp4.
    A pass that fails twice never blocks the video: the raw render is delivered and its card says why. Started only in the studio
    (a console step would end and leave it unrecorded)."""
    from app import jobs
    raw = os.path.normpath(os.path.join(jobs.PROJ, r["video_raw"]))     # job paths use "/": one path style on Windows
    sd = os.path.splitext(raw)[0] + "_sd.mp4"
    rel = lambda p: os.path.relpath(p, jobs.PROJ).replace(os.sep, "/")
    nos = r.get("sfx") is False                          # the member chose "Without sound effects": voice + music, -14 LUFS
    if os.path.isfile(sd) and os.path.isfile(raw) and os.path.getmtime(sd) >= os.path.getmtime(raw):
        _SOUND.pop(r["id"], None); r.pop("sound_error", None)
        return _ready(r, rel(sd), "final mix done (voice + music at -14 LUFS, no sound effects - your choice) - ready to download" if nos
                      else "final mix done: the render already had the studio's own sound effects, so it keeps its own sound as it "
                           "is + the music (no second layer, no doubled sounds), -14 LUFS - ready to download" if _engine_kept(r["slug"])
                      else "sound pass done (sound effects + music bed at -14 LUFS) - ready to download")
    t = _THREADS.get(r["id"])
    if t and t.is_alive():
        r["detail"] = ("final mix: your voice + the music at YouTube loudness (no sound effects - your choice)" if nos
                       else "sound pass: placing the sound effects and the music bed under your voice")
        return run_put(r)
    res = _SOUND.pop(r["id"], None) or {}
    if res.get("error"):
        r["sound_error"] = res["error"]; _log(r, f"sound pass failed: {res['error']}")
    if not os.path.isfile(raw):
        return _fail(r, f"the rendered video is missing ({r['video_raw']})")
    if r.get("sound_tries", 0) >= SOUND_TRIES:
        return _ready(r, r["video_raw"], f"ready WITHOUT the sound pass ({r.get('sound_error') or 'it did not finish'})")
    if not in_server:
        r["detail"] = STUDIO_DOES.format(what="the final mix" if nos else "the sound pass")
        return run_put(r)
    r["sound_tries"] = r.get("sound_tries", 0) + 1

    def go(rid=r["id"], slug=r["slug"]):
        try:
            _SOUND[rid] = {"out": sound_pass(slug, raw, no_sfx=True) if nos else sound_pass(slug, raw)}
        except BaseException as e:                       # SystemExit included: sounddesign stops with plain-words messages
            _SOUND[rid] = {"error": str(e)[:300] or type(e).__name__}
        finally:
            wake("sound pass finished")                  # the ready card at once, not at the next loop step
    t = threading.Thread(target=go, daemon=True, name=f"autopilot-sound-{r['id']}")
    _THREADS[r["id"]] = t; t.start()
    r["detail"] = "final mix started (no sound effects)" if nos else "sound pass started"
    _log(r, f"{'final mix (no sound effects)' if nos else 'sound pass'} started (try {r['sound_tries']})")
    return run_put(r)


def _attach_short_style(r, j):
    """a Short in one of the member's saved short styles: the recipe goes WITH the project - a Shorts Studio request gets
    options.short_style (`app.shorts_req show` prints the SAVED STYLE block), a plain shorts project gets target.json "short_style",
    style.json and the style's look in shorts.json (app.shorts_req apply-style)"""
    ssid = _style_id(r.get("short_format")) if r.get("kind") == "shorts" else None
    if not ssid or not (j or {}).get("slug"):
        return
    from app import short_saved as SSV, jobs
    rec = r.get("style_copy") or SSV.copy_of(ssid)
    name = (SSV._read(ssid) or {}).get("name") or (rec or {}).get("name") or ssid
    SSV.keep_copy(j["slug"], ssid, rec)                # projects/<slug>/style.json: the recipe survives a delete of the style
    if j.get("id"):                                    # saved with the request by _hand_over (jobs.save)
        o = j.setdefault("options", {})
        o.update(short_style=ssid, short_style_name=name, style_name="My style · " + name)
        _log(r, f"in your saved short style '{name}' (the console follows its recipe)")
        return
    pd = os.path.join(jobs.PROJ, j["slug"])
    tp = os.path.join(pd, "target.json")
    with JIO.locked(tp):                               # (2026-11-17: read strictly under its lock - never a target.json from nothing)
        tj = _j(tp, {}, strict=True) or {}
        tj.update(short_style=ssid, short_style_name=name)
        _w(tp, tj)
    try:
        SSV.apply(j["slug"], ssid, quiet=True)
        _log(r, f"in your saved short style '{name}': its look is in shorts.json, the recipe in style.json")
    except (SystemExit, Exception) as e:
        _log(r, f"the saved short style could not be applied ({str(e)[:160]}) - the console applies it by hand")


def _short_out(slug, since):
    """the finished Short in projects/<slug>/out (made after the run started): short_sd.mp4 (the sound pass done) first"""
    from app import jobs
    for sub in (slug, slug + "_1"):                    # Shorts Studio makes <slug>_1 for its one short
        for f in ("short_sd.mp4", "video_sd.mp4"):
            p = os.path.join(jobs.PROJ, sub, "out", f)
            if os.path.isfile(p) and os.path.getmtime(p) >= since - 60:
                return f"{sub}/out/{f}"
    return None


def done(rid, video):
    """the Claude console finished a run's video by hand (a Short or a "claude" render): `python -m studio.autopilot done <run> <mp4>`"""
    from app import jobs
    p = os.path.normpath(os.path.join(jobs.PROJ, video) if not os.path.isabs(video) else video)
    if not p.startswith(os.path.normpath(jobs.PROJ) + os.sep) or not os.path.isfile(p):
        raise SystemExit(f"{video} is not a video file inside projects/")
    with _Lock(MAKE_LOCK, wait=30, stale=600):         # never beside a making step that writes the same run
        r = run_get(rid)
        if not r:
            raise SystemExit(f"no Autopilot run {rid} (python -m studio.autopilot runs)")
        why = _cards_problem(r, p)                     # (2026-11-23: never ready with a dark text card where footage should be)
        if why:
            raise SystemExit(f"{rid} is {why}")
        r["video"] = os.path.relpath(p, jobs.PROJ).replace(os.sep, "/"); _ready_now(r)   # (remade: its first ready time stays)
        r.pop("error", None); _real_chapters(r)
        _log(r, "ready to download (finished in the Claude console)")
        return run_put(r)


def todo():
    """what waits for the Claude console ("make my autopilot videos"): [{run, kind, slug, what to do}]"""
    out = []
    for r in runs():
        if r.get("stage") != "render" or r.get("render") != "claude" or not r.get("slug"):
            continue
        ssid = _style_id(r.get("short_format")) if r.get("kind") == "shorts" else None
        if r.get("kind") == "shorts":
            how = (f"a Short: run the Shorts engine on projects/{r['slug']} (script.txt + target.json are ready, the voice is "
                   f"{r.get('voice')}: `python -m studio.shorts voice {r['slug']}` speaks it in that voice) - footage, shorts.json, make, "
                   f"the sound pass -> out/short_sd.mp4, then `python -m studio.autopilot done {r['id']} {r['slug']}/out/short_sd.mp4`"
                   if not r.get("job_id") else f"a Shorts request: `python -m app.shorts_req show {r['slug']}` (or app.stickman_req) and make it; "
                   f"finish with its `done` (Autopilot sees it)")
            if ssid:
                kind_ = (_j(os.path.join(PROJ, r["slug"], "job.json"), {}) or {}).get("kind") if r.get("job_id") else None
                if kind_ == "stickman":                # a stickman-engine style: a Stickman Studio request, the project IS projects/<slug>
                    how = (f"a Stickman Studio request: `python -m app.stickman_req show {r['slug']}` (it prints the SAVED STYLE block), build "
                           f"projects/{r['slug']}/scene.json, `python -m app.shorts_req apply-style {r['slug']} {ssid}` merges the look; finish "
                           f"with `python -m app.stickman_req done {r['slug']}` (Autopilot sees it)")
                how = (f"IN THE MEMBER'S SAVED SHORT STYLE ({ssid}): follow its recipe - `python -m app.shorts_req style {ssid}` (beat map, "
                       "pace, look, devices, sound" + ("" if kind_ == "stickman" else "; `show` prints it as the SAVED STYLE block, "
                                                       f"`apply-style {r['slug']}_N` writes the look" if r.get("job_id") else
                                                       f"; projects/{r['slug']}/style.json, the look is already in shorts.json - "
                                                       f"`python -m app.shorts_req apply-style {r['slug']}` again after a new `new`")
                       + "); never re-run `reverse` on its reference. Then " + how)
        elif str(r.get("style") or "").startswith("stickman:"):
            how = (f"a long-form stickman video (16:9): `python -m app.stickman_req show {r['slug']}` - the voice-over is ready in "
                   f"audio/own_voice.mp3 (+ own_voice.words.json): build scene.json on it (never re-voice), render, sound pass, then "
                   f"`python -m app.stickman_req done {r['slug']}` (Autopilot sees it)")
        else:
            how = f"a long video: `python -m app.status show {r['slug']}`, the normal process, finish with `python -m app.status done ...`"
        if r.get("sfx") is False:                      # the member chose "Without sound effects" (the request's SOUND block says it too)
            how += (" | NO SOUND EFFECTS (the member's choice): render with RONA_NO_AUTO_SFX=1, no sound agents / brief / gaps, and instead of "
                    "the sound pass finish with `python -m studio.sounddesign auto <slug> <rendered.mp4> --no-sfx` (-> <video>_sd.mp4: voice + "
                    "music, -14 LUFS)")
        nm = night_making(r["id"])
        if nm:                                         # (C12: the night shift's Claude is on it - never "make it" a second time)
            how = (f"Claude's night shift is making it (since {time.strftime('%H:%M', time.localtime(nm))}) - leave it to it, or "
                   "`python -m studio.autopilot night stop` first and make it here")
        out.append({"run": r["id"], "kind": r.get("kind") or "long", "slug": r["slug"], "title": (r.get("kit") or {}).get("title"), "how": how,
                    **({"night": nm} if nm else {})})
    return out


def _hand_over(r, j, in_server):
    """the request made by scripter.to_video: page mode = the studio's own pipeline runs it now with auto approve (no review step);
    claude mode = it waits in My videos for the Claude console (options.autopilot marks it)"""
    from app import jobs
    o = j.setdefault("options", {})
    o["autopilot"] = r["id"]
    if r["render"] == "page":
        o["sound_pass"] = True                           # app.jobs builds it with RONA_NO_AUTO_SFX=1: Autopilot's sound pass adds the sounds
    if r["render"] == "page" and in_server:
        _enqueue(j)
    else:
        if r["render"] == "page":                        # a console tick: the studio page picks it up when it runs (status waiting),
            o["runner"] = "autopilot"                    # never listed for the Claude console (app.status list shows runner "claude")
        jobs.save(j)


def _enqueue(j):
    """the studio's own pipeline (app.jobs: plan, footage, AI check, build, render, join) runs this request, auto approved"""
    from app import jobs
    j = jobs.JOBS.get(j["id"]) or j
    o = j.setdefault("options", {})
    o.update(auto_approve=True, runner="autopilot", sound_pass=True)
    jobs.JOBS[j["id"]] = j
    jobs.RT.setdefault(j["id"], {"review": threading.Event()})
    jobs.save(j)
    if j["id"] not in jobs.QUEUE:
        jobs.enqueue(j["id"])


def _fail(r, why, keep=400):
    r["stage"] = "error"; r["error"] = str(why)[:keep]; _log(r, f"ERROR: {why}")
    return run_put(r)


def retry(rid):
    with _Lock(MAKE_LOCK, wait=30, stale=600):         # never beside a making step (it could start another video meanwhile)
        return _retry(rid)


def _retry(rid):
    r = run_get(rid)
    if not r or r.get("stage") != "error":
        raise SystemExit("only a failed video can be retried")
    if r.get("sid"):                                   # its script was removed on the Script Reaper page after it failed
        from studio import scripter as SC
        if not os.path.isfile(SC.D("scripts", r["sid"], "script.md")):
            raise SystemExit(f"the script of this video was removed from the Script Reaper page - bring it back first (in Claude: "
                             f"python -m studio.scripter restore-script {r['sid']}), or dismiss this video")
    rend = "RENDERER:" in str(r.get("error") or "")     # a renderer failure (the whole error: _stopped_at keeps 400 characters)
    if rend:                                            # (2026-11-27) the member's own Try again of a run a failed renderer
        RR = _renderer()                                   # repair stopped: that repair is tried once more NOW - never held back by
        try:                                               # RETRY_S (a click is no loop); the render step then waits for it
            if RR is not None:
                RR.ensure(why=f"autopilot retry {rid}", retry="now")
        except Exception:                                  # noqa: BLE001 - never stops a Try again
            pass
    r["stage"] = ("script" if not r.get("sid") else "render" if r.get("slug") or r.get("kind") == "shorts" else "voice")
    if r["stage"] == "script":
        r.pop("script_rid", None)
    sig = _stopped_at(r) if r["stage"] == "render" else None
    # (2026-11-27 review) never after a renderer failure: it is never its plan's - starting over only threw away a project that was
    # ready to render (a new plan + all its footage again); its Try again carries on and the render step waits for the repair
    over = _start_over(r, sig) if sig and not rend else ""   # (2026-11-15, 2nd review) carrying on stopped the same way again: start over
    kept = r["stage"] == "render" and not over and _resume(r)   # (2026-11-15, 2026-12-01) its project's plan is done: it carries on there
    if r["stage"] == "render":                         # (a footage step that stopped too: it goes on from the shots it found)
        if not kept:                                   # (the project is gone / its plan never finished: SC.to_video makes a new one)
            r.pop("slug", None); r.pop("job_id", None)
        r.pop("video_raw", None); r.pop("sound_tries", None); r.pop("sound_error", None)
    if kept:
        r["resume"] = "retry"                          # (the step that re-enqueues it says why)
        if not rend:                                   # (a renderer failure's Try again leaves it as it was: the plan's own count)
            r["resumed"] = _resumed(r.get("resumed") or {}, sig, r.get("job_id"))   # (what it carried on from: the next one compares it)
    else:
        r.pop("resumed", None)                         # (a new project: its own Try agains)
    r.pop("error", None); r["voice_tries"] = 0; r["day"] = _today()
    _log(r, f"retry - it carries on with its project {r['slug']}: {_kept_words(r)}" if kept else
            f"retry - it starts over with a new plan and new footage: {over}" if over else "retry")
    return run_put(r)


def _shots_found(slug):
    """how many shots of a project's plan have their footage on disk (sources.json: a file that is there; plan cards need none)"""
    from app import jobs
    pd = os.path.join(jobs.PROJ, slug)
    plan = jobs.load_json(os.path.join(pd, "plan.json"), {})
    reg = jobs.load_json(os.path.join(pd, "sources.json"), {})
    if not isinstance(plan, dict) or not isinstance(reg, dict):
        return 0
    ids = {str(s.get("id")) for s in plan.get("shots") or [] if isinstance(s, dict) and s.get("kind") != "card"}
    return sum(1 for k, e in reg.items() if k in ids and isinstance(e, dict) and e.get("file")
               and os.path.isfile(os.path.join(pd, str(e["file"]))))


def _kept_words(r):
    """what a Try again that carries on keeps (the run's log - the card shows it): its plan and footage when its footage step was
    done, else its plan and the shots its footage step found before it stopped (2026-12-01: studio.fetch goes on from them)"""
    from app import jobs
    j = jobs.load_json(os.path.join(jobs.PROJ, r["slug"], "job.json"), {})
    stg = j.get("stages") if isinstance(j, dict) and isinstance(j.get("stages"), dict) else {}
    if (stg.get("fetch") or {}).get("status") == "done":
        return "its plan and footage are kept"
    n = _shots_found(r["slug"])
    return (f"its plan and the {n} shot{'' if n == 1 else 's'} already found are kept - the footage search goes on from them" if n
            else "its plan is kept - the footage search starts on it (no shot had its footage yet)")


def _search_words(n):
    """the footage search a Try again carries on with, by the shots its footage step had found (n): the step's line on the card"""
    return (f"the footage search goes on from the {n} shot{'' if n == 1 else 's'} already found" if n
            else "the footage search starts on it (no shot had its footage yet)")


RESUME_MAX = 2                      # Try agains that carry on with a run's project before the next one starts over (2026-11-15)


def _stopped_at(r):
    """[the stage its request stopped at, the run's error, the shots with their clip on disk when that stage is its footage step
    (else None)]: what a failed render's Try again compares with the one before it (2026-12-02 review: app.jobs gives every stopped
    footage step the same words - "Footage search failed (YouTube may be blocking: see log)" -, so only its shots tell whether it
    got further since)"""
    from app import jobs
    jp = os.path.join(jobs.PROJ, r.get("slug") or "-", "job.json")
    j = jobs.load_json(jp, {}) if r.get("slug") and os.path.isfile(jp) else {}
    at = str((j if isinstance(j, dict) else {}).get("stage") or "")
    return [at, str(r.get("error") or "")[:400], _shots_found(r["slug"]) if at == "fetch" else None]


def _counted(rs, sig):
    """the Try agains before this one that count toward RESUME_MAX: none once the footage step they carried on is done (it stops
    later now) - before 2026-12-01 a stopped footage step made a new project, whose Try agains started from 0 (2026-12-02 review: a
    project with its whole plan and footage started over on its 2nd later stop, its footage step's Try again having used up part of
    the count)"""
    return 0 if rs.get("at") == "fetch" and sig[0] != "fetch" else int(rs.get("n") or 0)


def _grew(rs, sig, job):
    """its footage step stopped again AFTER its search found new shots - since the Try again before (rs) or, the first, at all: it
    got further, so it never stopped "the same way" and never counts toward RESUME_MAX (2026-12-02 review: a long video's search
    that YouTube cuts off now and then may need several Try agains)"""
    base = (rs.get("found") or 0) if rs.get("job") == job and rs.get("at") == "fetch" else 0
    return sig[0] == "fetch" and (sig[2] or 0) > base


def _resumed(rs, sig, job):
    """the record of a Try again that carries on (r["resumed"] - the next Try again compares it: _start_over): its job, the Try
    agains that count toward RESUME_MAX (0 again after a footage step that got further: only those in a row without a new shot
    count), where its request stopped and why, and for a footage step the shots with their clip then"""
    n = 0 if _grew(rs, sig, job) else (_counted(rs, sig) if rs.get("job") == job else 0) + 1
    return {"job": job, "n": n, "at": sig[0], "error": sig[1], **({"found": sig[2] or 0} if sig[0] == "fetch" else {})}


def _start_over(r, sig):
    """why this Try again starts over (a new request: a new plan + footage - SC.to_video at the next step) instead of carrying on with
    its project (_resume); '' = it carries on. 2026-11-15, 2nd review: a plan that stops the build the same way every time (a member
    template that raises on the plan's own values - a TypeError, which R1's safety net does not catch) failed on every Try again,
    since each one kept that plan - before R3 Try again made a new plan, which could avoid that template, and the card offers
    nothing else. So the first Try again on a project carries on; when the run it resumed stops again at the same stage with the
    same error - or after RESUME_MAX Try agains that carried on - the next one starts over (the run's log says why). The same rule
    holds for a footage step that stopped (carried on since 2026-12-01: a plan whose shots stop the fetch the same way again) - by
    its shots (2026-12-02 review): app.jobs gives every stopped footage step the same words, so one whose search found new shots
    since that Try again always carries on (the first version counted ANY 2nd footage stop as the same way: its Try again threw away
    the plan and every shot found - 200 of 259 in the review's run); only its stops in a row without a new shot count toward
    RESUME_MAX, and those of a footage step that is done since count no more (_grew, _counted, _resumed)"""
    rs = r.get("resumed") or {}
    if not r.get("job_id") or rs.get("job") != r.get("job_id") or _grew(rs, sig, r["job_id"]):
        return ""
    why = f" ({sig[1][:150]})" if sig[1] else ""
    n = _counted(rs, sig)
    if n >= RESUME_MAX:
        return f"it carried on with its plan {n} times and still stops{why}"
    if [rs.get("at"), rs.get("error")] == sig[:2]:
        return (f"carrying on with its plan stopped again the same way{why}" if sig[0] != "fetch" else
                f"carrying on with its plan stopped again the same way - its footage search found no new shot{why}")
    return ""


def _resume(r):
    """Try again on a run whose project got its plan (2026-11-15, bug mwgbt1te part 3: it made a brand-new request - a new plan, a new
    fetch - and left the old project behind: 123 recovered shots, then YouTube's bot check emptied 261 of 322 shots of the new fetch;
    2026-12-01, the owner's timed test: a page render that stopped in its FOOTAGE step after 16 of 259 shots still made a brand-new
    project - a new plan, 7-10 min with Gemini overloaded, and the footage from 0 -, since only a done fetch was carried on, although
    studio.fetch goes on from its finished shots by itself). -> True when that project carries on: the stage(s) that failed or were
    cut off back to pending - the footage step too, wherever it stopped (the job runner's fetch step runs studio.fetch again, which goes
    on from the shots it found) - and the request "interrupted" (a page render: the next step re-enqueues it, app.jobs skips the stages
    that are done: its plan) / "waiting" (the Claude console's queue), in job.json and in the studio's memory; a render that finished
    (the sound pass failed after it) is left as it is - while its video is on disk: one that is gone (deleted / moved - 2026-11-15
    review: the usual way a done job's run ends in error, since a failed sound pass delivers the raw render) is rendered again from its
    plan + footage (build / render / join back to pending; before, every Try again failed on "the rendered video is missing"). False =
    a new request (SC.to_video at the next step): no project, no job.json (or another job's), its plan not done (the plan step itself
    stopped - or, its footage step not done, its plan.json is gone), or a Short / another desk's request."""
    from app import jobs
    if not r.get("slug") or not r.get("job_id") or r.get("kind") == "shorts":
        return False
    jp = os.path.join(jobs.PROJ, r["slug"], "job.json")
    j = jobs.load_json(jp, {}) if os.path.isfile(jp) else {}
    stg = j.get("stages") if isinstance(j, dict) and isinstance(j.get("stages"), dict) else {}
    if (not j or not isinstance(j, dict) or j.get("id") != r["job_id"] or j.get("kind")
            or (stg.get("plan") or {}).get("status") != "done"):
        return False
    gone = bool(j.get("status") == "done" and j.get("video")
                and not os.path.isfile(os.path.normpath(os.path.join(jobs.PROJ, str(j["video"])))))
    if j.get("status") == "done" and j.get("video") and not gone:
        return True                                    # (the next step finds it done: the sound pass runs again on that render)
    # (a footage step to carry on whose plan.json is gone: nothing to search from. Only then - 2026-12-02 review: a run whose footage
    # is done carries on as before without one - a Claude-console style like Viet Documentary, studio.hookdoc, writes edit.json)
    if ((stg.get("fetch") or {}).get("status") != "done"
            and not os.path.isfile(os.path.join(jobs.PROJ, r["slug"], "plan.json"))):
        return False
    mem = jobs.JOBS.get(j["id"])
    for d in [j] + ([mem] if isinstance(mem, dict) and mem is not j else []):
        for k, st in (d.get("stages") or {}).items():
            if isinstance(st, dict) and (st.get("status") in ("error", "running") or (gone and k in ("build", "render", "join"))):
                st.update(status="pending", pct=0, detail="")
        if gone:
            d.pop("video", None)                       # (its video is made again: never a sound pass on a file that is not there)
        d["status"] = "interrupted" if r.get("render") == "page" else "waiting"
        d.pop("error", None); d["cancel"] = False
    jobs.save(mem if isinstance(mem, dict) else j)     # (the studio's memory is its truth: the same changes, saved once)
    return True


def dismiss(rid):
    p = os.path.join(RUNS, os.path.basename(rid) + ".json")
    r = _j(p)
    if r and r.get("stage") in ACTIVE and (_THREADS.get(rid) and _THREADS[rid].is_alive()):
        raise SystemExit("this video is being made right now - wait until it is ready or fails")
    if os.path.exists(p):
        os.remove(p)


# ------------------------------------------------------------------ publish kit
def kit_from_script(md):
    """the publish kit from a Script Reaper script (its # title / TITLES / THUMBNAIL / DESCRIPTION / TAGS): main title + 3 A/B variants,
    description, tags (under YouTube's 500 characters), thumbnail. Missing parts get a plain fallback, marked so."""
    from studio import scripter as SC
    title = (re.search(r"^#\s+(.+)$", md, re.M) or [None, ""])[1].strip()
    tl = (re.search(r"^TITLES:\s*(.+)$", md, re.M) or [None, ""])[1]
    variants = [t.strip(" -\"'") for t in tl.split("|") if t.strip(" -\"'") and t.strip() != title][:3]
    thumb = (re.search(r"^THUMBNAIL:\s*(.+)$", md, re.M) or [None, ""])[1].strip()
    sec = lambda name: (re.search(rf"##\s*{name}\s*\n(.*?)(?=\n##\s|\Z)", md, re.S) or [None, ""])[1].strip()
    desc, tags, notes_ = sec("DESCRIPTION"), sec("TAGS"), []
    if not desc:
        narr = SC.narration(md)
        desc = " ".join(re.split(r"(?<=[.!?])\s", narr)[:2]).strip()
        notes_.append("description: a plain draft from the script's first lines (the writer gave none)")
    tag_list = [t.strip().strip("#\"'") for t in re.split(r",|\n", tags) if t.strip().strip("#\"'")]
    if not tag_list:
        tag_list = list(dict.fromkeys(w for w in re.findall(r"[a-z][a-z0-9']{3,}", title.lower()) if w not in _STOP))
        notes_.append("tags: taken from the title (the writer gave none)")
    out, n = [], 0
    for t in dict.fromkeys(tag_list):
        if n + len(t) + 2 > 490:
            break
        out.append(t); n += len(t) + 2
    for t in [title] + variants:
        if len(t) > 100:
            notes_.append(f"title over YouTube's 100 characters: \"{t[:40]}...\"")
    return {"title": title, "variants": variants, "thumbnail": thumb, "description": desc[:4900], "tags": out, "notes": notes_}


def kit_from_short(md, meta=None):
    """the VERTICAL publish kit of a Short script: title (<= 100, the script asks <= 60), 2 variants, a description without its hashtag
    line, 3-5 hashtags (#shorts first; filled from the TAGS when the writer gave fewer), tags; no thumbnail (the Shorts feed plays
    the video - pick a cover frame in the YouTube app). The script's shortslint FAILs are named."""
    k = kit_from_script(md)
    desc = k["description"]
    tags = re.findall(r"#([\w\u00c0-\uffff]+)", desc)
    desc = "\n".join(l for l in desc.splitlines() if not re.fullmatch(r"\s*(#[\w\u00c0-\uffff]+\s*)+", l)).strip()
    desc = re.sub(r"(\s#[\w\u00c0-\uffff]+)+\s*$", "", desc).strip()
    hs = []
    for h in ["shorts"] + tags + [re.sub(r"[^\w\u00c0-\uffff]", "", t) for t in k["tags"]]:
        h = h.lower()
        if h and len(h) <= 30 and h not in hs:
            hs.append(h)
        if len(hs) >= 5:
            break
    for w in re.findall(r"[a-z][a-z0-9]{3,}", (k["title"] or "").lower()):
        if len(hs) >= 3:
            break
        if w not in _STOP and w not in hs:
            hs.append(w)
    notes_ = [n for n in k["notes"] if not n.startswith("tags")]
    lint = (meta or {}).get("lint") or {}
    if lint.get("fail"):
        notes_.append(f"script check: {lint['fail']} FAIL ({'; '.join(lint.get('fails') or [])[:160]}) - the console fixes them before voicing")
    return {"title": k["title"], "variants": k["variants"][:2], "thumbnail": "", "cover": "pick a cover frame in the YouTube app (the hook's "
            "first moment) - the Shorts feed plays the video itself", "description": desc, "hashtags": ["#" + h for h in hs[:5]],
            "tags": k["tags"], "notes": notes_, "vertical": True, "seconds": (meta or {}).get("seconds")}


# ------------------------------------------------------------------ the loop
# Who does what (Rona's report 2026-10-26: "the script was done but never processed until I asked Claude"):
#  - the MAKING part (files only, seconds: the video in the making moves on, a new one starts) runs under MAKE_LOCK - in a loop step,
#    in the studio's loop as soon as it is woken, and in kick() right inside `scripter save` (any process): a saved format creates the
#    video's own script request before the save returns, so ONE "process my script requests" round writes both;
#  - the voice-over, the sound pass and the page render run ONLY in the studio (a console process ends and would take them with it);
#    a console step / kick touches kick.json and the studio's loop takes its making step within LOOP_POLL s;
#  - the YouTube reads (views, feeds, idea checks) run in the full step every LOOP_EVERY s, in their own thread: a read that waits
#    behind the YouTube lock never holds up the video in the making.
def _proc_started(pid):
    """when process `pid` started (epoch s), None = unknown here. Windows gives a dead process's id to a new one: a lock file written
    BEFORE its holder started belongs to an older process that is gone"""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            k = ctypes.windll.kernel32
            h = k.OpenProcess(0x1000, False, int(pid))         # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                return None
            try:
                ft = [wintypes.FILETIME() for _ in range(4)]
                if not k.GetProcessTimes(h, *(ctypes.byref(x) for x in ft)):
                    return None
                return ((ft[0].dwHighDateTime << 32) | ft[0].dwLowDateTime) / 1e7 - 11644473600
            finally:
                k.CloseHandle(h)
        if sys.platform == "darwin":                           # (the review: a Mac's own start time - ps, the C locale)
            import subprocess
            o = subprocess.run(["ps", "-o", "lstart=", "-p", str(int(pid))], capture_output=True, text=True, timeout=10,
                               env=dict(os.environ, LC_ALL="C"))
            s = " ".join((o.stdout or "").split())
            return time.mktime(time.strptime(s, "%a %b %d %H:%M:%S %Y")) if s else None
        if os.path.exists(f"/proc/{int(pid)}/stat"):          # Linux
            ticks = int(open(f"/proc/{int(pid)}/stat").read().rsplit(")", 1)[1].split()[19])
            boot = next(int(l.split()[1]) for l in open("/proc/stat") if l.startswith("btime"))
            return boot + ticks / os.sysconf("SC_CLK_TCK")
    except Exception:
        pass
    return None


_TLOCKS = {}                         # lock file -> this process's thread lock (the threads of one studio wait for each other)
_HELD = threading.local()            # the lock files this thread holds (taking one again inside never waits for itself)


class _Lock:
    """one holder at a time on this PC: a thread lock for the threads of this process + a lock file (the holder's pid) for the other
    processes - two studios during a restart handover, a console step, a Script Reaper save. A holder that is gone, a process id
    Windows gave to a newer process, or a lock older than `stale` s is taken over. wait = s to keep trying (0 = one try). .ok"""

    def __init__(self, path, wait=0.0, stale=1800):
        self.path, self.wait, self.stale, self.ok, self.nested = path, wait, stale, False, False

    def _free_stale(self):
        """True when the lock file was a dead / stale holder's and is gone now"""
        try:
            raw = open(self.path).read().strip()
            at = os.path.getmtime(self.path)
        except OSError:
            return False                               # gone already (the next try takes it) or being deleted right now
        try:
            pid = int(raw.split()[0]) if raw else 0
        except (ValueError, IndexError):
            pid = 0
        age = time.time() - at
        if age <= self.stale:
            if not pid and age < 5:                    # another process created it this instant and writes its pid now
                return False
            if pid and pid != os.getpid():             # (our own pid while we hold the thread lock = a leftover of this process)
                try:
                    from studio.joblock import _alive
                    alive = _alive(pid)
                except Exception:
                    alive = False
                started = _proc_started(pid) if alive else None
                if alive and not (started and started > at + 2):
                    return False                       # a live holder
        try:
            os.remove(self.path)
            return True
        except OSError:
            return False

    def __enter__(self):
        held = getattr(_HELD, "s", None)
        if held is None:
            held = _HELD.s = set()
        if self.path in held:                          # this thread holds it already: go on inside it
            self.ok = self.nested = True
            return self
        tl = _TLOCKS.setdefault(self.path, threading.Lock())
        if not (tl.acquire(timeout=self.wait) if self.wait > 0 else tl.acquire(False)):
            return self
        end = time.time() + self.wait
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        while True:
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, str(os.getpid()).encode()); os.close(fd)
                self.ok = True
                held.add(self.path)
                return self
            except FileExistsError:
                if self._free_stale():
                    continue
            except OSError:                            # Windows: the file is being deleted this instant
                pass
            if time.time() >= end:
                break
            time.sleep(.2)
        tl.release()
        return self

    def __exit__(self, *a):
        if self.ok and not self.nested:
            try:
                os.remove(self.path)
            except OSError:
                pass
            _HELD.s.discard(self.path)
            _TLOCKS[self.path].release()


_TickLock = lambda: _Lock(TICK_LOCK)                    # noqa: E731  (one full step at a time on this PC)


def _in_studio():
    """this process runs the studio's Autopilot loop (a voice-over / sound pass started here keeps running)"""
    t = _LOOP.get("t")
    return t is not None and t.is_alive()


def loop_alive():
    """the pid of the studio whose Autopilot loop runs on this PC (fresh heartbeat + a live process), else None"""
    if _in_studio():
        return os.getpid()
    b = _j(LOOP_J, {}) or {}
    if not b.get("pid") or time.time() - (b.get("at") or 0) > LOOP_ALIVE:
        return None
    try:
        from studio.joblock import _alive
        return b["pid"] if _alive(b["pid"]) else None
    except Exception:
        return None


def _studio_port():
    """the studio answers on its port (an older studio has no heartbeat yet). A test / dry-run world (RONA_AUTOPILOT_DIR) never
    counts the member's real studio"""
    if os.environ.get("RONA_AUTOPILOT_DIR"):
        return False
    try:
        import socket
        with socket.create_connection(("127.0.0.1", int(os.environ.get("RONA_PORT") or 8765)), timeout=.5):
            return True
    except (OSError, ValueError):
        return False


def _may_start_studio():
    """a test / dry-run world or a studio started without its loop never starts the member's studio"""
    return not any(os.environ.get(k) for k in ("RONA_AUTOPILOT_DIR", "RONA_NO_AUTOPILOT", "RONA_AP_NO_START"))


def _start_studio():
    """start the studio (detached, like `python -m app.open --pane`) when nothing answers on its port -> True when started (or
    when one is already starting: it waits for the GPU install before it serves - never a second one)"""
    if not _may_start_studio():
        return False
    try:
        from app import open as AO
        if AO.running():
            return False
        if getattr(AO, "coming", None) and AO.coming():
            return True
        AO.spawn()
        return True
    except Exception:
        return False


def wake(why=""):
    """the studio's loop (this process) takes a making step now: a voice-over / sound pass / Autopilot render finished, a page action"""
    _LOOP["wake"].set()


def mark_serving():
    """app/server.py: the studio serves now (its port is bound; after a restart the old studio has stopped) - the loop may start"""
    _LOOP["serving"].set()


def _kick_mark():
    try:
        s = os.stat(KICK_J)
        return (s.st_mtime_ns, s.st_size)
    except OSError:
        return None


def _touch_kick(why):
    """the studio's loop (whatever process runs it) takes a making step within LOOP_POLL s"""
    k = _j(KICK_J, {}) or {}
    _w(KICK_J, {"at": time.time(), "why": str(why)[:160], "pid": os.getpid(), "n": int(k.get("n") or 0) + 1})


def _expect(on, why=None, **kw):
    """Autopilot is about to create the video's own script request (the studio checks the next idea first, or its making step runs
    right now): `scripter next` waits for it instead of telling the writer agent there is nothing left"""
    cur = _j(EXPECT_J, None)
    if on:
        if cur and cur.get("why") == why and not kw and (cur.get("until") or 0) - time.time() > EXPECT_S - 60:
            return
        _w(EXPECT_J, dict(cur or {}, until=time.time() + EXPECT_S, why=why, at=time.time(), **kw))
    elif cur is not None:
        try:
            os.remove(EXPECT_J)
        except OSError:
            pass


def _expect_why():
    """expect.json while it is fresh, no run has its script request yet and Autopilot still makes videos (not paused / turned off /
    tracker only - unless a run in the making needs its request) -> its why, whether or not a studio runs to make that request
    (kick() starts a closed studio on it), else None"""
    e = _j(EXPECT_J, {}) or {}
    if (e.get("until") or 0) < time.time():
        return None
    r = active_run()
    if r and r.get("script_rid"):
        return None
    st = state()
    if not st.get("channel") or not (_loop_mode(st) or r):    # paused / turned off / tracker only since: no new video, no request
        return None
    return e.get("why") or "your video's own script request comes in a moment"


def expected():
    """why `scripter next` should wait a moment for Autopilot's next script request, else None (nothing comes: no studio runs to make
    it, or it exists already)"""
    why = _expect_why()
    if not why:
        return None
    e = _j(EXPECT_J, {}) or {}
    if not (loop_alive() or _studio_port() or time.time() - (e.get("studio_started") or 0) < 120):
        return None
    return why


def _loop_mode(st):
    """True = Autopilot is on; "queue" = paused / tracker only, but the member picked an idea ("Make this video"); False = no new
    video starts (one already in the making still finishes - the page promises it)"""
    if bool(st.get("on")) and mode(st) == "autopilot":
        return True
    if st.get("queue") and can_make(st):
        return "queue"
    return False


def _to_check(i, fd=None):
    """an idea whose script the faceless check still has to read: never read, or a read that failed (a block, no captions) 6 h+ ago"""
    if i.get("kind") is None:
        return True
    if i.get("kind") != "unclear":
        return False
    v = (fd if fd is not None else faceless_data()).get(i["key"]) or {}
    return bool(v.get("error")) and time.time() - (v.get("at") or 0) > SCRIPT_RECHECK


def _choose(cands, fd):
    """the making step's choice over the next ideas (ideas(IDEA_POOL), best first) -> (idea | None, the ideas whose scripts the faceless
    check reads next). The idea = the first one checked faceless or facecam (its subject remade faceless) among the IDEA_TOP best; when
    none of those is left to read (all measured: a host's own life is never listed, "unclear" never becomes a video), the best checked
    one further down. To read = the top ideas not read yet; when there are none and nothing in the pool is checked, the unread ones
    further down - tick() reads exactly these, so a step that waits for a read ("checking the next ideas' scripts first") always gets
    one. Link your channel (the ideas carry "nfit"): only the channel's OWN niche is ever made - its own feed's winners, the ones that
    fit it, Claude's own picks (NFIT_RANK 0); "unknown" is listed after them and never made, "later" / "other" never (the re-review
    2026-11-22: the pick took any checked idea of the top 12 - right after the own feed's first read a checked Learjet video beat the
    channel's own unchecked ideas -, and an "unclear"-only own tier must never fall through to another niche's video: the step waits,
    link_reason says why). No "nfit" (every member but a Link-linked channel): exactly as before"""
    link = any(i.get("nfit") for i in cands)
    cands = [i for i in cands if nfit_ok(i) and not (link and NFIT_RANK.get(i.get("nfit"), 0))]
    top = cands[:IDEA_TOP]
    unread = [i for i in top if _to_check(i, fd)]
    best = next((i for i in top if i.get("checked")), None)
    if not best and not unread:
        best = next((i for i in cands if i.get("checked")), None)
        if not best:
            unread = [i for i in cands if _to_check(i, fd)]
    return best, unread


LINK_WAIT_WHY = ("gate", "full", "missing", "reading", "unread", "failed", "empty", "nowords", "unclear", "other")


def link_reason(cid, ids, short=False, fd=None):
    """Link your channel (the re-review 2026-11-22: never stop silently): why its rules leave this linked channel nothing to make ->
    {why, name}, or None (an idea can be made, its scripts are being read, or Link's rules do not apply). why (LINK_WAIT_WHY): gate
    (its own feed is added once the clips being downloaded are done) | full (My feeds is full) | missing (being added) | reading |
    unread (its first read is still to come) | failed (its read failed) | empty (its read found no usable video) | nowords (nothing to
    judge the niche by: no uploads either) | unclear (the niche's ideas were checked - none can become a faceless video) | other (every
    winner left is another niche's). name = the own feed's name. The words: link_words (the loop line), link.wait_<why> (the card,
    the Autopilot page - 7 languages)"""
    if not _link_fit(cid):
        return None
    if any(_choose(ids or [], faceless_data() if fd is None else fd)):
        return None
    j = _LINK_LAST.get((cid, bool(short)))
    if j is None:
        niche_winners(cid, short=short, hide=False)
        j = _LINK_LAST.get((cid, bool(short)))
    if j is None:
        return None
    if j.state == "missing":
        why = "missing"
        try:
            from studio import aptrack, nichefeed as NFD
            why = "gate" if aptrack.gate(record=False) else "full" if len(NFD.sections()) >= NFD.MAX_SECTIONS else "missing"
        except Exception:                              # noqa: BLE001
            pass
    elif any(i.get("nfit") in ("own", "fit") for i in ids or []):
        why = "unclear"                                # (its niche's ideas are there - every one measured, none can be made; a Shorts
    #                                                    channel's from its long-form own feed too, while its Shorts judge has nothing
    #                                                    to judge by: never "found no videos" - 2026-11-23 review)
    elif j.wait:
        why = j.state if j.state in ("reading", "unread") else "nowords"
    elif not j.items:
        why = "failed" if j.state == "failed" else "empty"
    else:
        why = "other"
    return {"why": why, "name": j.name}


def link_words(r):
    """link_reason's words in English (the loop line, the console)"""
    if not r:
        return ""
    try:
        from studio import videopost as VP
        return VP._en(f"link.wait_{r['why']}", name=r.get("name") or "")
    except Exception:                                  # noqa: BLE001
        return f"Link your channel: waiting ({r.get('why')})"


def _link_own_needed(st):
    """Link your channel (the re-review 2026-11-22): a channel linked while clips were being downloaded got no feed of its own
    (_ensure_feed waits for the download gate) - True on the first step after the gate clears, while My feeds has room"""
    cid = (st.get("channel") or {}).get("cid")
    if not _link_fit(cid):
        return False
    try:
        from studio import aptrack, nichefeed as NFD
        ss = NFD.sections()
        return not any(s.get("cid") == cid for s in ss) and len(ss) < NFD.MAX_SECTIONS and not aptrack.gate()
    except Exception:                                  # noqa: BLE001
        return False


FORMAT_FIRST = ("first step: Claude learns your channel's script format{how} - your first video's own script request follows right "
                "after it is saved (the same \"process my script requests\" round writes both)")


def _licence_problem():
    """None while this PC's licence is valid, else "licence: <why>" - read from disk on every step: the studio that runs the loop may
    have started before the licence ended or was revoked, so nothing is made or read on YouTube after that"""
    import rona_license as YL
    try:
        YL.check()
    except YL.LicenseError as e:
        return f"licence: {e}"
    except Exception as e:                              # unreadable / locked: no step this time (the next step reads it again)
        return f"licence: the licence file could not be read ({type(e).__name__})"
    try:                                                # the 48-hour update rule (2026-11-15): no new step until the update is in
        J = sys.modules.get("app.jobs")                 # (inside the studio: its own decision; the console: the last one on disk)
        if J is not None and hasattr(J, "UPDATE"):
            msg = J.update_message() if J.update_stopped() else None
        else:
            msg = YL.update_stop()
    except Exception:                                   # noqa: BLE001 - a bug in it never stops Autopilot
        msg = None
    return f"update: {msg}" if msg else None


def _make(in_server=False, ask=False, wait=30.0):
    """the run-making part of a step: files only, never a YouTube read (ask=True may ask `claude -p` once when that is due). The video
    in the making moves on (a saved script -> the voice-over -> the render -> the sound pass -> ready); with none, a new one starts
    when the day allows. One at a time on this PC (MAKE_LOCK, `wait` s) -> the status lines ([BUSY] when another one held it)"""
    lic = _licence_problem()
    if lic:
        return [lic]
    with _Lock(MAKE_LOCK, wait=wait, stale=600) as L:
        if not L.ok:
            return [BUSY]
        return _make_locked(in_server, ask)


def _make_locked(in_server, ask):
    msg = []
    st = state(strict=True)                            # (a refused read fails this step loudly - never a step on an empty state)
    if not st.get("channel") or _ctx_rec():
        return msg
    loop = _loop_mode(st)
    r = active_run()
    if r:                                              # the video in the making first - and always (a paused Autopilot finishes it)
        r = advance(r, _scripts_auto(st, ask), in_server)
        msg.append(f"{r['id']}: {r.get('stage')} - {r.get('detail') or ''}")
        _expect(False)
        return msg
    if not loop:
        _expect(False)
        return msg
    # (2026-11-17) each change below is one locked read-modify-write of the state as it is NOW (_state_edit): saving this step's
    # copy from its start put back what the page changed meanwhile (a Pause, a queued pick)
    if not voice_ok(st.get("voice")):                  # no new video without the member's own voice
        if st.get("paused_reason") != NEED_VOICE:
            with _state_edit() as st:
                st["paused_reason"] = NEED_VOICE
        _expect(False)
        return msg + [NEED_VOICE]
    if st.get("paused_reason") == NEED_VOICE:          # the voice list failed to load for a moment: the pause lifts by itself
        with _state_edit() as st:
            if st.get("paused_reason") == NEED_VOICE:
                st.pop("paused_reason", None)
    short = st.get("kind") == "shorts"
    ssid = _style_id(st.get("short_format")) if short else None
    if ssid:
        from app import short_saved as SSV
        nm = (SSV._read(ssid) or {}).get("name")
        if nm and nm != st.get("short_style_name"):     # renamed in Shorts Studio: the pause message after a delete uses it
            with _state_edit() as st:
                st["short_style_name"] = nm
        sprob = SSV.problem(ssid, name=st.get("short_style_name"))
        if sprob:                                      # the saved short style was deleted: pause before any run / idea is used
            why = (f"{sprob.split(' Pick another one')[0]} Autopilot is paused: pick another Shorts format (or another saved style) "
                   "in Change settings.")
            if st.get("paused_reason") != why:
                with _state_edit() as st:
                    st["paused_reason"], st["paused_style"] = why, ssid
            _expect(False)
            return msg + [why]
    if st.get("paused_style"):                         # the style is back (restored folder): the pause lifts by itself
        with _state_edit() as st:
            st.pop("paused_reason", None); st.pop("paused_style", None)
    auto = _scripts_auto(st, ask)
    rep = report()
    ws = niche_winners((st.get("channel") or {}).get("cid"), short=short)
    left, note = _quota(st)
    picked = _next_queued(rep, ws)
    if picked:                                         # the member's own pick never waits for the daily count
        left, note = max(left, 1), None
    if note:
        msg.append(note)
    if loop == "queue" and not picked:
        msg.append("tracker only - no videos are made")
    elif left <= 0:
        msg.append("today's videos are done - the next one starts tomorrow")
    elif not picked and not start_ok(st)[0]:            # the member's start rule: their time / the PC free (a pick never waits)
        msg.append(start_ok(st)[1])
    else:
        cat = _catalog(st, rep, ws, auto, in_server)
        if not cat:
            st = state()
            if st.get("catalog_rid"):
                msg.append(FORMAT_FIRST.format(how=" (auto mode)" if auto else
                                               " - say \"process my script requests\" in a Claude tab, or log in to Claude Code once "
                                               "so it runs by itself"))
            elif st.get("catalog_error"):
                msg.append(f"the script format failed ({st['catalog_error'][:120]}) - it is tried again next step")
            else:                                      # (Link your channel: no winner of its own niche to learn the format from yet -
                lw = None if any(not NFIT_RANK.get(w.get("nfit"), 0) for w in ws) else \
                    link_reason((st.get("channel") or {}).get("cid"), [], short)                  # the real reason + the way out)
                msg.append(link_words(lw) if lw else "no niche winners yet: add competitor channels in My feeds (Autopilot reads its ideas there)")
        else:
            cands = [] if picked else ideas(IDEA_POOL, rep, ws)
            best, unread = (picked, []) if picked else _choose(cands, faceless_data())
            if not best and unread:                    # tick() reads these very ideas (the same _choose) - never a wait for nothing
                msg.append("checking the next ideas' scripts first (a narrated or facecam winner becomes a faceless video - never a "
                           "creator's personal video)")
                _expect(True, "the studio checks the next idea's script first (a narrated or commentary video, not a creator's own "
                              "life) - then your video's own script request comes")
                return msg
            elif not best:
                lw = link_reason((st.get("channel") or {}).get("cid"), cands, st.get("kind") == "shorts")
                msg.append(link_words(lw) if lw else          # (Link your channel: the real reason + the way out - re-review 2)
                           "no new idea: every winner in My feeds is a subject you already covered or a creator's personal video - add "
                           "another competitor in My feeds")
            else:
                r = _new_run(st, best, rep, ws)
                if picked:                             # off the queue only once its run exists: expected() never sees neither
                    unqueue(picked["key"])
                r = advance(r, auto, in_server)
                msg.append(("your pick: " if picked else "new video: ") + best["subject"][:80])
    _expect(False)
    return msg


def make_step(in_server=True, wait=LOOP_BUSY_RETRY):
    """the making part alone (the studio's loop on a kick / a wake): seconds, files only"""
    st = state()
    if not st.get("channel") or not (_loop_mode(st) or active_run()):
        _expect(False)                                 # paused / turned off / tracker only: no script request comes
        return []
    return _make(in_server, ask=False, wait=wait)


def tick(in_server=False, say=None):
    """one full step of the loop -> a plain status line (also kept in state["last"]): the video in the making moves on FIRST (files
    only), then the YouTube reads (views, Shorts winners, thumbnails, feeds, the next ideas' scripts - they can wait behind the
    YouTube lock), then the making part again (a new video starts on an idea checked in this step). A console step (in_server False)
    never starts a voice-over / sound pass / render: it wakes the studio for them (kick.json)."""
    say = say or _say
    lic = _licence_problem()
    if lic:
        return lic
    with _TickLock() as L:
        if not L.ok:
            return BUSY
        from studio import aptrack
        st = state()
        if not st.get("channel"):
            return "not set up"
        loop = _loop_mode(st)
        making = bool(loop) or bool(active_run())
        if not making:
            _expect(False)                             # paused / turned off / tracker only: no script request comes
        if not making and not tracking(st) and not aptrack.any_tracking(st):
            return "paused"
        msg = []
        had_run = bool(active_run())
        if making:                                     # 1. the video in the making: a saved script / a finished voice-over moves on now
            msg += [m for m in _make(in_server) if m != BUSY]
        yt = aptrack.Budget()                          # YouTube reads this step: none while clips are sourced, one at a time just after
        tm = aptrack.track_step(yt)                    # the views check: at most ONE channel a step (a block / a failed read never stops
        if tm:                                         # the videos being made)
            msg.append(tm)
        rep = report()
        short = st.get("kind") == "shorts"
        if short and loop is True and _shorts_wins_due() and yt.take():     # the step's YouTube read only when the read is due
            try:
                refresh_shorts_winners(st)
            except Exception as e:
                msg.append(f"Shorts winners: {str(e)[:120]}")
        ws = niche_winners((st.get("channel") or {}).get("cid"), short=short)
        try:
            learn(rep, ws)
        except Exception as e:
            msg.append(f"learning: {str(e)[:120]}")
        if tracking(st):                               # each takes the step's YouTube read only when it is due, and gives it back when
            try:                                       # it read nothing (the one read of the resume window goes to what is due)
                took = yt.take()
                tm = _thumbs(rep, niche_winners((st.get("channel") or {}).get("cid")) if short else ws, _scripts_auto(st), bg=in_server) \
                    if took else None
                if took and tm not in ("thumbnail check started", "thumbnail check done"):
                    yt.give()                          # not due today / a batch waits for Claude: nothing was read
                if tm:
                    msg.append(tm)
            except Exception as e:
                msg.append(f"thumbnails: {str(e)[:120]}")
            try:                                       # Link your channel: its own feed, once the clips being downloaded are done
                if _link_own_needed(st) and yt.take():  # (the re-review 2026-11-22: a channel linked meanwhile never got one)
                    ch_ = st.get("channel") or {}
                    msg.append("Link your channel: " + str(_ensure_feed(ch_.get("link"), ch_.get("cid"), own=True)))
            except Exception as e:
                msg.append(f"own feed: {str(e)[:120]}")
            try:                                       # the bell: the oldest My feeds section every 4 h
                fr = refresh_feeds_due() if _feeds_due() and yt.take() else None
                if fr:
                    msg.append(f"My feeds: {fr} refreshed (new outliers ring the bell)")
            except (Exception, SystemExit) as e:       # (a SystemExit too - a feed's channel YouTube cannot find: never the end
                msg.append(f"feeds: {str(e)[:120]}")   #  of this step - its scripts check and new video still come)
        if tracking(st) or loop:                       # faceless, facecam or a host's own life? the next ideas' transcripts (3 a
            try:                                       # step, cached) - also while the views check is off: a video only starts on a checked idea
                _, unread = _choose(ideas(IDEA_POOL, rep, ws), faceless_data())     # the same ideas the making step chooses from
                c = [{"id": i["key"], "title": i["subject"], "cid": i.get("ref_cid")} for i in unread]
                if c and yt.take():
                    if check_scripts(c):
                        msg.append("checked the next ideas' scripts (faceless, facecam or a creator's personal video)")
                    else:
                        yt.give()
            except Exception as e:
                msg.append(f"script check: {str(e)[:120]}")
        if loop:
            _scripts_auto(state())                     # the claude login re-check (every 6 h) - after the video in the making moved on
        if making and not had_run:                     # 2. again: a new video starts on an idea checked just now (a video in the
            for m in _make(in_server):                 #    making moves on through the studio's wake-ups: a voice-over that ends -> render)
                if m != BUSY and m not in msg:
                    msg.append(m)
            if any(m.startswith(("new video: ", "your pick: ")) for m in msg):
                msg = [m for m in msg if not m.startswith("checking the next ideas' scripts first")]
        if not loop:                                   # the tracker alone (or Autopilot paused): numbers only, nothing new is made
            msg.append("tracker only - no videos are made" if mode(st) == "tracker" else
                       "Autopilot paused - views still tracked" + (" (the video in the making still finishes)" if active_run() else ""))
        if making and not in_server:
            _touch_kick("a console step")              # the studio starts what only it runs (the voice-over, the render, the sound pass)
        if in_server:                                  # the night shift (the member's own setting): Claude starts by itself when due
            try:
                msg += night_step(state())
            except Exception as e:                     # noqa: BLE001 - never what stops the loop
                msg.append(f"night shift: {str(e)[:120]}")
            _keep_awake((bool(active_run()) and start_rule()["when"] in ("at", "idle")) or _waits_window(), "step")   # (C18 + the review: also until it starts
                                                                                          #  is never cut by the PC falling asleep)
        line = " | ".join(m for m in msg if m) or "ok"
        with _state_edit() as st:
            st["last"] = {"at": time.time(), "msg": line}
        return line


def owns_request(rq):
    """is this Script Reaper request Autopilot's? (tagged when Autopilot made it; an older one: a run's script request or the format)"""
    if not rq:
        return False
    if rq.get("autopilot"):
        return True
    rid = rq.get("id")
    if rid and _raw_state().get("catalog_rid") == rid:
        return True
    return bool(rid) and any(r.get("script_rid") == rid for r in runs())


def kick(why="", wait=20.0):
    """Autopilot moves on NOW - scripter.save calls it after one of Autopilot's requests was saved (a format, a script; written by a
    Claude tab, the background writer agent or auto mode), the request desks after the Claude console finished an Autopilot video,
    and `python -m studio.autopilot kick`. The making part runs right here (files only): a saved format creates the video's own
    script request before this returns, a saved script moves the run to the voice-over. The studio's loop is woken (kick.json) for
    what only it runs - the voice-over, the render, the sound pass; when no studio runs and the video needs it, it is started (like
    `python -m app.open --pane`). Never two runs (MAKE_LOCK), never two voice-overs (only the studio starts one). Never raises.
    -> {"lines", "waiting": [Autopilot requests waiting now], "expect": why next waits | None, "pending": why the video's own request
       comes once the studio checked the next ideas (also with no studio running) | None, "studio": here | running | started | port |
       off, "run", "stage", "detail"}"""
    out = {"lines": [], "waiting": [], "expect": None, "pending": None, "studio": None, "run": None, "stage": None, "detail": None}
    try:
        st = state()
        if not st.get("channel") or not (_loop_mode(st) or active_run()):
            out["lines"].append("it is paused (or tracking only) - nothing new is made until it is turned on" if st.get("channel") else "")
            _expect(False)                             # no script request comes: `scripter next` must not wait for one
            return out
        here = _in_studio()
        lines = _make(here, ask=False, wait=wait)
        busy = BUSY in lines
        out["lines"] = [l for l in lines if l != BUSY]
        if here:
            wake(why)
        else:
            _touch_kick(why or "kick")
        from studio import scripter as SC
        st = state()
        r = active_run()
        ids = ([r["script_rid"]] if r and r.get("stage") == "script" and r.get("script_rid") else []) + \
              ([st["catalog_rid"]] if st.get("catalog_rid") else [])
        out["waiting"] = [x for x in ids if (SC._j(SC.D("requests", x + ".json")) or {}).get("status") == "waiting"]
        if r:
            out.update(run=r["id"], stage=r.get("stage"), detail=r.get("detail"))
        if busy and not out["waiting"] and not (r and r.get("script_rid")):
            _expect(True, "the studio is taking its Autopilot step right now")
        # the making step said "checking the next ideas' scripts first": only the studio's full step reads those transcripts, so a
        # closed studio is needed for the video's own script request too (expected() alone is None while no studio runs)
        pending = _expect_why() if not out["waiting"] and not busy else None
        out["pending"] = pending
        out["expect"] = expected() if not out["waiting"] else None
        need = bool(pending or out["expect"]) or bool(r and (r.get("stage") in ("voice", "sound") or (r.get("stage") == "render" and r.get("render") == "page")
                                                             or (r.get("stage") == "script" and _scripts_auto(st, False))))
        out["studio"] = "here" if here else "running" if loop_alive() else "port" if _studio_port() else "off"
        if out["studio"] == "off" and need and _start_studio():
            out["studio"] = "started"
            why = pending or out["expect"]
            if why:                                    # `next` keeps waiting while the studio starts (no heartbeat yet) and reads
                _expect(True, why, studio_started=time.time())     # the next ideas' scripts
                out["expect"] = expected()
    except (Exception, SystemExit) as e:
        out["lines"].append(f"could not take its step here ({str(e)[:160]}) - the studio's loop takes it within 2 minutes")
    return out


def kick_words(k):
    """kick()'s result in plain words, one "Autopilot: ..." line each (scripter save prints them; the writer agent reports them)"""
    L, k = [], k or {}
    w = k.get("waiting") or []
    stg = k.get("stage")
    if w:
        own = k.get("run") and stg == "script"
        L.append(f"Autopilot: {'your video' if own else 'the channel format'}'s script request {w[0]} is waiting now - it is the next one: "
                 + (f"research it first in the main tab - `python -m studio.scripter next {w[0]}` -> `research {w[0]}` -> its "
                    f"researchers -> `prompt {w[0]}` -> ONE writer for it (its save starts the voice-over; a background writer: stop "
                    f"and report this id)" if own else
                    "`python -m studio.scripter next` takes it (a format: no research), then run `next` again for the video's script"))
    elif k.get("expect"):
        L.append(f"Autopilot: {k['expect']} - `python -m studio.scripter next` waits for it (up to {EXPECT_S // 60} min)")
    elif stg == "voice":
        L.append("Autopilot: the script is saved - the voice-over is next, then the render (the studio makes them by itself; the card "
                 "on the Autopilot page shows each step)" if not str(k.get("detail") or "").startswith("waiting for YOUR") else
                 "Autopilot: the script is saved - the member reads it and uploads the voice-over on the video's card")
    elif stg == "render":
        L.append("Autopilot: " + (k.get("detail") or "the render is next"))
    elif stg == "sound":
        L.append("Autopilot: the sound pass is next (the studio runs it)")
    elif stg == "script" and k.get("detail"):
        L.append("Autopilot: " + k["detail"])
    elif stg is None:
        L += [f"Autopilot: {x}" for x in k.get("lines") or [] if x][:2]
    s = k.get("studio")
    checking = stg is None and k.get("pending") and not w
    if s == "started":
        L.append("Autopilot: the studio was not running - it is starting now (http://localhost:8765): " +
                 ("it checks the next ideas' scripts (narrated, facecam or a creator's personal video), then your video's own script "
                  "request comes; it also makes "
                  "the voice-over, the render and the sound pass" if checking else
                  "only the studio makes the voice-over, the render and the sound pass"))
    elif s == "off" and checking:
        L.append("Autopilot: the studio is NOT running - start it (start_app, or `python -m app.open --pane`): only the studio checks "
                 "the next ideas' scripts (narrated, facecam or a creator's personal video), so your video's own script request comes "
                 "once it runs - then say "
                 "\"process my script requests\" again")
    elif s == "off" and (stg in ("voice", "sound", "render") or k.get("expect")):
        L.append("Autopilot: the studio is NOT running - start it (start_app, or `python -m app.open --pane`): the voice-over and the "
                 "render only run inside the studio")
    elif s == "port" and stg in ("voice", "sound", "render"):
        L.append("Autopilot: the studio runs older code - it takes the next step within 2 minutes (instantly after a restart: "
                 "`python -m app.open --restart`)")
    return L


def status_lines(st=None, r=None):
    """the console's answer to "did Autopilot start my video?": where its script request is (waiting for "process my script requests"
    / being written / saved) and whether the studio runs (only the studio makes the voice-over, the render and the sound pass)"""
    from studio import scripter as SC
    st = st if st is not None else state()
    r = r if r is not None else active_run()
    L = []
    why = _drawn_why(st.get("style")) if st.get("kind") != "shorts" else ""
    if why:                                            # (2026-11-15 check) the long-form style comes from a drawn channel: never page-rendered
        L.append(f"style: {why} - python -m app.status show <its video> prints its DRAWN STYLE block")
    rid = r.get("script_rid") if r and r.get("stage") == "script" else None
    rid = rid or (None if r else st.get("catalog_rid"))
    if rid:
        rq = SC._j(SC.D("requests", rid + ".json")) or {}
        what = "the video's script request" if r else "the channel's format request (the video's own script request follows it)"
        s = rq.get("status")
        if s == "waiting":
            L.append(f"{what} {rid} WAITS to be written: say \"process my script requests\" (the background writer agent) - or log in to "
                     "Claude Code once so auto mode writes it")
        elif s == "running":
            mins = int((time.time() - (rq.get("updated") or rq.get("created") or time.time())) // 60)
            L.append(f"{what} {rid} is being written ({mins} min)" + (f" - the last save failed: {rq['save_error'][:160]}" if rq.get("save_error") else "")
                     + (" - nobody saved it for a long time: it goes back to the queue at the next step" if SC.is_stale(rq) else ""))
        elif s == "done":
            L.append(f"{what} {rid} is saved - Autopilot takes it at once (`python -m studio.autopilot kick` moves it on now)")
        elif s == "error":
            L.append(f"{what} {rid} failed: {rq.get('detail')}")
    if loop_alive():
        b = _j(LOOP_J, {}) or {}
        L.append(f"studio: running (its Autopilot loop answered {max(0, int(time.time() - (b.get('at') or time.time())))} s ago) - it makes "
                 "the voice-over, the render and the sound pass by itself, within seconds of the step before")
    elif _studio_port():
        L.append("studio: running, but its Autopilot loop did not answer (older code?) - it still takes a step every 2 min; restart it "
                 "for the instant hand-off: python -m app.open --restart")
    else:
        L.append("studio: NOT running - Autopilot makes the voice-over, the render and the sound pass only inside the studio: start it "
                 "(python -m app.open --pane)")
    e = expected()
    if e:
        L.append(f"next: {e}")
    if (r and r.get("kind") != "shorts" and not str(r.get("style") or "").startswith("stickman:")
            and r.get("stage") in ("script", "voice", "render")):
        try:                                           # (2026-11-28) the download proxies' last lane test: one LANE TEST line while some
            from studio import lanecheck as LC         # failed it and this video's footage is still ahead (from its render on, its
            from app import jobs                       # request decides: none once its footage is in)
            jr = (jobs.load_json(os.path.join(jobs.PROJ, r["slug"], "job.json"), {}) or {}) if r.get("slug") else None
            lt = LC.status_line(jr)
        except Exception:                              # noqa: BLE001
            lt = ""
        if lt:
            L.append(lt)
    return L + loop_lines(st)


def after_save(rq):
    """scripter.save: one of Autopilot's requests was saved -> kick() now + its plain-words lines for the writer -> the kick or None"""
    if not owns_request(rq):
        return None
    k = kick(why=f"{rq.get('kind')} request {rq.get('id')} saved")
    for line in kick_words(k):
        print(line, flush=True)
    return k


def kick_if_autopilot(j, why="the Claude console finished it"):
    """app.status / the request desks: an Autopilot request (options.autopilot) got done / error in the console -> its card now"""
    try:
        rid = ((j or {}).get("options") or {}).get("autopilot")
        if rid:
            k = kick(why=f"{why} ({j.get('slug')})")
            rr = run_get(rid) or {}
            print(f"Autopilot: \"{(rr.get('kit') or {}).get('title') or j.get('title') or rid}\" is ready to download on the Autopilot page "
                  "(with its publish kit)" if rr.get("stage") == "ready" else
                  f"Autopilot: {rr.get('error') or rr.get('detail') or rr.get('stage') or 'the studio takes the next step'}", flush=True)
            return k
    except (Exception, SystemExit):
        pass
    return None


def _thumbs(rep, ws, auto, force=False, bg=True):
    """the daily thumbnail check: the newest long-form uploads (12) against the niche's long-form winners (6) - never a creator on
    camera (a host or a facecam commentary, Rona 2026-11-10: a face thumbnail is no model for a faceless one)"""
    from studio import apthumbs
    ups = [{"id": r["id"], "title": r.get("title")} for r in rep["rows"] if not r.get("short")][:apthumbs.MAX_UP]
    fd = faceless_data()
    ws = [w for w in ws or [] if video_kind(w, fd) not in ON_CAMERA]
    wins = [{"id": w["id"], "title": w.get("title")} for w in (_winner_stats(ws)["top"] if ws else [])]
    return apthumbs.maybe(ups, wins, auto, force=force, bg=bg)


def _any_tracking(st):
    """a 2nd tracked channel keeps the loop ticking even while the Autopilot channel's own views check is off"""
    try:
        from studio import aptrack
        return aptrack.any_tracking(st)
    except Exception:
        return False


def _loop_tick():
    """the full step in its own thread (the studio's loop): BUSY = another step held the lock -> tried again LOOP_BUSY_RETRY s later"""
    line = None
    try:
        st = state()
        if st.get("on") or tracking(st) or _any_tracking(st) or _loop_mode(st) or active_run():
            line = tick(in_server=True, say=lambda m: None)
    except Exception as e:
        try:
            with _state_edit() as st:
                st["last"] = {"at": time.time(), "msg": f"error: {str(e)[:200]}"}
        except Exception:
            pass
    _LOOP["next"] = time.time() + (LOOP_BUSY_RETRY if line == BUSY else LOOP_EVERY)


def _studio_process():
    """this process IS the studio server (python -m app.server / app/server.py run as the program): only it may start the loop
    without having said it serves (mark_serving)"""
    m = sys.modules.get("__main__")
    if getattr(getattr(m, "__spec__", None), "name", "") == "app.server":
        return True
    f = os.path.normcase(os.path.abspath(getattr(m, "__file__", None) or ""))
    return f.endswith(os.path.normcase(os.path.join("app", "server.py")))


def start_loop():
    """the studio's background loop (a daemon thread, started with the studio): its heartbeat (loop.json), a making step within
    LOOP_POLL s of a kick (a saved script, in any process) or a wake (a voice-over / sound pass / render finished here), and the full
    step every LOOP_EVERY s in its own thread - a YouTube read that waits never holds up the video in the making"""
    if _LOOP["t"] is not None and _LOOP["t"].is_alive():
        return False
    _LOOP["stop"].clear()

    def run():
        t0 = time.time()                               # until the studio serves: during a restart handover the old studio (and its
        while not _LOOP["stop"].is_set() and not _LOOP["serving"].is_set() and time.time() - t0 < 120:   # loop) runs up to 60 s more -
            _LOOP["serving"].wait(.5)                  # two loops would start two voice-overs (a server started some other way: 2 min)
        if not _LOOP["serving"].is_set() and not _studio_process():
            return                                     # (2026-11-21) a process that only IMPORTED app.server never serves - a selftest's
            #                                            Flask test client, a tool: no loop. Its 2-minute start ran the member's REAL
            #                                            Autopilot inside livewatch_selftest on the builder PC (a tracker read, the day's
            #                                            new video run, a niche-feed read of YouTube)
        try:
            from studio import scripter as SC
            SC.recover_stale()                         # a studio that stopped during `claude -p` left "Sonnet is writing": back in the queue
        except Exception:
            pass
        seen, beat, retry = _kick_mark(), 0.0, 0.0
        if seen and time.time() - seen[0] / 1e9 < 600:
            seen = None                                # kicked while the studio was down / starting: a making step now
        _LOOP["next"] = 0.0
        while not _LOOP["stop"].is_set():
            now = time.time()
            if now - beat >= LOOP_BEAT:
                try:
                    _beat()
                except Exception:
                    pass
                beat = now
            k = _kick_mark()
            if _LOOP["wake"].is_set() or k != seen or (retry and now >= retry):
                _LOOP["wake"].clear(); seen = k; retry = 0.0
                try:
                    if BUSY in make_step(True):
                        retry = time.time() + LOOP_BUSY_RETRY
                except Exception:
                    pass
            t = _LOOP.get("tick")
            if time.time() >= _LOOP["next"] and (t is None or not t.is_alive()):
                _LOOP["next"] = time.time() + LOOP_EVERY
                _LOOP["tick"] = threading.Thread(target=_loop_tick, daemon=True, name="autopilot-tick")
                _LOOP["tick"].start()
            _LOOP["wake"].wait(LOOP_POLL)
        t = _LOOP.get("tick")
        if t is not None:
            t.join(30)
        try:
            if (_j(LOOP_J, {}) or {}).get("pid") == os.getpid():
                os.remove(LOOP_J)                      # stopped (tests): no heartbeat left behind
        except OSError:
            pass
    _LOOP["t"] = threading.Thread(target=run, daemon=True, name="autopilot-loop")
    _LOOP["t"].start()
    return True


def stop_loop(timeout=30):
    """stop the studio's loop in this process (tests)"""
    _LOOP["stop"].set(); _LOOP["wake"].set()
    t = _LOOP.get("t")
    if t is not None:
        t.join(timeout)


def _beat():
    _w(LOOP_J, {"pid": os.getpid(), "at": time.time(), "serving": _LOOP["serving"].is_set()})


def busy():
    """what Autopilot does in THIS process that a studio restart would cut off (None = nothing)"""
    from studio import apthumbs
    if apthumbs.busy():
        return "an Autopilot thumbnail check"
    for k, t in list(_THREADS.items()):
        if t.is_alive():
            return "an Autopilot " + ("voice-over" if t.name.startswith("autopilot-voice") else
                                      "sound pass" if t.name.startswith("autopilot-sound") else "script")
    return None


# ------------------------------------------------------------------ the page's view
def run_script(rid):
    """(title, narration) of a run's script - what the member reads for their own voice-over"""
    from studio import scripter as SC
    r = run_get(rid)
    if not r or not r.get("sid"):
        raise SystemExit("this video has no script yet")
    md = open(SC.D("scripts", r["sid"], "script.md"), encoding="utf-8").read()
    return (r.get("kit") or {}).get("title") or "", SC.narration(md)


def add_voice(rid, src):
    """the member's own voice-over for a run waiting at "voice" -> scripts/<sid>/voice.mp3 (any audio / video file, converted) -> render"""
    import subprocess
    from studio import scripter as SC
    r = run_get(rid)
    if not r or r.get("stage") != "voice" or not r.get("sid"):
        raise SystemExit("this video is not waiting for a voice-over")
    out = SC.D("scripts", r["sid"], "voice.mp3")
    tmp = out + ".up.mp3"                              # (decoded from its start into a new MP3: a WAV whose header is not its sound
    #                                                    comes out right - nothing to make clean, 2026-11-16 bug mwj48xrg)
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "44100", "-b:a", "192k", tmp],
                       capture_output=True, text=True)
    if p.returncode != 0 or not os.path.exists(tmp):
        raise SystemExit("could not read that file as audio - upload an mp3, wav, m4a or a video with your voice")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", tmp],
                               capture_output=True, text=True).stdout.strip() or 0)
    if dur < 20:
        os.remove(tmp)
        raise SystemExit("that recording is under 20 seconds - upload the whole voice-over of the script")
    with _Lock(MAKE_LOCK, wait=30, stale=600):         # a making step never writes the run back to "voice" over this
        r = run_get(rid) or r
        if r.get("voice") != OWN:                      # (aplink look switched it to a cloned voice meanwhile: Autopilot speaks it)
            with contextlib.suppress(OSError):
                os.remove(tmp)
            raise SystemExit("this video's voice was switched to a cloned voice - Autopilot makes its voice-over now, no upload needed")
        os.replace(tmp, out)
        mp = SC.D("scripts", r["sid"], "meta.json")
        with SC._edit(mp) as m:                        # (read strictly under its lock: never a meta.json from nothing)
            m.update(voice_pick=OWN, voice_label=OWN_NAME, voice_error=None)
        _log(r, f"your voice-over is in ({dur / 60:.1f} min) - render next")
        r["stage"] = "render"; r.pop("detail", None)
        r = run_put(r)
    wake("your voice-over is in")
    return r


# ------------------------------------------------------------------ the bell: new outliers (niche + the member's own uploads)
ALERTS_J = os.path.join(D, "alerts.json")
ALERT_X, ALERT_DAYS = 3.0, 3          # a niche video at 3x+ its feed, posted in the last 3 days / an own upload turning outlier
FEED_FAST = 3600                     # with a download proxy: one feed an hour (5 feeds = each every 5 h), on the proxy lanes
FEED_EVERY = 4 * 3600                 # the bell's freshness: one My feeds section refreshed in the background every 4 h (oldest first)


NOTICES_J = os.path.join(ROOT, "library", "notices.json")   # Rona's reminders (shipped in git): [{id, when, title, text, link, cta}]


def _notice_due(when):
    """"all" = every member; "proxy_no_login" = a download proxy lane without its own YouTube login (the home login would go through
    it); "proxy_login_stale" = a proxy lane whose CURRENT own login was found no longer working (studio.netproxy's logins.json - bug
    mwdh701b); "gemini_refused" = a Gemini key Google refused (studio.gemkeys: not valid / permission denied - a resting key is
    normal, no bell)"""
    if when == "all":
        return True
    if when == "proxy_no_login":
        from studio import netproxy
        return any(l.get("proxy") and not l.get("cookies") for l in netproxy.lanes())
    if when == "proxy_login_stale":
        return bool(_stale_login_proxies())
    if when == "gemini_refused":
        from studio import gemkeys
        return any(r.get("state") == "refused" for r in gemkeys.status()["keys"])
    return False


def _stale_login_proxies():
    """the boxes ("Proxy N") of the download proxies in use whose saved YouTube login stopped working (no network)"""
    from studio import netproxy
    return [r["line"] for r in netproxy.stale_logins() if r.get("line")]


def _no_login_proxies():
    """the boxes (their line in the page's proxy list: "Proxy 1" = the first saved proxy) of the download proxies in use that have
    no YouTube login of their own - the bell names them (2026-11-07: a member added a login and the reminder still asked for one:
    it was about ANOTHER proxy, and it never said which)"""
    from studio import netproxy
    return [r["line"] for r in netproxy.proxy_rows() if r["line"] and r["used"] and not r["cookies"]]


def notices():
    """the reminders whose condition holds on this PC, as bell items (kind "notice"; "proxies" = the proxy boxes it is about, the
    bell names them in the member's language); a broken file or check shows nothing"""
    out = _update_notice() + _lanes_notice()       # (2026-11-28) + the download proxies that failed their last lane test
    for nt in _j(NOTICES_J, []) or []:
        try:
            if nt.get("id") and _notice_due(nt.get("when") or "all"):
                it = {"id": "notice-" + nt["id"], "kind": "notice", "title": nt.get("title") or "", "text": nt.get("text") or "",
                      "url": nt.get("link") or "", "cta": nt.get("cta") or ""}
                if nt.get("when") == "proxy_no_login":
                    it["proxies"] = _no_login_proxies()
                elif nt.get("when") == "proxy_login_stale":                # (the bell's own words: bell.stale_login_proxies)
                    it["proxies"], it["why"] = _stale_login_proxies(), "stale"
                out.append(it)
        except Exception:
            pass
    return out


def _lanes_notice():
    """(the owner's decision, 2026-11-28) the bell's item while download proxies in use failed their last lane test - the test when a
    video starts or the page's own Test (studio.lanecheck.bell: kind "notice", why "failed", "proxies" = their boxes, named by bell.js
    in the member's language). It rings once a run of failures (a lane that newly fails rings again) and goes by itself once they pass"""
    try:
        from studio import lanecheck as LC
        it = LC.bell()
    except Exception:                                   # noqa: BLE001
        return []
    return [it] if it else []


def _lanes_card():
    """(2026-11-28) Autopilot's making card: {"bad": [boxes], "at"} while download proxies failed their last lane test (live; every one
    of them: + "none", "home" - the card says none passed), else None"""
    try:
        from studio import lanecheck as LC
        return LC.card()
    except Exception:                                   # noqa: BLE001
        return None


def _lanes_runs(rs):
    """(2026-12-02) the runs as Autopilot's page gets them: without their no-proxy line (r["lanes_tip"]) once the member said no to
    more download lanes (studio.lanecheck tip_off: their no - the suggestions' more_lanes - ends that line on every card, a run
    made before it too). The runs' own files stay as they are"""
    try:
        if any(r.get("lanes_tip") for r in rs):
            from studio import lanecheck as LC
            if LC.tip_off():
                return [{k: v for k, v in r.items() if k != "lanes_tip"} for r in rs]
    except Exception:                                   # noqa: BLE001 - never breaks the page
        pass
    return rs


def _update_notice():
    """the bell's update item while the studio's 48-hour rule is paused or stopped (and the day of warning counts from it)"""
    try:
        J = sys.modules.get("app.jobs")
        g = (J.UPDATE.get("g") if J is not None and hasattr(J, "UPDATE") else None) or {}
        st = g.get("state")
        if st not in ("paused", "warn", "off", "running", "stopped"):
            return []
        from app.i18n import T
        day = time.strftime("%Y-%m-%d", time.localtime(float(g.get("since") or g.get("last_ok") or time.time())))
        key = "update.stop" if st == "stopped" else "update.paused"
        if st == "stopped":                             # (what waits, what still works)
            text = T("update.stop_more")
        elif g.get("stop_at"):                          # (paused: the day it would stop)
            text = T("update.stops_at", date=time.strftime("%Y-%m-%d %H:%M", time.localtime(float(g["stop_at"]))))
        else:
            text = ""
        import rona_license as YL
        YL.update_warned("autopilot")
        return [{"id": f"notice-update-{day}", "kind": "notice", "title": T(key, date=day), "text": text, "url": "", "cta": ""}]
    except Exception:                                   # noqa: BLE001
        return []


def alerts(n=20):
    """{"items": [{id, title, channel, x, vph, url, kind "notice" | "niche" | "yours", seen}], "unseen": n} - Rona's reminders
    (notices) first, then the member's own outliers"""
    a = _j(ALERTS_J, {}) or {}
    seen = set(a.get("seen") or [])
    st = state()
    cid = (st.get("channel") or {}).get("cid")
    out = notices()
    try:
        fd = faceless_data()
        for w in niche_winners(cid):
            x = w.get("xn") or w.get("x") or 0
            age = w.get("age_days") if w.get("age_days") is not None else 99
            if x >= ALERT_X and age <= ALERT_DAYS and video_kind(w, fd) != "host":     # a facecam winner rings too (its subject works)
                out.append({"id": w["id"], "title": w.get("title"), "channel": w.get("channel"), "x": round(x, 1), "vph": w.get("vph"),
                            "url": f"https://youtu.be/{w['id']}", "kind": "niche", "age_days": age})
    except Exception:
        pass
    for ch in channels() if cid else []:               # each tracked channel's own uploads turning outlier, labelled with its name
        try:
            with on_channel(ch["cid"]):
                tr = track_data().get("videos") or {}
                for row in report()["rows"]:
                    v = tr.get(row["id"]) or {}
                    if row.get("verdict") == "outlier" and time.time() - (v.get("ts") or v.get("first_seen") or 0) <= 14 * DAY:
                        out.append({"id": "own-" + row["id"], "title": row.get("title"), "channel": ch.get("name") or ch.get("handle"),
                                    "cid": ch["cid"], "x": row.get("x"), "url": f"https://youtu.be/{row['id']}", "kind": "yours"})
        except Exception:
            pass
    out.sort(key=lambda i: ({"notice": 0, "yours": 1}.get(i["kind"], 2), -(i.get("x") or 0)))
    for i in out:
        i["seen"] = i["id"] in seen
    return {"items": out[:n], "unseen": sum(1 for i in out if not i["seen"])}


def alerts_seen(ids=None):
    ids = ids if ids is not None else [i["id"] for i in alerts(200)["items"]]
    with JIO.locked(ALERTS_J):                         # (2026-11-17: read strictly under its lock - a refused read never rings the bell
        a = _j(ALERTS_J, {}, strict=True) or {}        # again for every outlier seen before)
        a["seen"] = list(dict.fromkeys((a.get("seen") or []) + list(ids)))[-2000:]
        _w(ALERTS_J, a)
    return a


def _feeds_due():
    """is a My feeds section due for its refresh? (no YouTube call; one whose last read failed rests - nichefeed.resting)"""
    try:
        from studio import nichefeed as NFD
        secs = [s for s in NFD.sections() if not NFD.resting(s["id"])]
    except Exception:
        return False
    old = min((s.get("refreshed") or 0 for s in secs), default=None)
    return old is not None and time.time() - old >= (FEED_FAST if proxy_lanes() else FEED_EVERY)


def _shorts_wins_due():
    """is the niche's Shorts winners list due for its daily read? (no YouTube call)"""
    return time.time() - ((_j(SHORTS_WIN, {}) or {}).get("at") or 0) >= DAY


def refresh_feeds_due():
    """one My feeds section refreshed in the background when the oldest is FEED_EVERY old (its own anonymous viewer, YouTube lock,
    ~6-8 requests) -> its name, or None. One a step: 5 feeds = each about every 20 h, a single feed every 4 h. A section whose last
    read failed rests nichefeed.ERR_RETRY_S (2026-11-23: it stayed the oldest - read again every step, the other feeds never)"""
    from studio import nichefeed as NFD
    secs = sorted((s for s in NFD.sections() if not NFD.resting(s["id"])), key=lambda s: s.get("refreshed") or 0)
    if not secs or time.time() - (secs[0].get("refreshed") or 0) < (FEED_FAST if proxy_lanes() else FEED_EVERY):
        return None
    NFD.refresh(secs[0]["id"], force=True, cb=lambda *a: None)
    return secs[0].get("name") or secs[0]["id"]


def view():
    st = state()
    ssid = _style_id(st.get("short_format")) if st.get("kind") == "shorts" else None
    if ssid:                                           # a saved short style: its CURRENT name (renamed in Shorts Studio)
        try:
            from app import short_saved as SSV
            nm = (SSV._read(ssid) or {}).get("name")
            if nm:
                st = dict(st, style_name="Shorts - My style · " + nm, short_style_name=nm)
        except Exception:
            pass
    rep = report() if st.get("channel") else {"rows": [], "median": None}
    if st.get("channel") and rep.get("subs"):          # the tracker's newest subscriber count (the state keeps the one read at setup:
        st = dict(st, channel=dict(st["channel"], subs=rep["subs"]))   # the page showed the old count, far below today's, 2026-11-21)
    cid = (st.get("channel") or {}).get("cid")
    wsk = {k: niche_winners(cid, short=k) if st.get("channel") else [] for k in (False, True)}      # Shorts vs Shorts, long vs long
    wstk = {k: _winner_stats(v) if v else None for k, v in wsk.items()}
    short = st.get("kind") == "shorts"
    ws, wst = wsk[short], wstk[short]
    rs = [r for r in runs() if _run_cid(r) == cid] if cid else runs()   # THIS channel's videos (made while it was the Autopilot channel)
    by_vid = {((r.get("posted") or {}).get("vid")): r for r in rs if (r.get("posted") or {}).get("vid")}
    sd = studio_data()
    trd = track_data()
    from studio import apthumbs
    thr = apthumbs.results().get("videos") or {}
    sst = {k: studio_stats(sd, trd, k) for k in (False, True)} if sd.get("videos") else {}
    for row in rep["rows"][:30]:
        k = bool(row.get("short"))
        row["why"] = why(row, rep, wsk[k], wstk[k] or _winner_stats([]),
                         by_vid.get(row["id"]) or (run_get(row["autopilot"]) if row.get("autopilot") else None), sd, sst.get(k))
        tsc = ((thr.get(row["id"]) or {}).get("claude") or {}).get("score")
        if tsc is not None:
            row["thumb_score"] = tsc
        rec = (sd.get("videos") or {}).get(row["id"])
        if rec:
            row["studio"] = {k: rec.get(k) for k in ("impressions", "ctr", "avd", "pct", "stayed")}
    _fd = faceless_data()
    _ids = ideas(200, rep, ws) if st.get("channel") else []    # all of them: a pick ("Make this video") below the top 5 is still next
    left, note = _quota(st) if st.get("channel") and mode(st) == "autopilot" else (0, None)
    try:
        from studio import nichefeed as NFD
        nfeeds = len(NFD.sections())
    except Exception:
        nfeeds = 0
    return {"state": {k: v for k, v in st.items() if k not in ("script_auto",)}, "script_auto": (st.get("script_auto") or {}).get("ok"),
            "mode": mode(st), "tracking": tracking(st), "can_make": can_make(st), "need_setup": NEED_SETUP,
            "voices": my_voices(), "styles": styles(), "proxies": proxy_lanes(), "lanes": _lanes_card(), "feeds": nfeeds, "need_proxy": NEED_PROXY,
            "need_voice": NEED_VOICE, "left_today": left, "quota_note": note, "runs": _lanes_runs(rs[:30]), "report": rep["rows"][:30],
            "median": rep.get("median"), "median24": rep.get("median24"), "median_short": rep.get("median_short"), "notes": notes(),
            "sound_minutes": (_minutes(rep, ws) if st.get("channel") and not short else None),   # the "Sound effects" estimate's length
            "kind": st.get("kind") or "long", "short_formats": SHORT_FORMATS, "short_styles": short_styles(), "shorts_by_hand": SHORTS_BY_HAND, "todo": len([x for x in todo() if not x.get("night")]), "swaps": len(swaps()), "night": night_card(),
            "curve": rep.get("curve") or [], "curve_short": rep.get("curve_short") or [],
            "notes_md": _notes_md(), "member_notes": _member_notes(),
            "ideas": _ids[:5], "next": next_pick(st, _ids, rep, sd, notes()) if _ids else None,
            "link_wait": link_reason((st.get("channel") or {}).get("cid"), _ids, short) if st.get("channel") else None,
            "winners": [{k: w.get(k) for k in ("id", "title", "channel", "xn", "vph", "short")}     # facecam winners show too
                        for w in [w for w in (wst or {}).get("top", []) if video_kind(w, _fd) != "host"][:6]],
            "heavy": heavy_jobs(), "max_heavy": MAX_HEAVY, "now": time.time(),
            "thumbs": _thumbs_status(),
            "studio": {"imported": sd.get("imported"), "source": sd.get("source"), "n": len(sd.get("videos") or {}), "period": sd.get("period"),
                       "columns": sd.get("columns") or [], "unmatched": sd.get("unmatched") or 0} if sd.get("videos") else None,
            "studio_due": bool(st.get("channel")) and not _ctx_rec() and studio_due(sd)}   # the Studio box's Due line (the Autopilot channel's)


def _thumbs_status():
    try:
        from studio import apthumbs
        return apthumbs.status()
    except Exception as e:
        return {"error": str(e)[:200]}


# ------------------------------------------------------------------ console
def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d
    cmd = a[0]
    from studio import aptrack
    if cmd in ("channels", "channel") or "--channel" in a:   # the 2nd tracked channel (studio/aptrack.py)
        a = aptrack.cli(a)
        if not a:
            return
        cmd = a[0]
    if cmd == "status":
        aptrack.print_status()
        st = state()
        if not st.get("channel"):
            print("Autopilot is not set up: python -m studio.autopilot setup <your channel> --style <id> --voice clone:<id>  (or --tracker-only)"); return
        if mode(st) == "tracker":
            r = active_run()
            if r and _run_cid(r) != st["channel"].get("cid"):
                r = None                               # status --channel <2nd channel>: the Autopilot channel's video is not its own
            picks = bool(r or _loop_mode(st))          # a video the member picked ("Make this video") is made in tracker mode too
            print(f"channel {st['channel'].get('name')} ({st['channel'].get('cid')}) · TRACKER ONLY "
                  f"({'only the videos you pick are made' if picks else 'no videos made'}) · views check "
                  f"{'ON' if tracking(st) else 'OFF'}" + (f" · last step: {st['last']['msg']}" if st.get("last") else ""))
            if picks:                                  # where it is, exactly as in Full Autopilot ("did Autopilot start my video?")
                if r:
                    print(f"in the making: {r['id']} [{r['stage']}] {r.get('detail') or ''}")
                for line in status_lines(st, r):
                    print(line)
            return
        left, note = _quota(st)
        print(f"channel {st['channel'].get('name')} ({st['channel'].get('cid')}) · style {st.get('style_name')} · voice {st.get('voice_name')} · "
              f"{st.get('per_day')} a day · render {st.get('render')} · "
              f"{'with sound effects' if st.get('sfx') is not False else 'WITHOUT sound effects'} · {'ON' if st.get('on') else 'PAUSED'}")
        print(f"format: {st.get('catalog') or ('being written (' + st['catalog_rid'] + ')' if st.get('catalog_rid') else 'not yet')} · "
              f"left today: {left}" + (f" · {note}" if note else "") + f" · heavy jobs now: {heavy_jobs()}/{MAX_HEAVY}")
        a_ = st.get("angle") or {}
        print(f"angle: {a_.get('name') or 'follow the niche winners'} ({a_.get('status', '-')})")
        print(start_words(start_rule(st)))
        if st.get("last"):
            print(f"last step {time.strftime('%H:%M', time.localtime(st['last']['at']))}: {st['last']['msg']}")
        r = active_run()
        if r:
            print(f"in the making: {r['id']} [{r['stage']}] {r.get('detail') or ''}")
        for line in status_lines(st, r):
            print(line)
    elif cmd == "kick":                                # move on now (safe: never starts a voice-over in this console)
        k = kick(why="python -m studio.autopilot kick")
        print("\n".join(kick_words(k)) or "Autopilot: " + ("; ".join(x for x in k.get("lines") or [] if x) or "nothing to move on right now"))
    elif cmd == "setup" and "--tracker-only" in a:
        st, fn = setup_tracker(a[1])
        print(f"Tracker ON for {st['channel'].get('name')}: views every 6 h, why it worked / didn't, what works (no videos are made)")
        print("\n".join(x for x in (fn, aptrack.post_note(st["channel"].get("cid"))) if x))   # (posting: its sign-in's channel)
    elif cmd == "setup":
        st, fn = setup(a[1], opt("--style"), opt("--voice"), opt("--per-day", "1"), opt("--render", "page"),
                       kind="shorts" if "--shorts" in a else "long", short_format=opt("--format", "auto"), sfx="--no-sfx" not in a)
        print(f"Autopilot ON for {st['channel'].get('name')}: {st['style_name']}, voice {st['voice_name']}, {st['per_day']} a day, render {st['render']}, "
              f"{'with sound effects' if st.get('sfx') is not False else 'WITHOUT sound effects (voice + music only)'}")
        print("\n".join(x for x in (fn, aptrack.post_note(st["channel"].get("cid"))) if x))   # (posting: its sign-in's channel)
    elif cmd in ("on", "off"):
        set_on(cmd == "on"); print("Autopilot", "ON" if cmd == "on" else "paused")
    elif cmd == "tracking" and len(a) > 1:
        set_tracking(a[1] == "on"); print("views check", "ON" if a[1] == "on" else "OFF")
    elif cmd == "track":
        try:
            tr = track(force="--force" in a); print(f"{len(tr['videos'])} uploads tracked")
        except aptrack.TrackPaused as e:               # clips are being sourced: plain words, never a traceback
            print(e)
    elif cmd == "report":
        rep = report(); ws = niche_winners((state().get("channel") or {}).get("cid"))
        print(f"channel median {_fmt(rep['median'])} views · median at +24 h {_fmt(rep['median24'])}")
        for r in rep["rows"][:int(opt("--n", 20))]:
            print(f"{'AP ' if r['autopilot'] else '   '}{r['verdict']:9s} x{r['x'] if r['x'] is not None else '-':<5} 24h {_fmt(r['v24']):>6} "
                  f"7d {_fmt(r['v7']):>6} now {_fmt(r['views']):>6}  {(r['title'] or '')[:70]}")
            if "--why" in a:
                for w in why(r, rep, niche_winners((state().get("channel") or {}).get("cid"), short=bool(r.get("short"))), sd=studio_data()):
                    print(f"      {'+' if w['good'] else '-' if w['good'] is False else ' '} {w['k']}: {w['text']}")
    elif cmd == "ideas":
        st_, ids_ = state(), ideas(200)
        nx = next_pick(st_, ids_, report(), studio_data(), notes()) if ids_ else None
        if nx:                                         # (the Next video card's: the queue's first pick, else the idea the making step
            print(next_words(st_, nx))                 #  takes - and whether a step makes it at all: tracker only, paused, 2nd channel)
        for i in ids_[:int(opt("--n", 10))]:
            print(f"{i['score']:5.2f}  {i['subject'][:80]}  ({'; '.join(i['why'])[:120]})")
    elif cmd == "idea" and "--drop" in a:
        print("taken off" if drop_idea(opt("--drop", "")) else "no such idea of Claude's")
    elif cmd == "idea" and len(a) > 1 and not a[1].startswith("--"):
        k = add_idea(a[1], opt("--why", ""), opt("--ref"))
        print(f"Claude's pick added ({k}), first on the queue: {a[1][:90]}")
    elif cmd == "studio" and "--forget" in a:
        forget_studio(); print("Studio numbers removed (the tracker works on public views)")
    elif cmd == "studio" and "--latest" in a:          # the export Claude just saved in the member's Downloads (Read my Studio numbers)
        try:
            p = latest_export(opt("--dir"))
            res = import_studio(p, os.path.basename(p))
        except SystemExit as e:
            print(e); return
        print(f"{os.path.basename(p)}: {res['note']}"); learn()
    elif cmd == "studio" and len(a) > 1:
        try:
            res = import_studio(a[1], os.path.basename(a[1]))
        except SystemExit as e:
            print(e); return
        print(res["note"]); learn()
    elif cmd == "thumbs":
        rep = report(); ws = niche_winners((state().get("channel") or {}).get("cid"))
        print(_thumbs(rep, ws, _scripts_auto(state()), force="--now" in a, bg=False) or "nothing to check (every upload was checked against these winners today)")
    elif cmd == "notes":
        if "--path" in a:                              # the file to edit for "## Your notes" (each channel has its own folder)
            print(_cf("notes.md")); return
        learn(); print(open(_cf("notes.md"), encoding="utf-8").read())
    elif cmd == "tick":
        print(tick())
    elif cmd == "runs":
        for r in runs():
            print(f"{r['id']:34s} {r['stage']:7s} {(r.get('kit') or {}).get('title') or r['idea']['subject'][:60]}  {r.get('detail') or ''}"[:200])
    elif cmd == "kit":
        r = run_get(a[1]) or {}
        print(json.dumps(r.get("kit") or {}, indent=1, ensure_ascii=False))
    elif cmd == "posted":
        posted(a[1], a[2]); print("linked")
    elif cmd == "retry":                               # (its log line: carries on with its project - what it keeps - or starts over, why)
        lg = (retry(a[1]) or {}).get("log") or []
        print(lg[-1][1] if lg and str(lg[-1][1]).startswith("retry - ") else "retrying")
    elif cmd == "todo":
        t = todo()
        print("\n".join(f"{x['run']} [{x['kind']}] {x['title'] or ''}\n    {x['how']}" for x in t) or "nothing waits for the Claude console")
        for s_ in swaps():                             # (the swap test's own list - never a video: C7; asks the member first: C14)
            print(f"{s_['id']} [swap] {s_['title'] or ''}\n    {s_['how']}")
        for v_ in swap_results(mark=True):             # (each finished swap's verdict, once: C15)
            if v_["verdict"] != "too early" and not v_["told"]:
                print(f"{v_['id']} [swap result] {str(v_['title'] or '')[:60]}: {v_['verdict']}")
    elif cmd == "done" and len(a) > 2:
        r = done(a[1], a[2]); print(f"{r['id']} is ready: {r['video']}")
    elif cmd == "start":                               # the start rule / night shift / swap test (the member's own settings)
        onoff = lambda k: {"on": True, "off": False}.get(str(opt(k)).lower()) if k in a else None
        when = a[1] if len(a) > 1 and a[1] in START_WHEN else None
        if len(a) > 1 and not a[1].startswith("--") and when is None:
            raise SystemExit("start now | start at HH:MM [--until HH:MM] | start idle  [--claude on|off] [--swap on|off]")
        if when or "--claude" in a or "--swap" in a or "--until" in a:
            set_start(when, a[2] if when == "at" and len(a) > 2 and not a[2].startswith("--") else None, onoff("--claude"),
                      onoff("--swap"), opt("--until") if "--until" in a else None)
        print(start_words())
    elif cmd == "night" and len(a) > 1 and a[1] == "stop":
        print(night_stop("the member stopped it"))
    elif cmd == "night":
        n = night_running()
        if n and _own_night_run(n):                    # (the review: the night run itself asking - its job is its own)
            print("night shift: this IS the night shift's own run - make the videos `todo` lists, ask nothing")
        print(start_words())
        print("night shift Claude: " + (f"working since {time.strftime('%H:%M', time.localtime(n['at']))} on \"{n.get('prompt')}\"" if n else "not running"))
        n0 = _night()
        if not n and n0.get("ended"):
            print(f"last run: \"{n0.get('prompt')}\" ended {time.strftime('%m-%d %H:%M', time.localtime(n0['ended']))} - "
                  + (f"stopped ({n0.get('stop_why') or 'by the member'})" if n0.get("killed") else f"exit {n0.get('exit')}"))
        for k_, j_ in (n0.get("jobs") or {}).items():
            if j_.get("window") == window_key(start_rule()):
                print(f"this window: \"{k_}\" started {j_.get('tries', 0)} of {NIGHT_TRIES} time(s)" + (" - stopped, waits for the next window"
                                                                                                        if j_.get("killed") else ""))
        p_, why_ = night_due()
        print(f"next: {p_ or '-'} ({why_})")
        if os.path.exists(NIGHT_LOG):
            print("--- night.log, last lines:\n" + "".join(open(NIGHT_LOG, encoding="utf-8", errors="replace").readlines()[-15:]).rstrip())
    elif cmd == "swap" and len(a) > 2 and a[2] == "done":
        s = swap_done(a[1], opt("--title"), "--thumb" in a, opt("--old-thumb") if "--old-thumb" in a else None)
        print(f"swap test recorded for {a[1]}: " + ", ".join(x for x in (f"title -> \"{s['new_title']}\"" if s.get("new_title") else "",
                                                                         "new thumbnail" if s.get("thumb") else "") if x)
              + " - its lift over your normal from now on is compared with the day before (python -m studio.autopilot swap)"
              + ("" if s.get("old_thumb") or not s.get("thumb") else " - ask the member for the first thumbnail's file (--old-thumb) so "
                 "it can be put back"))
    elif cmd == "swap" and len(a) > 2 and a[2] == "yes":
        swap_yes(a[1]); print(f"the member said yes: {a[1]} gets a new title + thumbnail (python -m studio.autopilot todo says how)")
    elif cmd == "swap" and len(a) > 2 and a[2] == "revert":
        rv = swap_revert(a[1]); print(f"put the first one back: {rv['steps']}")
    elif cmd == "swap":
        print(start_words())
        for s in swap_due():
            print(f"DUE {s['id']} {s['x']}x after {s['age_d']} d  {str(s['title'])[:70]}" + (" (the member said yes)" if s["yes"] else
                                                                                         " - ask the member first")
                  + (f"\n    try: {s['alt_titles'][0]}" if s["alt_titles"] else ""))
        for s in swap_results(mark=True):                 # (C15: the lift over the channel's normal curve, never views / hour)
            f_ = lambda v: "-" if v is None else f"{v:.2f}x"
            print(f"DONE {s['id']} {time.strftime('%m-%d %H:%M', time.localtime(s['at']))}  of your normal: the day before {f_(s['before'])} "
                  f"-> since {f_(s['after'])}: {s['verdict']}  {str(s['title'])[:60]}")
    else:
        print(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
