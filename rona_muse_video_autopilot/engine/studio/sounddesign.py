# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""SOUND DESIGN AGENT: one agent does only the sound effects, picking every file by its NAME from the whole library, for the exact
moment it fits - instead of each engine dropping a random file of a category on every cut (members heard that as "bad sound design").

  python -m studio.sounddesign brief <slug> [video.mp4]   -> projects/<slug>/sound/brief.md (the agent's full task: the scene / shot
                                                            list with exact times for the engine that made the video + the library by
                                                            SFX family and file name + the rules) - start it as soon as the plan /
                                                            words exist, IN PARALLEL with footage / review / render.
                                                            A video over 6 min (not a short / clip) also gets sound/brief.r1-3.md (+ ranges.json):
                                                            one designer agent per time range, ALL AT ONCE, with ONE SFX family and ONE
                                                            music piece decided first (--ranges N: another count, 1 = one designer;
                                                            --family <name> / --music "<file>": the console's own choice)
  python -m studio.sounddesign merge <slug>               the range designers' sound/cues.r<k>.json -> ONE cues.json (cues outside their
                                                            range / missing files dropped, the seams fixed: doubles, the same file within
                                                            30 s (swapped for a file of its kind AND feel: never a harsher one, never a
                                                            sword / chop / punch / cartoon file on a sad topic - else the repeat stays),
                                                            5-s windows, risers; one music bed with every range's stops / lifts) -> check
  python -m studio.sounddesign auto <slug> [video.mp4]    no sub-agent? brief -> a solid first cues.json BY RULES (cuts -> whoosh on the
                                                            cut frame, text / numbers -> pop / tick, impacts from the timeline, one riser
                                                            only before a real payoff, one SFX family, one music bed with stops / lifts /
                                                            reverb-tail ending) -> check -> apply when a video is given. The agent flow
                                                            stays the premium path (an existing cues.json is backed up first)
  python -m studio.sounddesign check <slug> [--part r<k>] validate sound/cues.json (files, spacing, repeats, volumes, SFX families,
                                                            pops on caption words, risers without a payoff); --part = one range
                                                            designer's cues.r<k>.json against its own range (+ its guard band)
  python -m studio.sounddesign apply <slug> <video.mp4> [out.mp4] [--stems] [--ears] [--no-sfx]   mix the cues under the voice ->
                                                            <video>_sd.mp4 (-14 LUFS); --stems also writes sound/stem_{voice,fx,music}.wav
                                                            for `measure`; --ears (ears installed) = `listen` right after (a report); a long
                                                            video (~170+ sounds) reads its filter graph from sound/mix_graph.txt and opens
                                                            every sound inside it (a Windows command line stops at 32,767 characters:
                                                            WinError 206) - any number of sounds, the same mix
  python -m studio.sounddesign measure <slug>             after apply --stems: LUFS / true peak, music + effects level under the voice
                                                            (speech vs gaps, 1-4 kHz band), a loudness plot -> sound/measure.png
  python -m studio.sounddesign gaps <slug>                every on-screen event with NO sound yet (cuts, text / numbers appearing, fx,
                                                            actions, camera shakes) -> sound/gaps.md = the task of the 2nd agent (GAP
                                                            FILLER) that adds what is missing after the designer
  python -m studio.sounddesign music "<mood words>" [n]    Kevin MacLeod (incompetech.com, CC BY 4.0 - credit in the description) pieces
                                                            matching the mood -> library/music_web/ (this PC only); credit lines in
                                                            sound/CREDITS.txt after apply
  python -m studio.sounddesign fetch "<what>" ["<what 2>" ...] [n]   a sound the library lacks (a wolf growl, a jet flyby): Mixkit
                                                            first (free licence), then YouTube "<what> sound effect" - downloaded, cut to
                                                            the sound itself -> library/sfx_web/ (this PC only, source kept for credits)
  python -m studio.sounddesign listen <slug> [video_sd.mp4]   EARS (optional, BETA - studio/ears.py): a REPORT - is every cue's sound
                                                            there at its moment on the effects stem? -> sound/ears.md + ears.json (never
                                                            a WARN); `apply ... --ears` writes the stem it needs and listens right after
  python -m studio.sounddesign ears setup|status          install (~2.4 GB, once) / show the optional listening layer (earshot, MIT);
                                                            once installed, fetch also hears every download (a clearly wrong sound is set
                                                            aside in library/sfx_web/_rejected, the next one is tried). Without it
                                                            everything works as before
  python -m studio.sounddesign peaks [file ...]           (re)measure where each library sound peaks (cached in <dir>/PEAKS.json)
  python -m studio.sounddesign migrate <slug>             an old cues.json (t = file start) -> v2 (t = the moment), sounding the same
  python -m studio.sounddesign estimate <kind> [seconds[,seconds...]] [count]   the extra time "With sound effects" costs (what the
                                                            request forms show): kind long | short | clip | page; GET /api/sound/estimate
WITH OR WITHOUT SOUND EFFECTS (the member's choice on every request form, options.sfx; a plain Shorts project: target.json "sfx"):
  absent / true = WITH (today's pass: the agents above). false = WITHOUT ("voice + music only, faster"): the render still runs with
  RONA_NO_AUTO_SFX=1, `brief` / `gaps` print the one command instead of an agent task, and the final is
  `auto <slug> <video> --no-sfx` = voice + the music the render already has (or the ONE rule-based bed when it has none), no effects,
  mastered to -14 LUFS -> <video>_sd.mp4 (the same name, so every delivery path is unchanged). sfx_on(slug) reads the choice of the
  project or of the page request it belongs to (<request>_N, <request>_long, <request>:<clip id>). `--sfx` on brief / gaps / auto =
  the member changed their mind (with effects after all). Raw-sound stream clips (Crew Colors) keep their exception: no pass at all.
Podcast clips: use "<slug>:<clip id>" as the slug (sound files go in projects/<slug>/sound/<clip id>/, times = the clip's output
times), e.g. `brief pod_up:c2 projects/pod_up/out/c2.mp4`.
HOOK DOCS (Viet Documentary, studio/hookdoc.py, projects/<slug>/edit.json): words.json runs on the voice-over's own clock, the render
is longer (its real clips play WITH their own voice between the "vo" ranges, a line cut from the edit is left out) - _words maps every
word through edit.json "edit" as hookdoc.Project does, items() reads its clips / shots / covers / pills (engine "hookdoc"), so brief,
check, gaps, merge, auto, apply and the exports all work on the render's clock; apply's duck key and the music bed's dip also follow
the clips' own voices (_speech_words), and check / gaps / auto keep effects off a clip past its first frame - a riser's build-up
too (a 2026-11-07 member report: a 512 s voice-over in a 555 s render drifted up to 43 s, "unknown: 0 timeline events"). An
edit.json older than a long-form plan.json is an old hook doc try (the plan made the render): no hook doc.
STREAM clips (studio/streamclips.py, the Podcast Reaper "Stream" sub-tab; clip.json "engine": "stream"): a clip whose clip.json says
"sound": "raw" (Crew Colors) gets NO sound pass - brief / auto print why and stop, apply refuses unless --force (the member's rules
asked for music / effects). The other stream styles: the brief carries the style's clip.json "sound_note" + "sound_bed" (the bed level
under the voice: Neon Sitcom -8 dB, wholesome -7, Score Ladder -6, Neon Talk -16 - NOT the house -20..-25), the typed stage directions,
the colour washes / glitches / dips / burns / zooms and the verdict / stamp emoji slam with their output times; auto follows them (bed
at that level, a drop-out before the payoff, a low boom on each wash, a crackle on each glitch, an impact on the emoji).

Flow (any engine: long-form, shorts, 3D, stickman, Head Cast, podcast clips):
  1. render with the engines' own automatic sounds OFF: set env RONA_NO_AUTO_SFX=1 for the render command
     (PowerShell: $env:RONA_NO_AUTO_SFX="1"; bash: RONA_NO_AUTO_SFX=1 python -m ...);
  2. `brief <slug>` -> one agent (Claude Code Agent tool, subagent_type sound-designer: Sonnet without CLAUDE.md, NOT in the
     background: it comes back in one turn; OpenCode /
     Codex: their sub-agent) with the prompt "read projects/<slug>/sound/brief.md and follow it" - it writes
     projects/<slug>/sound/cues.json while the render runs (started first, in its own process) (no agent tool: `auto <slug> <video>`
     writes a rule-based cues.json and mixes it). A video over 6 min: N agents at once in ONE message, NOT in the background (all
     back in one turn), "read projects/<slug>/sound/brief.r<k>.md and follow it" (each writes cues.r<k>.json), then `merge <slug>`;
  The render must NOT carry the engine's own automatic sounds (a build without RONA_NO_AUTO_SFX=1). Where the engine leaves a mark
  (long-form part pages, a hook doc / 3D page, podcast / stream clip pages, a stickman scene: engine_sfx) apply stops on that doubled
  layer (--force overrides) and auto adds no second layer (the render's own sound as it is + music); Shorts Studio and Head Cast /
  facecam leave no mark - render them with RONA_NO_AUTO_SFX=1. render_parts builds a console / Autopilot / Without request with them
  off by itself;
  3. `gaps <slug>` -> a 2nd agent (NOT in the background) "read projects/<slug>/sound/gaps.md and follow it" adds the missing sounds;
  4. `check <slug>` then `apply <slug> <rendered.mp4>` -> the final video with the designed sound.
cues.json (v2): {"v": 2, "cues": [{"t": 3.42, "file": "impact-kenney-impactPunch_heavy_000.wav", "vol": 0.35, "why": "punch lands on 'hit'",
                       "until": "cut" (default: the sound stops with a short fade at the next picture cut - it belongs to its scene) |
                                <seconds> | "full" (rare: a riser / ambience meant to carry over the cut),
                       "align": "peak" (default for hits / whooshes / risers < 3 s) | "start" (default for beds / loops >= 3 s)}],
           "music": {"file": "<library/music_web file>", "db": -22 (level under the voice while it speaks; +5 dB in the gaps),
                     "from": 0, "to": <s>, "in": 0 (start point inside the piece), "stops": [t | [t, secs], ...] (the music cuts out
                     on a payoff line for 1-3 s, then returns), "lifts": [t | {"t": 24.9, "db": 12, "rise": 1.2}, ...] (a +4 dB swell peaking at a topic change; the dict = a sized swell; any t of stops / lifts may be "@word" / "word#2"), "tail": false + "fade": .25 (no reverb tail: the bed swells into the end and is cut with a short fade),
                     "tail": true (ends on a beat with a reverb tail; false = a "fade" of 1.5 s), "carve": 5 (dB dip at 1-4 kHz under the voice; measures ~-4)}}
"t" is THE MOMENT (the cut frame, the hit, the payoff): the mix shifts each file so its loudest transient (measured once per file,
cached in PEAKS.json) lands on t - a whoosh peaks ON the cut, a riser tops out ON the payoff. "align": "start" puts the file's
first sample on t instead. A cues.json without "v": 2 is the old format (t = file start) and is mixed as before (`migrate` converts).
Layers: several cues may play at once (a wolf snarl + the runner's footsteps) - each on its own subject; the mix ducks every effect
under the voice automatically (sidechain), so layers never cover the words. The music bed is levelled against the voice, dipped
around 1-4 kHz while the voice speaks (an EQ pocket, not only volume), and edited with the story (stops, lifts, tail).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import contextlib, glob, json, math, os, re, subprocess, sys, time

from studio import ffmix                                            # the safe ffmpeg mix (shared with every engine)

# 2026-11-28 (the token audit's S11): the console's designers start as the project agent .claude/agents/sound-designer.md - Sonnet
# without CLAUDE.md, about 10k tokens less each: their briefs carry every rule, CLAUDE.md's macOS note too (PY: the studio's own
# Python on this PC in every command a brief or gaps.md names - a Mac's is .venv/bin/python)
SOUND_AGENT = "sound-designer"
PY = ".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python"     # forward slashes: Git Bash eats a backslash path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SFX = os.path.join(ROOT, "library", "sfx")
WEB = os.path.join(ROOT, "library", "sfx_web")                     # fetched on THIS PC (Mixkit / YouTube) - git-ignored, never shipped
LOCAL = os.path.join(ROOT, "library", "sfx_local")                 # packs whose licence allows use in videos but not redistribution
                                                                   # (Kenyset / Pixabay sounds): THIS PC only, git-ignored
MUSIC = os.path.join(ROOT, "library", "music_web")                 # Kevin MacLeod pieces fetched on THIS PC - git-ignored
MACLEOD = "https://incompetech.com/music/royalty-free/"
SR = 48000


def sfx_path(f):
    """a cue file from the shipped library or from the sounds fetched on this PC"""
    for d in (SFX, WEB, LOCAL):
        if f and os.path.exists(os.path.join(d, f)):
            return os.path.join(d, f)
    return None


# ------------------------------------------------------------------ project paths ("<slug>:<clip id>" = one podcast clip)
def _proj(slug):
    return str(slug).split(":")[0]


def _clip_id(slug):
    return str(slug).split(":", 1)[1] if ":" in str(slug) else None


def P(slug, *a):
    return os.path.join(ROOT, "projects", _proj(slug), *a)


def SD(slug, *a):
    """the sound folder: projects/<slug>/sound (a podcast clip: projects/<slug>/sound/<clip id>)"""
    c = _clip_id(slug)
    return P(slug, "sound", *([c] if c else []), *a)


def _j(p, d=None):
    try:                                                           # utf-8-sig: a file PowerShell 5 wrote (a BOM) reads like any other
        return json.load(open(p, encoding="utf-8-sig"))
    except (OSError, ValueError):
        return d


def _put_json(p, data, inplace_ok=False, **kw):
    """write a JSON file whole or not at all (a temp file, then one rename): range designers check / fetch at the same time, and a
    reader never sees a half-written PEAKS.json / INDEX.json. Windows: a file another process is reading refuses the rename for a moment
    (retried ~5 s); inplace_ok (a writer that holds the file's own lock, INDEX.json): then written in place rather than lost"""
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, **kw)
    for i in range(100):
        try:
            return os.replace(tmp, p)
        except PermissionError:
            if i == 99:
                with contextlib.suppress(OSError):
                    os.remove(tmp)
                if inplace_ok:
                    with open(p, "w", encoding="utf-8") as f:
                        json.dump(data, f, **kw)
                    return None
                raise
            time.sleep(0.05)


def _dur(p):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                    capture_output=True, text=True).stdout or 0)
    except ValueError:
        return 0.0


# ------------------------------------------------------------------ the member's choice: with or without sound effects (options.sfx)
_OFF = ("false", "0", "off", "no", "none", "without")


def sfx_value(v):
    """a stored / posted choice -> True (with sound effects) | False (without) | None (not set: an old request or an old page)"""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    return str(v).strip().lower() not in _OFF


def sfx_on(slug):
    """False only when the member picked "Without sound effects": job.json options.sfx (a page request) or target.json "sfx" (a
    plain Shorts project from the Script Reaper / Autopilot), on the project itself or on the page request it belongs to
    (<request>_N, <request>_long, <request>:<clip id>; max 2 levels up, like studio/density.py). Old requests (no key) = True."""
    name = _proj(slug)
    for _ in range(3):
        jp = P(name, "job.json")
        for p, get in ((jp, lambda d: (d.get("options") or {}).get("sfx")), (P(name, "target.json"), lambda d: d.get("sfx"))):
            d = _j(p)
            v = sfx_value(get(d)) if isinstance(d, dict) else None
            if v is not None:
                return v
        if os.path.exists(jp) or "_" not in name.strip("_"):   # a request without the key = an old request: with sound effects
            break
        name = name.rsplit("_", 1)[0]
    return True


def _nosfx_msg(slug, video=None):
    v = video or _video_of(slug)
    v = ("projects/" + os.path.relpath(v, os.path.dirname(P(_proj(slug)))).replace(os.sep, "/") if v and os.path.isabs(v)
         else (v or f"projects/{_proj(slug)}/out/<rendered>.mp4"))
    return (f"[sound] {slug}: the member chose NO sound effects (\"Without sound effects\" on the page = options.sfx false) - no brief, "
            f"no sound agents, no gaps. Render with RONA_NO_AUTO_SFX=1, then ONE command: python -m studio.sounddesign auto {slug} {v} --no-sfx "
            f"(voice + the render's own music, or one quiet bed when it has none, mastered to -14 LUFS -> <video>_sd.mp4 = deliver that). "
            f"The member changed their mind? add --sfx to brief / gaps / auto / apply.")


# ------------------------------------------------------------------ the estimate the request forms show ("With" vs "Without")
# What has really been timed (re-checked 2026-10-25 from the agents' own transcripts, Sonnet, on 20-25 s shorts of ~15 sounds):
# designer 0.6 min / ~2.6 min to its first cues.json (13.1 min in all after two re-instructions) / 4.0 min (15 cues), one done
# inline in ~1.3 min; gap filler 0.5 min. That is about 3-16 s per sound placed. (The older "2-8 min" note also counted three
# projects whose cues.json file times came from a builder's own rule-based reruns - not agent runs.) So for a ~25 s short:
# about 3 min of agent work (usually 1-6), part of it while the video renders (the designer starts on the plan / words). LONG
# videos have NOT been timed with an agent: the per-minute slope (+1.1 min per video minute) is extrapolated from those per-sound
# times x the long-form density (~1 moment every 5-12 s, ~10 sounds a minute) + the bigger mix (an 18-min, 172-sound mix took
# 246 s vs 158 s for the no-effects master on this PC) - the page calls it a rough guess until one long run is timed. The mix of a
# short costs the same with or without effects (3D 22 s: 14 vs 20 s, stickman 71 s: 40 vs 37 s). Autopilot "page" renders use the
# rule-based `auto` (no agent): the whole sound step ~0.4 min + ~11 s per video minute (18 min: 204 s with effects, 158 s without).
# Since 2026-10-31 a long-form video over 6 min gets RANGES designers at once (one per time range, `brief` + `merge`): the wait is
# one range's share of the per-minute work + a fixed start (rules / library read by each, the merge) + the gap filler's pass over
# the whole video (~0.1 min per minute) - the same per-sound times, split three ways; still a rough guess until a long run is timed.
EST_DEFAULT_S = {"short": 30, "clip": 45, "page": None, "long": None}
EST_MAX_S = 6 * 3600                                               # lengths outside 0 .. 6 h are ignored (an "inf" never crashes it)
RANGES = 3               # a long-form video over RANGES_MIN_S: this many sound designers at once, one per time range of the video
RANGES_MIN_S = 360       # (one agent on a 21-min brief = ~80k tokens in 4 Read parts skipped parts of it and left cuts silent)
RANGE_GUARD_S = 2.5      # no whoosh / impact / riser in a range's last 2.5 s: the next range's designer owns the cut at its start
RANGE_MARGIN_S = 10.0    # context shown on each side of a range (the neighbour's moments: read for the flow, never placed)


def _per_video(secs, ranges=1):
    """extra minutes of "With" for one video -> (about, low, high); ranges > 1 = that many designers share its timeline at once"""
    m = max(0.0, float(secs)) / 60.0
    k = max(1, int(ranges or 1))
    if k == 1:
        return 2.5 + 1.1 * m, 1 + 0.5 * m, 5 + 2.0 * m
    return 3.0 + 1.1 * m / k + 0.1 * m, 1.3 + 0.5 * m / k + 0.05 * m, 6 + 2.0 * m / k + 0.2 * m


def ranges_for(kind, secs, engine=None, single=False):
    """how many sound designers share one video at once - the ONE decision brief, the page's estimate and the console's SOUND block
    all use: RANGES for a long video over RANGES_MIN_S, else 1; a talking-head / short engine (SINGLE_ENGINES: Head Cast, facecam,
    podcast / stream clips, shorts) or single=True (the caller knows it is one of those): always 1"""
    if single or (engine and engine in SINGLE_ENGINES):
        return 1
    return RANGES if kind == "long" and secs and float(secs) > RANGES_MIN_S else 1


def _mins(x):
    return max(1, int(x + 0.5))


def _len_txt(secs):
    s = float(secs)
    return f"{int(s + 0.5)}-second" if s < 120 else f"{_mins(s / 60)}-minute"


def _secs_ok(x):
    try:
        x = float(x)
    except (TypeError, ValueError, OverflowError):
        return None
    return x if math.isfinite(x) and 0 < x <= EST_MAX_S else None


def estimate(kind="long", seconds=None, count=1, parallel=1, guess=False, single=False):
    """the extra time "With sound effects" adds -> {"agent", "known", "about", "min", "max" (minutes), "text" (plain words for the member),
    "without" (what Without gives), "rate", "rough" (long videos: not timed with an agent yet)}. kind: long (catalog / long-form) | short
    (Shorts Studio, stickman, 3D, Head Cast shorts) | clip (podcast / stream clips) | page (an Autopilot video the studio renders by
    itself: rule-based sounds, no agent). seconds: the video's length, a list of lengths (one per video), or None (not known yet: a
    short / clip is shown as "a typical 30-second short" (known false), a long video gets the per-minute rate). count: how many videos
    of that length; parallel: how many sound agents work at the same time (clip styles); guess: the page only assumes that length (a
    podcast / stream clip before Claude picks the moments) -> worded "a typical N-second clip", known false. single: a talking-head
    video (Head Cast / facecam long-form) - one designer whatever its length, as brief makes it (ranges_for)."""
    kind = kind if kind in EST_DEFAULT_S else "long"
    single = str(single).strip().lower() in ("1", "true", "yes", "on")
    try:
        count = max(1, min(200, int(count or 1)))
        parallel = max(1, min(count, int(parallel or 1)))
    except (TypeError, ValueError, OverflowError):
        count, parallel = 1, 1
    if isinstance(seconds, str):
        seconds = [x for x in re.split(r"[,\s]+", seconds) if x]
        seconds = seconds[0] if len(seconds) == 1 else seconds or None   # one length (+ count) or one length per video
    if isinstance(seconds, (list, tuple)):
        secs = [s for s in (_secs_ok(x) for x in seconds) if s]
    else:
        s1 = _secs_ok(seconds) if seconds else None
        secs = [s1] * count if s1 else []
    known = bool(secs) and not guess
    if not secs and EST_DEFAULT_S[kind]:                           # a short / clip whose length is not known yet: a TYPICAL one
        secs = [float(EST_DEFAULT_S[kind])] * count
    without = ("Voice + the style's music only, mastered to a clean YouTube loudness (-14 LUFS). No sound-effects agent, so it is "
               "ready sooner and uses less of your Claude usage.")
    if kind == "page":                                             # Autopilot renders it by itself: the rule-based pass, no agent
        m = (secs[0] / 60.0) if secs else None
        step = f"about {_mins(0.4 + m * 11 / 60)} min for this {_len_txt(secs[0])} video" if m else "about 10-15 s per minute of video"
        return {"kind": kind, "agent": False, "known": bool(m), "about": 0, "min": 0, "max": 1, "rate": None, "rough": False,
                "without": "Voice + the style's music only, mastered to a clean YouTube loudness (-14 LUFS). About the same time - no AI "
                           "agent and no Claude usage either way.",
                "text": "The studio renders this video by itself, so its sound effects are placed by the studio's own rules (no AI agent, "
                        f"no Claude usage). The sound step takes {step} either way - choosing Without saves less than a minute here."}
    if kind == "long" and not secs and not single:                 # the length is not known yet: say when the split happens
        who = ("Real AI sound-design agents (Claude) go through your video shot by shot and word by word and place every sound by hand "
               f"({RANGES} at the same time on a video over {RANGES_MIN_S // 60} minutes, one part each).")
    elif any(ranges_for(kind, s, single=single) > 1 for s in secs):   # a long video: its parts are designed at the same time
        who = (f"{RANGES} real AI sound-design agents (Claude) share " + ("each video" if len(secs) > 1 else "your video")
               + " - one part each, all at the same time - and go through it shot by shot and word by word, placing every sound by hand.")
    else:
        who = ("A real AI sound-design agent (Claude) goes through " + (("each clip" if kind == "clip" else "each video") if len(secs) > 1
                                                                        else "your clip" if kind == "clip" else "your video")
               + " shot by shot and word by word and places every sound by hand.")
    ten = _per_video(600, ranges_for(kind, 600, single=single))
    rate = ("about 3 min + about half a minute per minute of video" if kind == "long" and not single
            else "about 2.5 min + about 1 min per minute of video")
    if not secs:                                                   # a long video whose length is not known yet: the rate
        return {"kind": kind, "agent": True, "known": False, "about": None, "min": None, "max": None, "without": without, "rate": rate,
                "rough": True,
                "text": f"{who} Extra time: {rate} (a 10-minute video: about {_mins(ten[0])} min, usually {int(ten[1])}-"
                        f"{math.ceil(ten[2])}) - a rough guess: it has not been timed on a long video yet. Part of it runs while "
                        "your video renders."}
    units = math.ceil(len(secs) / parallel) / len(secs)            # agents working side by side (clip styles) share the wait
    est = [_per_video(s, ranges_for(kind, s, single=single)) for s in secs]
    about, lo, hi = (sum(e[i] for e in est) * units for i in range(3))
    about, lo, hi = _mins(about), max(1, int(lo)), max(_mins(about) + 1, math.ceil(hi))
    lo = min(lo, about)
    n = len(secs)
    noun = "clip" if kind == "clip" else "short" if kind == "short" and max(secs) < 90 else "video"
    typ = "" if known else "typical "
    if n == 1:
        where = f"for {'this' if known else 'a'} {typ}{_len_txt(secs[0])} {noun}"
    elif len(set(secs)) == 1:
        each = f"{int(secs[0] + 0.5)} s" if secs[0] < 120 else f"{_mins(secs[0] / 60)} min"
        where = (f"for these {n} {noun}s ({'about ' if not known else ''}{each} each"
                 f"{f', {parallel} agents at a time' if parallel > 1 else ''}), in all")
    else:
        where = f"for these {n} videos, in all"
    rough = max(secs) >= 120
    return {"kind": kind, "agent": True, "known": known, "about": about, "min": lo, "max": hi, "without": without, "rate": rate,
            "rough": rough,
            "text": f"{who} Extra time {where}: about {about} min (usually {lo}-{hi}) - part of it runs while your "
                    f"{noun}{'s render' if n > 1 else ' renders'}."
                    + (" A rough guess for long videos: the agent has not been timed on one yet." if rough else "")}


def _video_of(slug):
    """the rendered video of a project: out/<clip id>.mp4 for a podcast clip, out/short.mp4, else the newest out/*.mp4 that is not a
    sound-designed / phone copy, nor one of a hook doc's ~42 s render parts (out/part<k>.mp4: the newest file while it renders)"""
    c = _clip_id(slug)
    if c:
        v = P(slug, "out", c + ".mp4")
        return v if os.path.exists(v) else None
    if os.path.exists(P(slug, "out", "short.mp4")):
        return P(slug, "out", "short.mp4")
    outs = [o for o in glob.glob(P(slug, "out", "*.mp4"))
            if not re.search(r"_sd\d*\.mp4$|phone|_autosfx|before|^part\d+\.mp4$", os.path.basename(o))]
    outs.sort(key=os.path.getmtime)
    return outs[-1] if outs else None


def _tok(s):
    return re.sub(r"[^\w%$]", "", str(s).lower())


def _raw_words(slug):
    W = _j(P(slug, "words.json"), []) or []
    W = W.get("words", W) if isinstance(W, dict) else W
    out = []
    for w in W:
        s = w.get("s", w.get("start"))
        if s is None:
            continue
        e = w.get("e", w.get("end"))
        out.append({"w": w.get("w") or w.get("word", ""), "s": float(s), "e": float(e) if e is not None else float(s) + 0.25})
    return out


# ------------------------------------------------------------------ hook docs (studio/hookdoc.py): real clips woven into the voice-over
def _hookdoc(slug):
    """a hook doc's edit.json ("edit" = real clips WITH their own audio between voice-over ranges, studio/hookdoc.py) ->
    {"E": edit.json, "vo": [(a, b, output start)] per voice-over range, "clips": [(name, a, b, output start, captions)], "end": s}:
    the same running sum as hookdoc.Project / its master track (every entry that is not a "clip" plays the voice-over). None for
    every other project, a podcast clip, an edit.json that is not a hook doc's and one older than a long-form plan.json"""
    E = None if _clip_id(slug) else _j(P(slug, "edit.json"))
    ed = E.get("edit") if isinstance(E, dict) else None
    if not isinstance(ed, list) or not ed:
        return None
    with contextlib.suppress(OSError):                             # a long-form plan.json NEWER than this edit.json made the render (a
        if os.path.getmtime(P(slug, "plan.json")) > os.path.getmtime(P(slug, "edit.json")):   # request switched to another style after a
            pl = _j(P(slug, "plan.json"))                          # hook doc try - hookdoc.py never writes a plan.json): this edit.json
            if isinstance(pl, dict) and pl.get("shots"):           # is an old try, no hook doc
                return None
    vo, cl, o = [], [], 0.0
    try:
        for e in ed:
            if e[0] == "clip":
                cl.append((str(e[1]), float(e[2]), float(e[3]), o, bool(e[4]) if len(e) > 4 else True))
                o += float(e[3]) - float(e[2])
            else:
                vo.append((float(e[1]), float(e[2]), o))
                o += float(e[2]) - float(e[1])
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    return {"E": E, "vo": vo, "clips": cl, "end": round(o, 3)} if vo else None


def _hd_out(vo, t):
    """voice-over time -> a hook doc's output time, as hookdoc.Project.out_t places a pill: the range that PLAYS t (a <= t < b - on
    the seam of two back-to-back ranges the later one, the narration after the clip between them), else a range within 0.01 s of t;
    None = that line was cut from the edit"""
    p = next((p for p in vo if p[0] <= t < p[1]), None) or next((p for p in vo if p[0] - 0.01 <= t <= p[1] + 0.01), None)
    return None if p is None else round(p[2] + t - p[0], 3)


def _hd_words(vo, raw):
    """voice-over words -> the words as a hook doc plays them (OUTPUT time, sorted): every range lists the words whose middle it
    plays (a range heard twice - a teaser - lists them twice), clamped to the range (a range written from a word time rounded to 2
    decimals starts a few ms after its first word; a word the edit cuts mid-way ends there); a word whose middle is in a line cut
    from the edit goes to the range that plays most of it; a word wholly inside a cut line is left out"""
    out = []
    for w in raw:
        s, e = w["s"], max(w["e"], w["s"])
        m = (s + e) / 2
        ps = [p for p in vo if p[0] <= m < p[1]]
        if not ps:
            ov, p = max(((min(e, b) - max(s, a), (a, b, o)) for a, b, o in vo), key=lambda x: x[0], default=(0.0, None))
            ps = [p] if ov > 0 else [x for x in vo if abs(m - x[1]) <= 0.01][:1]   # (a zero-length word on a range's very end)
        for a, b, o in ps:
            s0 = min(max(s, a), b)
            out.append({"w": w["w"], "s": round(o + s0 - a, 3), "e": round(o + max(min(e, b), s0 + 0.05) - a, 3)})
    out.sort(key=lambda w: w["s"])
    return out


def _hd_clip_words(slug, clip):
    """what a hook doc's real clip says as the video plays it: clipwords/<name>/words.json (clip time) -> OUTPUT times, only the part
    the edit plays (a word cut at either end keeps its heard part)"""
    name, a, b, o, _cap = clip
    W = _j(P(slug, "clipwords", name, "words.json"), {}) or {}
    W = W.get("words", W) if isinstance(W, dict) else W
    out = []
    for w in W if isinstance(W, list) else []:
        s = w.get("s", w.get("start")) if isinstance(w, dict) else None
        if not isinstance(s, (int, float)):
            continue
        e = w.get("e", w.get("end"))
        e = float(e) if isinstance(e, (int, float)) else float(s) + 0.25
        if e > a and s < b:
            out.append({"w": str(w.get("w") or w.get("word") or ""), "s": round(o + max(s, a) - a, 3), "e": round(o + min(e, b) - a, 3)})
    return out


def _hd_clip_spans(slug):
    """a hook doc's real clips as (output start, output end): their own voice plays there (none for any other project)"""
    hd = _hookdoc(slug)
    return [(o, o + b - a) for _, a, b, o, _ in hd["clips"]] if hd else []


def _in_clip(spans, t):
    """t inside one of a hook doc's real clips past its first 0.3 s (a soft whoosh INTO a clip on its first frame is fine)"""
    return any(a + 0.3 < t < b - 0.05 for a, b in spans)


_HD_VOLEN, _HD_NOTED = {}, set()


def _hd_vo_len(slug, hd):
    """the voice-over file's own length (edit.json "vo", default in/vo.mp3 - the file hookdoc.Project plays), 0 when it is not there;
    one ffprobe per version of the file (_words runs many times in a pass)"""
    f = P(slug, str(hd["E"].get("vo") or "in/vo.mp3"))
    try:
        k = (f, os.path.getmtime(f), os.path.getsize(f))
    except OSError:
        return 0.0
    if k not in _HD_VOLEN:
        _HD_VOLEN[k] = _dur(f)
    return _HD_VOLEN[k]


def _words(slug):
    """the voice words with OUTPUT times (s, e). A podcast clip: the built clip's words, else the episode words mapped through its
    segments. A hook doc (edit.json): the voice-over words mapped through its "vo" ranges (_hd_words) - its real clips play between
    them, so the render is longer than the voice-over; a word of a line cut from the edit is left out, a word the edit cuts mid-way
    ends there. A words.json that already runs past the voice-over file is on the render's clock (a hand-made copy): used as it is"""
    if _clip_id(slug):
        b = _clip_built(slug)
        if b.get("words"):
            return [{"w": w["w"], "s": float(w["s"]), "e": float(w.get("e", w["s"] + 0.25))} for w in b["words"]]
        pieces, h0 = _clip_pieces(slug)
        out = []
        for w in _raw_words(slug):
            t = _to_out(pieces, w["s"])
            if t is not None:
                out.append({"w": w["w"], "s": h0 + t, "e": h0 + t + (w["e"] - w["s"])})
        return out
    hd = _hookdoc(slug)
    if hd:
        raw = _raw_words(slug)
        vl = _hd_vo_len(slug, hd) if raw else 0.0
        if vl and max(w["e"] for w in raw) > vl + 1.0:             # past the voice-over's own end: already on the render's clock (the
            if slug not in _HD_NOTED:                              # 2026-11-07 member's workaround) - never shifted a second time
                _HD_NOTED.add(slug)
                print(f"[sound] {slug}: words.json already runs on the render's clock (it goes past the {vl:.1f} s voice-over) - used as it is")
            return raw
        return _hd_words(hd["vo"], raw)
    return _raw_words(slug)


def _speech_words(slug, words=None):
    """every voice the soundtrack speaks, OUTPUT times, sorted: the narration words (_words, or `words`) + a hook doc's real clips' own
    voices (_hd_clip_words). apply's duck key and the music bed's dip follow them - on the narration alone the bed rose +5 dB and lost
    its 1-4 kHz pocket under every interview / news bite, and an effect over a clip was not ducked. brief / check / ranges / the exports
    keep _words: the narration. A clip with no transcript (clipwords/<name>/words.json missing): its whole window counts as its voice"""
    words = _words(slug) if words is None else words
    hd = _hookdoc(slug)
    cw = []
    for c in hd["clips"] if hd else []:
        if os.path.exists(P(slug, "clipwords", c[0], "words.json")):
            cw += _hd_clip_words(slug, c)
        else:
            cw.append({"w": "", "s": c[3], "e": c[3] + c[2] - c[1]})
    if not hd and not _clip_id(slug):
        cw += _template_sound_windows(slug)
    return sorted(list(words) + cw, key=lambda w: w["s"]) if cw else words


_SOUND_OFF = (False, 0, "", "off", "none", "no", "false", "0")


def _template_sound_windows(slug):
    """a long-form's shots whose TEMPLATE plays a real clip's own sound (a reaped style's "sound": <file> / "audio": <file> - a
    bodycam clip, a 911 call) -> [{"w": "", "s", "e"}] over its window: the shot's start .. the next shot's start (the last shot: the
    voice-over's end + 1 s). (A template's own "start" is where it starts IN the clip - an in-point, never a delay on the timeline.) Counted like a clip with no transcript, so the duck key and the bed's dip follow
    it - bug mwcu345z: the bed stayed at its gap level (~-20 dB) over every such clip. Plan times are the render's clock."""
    plan = _j(P(slug, "plan.json"), {}) or {}
    shots = [s for s in plan.get("shots") or [] if isinstance(s, dict)]
    out = []
    for i, s in enumerate(shots):
        tp = s.get("template") if isinstance(s.get("template"), dict) else {}
        snd = tp.get("sound", tp.get("audio"))
        if snd is None or snd in _SOUND_OFF or (isinstance(snd, str) and snd.strip().lower() in _SOUND_OFF):
            continue
        try:
            a = float(s.get("start", 0))
            b = float(shots[i + 1]["start"]) if i + 1 < len(shots) else None
        except (TypeError, ValueError, KeyError):
            continue
        if b is None:
            ws = _raw_words(slug)
            b = (max(w["e"] for w in ws) + 1.0) if ws else a + 5.0
        if b > a:
            out.append({"w": "", "s": round(a, 3), "e": round(b, 3)})
    return out


def _sentence_words(words):
    """the words in sentences (a sentence ends on . ! ? or after 18 words)"""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?]$", w["w"]) or len(cur) >= 18:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def _sentences(words):
    return [(g[0]["s"], " ".join(x["w"] for x in g)) for g in _sentence_words(words)]


LINE_MAX = 1400          # Claude Code's Read tool cuts every line at 2,000 characters: no line of brief.md / gaps.md is longer
READ_TOKENS = 20000      # the Read tool refuses more than 25,000 tokens at once: a task file over ~20k (estimated) says on top how to read it in parts


def _tokens(lines):
    """the Read tool's tokens for these lines, estimated on the safe side: real briefs measure 1.86-1.94 characters per token with
    the Read tool's line numbers (the word times are the densest) - counted here at 1.7 with 8 characters of line number"""
    return sum(len(x) + 8 for x in lines) / 1.7


def _read_parts(txt):
    """[(first line, last line)] = the parts a task file is read in, each under READ_TOKENS (estimated) and 1,900 lines (the Read
    tool shows 2,000 at most), or [] when one Read takes it all. A long brief's library lines are ~1,000 characters each and its
    word-time lines ~130 (vs ~65 elsewhere), so a fixed "N lines at a time" was over the limit in one part or the other."""
    L = txt.split("\n")
    if _tokens(L) <= READ_TOKENS and len(L) <= 1900:
        return []
    parts, a, t = [], 1, 0.0
    for i, x in enumerate(L, 1):
        c = (len(x) + 8) / 1.7
        if (t + c > READ_TOKENS or i - a >= 1900) and i > a:
            parts.append((a, i - 1))
            a, t = i, 0.0
        t += c
    return parts + [(a, len(L))]


def _parts_txt(parts):
    return ", ".join(f"{a}-{b}" for a, b in parts)


def _with_parts(txt, note):
    """a task file too big for one Read gets a line under its first one: note(parts) = read ALL of it, part by part (the line
    numbers count that line too). Unchanged when one Read takes it all."""
    head, rest = (txt.split("\n", 1) + [""])[:2]
    parts = _read_parts(head + "\n" + note([(1, 1)]) + "\n" + rest)
    for _ in range(3):                                             # the note's own length can move a part's end by a line
        new = _read_parts(head + "\n" + note(parts) + "\n" + rest) if parts else []
        if new == parts:
            break
        parts = new
    return head + "\n" + note(parts) + "\n" + rest if parts else txt


def _rows(head, items, width=1000, ind="    "):
    """head + the items, comma-separated, over as many lines as needed (each under `width` characters; one line when it fits)"""
    out, cur = [], head
    for i, it in enumerate(items):
        tok = str(it) + ("," if i < len(items) - 1 else "")
        if cur.strip() and len(cur) + 1 + len(tok) > width:
            out.append(cur); cur = ind + tok
        else:
            cur = (cur + " " + tok) if cur else tok
    out.append(cur)
    return out


def _wrap(txt, width=LINE_MAX):
    """an agent's task file with every line under `width` characters (a longer line is wrapped at a space, its indent kept)"""
    out = []
    for line in txt.split("\n"):
        ind = re.match(r"\s*", line).group(0)[:40] + "  "
        while len(line) > width:
            cut = line.rfind(" ", len(ind) + 20, width)
            cut = cut if cut > 0 else width
            out.append(line[:cut].rstrip())
            line = ind + line[cut:].lstrip()
        out.append(line)
    return "\n".join(out)


def _speech(words, gap=0.3):
    """merged (a, b) spans where the voice speaks"""
    out = []
    for w in words:
        a, b = w["s"] - 0.04, max(w["e"], w["s"] + 0.08) + 0.04
        if out and a - out[-1][1] < gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _when(spec, words, after=0.0, word=False):
    """a time from a scene / beat field: a number, "@word" / "word", "word#2" (the 2nd time it is said), "word@>12.5" (first time
    after 12.5 s), "word@end" (when it ends), "word+0.3" -> seconds (None when the word is not said)"""
    if spec is None or spec == "":
        return None
    if isinstance(spec, (int, float)):
        return float(spec)
    s = str(spec).strip()
    if not word and not s.startswith("@"):
        try:
            return float(s)
        except ValueError:
            pass
    m = re.match(r"^@?(.+?)(?:#(\d+))?(?:@>([\d.]+))?(@end)?([+-][\d.]+)?$", s)
    if not m:
        return None
    target = [_tok(x) for x in m.group(1).split()]
    nth, aft = int(m.group(2) or 1), float(m.group(3)) if m.group(3) else after
    k = 0
    for i in range(len(words)):
        if words[i]["s"] < aft - 0.05:
            continue
        if [_tok(w["w"]) for w in words[i:i + len(target)]] == target:
            k += 1
            if k == nth:
                w = words[i + len(target) - 1]
                return round((w["e"] if m.group(4) else words[i]["s"]) + float(m.group(5) or 0), 3)
    return None


_at = _when


def _overlay_at(o, words, st, end):
    """when hf_build really draws a long-form overlay -> (t, dur): the first word INSIDE its shot that starts with its at_word (a
    prefix: "fight" -> "fighting"), 0.12 s before it, never before the shot start + 0.2; no such word: the shot start + its "at".
    The brief used an exact word anywhere later in the video and put a 2026-11-01 test's "Fight to the last shell" pop 130 s late."""
    t0 = None
    term = str(o.get("at_word") or "").lower().strip(".,!?'\"")
    if term:
        for w in words:
            if w["s"] >= end:
                break
            if w["s"] >= st - 0.01 and str(w["w"]).lower().strip(".,!?'\"").startswith(term):
                t0 = w["s"]
                break
    if t0 is None:
        at = o.get("at")
        t0 = st + (float(at) if isinstance(at, (int, float)) else 0.8) + 0.12
    t0 = max(t0 - 0.12, st + 0.2)
    d = float(o.get("dur") or 3.2) if o.get("span") else min(float(o.get("dur") or 3.2), end - t0 - 0.05)
    return round(t0, 3), d


def _cuts_from_video(video, thr=0.3):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", video, "-vf", f"select='gt(scene,{thr})',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]


# ------------------------------------------------------------------ podcast clips (clips.json, "<slug>:<id>")
def _clip(slug):
    cid = _clip_id(slug)
    if not cid:
        return None
    s = next((s for s in (_j(P(slug, "clips.json"), {}) or {}).get("shorts", []) if s.get("id") == cid), None)
    if s is None:
        raise SystemExit(f"[sound] no short '{cid}' in projects/{_proj(slug)}/clips.json")
    return s


def _clip_built(slug):
    return _j(P(slug, f"hf_{_clip_id(slug)}", "clip.json"), {}) or {}


def _clip_pieces(slug):
    b = _clip_built(slug)
    if b.get("pieces"):
        return [tuple(p) for p in b["pieces"]], float(b.get("head") or 0)
    c = _clip(slug)
    return [tuple(s) for s in c.get("segments", [])], round(sum(float(x.get("dur", 0)) for x in c.get("head") or []), 3)


def _to_out(pieces, t, snap="next"):
    o = 0.0
    for k, (a, b) in enumerate(pieces):
        if a - 0.15 <= t <= b + 0.15:
            return o + min(max(t - a, 0), b - a)
        if snap and k + 1 < len(pieces) and b < t < pieces[k + 1][0]:
            return o + (b - a)
        o += b - a
    return None


def _txt(d):
    """the visible text of a device / overlay / beat dict"""
    for k in ("text", "title", "label", "value", "top", "head", "emoji", "name", "query"):
        v = d.get(k)
        if v not in (None, "", []):
            if k == "value" and d.get("unit"):
                v = f"{v}{d['unit']}"
            return str(v)[:34]
    if isinstance(d.get("to"), (int, float)):
        return f"{d.get('prefix', '')}{d['to']}{d.get('suffix', '')}"
    if d.get("steps"):
        return " / ".join(str(x.get("text") or x.get("icon") or "")[:20] for x in d["steps"][:3] if isinstance(x, dict))
    if d.get("items"):
        return " / ".join(str(i if not isinstance(i, dict) else _txt(i))[:16] for i in d["items"][:4])
    return ""


def _said(words, a, b):
    """the words spoken between a and b (a beat without its own text shows what is said)"""
    return "said: " + " ".join(w["w"] for w in words if a - 0.05 <= w["s"] < b)[:40]


def _merge(E):
    """events of the same kind at the same instant -> one line (5 wolves start walking = one action)"""
    out = []
    for t, k, w in sorted(E, key=lambda e: e[0]):
        if out and out[-1][1] == k and abs(out[-1][0] - t) < 0.06 and k in ("cut", "fx", "action", "shake", "start"):
            if w not in out[-1][2]:
                out[-1] = (out[-1][0], k, (out[-1][2] + " + " + w)[:150])
            continue
        out.append((t, k, w))
    return out


def _talkfx_events(b, t, e):
    """a talking-head effect (studio/talkfx) on the speaker: what it is + its own hits (a stamp's slam, a flip, a post)"""
    name, hits = str(b.get("fx") or "effect"), []
    try:
        from studio import talkfx as TFX
        nm, look = TFX.resolve(b.get("fx"))
        name = nm + (f" ({b.get('look') or look})" if (b.get("look") or look) else "")
        if isinstance(b.get("_hits"), list):                       # the build's own hits (video seconds, ticks / flips resolved)
            hits = [round(float(h) - t, 3) for h in b["_hits"] if isinstance(h, (int, float))]
        else:
            hits = TFX.EFFECTS[nm].marks_of(dict(b, look=b.get("look") or look), max(0.05, (e or t + 1.5) - t))
    except Exception:                                              # noqa: BLE001 - an unknown effect still shows up in the brief
        pass
    out = [(t, "fx", f"talking-head effect {name}" + (f" '{_txt(b)}'" if _txt(b) else "") + (f" on the speaker until {e:.2f}s" if e else ""))]
    return out + [(round(t + m, 3), "action", f"{name} hit") for m in hits if m > 0.05]


def _kind_of_text(typ, txt):
    return "number" if re.search(r"\d", str(txt)) or typ in ("stat", "counter", "count", "glass_counter", "big_count", "time_roll") else "text"


# a style's own sounds (its STYLE plan "sfx_map", studio/stylekeys.py): the brief marks the moment, the draft places that sound there
# (or nothing: "none" = the channel leaves it quiet) and the gap filler never asks for one where the style wants silence
STYLE_SND = re.compile(r"the style's sound: ([a-z]+)")
STYLE_KIND = {"pop": "pop", "click": "tick", "ding": "ding", "cash": "cash", "typing": "typing", "whoosh": "whoosh", "swoosh": "whoosh",
              "impact": "impact", "punch": "impact", "thud": "impact", "explosion": "impact", "glitch": "impact"}
STYLE_VOL = {"pop": 0.2, "tick": 0.2, "ding": 0.2, "typing": 0.2, "cash": 0.3, "whoosh": 0.22, "impact": 0.3}


def _style_note(snd):
    """an event line's mark for a style's own sound (stylekeys.sound_for's answer): "" = the style says nothing about it"""
    from studio import stylekeys as SK
    if snd is SK.MISSING:
        return ""
    return " | the style's sound: none (silent on purpose)" if not snd else f" | the style's sound: {snd}"


def _style_snd(what):
    """the style's own sound an event line names ("none" = silent on purpose) - None = it names none"""
    m = STYLE_SND.search(str(what or "").lower())
    return m.group(1) if m else None


def _style_pool(cat, fam):
    """(the draft's kind, the files) of a style's own sound: that category of the library, the video's SFX family first"""
    idx, _meta = _lib()
    return STYLE_KIND.get(cat, "impact"), (_pool(cat, fam, 0, 2.5) or [f for f in idx.get(cat, []) if os.path.exists(os.path.join(SFX, f))])


# ------------------------------------------------------------------ the image engine on the footage (2a / 2b / 2c): what the page drew
def _fd_f(v, d=None):
    try:
        return float(v) if not isinstance(v, bool) else d
    except (TypeError, ValueError):
        return d


def _fd_text(d):
    """a design pick's own words, as the member reads them (studio/footdesign.py "tx"): a number with its unit and label, a name with
    its role, a pill (and its pair), a list's title and first rows"""
    tx = d.get("tx") if isinstance(d.get("tx"), dict) else {}
    k = d.get("kind")
    if k == "number":
        out = " ".join(str(x) for x in (tx.get("v"), tx.get("u")) if x not in (None, "")) + (f" ({tx['l']})" if tx.get("l") else "")
    elif k == "name":
        out = str(tx.get("n") or "") + (f", {tx['r']}" if tx.get("r") else "")
    elif k == "tag":
        out = str(tx.get("t") or "") + (f" / {tx['t2']}" if tx.get("t2") else "")
    else:
        its = [str(x) for x in tx.get("it")] if isinstance(tx.get("it"), list) else []
        out = (f"{tx['k']}: " if tx.get("k") else "") + "; ".join(its[:4])
    return " ".join(out.split())[:80]


def _fx_text(x, kd):
    """a crossing's words (studio/footcross.py "x"): a band's title and steps, a number's values in their order, a label"""
    if x.get("k") == "band":
        sts = [str(s[0]) for s in x.get("st") or [] if isinstance(s, (list, tuple)) and s]
        out = str(x.get("ti") or "").upper() + (": " if x.get("ti") else "") + " / ".join(sts[:5])
    elif x.get("v"):
        u, labs = str(x.get("u") or ""), [str(v) for v in x.get("l") or [] if v]
        out = " -> ".join(f"{v} {u}".strip() for v in x.get("v") if v not in (None, "")) + (f" ({labs[0]})" if labs else "")
    else:
        out = _fd_text(kd) if isinstance(kd, dict) else ""
    return " ".join(out.split())[:80]


def footage_design(pd, plan):
    """what the image engine really draws ON a long-form video's footage (studio/footdesign.py - 2a's numbers, labels, names and lists,
    2b's proof card on its bed, 2c's crossing held over the cut) and the planner's overlays it turned off, for the sound brief and the
    Editor's timeline (app/editor.py) -> None (the plan has no design record: every list as before, byte for byte) or {"off": {(id, k,
    type)}, "els": [{"sid", "t", "end", "kind" number | text, "form", "text", "what", "under": [ids held under it], "bed": veil | blur
    | None}], "info": [lines]} - seconds of the whole video. Read from what the pages drew: each built page's note hf/footdesign.json
    (a part's, else the project's own page) is the truth for its shots, whatever the switch says now (premiere's rule); a shot no built
    page holds yet plays the record slice filed (plan["footdesign"]["picks"]) when the switch is on - the page may still keep a planned
    overlay where it finds no room (its note says so once it is built). Never a guess of its own"""
    rec = plan.get("footdesign") if isinstance(plan, dict) else None
    if not isinstance(rec, dict):
        return None
    from studio import footdesign as FD
    st = {}
    for s in plan.get("shots") or []:
        if isinstance(s, dict) and _fd_f(s.get("start")) is not None:
            st[str(s.get("id"))] = _fd_f(s.get("start"))
    root, slug = os.path.dirname(os.path.normpath(pd)), os.path.basename(os.path.normpath(pd))
    pj = _j(os.path.join(pd, "parts.json"))
    try:
        n = int((pj.get("parts") if isinstance(pj, dict) else 0) or 0)
    except (TypeError, ValueError):
        n = 0
    off, els, info, covered, groups = set(), [], [], set(), {}

    def picks_of(p):
        r = p.get("footdesign") if isinstance(p, dict) else None
        return r.get("picks") if isinstance(r, dict) and isinstance(r.get("picks"), dict) else {}

    def card(sid, d, a, b, bed=None, held=()):
        """one 2a element (with 2b's bed under it) -> els"""
        word = FD.WORD.get(d.get("form"), "text")
        tx = _fd_text(d)
        t0 = st.get(sid, 0.0)
        kind = "number" if d.get("kind") == "number" else _kind_of_text(d.get("type"), tx)
        more = ""
        c1 = _fd_f((d.get("c") or [None])[-1]) if isinstance(d.get("c"), list) and not d.get("whole") else None
        if d.get("kind") == "number" and c1 is not None and a <= t0 + c1 <= b:
            more += f" | counts up and lands on its word at {t0 + c1:.2f}s"
        its = [t0 + v for v in (_fd_f(x) for x in d.get("items") or []) if v is not None and a <= t0 + v <= b]
        if its:
            more += " | its rows land on their words at " + ", ".join(f"{v:.2f}s" for v in its[:6])
        t2 = _fd_f(d.get("t2"))
        if t2 is not None and a <= t0 + t2 <= b:
            more += f" | its second pill at {t0 + t2:.2f}s"
        if bed:
            more += (f" | over its bed: the clip keeps playing {'blurred' if bed == 'blur' else 'dimmed'} under the card"
                     + (f", the card stays fixed while the clips under it cut (shots {', '.join(held)})" if held else ""))
        els.append({"sid": sid, "t": round(a, 3), "end": round(b, 3), "kind": kind, "form": str(d.get("form") or "text"), "text": tx,
                    "what": f"drawn on the footage: {word} '{tx}'{more} | on screen until {b:.2f}s", "under": list(held), "bed": bed})

    def group(f0, x, kd, a, b, under):
        """one 2c crossing: ONE moment that runs over the cut -> els"""
        tx = _fx_text(x, kd)
        band = x.get("k") == "band"
        form = "step_band" if band else str((kd or {}).get("form") or "label")
        word = "step band" if band else FD.WORD.get(form, "label")
        t0 = st.get(f0, 0.0)
        kind = "number" if (kd or {}).get("kind") == "number" else _kind_of_text("", tx)
        more = ""
        ch = [t0 + v for v in (_fd_f(c[0]) for c in x.get("ch") or [] if isinstance(c, (list, tuple)) and c) if v is not None and a < t0 + v < b]
        if ch:
            more += " | its value changes in place on its word at " + ", ".join(f"{v:.2f}s" for v in ch[:6])
        if band:
            lt = [t0 + v for v in (_fd_f(s[1]) for s in x.get("st") or [] if isinstance(s, (list, tuple)) and len(s) > 1)
                  if v is not None and a <= t0 + v <= b]
            if lt:
                more += " | each step lights on its word at " + ", ".join(f"{v:.2f}s" for v in lt[:6])
        held = [u for u in under if u != f0]
        els.append({"sid": f0, "t": round(a, 3), "end": round(b, 3), "kind": kind, "form": form, "text": tx,
                    "what": (f"drawn on the footage and held in place over {len(held)} cut(s) (shots {', '.join(held)}): {word} '{tx}'"
                             f"{more} | ONE element over the cuts until {b:.2f}s"), "under": held, "bed": None})

    for pg in [os.path.join(root, f"{slug}_p{k}") for k in range(1, n + 1)] or [pd]:
        note = _j(os.path.join(pg, "hf", "footdesign.json"))
        pplan = plan if pg == pd else _j(os.path.join(pg, "plan.json"))
        if not isinstance(note, dict) or not isinstance(pplan, dict):
            continue                                           # (not built yet: the record below, when the switch is on)
        pst = {str(s.get("id")): _fd_f(s.get("start"), 0.0) for s in pplan.get("shots") or [] if isinstance(s, dict)}
        ids = [i for i in pst if i in st]
        if not ids:
            continue
        shift = st[ids[0]] - pst[ids[0]]                       # (a part's page seconds -> the whole video's)
        covered.update(ids)
        pk = picks_of(pplan) or picks_of(plan)
        for x in note.get("off") or []:
            with contextlib.suppress(TypeError, ValueError, IndexError):
                off.add((str(x[0]), int(x[1]), str(x[2])))
        firsts = set()
        for e in note.get("cross") or []:
            try:
                f0, role, w0, w1 = str(e[0]), str(e[4]), float(e[6]) + shift, float(e[7]) + shift
                under = [str(u) for u in e[5] or []]
            except (TypeError, ValueError, IndexError):
                continue
            g = groups.setdefault(f0, {"a": None, "b": w1, "under": [], "pk": pk})
            g["b"] = max(g["b"], w1)
            g["under"] += [u for u in under if u not in g["under"]]
            if role == "first":
                g["a"], g["pk"] = w0, pk
                firsts.add(f0)
            elif g["a"] is None and "cont" not in g:
                g["cont"] = w0
        beds = {}
        for r in note.get("beds") or []:
            with contextlib.suppress(TypeError, IndexError):
                beds[str(r[0])] = r
        for r in note.get("drawn") or []:
            try:
                sid, a, b = str(r[0]), float(r[3]), float(r[4])
            except (TypeError, ValueError, IndexError):
                continue
            if sid in firsts or sid not in st:
                continue                                       # (a crossing's first shot: the crossing, once)
            d = (pk.get(sid) or {}).get("d") if isinstance(pk.get(sid), dict) else None
            d = d if isinstance(d, dict) and d.get("kind") == r[1] and d.get("form") == r[2] else {"kind": r[1], "form": r[2]}
            bd = beds.get(sid)
            card(sid, d, st[sid] + a, st[sid] + b, bed=(str(bd[1]) if bd and len(bd) > 1 else None),
                 held=[str(u) for u in (bd[7] if bd and len(bd) > 7 and isinstance(bd[7], list) else [])])
    for f0, g in groups.items():
        p = g["pk"].get(f0) if isinstance(g["pk"].get(f0), dict) else {}
        x = p.get("x") if isinstance(p.get("x"), dict) else {}
        kd = None
        if x.get("kp") is not None:
            kp = g["pk"].get(str(x["kp"]))
            kd = kp.get("d") if isinstance(kp, dict) else None
        elif isinstance(x.get("d"), dict):
            kd = x["d"]
        elif isinstance(p.get("d"), dict):
            kd = p["d"]
        a = g["a"] if g["a"] is not None else g.get("cont", g["b"])
        group(f0, x, kd, a, g["b"], ([f0] + g["under"]) if g["a"] is not None else g["under"])
    gen = FD._gen(rec)
    pk = rec.get("picks") if isinstance(rec.get("picks"), dict) else None
    left = [sid for sid in st if sid not in covered]
    if left and FD.on() and FD.rec_ok(rec) and gen != 0 and FD.gate(plan)[0]:
        if gen is None or pk is None:
            info.append("design on the footage (numbers, labels and names drawn on the clips) is picked at the render's first step: "
                        "its moments are not in this list yet - make the brief again once the render has begun")
        elif FD.FEATS.get(gen) is not None:
            f = FD.FEATS[gen]
            bed_on, cross_on = bool(f & FD.BED) and FD._bed(), bool(f & FD.CROSS) and FD._cross()
            xi = {}
            if cross_on:
                from studio import footcross as FC
                xi = FC.index(pk)
            left_ = set(left)
            for sid, p in pk.items():
                sid = str(sid)
                if sid not in left_ or not isinstance(p, dict):
                    continue
                for x in p.get("off") or []:
                    with contextlib.suppress(TypeError, ValueError, IndexError):
                        off.add((sid, int(x[0]), str(x[1])))
                d = p.get("d") if isinstance(p.get("d"), dict) else None
                if d is None:
                    continue
                for k in d.get("ks") or []:
                    with contextlib.suppress(TypeError, ValueError):
                        off.add((sid, int(k), str(d.get("type"))))
                a, b = _fd_f(d.get("a")), _fd_f(d.get("b"))
                if sid in xi or a is None or b is None:
                    continue                                   # (a crossing's shot: its crossing's own moment, below)
                bd = d.get("bed") if bed_on and isinstance(d.get("bed"), dict) else None
                e = _fd_f((bd or {}).get("e"))
                card(sid, d, st[sid] + a, st[sid] + (e if e is not None else b), bed=(str(bd.get("k") or "veil") if bd else None),
                     held=[str(u) for u in (bd.get("f") or [])] if bd else [])
            for sid, p in pk.items() if cross_on else ():
                sid = str(sid)
                x = p.get("x") if isinstance(p, dict) else None
                if sid not in left_ or not isinstance(x, dict) or _fd_f(x.get("a")) is None or _fd_f(x.get("b")) is None:
                    continue
                for c in x.get("c") or []:
                    with contextlib.suppress(TypeError, ValueError, IndexError):
                        off.add((str(c[0]), int(c[1]), str(c[2])))
                group(sid, x, FC.keeper(x, pk), st[sid] + _fd_f(x["a"]), st[sid] + _fd_f(x["b"]), [sid] + [str(m) for m in x.get("f") or []])
    els.sort(key=lambda e: e["t"])
    return {"off": off, "els": els, "info": info}


# ------------------------------------------------------------------ the timeline: what happens when, for every engine
def items(slug, video=None):
    """(events, info, engine): events = sorted (t, kind, what) with kind cut | move | text | number | fx | action | shake;
    info = untimed lines for the brief (actors, music already in the render ...); engine = long-form | shorts | 3d | stickman |
    facecam | headcast | podcast clip | podcast | hookdoc"""
    words, E, info, engine = _words(slug), [], [], "unknown"
    if _clip_id(slug):
        return _clip_items(slug, words)
    hd = _hookdoc(slug)
    if hd:                                                         # a hook doc: edit.json IS what hookdoc.build rendered, on the
        return _hookdoc_items(slug, hd)                            # render's clock (the voice-over's words are mapped by _words)
    plan = _j(P(slug, "plan.json"))
    if plan and plan.get("shots"):                               # long-form: every shot start is a cut, overlays on their words
        engine = "long-form"
        reg = _j(P(slug, "sources.json"), {})                  # (its rows: a shot with no footage of its own - a card, nothing
        reg = reg if isinstance(reg, dict) else {}             # found - has its template on the cut, as hf_build draws it)
        shots = sorted(plan["shots"], key=lambda x: float(x.get("start", 0)))
        from studio import stylekeys as SK                     # a style's own grammar: its cuts, its templates' timing + sounds
        cutg = SK.cut_grammar(plan, plan["shots"], log=None)
        try:                                                   # the image engine on the footage (2a / 2b / 2c): what its pages drew
            fdz = footage_design(P(slug), plan)                # (None without its record: the overlays as planned, byte for byte)
        except Exception as e:                                 # noqa: BLE001 - never stops a brief: the overlays as planned
            fdz = None
            info.append(f"design on the footage not read ({type(e).__name__}): the overlays as planned")
        if SK.describe(plan):
            info.append("the style's own grammar (its STYLE plan keys): " + "; ".join(SK.describe(plan))
                        + (" - a moment marked \"the style's sound: X\" gets X there; \"none\" stays silent on purpose (the channel "
                           "leaves it quiet)" if plan.get("sfx_map") else ""))
        for i, s in enumerate(shots):
            st, t = float(s.get("start", 0)), s.get("template") or {}
            end = float(shots[i + 1].get("start", 0)) if i + 1 < len(shots) else 1e9
            g = (cutg or {}).get(s.get("id")) if (i and not s.get("transition")) else None
            E.append((st, "cut" if st > 0.05 else "start", f"shot {s['id']} [{s.get('kind', '')}] shows: {str(s.get('must_show', ''))[:60]}"
                      + (f" | transition: {s['transition']}" if s.get("transition") else "")
                      + ((" | hard cut" if g[0] == "cut" else f" | dissolve {g[1]:.2f} s") if g else "")
                      + (_style_note(SK.sound_for(plan, g[0], transition=True, log=None)) if g else
                         _style_note(SK.sound_for(plan, "cut", transition=True, log=None)) if i and s.get("transition") == "cut" else "")))
            if t:                                              # on screen where hf_build starts it: on its word (studio/tplsync.py)
                from studio import tplsync as TS
                t_on, _why = TS.start({**s, "end": float(s.get("end", end))}, words,
                                      footage=TS.has_footage(s, reg.get(str(s.get("id")))) if reg else None, lands=plan.get("lands"))
                E.append((t_on + 0.15, _kind_of_text(t.get("type"), _txt(t)),
                          f"{'full-screen ' if t_on <= st else ''}template {t.get('type', '')} '{_txt(t)}'"
                          + _style_note(SK.sound_for(plan, t.get("type"), log=None))))
            for k_, o in enumerate(s.get("overlays", [])):
                if fdz and (str(s.get("id")), k_, str(o.get("type"))) in fdz["off"]:
                    continue                                   # (the image engine drew it again on the footage, or left it out)
                ot, d = _overlay_at(o, words, st, end)
                if d < 0.8:                                    # hf_build draws no overlay this short
                    continue
                E.append((ot, _kind_of_text(o.get("type"), _txt(o)), f"overlay {o.get('type', '')} '{_txt(o)}'"))
        if fdz:                                                # (the image engine's own elements on the footage, on their real times)
            E += [(e["t"], e["kind"], e["what"]) for e in fdz["els"]]
            info += fdz["info"]
    sj = _j(P(slug, "shorts.json"))
    if sj and sj.get("shots"):                                     # shorts engine: the build's resolved timeline (hf_short/short.json)
        engine = "shorts"
        sh = _j(P(slug, "hf_short", "short.json"), {}) or {}
        built = sh.get("shots") or []
        seen_at, prev_freeze, t_prev = set(), False, 0.0
        for k, b in enumerate(built if built and all(isinstance(b.get("t"), (int, float)) for b in built) else sj["shots"]):
            t = b["t"] if isinstance(b.get("t"), (int, float)) else _when(b.get("at"), words, after=t_prev)
            again = prev_freeze or (b.get("at") in seen_at)
            what = (f"shot {k + 1} src {b.get('src', '')}" + (f" ({b['dur']:.1f} s)" if b.get("dur") else "")
                    + (" FREEZE FRAME (shutter / impact moment)" if b.get("freeze") else "")
                    + (" | the same clip resumes after the freeze" if again and not b.get("freeze") else
                       f" | starts on the words '{b['at']}'" if b.get("at") else "")
                    + (f" | the clip's own sound plays (vol {b['vol']})" if b.get("vol") else " | clip muted (voice + music only)"))
            if t is not None:
                E.append((float(t), "cut" if t > 0.05 else "start", what)); t_prev = float(t)
                if b.get("freeze"):
                    E.append((float(t) + 0.01, "fx", "freeze frame"))
            seen_at.add(b.get("at")); prev_freeze = bool(b.get("freeze"))
        E += [(t, k, w) for t, k, w in _shorts_devices(slug)]
        if sh.get("music"):
            info.append(f"the render already has a music bed {os.path.basename(sh['music'])}, drop at {sh.get('drop')} s: NO extra music bed")
    sc = _j(P(slug, "scene.json"))
    if sc and sc.get("beats"):                                     # stickman: every beat is a new shot, items appear on their words
        engine = "stickman"
        for k, b in enumerate(sc["beats"]):
            t = _when(b.get("t"), words)
            if t is None:
                info.append(f"beat {k + 1} at '{b.get('t')}' - word not found in words.json"); continue
            figs = [i for i in b.get("items", []) if isinstance(i, dict) and i.get("type") == "fig"]
            ch = b.get("chapter")
            ch = (ch if isinstance(ch, str) else (ch or {}).get("title", "")) if ch else ""
            E.append((t, "cut" if t > 0.05 else "start", (f"beat {k + 1} CHAPTER CARD '{ch}' (title types on: one soft whoosh / page turn)" if ch else
                      f"beat {k + 1} set '{b.get('set', '')}'") + (f", {len(figs)} figure(s)" if figs else "")
                      + (" | camera push-in" if (b.get("cam") or {}).get("to") else "")))
            for i in b.get("items", []):
                if not isinstance(i, dict):
                    continue
                ti = _when(i.get("t"), words, after=t - 0.05) if i.get("t") is not None else t
                ti = t if ti is None else ti
                typ = i.get("type") or i.get("prop") or ""
                if typ == "fig":
                    for a in i.get("acts", []):
                        ta = _when(a.get("t"), words, after=t - 0.05) if a.get("t") is not None else ti
                        if a.get("act") and a["act"] not in ("stand", "idle"):
                            E.append((ta if ta is not None else ti, "action", f"figure {i.get('id', '')} {a['act']}" + (f" ({a['mood']})" if a.get("mood") else "")))
                    if i.get("in") == "draw" and ti > t + 0.05:
                        E.append((ti, "fx", f"figure {i.get('id', '')} is drawn in"))
                    continue
                how = {"write": " (hand-written on)", "draw": " (drawn on)", "type": " (typed in)"}.get(i.get("in"), "")
                if typ in ("window", "line"):
                    if ti > t + 0.05:
                        E.append((ti, "fx", f"{typ} appears{how}"))
                    continue
                names = f" {', '.join(i['names'])}" if i.get("names") else ""
                E.append((ti, _kind_of_text(typ, _txt(i)), f"{typ}{names} '{_txt(i)}'{how}".replace(" ''", "")))
        if sc.get("music"):
            info.append(f"the render already has music ({sc['music'] if isinstance(sc['music'], str) else 'scene music'}): NO extra bed")
    elif sc and (sc.get("cams") or sc.get("acts")):                # 3D: camera keys, acts and fx on their words
        engine = "3d"
        acts = {a.get("id"): a.get("model", "") for a in sc.get("actors", [])}
        if acts:
            info.append("actors: " + ", ".join(f"{k} = {v}" for k, v in acts.items()))
        for c in sc.get("cams", []):
            t = _when(c.get("t"), words)
            if t is None:
                continue
            shot = c.get("shot") or ("follow " + str((c.get("pos") or {}).get("actor", "")) if isinstance(c.get("pos"), dict) else "fixed")
            cut = bool(c.get("cut") or c.get("whip"))
            E.append((t, "cut" if cut and t > 0.05 else "start" if t <= 0.05 else "move",
                      f"camera {'WHIP ' + c['whip'] + ' ' if c.get('whip') else 'CUT to ' if cut else 'moves to '}{shot}"
                      + (f" on {c['a']}" if c.get("a") else "") + (f" + {c['b']}" if c.get("b") else "")
                      + (" (orbit)" if c.get("orbit") else "") + (" REWIND" if c.get("rewind") else "")))
            if c.get("shake"):
                E.append((t + 0.01, "shake", "camera shake"))
            if c.get("rewind"):
                E.append((t, "fx", f"VHS rewind {c['rewind']} s"))
        for a in sc.get("acts", []):
            t = _when(a.get("t"), words)
            clip = str(a.get("clip", a.get("act", "")))
            if t is not None and t > 0.2 and not re.search(r"idle", clip.lower()):
                E.append((t, "action", f"{a.get('actor', '')} ({acts.get(a.get('actor'), '')}) {clip}"))
        for f in sc.get("fx", []):
            t = _when(f.get("t"), words)
            if t is None:
                continue
            typ = f.get("type", "")
            if typ in ("text3d", "text", "title", "label", "bracket", "meter", "icon"):
                E.append((t, _kind_of_text(typ, _txt(f)), f"{typ} '{_txt(f)}'" + (f" on {f['actor']}" if f.get("actor") else "")))
            elif typ in ("projectile",):
                E.append((t, "action", f"projectile {f.get('id', '')} fired"))
            else:
                E.append((t, "fx", f"{typ}" + (f" on {f.get('actor') or f.get('on')}" if f.get("actor") or f.get("on") else "")
                          + (f" rate {f['rate']}" if f.get("rate") else "") + (f" '{_txt(f)}'" if _txt(f) else "")))
        for s_ in sc.get("sfx", []) if isinstance(sc.get("sfx"), list) else []:
            t = _when(s_.get("t"), words)
            if t is not None:
                info.append(f"scene.json asks for a {s_.get('kind', s_.get('type', 'sound'))} at {t:.2f}s")
        if sc.get("music"):
            info.append("the render already has music: NO extra bed")
    dj = _j(P(slug, "hf", "doc.json")) if os.path.exists(P(slug, "doc.json")) else None
    if dj and dj.get("shots"):                                     # doc3d: the build's resolved timeline (every time in seconds)
        engine = "doc3d"
        info.append("doc3d 3D documentary: a calm narrator over slow camera moves - soft transitions, a low ambient bed, sounds only on real events")
        if dj.get("music", "ambient"):
            info.append("the render already has its music bed (" + (dj["music"] if isinstance(dj.get("music"), str) else "ambient") + "): NO extra bed")
        for k, sh in enumerate(dj["shots"]):
            t, tr = float(sh.get("t", 0)), (sh.get("in") or {}).get("type") or "cut"
            what = f"shot {k + 1} set '{sh.get('set', '')}'" + (f" ({tr} {sh['in'].get('dur', 1)} s)" if tr != "cut" else "")
            E.append((t, ("cut" if tr == "cut" else "fx") if t > 0.05 else "start", what if tr == "cut" else what + " - a soft transition, no whoosh"))
        for x in dj.get("texts", []):
            t = x.get("t")
            if not isinstance(t, (int, float)):
                continue
            typ = x.get("type", "")
            txt = x.get("title") or x.get("text") or x.get("value") or ""
            E.append((float(t), "number" if typ == "count" else "text", f"{typ} '{txt}'" + (" (typed in)" if typ == "date" else "")))
        for sid, st in (dj.get("sets") or {}).items():
            for e in st.get("effects", []):
                t = e.get("t")
                if not isinstance(t, (int, float)):
                    continue
                if e.get("type") == "explosion":
                    E.append((float(t), "shake", f"EXPLOSION in set '{sid}' (a deep boom, the biggest moment)"))
                elif e.get("type") == "fire":
                    info.append(f"set '{sid}': fire from {t:.1f}s" + (f" to {e['until']:.1f}s" if isinstance(e.get("until"), (int, float)) else "")
                                + " - a quiet crackle layer fits while it is on screen")
        for f_ in dj.get("flashes", []):
            if isinstance(f_.get("t"), (int, float)) and f_.get("amount", .5) >= .5:
                E.append((float(f_["t"]), "fx", "flash (white-out)"))
    fc = _j(P(slug, "facecam.json"))
    if fc and fc.get("beats") is not None:                         # facecam / Head Cast: the build's resolved beats + jump cuts
        engine = "headcast" if str(fc.get("style") or "").lower() in HEADCAST_PRESETS else "facecam"
        built = (_j(P(slug, "hf_short", "short.json"), {}) or {}) if not sj else {}
        cfgb = [dict(b) for b in fc.get("beats", [])]
        for b in cfgb:
            b["_t"] = _when(b["at"], words, word=True) if b.get("at") is not None else _when(b.get("t"), words)
        rb = sorted(built.get("beats") or [], key=lambda b: b["t"])
        used, beats = set(), []
        for r in rb:
            if r.get("type") == "talkfx" and r.get("fx"):          # the build wrote the effect as rendered (fx, look, text, hits):
                beats.append({"type": "talkfx", "fx": r["fx"], "look": r.get("look"), "text": r.get("text"), "_hits": r.get("hits"),
                              "_t": r["t"], "_e": r.get("e"), "_full": r.get("full")})   # never matched to a config beat by start
                continue                                           # time (a beat trimmed past b-roll moves by more than 1.2 s)
            k = next((k for k, b in enumerate(cfgb) if k not in used and b.get("type") == r.get("type")
                      and (b["_t"] is None or abs(b["_t"] - r["t"]) < 1.2)), None)
            if k is not None:
                used.add(k)
            beats.append(dict(cfgb[k] if k is not None else {}, type=r.get("type"), _t=r["t"], _e=r.get("e"), _full=r.get("full")))
        if not rb and "beats" not in built:                        # no build yet: the config's beats (a built page that kept
            for b in cfgb:                                         # none - every talkfx skipped - has none to brief)
                if b["_t"] is not None:
                    e = _when(b.get("until"), words, after=b["_t"], word=True) if b.get("until") else None
                    beats.append(dict(b, _e=e if e is not None else b["_t"] + float(b.get("dur", 1.5)), _full=b.get("type") == "broll" and not b.get("over")))
        marks = []
        for b in beats:
            t, e = float(b["_t"]), float(b["_e"] or b["_t"] + 1.5)
            if b.get("type") == "broll":
                q = b.get("query") or os.path.basename(str(b.get("src", ""))) or _txt(b)
                if b.get("over"):
                    E.append((t, "fx", f"b-roll window over the face ({b['over']}): {q}"))
                else:
                    E.append((t, "cut", f"b-roll cut-away: {q}")); E.append((e, "cut", "back to the face")); marks += [t, e]
                continue
            if b.get("type") == "talkfx":
                E += _talkfx_events(b, t, e); continue
            full = bool(b.get("_full"))
            E.append((t, _kind_of_text(b.get("type"), _txt(b)), f"{b.get('type')} '{_txt(b) or _said(words, t, e)}'" + (" FULL-SCREEN (transition in)" if full else
                                                                                               " over the face" if b.get("over") else "")
                      + f" until {e:.2f}s"))
            if full:
                E.append((e, "cut", "back to the face")); marks += [t, e]
        for c in built.get("cuts") or []:
            if not any(abs(c - m) < 0.15 for m in marks):
                E.append((float(c), "cut", "jump cut on the face (zoom change)"))
        if built.get("music") or fc.get("music") not in (None, False, "none", "off"):
            info.append("the render already has a music bed (facecam music): NO extra bed")
    cl = _j(P(slug, "clips.json"))
    if cl and cl.get("shorts") and not E:
        engine = "podcast"
        for s in cl["shorts"]:
            segs = s.get("segments") or []
            info.append(f"clip {s.get('id')} '{s.get('title', '')}' ({sum(b - a for a, b in segs):.0f} s talk, style {s.get('style', cl.get('style', ''))}, "
                        f"{len(s.get('fx', []))} fx) -> sound-design it on its own: `brief {_proj(slug)}:{s.get('id')} projects/{_proj(slug)}/out/{s.get('id')}.mp4`")
    return _merge(E), info, engine


HEADCAST_PRESETS = ("gadzhi", "sander", "hormozi", "denzel", "louiskey", "leoduff")
ENGINE_NOTES = {
    "long-form": "Long-form: ~1 moment every 5-12 s. Whoosh on real transitions (a new place / chapter / template), not on every 4-8 s "
                 "cut; overlays and templates get a pop / click / typing as they appear; money -> cash; a riser only into a chapter's big number.",
    "shorts": "Shorts: a freeze frame = shutter + impact on the freeze; a reveal = ding / impact; whoosh on the cuts that change subject; "
              "the clip's own sound plays where the shot list says so (don't cover it).",
    "3d": "3D: whoosh on every camera CUT / WHIP that changes subject, an impact on hits + camera shakes, a slow / deep whoosh or riser "
          "into slow motion, a soft tick / pop on every 3D graphic (text3d, bracket, meter) as it appears; the creature's own sound "
          "(fetch it: wolf growl, bull snort) layered on its action.",
    "stickman": "Stickman: a pop on every prop / icon that appears, pencil / typing while text is hand-written, a whoosh on beat changes, "
                "body fall / impact on falls, cash on money, a ding on checks; one cartoon family (muaaz) fits best (cc0 when muaaz is not in the library below).",
    "facecam": "Facecam: jump cuts (zoom changes) stay SILENT; a whoosh on b-roll cut-aways and on full-screen device transitions, pops / "
               "clicks on overlays, cash on money, typing on typed text. The face carries the rest.",
    "headcast": "Head Cast: jump cuts / punch-ins stay SILENT; a whoosh or hit on full-screen slams / titles, a soft click on note cards "
                "and stats; keep it sparse - the speaker is the show.",
    "podcast clip": "Podcast clip: viral clips use almost NO effects - nothing on jump / camera cuts or the title; a soft whoosh on b-roll "
                    "cut-aways, a pop / click on graphics; the clip has its own music.",
    "stream clip": "Stream clip: the stream's own sound is the show (laughs, the crowd, the room) - never cover it. Jump / camera cuts stay "
                   "SILENT; sounds go on the STORY moments only: a low boom on each colour wash (tint), a crackle on each glitch_bw, a soft "
                   "swoosh on a burn, a light tick on typed stage directions at most, an impact on the verdict / stamp emoji slam. Follow the "
                   "STYLE SOUND line above for the bed (its level under the voice and the drop-out before the payoff).",
    "hookdoc": "Hook doc (Viet Documentary): the REAL CLIPS play with their own voice - their words are the evidence: nothing over them "
               "(a soft whoosh INTO a clip on its first frame at most, nothing on its way out, no riser whose build-up runs over a "
               "clip - a pill right after a clip gets its pop / hit alone). Narration footage cuts every 3-5 s: a "
               "whoosh only on real changes (a new place, a CHAPTER CARD - a paper / page-turn swoosh -, a torn-paper wipe, framed "
               "panels), never on every footage cut; a soft pop on each fact pill; low impacts for a reveal. Mysteries / cold cases: "
               "calm, low sounds.",
}


def _raw_clip(slug):
    """a stream clip mastered on the stream's own sound (clip.json "sound": "raw", Crew Colors): no sound pass"""
    return bool(_clip_id(slug)) and _clip_built(slug).get("sound") == "raw"


def _raw_msg(slug):
    r = _own_rules(slug)                               # (this request's own rules: a general taste line never asks a raw clip for sound)
    asks = re.search(r"\b(music|bed|sound effects?|sfx|boom|whoosh)\b", r.lower()) and not re.search(r"(?<![a-z])no (music|sound effects?|sfx)\b", r.lower())
    return (f"[sound] {slug} is a RAW-sound stream clip (clip.json \"sound\": \"raw\", the style's own -13 LUFS master): NO sound pass - "
            f"deliver projects/{_proj(slug)}/out/{_clip_id(slug)}.mp4 as it is (the sound-design skill's exception)."
            + (" The member's rules mention music / sound effects: if they really ask for them, `apply ... --force` after writing "
               "cues.json by hand." if asks else ""))


def _stream_items(slug, c, b):
    """a STREAM clip (clip.json "engine": "stream"): its own resolved timeline - pieces, the stage directions (labels, typed / popped),
    the fx marks (zoom / dip / glitch_bw / grade / burn / counter / chat / tint / emoji ... at their OUTPUT times), the end hold / verdict"""
    E, info = [], []
    pieces = [tuple(x) for x in b.get("pieces") or []]
    o = float(b.get("head") or 0)
    for k, (a, bb) in enumerate(pieces):
        if k:
            E.append((round(o, 3), "cut", "camera cut (source)" if abs(a - pieces[k - 1][1]) < 0.05 else "jump cut (a pause / line removed)"))
        o += bb - a
    for l in b.get("labels") or []:
        if l.get("verdict"):
            E.append((float(l["oa"]), "text", f"VERDICT card '{l.get('text') or ''}' typed on the frozen last frame (vignette, fade to black;"
                      " its emoji slam is the fx line below)"))
        else:
            E.append((float(l["oa"]), "text", f"stage direction *{str(l.get('text') or '').upper()}* (typed in the caption layer) until {float(l['ob']):.2f}s"))
    for m in b.get("fx_events") or []:                    # exact output starts (the fx marks are sheet times)
        ty = str(m.get("type") or "")
        if ty in ("tint", "glitch_bw", "dip", "burn", "zoom", "grade", "emoji", "emoji_slam", "counter", "chat", "scribble", "harrow", "badge",
                  "tag", "flash", "colorwash"):
            E.append((float(m["a"]), "fx", {"tint": "tint (a colour wash = a story turn)", "colorwash": "tint (a colour wash = a story turn)",
                                            "glitch_bw": "glitch into B&W", "emoji_slam": "emoji SLAM on the end card"}.get(ty, ty)
                      + (f" until {float(m['b']):.2f}s" if m.get("b") and float(m["b"]) - float(m["a"]) > 0.05 and ty not in ("emoji_slam",) else "")))
    if b.get("end") in ("hold", "verdict") and b.get("end_hold"):
        E.append((round(float(b["total"]) - float(b["end_hold"]), 3), "cut", f"END HOLD: the last frame frozen {b['end_hold']} s ({b['end']})"))
    if b.get("payoff_t") is not None:
        info.append(f"the payoff (punchline / success) is at {b['payoff_t']:.2f}s")
    if b.get("sound_note"):
        info.append("STYLE SOUND (this beats the house bed rules below): " + b["sound_note"])
    sb = b.get("sound_bed") or {}
    if sb:
        info.append(f"bed level: {sb.get('db')} dB under the voice" + (f", a {sb.get('stop_before_payoff')} s drop-out right before the payoff"
                                                                     if sb.get("stop_before_payoff") else "") + (f", mood: {sb.get('mood')}" if sb.get("mood") else ""))
    if b.get("mixed"):
        info.append("the clip already has music (its generated bed): NO extra bed")
    return _merge(E), info, "stream clip"


def _clip_items(slug, words):
    c, b = _clip(slug), _clip_built(slug)
    if b.get("engine") == "stream":
        return _stream_items(slug, c, b)
    cl = _j(P(slug, "clips.json"), {}) or {}
    pieces, h0 = _clip_pieces(slug)
    E, info = [], []
    out = lambda t: (None if _to_out(pieces, t) is None else round(h0 + _to_out(pieces, t), 3))
    o = h0
    for k, (a, bb) in enumerate(pieces):
        if k:
            E.append((round(o, 3), "cut", "camera cut (source)" if abs(a - pieces[k - 1][1]) < 0.05 else "jump cut (a pause / line removed)"))
        o += bb - a
    talk_end = o
    if c.get("title") and (_clip_built(slug).get("engine") != "stream"):   # stream styles show no title
        E.append((0.0, "text", f"title '{re.sub(r'[*|]', '', c['title'])[:40]}' (first 3 s)"))
    for k, x in enumerate(c.get("head") or []):
        E.append((round(sum(float(y["dur"]) for y in c["head"][:k]), 3), "cut", f"head footage {os.path.basename(str(x.get('src', '')))}"))
    for k, x in enumerate(c.get("tail") or []):
        E.append((round(talk_end + sum(float(y["dur"]) for y in c["tail"][:k]), 3), "cut", f"tail footage {os.path.basename(str(x.get('src', '')))} (payoff)"))
    tfx_ok = b.get("talkfx")                                       # talkfx fx really rendered (None = a build from before it)
    for k, f in enumerate(c.get("fx", [])):
        a = out(float(f["a"])) if isinstance(f.get("a"), (int, float)) else None
        if a is None:
            continue
        if f.get("type") == "talkfx" and tfx_ok is not None and k not in tfx_ok:
            continue                                               # skipped by the build: not in the video, no sound for it
        e = out(float(f["b"])) if isinstance(f.get("b"), (int, float)) else None
        if f.get("type") == "broll":
            q = f.get("query") or os.path.basename(str(f.get("src", ""))) or _txt(f)
            E.append((a, "cut", f"b-roll cut-away: {q}"))
            if e:
                E.append((e, "cut", "back to the speaker"))
        elif f.get("type") == "talkfx":
            E += _talkfx_events(f, a, e)
        else:
            E.append((a, _kind_of_text(f.get("type"), _txt(f)), f"{f.get('type')} '{_txt(f)}'" + (f" until {e:.2f}s" if e else "")))
    if c.get("emph"):
        info.append("punch words: " + ", ".join(map(str, c["emph"])))
    mus = c.get("music", cl.get("music"))
    if mus not in (None, False, "none", "off", ""):
        info.append(f"the clip already has music ({mus}): NO extra bed")
    return _merge(E), info, "podcast clip"


def _hookdoc_items(slug, hd):
    """a hook doc's timeline as studio/hookdoc.build lays it out, in OUTPUT time: every real clip (its own voice plays: the show) with
    what it says, every narration shot piece clipped to its voice-over range (footage, FRAME panels, CHAPTER paper card, TORN wipe),
    the cover footage over a clip and the clip's own picture after it, and the fact pills"""
    E_, E, info = hd["E"], [], []
    cr = {}                                                        # channel names, as hookdoc.Project credits them
    for f in (P(slug, "pool", "films.json"), P(slug, "src", "clips.json")):
        reg = _j(f, {})
        cr.update({k: v.get("channel") or "" for k, v in reg.items() if isinstance(v, dict)} if isinstance(reg, dict) else {})
    cr.update(E_["credits"] if isinstance(E_.get("credits"), dict) else {})
    for c in hd["clips"]:
        name, a, b, o, cap = c
        said = " ".join(w["w"] for w in _hd_clip_words(slug, c))
        E.append((round(o, 3), "cut" if o > 0.05 else "start", f"REAL CLIP {name}" + (f" ({cr[name]})" if cr.get(name) else "")
                  + f" plays WITH ITS OWN VOICE until {o + b - a:.2f}s" + (" (caps captions)" if cap else "")
                  + (f" - says: {said[:70]}" if said else "")))
    for c in E_.get("cover") or []:                                # OUTPUT time: footage over a clip whose source starts on black / a bumper
        if not (isinstance(c, (list, tuple)) and len(c) >= 3 and all(isinstance(x, (int, float)) for x in c[:2])):
            continue
        ct, ce = float(c[0]), float(c[0]) + float(c[1])
        k = next(((o, o + b - a) for _, a, b, o, _ in hd["clips"] if o - 0.01 <= ct < o + b - a), None)
        if k:                                                      # (hookdoc.build draws a cover only over a clip)
            if ct > k[0] + 0.05:
                E.append((round(ct, 3), "cut", f"cover footage {c[2]} over the clip (its voice goes on)"))
            if ce < k[1] - 0.05:
                E.append((round(ce, 3), "cut", f"the clip's own picture (after the cover footage {c[2]})"))
    shots = sorted((s for s in E_.get("shots") or [] if isinstance(s, (list, tuple)) and len(s) >= 3 and isinstance(s[0], (int, float))),
                   key=lambda s: float(s[0]))
    vo_end = max([b for _, b, _ in hd["vo"]] + [0.0])
    nm = lambda z: str(z).split("@")[0]                            # "film@second" -> film
    seen = set()
    for va, vb, o in hd["vo"]:                                     # narration footage: each shot runs until the next one, inside the
        after = any(abs(co + cb - ca - o) < 0.01 for _, ca, cb, co, _ in hd["clips"])   # range it is in (a clip between ranges splits it)
        for i, s in enumerate(shots):
            vt, film, x = float(s[0]), s[1], s[2]
            ve = float(shots[i + 1][0]) if i + 1 < len(shots) else max(vo_end, vt + 0.5)
            s0, s1 = max(vt, va), min(ve, vb)
            if s1 - s0 < 0.4:
                continue
            t, x = round(o + s0 - va, 3), (x if isinstance(x, (list, tuple)) else [x])
            what = (f"CHAPTER CARD '{x[1] if len(x) > 1 else ''}' (tan paper + polaroid clip, the title slides in)" if film == "CHAPTER"
                    else f"torn-paper wipe to {nm(x[0])}" if film == "TORN"
                    else f"{len(x)} framed panels ({', '.join(nm(z) for z in x)})" if film == "FRAME" else f"footage {film}")
            again = "" if i not in seen else " (the same shot again after the clip)" if after else " (the same shot again)"
            seen.add(i)
            E.append((t, "cut" if t > 0.05 else "start", f"shot {i} {what}{again}"))
    for p in E_.get("pills") or []:                                # fact pills: voice-over time, like the shots
        if isinstance(p, (list, tuple)) and len(p) >= 3 and all(isinstance(x, (int, float)) for x in p[:2]):
            t = _hd_out(hd["vo"], float(p[0]))
            if t is not None:
                E.append((t, _kind_of_text("pill", p[2]), f"fact pill '{p[2]}' until {t + float(p[1]):.2f}s"))
    if hd["clips"]:
        info.append(f"{len(hd['clips'])} REAL CLIP(S) play with their own voice ({sum(b - a for _, a, b, _, _ in hd['clips']):.1f} s of the "
                    "video, the REAL CLIP lines below) - their words are not in the word times: keep every effect off them")
    return _merge(E), info, "hookdoc"


def _has_music(slug, info=None):
    info = info if info is not None else items(slug)[1]
    return any("NO extra" in i for i in info)


def timeline(slug, video=None):
    """(lines for the brief, picture cuts): the engine's exact cuts when it has them, else scene detection on the video"""
    E, info, engine = items(slug, video)
    L = [f"  ({x})" for x in info] + [f"{t:7.2f}s  {k:6s} {w}" for t, k, w in E]
    cuts = sorted({round(t, 2) for t, k, w in E if k == "cut" and t > 0.2})
    if not cuts and video and os.path.exists(video):
        cuts = _cuts_from_video(video)
    return L, cuts


def _shorts_devices(slug):
    """(t, kind, what) of the shorts.json devices (top level and per shot), times resolved on the voice words"""
    sj = _j(P(slug, "shorts.json")) or {}
    devs = list(sj.get("devices") or []) + [d for sh in sj.get("shots") or [] for d in sh.get("devices") or []]
    if not devs:
        return []
    W = _j(P(slug, "words.json"), {}) or {}
    W = W.get("words", W) if isinstance(W, dict) else W
    try:
        from studio.shorts import when
    except Exception:
        when = None
    out = []
    for d in devs:
        if d.get("type") == "blurbox":
            continue
        t = d.get("t")
        if t is None and d.get("at") is not None and when:
            try:
                t = when(d["at"], W)
            except (SystemExit, Exception):
                t = None
        if isinstance(t, (int, float)):
            txt = d.get("text") or d.get("top") or d.get("label") or d.get("emoji") or ""
            out.append((float(t), "fx" if d.get("type") in ("freeze", "reveal", "punch", "flash", "spotlight") else _kind_of_text(d.get("type"), txt),
                        f"{d.get('type')} {str(txt)[:24]}".strip()))
    return sorted(out)


# ------------------------------------------------------------------ the library: SFX families + where each file peaks
FAMILIES = {"core": "the base pack: clean cinematic / UI whooshes, swooshes, clicks, dings, risers, impacts, glitches, typing",
            "muaaz": "Muaaz pack: pops, cartoon / UI dings, whooshes, impacts, risers, cash, comedic",
            "cc0": "free CC0 pack (freesound.org, ships to every member - library/sfx/CREDITS-cc0.md): short / airy / deep whooshes + swooshes, "
                   "punchy / soft / cinematic impacts + a sub drop, tension risers + reverse-crash swells, bubble pops, UI / keyboard clicks, "
                   "notification / success / sparkle dings, cash register + coins, digital glitches + a zap, page flips, keyboard typing - "
                   "a clean all-round set, the default family on a PC without the core / Muaaz packs",
            "kenney": "Kenney (CC0): physical foley - footsteps, wood, metal, glass, cloth, body falls, punches, lasers",
            "podpack": "podcast editor's pack: premium smooth whooshes, risers, granular button clicks, typing - clean and modern, fits talking-head / podcast clips",
            "kenyset": "Kenyset pack (this PC only): modern creator UI sounds - soft pops, clicks, dings, notifications, swooshes, sci-fi glitches; great for talking-head / text-heavy shorts",
            "football": "football match (CC0 real stadium recordings, + Mixkit on this PC): crowd ambience / chant beds (12 s loops), goal roars, 'ooh' on a miss, "
                        "applause, referee whistles (short, double = foul, long, full-time triple), ball kicks (soft pass, hard shot), ball in the net, "
                        "ball on the post; no commentary - only for football footage, layered with the video's own family",
            "web": "fetched on this PC (Mixkit / YouTube): specific real sounds (animals, crowds, machines)"}


def family(f):
    f = os.path.basename(str(f))
    return "web" if f.startswith("web-") else "football" if "-football-" in f else "kenyset" if "-kenyset-" in f else "podpack" if "-podpack-" in f else "kenney" if "-kenney-" in f else "muaaz" if "-muaaz-" in f else "cc0" if "-cc0-" in f else "core"


_PK = {}


def peak_info(path):
    """{"peak": s, "onset": s, "dur": s} of a sound file: where its loudest moment is (10 ms RMS envelope) - cached in
    <its folder>/PEAKS.json (keyed by size, so a re-fetched file is measured again)"""
    d, f = os.path.dirname(path), os.path.basename(path)
    cache = _PK.setdefault(d, _j(os.path.join(d, "PEAKS.json"), {}) or {})
    size = os.path.getsize(path)
    if (cache.get(f) or {}).get("size") == size:
        return cache[f]
    import numpy as np
    try:
        import soundfile as sf
        y, sr = sf.read(path, always_2d=True, dtype="float32")
        y = y.mean(axis=1)
    except Exception:
        import librosa
        y, sr = librosa.load(path, sr=None, mono=True)
    fr, hop = max(64, int(0.010 * sr)), max(32, int(0.005 * sr))
    if len(y) < fr:
        cache[f] = {"size": size, "peak": 0.0, "onset": 0.0, "dur": round(len(y) / sr, 3)}
        return cache[f]
    n = 1 + (len(y) - fr) // hop
    idx = np.arange(fr)[None, :] + hop * np.arange(n)[:, None]
    rms = np.sqrt((y[idx] ** 2).mean(axis=1) + 1e-12)
    k = int(np.argmax(rms))
    on = int(np.argmax(rms > rms[k] * 0.1))
    cache[f] = {"size": size, "peak": round((k * hop + fr / 2) / sr, 3), "onset": round((on * hop) / sr, 3), "dur": round(len(y) / sr, 3)}
    cache["_dirty"] = True
    return cache[f]


def _save_peaks():
    """the measured peaks back to <folder>/PEAKS.json: merged with what another process measured meanwhile (range designers run
    `check` at the same time) and written whole (a temp file + one rename) - never a half-written cache"""
    for d, cache in _PK.items():
        if cache.pop("_dirty", False):
            p = os.path.join(d, "PEAKS.json")
            try:
                disk = _j(p, {}) or {}
                disk.update({k: v for k, v in cache.items() if not k.startswith("_")})
                _put_json(p, disk, indent=0, sort_keys=True)
            except (OSError, TypeError, ValueError):
                pass


BEDLIKE = re.compile(r"ambien|crowd|footstep|rain|wind|bed|loop|breath|room|traffic|applause|cheer|gallop|running|drone|howl")


def align_mode(c, legacy=False):
    a = c.get("align")
    if a in ("start", "peak"):
        return a
    if legacy:
        return "start"
    name, p = c.get("file", "").lower(), sfx_path(c.get("file", ""))
    if "riser" in name:
        return "peak"
    if not p or peak_info(p)["dur"] >= 3.0 or BEDLIKE.search(name):
        return "start"
    return "peak"


def cue_start(c, legacy=False):
    """the time the FILE starts: t minus the file's peak offset (peak alignment), or t ("align": "start" / old cues.json)"""
    t, p = float(c.get("t", 0)), sfx_path(c.get("file", ""))
    return round(t - peak_info(p)["peak"], 3) if p and align_mode(c, legacy) == "peak" else t


def cue_moment(c, legacy=False):
    """the moment a cue marks: t in v2; old files: start + peak for the cues that peak-align"""
    t, p = float(c.get("t", 0)), sfx_path(c.get("file", ""))
    if legacy and p and align_mode(c, False) == "peak":
        return round(t + peak_info(p)["peak"], 3)
    return t


def _legacy(d):
    return int((d or {}).get("v", 1) or 1) < 2


def catalog(sad=False):
    """the library by SFX FAMILY, then category: every file name + length - the agent picks by what the NAME says. sad (a sad /
    serious topic, _sfx_mood): every harsh / combat / comedic file (_feel) is marked NOT on this topic"""
    idx = _j(os.path.join(SFX, "INDEX.json"), {}) or {}
    meta = _j(os.path.join(SFX, "INDEX_META.json"), {}) or {}
    no = lambda f: ", NOT on this topic" if sad and _feel(f)[0] == "harsh" else ""
    by = {}
    for cat in sorted(idx):
        for f in idx[cat]:
            if os.path.exists(os.path.join(SFX, f)) and ((meta.get(f, {}).get("lufs") or -20) > -45):
                by.setdefault(family(f), {}).setdefault(cat, []).append(f"{f} ({meta.get(f, {}).get('dur', '?')}s{no(f)})")
    out = []
    for fam in ("core", "muaaz", "cc0", "podpack", "kenney"):
        if fam in by:
            out.append(f"### family {fam} - {FAMILIES[fam]}")
            out += [r for cat, fs in by[fam].items() for r in _rows(f"- {cat} ({len(fs)}):", fs)]   # a big category: several lines
    lidx = _j(os.path.join(LOCAL, "INDEX.json"), {}) or {}
    lmeta = _j(os.path.join(LOCAL, "INDEX_META.json"), {}) or {}
    for cat in sorted(lidx):
        for f in lidx[cat]:
            if os.path.exists(os.path.join(LOCAL, f)):
                by.setdefault(family(f), {}).setdefault(cat, []).append(f"{f} ({lmeta.get(f, {}).get('dur', '?')}s{no(f)})")
    for fam in ("kenyset", "football"):                            # these two have files on this PC only (library/sfx_local) too
        if fam in by:
            out.append(f"### family {fam} - {FAMILIES[fam]}")
            out += [r for cat, fs in by[fam].items() for r in _rows(f"- {cat} ({len(fs)}):", fs)]
    web = _j(os.path.join(WEB, "INDEX.json"), {}) or {}
    if web:
        out.append(f"### family web - {FAMILIES['web']}")
        out += _rows("", [f"{f} ({v.get('dur', '?')}s, {v.get('title', '')[:40]}{no(f)})" for f, v in web.items()])
    return "\n".join(out)


RULES = """## Rules (what good sound design is - the member's own rules below override these)
- "t" is THE MOMENT: the cut frame, the hit, the word, the payoff. The mix lines the file's LOUDEST point up with t by itself (a
  whoosh peaks ON the cut frame, an impact hits on t, a riser tops out ON the payoff) - never subtract lead-in times yourself.
  Beds / loops / footsteps / ambience (>= 3 s) start at t instead; force either with "align": "peak" | "start".
- Sounds sit UNDER the voice: vol 0.15-0.45 (0.5-0.7 only for a hook impact or a real explosion / punch on screen). Never louder than the voice.
- A sound belongs to ITS moment and ITS scene: it starts on the thing (the bite, the word, the cut) and stops at the next picture cut
  (that is the default - "until": "cut"; the mix fades it out there). A wolf howl must not keep going over the next shot of the runner.
  Pick a file whose length fits the scene; use "until": <s> to stop it earlier, "full" only for a riser / ambience meant to carry.
- ONE SFX FAMILY per video: take every whoosh / swoosh / pop / click / ding / riser / impact from ONE family (core, muaaz, cc0 OR kenyset -
  see the library below; a family that shows only a few files is not installed on this PC: take cc0). kenney is physical foley (footsteps, wood, metal, glass, falls) - only when the picture shows that action; web =
  specific real sounds the library lacks (animals, crowds, machines). `check` warns when more than 2 families are mixed.
- LAYERS are good when the picture has several sources at once: the wolf snarl AND the runner's footsteps AND the breathing - each one
  its own cue at the same time (max 3 at once). The mix ducks every effect under the voice, but keep each layer quiet (0.15-0.35).
- Density: count MOMENTS (cues within 0.35 s of each other = one moment): shorts ~1 moment every 2-5 s, long-form ~1 every 5-12 s.
  Nothing in 0.0-0.4 s except the hook impact / whoosh. The video must not feel busy.
- TEXT ON SCREEN gets its sound: a title / label / number / 3D text appearing -> a soft pop, click, swoosh or typing (letters typed in)
  on the exact frame it appears; a counter rolling -> ticks or a riser ending on the final number. NEVER a pop on every caption word
  (check warns on accents that sit on caption words with nothing appearing on screen).
- Every cue has a REASON on screen or in the words at that exact time: a cut / transition -> a short whoosh or swoosh (<= 0.9 s,
  t = the cut); a number / stat / reveal appears -> impact or ding; money -> cash; text typing -> typing; a list item pops -> pop or
  click; a punch / fall / gunshot / explosion / glass on screen -> that exact sound; a joke / awkward beat -> comedic (sparingly).
  Pick the file whose NAME matches best (read the names - e.g. "cash-register" for a purchase, "bone-crack" only for a real crack,
  "magic-wand-whoosh" for something appearing, "camera-shutter" for a photo / freeze).
- RISERS only before a REAL payoff (a hit, a number, the reveal), max ~1 per 20 s: t = the payoff moment, and put the impact / number
  cue on that same moment. check warns on a riser with no impact or number within 0.3 s after it tops out.
- Vary: never the same file twice within 30 s, and never the same category three times in a row.
- Serious topics (death, war, disasters, crime): no comedic, cartoon or combat sounds (a sword / blade / chop / slash / punch / swing /
  stick swoosh, a boing) unless the picture shows exactly that thing; low impacts and soft / light / low whooshes only.
- MUSIC: if the rendered video has no music yet (3D, stickman, most shorts) and the member's rules allow it, add ONE bed from Kevin
  MacLeod (free, CC BY 4.0): `.venv/Scripts/python.exe -m studio.sounddesign music "<mood words: tense, dark, epic, upbeat, mystery...>" 3`
  prints matching pieces (downloaded to library/music_web) -> "music": {"file", "db": -22, "from", "to"}. The mood follows the TOPIC
  (the Music line below names it): deaths / a crash / a disaster = somber, mysterious - never a grooving / bouncy / upbeat / bright
  piece (read each piece's feel); a calm guide = calm, relaxed. The mix keeps it -20..-25 dB
  under the voice and carves a 1-4 kHz pocket while the voice speaks. EDIT it with the story: "stops": [t] = the music cuts out for
  ~1.5 s on the payoff line ([t, secs] for 1-3 s) then returns; "lifts": [t] = a swell into a topic change (problem -> solution, the
  "But" turn); it ends on a beat with a reverb tail by itself ("tail": false = a plain fade). One bed per video, never a song with
  vocals. Videos that already have music: no bed.
- The library lacks something the picture needs (an animal, a specific machine or vehicle, weather, a crowd)? Fetch it yourself:
  `.venv/Scripts/python.exe -m studio.sounddesign fetch "<what, 2-4 words>" 2` (e.g. "wolf growl", "jet flyby", "crowd cheering") - it
  downloads + trims to library/sfx_web/ and prints the file names: use them in cues.json like library files. At most ~6 fetches."""
RULES = RULES.replace(".venv/Scripts/python.exe", PY)               # (this PC's Python - a Mac's .venv/bin/python)


# ------------------------------------------------------------------ split designers: one agent per time range of a long video
SINGLE_ENGINES = ("shorts", "podcast clip", "stream clip", "podcast", "facecam", "headcast")   # one designer always (short timelines;
#                                                                  talking heads keep their sounds sparse - the speaker is the show)
# 2026-11-29 (the token savers' review, item 3): the designers start NOT in the background, so on a request that makes several videos
# (podcast / stream clips, Shorts Studio shorts, Head Cast's) a chat that took each one's designer + gap filler in turn waited N times
# as long as the background agents did side by side (the page promises up to 3 sound agents at a time) - they start together instead
SEVERAL = ("several clips / shorts / videos of one request (podcast / stream clips, Shorts Studio, Head Cast): brief EVERY finished one "
           "first, then ONE message with all their designers, then gaps for each + ONE message with all their GAP FILLERs - side by "
           "side, each group back in one turn (never one video's designer and gap filler after another's)")


def videos_of(j):
    """how many videos a page request makes, each with its own sound pass (SEVERAL): its podcast / stream clips (options.shorts), its
    Shorts Studio shorts (count), Head Cast's shorts + its long video; any other request 1"""
    o, kind = ((j or {}).get("options") or {}), (j or {}).get("kind")
    try:
        if kind == "podcast":
            return max(1, int(o.get("shorts") or 0))
        if kind == "shorts":
            return max(1, int(o.get("count") or 1))
        if kind == "headcast":
            return max(1, (int(o.get("shorts") or 0) if o.get("output") in ("short", "both") else 0)
                       + (o.get("output") in ("long", "both")))
    except (TypeError, ValueError, AttributeError):                # a broken value: one video, as before
        pass
    return 1


def several(slug):
    """True for one video of a request that makes several (SEVERAL): a podcast / stream clip <slug>:<clip id> whose clips.json holds
    more than one, a Shorts Studio short or a Head Cast video (<request>_N / <request>_long) of a request with more than one"""
    try:
        if _clip_id(slug):
            return len((_j(P(slug, "clips.json"), {}) or {}).get("shorts") or []) > 1
        m = re.match(r"(.+)_(?:\d+|long)$", _proj(slug))
        return bool(m) and videos_of(_j(P(m.group(1), "job.json"), {}) or {}) > 1
    except (TypeError, AttributeError):                            # a broken file: one video, as before
        return False


# the music bed reads the TOPIC, word by word (2026-11-07: "Master Disorder" - Dark, Grooving, Intense - was the bed of a jet crash in
# which nine people died, and of a calm GTA guide: the old pick read "skill" as "kill", "warehouse" as "war", "winter" as "win" and
# took any piece when none fitted). Deaths / a disaster = a somber, mysterious, dark-ambient bed ("Dark, Mysterious, Somber"), never a
# grooving / bouncy / upbeat / bright one; a game's own violence (GTA: "kill", "dead", "crash") is gameplay, not a tragedy.
# "bodies" is a death word only next to one (2026-11-08 review: a script about car bodies - "steel bodies", "the bodies of these
# cars" - read as a tragedy, and so would celestial / governing / student bodies): bodies found / recovered / identified, the
# bodies of the victims / crew / passengers ... - a real death story has its died / killed / victims words anyway
_BODIES = (r"(?:recovered|found|identified|unidentified|charred|burned|burnt|lifeless|pulled|buried|discovered|retrieved|repatriated) "
           r"(?:the |their |all |both |\w+ )?bodies|bodies (?:were|was|have been|had been) (?:never )?(?:found|recovered|identified|"
           r"pulled|buried|discovered|retrieved|returned|repatriated|brought)|bodies of (?:the |all |both |his |her |their )?(?:\w+ )?"
           r"(?:victims?|dead|deceased|crew|passengers?|missing|soldiers|miners|climbers|sailors|pilots?|fallen)")
DEATHW = re.compile(r"\b(deaths?|died|dies|dead|killed|killing|fatal(?:ly|ities)?|victims?|perished|" + _BODIES + r"|funerals?|"
                    r"mourn(?:s|ed|ing|ers)?|lost their lives|death toll|murder(?:ed|s)?|massacre)\b")
TRAGEDYW = re.compile(r"\b(deaths?|died|dies|dead|killed|killing|fatal(?:ly|ities)?|victims?|perished|" + _BODIES + r"|funerals?|"
                      r"mourn(?:s|ed|ing|ers)?|"
                      r"lost their lives|death toll|murder(?:ed|s)?|massacre|tragedy|tragedies|tragic(?:ally)?|disasters?|crash(?:ed|es)?|"
                      r"accidents?|wreckage|memorials?|survivors?|sank|explosion|collapsed?)\b")
SERIOUSW = re.compile(r"\b(wars?|warfare|murder\w*|crimes?|criminals?|cancer|suicide|bombs?|bombing|terror\w*|violence|violent|abuse|"
                      r"kidnap\w*|crash(?:ed|es)?|disasters?|victims?|deaths?|died|killed|shot dead|drown(?:ed|ing)?)\b")
# a VIDEO GAME is told by video-game words only (2026-11-08 review: "players", "game", "trophy" are a football team's words too - a
# Chapecoense / Kobe Bryant / Hillsborough crash read as a game, skipped the tragedy check and got a driving / action bed); the
# everyday ones count only next to those
GAMEW = re.compile(r"\b(gta|gameplay|rockstar|playstation|ps[45]|xbox|nintendo|dlc|multiplayer|npcs?|respawn(?:s|ed|ing)?|in-game|"
                   r"speedruns?|cheat codes?|boss fights?|leaderboards?|quests?|loot|xp|gamers?|video ?games?|consoles?|"
                   r"open[- ]world|side missions?)\b")
GAMEW_SOFT = re.compile(r"\b(game|games|players?|trophy|trophies|achievements?|unlock(?:s|ed|able)?|steam|missions?)\b")
# a GUIDE says so ("guide", "tutorial", "walkthrough", "for beginners", "step by step", "checklist"); "chapter", "how to", "tips" are
# ordinary narration - a survival story ("how to find water"), a chaptered mystery, "the tips of the wings" became a calm guide -
# so they count only in a game video or next to a real guide word
GUIDEW = re.compile(r"\b(guides?|tutorials?|walkthroughs?|beginners?|step by step|checklist)\b")
GUIDEW_SOFT = re.compile(r"\b(chapters?|tips|how to|day one plan)\b")
ACTIONW = re.compile(r"\b(wol(?:f|ves)|attack(?:s|ed)?|surviv\w*|danger\w*|fight(?:s|ing)?|sharks?|bears?|predators?|kill(?:s|ed|ing|er)?)\b")
MONEYW = re.compile(r"\b(money|rich|habits?|win(?:s|ning)?|success\w*|business\w*|brain|psycholog\w*)\b")
SPORTW = re.compile(r"\b(goals?|penalt(?:y|ies)|match(?:es)?|keepers?|strikers?|teams?|games?)\b")
LIGHT = r"grooving|bouncy|upbeat|bright|groovy|humorous|happy|funny|playful|quirky|cheerful|silly|comedic|uplifting"
BED = {   # topic -> (mood words for the pick, feels the bed must NOT have: the piece's INDEX.json "feel")
    "tragedy": ("somber mysterious dark", LIGHT + r"|action|aggressive|driving|epic"),
    "serious": ("dark tense", LIGHT),
    "guide": ("calm relaxed curious", r"aggressive|intense|eerie|unnerving|dark"),
    "action": ("tense action suspense", None), "money": ("upbeat bright", None), "sport": ("driving sport", None),
    "": ("mystery curious", None)}


def _topic(text):
    """(topic, why) for a video's music bed from its words: "tragedy" (deaths / a disaster), "serious" (war, crime ...), "guide" (a
    guide / how-to), "action", "money", "sport" or "" - each counted as whole words (never "skill" for kill, "warning" for war)"""
    t = (text or "").lower()
    hits = lambda rx: [m.group(0) for m in rx.finditer(t)]
    say = lambda ws: ", ".join(f"{w} x{ws.count(w)}" for w in sorted(set(ws), key=lambda w: (-ws.count(w), w))[:3])
    tr, de, ga = hits(TRAGEDYW), hits(DEATHW), hits(GAMEW)
    k = max(1, len(t.split())) / 1000                              # per 1,000 words: two "died" in a long biography are no tragedy
    gall = ga + (hits(GAMEW_SOFT) if len(ga) >= 3 else [])         # (players / game / trophy count only next to game words)
    game = len(ga) >= 3 and len(gall) >= 2 * len(tr)               # a game video: its violence is gameplay ...
    deaths = len(de) >= max(3, 2 * k) and 3 * len(de) >= len(gall)  # ... unless people die all through it (a real death, told)
    if (not game or deaths) and de and len(tr) >= max(3, 2 * k):
        return "tragedy", f"the words are about deaths / a disaster ({say(tr)})"
    se = hits(SERIOUSW)
    if (not game or deaths) and len(se) >= 2:
        return "serious", f"a serious topic ({say(se)})"
    gu = hits(GUIDEW)
    gu += hits(GUIDEW_SOFT) if game or gu else []                  # (chapters / how to / tips: in a game video or a real guide)
    if len(gu) >= max(3, k):
        return "guide", f"a guide ({say(gu)}{'; a game: its violence is gameplay' if game and (tr or se) else ''})"
    for name, rx in (("action", ACTIONW), ("money", MONEYW), ("sport", SPORTW)):
        ws = hits(rx)
        if ws:
            return name, say(ws)
    return "", "no stronger topic in the words"


def _topic_bed(text):
    """(mood words, why, feels to avoid) of the topic alone (_topic + BED; people dying in an action / money / sport story: never a
    light bed either)"""
    k, why = _topic(text)
    mood, avoid = BED[k]
    if k in ("action", "money", "sport") and DEATHW.search((text or "").lower()):   # people die in it: never a light bed either
        avoid, why = LIGHT, why + "; people die in it"
    return mood, why, avoid


def _bed_mood(text, rules_mood=None, sb=None, taste_mood=None):
    """(mood words, why, feels to avoid) of a video's music bed - the member's rules' mood wins (no filter: their words), then the
    mood of their remembered taste (taste_mood: studio.taste's sound lines, 2026-11-23) - only where the topic does not avoid it
    ("calm piano" still beds a tragedy, "upbeat" never: only the request's own rules lift a topic's guard) and with the topic's
    filter -, then a stream style's own bed mood, then the topic (_topic). auto and the split brief pick the bed the same way."""
    if rules_mood:
        return rules_mood, f"the member's rules ask for '{rules_mood}'", None
    aside = ""
    if taste_mood:
        mood, why, avoid = _topic_bed(text)
        if not (avoid and re.search(rf"\b(?:{avoid})\b", taste_mood)):
            return taste_mood, (f"the member's remembered taste asks for '{taste_mood}'"
                                + (f", never {', '.join(avoid.split('|')[:4])} ({why})" if avoid else "")), avoid
        aside = f" - their remembered taste's '{taste_mood}' is set aside (this topic never gets it)"
    if (sb or {}).get("mood"):
        return sb["mood"], "the clip style's own bed mood" + aside, None
    mood, why, avoid = _topic_bed(text)
    return mood, (f"{why} -> '{mood}'" + (f", never {', '.join(avoid.split('|')[:4])}" if avoid else "") + aside), avoid


def _mood(text, serious=None, sb=None):
    """the music mood words for a video (_bed_mood without the why; `serious` is no longer used: the topic is read word by word)"""
    return _bed_mood(text, None, sb)[0]


MOODW = {"upbeat", "happy", "bright", "cheerful", "uplifting", "inspiring", "positive", "fun", "playful", "funny", "quirky", "light", "calm",
         "chill", "relaxed", "relaxing", "soft", "gentle", "peaceful", "warm", "ambient", "dreamy", "lofi", "lo-fi", "jazz", "jazzy", "piano",
         "acoustic", "orchestral", "classical", "epic", "cinematic", "dramatic", "heroic", "adventure", "adventurous", "energetic", "driving",
         "action", "sport", "rock", "electronic", "corporate", "dark", "tense", "suspense", "suspenseful", "mystery", "mysterious", "curious",
         "sad", "emotional", "melancholy", "somber", "sombre", "horror", "creepy", "eerie", "military", "nautical",
         "bouncy", "grooving", "groovy", "calming", "humorous", "mystical"}   # (+ the library's own feel words: Kevin MacLeod's list)


def _own_part(rules):
    """(the request's own rules, the taste lines member_rules added after them) of a member_rules text - cut at the taste's header
    (also in a lower-cased copy: auto lowers it); no taste in it: (rules, "")"""
    r = rules or ""
    try:
        from studio import taste as TS
        for h in (TS.HEAD, TS.HEAD.lower()):
            i = r.find(h)
            if i >= 0:
                return r[:i].rstrip("\n"), r[i:]
    except Exception:                                              # noqa: BLE001 - (no taste module: all of it is the rules)
        pass
    return r, ""


def _moods(rules):
    """(the request's own rules' music mood - _rules_music: None / "" / words -, the taste's music mood or None) of a member_rules
    text: the taste's only where the rules say nothing about the music, and only a named mood (a vague music line leaves the topic
    to decide - never the rules' "pick it by hand" warning)"""
    own, tp = _own_part(rules)
    rm = _music_words(own)
    return rm, ((_music_words(tp) or None) if rm is None and tp else None)


def _rules_music(rules):
    """the member's own words about the music in THIS request's rules -> None (nothing about music), the mood words they ask for, or
    "" (they talk about the music but name no mood: the console picks the bed by hand, --music). What they do NOT want ("nothing
    dark") is no mood. A member_rules text: only the rules before the taste's header (_own_part, 2026-11-23) - a remembered taste
    line is never read as the rules' mood (that mood lifts the topic's guard: _bed_mood; the taste's goes through _moods and the
    topic's filter)"""
    return _music_words(_own_part(rules)[0])


def _music_words(rules):
    """_rules_music on a text as it is (no taste header cut): the mood words of its sentences about the music"""
    hits = [s for s in re.split(r"(?<=[.!?;\n])\s*", rules or "")    # "score" / "bed" alone are not music ("show the score after a goal",
            if re.search(r"\b(music|soundtrack|songs?|(?:background|film)\s+(?:bed|score))\b", s, re.I)]   # "the sea bed"): music talk only
    if not hits:
        return None
    txt = re.sub(r"\b(no|not|nothing|never|without|avoid|don'?t|dont)\b[^.,;:!?\n]*", " ", " ".join(hits).lower())
    return " ".join(dict.fromkeys(w for w in re.findall(r"[a-z][a-z-]+", txt) if w in MOODW))


# the FEEL of a sound effect, read from its NAME (2026-11-08: `merge` swapped a repeated soft swoosh for swoosh-cc0-sword-01.wav - the
# closest file in length - twice on a jet crash video in which nine people died, and on the crash video before it): HARSH = a combat /
# comedic sound (a sword, a chop, a punch, a cartoon boing), CALM = soft / light / low / long / medium (what a tragedy's cuts get),
# PLAIN = the rest (fast, quick, double ...). Whole words of the name only (camelCase split, a fetched YouTube sound's video id left
# out): "stick" is never read in "joystick", "low" never in "flow"
HARSH_W = {"sword", "swords", "blade", "blades", "knife", "knives", "dagger", "katana", "saber", "sabre", "machete", "axe", "chop", "chops",
           "chopping", "slash", "slashes", "slashing", "slice", "slices", "slicing", "stab", "stabs", "stabbing", "punch", "punches",
           "punching", "slap", "slaps", "smack", "whip", "whips", "swing", "swings", "swung", "stick", "sticks", "fight", "fights",
           "fighting", "karate", "kungfu", "jab", "uppercut",                                                      # (combat)
           "cartoon", "cartoons", "cartoony", "toon", "boing", "boings", "comic", "comical", "comedic", "comedy", "funny", "goofy",
           "silly", "awkward", "spring", "whisker", "squish", "squeak", "squeaky", "kazoo", "clown", "laugh", "laughs", "laughing",
           "laughter", "joke", "jokes", "bonk", "cute", "zany", "wacky", "fart", "splat", "badabop"}            # (comedic)
CALM_W = {"soft", "softly", "light", "low", "long", "medium", "gentle", "smooth", "subtle", "slow", "airy", "quiet", "calm", "mellow",
          "muffled", "deep"}
FEEL_TIER = {"calm": 0, "plain": 1, "harsh": 2}
SAD_TOPICS = ("tragedy", "serious")       # _topic's moods that get calm effects only: never a harsh / combat / comedic one (a
#                                           "serious" one only when it runs all through the script - _sfx_mood)
HARSH_TXT = "sword / blade / chop / slash / punch / swing / stick / cartoon / boing"


def _name_words(f):
    """the whole words of a sound file's name: camelCase split, a fetched YouTube sound's video id left out
    (punch-kenney-impactPunch_heavy_000.wav -> {punch, kenney, impact, heavy})"""
    n = os.path.splitext(os.path.basename(str(f or "")))[0]
    if n.startswith("web-yt-"):
        n = re.sub(r"-[A-Za-z0-9_-]{11}$", "", n)
    return set(re.findall(r"[a-z]+", re.sub(r"([a-z])([A-Z])", r"\1 \2", n).lower()))


def _feel(f):
    """(feel, the word of the name that says it) of a sound file: ("harsh", "sword"), ("calm", "soft") or ("plain", "") - a harsh
    word wins (impactPunch_medium is a punch)"""
    ws = _name_words(f)
    for kind, vocab in (("harsh", HARSH_W), ("calm", CALM_W)):
        hit = sorted(ws & vocab)
        if hit:
            return kind, hit[0]
    return "plain", ""


# the sound effects' sad mood needs more than the music bed's "serious" (2026-11-08 review: _topic says "serious" on ANY two SERIOUSW
# words, however long the script - a 4,695-word car history with one "World War II" and one "crash test", a biography with two
# "died", a markets video's "the crash of 2008" twice, a "price war" twice got calm-only effects: "NOT on this topic" marks, a check
# WARN on every punch / swing / cartoon cue, merge refusing harsh swaps, auto without its swing / sword / chop / stick whooshes):
# a tragedy, or a serious topic with at least max(2, 2 per 1,000 words) of those words - the scaling the tragedy rule uses. The
# member's rules asking for comedic / cartoon / fight sounds win (no mood), as their music words win for the bed (_rules_music)
HARSH_ASK = {"cartoon", "cartoons", "cartoony", "cartoonish", "toon", "toons", "comic", "comical", "comedic", "comedy", "funny", "goofy",
             "silly", "wacky", "zany", "humorous", "humor", "humour", "meme", "memes", "boing", "boings", "kazoo", "clown",
             "fight", "fights", "fighting", "combat", "battle", "punch", "punches", "punching", "sword", "swords", "karate", "kungfu",
             "slap", "slaps", "whip", "whips", "chop", "chops", "slash", "slashes", "blade", "blades", "knife", "dagger", "katana"}
NOT_W = r"\b(?:no|not|nothing|never|without|avoid|dont|doesnt|cant|wont|isnt|shouldnt|\w+n['’]t)\b"


def _rules_harsh(rules):
    """the comedic / cartoon / fight sounds the member's rules ask for ("funny cartoon sound effects", "punch sounds on the fights",
    "a boing on every pop") -> those words, "" when they ask for none. Only a sentence about sounds counts ("funny captions" is no
    sound), and what they do NOT want ("no cartoon sounds", "never anything funny in the sfx") is no ask"""
    hits = [s for s in re.split(r"(?<=[.!?;\n])\s*", rules or "")
            if re.search(r"\b(sounds?|sfx|audio|whoosh\w*|swoosh\w*|boings?)\b", s, re.I)]
    txt = re.sub(NOT_W + r"[^.,;:!?\n]*", " ", " ".join(hits).lower())
    return " ".join(dict.fromkeys(w for w in re.findall(r"[a-z]+", txt) if w in HARSH_ASK))


def _sfx_mood(words, rules=None):
    """(sad, why) for a video's sound effects from its words (a list of word dicts or the text) and the member's rules: deaths / a
    disaster (_topic "tragedy") or a serious topic (war, crime ...) told all through it - at least max(2, 2 per 1,000 words) of its
    words, where the music bed's "serious" needs any two - = sad: calm effects only, never a harsh one. Rules that ask for comedic /
    cartoon / fight sounds: never sad (their rules win) - only THIS request's own rules (2026-11-23: a general taste line that
    member_rules added after them - "funny cartoon boing sounds on the jokes" - never lifts the guard on a tragedy)"""
    text = (words if isinstance(words, str) else " ".join(str((w or {}).get("w", "")) for w in words or [])).lower()
    k, why = _topic(text)
    if k not in SAD_TOPICS:
        return False, why
    if k == "serious":
        nw = len(text.split())
        n, need = len(SERIOUSW.findall(text)), max(2.0, 2 * nw / 1000)
        if n < need:
            return False, f"{why} - only {n} such words in {nw:,} (the sound effects' sad mood needs {math.ceil(need)}+)"
    ask = _rules_harsh(_own_part(rules)[0])
    if ask:
        return False, f"{why} - but the member's rules ask for comedic / cartoon / fight sounds ({ask}): their rules win"
    return True, why


def _mood_line(why):
    """the SOUND MOOD note of a sad / serious video - the designers' briefs and the gap filler's task carry it"""
    return (f"SOUND MOOD: a sad / serious topic ({why}) - calm sounds only: soft / light / low / long / medium whooshes and swooshes, "
            f"low impacts. NEVER a harsh / combat / comedic sound ({HARSH_TXT} ... - marked \"NOT on this topic\" in the library) "
            "unless the picture shows exactly that thing (a real sword, a real punch); `check` warns on each one.")


def _pause_before(W, starts, t):
    """the silence in the voice right before t (s): a new sentence / paragraph after a pause is a clean place to split"""
    import bisect
    i = bisect.bisect_left(starts, t - 0.05)
    if i <= 0 or i >= len(W):
        return 9.0
    return max(0.0, W[i]["s"] - max(w["e"] for w in W[max(0, i - 3):i]))


def _bounds_cut(total, n, cuts, words):
    """the n-1 places a video is split for n designers, each with whether it is a picture cut -> [(t, is_cut)]: for each total*k/n
    the picture cut nearest it (within 15 % of a range, 10 s at least) - a cut after a pause in the voice (>= 0.35 s) first, so no
    range starts mid-sentence; no cut there: the middle of the nearest pause (no cut); neither: the time itself (no cut). Ranges stay
    30 s apart and 30 s from the ends."""
    W = sorted(words, key=lambda w: w["s"])
    starts = [w["s"] for w in W]
    out, size = [], total / n
    for k in range(1, n):
        target, win = total * k / n, max(10.0, size * 0.15)
        lo = (out[-1][0] + 30) if out else 30.0
        cands = [c for c in cuts if abs(c - target) <= win and lo <= c <= total - 30]
        if cands:
            good = [c for c in cands if _pause_before(W, starts, c) >= 0.35]
            pick = min(good or cands, key=lambda c: abs(c - target))
        else:
            gaps = [(W[i]["e"] + W[i + 1]["s"]) / 2 for i in range(len(W) - 1)
                    if W[i + 1]["s"] - W[i]["e"] >= 0.35 and abs((W[i]["e"] + W[i + 1]["s"]) / 2 - target) <= win]
            pick = min(gaps, key=lambda c: abs(c - target)) if gaps else target
        x = round(max(lo, pick), 2)
        out.append((x, bool(cands) and any(abs(c - x) <= 0.02 for c in cuts)))
    return out


def _bounds(total, n, cuts, words):
    """the n-1 split times alone (_bounds_cut without the cut flags)"""
    return [x for x, _ in _bounds_cut(total, n, cuts, words)]


def _ranges(slug, n, total, engine, words, E, info, cuts, rules, family_=None, music_=None):
    """the split for n designers working at once -> the ranges.json dict (written) + brief.r<k>.md per range. ONE SFX family and ONE
    music piece for the whole video are decided HERE (family_ / music_ = the console's choice; else the one an earlier brief / pass
    of this video used; else the rules auto uses), so three designers never pick three families or three beds. The split is STICKY:
    the same video again (a refreshed timeline, the render's own length a few tenths shorter than the voice) keeps last time's seams,
    so the designers' files still fit; only other seams set them aside. Each boundary says whether it is a picture cut ("cut")."""
    old = _j(SD(slug, "ranges.json"), {}) or {}
    with contextlib.suppress(OSError):
        os.remove(SD(slug, "split.json"))                          # a split now: an earlier one-designer decision no longer holds
    ors = old.get("ranges") or []
    oi = [float(g["a"]) for g in ors[1:]]
    if (len(ors) == n > 1 and all(30 <= x <= total - 30 for x in oi) and all(y - x >= 30 for x, y in zip(oi, oi[1:]))
            and all(not g.get("cut", True) or any(abs(c - float(g["a"])) <= 0.02 for c in cuts) for g in ors[1:])):
        bs = [(x, bool(g.get("cut", True))) for x, g in zip(oi, ors[1:])]   # last time's seams still stand: kept
    else:
        bs = _bounds_cut(total, n, cuts, words)
    edges = [0.0] + [x for x, _ in bs] + [round(total, 2)]
    rgs = [{"id": f"r{k}", "a": edges[k - 1], "b": edges[k], **({"cut": bs[k - 2][1]} if k > 1 else {})} for k in range(1, n + 1)]
    text = " ".join(w["w"] for w in words).lower()
    serious = len(SERIOUS.findall(text)) >= 2
    if family_ and family_ not in FAMILIES:
        print(f"[sound] family {family_!r} is not one of {', '.join(FAMILIES)} - picking one")
    fam = (family_ if family_ in FAMILIES else None) or (old.get("family") if old.get("family") in FAMILIES else None) \
        or _pick_family(serious, engine)
    have = lambda f: bool(f) and os.path.exists(os.path.join(MUSIC, f))
    rmood, tmood = _moods(rules)                                   # the member's rules about the music win over the words' mood
    mood, why, avoid = _bed_mood(text, rmood, taste_mood=tmood)    # ...then their taste's, where the topic allows it, then the topic
    mus = None
    if not (_has_music(slug, info) or re.search(r"(?<![a-z])no (background )?music", rules.lower())):   # ("piano music" is no "no music"; "_no music_" is)
        if music_ and not have(music_):
            print(f"[sound] music {music_!r} is not in library/music_web (`sounddesign music \"<mood>\"` downloads it) - picking one")
        old_f = (old.get("music") or {}).get("file")               # rules with no mood: the console's earlier --music pick (the only bed
        keep = music_ if have(music_) else (old_f if rmood == "" and have(old_f) else None)   # such a split ever got) stays on a re-brief
        if rmood == "" and not keep:
            print("[sound] WARNING: the member's rules talk about the music but name no mood the studio can match - pick the bed by them: "
                  f"brief {slug} ... --music \"<file in library/music_web>\" (`sounddesign music \"<mood>\"` downloads one). No bed is set "
                  "for the designers until then.")
        else:
            def still(x):                                          # an earlier pick stays (a re-brief keeps one bed) while it suits
                if not have(x.get("file")):
                    return False
                if x.get("by") == "console":                       # the console's own --music pick: kept unless the rules now want
                    return not rmood or x.get("mood") == mood      # another mood
                if _avoided(_web_music().get(x["file"]), avoid):   # never a feel this topic forbids (an older pick: "Master Disorder"
                    return False                                   # for a crash)
                if rmood:
                    return x.get("mood") == mood                   # the rules agree with it (as before)
                if x.get("by") == "auto":                          # an automatic pick: while the topic decides the same as now
                    return x.get("mood") == mood
                return True                                        # no "by": a designer's own pick, or a bed from a brief before
            #                                                        the mark (a console --music pick then) - kept as before
            prev = [x for x in ((old.get("music") or {}), ((_j(SD(slug, "cues.json"), {}) or {}).get("music") or {})) if still(x)]
            f, by = (keep, "console") if keep else next(((x["file"], x.get("by")) for x in prev), (None, None))
            if f:
                feel = (_web_music().get(f) or {}).get("feel") or "no feel listed"
                print(f"[sound] music: {f} ({feel}) - " + ("the console's own pick (--music)" if by == "console" else
                                                           "kept from the earlier brief") + f" ({why})")
                if by == "console" and _avoided(_web_music().get(f), avoid):
                    print(f"[sound] WARNING: {f} has a feel this topic never gets by itself ({feel}) - kept: the console chose it")
            else:
                f, by = _pick_music(mood, total, avoid, why), "auto"
            if f:
                mus = {"file": f, "db": -23, "from": 0, "to": round(total, 2), "tail": True, "mood": mood}
                if by in ("console", "auto"):                      # who chose it: a later automatic re-brief keeps the console's,
                    mus["by"] = by                                 # and an automatic one only while the topic decides the same
    same = len(ors) == n and oi == [g["a"] for g in rgs[1:]]       # the seams, never the end: a render's length moves only the last b
    for p in glob.glob(glob.escape(SD(slug)) + os.sep + "brief.r*.md"):
        with contextlib.suppress(OSError):
            os.remove(p)
    if not same:                                                   # other seams than last time: a designer's old file no longer fits
        moved = [_part_aside(p) for p in glob.glob(glob.escape(SD(slug)) + os.sep + "cues.r*.json") if re.search(r"cues\.r\d+\.json$", p)]
        if moved:
            print(f"[sound] the split changed: {len(moved)} designer file(s) set aside ({', '.join(os.path.basename(x) for x in moved)} - "
                  "never merged); their designers start again on the new brief.r<k>.md")
    R = {"v": 1, "total": round(total, 2), "engine": engine, "family": fam, "serious": serious, "music": mus, "ranges": rgs,
         "guard_s": RANGE_GUARD_S, "margin_s": RANGE_MARGIN_S, "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    _put_json(SD(slug, "ranges.json"), R, indent=1, ensure_ascii=False)
    for g in rgs:
        open(SD(slug, f"brief.{g['id']}.md"), "w", encoding="utf-8").write(_range_text(slug, g, R, words, E, info, cuts, rules))
    return R


def _part_aside(p):
    """a range designer's cues.r<k>.json that no longer fits -> cues.r<k>.old.json (an older one is never overwritten: .old.2.json,
    .old.3.json ...) -> the new path"""
    base = p[:-5]
    dst, k = base + ".old.json", 2
    while os.path.exists(dst):
        dst = f"{base}.old.{k}.json"; k += 1
    os.replace(p, dst)
    return dst


def _clear_ranges(slug):
    """one designer again (brief --ranges 1 / a short video): an earlier split's files must not be merged by mistake later"""
    for p in [SD(slug, "ranges.json")] + glob.glob(glob.escape(SD(slug)) + os.sep + "brief.r*.md"):
        with contextlib.suppress(OSError):
            os.remove(p)
    moved = [_part_aside(p) for p in glob.glob(glob.escape(SD(slug)) + os.sep + "cues.r*.json") if re.search(r"cues\.r\d+\.json$", p)]
    if moved:
        print(f"[sound] one designer now: the split's {len(moved)} part file(s) set aside ({', '.join(os.path.basename(x) for x in moved)})")


def _range_text(slug, g, R, words, E, info, cuts, rules):
    """one range designer's task (brief.r<k>.md): its [a, b) slice of what is said, the word times, the on-screen events and the cuts,
    the neighbours' moments around it marked as context only, the unchanged rules / engine notes / member's rules / library, the
    shared family and music, a moment budget and the guard band before b"""
    ids = [x["id"] for x in R["ranges"]]
    k, n = ids.index(g["id"]) + 1, len(ids)
    a, b, total, engine = float(g["a"]), float(g["b"]), float(R["total"]), R.get("engine", "")
    first, last = k == 1, k == n
    m, guard = float(R.get("margin_s", RANGE_MARGIN_S)), float(R.get("guard_s", RANGE_GUARD_S))
    rel = os.path.relpath(SD(slug), ROOT).replace(os.sep, "/")
    mine = lambda t: _owns(a, b, first, last, t)                   # one owner per time: a <= t < b on the brief's 2 decimals
    near = lambda t: a - m <= t < b + m
    tag = lambda t: "" if mine(t) else f"(context: r{k - 1 if t < a else k + 1}'s) "
    said = [f"{tag(t)}{t:7.2f}s  {s}" for t, s in _sentences(words) if near(t)]
    wt = []
    for grp in _sentence_words(words):
        if grp[-1]["s"] >= a - m and grp[0]["s"] < b + m:
            ctx = "" if any(mine(w["s"]) for w in grp) else tag(grp[0]["s"])
            wt.append(ctx + " ".join(f"{w['w']}@{w['s']:.2f}" for w in grp))
    tl = [f"  ({x})" for x in info] + [f"{tag(t)}{t:7.2f}s  {kk:6s} {w}" for t, kk, w in E if near(t)]
    own_cuts = [c for c in cuts if mine(c)]
    fam, mus = R["family"], R.get("music")
    budget = max(1, round((min(b, total) - a) / 8))
    if mus:
        mline = (f"ONE bed for the whole video is already chosen: {mus['file']} (the merge adds it under the voice). You only MARK, inside "
                 "your part, where it should STOP for 1-3 s (a payoff line) and LIFT (a topic change - the \"But\" turn) in \"music_marks\"; "
                 "most parts need 0-2 of each")
    elif any("NO extra" in i for i in info):
        mline = "the render ALREADY has music - no bed and no music marks"
    else:
        mline = "no music bed for this video (the member's rules or none on this PC) - no music marks"
    nxt = None if last else R["ranges"][k]                         # the next range (k is 1-based): does it start on a picture cut?
    if last:
        guard_txt = ""
    elif nxt.get("cut", True):
        guard_txt = (f"- Leave {b - guard:.2f}-{b:.2f}s free of {GUARD_TXT}: the designer of r{k + 1} puts the sound on the picture cut at "
                     f"{b:.2f}s (cash, dings, pops, clicks and foley on something appearing there are fine).\n")
    else:
        guard_txt = (f"- Your part ends at {b:.2f}s on a pause in the voice - no picture cut there: anything up to it is yours; the designer "
                     f"of r{k + 1} starts after it.\n")
    head_txt = ("" if first else f"- The picture cut at {a:.2f}s is YOURS: your part's first moment.\n" if g.get("cut", True)
                else f"- Your part starts at {a:.2f}s, a pause in the voice - no picture cut there.\n")
    rules_txt = "\n## The member's rules (they win)\n" + rules if rules else ""
    sad, swhy = _sfx_mood(words, rules)                            # the whole video's topic: every designer gets the same mood
    mood_txt = f"- {_mood_line(swhy)}\n" if sad else ""
    txt = f"""You are SOUND DESIGNER {k} of {n} for the video in projects/{_proj(slug)} ({total:.1f} s, made by the {engine} engine). {n} designers work AT THE SAME TIME, one per part of the video. YOUR PART: r{k} = {a:.2f}s to {b:.2f}s{' (the end of the video)' if last else ''}. You place sound effects only, in YOUR part only - no code, no other files.

## Decided for the whole video (the same for every designer - never change them)
- SFX FAMILY: {fam} - every whoosh / swoosh / pop / click / ding / riser / impact comes from family {fam} (kenney only for physical foley the picture shows, web for a specific real sound).
- MUSIC: {mline}.
{mood_txt}- Your part: about {budget} sound moments (long-form ~1 every 5-12 s; small pops / clicks on text appearing don't count).
{head_txt}{guard_txt}- Lines marked "(context: r..'s)" are the next designer's moments: read them for the flow, place NOTHING there.

## What is said (sentence start times, seconds)
""" + "\n".join(said) + """

## Word times - one line per sentence, word@start in seconds (for exact hits: a cue lands on the word that names the thing)
""" + "\n".join(wt) + f"""

## What is on screen - the scene / shot list with exact output times (kinds: cut = a new picture, text / number = something
## appears, fx = an effect, action = someone does something, shake = camera shake, move = the camera moves without a cut)
""" + ("\n".join(tl) or "(no plan file - use the cuts and the words)") + ("\n\n" + "\n".join(_rows("Picture cuts in your part at:", own_cuts)) if own_cuts else "") + f"""
Music: {mline}.
{ENGINE_NOTES.get(engine, '')}

{RULES}{_ears_brief_note()}{rules_txt}

## The sound library (library/sfx) by SFX family - this video's family is {fam}
{catalog(sad)}

## Your output
Write ONLY {rel}/cues.r{k}.json:
{{"v": 2, "range": "r{k}", "cues": [{{"t": <the moment, seconds, from {a:.2f} to {b:.2f}>, "file": "<exact file name from the library above>", "vol": <0.1-0.7>, "why": "<the moment, 3-8 words>"
            [, "until": "cut" (default) | <seconds> | "full"] [, "align": "start"]}}],
 "music_marks": {{"stops": [<payoff line t>], "lifts": [<topic change t>]}}}}
Every t is a NUMBER of seconds (no "@word"); no "music" key (the merge adds the one bed); cues sorted by t. Then run
`{PY} -m studio.sounddesign check {slug} --part r{k}` and fix every FIX it prints (and every WARN unless the picture
really needs it). Never touch cues.json or another part's file: the console merges every part when all designers are done, then a GAP
FILLER agent checks the whole video for silent cuts / text / actions. Reply with one line:
"r{k}: <N> cues (<M> moments, <L> layered), family {fam}, <categories used>, music marks: <stops> stops / <lifts> lifts"."""
    txt = _wrap(txt)
    nl = txt.count("\n") + 2
    return _with_parts(txt, lambda parts: (
        f"This brief is LONG ({nl} lines: every word time and every shot of your {_len_txt(min(b, total) - a)} part + the rules and the "
        "library) - more than one Read. Read ALL of it, part by part with the Read tool's offset / limit, in this order: lines "
        + _parts_txt(parts) + ". Never skip a part."))


ENGINE_TAG = re.compile(r'<audio\b[^>]*\bid="(?:fx|s?sx)\d+"')   # hf_build fx / the clipper's and the hook doc's sx / streamclips' ssx


def _parts_n(slug):
    """the last render split's part count from parts.json ({"parts": N}; a project's own build.py may write a list: 0)"""
    pj = _j(P(slug, "parts.json"))
    try:
        return int((pj.get("parts") if isinstance(pj, dict) else 0) or 0)
    except (TypeError, ValueError):
        return 0


def engine_sfx(slug, video=None):
    """the ENGINE's own automatic sound effects already in the render -> (count, where): a build without RONA_NO_AUTO_SFX=1 drops a
    random file of a category on the cuts, and a sound pass on top of them plays two sounds on every moment (a page render: 180
    engine sounds + 311 designed ones). Each engine places them only without RONA_NO_AUTO_SFX, and its page keeps them (the premix
    hides them, never removes them): long-form = hf_build's <audio id="fx.."> on each part's page (projects/<slug>_p<k>/hf/index.html,
    or the project's own hf/index.html when it was not split - where a hook doc's id="sx.." and a 3D scene's window.SCENE "sfx" with
    "auto": true are counted too); a podcast / stream clip ("<slug>:<clip id>") = the clipper's id="sx.." / streamclips' id="ssx.."
    on hf_<clip id>/index.html, or - a clip whose sounds are mixed into its media/mix.m4a (a style with music, every stream clip) -
    the count its build wrote in hf_<clip id>/clip.json "auto_sfx"; stickman = the scene's "auto" sounds in hf/built.json. Shorts Studio, Head Cast / facecam keep no such
    mark (render them with RONA_NO_AUTO_SFX=1). video (the file being mixed): a page rebuilt AFTER that video was made is named in
    `where` - its count may not be what the video holds."""
    vt = os.path.getmtime(video) if video and os.path.exists(video) else None
    hits, stale = [], []

    def count(name, pg):
        try:
            html = open(pg, encoding="utf-8", errors="replace").read()
        except OSError:
            return
        c = len(ENGINE_TAG.findall(html))
        m = re.search(r"window\.SCENE = (\{.*?\});</script>", html, re.S)
        if m:                                                      # a 3D scene: its sounds are in the scene, auto ones marked
            with contextlib.suppress(ValueError, AttributeError):
                c += sum(1 for e in (json.loads(m.group(1)).get("sfx") or []) if isinstance(e, dict) and e.get("auto"))
        if c:
            hits.append((name, c))
        if vt is not None and os.path.getmtime(pg) > vt + 1:
            stale.append(name)
    cid = _clip_id(slug)
    if cid:
        count(f"clip {cid}", P(slug, f"hf_{cid}", "index.html"))
        a_ = (_j(P(slug, f"hf_{cid}", "clip.json"), {}) or {}).get("auto_sfx")   # sounds mixed INTO media/mix.m4a show no tag on the
        tg = sum(c for nm, c in hits if nm == f"clip {cid}")                        # page: the build counts them in clip.json (a tag
        if isinstance(a_, int) and not isinstance(a_, bool) and a_ > tg:            # and its count are the same sound: never added up)
            hits[:] = [h for h in hits if h[0] != f"clip {cid}"] + [(f"clip {cid}", a_)]
    else:
        n = _parts_n(slug)
        for name, pg in [(f"part {k}", P(f"{_proj(slug)}_p{k}", "hf", "index.html")) for k in range(1, n + 1)] or [("its page", P(slug, "hf", "index.html"))]:
            count(name, pg)
        sc = ((_j(P(slug, "hf", "built.json")) or {}).get("scene") or {})
        auto_ = [e for e in (sc.get("sfx") or []) if isinstance(e, dict) and e.get("auto")] if isinstance(sc, dict) else []
        if auto_:
            hits.append(("its stickman scene", len(auto_)))
    where = ", ".join(f"{nm}: {c}" for nm, c in hits)
    if stale:
        where += ("; " if where else "") + f"rebuilt after this video was made: {', '.join(stale)} (its count may not match the video)"
    return sum(c for _, c in hits), where


def _engine_msg(slug, n, where):
    parts = re.findall(r"part (\d+)", where)
    cid = _clip_id(slug)
    redo = (f"python -m studio.render_parts {_proj(slug)} --only {','.join(dict.fromkeys(parts))}" if parts and _parts_n(slug)
            else f"build clip {cid} again (python -m studio.clipper build {_proj(slug)} {cid}, then render it)" if cid
            else "render it again")
    return (f"[sound] {slug}: the render already has {n} of the engine's own automatic sound effects ({where}) - it was built WITHOUT "
            f"RONA_NO_AUTO_SFX=1, so the designed sounds on top would play two sounds on every moment. Render again with the engine's "
            f"sounds off (PowerShell: $env:RONA_NO_AUTO_SFX=\"1\"; {redo} - a request from the page gets that by itself now), then "
            f"apply again. Or: apply ... --force (the final render really has none of them), or `auto {slug} <video> --no-sfx` = no "
            "second layer: the render's own sound as it is (its voice + those engine sounds) + music.")


def _time_cards(slug):
    """a long-form video's card shots timed from the final footage before its brief is read (studio/plan_agents.py card_times: a
    card whose template's word comes late starts just before it - the render's slice does the same, so the brief's moments are the
    render's). 2026-11-15 review: the brief is made "as soon as the timing is final", often before render_parts' slice, and such a
    card's sound stayed on its old cut, seconds before the card. Never on the assembly line (its parts keep their cuts), a podcast
    clip or a hook doc, nor on another folder than the one this brief reads (card_times works in projects/<slug> of the folder it
    runs in); never stops a brief"""
    if (_clip_id(slug) or _hookdoc(slug) or os.path.exists(P(slug, "assembly", "state.json"))
            or os.path.normcase(os.path.abspath(os.path.join("projects", slug))) != os.path.normcase(os.path.abspath(P(slug)))):
        return
    try:
        from studio import plan_agents as PA
        PA.card_times(slug, tag="[sound]")
    except Exception as e:                                         # noqa: BLE001 - the brief goes on: those cards keep their starts
        print(f"[sound] card shots not timed again ({type(e).__name__}: {str(e)[:120]}) - they keep their starts")


def brief(slug, video=None, quiet=False, sfx=None, ranges=1, family_=None, music_=None):
    """the designer's task -> sound/brief.md (+ cuts.json). ranges > 1 (None = RANGES for a video over RANGES_MIN_S, else 1; shorts /
    clips always 1):
    also ranges.json + brief.r<k>.md = one task per time range for that many designers working at once (_ranges), with the SFX
    family and the music piece decided here first (family_ / music_: the console's own choice)"""
    if _raw_clip(slug):
        print(_raw_msg(slug))
        return [], ["raw"], "raw", [], 0
    if not quiet and not (sfx if sfx is not None else sfx_on(slug)):   # "Without sound effects": no agent task (auto calls it quiet)
        print(_nosfx_msg(slug, video))
        return [], ["nosfx"], "nosfx", [], 0
    if not (video or _video_of(slug)):                             # before the render: the card shots timed from the final footage
        _time_cards(slug)                                          # first, as its slice does (2026-11-15 review)
    video = video or _video_of(slug)
    words = _words(slug)
    E, info, engine = items(slug, video)
    if engine == "podcast":                                        # a whole episode: one brief per clip
        print(f"[sound] {slug} is a podcast with {len(info)} clips - sound-design each clip on its own:")
        for i in info:
            print("  " + i)
        if len(info) > 1:
            print("  " + SEVERAL)
        return E, info, engine, [], 0
    os.makedirs(SD(slug), exist_ok=True)
    L, cuts = timeline(slug, video)
    if cuts:
        json.dump(cuts, open(SD(slug, "cuts.json"), "w"))
    d_ = _dur(video) if video and os.path.exists(video) else 0.0     # a still-joining / unreadable render (0 s): the voice's length
    hd = _hookdoc(slug)                                              # (a hook doc: its edit's - the real clips play between the lines)
    total = d_ if d_ > 0 else (hd["end"] if hd else (words[-1]["e"] + 1.0 if words else 0))
    if hd and d_ > 0 and abs(d_ - hd["end"]) > 1.5:                  # the render is not this edit.json (changed since): every time
        print(f"[sound] WARNING: {slug}: edit.json plays {hd['end']:.1f} s but the render is {d_:.1f} s - the times follow edit.json: "
              f"build + render it again first (python -m studio.hookdoc build {slug}, then render {slug}), or the sounds miss the picture")
    r = member_rules(slug)
    rules_txt = "\n## The member's rules (they win)\n" + r if r else ""
    src = "the engine's exact cuts" if any(k == "cut" for _, k, _ in E) else "scene detection on the render"
    mus = "the render ALREADY has music - no bed" if _has_music(slug, info) else "no music in the render yet - add one bed (see MUSIC)"
    if engine == "stream clip" and not _has_music(slug, info):
        sb = _clip_built(slug).get("sound_bed") or {}
        if sb.get("db") is not None:
            mus += (f" at \"db\": {sb['db']} (THIS style's level under the voice - not the house -20..-25)"
                    + (f", \"stops\": [[<payoff t - {sb.get('stop_before_payoff')}>, {sb.get('stop_before_payoff')}]]" if sb.get("stop_before_payoff") else ""))
    if not _has_music(slug, info) and not re.search(r"(?<![a-z])no (background )?music", r.lower()):   # the bed's mood for THIS video (auto and
        rm_, tm_ = _moods(r)                                                                 # the split brief pick it the same way)
        bm, bwhy, _ = _bed_mood(" ".join(w["w"] for w in words).lower(), rm_,
                                (_clip_built(slug).get("sound_bed") or {}) if engine == "stream clip" else None, taste_mood=tm_)
        mus += f" - for THIS video: `music \"{bm}\"` ({bwhy})"
    sad, swhy = _sfx_mood(words, r)                                # a sad / serious topic: calm effects only (the gap filler, check
    mood_txt = "\n" + _mood_line(swhy) if sad else ""              # and merge read the same mood)
    txt = f"""You are the SOUND DESIGNER for the video in projects/{_proj(slug)}{' (podcast clip ' + _clip_id(slug) + ')' if _clip_id(slug) else ''} ({total:.1f} s, made by the {engine} engine). You place sound effects only - no code, no other files.

## What is said (sentence start times, seconds)
""" + "\n".join(f"{t:7.2f}s  {s}" for t, s in _sentences(words)) + """

## Word times - one line per sentence, word@start in seconds (for exact hits: a cue lands on the word that names the thing)
""" + "\n".join(" ".join(f"{w['w']}@{w['s']:.2f}" for w in g) for g in _sentence_words(words)) + f"""

## What is on screen - the scene / shot list with exact output times (kinds: cut = a new picture, text / number = something
## appears, fx = an effect, action = someone does something, shake = camera shake, move = the camera moves without a cut)
""" + ("\n".join(L) or "(no plan file - use the cuts and the words)") + ("\n\n" + "\n".join(_rows(f"Picture cuts ({src}) at:", cuts)) if cuts else "") + f"""
Music: {mus}.{mood_txt}
{ENGINE_NOTES.get(engine, '')}

{RULES}{_ears_brief_note()}{rules_txt}

## The sound library (library/sfx) by SFX family - pick ONE family for whooshes / pops / clicks / dings / risers / impacts
{catalog(sad)}

## Your output
Write ONLY {os.path.relpath(SD(slug, 'cues.json'), ROOT).replace(os.sep, '/')}:
{{"v": 2, "cues": [{{"t": <the moment, seconds>, "file": "<exact file name from the library above>", "vol": <0.1-0.7>, "why": "<the moment, 3-8 words>"
            [, "until": "cut" (default) | <seconds> | "full"] [, "align": "start"]}}],
 "music": {{"file": "<from the music command>", "db": -22, "from": 0, "to": {total:.1f}, "stops": [<payoff line t>], "lifts": [<topic change t>]}}}}
("music" is optional, see MUSIC). Cues sorted by t. Then run `{PY} -m studio.sounddesign check {slug}` and fix every FIX it prints (and every WARN unless the picture really needs it) (a GAP FILLER agent checks
afterwards for every cut / text / action left silent - `sounddesign gaps {slug}` shows them; small pops / clicks on text don't count
toward the density limit). Reply with one line:
"<N> cues (<M> moments, <L> layered), family <name>, <categories used>, music: <piece or none>"."""
    txt = _wrap(txt)                                               # no line over LINE_MAX: the Read tool cuts lines at 2,000 characters
    n = txt.count("\n") + 2                                        # (+ the note's own line)
    L0 = txt.split("\n")
    wt = next((i for i, x in enumerate(L0) if x.startswith("## Word times")), None)
    we = next((i for i in range(wt + 1, len(L0)) if L0[i].startswith("## ")), len(L0)) if wt is not None else None
    txt = _with_parts(txt, lambda parts: (                         # a long video: how to read it ALL (the Read tool stops at 25,000 tokens)
        f"This brief is LONG ({n} lines" + (f": every word time and every shot of the whole {_len_txt(total)} video" if total else "")
        + ") - more than one Read. Read ALL of it, part by part with the Read tool's offset / limit, in this order: lines "
        + _parts_txt(parts) + (f" (the word times are lines {wt + 2}-{we + 1})" if wt is not None and we > wt + 1 else "")
        + ". Never skip a part: every sound needs the word times and the shots of its own moment."))
    open(SD(slug, "brief.md"), "w", encoding="utf-8").write(txt)
    old = _j(SD(slug, "ranges.json"), {}) or {}
    one = _j(SD(slug, "split.json"), {}) or {}                     # an earlier brief's ONE designer for this video
    if ranges is not None:
        n_r = max(1, min(6, int(ranges or 1)))
    elif len(old.get("ranges") or []) > 1 and abs(float(old.get("total") or 0) - total) <= 5:
        n_r = len(old["ranges"])                                    # the same video again: its split stays (no flip at the 6-min line)
    elif one.get("designers") == 1 and abs(float(one.get("total") or 0) - total) <= 5:
        n_r = 1                                                     # ...and so does its one designer (no flip the other way either)
    else:
        n_r = ranges_for("long", total, engine)                     # THE decision (the page's estimate and the SOUND block use it too)
    if engine in SINGLE_ENGINES or total < 120 or quiet:            # shorts / clips / talking heads stay one designer (auto: no agent)
        n_r = 1
    n_r = max(1, min(n_r, int(total // 60)))                       # every range at least a minute
    R = _ranges(slug, n_r, total, engine, words, E, info, cuts, r, family_, music_) if n_r > 1 else None
    if not R and not quiet and os.path.exists(SD(slug, "ranges.json")):
        _clear_ranges(slug)                                        # one designer now: an older split is never merged by mistake
    if not R and not quiet and ranges is None:                     # the automatic ONE designer is remembered like a split: a re-brief of
        _put_json(SD(slug, "split.json"), {"designers": 1, "total": round(total, 2)}, ensure_ascii=False)   # the same video keeps it
    elif not quiet and ranges is not None:                         # an explicit --ranges (or a code call's default 1) is never a marker:
        with contextlib.suppress(OSError):                         # the next automatic brief decides afresh
            os.remove(SD(slug, "split.json"))
    if not quiet:
        n_e, where = engine_sfx(slug, video)
        if n_e:                                                    # say it NOW, before the designers work: apply will stop on it
            print(f"[sound] WARNING: {_engine_msg(slug, n_e, where)[8:]}")
        rel = os.path.relpath(SD(slug), ROOT).replace(os.sep, "/")
        print(f"[sound] brief -> {os.path.relpath(SD(slug, 'brief.md'), ROOT)} ({engine}: {len(words)} words, {len(E)} timeline events, "
              f"{len(cuts)} cuts, {sum(len(v) for v in (_j(os.path.join(SFX, 'INDEX.json'), {}) or {}).values())} library sounds)")
        if R:
            mu = (R.get("music") or {}).get("file") or ("none - the render already has music" if _has_music(slug, info) else "none")
            print(f"  + {len(R['ranges'])} range briefs ({', '.join(f'''{g['id']} {g['a']:.1f}-{g['b']:.1f} s''' for g in R['ranges'])}): "
                  f"SFX family {R['family']}, music {mu} - decided once for every designer")
            print(f"  a render still to do starts FIRST (RONA_NO_AUTO_SFX=1; a long one with --detach: it renders meanwhile) - then start "
                  f"ONE message with {len(R['ranges'])} Agent calls, subagent_type \"{SOUND_AGENT}\" (Sonnet without CLAUDE.md; a session "
                  f"that does not list it yet: model sonnet), all at once, NOT in the background (run_in_background: false - all "
                  f"{len(R['ranges'])} come back in ONE turn), each with the prompt \"read {rel}/brief.r<k>.md and follow it\" "
                  f"(k = 1-{len(R['ranges'])}; each writes only {rel}/cues.r<k>.json). When ALL of them are done: python -m studio.sounddesign "
                  f"merge {slug} -> gaps + the GAP FILLER agent -> check -> apply {slug} <rendered.mp4> (no agent tool: python -m "
                  f"studio.sounddesign auto {slug} <rendered.mp4>)")
        else:
            print(f"  a render still to do starts FIRST (RONA_NO_AUTO_SFX=1; a long one with --detach: it renders meanwhile) - then start "
                  f"ONE agent, subagent_type \"{SOUND_AGENT}\" (Sonnet without CLAUDE.md; a session that does not list it yet: model "
                  f"sonnet), NOT in the background (run_in_background: false - it comes back in that turn), with the prompt: \"read "
                  f"{rel}/brief.md and follow it\", then: python -m studio.sounddesign apply {slug} <rendered.mp4>"
                  f" (no agent tool: python -m studio.sounddesign auto {slug} <rendered.mp4>)")
            if several(slug):
                print("  " + SEVERAL)
    return E, info, engine, cuts, total


def member_rules(slug):
    """the member's rules: rules.txt, job.json options.rules (+ instructions / notes), or those of the page request this
    sub-project belongs to (projects/<request>_N -> projects/<request>/job.json) - + (2026-11-23, Reaper Intelligence 1d) the
    sound lines of their remembered taste (studio.taste, the video's snapshot) after them, under the taste's header: a line only
    when these rules say nothing about ITS topic (_taste_topics: the music - _rules_music None -, the sound effects - the
    sounds / sfx / whoosh / pop / click words auto reads): the rules always win; a "no music" taste then meets the "no music"
    checks as a rule does. A topic GUARD (_sfx_mood's calm-only sounds, _bed_mood's tragedy bed) reads only the rules before the
    header (_own_part - _rules_music and _rules_harsh read those alone): a general taste line never lifts it"""
    r = _own_rules(slug)
    try:
        t = _taste_sound(slug, r)
        if t:
            r = f"{r}\n{t}" if r else t
    except Exception:                                  # noqa: BLE001 - a broken taste file never stops a sound step
        pass
    return r


SFX_TALK = re.compile(r"\b(sound[\s-]*effects?|sfx|sounds|whoosh\w*|swoosh\w*|swish\w*|boings?|impacts?|risers?|booms?|dings?)\b"
                      r"|(?<![a-z])no\s+(pops?|clicks?)\b|\b(pops?|clicks?)\s+(sounds?|sfx|effects?)\b", re.I)
#   (auto's no_sfx / no_whoosh / no_pop words + the effect nouns - 2026-11-24 review: never the verb "make it sound ...", never
#   "make every number pop on screen"; "impact hits", "a riser", "a boom" are sound effects)
_CLAUSE = re.compile(r"\s*(?:[,;.]|\band\b|\bbut\b)\s*", re.I)   # (a taste line's clauses: the trim of a partly covered line)


def _taste_topics(text):
    """the sound topics a text speaks about: "music" (_music_words is not None) and / or "sfx" (sound effects, sounds, whooshes,
    pops, clicks: the words auto reads)"""
    return ({"music"} if _music_words(text) is not None else set()) | ({"sfx"} if SFX_TALK.search(text or "") else set())


def _taste_sound(slug, rules=""):
    """the taste's sound block of the video (or of the page request this sub-project belongs to: the first with a job.json) - its
    lines on a topic these rules speak about left out (noted in the snapshot: done names them)"""
    from studio import taste as TS
    busy = _taste_topics(rules)

    def skip(it):                                     # (2026-11-24: out only when the rules speak about EVERY topic of the
        t = _taste_topics(it["text"])                 #  line - "no music or sound effects" stays when they name the effects)
        on = ["sound effects" if x == "sfx" else x for x in sorted(t)] if t and t <= busy else []
        return f"this request's rules speak about the {' and the '.join(on)} - they win" if on else ""

    def trim(p):                                      # (a line the rules cover in part: only its clauses on the topics they
        it, row = p                                   #  leave free - "calm piano music, no whooshes" + rules with whooshes
        if not (_taste_topics(it["text"]) & busy):    #  -> "calm piano music": the request keeps its whooshes)
            return row
        cl = [c.strip() for c in _CLAUSE.split(it["text"]) if c and c.strip()]
        keep = [c for c in cl if not (_taste_topics(c) and _taste_topics(c) <= busy)]
        if not keep or not any(_taste_topics(c) for c in keep):
            return ""
        return row.replace(TS._q(it["text"]), TS._q(", ".join(keep))) if TS._q(it["text"]) in row else row
    s = _proj(slug)
    for c in [s] + ([re.sub(r"_\d+$", "", s)] if re.search(r"_\d+$", s) else []):
        if os.path.exists(P(c, "job.json")):
            return TS.block(c, "sound", root=P(c), skip=skip if busy else None, trim=trim if busy else None)
    return ""


def _own_rules(slug):
    """the member's own rules, as written (member_rules without the taste)"""
    slug = _proj(slug)
    if os.path.exists(P(slug, "rules.txt")):
        return open(P(slug, "rules.txt"), encoding="utf-8").read().strip()
    for s in [slug] + ([re.sub(r"_\d+$", "", slug)] if re.search(r"_\d+$", slug) else []):
        o = (_j(P(s, "job.json"), {}) or {}).get("options") or {}
        r = "\n".join(x for x in (str(o.get("rules") or "").strip(), str(o.get("instructions") or o.get("notes") or "").strip()) if x)
        if r:
            return r
    return ""


ACCENT = re.compile(r"pop|click|tick|typing|type|key|ding|blip|tap|swipe|swoosh")
IMPACTY = re.compile(r"impact|boom|hit|explosion|slam|punch|thud|bodyfall|kick|crash|smash|bite|cash|ching|ding|gong|bass|drop")


def _accent(c):
    """a tiny text / UI sound (pop on a title, click, typing, tick): fine on top of the density, it never makes a video feel busy"""
    return float(c.get("vol", 0.3)) <= 0.3 and bool(ACCENT.search(c.get("file", "").lower())) and not re.search(r"impact|boom|riser|whoosh", c.get("file", "").lower())


GUARD = re.compile(r"whoosh|swoosh|swish|swipe|impact|boom|riser|subdrop")   # what a range's guard band keeps free (the brief's words)
GUARD_TXT = "whooshes / swooshes / swishes / swipes / impacts / booms / risers / subdrops"


def _guard_sound(c):
    """a sound the next designer's cut would double (a whoosh-type, an impact, a riser): the guard band before a seam's cut keeps it
    out - check --part flags it, merge drops it (cash, dings, pops, clicks and foley on something appearing are fine there)"""
    return bool(GUARD.search(str(c.get("file", "")).lower()))


def _owns(a, b, first, last, t):
    """does the range [a, b) own the moment t? ONE owner per time - the brief, check --part and merge agree: compared on the brief's
    2 decimals, a <= t < b; only the first range takes 0.05 s before its start and the last 0.05 s past the end"""
    t2 = round(float(t), 2)
    return (t2 >= a or (first and t2 >= a - 0.05)) and (t2 < b or (last and t2 < b + 0.05))


def _num(x):
    """a number from a music mark's extra value (2, 2.0, "2", "2s", "-6 dB") -> float, or None"""
    if x is None or isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x) if math.isfinite(x) else None
    m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*(?:s|sec|secs|seconds?|db)?\s*", str(x), re.I)
    return float(m.group(1)) if m else None


STOP_KEYS = ("secs", "len", "d", "dur")                            # a stop written as a dict: its length under one of these


def _mark_norm(key, t, x):
    """a music mark at its resolved time t -> the shape the bed reads: a stop t | [t, seconds]; a lift t | {"t", "db", "rise"}
    (a dict stop's secs / len / d / dur and a [t, db] lift are turned into those; anything else = the plain mark)"""
    t = round(float(t), 2)
    if key == "stops":
        n = next((_num(x[k]) for k in STOP_KEYS if _num(x.get(k)) is not None), None) if isinstance(x, dict) else _num(x)
        return [t, n] if n is not None else t
    if isinstance(x, dict):
        extra = {k: _num(x[k]) for k in ("db", "rise") if _num(x.get(k)) is not None}
        return dict(t=t, **extra) if extra else t
    n = _num(x)
    return {"t": t, "db": n} if n is not None else t


def _mark_parts(key, s):
    """one music mark of a part as written -> (its time spec, its extra (a stop's length / a lift's {db, rise}) or None, what is wrong
    or ""). The bed reads a stop as t | [t, seconds] and a lift as t | {"t", "db", "rise"}; check --part says what else it got"""
    shape = ("a stop is t or [t, seconds]" if key == "stops" else "a lift is t or {\"t\": t, \"db\": 4, \"rise\": 1.2}")
    if isinstance(s, (list, tuple)):
        if not s:
            return None, None, f"an empty mark ({shape})"
        x = s[1] if len(s) > 1 else None                           # [t, null] / [t, "2 sec?"]: written, but no number
        return s[0], x, ("" if len(s) < 2 or _num(x) is not None else f"its 2nd value {x!r} is not a number ({shape})")
    if isinstance(s, dict):
        ks = STOP_KEYS if key == "stops" else ("db", "rise")
        badk = [k for k in ks if k in s and _num(s[k]) is None]
        return s.get("t"), s, (f"{', '.join(badk)} must be a number ({shape})" if badk else "")
    return s, None, ""


def _video_len(slug):
    """the length check and merge measure the density on: the render's when there is a readable one, else the voice's end + 1 s
    (merge runs while the video still renders; a hook doc: its edit's length), else 0"""
    vid = _video_of(slug)
    d = _dur(vid) if vid else 0.0
    if d > 0:
        return d
    hd = _hookdoc(slug)
    if hd:
        return hd["end"]
    W = _words(slug)
    return max(float(w["e"]) for w in W) + 1.0 if W else 0.0


def _range_of(slug, part):
    """(the range dict, ranges.json) of one range designer ("r2") - SystemExit with what to run when there is none"""
    R = _j(SD(slug, "ranges.json"), {}) or {}
    g = next((x for x in R.get("ranges") or [] if x.get("id") == part), None)
    if not g:
        raise SystemExit(f"[sound] no range {part!r} for {slug} (ranges: {', '.join(x['id'] for x in R.get('ranges') or []) or 'none'}) - "
                         f"run `python -m studio.sounddesign brief {slug} [video]` first")
    return g, R


_CATS = {}


def _cats():
    """file -> the category it is listed under in the libraries' own INDEX.json (library/sfx, then sfx_local): money-1.wav is "cash"
    there, type-1.wav "typing" (their names say otherwise) - read again only when an index changes"""
    key = tuple((p, os.path.getmtime(p) if os.path.exists(p) else 0) for p in (os.path.join(LOCAL, "INDEX.json"), os.path.join(SFX, "INDEX.json")))
    if _CATS.get("key") != key:
        out = {}
        for p, _ in key:                                           # library/sfx last: it wins
            for cat, fs in (_j(p, {}) or {}).items():
                for f in fs if isinstance(fs, list) else []:
                    out[f] = cat
        _CATS.update(key=key, map=out)
    return _CATS["map"]


def _cat(f, meta):
    """a library file's category: its INDEX.json section (library/sfx, sfx_local), else INDEX_META "cat", else its name's first word"""
    return _cats().get(f) or (meta.get(f, {}) or {}).get("cat") or str(f or "?").split("-")[0]


def check(slug, quiet=False, part=None):
    """validate sound/cues.json (or, part = "r<k>", one range designer's cues.r<k>.json against its own range) -> True when no FIX"""
    rg, R = _range_of(slug, part) if part else (None, None)
    p = SD(slug, f"cues.{part}.json" if part else "cues.json")
    d, bad = {}, ""
    if os.path.exists(p):                                          # there but not valid JSON: a FIX (it used to read as an empty, clean file)
        try:
            d = json.load(open(p, encoding="utf-8-sig"))
        except ValueError as e:
            bad = f"{os.path.basename(p)} is not valid JSON: {e} - fix that file (a trailing comma, a missing quote or bracket)"
        except OSError:
            d = {}
        if not bad and not isinstance(d, dict):
            bad = f"{os.path.basename(p)} must be ONE JSON object {{\"v\": 2, \"cues\": [...]}}, not a {type(d).__name__}"
    if bad:
        if not quiet:
            print("[sound] " + (f"{part}: " if part else "") + "1 problem(s)\n  FIX: " + bad)
        return False
    legacy = False if part else _legacy(d)                         # a part file is read as v2 (t = the moment), as merge reads it
    meta = _j(os.path.join(SFX, "INDEX_META.json"), {}) or {}
    probs, warns, notes, last_file = [], [], [], {}
    cues = []
    for c in d.get("cues", []) if isinstance(d.get("cues", []), list) else []:
        try:                                                       # a cue whose t / vol is no number: a FIX, never a crash
            if not isinstance(c, dict):
                raise TypeError
            float(c.get("t")); float(c.get("vol", 0.3))
            cues.append(c)
        except (TypeError, ValueError):
            probs.append(f"a cue that is not {{\"t\": <seconds>, \"file\": ..., \"vol\": <number>}}: {str(c)[:80]}")
    if not isinstance(d.get("cues", []), list):
        probs.append("\"cues\" must be a list [{...}, ...]")
    cues.sort(key=lambda c: float(c["t"]))
    if rg:                                                         # a range designer's file: its own part, its guard band, no bed
        a, b = float(rg["a"]), float(rg["b"])
        ri = [x.get("id") for x in R["ranges"]].index(rg.get("id"))
        first, last = ri == 0, ri == len(R["ranges"]) - 1
        end_cut = not last and bool(R["ranges"][ri + 1].get("cut", True))   # the guard band only before a real picture cut
        guard = float(R.get("guard_s", RANGE_GUARD_S))
        for c in cues:
            t = float(c["t"])
            if not _owns(a, b, first, last, t):
                probs.append(f"{t:.2f}s: outside your part {part} ({a:.2f}-{b:.2f} s) - another designer places that moment")
            elif end_cut and t >= b - guard and _guard_sound(c):
                probs.append(f"{t:.2f}s: {c.get('file')} in the guard band {b - guard:.2f}-{b:.2f} s - the next designer owns the cut at "
                             f"{b:.2f}s (move it earlier, or drop it; cash, dings, pops, clicks and foley are fine there)")
            fm = family(c.get("file", ""))
            if fm not in (R.get("family"), "kenney", "web", "football") and R.get("family"):
                warns.append(f"{t:.2f}s: {c.get('file')} is family {fm} - this video's family is {R['family']}")
        if d.get("range") not in (None, part):
            probs.append(f"\"range\" says {d.get('range')!r} - this file is {part}")
        if d.get("music"):
            probs.append("no \"music\" key in a part's file (the merge adds the ONE bed) - put its stops / lifts in \"music_marks\"")
        for key in ("stops", "lifts"):
            for s in ((d.get("music_marks") or {}).get(key) or []):
                spec, _x, why = _mark_parts(key, s)
                if not isinstance(spec, (int, float)) or isinstance(spec, bool) or not a - 0.05 <= float(spec) < b + 0.05:
                    probs.append(f"music_marks {key}: {s!r} - a number of seconds inside your part ({a:.2f}-{b:.2f} s)")
                elif why:
                    probs.append(f"music_marks {key}: {s!r} - {why}")
    for k, c in enumerate(cues):
        f, t, v = c.get("file", ""), float(c.get("t", -1)), float(c.get("vol", 0.3))
        if not sfx_path(f):
            probs.append(f"{t:.2f}s: file not in the library: {f}")
        if not 0.05 <= v <= 0.8:
            probs.append(f"{t:.2f}s: vol {v} outside 0.05-0.8")
        if sum(1 for c2 in cues if abs(float(c2.get("t", 0)) - t) < 0.35) > 3:
            probs.append(f"{t:.2f}s: more than 3 sounds at once")
        u = c.get("until", "cut")
        if not (u in ("cut", "full") or isinstance(u, (int, float)) and u > t):
            probs.append(f"{t:.2f}s: until must be \"cut\", \"full\" or a time after t")
        if f in last_file and t - last_file[f] < 30:
            if c.get("repeat") == f:                               # merge kept it on purpose: only harsher files of its kind were free
                warns.append(f"{t:.2f}s: {f} already used at {last_file[f]:.2f}s (< 30 s) - kept by merge: no other file of its kind "
                             "and feel was free (a repeat is better than a harsher sound); leave it, or give that moment another calm sound")
            else:
                probs.append(f"{t:.2f}s: {f} already used at {last_file[f]:.2f}s (< 30 s)")
        last_file[f] = t
    cats, fams = {}, {}
    for c in cues:
        cat = _cat(c.get("file", ""), meta)
        cats[cat] = cats.get(cat, 0) + 1
        fams[family(c.get("file", ""))] = fams.get(family(c.get("file", "")), 0) + 1
    if len(fams) > 2:                                              # one SFX family per video (pro polish checklist)
        warns.append(f"{len(fams)} SFX families mixed ({', '.join(f'{k} {v}' for k, v in sorted(fams.items(), key=lambda x: -x[1]))}): take every "
                     f"whoosh / pop / click / ding / riser / impact from ONE family (core, muaaz, cc0 or kenyset); kenney only for physical foley the picture shows, web for specific real sounds")
    span = (float(cues[-1]["t"]) - float(cues[0]["t"])) if len(cues) > 1 else 0
    moments = []                                                   # layered cues (within 0.35 s) = one moment; accents don't count
    for c in [c for c in cues if not _accent(c)]:
        if not moments or float(c["t"]) - moments[-1] >= 0.35:
            moments.append(float(c["t"]))
    mus = d.get("music") if not rg else None
    if mus and not (mus.get("file") and os.path.exists(os.path.join(MUSIC, mus["file"]))):
        probs.append(f"music file not in library/music_web: {mus.get('file')} (run the music command)")
    if rg:                                                         # density / risers measured on the part's own length
        total = max(1.0, min(float(rg["b"]), float(R.get("total") or rg["b"])) - float(rg["a"]))
    else:
        total = _video_len(slug) or span + 2                       # the same length merge thins to (never a render's 0 s)
    if moments and total / len(moments) < 2.0:                    # ~1 moment every 2-5 s in shorts, 5-12 s long-form (layers count once)
        probs.append(f"too dense: {len(moments)} moments in {total:.0f} s (one every {total / len(moments):.1f} s) - keep at most one every 2 s "
                     f"({int(total // 2)}): drop the weakest whooshes first, keep the hits that match the picture")
    for k in range(len(moments)):                                  # no window of 5 s with more than 3 moments
        n5 = sum(1 for m in moments if moments[k] <= m < moments[k] + 5)
        if n5 > 3:
            probs.append(f"{moments[k]:.2f}s: {n5} sound moments within 5 s (max 3)"); break
    for c in cues:                                                 # a fetched sound that runs far past its moment
        meta_w = _web_index().get(c.get("file", ""), {})
        if meta_w.get("dur", 0) > 8:
            probs.append(f"{float(c['t']):.2f}s: {c['file']} is {meta_w['dur']} s long - fetch again (it is trimmed now) or pick another")
    try:
        E = items(slug)[0]
    except SystemExit:
        E = []
    if rg:                                                         # the part's own events (+ the cut at its end: a riser's payoff there)
        E = [e for e in E if float(rg["a"]) - 0.4 <= e[0] <= float(rg["b"]) + 0.4]
    words = _words(slug)
    sad, swhy = _sfx_mood(words, member_rules(slug))               # a sad / serious topic: a sword / chop / punch / cartoon file is
    harsh = [(c, _feel(c.get("file", ""))[1]) for c in cues if _feel(c.get("file", ""))[0] == "harsh"] if sad else []   # reported
    if harsh:
        warns.append(f"{len(harsh)} harsh / combat / comedic sound(s) on a sad / serious topic ({swhy}): "
                     + ", ".join(f"{float(c['t']):.2f}s {c.get('file')} ({w})" for c, w in harsh[:6]) + (" ..." if len(harsh) > 6 else "")
                     + " - this video gets soft / light / low / long / medium whooshes and low impacts: swap each for a calm file of its "
                     "kind, unless the picture shows exactly that thing (a real sword, a real punch)")
    cw = _hd_clip_spans(slug)                                      # a hook doc's real clips: their own voice is the show
    builds = lambda c: (not _in_clip(cw, cue_moment(c, legacy)) and "riser" in c.get("file", "").lower()   # a riser into a moment
                        and any(cue_start(c, legacy) < b - 0.05 and cue_moment(c, legacy) > a + 0.3 for a, b in cw))   # right after a clip:
    inclip = [c for c in cues if _in_clip(cw, cue_moment(c, legacy)) or builds(c)]   # it builds up over the clip's own voice
    if inclip:
        warns.append(f"{len(inclip)} sound(s) inside a REAL CLIP (its own voice plays there - the evidence): "
                     + ", ".join(f"{cue_moment(c, legacy):.2f}s {c.get('file')}" + (f" (builds up from {cue_start(c, legacy):.2f}s)" if builds(c) else "")
                                 for c in inclip[:6]) + (" ..." if len(inclip) > 6 else "")
                     + " - keep effects off the clips (a soft whoosh on a clip's first frame at most; a riser that builds up over a clip:"
                     " drop it, keep the hit after the clip)")
    shown = [t for t, k, _ in E if k in ("text", "number", "fx", "cut", "action", "shake")]
    on_caption = [c for c in cues if _accent(c) and not any(abs(cue_moment(c, legacy) - t) <= 0.3 for t in shown)
                  and any(abs(cue_moment(c, legacy) - w["s"]) <= 0.08 for w in words)]
    if len(on_caption) >= 3:                                       # Nate / Amy: no pop on every subtitle
        warns.append(f"{len(on_caption)} pops / clicks sit on caption words with nothing appearing on screen ("
                     + ", ".join(f"{float(c['t']):.2f}s" for c in on_caption[:6]) + "): keep accents for text / numbers that APPEAR, not for captions")
    risers = [c for c in cues if "riser" in c.get("file", "").lower()]
    for c in risers:                                               # a riser needs a payoff where it tops out
        top = cue_moment(c, legacy)
        payoff = any(c2 is not c and IMPACTY.search(c2.get("file", "").lower()) and -0.1 <= cue_moment(c2, legacy) - top <= 0.3 for c2 in cues)
        payoff = payoff or any(k in ("number", "shake", "fx") and -0.1 <= t - top <= 0.3 for t, k, _ in E)
        if not payoff:
            warns.append(f"{float(c['t']):.2f}s: riser {c['file']} tops out at {top:.2f}s with no impact / number / reveal within 0.3 s after - "
                         "put it before a real payoff or drop it")
    if len(risers) > max(1, int(total // 20) + 1):
        warns.append(f"{len(risers)} risers in {total:.0f} s - max ~1 per 20 s, or they lose their power")
    er = _ears_report(slug) if not rg else None                    # EARS (optional): the last listen of exactly this cues.json + mix
    if er:                                                         # a report only: never a WARN / FIX
        notes.append(f"ears report ({er['when']}): {er['summary']} - {os.path.relpath(SD(slug, 'ears.md'), ROOT)}")
    if legacy and cues:
        notes.append("old cues.json (no \"v\": 2): t = file START, mixed as before; `sounddesign migrate " + slug + "` converts it to t = the moment")
    if not quiet:
        print((f"[sound] {part} ({float(rg['a']):.2f}-{float(rg['b']):.2f} s): " if rg else "[sound] ")
              + f"{len(cues)} cues in {len(moments)} moments ({len(cues) - len(moments)} layered), one moment every "
              f"{span / max(1, len(moments) - 1):.1f} s, music: {(mus or {}).get('file', 'none')}, families: "
              + ", ".join(f"{k} {v}" for k, v in sorted(fams.items(), key=lambda x: -x[1])) + " | " + ", ".join(f"{v} {k}" for k, v in sorted(cats.items(), key=lambda x: -x[1])))
        for n in notes:
            print("  note:", n)
        for p_ in probs:
            print("  FIX:", p_)
        for w_ in warns:
            print("  WARN:", w_)
        print(("  clean" if not probs else f"  {len(probs)} problem(s)") + (f", {len(warns)} warning(s) (fix them unless the picture really needs it)" if warns else ""))
    _save_peaks()
    return not probs


def _is_whoosh(c):
    return bool(re.search(r"whoosh|swoosh|swish|swipe", str(c.get("file", "")).lower()))


def _moments_of(cues):
    """[(moment t, [its non-accent cues])]: cues within 0.35 s of the moment's first one are one moment (layers count once)"""
    out = []
    for c in sorted((c for c in cues if not _accent(c)), key=lambda c: float(c["t"])):
        if out and float(c["t"]) - out[-1][0] < 0.35:
            out[-1][1].append(c)
        else:
            out.append((float(c["t"]), [c]))
    return out


WHOOSH_KIND = ("whoosh", "swoosh", "swish", "swipe")              # one KIND of sound in different categories: a transition whoosh


def _swap_pool(c, cues, meta, t):
    """every file that could take c's place at t: its family, no cue using it within 30 s of t, on this PC and audible - its own
    category first, then the other categories of its kind (a swoosh <-> a whoosh), similar length first. The categories: library/sfx
    and sfx_local's INDEX.json; a fetched YouTube sound: another download of the same search (web-yt-<search>-<another id>.wav)"""
    f = c.get("file", "")
    cat, fam = _cat(f, meta), family(f)
    used = {x.get("file") for x in cues if x is not c and abs(float(x["t"]) - t) < 30}
    if fam == "web":
        m = re.match(r"(web-yt-.+)-[A-Za-z0-9_-]{11}\.wav$", f)
        return sorted(x for x in _web_index() if m and x != f and x not in used and x.startswith(m.group(1) + "-") and sfx_path(x))
    kin = WHOOSH_KIND if cat in WHOOSH_KIND else (cat,)
    dur = float((meta.get(f, {}) or {}).get("dur") or 1)
    cats = _cats()
    pool = [x for x, cx in cats.items() if cx in kin and x != f and x not in used and family(x) == fam and sfx_path(x)
            and ((meta.get(x, {}) or {}).get("lufs") or -20) > -45]
    return sorted(pool, key=lambda x: (cats.get(x) != cat, abs(float((meta.get(x, {}) or {}).get("dur") or 1) - dur), x))


def _swap_file(c, cues, meta, t, sad=False):
    """another file of c's kind that no cue uses within 30 s of t (_swap_pool: its category first, similar length first) with the
    SAME FEEL (_feel) - never a harsher one: a soft swoosh only becomes another calm one (never swoosh-cc0-sword-01.wav, the closest
    in length - merge did that twice on a crash video), a plain one a plain or calm one, a harsh one (a real sword fight) another
    harsh one first. sad (a sad / serious topic, _sfx_mood): never a harsh / combat / comedic one at all, calm ones first. None =
    nothing of its feel is free (merge then keeps the repeat, or drops the cue when _swap_pool is empty too)"""
    own = FEEL_TIER[_feel(c.get("file", ""))[0]]
    tier = lambda x: FEEL_TIER[_feel(x)[0]]
    fits = [x for x in _swap_pool(c, cues, meta, t) if tier(x) <= own and not (sad and tier(x) == FEEL_TIER["harsh"])]
    if sad:
        fits.sort(key=tier)                                        # (stable: the pool's order inside each feel)
    elif own == FEEL_TIER["harsh"]:
        fits.sort(key=lambda x: -tier(x))
    return fits[0] if fits else None


def merge(slug, quiet=False):
    """the range designers' sound/cues.r<k>.json -> ONE sound/cues.json (v2) -> check. Every part must be there (NOT DONE: r<k> = no
    file written); a cue outside its own range or whose file is not on this PC is dropped (said); then the seams are fixed: the same
    moment twice (one category within 0.35 s) -> one; more than 3 sounds within 0.35 s -> the quietest go; the same file within
    30 s -> another file of its kind, family AND feel (_swap_file: never a harsher one - a soft swoosh never becomes a sword swoosh -,
    and on a sad / serious topic never a harsh / combat / comedic one), else the repeat is KEPT when only files of another feel are
    free ("repeat" marks it: check warns instead of a FIX), or dropped when none is free; a 5-s window with more than 3 moments ->
    the weakest go, whooshes first (then the whole video's 2-s average); risers capped at 1 per 20 s, the ones with a payoff kept.
    ONE music object = the piece ranges.json chose + every part's stops / lifts ("@word" read after the part's start). An existing
    cues.json is kept as cues.before_merge[.N].json. Returns True when check finds no FIX (None when parts are missing)."""
    R = _j(SD(slug, "ranges.json"), {}) or {}
    if not R.get("ranges"):
        raise SystemExit(f"[sound] no sound/ranges.json for {slug}: run `python -m studio.sounddesign brief {slug} [video]` first")
    meta, words = _lib()[1], _words(slug)
    total = float(R.get("total") or 0)
    rs = R["ranges"]
    got, notes, bad, broken, marks = [], [], [], [], {"stops": [], "lifts": []}
    for ri, rg in enumerate(rs):
        p = SD(slug, f"cues.{rg['id']}.json")
        if not os.path.exists(p):
            bad.append(f"NOT DONE: {rg['id']}"); continue
        try:
            d = json.load(open(p, encoding="utf-8-sig"))
        except (OSError, ValueError) as e:                         # one broken file is fixed by hand - never a whole designer pass again
            broken.append(f"{rg['id']}: invalid JSON ({e}) - fix that file (`check {slug} --part {rg['id']}` says it too), then merge again")
            continue
        if not isinstance(d, dict) or not isinstance(d.get("cues"), list):
            broken.append(f"{rg['id']}: not ONE object with a \"cues\" list - fix that file, then merge again"); continue
        a, b = float(rg["a"]), float(rg["b"])
        first, last = ri == 0, ri == len(rs) - 1
        for c in d["cues"]:
            try:
                t = float(c.get("t"))
            except (TypeError, ValueError, AttributeError):
                notes.append(f"{rg['id']}: a cue without a number for t dropped ({str(c)[:60]})"); continue
            if not _owns(a, b, first, last, t):
                notes.append(f"{rg['id']} {t:.2f}s: outside its part ({a:.2f}-{b:.2f} s) - dropped"); continue
            if not sfx_path(c.get("file", "")):
                notes.append(f"{rg['id']} {t:.2f}s: {c.get('file')} is not in the library - dropped"); continue
            try:
                float(c.get("vol", 0.3))
            except (TypeError, ValueError):
                notes.append(f"{rg['id']} {t:.2f}s: vol {c.get('vol')!r} is not a number - dropped"); continue
            got.append(dict({k: v for k, v in c.items() if k != "repeat"}, t=round(t, 3), r=rg["id"]))   # ("repeat": merge's own mark)
        mm = d.get("music_marks") if isinstance(d.get("music_marks"), dict) else {}
        old_mus = d.get("music") if isinstance(d.get("music"), dict) else {}
        if not any(mm.get(k) for k in ("stops", "lifts")) and any(old_mus.get(k) for k in ("stops", "lifts")):
            mm = old_mus                                           # the one-designer format: its marks are not lost (said)
            notes.append(f"{rg['id']}: its stops / lifts sat under \"music\" (the one-designer format) - read as its music_marks")
        for key in ("stops", "lifts"):                             # the music marks: numbers, or "@word" read after the part's start
            for s in (mm.get(key) or []):
                spec, x, why = _mark_parts(key, s)
                t = _when(spec, words, after=a)
                if t is None or not a - 0.05 <= t < b + 0.05:
                    notes.append(f"{rg['id']} music {key[:-1]} {spec!r}: not inside its part / not said - skipped"); continue
                if why:
                    notes.append(f"{rg['id']} music {key[:-1]} {s!r}: {why} - kept as a plain {key[:-1]} at {t:.2f}s")
                marks[key].append(_mark_norm(key, t, x))
    if bad or broken:
        for x in bad + broken:
            print(x)
        print("[sound] merge waits for every part: nothing written - " + " and ".join(
            w_ for w_, on in (("start the missing designer(s)", bad), ("fix the broken file(s)", broken)) if on) + f", then merge {slug} again")
        return None
    cues = sorted(got, key=lambda c: c["t"])

    def drop(c, why):                                              # by identity: two equal cues are still two cues
        notes.append(f"{c['t']:.2f}s {c['file']} ({c['r']}): {why}")
        cues[:] = [x for x in cues if x is not c]
    gs = float(R.get("guard_s", RANGE_GUARD_S))
    for ri, g in enumerate(rs[:-1]):                               # a whoosh / impact / riser a part left in its guard band (check --part
        if rs[ri + 1].get("cut", True):                            # flagged it): the next part owns that picture cut - its sound wins
            b_ = float(g["b"])
            for c in [c for c in cues if c["r"] == g["id"] and b_ - gs <= c["t"] < b_ and _guard_sound(c)]:
                drop(c, f"in {g['id']}'s guard band {b_ - gs:.2f}-{b_:.2f} s - dropped (the cut at {b_:.2f}s is {rs[ri + 1]['id']}'s to sound)")
    for i in range(len(cues) - 1, 0, -1):                          # the same moment twice across a seam: one category, 0.35 s
        c = cues[i]
        twin = next((x for x in cues[:i] if x["r"] != c["r"] and c["t"] - x["t"] < 0.35 and _cat(x["file"], meta) == _cat(c["file"], meta)), None)
        if twin:
            drop(c, f"the same moment as {twin['t']:.2f}s {twin['file']} ({twin['r']}) - dropped")
    while True:                                                    # never more than 3 sounds within 0.35 s
        crowd = next(([x for x in cues if abs(x["t"] - c["t"]) < 0.35] for c in cues
                      if sum(1 for x in cues if abs(x["t"] - c["t"]) < 0.35) > 3), None)
        if not crowd:
            break
        drop(min(crowd, key=lambda x: float(x.get("vol", 0.3))), "a 4th sound at once - the quietest dropped")
    sad, swhy = _sfx_mood(words, member_rules(slug))               # the topic's mood (a crash with deaths: calm swaps only)
    seen, swapped, kept_rep = {}, 0, 0                             # the same file within 30 s: another one of its kind AND feel, the
    for c in list(cues):                                           # repeat kept (only other feels are free), or dropped (none free)
        f = c["file"]
        if f in seen and c["t"] - seen[f] < 30:
            alt = _swap_file(c, cues, meta, c["t"], sad=sad)
            free = [] if alt else _swap_pool(c, cues, meta, c["t"])
            if alt:
                notes.append(f"{c['t']:.2f}s ({c['r']}): {f} was already used at {seen[f]:.2f}s - swapped for {alt}")
                c["file"] = alt; swapped += 1
            elif free:                                             # a repeat is better than a sword on a tragedy
                fe = _feel(f)[0]
                why_ = lambda x: (f"{x} is harsh ({_feel(x)[1]}) - never on this sad / serious topic" if sad and _feel(x)[0] == "harsh"
                                  else f"{x} is {_feel(x)[0]}{' (' + _feel(x)[1] + ')' if _feel(x)[1] else ''} - harsher than its {fe} feel")
                notes.append(f"{c['t']:.2f}s ({c['r']}): {f} was already used at {seen[f]:.2f}s - KEPT as a repeat (a repeat is better than "
                             f"a harsher sound): " + "; ".join(why_(x) for x in free[:3]) + (" ..." if len(free) > 3 else ""))
                c["repeat"] = f; kept_rep += 1
            else:
                drop(c, f"already used at {seen[f]:.2f}s and no other {_cat(f, meta)} file"
                        + (" (or whoosh / swoosh)" if _cat(f, meta) in WHOOSH_KIND else "") + f" of family {family(f)} - dropped")
                continue
        seen[c["file"]] = c["t"]
    rank = lambda c: (not _is_whoosh(c), "riser" in c["file"].lower(), float(c.get("vol", 0.3)))   # whooshes go first, risers last
    mrank = lambda m: max(rank(c) for c in m[1])                   # a moment is as strong as its strongest layer (riser + payoff = one)
    while True:                                                    # no 5-s window with more than 3 moments: the weakest MOMENT goes whole
        M = _moments_of(cues)
        win = next(([m for m in M if t <= m[0] < t + 5] for t, _ in M if sum(1 for t2, _ in M if t <= t2 < t + 5) > 3), None)
        if not win:
            break
        for c in min(win, key=mrank)[1]:
            drop(c, "a 4th moment within 5 s - the weakest moment dropped")
    dens = _video_len(slug) or total                               # the length check measures on: the render's, else the voice's end
    while dens > 0 and _moments_of(cues) and dens / len(_moments_of(cues)) < 2.0:   # the whole video: one moment per 2 s at most
        for c in min(_moments_of(cues), key=mrank)[1]:
            drop(c, "too dense overall - the weakest moment dropped")
    risers = [c for c in cues if "riser" in c["file"].lower()]
    cap = max(1, int(total // 20) + 1)
    if len(risers) > cap:
        try:
            ev = [t for t, k, _ in items(slug)[0] if k in ("number", "shake", "fx")]
        except SystemExit:
            ev = []
        paid = lambda r: any(x is not r and IMPACTY.search(x["file"].lower()) and -0.1 <= cue_moment(x) - cue_moment(r) <= 0.3
                             for x in cues) or any(-0.1 <= t - cue_moment(r) <= 0.3 for t in ev)
        for r in sorted(risers, key=lambda r: (paid(r), float(r.get("vol", 0.3))))[:len(risers) - cap]:
            drop(r, f"more than {cap} risers in {total:.0f} s - " + ("no payoff where it tops out" if not paid(r) else "the quietest one"))
    out = {"v": 2, "cues": cues}
    if R.get("music"):
        mt = lambda s: float(s[0] if isinstance(s, list) else s["t"] if isinstance(s, dict) else s)   # a mark's time
        mus = dict(R["music"], to=round(total, 2) if total else R["music"].get("to"))
        for key in ("stops", "lifts"):                             # every part's marks, in time order, none within 1 s of the last
            ms = sorted(marks[key], key=mt)
            mus[key] = [s for i, s in enumerate(ms) if not i or mt(s) - mt(ms[i - 1]) >= 1.0]
        out["music"] = mus
    out["merged"] = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "ranges": [f"{g['id']} {g['a']}-{g['b']}" for g in R["ranges"]],
                     "family": R.get("family"), "kept": len(cues), "from": len(got), "swapped": swapped, "repeats_kept": kept_rep,
                     "sad": sad}
    p = SD(slug, "cues.json")
    if os.path.exists(p):                                          # never lose a design: the old cues.json is kept
        bk, k = SD(slug, "cues.before_merge.json"), 2
        while os.path.exists(bk):
            bk = SD(slug, f"cues.before_merge.{k}.json"); k += 1
        os.replace(p, bk); notes.append(f"the old cues.json kept as {os.path.relpath(bk, ROOT)}")
    _put_json(p, out, indent=1, ensure_ascii=False)
    if not quiet:
        print(f"[sound] merge {slug}: {len(got)} cues from {len(R['ranges'])} parts -> {len(cues)} in cues.json"
              + (f" ({swapped} swapped for another file of their kind)" if swapped else "")
              + (f", {kept_rep} repeat(s) kept (only harsher files of their kind were free)" if kept_rep else "")
              + (f", music {out['music']['file']} with {len(out['music']['stops'])} stops / {len(out['music']['lifts'])} lifts" if out.get("music") else ""))
        if sad and (swapped or kept_rep):
            print(f"  sound mood: a sad / serious topic ({swhy}) - a repeat is swapped for a calm file of its kind first, never a "
                  "harsh / combat / comedic one")
        for x in notes:
            print("  " + x)
        print(f"  next: python -m studio.sounddesign gaps {slug} -> the GAP FILLER agent -> check -> apply {slug} <rendered.mp4>")
    return check(slug, quiet=quiet)


def migrate(slug):
    """old cues.json (t = where the file starts) -> v2 (t = the moment), sounding exactly the same"""
    p = SD(slug, "cues.json")
    d = _j(p, {}) or {}
    if not _legacy(d):
        print("[sound] cues.json is already v2"); return
    json.dump(d, open(SD(slug, "cues.v1.json"), "w", encoding="utf-8"), indent=1)
    for c in d.get("cues", []):
        c["t"] = cue_moment(c, True)
    d["v"] = 2
    json.dump(d, open(p, "w", encoding="utf-8"), indent=1)
    _save_peaks()
    print(f"[sound] {slug}: {len(d.get('cues', []))} cues -> v2 (t = the moment; old file kept as cues.v1.json)")


def events(slug):
    """(t, kind, what) for everything that happens on screen and deserves a sound (inside a hook doc's real clip: nothing past its
    first frame - its own voice is the show)"""
    cw = _hd_clip_spans(slug)
    E = [(t, k, w) for t, k, w in items(slug)[0] if k in ("cut", "text", "number", "fx", "action", "shake") and not _in_clip(cw, t)]
    if not any(k == "cut" for _, k, _ in E):                       # no engine cuts: the ones detected on the render
        E += [(c, "cut", "picture cut") for c in _j(SD(slug, "cuts.json"), []) or []]
    return sorted(E)


def gaps(slug, sfx=None):
    """every event with no cue within 0.4 s -> sound/gaps.md: the GAP FILLER agent's task"""
    if not (sfx if sfx is not None else sfx_on(slug)):
        print(_nosfx_msg(slug))
        return []
    d = _j(SD(slug, "cues.json"), {}) or {}
    cues = sorted(d.get("cues", []), key=lambda c: c["t"])
    legacy = _legacy(d)
    E = [e for e in events(slug) if _style_snd(e[2]) != "none"]   # (a moment the style leaves silent on purpose is no gap)
    miss = [e for e in E if not any(-0.45 <= cue_moment(c, legacy) - e[0] <= 0.4 for c in cues)]
    print(f"[sound] {len(E)} on-screen events, {len(E) - len(miss)} have a sound, {len(miss)} without:")
    for t, k, w in miss:
        print(f"  {t:6.2f}s  {k:6s} {w}")
    rel = os.path.relpath(SD(slug), ROOT).replace(os.sep, "/")
    try:                                                           # a long video's brief: read in parts (the Read tool stops at 25,000 tokens)
        bp = _read_parts(open(SD(slug, "brief.md"), encoding="utf-8").read())
    except OSError:
        bp = []
    long_ = (" - it is long: read ALL of it, part by part with the Read tool's offset / limit: lines " + _parts_txt(bp)) if bp else ""
    sad, swhy = _sfx_mood(_words(slug), member_rules(slug))        # a sad / serious topic: the gap filler adds calm sounds only
    mood_txt = f"\n- {_mood_line(swhy)}" if sad else ""
    txt = f"""You are the GAP FILLER for the sound design of projects/{_proj(slug)}. The designer already wrote {rel}/cues.json; your job is to find
what is still SILENT that should not be, and add it - nothing else. Read {rel}/brief.md first (timeline, rules, library{long_}).

## On-screen events with NO sound yet
""" + (chr(10).join(f"{t:7.2f}s  {k:6s} {w}" for t, k, w in miss) or "(none)") + f"""

## Your job
- Go through every event above and add the sound it deserves to {rel}/cues.json (keep all existing cues, keep "v": 2: t = the moment):
  text / numbers appearing -> a soft pop / click / typing (vol 0.15-0.3; these accents do not count toward the density limit);
  cuts -> a short whoosh / swoosh with t = the cut (it peaks on the cut by itself; skip a cut only if it already sits under a bigger
  sound or a layer); actions (attack, fall, jump, run, bite) -> that exact sound, layered with what already plays (max 3 at once);
  camera shake -> a low impact / rumble. Stay in the SFX family the designer used.{mood_txt}
- Also listen with your eyes: the brief's timeline may show moments not in this list (a creature appearing, a hit) - add those too.
- Leave an event silent only on purpose (the words carry it, or it would crowd the voice) and say which ones in your reply.
- Missing sounds: `{PY} -m studio.sounddesign fetch "<what>" 2` (never game / film rips).
- Run `{PY} -m studio.sounddesign check {slug}` then `gaps {slug}` until check is clean and every remaining gap is on purpose.
Reply with one line: "added <N> cues (<what>), left silent on purpose: <list or none>"."""
    txt = _with_parts(_wrap(txt), lambda parts: "This file is LONG (every silent event of the video) - more than one Read. Read ALL of it, part "
                      "by part with the Read tool's offset / limit, in this order: lines " + _parts_txt(parts) + ".")
    open(SD(slug, "gaps.md"), "w", encoding="utf-8").write(txt)
    print(f"  -> {rel}/gaps.md (2nd agent, NOT in the background - run_in_background: false, it comes back in that turn: \"read "
          f"{rel}/gaps.md and follow it\")")
    if several(slug):
        print("  " + SEVERAL)
    return miss


# ------------------------------------------------------------------ the mix
def _lufs(p, tp=False):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-vn", "-af", "ebur128=peak=true" if tp else "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)  # -vn: no video decode
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    i = float(m[-1]) if m else None
    if not tp:
        return i
    pk = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", r.stderr)
    return i, (float(pk[-1]) if pk and pk[-1] != "-inf" else None)


def _gain(f):
    """volume factor that levels a file before "vol" (measured on a short: at the raw file level the designed cues sat 20-25 dB under
    the voice = inaudible). Hits / pops (< 1.5 s): peak to -3 dBFS; beds / crowds / risers: their mean level to -16 dB - so "vol" 1.0
    ~ as loud as the voice, 0.3 ~ 10 dB under it, before the duck under the words."""
    try:
        from studio.shortstyles import sfx_level
        mean, mx, d = sfx_level(f)
    except Exception:
        return 1.0
    if mean <= -90:
        return 1.0
    db = (-16.0 - mean) if d >= 1.5 else (-3.0 - mx)
    return round(min(8.0, max(0.1, 10 ** (db / 20))), 3)


def _decode(path, sr=16000, mono=True, ss=None, t=None):
    """an audio file / a video's soundtrack as float32 numpy ((n,) mono or (n, 2) stereo)"""
    import numpy as np
    ch = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", path],
                        capture_output=True, text=True).stdout.strip().split(",")[0]
    mix = (("pan=mono|c0=c0" if ch == "1" else "pan=mono|c0=0.5*c0+0.5*c1") if mono else
           ("pan=stereo|c0=c0|c1=c0" if ch == "1" else "pan=stereo|c0=c0|c1=c1"))     # exact levels (ffmpeg's -ac up / down mix is -3 dB)
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{ss:.3f}"] if ss else []) + ["-i", path] + (["-t", f"{t:.3f}"] if t else []) + \
          ["-vn", "-af", mix, "-ar", str(sr), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    y = np.frombuffer(raw, dtype=np.float32)
    return y if mono else y.reshape(-1, 2)


def _rms_db(y):
    import numpy as np
    return float(20 * np.log10(np.sqrt(np.mean(np.square(y, dtype=np.float64))) + 1e-9)) if len(y) else -120.0


def _span_level(y, sr, spans, inside=True, total=None):
    """RMS dB of a mono signal inside (or outside) the speech spans"""
    import numpy as np
    m = np.zeros(len(y), bool)
    for a, b in spans:
        m[max(0, int(a * sr)):max(0, int(b * sr))] = True
    sel = y[m] if inside else y[~m]
    return _rms_db(sel)


def _voice_level(src, words):
    """(dB, speech spans) of the voice: RMS over the spoken parts (16 kHz mono)"""
    y = _decode(src, 16000)
    sp = _speech(words)
    if not sp:                                                     # no words: frames within 30 dB of the loudest = speech
        import numpy as np
        fr = 1600
        n = len(y) // fr
        if not n:
            return -30.0, []
        lv = 20 * np.log10(np.sqrt((y[:n * fr].reshape(n, fr) ** 2).mean(1)) + 1e-9)
        on = lv > lv.max() - 30
        sp = [[k * 0.1, k * 0.1 + 0.1] for k in np.where(on)[0]]
        if lv.max() < -50:
            return -30.0, []
    return _span_level(y, 16000, sp), sp


def _fresh(path):
    """unlink a file this pass is about to write again: the Premiere / Fast export / CapCut kits HARD-LINK the sound pass's files
    (music_bed.wav, the stems), and a file rewritten in place changed under every earlier export (a Fast export's music lane got
    the next pass's bed). A new file = a new inode; the exports keep theirs. A file another program holds open stays (written as before)."""
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass


LOOP_XF = 3.0                                                      # s of equal-power crossfade where a short piece plays again


def _loop_points(y):
    """where a short piece is cut to play again -> (a, b, xs) in samples. In / out on its 1-s level against its TYPICAL level (median
    of its loud part, -8 dB): a quiet intro / outro never repeats, and one loud frame in a fade-out no longer drags the cut into it -
    never more than 15 % cut on either side. Then snapped to its beat grid (a = the first beat in, b = the last beat out) with a
    crossfade of whole beats (~0.5 s): the next play's beats land on the last play's grid, no flam at the seam. No steady tempo:
    LOOP_XF s, as before."""
    import numpy as np
    mono = y.mean(1)
    a, b = 0, len(y)
    n1 = len(mono) // SR
    if n1 >= 8:
        l1 = 20 * np.log10(np.sqrt((mono[:n1 * SR].reshape(n1, SR).astype(np.float64) ** 2).mean(1)) + 1e-9)
        top = l1[l1 > l1.max() - 30]
        med = float(np.median(top)) if len(top) else float(l1.max())
        on = np.where(l1 > med - 8)[0]
        if len(on):
            cap = int(0.15 * len(y))
            a = min(int(on[0]) * SR, cap)
            b = max(min(len(y), (int(on[-1]) + 1) * SR), len(y) - cap)
    xs = int(min(LOOP_XF, (b - a) / SR / 4) * SR)
    try:
        import librosa
        _, bt = librosa.beat.beat_track(y=librosa.resample(mono.astype(np.float32), orig_sr=SR, target_sr=22050), sr=22050, units="time")
        bt = np.asarray(bt, float)
        if len(bt) >= 8:
            per = float(np.median(np.diff(bt)))
            ai, bi = bt[bt >= a / SR], bt[bt <= b / SR]
            if 0.25 <= per <= 1.5 and len(ai) and len(bi) and bi[-1] - ai[0] >= 8 * per:
                a, b = int(round(ai[0] * SR)), int(round(bi[-1] * SR))
                xs = int(per * max(1, round(0.5 / per)) * SR)       # whole beats: the incoming beat lands on an outgoing one
    except Exception:                                              # noqa: BLE001 - no librosa / no tempo: the plain crossfade
        pass
    return a, b, xs


def _loop_music(y, need):
    """a piece shorter than the bed it must fill (a 250 s piece under a 21-min video left 17 min with NO music, and every stop / lift
    after 250 s did nothing): played again until `need` samples - the first play from its very start, each repeat from where the
    music gets going (its quiet intro left out) and every play cut before its outro, joined on the beat (_loop_points).
    -> (stereo float32 array of exactly `need` samples, plays)"""
    import numpy as np
    if len(y) >= need:
        return y[:need], 1
    a, b, xs = _loop_points(y)
    body = y[a:b] if b - a > SR else y
    xs = min(xs, len(body) // 4)
    out = np.zeros((need, 2), np.float32)
    pos = min(b if b - a > SR else len(y), need)
    out[:pos] = y[:pos]
    plays = 1
    w = np.linspace(0, np.pi / 2, max(1, xs), dtype=np.float32)
    fin, fout = np.sin(w)[:, None], np.cos(w)[:, None]
    while pos < need:
        s0 = max(0, pos - xs)                                     # the crossfade overlaps the end of what is already there
        x = pos - s0
        out[s0:pos] *= fout[-x:] if x else 1
        n = min(len(body), need - s0)
        seg = body[:n].astype(np.float32).copy()
        k = min(x, n)
        if k:
            seg[:k] *= fin[:k]
        out[s0:s0 + n] += seg
        pos = s0 + n
        plays += 1
    return out, plays


def _music_bed(mus, total, words, voice_db, out_wav, speech=None):
    """the music bed, edited like a pro: level-matched -20..-25 dB under the voice (+5 dB in the gaps between lines), a 1-4 kHz dip
    while the voice speaks (an EQ pocket, not only volume), stops (cut out on payoff lines), lifts (swell into a topic change) and an
    ending on a beat with a reverb tail -> a 48 kHz stereo wav the length of the video. Returns the measured stats. speech = the
    words whose spans the bed ducks and dips under (default `words`; a hook doc: + its real clips' own voices, _speech_words) - the
    stops / lifts' "@word" are read on `words`"""
    import numpy as np, soundfile as sf
    from scipy.signal import butter, sosfiltfilt, sosfilt, fftconvolve
    sw = words if speech is None else speech
    a = max(0.0, float(mus.get("from", 0))); b = min(float(mus.get("to", total) or total), total)
    ln = max(0.5, b - a)
    y = _decode(os.path.join(MUSIC, mus["file"]), SR, mono=False, ss=float(mus.get("in", 0) or 0), t=ln + 0.05)
    if not len(y):
        return None
    plays, short_by = 1, ln - len(y) / SR
    if short_by > LOOP_XF + 2.2 + 3 and mus.get("loop", True):      # well short of the bed: it plays again (on the beat) to the end
        y, plays = _loop_music(y, int(ln * SR) + 1)
    elif short_by > 0.05 and mus.get("loop", True):                # only a few seconds short: it comes in that much later and ENDS on its
        a += short_by; ln = b - a                                  # own ending at the video's end (a restart there would be cut by the tail)
    ln = min(ln, len(y) / SR); ns = int(ln * SR); y = y[:ns].astype(np.float32)
    mono = y.mean(1)
    fr = SR // 10                                                  # music level: RMS of its active part (quiet intros don't count)
    nfr = len(mono) // fr
    lv = 20 * np.log10(np.sqrt((mono[:nfr * fr].reshape(nfr, fr) ** 2).mean(1)) + 1e-9) if nfr else np.array([-30.0])
    act = lv[lv > lv.max() - 25] if len(lv) else lv
    mus_db = float(20 * np.log10(np.sqrt(np.mean(10 ** (act / 10))) + 1e-9))
    under = float(mus.get("db", -22)); lift_gap = float(mus.get("gap_db", 5)); carve = float(mus.get("carve", 5))
    no_voice = voice_db is None
    base = (-24.0 if no_voice else voice_db + under) - mus_db       # dB applied to the music while the voice speaks
    C = 100                                                        # control rate (Hz) for the envelopes
    nc = int(ln * C) + 2
    tc = np.arange(nc) / C
    sp = np.zeros(nc)
    for s, e in _speech(sw):
        sp[max(0, int((s - a) * C)):max(0, int((e - a) * C))] = 1
    ms = np.zeros(nc); v = 0.0                                     # smoothed speech: duck in 0.12 s, recover in 0.45 s
    ka, kr = 1 - np.exp(-1 / (0.12 * C)), 1 - np.exp(-1 / (0.45 * C))
    for i in range(nc):
        v += (sp[i] - v) * (ka if sp[i] > v else kr); ms[i] = v
    env_db = base + (0 if no_voice else lift_gap) * (1 - ms)
    lifts_t = []
    for t in mus.get("lifts") or []:                               # swell: +4 dB rising over 1.2 s into t, hold 0.4 s, settle over 2 s
        lf = t if isinstance(t, dict) else {"t": t}                # or a sized swell {"t": 24.9, "db": 12, "rise": 1.2} (a lore short's end)
        tt = _when(lf["t"], words)                                 # a number or "@word" / "word#2"
        if tt is None:
            print(f"[sound] music lift {lf['t']!r}: that word is not in the voice-over - skipped"); continue
        lifts_t.append(tt); x = tt - a; ri = float(lf.get("rise", 1.2))
        up = np.clip((tc - (x - ri)) / ri, 0, 1); down = np.clip(1 - (tc - (x + 0.4)) / 2.0, 0, 1)
        env_db += float(lf.get("db", mus.get("lift_db", 4))) * np.where(tc < x + 0.4, 0.5 - 0.5 * np.cos(np.pi * up), 0.5 - 0.5 * np.cos(np.pi * down))
    stop = np.ones(nc)
    stops = []
    for s in mus.get("stops") or []:                               # cut out (30 ms) on the payoff line, back with a 0.4 s fade-in
        t, d = (_when(s[0], words), float(s[1])) if isinstance(s, (list, tuple)) else (_when(s, words), float(mus.get("stop_len", 1.5)))
        if t is None:
            print(f"[sound] music stop {s!r}: that word is not in the voice-over - skipped"); continue
        d = min(3.0, max(0.6, d)); x = t - a; stops.append((round(t, 2), d))
        stop = np.minimum(stop, np.clip((x - tc) / 0.03, 0, 1) + np.clip((tc - (x + d)) / 0.4, 0, 1))
    fin = float(mus.get("fade_in", 0.6 if a > 0.05 else 0.3))
    stop *= np.clip(tc / max(0.01, fin), 0, 1)
    ts = np.arange(ns) / SR
    g = (10 ** (np.interp(ts, tc, env_db) / 20) * np.interp(ts, tc, stop)).astype(np.float32)
    gm = (10 ** (-carve * np.interp(ts, tc, ms) / 20)).astype(np.float32) if not no_voice else np.ones(ns, np.float32)
    sos = butter(2, [1000, 4000], btype="bandpass", fs=SR, output="sos")
    out = y.copy()
    spans0 = [(s - a, e - a) for s, e in _speech(sw)]
    ref_b = out_b = None
    for ch in range(2):                                            # zero-phase band: music - (1 - g) * band = an exact dip there
        mid = sosfiltfilt(sos, y[:, ch]).astype(np.float32)
        out[:, ch] = (y[:, ch] + (gm - 1) * mid) * g
        if ch == 0 and spans0 and not no_voice:                    # measured: the 1-4 kHz band with vs without the pocket, in speech
            ref_b = _span_level(mid * g, SR, spans0); out_b = _span_level(sosfiltfilt(sos, out[:, 0]), SR, spans0)
        del mid
    tail_at, tail_len = None, 2.2
    if mus.get("tail", True) and ln > 6:                           # end on a beat + a reverb tail (Herman / Gavin)
        try:                                                       # (librosa loads numba on its first resample: a PC whose Smart App
            import librosa                                         # Control / antivirus blocks numba's DLL crashed the whole sound
            y22 = librosa.resample(mono, orig_sr=SR, target_sr=22050)   # pass here - ImportError, 2026-11-09)
            _, beats = librosa.beat.beat_track(y=y22, sr=22050, units="time")
        except Exception:                                          # noqa: BLE001 - no beat grid: the plain cut at ln - tail_len
            beats = []
        target = ln - tail_len
        cands = [float(t) for t in beats if target - 2.5 <= t <= target]
        tcut = max(cands) if cands else target
        k = int(tcut * SR); pre = int(0.3 * SR)
        seg = out[max(0, k - pre):k] * np.linspace(0.2, 1, min(pre, k), dtype=np.float32)[:, None]
        L = int(tail_len * SR); tt = np.arange(L) / SR
        rng = np.random.default_rng(7)
        ir = rng.standard_normal((L, 2)).astype(np.float32) * np.exp(-6.9 * tt / 1.9).astype(np.float32)[:, None]
        ir = sosfilt(butter(2, 5000, fs=SR, output="sos"), ir, axis=0).astype(np.float32)
        ir /= np.sqrt((ir ** 2).sum(0, keepdims=True)) + 1e-9
        wet = fftconvolve(seg, ir, axes=0).astype(np.float32)
        wet *= (np.sqrt((seg ** 2).mean()) + 1e-9) / (np.sqrt((wet[:pre] ** 2).mean()) + 1e-9) * 0.7
        dry_f = int(0.03 * SR)
        out[k - dry_f:k] *= np.linspace(1, 0, dry_f, dtype=np.float32)[:, None]
        out[k:] = 0
        need = k - len(seg) + len(wet)
        if need > len(out):
            out = np.vstack([out, np.zeros((need - len(out), 2), np.float32)])
        out[k - len(seg):need] += wet
        tail_at = round(a + tcut, 2)
    else:                                                          # plain fade ("fade": .25 = a short one: a swell cut on the last word)
        f = min(ns, max(1, int(float(mus.get("fade", 1.5)) * SR))); out[ns - f:ns] *= np.linspace(1, 0, f, dtype=np.float32)[:, None]
    bed = np.zeros((int(total * SR) + 1, 2), np.float32)
    s0 = int(a * SR); n = min(len(out), len(bed) - s0)
    bed[s0:s0 + n] = out[:n]
    if s0 + n >= len(bed) - 1 and n > int(0.2 * SR):              # never cut the tail off mid-ring at the video's end
        f = int(0.2 * SR); bed[-f:] *= np.linspace(1, 0, f, dtype=np.float32)[:, None]
    _fresh(out_wav)                                                # a new file, never the old one rewritten (exports link it)
    sf.write(out_wav, bed, SR, subtype="FLOAT")
    bm = bed.mean(1)                                               # measured: level under the voice + the 1-4 kHz pocket
    spans = _speech(sw)
    st = {"file": mus["file"], "music_db_raw": round(mus_db, 1), "stops": stops, "lifts": [round(t, 2) for t in lifts_t],
          "tail_at": tail_at, "plays": plays}
    if not no_voice and spans:
        sp_db, gp_db = _span_level(bm, SR, spans), _span_level(bm, SR, spans, inside=False)
        st.update(under_voice_speech=round(sp_db - voice_db, 1), under_voice_gaps=round(gp_db - voice_db, 1),
                  mid_carve=round(out_b - ref_b, 1) if ref_b is not None else None)
    return st


CMD_MAX = 30000          # Windows refuses a command line over 32,767 characters (WinError 206): ~170 sounds = an 18-min video
MIX_PATH = None          # None = picked per mix (_mix); "one" / "graph" = forced, no other way tried (the selftests' yardsticks)
MIX_STALL_S = 120        # a mix whose output has not moved for 2 min is stuck (_run_mix): stopped, then tried the other way
MIX_OPEN_S = 1.0         # + this per sound before its first output: ffmpeg opens every sound first (measured ~0.1 s a sound: 550 = ~55 s)
MIX_POLL_S = 2
# The safe mix itself (graph file by version, sounds opened inside it, sub-mixes, sample-exact delays, the timestamp fix, the
# watchdog + one retry the other way) lives in studio/ffmix.py since 2026-10-26: every engine mixes that way now. The names below
# stay (the selftests patch them); each one is ffmix's, with the sound pass's own settings.


def _ff_major():
    """ffmpeg's major version (0 = a git build "N-..." = recent)"""
    return ffmix.ff_major()


_ff_file = ffmix.ff_file                                           # a path inside a filter graph (amovie=filename=...), escaped twice
_adelay_samples = ffmix.adelay_samples                             # the samples adelay=<ms> makes (float32 math)
_out_time = ffmix.out_time                                         # the last output time in an ffmpeg -progress file
_more_files = ffmix.more_files                                     # macOS: room for every sound opened at once


def _sound_len(path):
    """a sound file's length in seconds (no cache written)"""
    try:
        import soundfile as sf
        return float(sf.info(path).duration)
    except Exception:                                              # noqa: BLE001 - a format soundfile does not read: ffprobe
        return _dur(path)


def _mix_groups(spans, size, margin=0.25):
    """the sounds (cue order) in runs of about `size` that never sound at the same time as any sound of another run (ffmix.mix_groups):
    adding up the runs gives exactly the one-mix sum, sample for sample"""
    return ffmix.mix_groups(spans, size, margin, length=_sound_len)


def _long_cmd(args, parts, spans, slug, old_style=None):
    """the same mix for a video with too many sounds for one command line (Windows stops at 32,767 characters, WinError 206: about
    170 sounds = an 18-min video; macOS / Linux allow more but a 30-min video has 500+ sounds), and every mix on ffmpeg 7+
    (_graph_first: its one command can hang): ffmix.to_graph - the filter graph goes to sound/mix_graph.txt (ffmpeg 7+:
    -/filter_complex, older: -filter_complex_script) and every SOUND is opened inside the graph (amovie=<file>, then
    asetpts=PTS-STARTPTS = the timestamps an -i input gets) instead of one "-i <file>" per sound - so the command line stays ~1,000
    characters for ANY number of sounds. Each sound's chain is the short command's (level, trim, fade, timing). The effects bus adds
    the same sounds in the same order, in sub-mixes of ~sqrt(N) sounds in a row that never sound at the same time (_mix_groups),
    each delayed as a whole: one mix of all N sounds pads every sound with silence from 0 s to its moment and libavfilter scans
    every filter for each padding frame (measured, a 31-min video with 527 sounds: the whole apply took 20 min with one mix, 6 min
    with sub-mixes - the same audio, sample for sample). asetpts=N/SR/TB after each adelay: fed by a graph source, adelay leaves
    its lead-in silence without timestamps and the atrim on the effects bus then dropped it (every sound came out ~1.5 s early);
    N/SR/TB = the timestamps adelay gives an -i input. On ffmpeg 5 / 6 a normal video keeps its one command exactly as it was.
    spans: (start s, skip s, trimmed length s | None, file) of each sound, in cue order."""
    old = (0 < _ff_major() < 7) if old_style is None else old_style
    try:
        return ffmix.to_graph(args, range(1, len(spans) + 1), os.path.abspath(SD(slug, "mix_graph.txt")),
                              spans={f"s{k}": sp for k, sp in enumerate(spans, 1)}, group_min=1, old=old, parts=parts)
    except ffmix.GraphError as e:
        raise SystemExit(f"[sound] mix graph: {e}")


def _graph_first():
    """ffmpeg 7+ (and git builds, version 0): every mix reads its graph from a file with every sound opened inside it, short ones
    too. Their multi-threaded command line can hang FOREVER near the end of a mix that has one -i per sound (measured on 9.0.2, a
    20-s mix with 11 sounds: stuck in 4 runs of 4, its output time frozen ~2 s before the end while ffmpeg keeps using CPU; 1 run
    of 4 even without a sound that starts before 0 s). The graph-file mix of the same project: 0 of 15; ffmpeg 6.1: 0 of 12 with
    one -i per sound - so ffmpeg 5 / 6 keep the one command. When it does finish, 9.0's one command can also drop the end of the
    effects bus (a real short: its effects stem 0.01-0.2 s short, a different length each run, so the master's last seconds
    changed); the graph file gives the full stem, bit-identical to ffmpeg 6.1's one command (and on 6.1 both ways give the same
    final, sample for sample)."""
    return ffmix.graph_first(_ff_major())


def _run_mix(args, n=0, watch=True):
    """run one ffmpeg mix and watch it -> (return code, its error text, stuck): ffmix.run_watched with MIX_STALL_S / MIX_OPEN_S /
    MIX_POLL_S (a mix whose output time has not moved for MIX_STALL_S is stopped; no fixed time limit; MIX_OPEN_S more per sound
    before the first output)."""
    return ffmix.run_watched(args, n, watch, stall_s=MIX_STALL_S, open_s=MIX_OPEN_S, poll_s=MIX_POLL_S)


def _mix(full, parts, spans, slug):
    """run the mix: ONE command (one -i per sound, the graph inline) or the GRAPH FILE (_long_cmd: sound/mix_graph.txt, every sound
    opened inside it) - the same audio, sample for sample. The graph file when one command line would be too long for Windows and
    on ffmpeg 7+ (_graph_first); one command on ffmpeg 5 / 6. A mix that gets stuck (_run_mix) is tried once more the other way
    (the same way again when the other one is too long); a graph-file mix that fails is tried as one command when that fits (an
    ffmpeg without amovie). full: the one command. (ffmix.run)"""
    def long_note():
        print(f"[sound] {len(spans)} sounds: the mix reads its filter graph (every sound opened inside it) from "
              f"{os.path.relpath(SD(slug, 'mix_graph.txt'), ROOT)} - one command line would be too long for Windows")
    _more_files(len(spans))
    try:
        ffmix.run(full, lambda old: _long_cmd(full, parts, spans, slug, old_style=old), len(spans), tag="[sound]", forced=MIX_PATH,
                  cmd_max=CMD_MAX, runner=lambda a, n: _run_mix(a, n), major=_ff_major(), on_long=long_note, stall_s=MIX_STALL_S)
    except ffmix.MixError as e:
        raise SystemExit("mix failed: " + (f"ffmpeg got stuck (its output did not move for {MIX_STALL_S} s) - run apply again" if e.stuck
                                           else e.err[-600:]))


def apply(slug, video, out=None, stems=False, force=False, no_sfx=None, ears=False, audio_only=False):
    """cues.json under the voice -> <video>_sd.mp4 at -14 LUFS. no_sfx (the member chose "Without sound effects"; None = read it from
    the request): nothing to place is fine - the voice (+ the render's own music / the bed in cues.json) is just mastered, and EARS never listens (nothing placed to hear)
    audio_only (Fast export, studio/fastx.py): `video` is the render's soundtrack alone (a wav: the voice padded to the video's
    length) and out a .wav (24-bit PCM, 48 kHz) - the same mix and master, no picture to copy"""
    if _raw_clip(slug) and not force:
        raise SystemExit(_raw_msg(slug))
    if not audio_only:                                             # (Fast export's soundtrack has no picture: nothing to refuse)
        _creator_ok(slug, video)
    no_sfx = no_sfx if no_sfx is not None else not sfx_on(slug)
    d = _j(SD(slug, "cues.json"), {}) or {}
    legacy = _legacy(d)
    cues = sorted([c for c in d.get("cues", []) if sfx_path(c.get("file", ""))], key=lambda c: float(c["t"]))
    if cues and not force:                                         # designed sounds on top of the engine's own = every moment twice (keyed
        n_e, where = engine_sfx(slug, video)                       # on the cues really mixed: "Without" + an old cues.json mixes them too)
        if n_e:
            raise SystemExit(_engine_msg(slug, n_e, where))
        if where:                                                  # a page rebuilt after this video was made: its count is not the video's
            print(f"[sound] WARNING: {slug}: {where} - if that part was rendered with the engine's own sounds, render it again first")
    ears = ears or os.environ.get("RONA_EARS_LISTEN", "").strip().lower() in ("1", "true", "on", "yes")
    if ears and no_sfx and not cues:                               # "Without sound effects": nothing placed = nothing for EARS to hear
        print("[sound] ears: no listening report - this video has no sound effects (Without sound effects)")
        ears = False
    if ears:                                                       # EARS (optional): a listening report after the mix (effects stem)
        try:
            from studio import ears as _ears
            ears = _ears.available()
        except Exception:                                          # noqa: BLE001
            ears = False
        if not ears:
            print("[sound] ears: not installed or switched off - mixing without the listening report")
    out = out or os.path.splitext(video)[0] + "_sd.mp4"
    acodec = ["-c:a", "pcm_s24le", "-ar", "48000"] if audio_only else ["-c:a", "aac", "-b:a", "192k"]
    vmap = [] if audio_only else ["-map", "0:v"]
    vcopy = [] if audio_only else ["-c:v", "copy"]
    mus = d.get("music")
    if mus and not os.path.exists(os.path.join(MUSIC, mus.get("file", ""))):
        print(f"[sound] music {mus.get('file')} not found - mixed without it"); mus = None
    if not cues and not mus and not no_sfx:
        raise SystemExit("no usable cues in sound/cues.json")
    total = _dur(video)
    if ears and (not cues or total > _ears.MAX_LISTEN_S):          # it would skip: decided BEFORE any stem is written
        print("[sound] ears: no listening report - " + ("no cues to listen to" if not cues else
              f"the video is {total / 60:.0f} min (listen hears videos up to {_ears.MAX_LISTEN_S // 60} min)") + "; no stem written for it")
        ears = False
    has_a = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", video],
                           capture_output=True, text=True).stdout.strip()
    if not has_a and audio_only:
        raise SystemExit(f"[sound] {video} has no sound")
    if not has_a:                                                  # no-voice shorts (stickman POV loops): give the mix a silent track
        sil = os.path.splitext(out)[0] + ".silent.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-shortest", sil], check=True)
        video = sil
    cuts = _j(SD(slug, "cuts.json")) or timeline(slug, video)[1]
    words = _words(slug)
    sw = _speech_words(slug, words)                                # + a hook doc's real clips' own voices: the gate and the bed's dip
    # the duck key = the VOICE only: keyed on the whole soundtrack, a music bed kept every effect ducked all the time (-6 dB on
    # average, the designed sounds were ~22 dB under the mix = inaudible). The project's voice.mp3 when it matches the video
    # (shorts / long-form VO from 0 s), else the soundtrack band-passed to the speech range (a hook doc always: its voice-over runs
    # on its own clock, the real clips play between its lines).
    vo_f = P(slug, "voice.mp3")
    use_vo = not _clip_id(slug) and not _hookdoc(slug) and os.path.exists(vo_f) and abs(_dur(vo_f) - total) < 2.5
    ch = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", video],
                        capture_output=True, text=True).stdout.strip()
    up = "pan=stereo|c0=c0|c1=c0" if ch.split(",")[0] == "1" else "aformat=channel_layouts=stereo"   # a mono voice keeps its level (aformat: -3 dB)
    args = ["ffmpeg", "-v", "error", "-y", "-i", video]
    for c in cues:
        args += ["-i", sfx_path(c["file"])]
    nxt = len(cues) + 1
    parts = []
    if use_vo:
        args += ["-i", vo_f]
        parts += [f"[0:a]aresample=48000,{up}[vo]",
                  f"[{nxt}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{total:.3f}[key]"]
        nxt += 1
    elif sw:                                                       # no separate voice file: the soundtrack's speech band, GATED by the
        import numpy as np, soundfile as sf                        # word times (a clip's own music in the gaps must not duck the effects)
        kn = np.zeros(int(total * 16000) + 1, np.float32)
        for a_, b_ in _speech(sw):
            i, j = max(0, int(a_ * 16000)), min(len(kn), int(b_ * 16000))
            if j > i:
                kn[i:j] = np.minimum(1, np.minimum(np.arange(j - i), np.arange(j - i)[::-1]) / 320)
        sf.write(SD(slug, "duck_gate.wav"), kn, 16000)
        args += ["-i", SD(slug, "duck_gate.wav")]
        parts += [f"[0:a]aresample=48000,{up},asplit=2[vo][k0]", "[k0]highpass=f=250,lowpass=f=3500[kb]",
                  f"[{nxt}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{total:.3f}[kg]", "[kb][kg]amultiply[key]"]
        nxt += 1
    else:
        parts += [f"[0:a]aresample=48000,{up},asplit=2[vo][k0]", "[k0]highpass=f=250,lowpass=f=3500[key]"]
    mstat = None
    if mus:
        vdb, _ = _voice_level(video, words)                      # the voice as it sits in the mix
        vdb = None if not words and vdb <= -29.9 else vdb
        bed = SD(slug, "music_bed.wav")
        mstat = _music_bed(mus, total, words, vdb, bed, speech=sw)
        if mstat:
            args += ["-i", bed]
            parts.append(f"[{nxt}:a]aformat=channel_layouts=stereo,atrim=0:{total:.3f}[mus]"); nxt += 1
        else:
            mus = None
    labels, aligned, spans = [], 0, []
    for k, c in enumerate(cues, 1):
        ref = float(c["t"])                                        # the moment (old files: the start)
        st = cue_start(c, legacy); aligned += st != ref
        skip = max(0.0, -st); st = max(0.0, st); ms = int(st * 1000)
        u = c.get("until", "cut")                                  # a sound belongs to its scene: stop at the next cut
        end = (next((x for x in cuts if x > ref + 0.25), None) if u == "cut" else None if u == "full" else float(u))
        cut_f = f",atrim=start={skip:.3f},asetpts=PTS-STARTPTS" if skip > 0.001 else ""
        lim = None
        if end and end - st > 0.05:
            ln = end - st; fd = min(0.15, ln / 3)
            cut_f += f",atrim=0:{ln + fd:.3f},afade=t=out:st={ln - fd / 2:.3f}:d={fd:.3f}"
            lim = ln + fd
        spans.append((ms / 1000.0, skip, lim, sfx_path(c["file"])))   # where it sounds (a long video's mix groups the sounds by it)
        g = float(c.get("vol", 0.3)) * _gain(sfx_path(c["file"]))     # files peak 30 dB apart: level them first (like the engines' own SFX)
        parts.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo{cut_f},volume={g:.3f},adelay={ms}|{ms}[s{k}]")
        labels.append(f"[s{k}]")
    final = ["[vo]"]
    if labels:                                                     # every effect ducks under the voice (sidechain): layers never cover the words
        parts.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,apad,atrim=0:{total:.3f}[fxbus]")
        parts.append("[fxbus][key]sidechaincompress=threshold=0.04:ratio=4:attack=8:release=280:makeup=1[fxd]")
        final.append("[fxd]")
    else:
        parts.append("[key]anullsink")
    if mus:
        final.append("[mus]")
    maps = []
    if stems or ears:                                              # the stems before the master (relative levels = the mix's); ears
        for lab, name in (("vo", "voice"), ("fxd", "fx"), ("mus", "music")):   # alone: only the effects stem, to a file listen removes
            if (stems or name == "fx") and f"[{lab}]" in final:
                parts.append(f"[{lab}]asplit=2[{lab}_m][{lab}_s]")
                final[final.index(f"[{lab}]")] = f"[{lab}_m]"
                maps += ["-map", f"[{lab}_s]", "-c:a", "pcm_s16le", SD(slug, f"stem_{name}.wav" if stems else EARS_STEM)]
                _fresh(maps[-1])
    parts.append("".join(final) + f"amix=inputs={len(final)}:normalize=0:duration=first,atrim=0:{total:.3f},loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]")
    args += ["-filter_complex", ";".join(parts), *vmap, "-map", "[a]", *vcopy, *acodec, out] + maps
    _mix(args, parts, spans, slug)                                 # one command or the graph file (long video / ffmpeg 7+), watched
    lufs, tp = _lufs(out, tp=True)                                 # one-pass loudnorm undershoots, and on a dense mix its 192 -> 48 kHz +
    hot = tp is not None and tp > -1.0                             # the AAC encode push the true peak over -1 dBTP (a 31-min, 550-sound
    if lufs is not None and (abs(lufs + 14) > 0.4 or hot):        # mix: +1.1): then a gain + limiter pass; -2 dBFS before the AAC
        tmp = out + (".tmp.wav" if audio_only else ".tmp.mp4")     # encode lands at -1.6 dBTP there (0.84 = -1.5 dBFS: -1.0)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-af", f"volume={-14 - lufs:.2f}dB,alimiter=limit={0.79 if hot else 0.84}:level=false",
                        *vcopy, *acodec, tmp], check=True)
        os.replace(tmp, out); lufs = _lufs(out)
    cred = []                                                      # the description credits (MacLeod needs one; YouTube sources kept)
    if mus:
        cred.append(_web_music().get(mus["file"], {}).get("credit") or f"Music: {mus['file']} - Kevin MacLeod (incompetech.com), CC BY 4.0")
    for c in cues:
        w = _web_index().get(c["file"])
        if w and w.get("source") == "YouTube":
            cred.append(f"Sound: {w.get('title', '')[:60]} - {w.get('url')}")
        elif w and w.get("credit"):                                # Openverse CC BY: the attribution line is required
            cred.append(f"Sound: {w['credit']}")
    if cred:
        open(SD(slug, "CREDITS.txt"), "w", encoding="utf-8").write("\n".join(dict.fromkeys(cred)) + "\n")
    _save_peaks()
    if not cues:                                                   # "Without sound effects": the voice (+ music) mastered, nothing placed
        print(f"[sound] no sound effects placed: voice{' + music bed' if mus else ' (+ the music already in the render)'} "
              f"mastered -> {out}" + (f" ({lufs:.1f} LUFS)" if lufs is not None else "")
              + (f" | credits: {os.path.relpath(SD(slug, 'CREDITS.txt'), ROOT)}" if cred else ""))
    else:
        print(f"[sound] {len(cues)} cues ({aligned} peak-aligned{', old cues.json: file starts' if legacy else ''}){' + music bed' if mus else ''} "
              f"mixed under the voice (ducked) -> {out} ({lufs:.1f} LUFS)" + (f" | credits: {os.path.relpath(SD(slug, 'CREDITS.txt'), ROOT)}" if cred else "")
              if lufs is not None else f"[sound] -> {out}")
    if mstat:
        print(f"[sound] music {mstat['file']}: " + (f"{mstat['under_voice_speech']} dB under the voice while it speaks, {mstat['under_voice_gaps']} dB in the gaps, "
                                                   f"1-4 kHz pocket {mstat['mid_carve']} dB" if "under_voice_speech" in mstat else "no voice: bed at -24 dBFS")
              + (f", played {mstat['plays']} times (crossfaded) to cover the video" if mstat.get("plays", 1) > 1 else "")
              + (f", stops {mstat['stops']}" if mstat["stops"] else "") + (f", lifts {mstat['lifts']}" if mstat["lifts"] else "")
              + (f", ends on a beat at {mstat['tail_at']} s + reverb tail" if mstat["tail_at"] else f", {float(mus.get('fade', 1.5)):g} s fade"))
        json.dump(mstat, open(SD(slug, "music_stats.json"), "w"), indent=1)
    if ears:
        tmp = None if stems else SD(slug, EARS_STEM)
        try:
            listen(slug, out, stem=SD(slug, "stem_fx.wav") if stems else tmp)
        except Exception as ex:                                    # noqa: BLE001 - the mix is done; a failed listen never undoes it
            print(f"[sound] ears: listen skipped ({str(ex)[:100]})")
        finally:
            if tmp and os.path.exists(tmp):
                os.remove(tmp)
    return out


def measure(slug, out=None, plot=True):
    """listening proxies on the stems of the last `apply --stems`: effects / music level under the voice while it speaks and in the gaps,
    the voice band (300-3400 Hz) vs everything else, the final LUFS / true peak, and a loudness plot -> sound/measure.png"""
    import numpy as np, soundfile as sf
    from scipy.signal import butter, sosfiltfilt, welch
    st = {}
    for name in ("voice", "fx", "music"):
        p = SD(slug, f"stem_{name}.wav")
        if os.path.exists(p):
            y, sr = sf.read(p, dtype="float32", always_2d=True)
            st[name] = y.mean(1)
    if "voice" not in st:
        raise SystemExit(f"[sound] no stems: run `apply {slug} <video> --stems` first")
    spans = _speech(_speech_words(slug))                           # (a hook doc: + its real clips' own voices, as apply keyed the mix)
    sr = 48000
    vdb = _span_level(st["voice"], sr, spans) if spans else _rms_db(st["voice"])
    R = {"voice_speech_db": round(vdb, 1)}
    band = butter(4, [300, 3400], btype="bandpass", fs=sr, output="sos")
    vband = _span_level(sosfiltfilt(band, st["voice"]), sr, spans) if spans else None
    for name in ("fx", "music"):
        if name in st:
            y = st[name]
            R[f"{name}_under_voice_speech"] = round(_span_level(y, sr, spans) - vdb, 1) if spans else None
            R[f"{name}_under_voice_gaps"] = round(_span_level(y, sr, spans, inside=False) - vdb, 1) if spans else None
            if vband is not None:
                R[f"{name}_voiceband_under_voice"] = round(_span_level(sosfiltfilt(band, y), sr, spans) - vband, 1)
            w = int(0.1 * sr); n = min(len(y), len(st["voice"])) // w   # while it actually plays: its level vs the voice's there
            if n:
                lv = 20 * np.log10(np.sqrt((y[:n * w].reshape(n, w) ** 2).mean(1)) + 1e-9)
                vv = 20 * np.log10(np.sqrt((st["voice"][:n * w].reshape(n, w) ** 2).mean(1)) + 1e-9)
                on = lv > lv.max() - 30
                both = on & (vv > vv.max() - 30)
                R[f"{name}_while_playing_vs_voice_avg"] = round(float(np.median(lv[on])) - vdb, 1) if on.any() else None
                R[f"{name}_over_words_vs_voice_there"] = round(float(np.median(lv[both] - vv[both])), 1) if both.any() else None
            w = int(0.4 * sr); n = len(y) // w                    # loudest 0.4 s window vs the voice's
            if n:
                lv = 20 * np.log10(np.sqrt((y[:n * w].reshape(n, w) ** 2).mean(1)) + 1e-9)
                R[f"{name}_loudest_vs_voice"] = round(float(lv.max()) - vdb, 1)
    vid = out or next((o for o in sorted(glob.glob(os.path.join(os.path.dirname(_video_of(slug) or P(slug, "out", "x")), "*_sd.mp4")),
                                                key=os.path.getmtime)[::-1]), None)
    if vid and os.path.exists(vid):
        R["final"] = os.path.relpath(vid, ROOT); R["lufs"], R["true_peak"] = _lufs(vid, tp=True)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(2 if "music" in st else 1, 1, figsize=(12, 6.5 if "music" in st else 3.6), squeeze=False)
        a0 = ax[0][0]; w = int(0.1 * sr)
        for name, col in (("voice", "#2f6cd8"), ("fx", "#e5383b"), ("music", "#3a9d5d")):
            if name in st:
                y = st[name]; n = len(y) // w
                lv = 20 * np.log10(np.sqrt((y[:n * w].reshape(n, w) ** 2).mean(1)) + 1e-9)
                lv = np.convolve(lv, np.ones(4) / 4, mode="same")
                a0.plot(np.arange(n) * 0.1, lv, color=col, lw=1, label=name)
        for a, b in spans:
            a0.axvspan(a, b, color="#2f6cd8", alpha=0.06, lw=0)
        d = _j(SD(slug, "cues.json"), {}) or {}
        for c in d.get("cues", []):
            a0.axvline(cue_moment(c, _legacy(d)), color="#e5383b", alpha=0.25, lw=0.6)
        a0.set_ylim(-70, 0); a0.set_ylabel("dBFS (0.1 s RMS)"); a0.set_xlabel("s"); a0.legend(loc="upper right", fontsize=8)
        a0.set_title(f"{slug}: voice vs effects vs music (blue bands = speech, red lines = cue moments)", fontsize=10)
        if "music" in st and spans:
            a1 = ax[1][0]; y = st["music"]
            m = np.zeros(len(y), bool)
            for a, b in spans:
                m[int(a * sr):int(b * sr)] = True
            for sel, lab, col in ((m, "music while the voice speaks", "#3a9d5d"), (~m, "music in the gaps", "#999999")):
                if sel.sum() > sr:
                    f, p = welch(y[sel], fs=sr, nperseg=4096)
                    a1.semilogx(f[1:], 10 * np.log10(p[1:] + 1e-14), color=col, lw=1, label=lab)
            a1.axvspan(1000, 4000, color="#f2c14e", alpha=0.15, lw=0, label="1-4 kHz pocket")
            a1.set_xlim(40, 16000); a1.set_xlabel("Hz"); a1.set_ylabel("dB"); a1.legend(fontsize=8)
        fig.tight_layout(); fig.savefig(SD(slug, "measure.png"), dpi=90); plt.close(fig)
        R["plot"] = os.path.relpath(SD(slug, "measure.png"), ROOT)
    er = _ears_report(slug)                                        # EARS (optional): the last `listen`, while cues.json is unchanged
    if er:
        R["ears"] = er["summary"]
    json.dump(R, open(SD(slug, "measure.json"), "w"), indent=1)
    print(f"[sound] measure {slug}: " + ", ".join(f"{k} {v}" for k, v in R.items()))
    return R


# ------------------------------------------------------------------ EARS (optional, studio/ears.py): a listening REPORT on the effects stem
BUILDUP = re.compile(r"whoosh|swoosh|swish|riser|rise|swell|sweep")
EARS_STEM = "ears_stem_fx.wav"                                     # the effects stem apply writes for listen only (removed after it)
EARS_V = 3                                                         # ears.json layout (older reports are heard again)


def _heard(s, f):
    """a cue earshot found on the effects stem: a sound within 100 ms (or a build-up / level peak there); a whoosh / riser lined up
    by its PEAK may start 100-250 ms off ("off") - that is its shape, not a timing problem"""
    return bool(s) and (s.get("status") in ("OK", "near", "swell", "peak") or (s.get("status") == "off" and bool(BUILDUP.search(f.lower()))))


def _cues_sha(slug):
    try:
        with open(SD(slug, "cues.json"), "rb") as f:
            import hashlib
            return hashlib.sha1(f.read()).hexdigest()[:16]
    except OSError:
        return None


def _fsig(p):
    try:
        st = os.stat(p)
        return [st.st_size, int(st.st_mtime)]
    except (OSError, TypeError):
        return None


def _ears_report(slug):
    """sound/ears.json of the last `listen`, only while ears is on (installed, not RONA_NO_EARS=1), cues.json is exactly the one it
    heard and the mixed video it heard is unchanged (a new apply / mix makes it stale) - else None. Starts no ears process"""
    p = SD(slug, "ears.json")
    if not os.path.exists(p):
        return None
    try:
        from studio import ears as _ears
        if not _ears.available():
            return None
    except Exception:                                              # noqa: BLE001
        return None
    e = _j(p)
    if not e or e.get("v") != EARS_V or not e.get("cues_sha") or e["cues_sha"] != _cues_sha(slug):
        return None
    return e if e.get("final_sig") and _fsig(os.path.join(ROOT, e.get("final") or "")) == e["final_sig"] else None


def _ears_brief_note():
    """one extra line for the sound designer's brief - only when ears is installed and on (else "": the brief as before)"""
    try:
        from studio import ears as _ears
        if not _ears.available():
            return ""
    except Exception:                                              # noqa: BLE001
        return ""
    return ("\n- EARS is installed here: every `fetch` download is heard against what you asked for (a wrong one is set aside, a doubtful "
            "one is marked WEAK - prefer another file, or ask the member to listen to it before you use it). Fetch every missing sound in ONE command, e.g. `fetch \"wolf growl\" "
            "\"jet flyby\" 2`: the listening model loads once per command (~20-60 s), not once per sound.")


def listen(slug, video=None, quiet=False, stem=None):
    """EARS (optional, BETA) - a REPORT, never a gate and never a WARN: earshot's onset detector + cue sync (studio/ears_worker.py,
    no AI model) hears the EFFECTS STEM of the last mix: is each cue's sound there AT its moment? -> sound/ears.json + ears.md.
    Measured on reaper_v35_promo (17 cues) and stick_long_demo_cozy (34): the same answer for every cue as the full `earshot
    timeline` with its models, ~15 s instead of 4-6 min. It does NOT judge the mix (is an effect heard over the voice / music?):
    earshot's mix prominence measures the nearest onset, often a syllable or a music hit - not the effect.
    The stem: `apply ... --ears` writes one for listen (and removes it after); `apply --stems` keeps sound/stem_fx.wav. Videos over
    5 min are heard in 4-min windows (a window that fails leaves only its own cues unheard), over 20 min: skipped. Returns the
    report or None (not installed, switched off, too long, no stem, failed) - it never stops the sound pass."""
    try:
        from studio import ears as _ears
    except Exception as ex:                                        # noqa: BLE001
        print(f"[sound] ears: skipped ({str(ex)[:80]})")
        return None
    if not _ears.available():
        print("[sound] ears: " + ("switched off (RONA_NO_EARS=1)" if _ears.disabled() else
                                  "not installed - it is optional: `python -m studio.sounddesign ears setup` (~2.4 GB, once)"))
        return None
    d = _j(SD(slug, "cues.json"), {}) or {}
    legacy = _legacy(d)
    cues = sorted([c for c in d.get("cues", []) if sfx_path(c.get("file", ""))], key=lambda c: cue_moment(c, legacy))
    vo = _video_of(slug)
    own = os.path.splitext(vo)[0] + "_sd.mp4" if vo else None      # this video's mix (a podcast clip's folder holds every clip's)
    final = video if video and os.path.exists(video) else own if own and os.path.exists(own) else next(
        (o for o in sorted(glob.glob(os.path.join(os.path.dirname(vo or P(slug, "out", "x")), "*_sd.mp4")), key=os.path.getmtime)[::-1]), None)
    if not final or not cues:
        print(f"[sound] ears: nothing to hear yet ({'no cues' if not cues else 'no mixed video - run apply first'})")
        return None
    total = _dur(final)
    if total > _ears.MAX_LISTEN_S:
        print(f"[sound] ears: skipped - the video is {total / 60:.0f} min (listen hears videos up to {_ears.MAX_LISTEN_S // 60} min)")
        return None
    cp = SD(slug, "cues.json")
    if os.path.getmtime(final) < os.path.getmtime(cp) - 2:
        print(f"[sound] ears: {os.path.relpath(final, ROOT)} is older than cues.json - apply again first (apply ... --ears)")
        return None
    sha, fsig = _cues_sha(slug), _fsig(final)
    prev = _j(SD(slug, "ears.json"))
    if prev and prev.get("v") == EARS_V and prev.get("cues_sha") == sha and prev.get("final_sig") == fsig:
        print(f"[sound] ears (unchanged since the last listen): {prev['summary']} -> {os.path.relpath(SD(slug, 'ears.md'), ROOT)}")
        return prev
    if stem is None:                                               # a stem of THIS mix: written with it (apply --stems)
        s = SD(slug, "stem_fx.wav")
        stem = s if os.path.exists(s) and os.path.getmtime(s) >= max(os.path.getmtime(cp) - 2, os.path.getmtime(final) - 900) else None
    if not stem or not os.path.exists(stem):
        print(f"[sound] ears: no effects stem of this mix - run `python -m studio.sounddesign apply {slug} <video> --ears` (it writes one "
              "for the listen and removes it after)")
        return None
    import time
    t0 = time.time()
    moments = [cue_moment(c, legacy) for c in cues]
    req = [{"t": round(m, 3), "id": f"c{i}"} for i, m in enumerate(moments) if m <= total + 0.05]
    wins = _ears.windows(total)
    work = sum((min(total, b + _ears.CTX_S) - max(0.0, a - _ears.CTX_S)) if a is not None else total for a, b in wins
               if any(a is None or a <= c["t"] < b for c in req))
    if not quiet:
        print(f"[sound] ears: listening to the effects stem of {os.path.relpath(final, ROOT)} ({total:.0f} s, {len(cues)} cues"
              + (f", {len(wins)} windows" if len(wins) > 1 else "") + f") - about {10 + 0.25 * work:.0f} s on a busy PC (no AI model)")
    got, why, wst, failed = {}, {}, [], []
    with _ears.Worker(lock=False) as w:
        for a, b in wins:
            sub = [c for c in req if a is None or a <= c["t"] < b]
            if not sub:                                            # a long video: windows without a cue are not heard
                continue
            r = _ears.cuesync(stem, sub, a, b, worker=w, total=total)
            if r is None:                                          # only THIS window's cues stay unheard; after a timeout the next
                where = "the whole stem" if a is None else f"{a:.0f}-{b:.0f} s"                       # window gets a fresh process
                failed.append({"window": where, "why": w.err or w.last_error or "no answer"})
                for c in sub:
                    why[c["id"]] = f"{failed[-1]['why']} ({where})"
                print(f"[sound] ears: {where} not heard ({failed[-1]['why']})")
                w.revive()
                continue
            for it in r.get("items") or []:
                got[it.get("id")] = it
            wst.append((r.get("stats") or {}, len(sub)))
    if not got:
        print(f"[sound] ears: skipped ({(failed[0]['why'] if failed else 'earshot did not answer')}; details: library/ears_cache/worker_listen.log)")
        return None
    rows = []
    for i, (c, m) in enumerate(zip(cues, moments)):
        s = got.get(f"c{i}")
        st = s.get("status") if s else None
        kind = ("within" if st in ("OK", "near") else "buildup" if _heard(s, c["file"]) else "off" if st == "off" else "none" if st == "no sound"
                else "unheard")
        rows.append({"t": round(m, 2), "file": c["file"], "vol": c.get("vol", 0.3), "why": c.get("why", ""), "kind": kind,
                     "stem": {k: s.get(k) for k in ("status", "offset_ms")} if s else None,
                     **({"unheard": why.get(f"c{i}") or ("after the end of the video" if m > total + 0.05 else "not listened to")}
                        if not s else {})})
    B = {k: [r for r in rows if r["kind"] == k] for k in ("within", "buildup", "off", "none", "unheard")}
    heard = [r for r in rows if r["stem"]]
    offs = sorted(abs(r["stem"]["offset_ms"]) for r in B["within"] if r["stem"].get("offset_ms") is not None)
    n = len(heard)
    stats = {"n_heard": n, "n_cues": len(rows),
             "within_40ms": round(sum(r["stem"]["status"] == "OK" for r in heard) / n, 3) if n else None,
             "within_100ms": round(len(B["within"]) / n, 3) if n else None,
             "median_abs_offset_ms": offs[len(offs) // 2] if offs else None,
             "chance_within_100ms": round(sum(s.get("chance_within_100ms", 0) * k for s, k in wst) / max(1, sum(k for _, k in wst)), 3)}
    parts = [f"earshot heard {len(B['within'])} of {len(rows)} cues within 100 ms of their moment on the effects stem"
             + (f" (median {stats['median_abs_offset_ms']:.0f} ms)" if offs else "")]
    if B["buildup"]:
        parts.append(f"{len(B['buildup'])} as a build-up / whoosh peaking near it")
    if B["off"]:
        parts.append(f"{len(B['off'])} 100-250 ms away ({_ts(B['off'])})")
    if B["none"]:
        parts.append(f"{len(B['none'])} with no clear hit / attack within 250 ms ({_ts(B['none'])})")
    if B["unheard"]:
        parts.append(f"{len(B['unheard'])} not listened to ({_ts(B['unheard'])})")
    secs = round(time.time() - t0)
    rep = {"v": EARS_V, "slug": slug, "cues_sha": sha, "when": time.strftime("%Y-%m-%d %H:%M"), "final": os.path.relpath(final, ROOT),
           "final_sig": fsig, "stem": os.path.relpath(stem, ROOT), "duration": round(total, 2), "seconds": secs, "windows": len(wins),
           "failed_windows": failed, "summary": ", ".join(parts), "all_heard": not (B["off"] or B["none"] or B["unheard"]), "stats": stats,
           **{k: [r["t"] for r in v] for k, v in B.items() if k != "within"}, "cues": rows,
           "earshot": "earshot 0.4.0 (MIT, Leon Lin, github.com/Leonxlnx/earshot): onset detector + cue sync, no AI model"}
    json.dump(rep, open(SD(slug, "ears.json"), "w", encoding="utf-8"), indent=1)
    open(SD(slug, "ears.md"), "w", encoding="utf-8").write(_ears_md(rep))
    print(f"[sound] ears: {rep['summary']} -> {os.path.relpath(SD(slug, 'ears.md'), ROOT)} ({secs} s)")
    return rep


def _ts(rows, n=5):
    return ", ".join("%.2fs" % r["t"] for r in rows[:n]) + (" ..." if len(rows) > n else "")


def _ears_md(r):
    """sound/ears.md: what ears heard, in plain, neutral words (a report for the member / the agent - not a to-do list)"""
    def where(row):
        return f"{row['t']:7.2f} s  {row['file']} (vol {row['vol']}, \"{row['why'][:40]}\")"
    st = r.get("stats") or {}
    L = [f"# What ears heard - {r['slug']} ({r['when']})", "",
         f"A listening REPORT (BETA): earshot's onset detector checked whether each cue's sound is there at its moment on the effects "
         f"stem of {r['final']} ({r['duration']:.0f} s). It does not judge the mix - whether an effect is heard over the voice / music: "
         "listen to the video for that.", "",
         f"Summary: {r['summary']}.", ""]
    if st.get("n_heard"):
        L += [f"Timing: {100 * (st.get('within_40ms') or 0):.0f} % of the {st['n_heard']} cues heard have a sound starting within 40 ms, "
              f"{100 * (st.get('within_100ms') or 0):.0f} % within 100 ms (at random times about {100 * (st.get('chance_within_100ms') or 0):.0f} % "
              "would, with this many sounds on the stem).", ""]
    lists = [("off", "100-250 ms from their moment (a hit / pop usually belongs on the frame; a slow sound can be fine)"),
             ("none", "No clear hit / attack within 250 ms on the effects stem (a slow-building or late-starting file, one cut off by the "
                      "next picture cut - \"until\" - or a very quiet one)"),
             ("unheard", "Not listened to")]
    if any(r.get(k) for k, _ in lists):
        L.append("## Cues to listen to")
        for k, head in lists:
            if r.get(k):
                L.append(f"- {head}:")
                L += [f"  - {where(row)}" + (f" - {row['unheard']}" if row.get("unheard") else "") for row in r["cues"] if row["kind"] == k]
        L.append("")
    else:
        L += [f"All {len(r['cues'])} cues were heard at their moment.", ""]
    L += ["## Every cue", "| t | file | effects stem |", "|---|---|---|"]
    for row in r["cues"]:
        s = row.get("stem")
        so = (f"{s.get('status')}" + (f" {s['offset_ms']:+.0f} ms" if s.get("offset_ms") is not None else "")) if s else f"not listened to ({row.get('unheard')})"
        L.append(f"| {row['t']:.2f} | {row['file']} | {so} |")
    L += ["", "How to read it: OK = a sound starts within 40 ms of the cue, near = within 100 ms (a whoosh that peaks on the cut starts "
              "60-90 ms early: fine), swell / peak = a build-up or a soft level peak there, off = the nearest clear sound is 100-250 ms away "
              "(for a whoosh / riser lined up by its peak that is its shape), no clear hit = no attack, build-up or level peak within 250 ms.",
          f"This report is about {r['final']} as it was mixed for it; after a new apply (a new mix) it is out of date and `check` no longer "
          f"shows it. Heard by {r['earshot']} - an opinion, not a gate: trust your own ears first. "
          f"Again: python -m studio.sounddesign apply {r['slug']} <video> --ears"]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ auto: a solid first cues.json by rules (no sub-agent needed)
SERIOUS = re.compile(r"\b(death|died|dead|dies|kill|killed|killing|war|murder|crash|disaster|victim|cancer|suicide|tragedy|bomb|shot dead|drown)")
MONEY = re.compile(r"\$|€|£|\bmoney\b|\bcash\b|\bdollars?\b|\bprice\b|\bpaid\b|\bsalary\b|\bmillion|\bbillion")
HITACT = re.compile(r"attack|bite|punch|hit|kick|slam|death|die|fall|knock|shoot|shot|crash|jab|cross|hook|smash|headbutt|shock|facepalm")
RUNACT = re.compile(r"sprint|run|gallop|jog|walk")


def _lib():
    idx = _j(os.path.join(SFX, "INDEX.json"), {}) or {}
    meta = _j(os.path.join(SFX, "INDEX_META.json"), {}) or {}
    return idx, meta


def _pool(cat, fam, lo=0.0, hi=99.0, prefer=None, avoid=None, peak=None):
    """library files of one category + family by length (and where they peak: (min, max) s - Muaaz hits ring for seconds, what
    matters is that the hit comes early)"""
    idx, meta = _lib()
    out = []
    for f in idx.get(cat, []):
        m = meta.get(f, {}) or {}
        if family(f) != fam or not os.path.exists(os.path.join(SFX, f)) or (m.get("lufs") or -20) <= -45:
            continue
        if not lo <= float(m.get("dur") or 1) <= hi or (avoid and re.search(avoid, f.lower())):
            continue
        if peak and not peak[0] <= peak_info(os.path.join(SFX, f))["peak"] <= peak[1]:
            continue
        out.append(f)
    if prefer:
        out.sort(key=lambda f: (not re.search(prefer, f.lower()), f))
    return out


class _Picker:
    """rotates through a pool: never the same file within 30 s, never the same file twice in a row"""
    def __init__(self):
        self.used = {}

    def pick(self, pool, t):
        ok = [f for f in pool if t - self.used.get(f, -99) >= 30]
        if not ok:
            return None
        f = min(ok, key=lambda f: (self.used.get(f, -99) > -99, pool.index(f)))  # unused first, then the oldest use
        self.used[f] = t
        return f


def _pick_family(serious, engine=""):
    need = {"whoosh": (0.15, 1.6, None), "impact": (0.1, 10, (0, 0.4)), "riser": (1.2, 6.0, (1.0, 6))}
    sc = {fam: sum(min(4, len(_pool(c, fam, a, b, peak=k))) for c, (a, b, k) in need.items()) for fam in ("muaaz", "core", "cc0")}
    if serious:
        sc["core"] += 3 if sc["core"] else 0                        # the base pack's cinematic hits / soft whooshes (only when installed)
    elif engine in ("stickman", "facecam", "headcast"):
        sc["muaaz"] += 3 if sc["muaaz"] else 0                      # drawn / talking-head shorts: pops + cartoon dings (only when installed)
    # a members' PC has no Muaaz / core pack (not redistributable): the shipped CC0 pack scores highest there; on a tie the Muaaz pack,
    # then the CC0 pack (a full family) before a thin core
    return max(sc, key=lambda f: (sc[f], f == "muaaz", f == "cc0"))


def _avoided(v, avoid):
    """a piece (its INDEX.json entry) whose feel has one of the feels the topic forbids ("Grooving" for a crash)"""
    return bool(avoid) and bool(re.search(rf"\b(?:{avoid})\b", str((v or {}).get("feel") or "").lower()))


def _music_score(v, words, total=0):
    """how well a piece's feel / title matches the mood words (a feel word counts double) -> (score, score - 2 when the piece is far
    shorter than the video)"""
    hay = " ".join(str(v.get(k) or "") for k in ("feel", "title")).lower()
    s = sum(2 * (w[:5] in str(v.get("feel") or "").lower()) + (w[:5] in hay) for w in words)
    m = re.match(r"(\d+):(\d+):(\d+)", v.get("length") or "")
    ln = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) if m else 0
    return s, s - (2 if ln and ln < total * 0.6 and total > 40 else 0)


import random as random  # noqa: E402 - (the bed draw)
RECENT_N = 5                                                       # beds remembered so the next videos get other pieces
_HORROR = re.compile(r"horror|creepy|scary|eerie|haunt|spooky|terror|zombie", re.I)


def _horror(v, mood):
    """a horror piece (its feel / title / description) for a mood that does not ask for one"""
    if _HORROR.search(mood or ""):
        return False
    return bool(_HORROR.search(" ".join(str((v or {}).get(k) or "") for k in ("feel", "title", "description"))))


def _no_horror(avoid, mood):
    """the topic's feels to avoid + the horror feels, unless the mood asks for them"""
    if _HORROR.search(mood or ""):
        return avoid
    return f"{avoid}|horror|creepy|scary" if avoid else "horror|creepy|scary"


def _recent_beds():
    j = _j(os.path.join(MUSIC, "recent.json"), []) or []
    return set(x for x in j[-RECENT_N:] if isinstance(x, str))


def _used_bed(f):
    """remember the bed picked (library/music_web/recent.json, the last 20) -> f"""
    try:
        j = [x for x in (_j(os.path.join(MUSIC, "recent.json"), []) or []) if isinstance(x, str)]
        json.dump((j + [f])[-20:], open(os.path.join(MUSIC, "recent.json"), "w", encoding="utf-8"))
    except Exception:                                              # noqa: BLE001 - never stops the sound step
        pass
    return f


def _pick_music(mood, total, avoid=None, why=None):
    """the bed for a mood: the best piece in library/music_web whose feel / title matches a mood word and whose feel has none of
    `avoid` (a death / disaster: never grooving / bouncy / upbeat / bright); none on this PC: one Kevin MacLeod download of that mood
    (the same filter). Says which piece and why. None fits: None = NO bed, said (never "any piece" again: a calm guide got a dark,
    grooving bed that way)"""
    idx = _web_music()
    words = [w for w in re.findall(r"[a-z]+", mood.lower()) if len(w) > 2]
    why = why or f"mood '{mood}'"
    # (Muse autopilot, 2026-12-14) every video got the same bed - the best local match always won, so "Welcome to HorrorLand"
    # scored a Tutankhamun video and then an elephant-science video: a piece used by the last RECENT_N beds is passed over, the
    # bed is drawn at random among the close matches, and a horror / creepy piece only beds a mood that asks for one
    avoid = _no_horror(avoid, mood)
    recent = _recent_beds()
    left = {f: v for f, v in idx.items() if os.path.exists(os.path.join(MUSIC, f)) and not _avoided(v, avoid)
            and not _horror(v, mood)}
    loc = sorted(((_music_score(v, words, total)[1], f) for f, v in left.items()), reverse=True)
    fresh = [x for x in loc if x[0] > 0 and x[1] not in recent]
    if fresh and fresh[0][0] >= (loc[0][0] if loc else 0) - 1:
        f = random.choice([x[1] for x in fresh if x[0] >= fresh[0][0] - 1][:3])
        print(f"[sound] music: {f} ({idx[f].get('feel') or 'no feel listed'}) - {why}")
        return _used_bed(f)
    try:                                                           # nothing fresh fitting on this PC: Kevin MacLeod downloads
        got = [g for g in music(mood, 4, avoid=avoid) if g not in recent and not _horror(_web_music().get(g), mood)]
        if got:
            f = random.choice(got[:3])
            print(f"[sound] music: {f} (downloaded: {(_web_music().get(f) or {}).get('feel') or 'no feel listed'}) - {why}")
            return _used_bed(f)
    except Exception as ex:
        print(f"[sound] music download skipped: {str(ex)[:60]}")
    if loc and loc[0][0] > 0:                                      # only recent ones fit: the one used longest ago, said
        j = [x for x in (_j(os.path.join(MUSIC, "recent.json"), []) or []) if isinstance(x, str)]
        last = lambda g: max((k for k, x in enumerate(j) if x == g), default=-1)
        f = min((x[1] for x in loc if x[0] > 0), key=last)
        print(f"[sound] music: {f} ({idx[f].get('feel') or 'no feel listed'}) - {why} (used in one of the last {RECENT_N} beds: "
              f"no other piece fits)")
        return _used_bed(f)
    n_off = len(idx) - len(left)
    print(f"[sound] music: NO bed - {why}: none of the {len(idx)} piece(s) in library/music_web fits"
          + (f" ({n_off} with a feel this topic never gets)" if n_off else "") + " and no download found one. Set one by hand "
          "when wanted: `sounddesign music \"<mood words>\"`, then cues.json \"music\" (or brief ... --music \"<file>\")")
    return None


def _creator_ok(slug, video):
    """the render may get its sound pass: never one that still holds other creators' GTA gameplay the video may not use, nor one made
    before the member took those clips out (studio.gtacue creator_problem / stale_render: render again first) -> SystemExit"""
    if not video:
        return
    try:
        from studio import gtacue as GC
        s = str(slug).split(":")[0]
        why = GC.creator_problem(s) or GC.stale_render(s, video)
    except Exception:                                              # noqa: BLE001 - never a stop for any other reason
        why = None
    if why:
        raise SystemExit("[sound] " + why)


def auto(slug, video=None, apply_=True, no_sfx=None):
    """brief -> a rule-based cues.json (v2: t = the moment, peak-aligned in the mix) -> check -> apply (when a video is given).
    no_sfx (None = the member's choice, sfx_on): "Without sound effects" = no effect at all - the music the render has, or the one
    rule-based bed (stops / lifts on the story), mastered to -14 LUFS -> the same <video>_sd.mp4"""
    if _raw_clip(slug):
        print(_raw_msg(slug))
        return None
    chose_off = (not sfx_on(slug)) if no_sfx is None else bool(no_sfx)
    video = video or _video_of(slug)
    if apply_:
        _creator_ok(slug, video)                                   # (before any work: the opt-out wins, also after the render)
    E, info, engine, cuts, total = brief(slug, video, quiet=True)
    if engine == "podcast":
        return None
    words = _words(slug)
    text = " ".join(w["w"] for w in words).lower()
    rules = member_rules(slug).lower()
    serious = len(SERIOUS.findall(text)) >= 2
    no_sfx = chose_off or bool(re.search(r"(?<![a-z])no (sound effects|sfx|sounds?)\b", rules))   # (\bno: "casino sounds", "piano sounds"
    n_e, where = (0, "") if no_sfx else engine_sfx(slug, video)                         # are no "no sounds" - 2026-11-23)
    if n_e:                                                        # the render already has the engine's own sounds: never a 2nd layer
        print(f"[sound] the render already has {n_e} of the engine's own sound effects ({where}: built without RONA_NO_AUTO_SFX=1) - "
              f"no second layer on top of them: the render's own sound as it is (its voice + those engine sounds) + music this time "
              f"(designed sounds: render again with RONA_NO_AUTO_SFX=1)")
        no_sfx = True
    elif chose_off:                                                # "Without" chosen - yet the render may still carry the random ones
        n_off, w_off = engine_sfx(slug, video)
        if n_off:
            print(f"[sound] WARNING: the member chose NO sound effects, but the render still has {n_off} of the engine's own ({w_off}: "
                  "built without RONA_NO_AUTO_SFX=1) - they stay in this mix: render again with RONA_NO_AUTO_SFX=1, then run this again")
    fam = _pick_family(serious, engine) if not no_sfx else "none"    # no effects: no library sound is picked or measured
    long_stick = engine == "stickman" and (_j(P(slug, "scene.json")) or {}).get("aspect") == "16:9"     # V3.5 stickman long-form
    short = total <= 75 or engine in ("shorts", "3d", "podcast clip") or (engine == "stickman" and not long_stick)
    gap = 2.0 if short else 5.5
    no_music = re.search(r"(?<![a-z])no (background )?music", rules)     # (\bno, 2026-11-23: "calm piano music" read as "no music" - no bed)
    no_whoosh = re.search(r"(?<![a-z])no whoosh|(?<![a-z])no transition sound", rules)   # (2026-11-24: "_no whoosh_" too)
    no_pop = re.search(r"(?<![a-z])no pops?|(?<![a-z])no clicks?", rules)
    pk = _Picker()
    low = "low|dark|cinematic|boom|deep|heavy" if serious else None
    pools = {} if no_sfx else {
        "whoosh": _pool("whoosh", fam, 0.15, 1.6, avoid="breath|big|long|reverb|cinematic", peak=(0.05, 0.7))
                  + _pool("swoosh", fam, 0.15, 1.2, avoid="reverb", peak=(0.05, 0.6)),
        "slow": _pool("whoosh", fam, 0.6, 2.6, prefer="cinematic|slow|reverse|deep|big"),
        "pop": (_pool("pop", fam, 0, 2.0, avoid="cartoon|whisker|boing|spring|comical|awkward" if serious else "boing|awkward|comical", peak=(0, 0.25))
                or _pool("click", fam, 0, 0.6, prefer="soft|ui|button"))
               if fam in ("muaaz", "cc0") else _pool("click", fam, 0, 0.6, prefer="soft|ui"),
        "tick": _pool("click", fam, 0, 0.5, prefer="tick|soft|ui|switch") + _pool("ding", fam, 0, 1.2, prefer="ting|ui|soft"),
        "ding": _pool("ding", fam, 0, 1.6, prefer="ting|ding|ui|soft"),
        "cash": _pool("cash", fam, 0, 2.0, prefer="ching|register|purchase", avoid="slot|counter"),
        "typing": _pool("typing", fam, 0.3, 4.0, prefer="pencil|writ|typing|key"),
        "impact": _pool("impact", fam, 0.1, 10, prefer=low or "punch|hit|impact|drop|dramatic", peak=(0, 0.4),
                        avoid="explosion|crash|splash|car-|boom-bam" if not serious else "explosion|punch|splash|boom-bam|cartoon"),
        "shutter": _pool("camera", fam, 0, 1.0, prefer="shutter"),
        "riser": _pool("riser", fam, 1.2, 6.0, prefer="rise-and-hit|riser", peak=(1.0, 6)),
        "steps": [f for f in _pool("foley", fam, 0.5, 30) + _pool("footstep", fam, 0.2, 30) if "step" in f.lower()],
    }
    if pools and _sfx_mood(text, rules)[0]:                        # a sad / serious topic (_sfx_mood): never a harsh / combat /
        pools = {k: [f for f in v if _feel(f)[0] != "harsh"] for k, v in pools.items()}   # comedic file (no sword swoosh on a crash's cuts)
    web = _web_index()
    cands = []                                                     # (priority, t, cue)
    cw = _hd_clip_spans(slug)                                      # a hook doc's real clips: no effect past a clip's first frame

    def add(prio, t, kind, vol, why, **kw):
        cands.append((prio, round(float(t), 3), dict(kind=kind, vol=vol, why=why, **kw)))
    for t, k, w in E:
        wl = w.lower()
        if (t < 0.05 and k in ("start",)) or _in_clip(cw, t):
            continue
        ss = _style_snd(wl)                                         # the style's own sound on this moment (its sfx_map)
        if ss == "none":
            continue                                                # (the channel leaves it quiet)
        if ss and k in ("cut", "text", "number") and pools:
            kind_, pool_ = _style_pool(ss, fam)
            add(1 if k == "cut" else 2, t, kind_, STYLE_VOL.get(kind_, 0.22), (f"the style's {ss}: " + w)[:48], pool=pool_)
            continue
        if k == "cut":
            if re.search(r"jump cut|camera cut \(source\)|back to the (face|speaker)|END HOLD", wl) and engine in ("facecam", "headcast", "podcast clip", "stream clip"):
                continue                                            # talking heads: jump cuts stay silent
            add(1, t, "whoosh", 0.25 if engine != "podcast clip" else 0.24, ("cut: " + w)[:48])
        elif k in ("text", "number") and engine == "stream clip":
            continue                                                # stage directions stay quiet (the room is the sound)
        elif k in ("text", "number"):
            if re.search(r"written|typed|type_stage|typing|\(drawn on\)", wl):
                add(2, t, "typing", 0.2, ("written on: " + w)[:48], until=round(t + 1.0, 2))
            elif MONEY.search(wl):
                add(3, t, "cash", 0.3, ("money on screen: " + w)[:48])
            elif k == "number":
                add(2, t, "tick", 0.22, ("number appears: " + w)[:48])
            elif not re.search(r"^title '.*first 3 s", wl):
                add(2, t, "pop", 0.2, ("appears: " + w)[:48])
        elif k == "fx" and engine == "stream clip":          # stream: sounds on the story moments only
            if wl.startswith("tint"):
                add(4, t, "impact", 0.3, ("colour wash: " + w)[:48])
            elif wl.startswith("glitch"):
                add(3.5, t, "impact", 0.22, "glitch into B&W")
            elif wl.startswith("burn"):
                add(1, t, "whoosh", 0.18, "light-leak burn")
            elif wl.startswith("emoji"):
                add(4.5, t, "impact", 0.38 if "slam" in wl else 0.26, ("emoji: " + w)[:48])
        elif k == "fx":
            if "freeze" in wl:
                add(4, t, "shutter", 0.3, "freeze frame (shutter)"); add(4, t, "impact", 0.32, "freeze impact")
            elif re.search(r"slowmo|rewind", wl):
                add(3, t, "slow", 0.26, ("slow motion: " + w)[:48])
            elif re.search(r"reveal|punch|flash|section|xray|sparks|debris|hole|crack", wl):
                add(3.5, t, "impact", 0.3, ("fx: " + w)[:48])
            elif re.search(r"appears|drawn in|window", wl):
                add(0.5, t, "whoosh", 0.16, ("panel appears: " + w)[:48])
        elif k == "shake":
            add(4, t, "impact", 0.42, "camera shake = impact", until=round(t + 1.6, 2))
        elif k == "action":
            if HITACT.search(wl):
                add(4, t, "impact", 0.38, ("hit: " + w)[:48], until=round(t + 1.6, 2))
                who = [a for a in re.findall(r"\((\w+)\)", wl) if len(a) > 2]      # the creature's own sound (fetched on this PC)
                own = [f for f, v in web.items() if any(a in (v.get("title") or f).lower() for a in who)
                       and re.search(r"snarl|growl|bite|roar|attack|bark|hiss", ((v.get("title") or "") + f).lower())]
                if own:
                    add(3, t - 0.2, "web", 0.25, ("its sound: " + w)[:48], pool=own)
            elif RUNACT.search(wl):
                add(1.5, t, "steps", 0.16, ("moving: " + w)[:48], until="cut", align="start")
    # the payoff(s): the strongest hit / number in the back 2/3 -> one riser each (max 1 per 20 s, at least 20 s apart)
    pay = sorted([(p, t) for p, t, c in cands if p >= 3.5 or (c["kind"] in ("tick", "cash") and t > total * 0.35)],
                 key=lambda x: -(x[0] + 2 * x[1] / max(1.0, total)))   # strong AND late: the real payoff, not the first hit
    payoffs = []
    for p, t in pay:
        if total * 0.3 <= t <= total - 0.6 and all(abs(t - q) >= 20 for q in payoffs) and len(payoffs) < max(1, int(total // 30)):
            payoffs.append(t)
    for t in payoffs:
        add(5, t, "riser", 0.24, "riser into the payoff", until="full")
        if not any(abs(t - t2) < 0.05 and c["kind"] == "impact" for _, t2, c in cands):
            add(4.5, t, "impact", 0.4, "payoff hit", until=round(t + 2.0, 2))
    if no_sfx:
        cands = []
    accepted, moments, accents = [], [], []
    for p, t, c in sorted(cands, key=lambda x: (-x[0], x[1])):
        if (no_whoosh and c["kind"] == "whoosh") or (no_pop and c["kind"] in ("pop", "tick")):
            continue
        if c["kind"] in ("pop", "tick", "typing", "ding", "shutter"):  # accents: their own spacing, they never make it busy
            if any(abs(t - a) < 0.6 for a in accents) or (t < 0.4 and c["kind"] != "typing"):
                continue
            accents.append(t)
        elif c["kind"] in ("steps", "web", "riser"):                # layers: ride on a moment
            if c["kind"] == "steps" and any(a["kind"] == "steps" and t - a["t"] < 10 for a in accepted):
                continue
        else:
            near = [m for m in moments if abs(t - m) < 0.35]
            if c["kind"] == "slow" and (near or any(abs(t - m) < min(gap, 1.2) for m in moments)):
                continue
            if c["kind"] == "whoosh" and (near or any(abs(t - m) < gap for m in moments)):
                continue
            if c["kind"] == "impact" and not near and any(abs(t - m) < min(gap, 1.2) for m in moments):
                continue
            if t < 0.4 and c["kind"] not in ("whoosh", "impact"):
                continue
            if not near:
                moments.append(t)
        if c["kind"] in ("impact", "riser", "web", "cash") and any(a["kind"] == c["kind"] and abs(a["t"] - t) < 0.35 for a in accepted):
            continue                                                # one hit per moment (a bite + its camera shake = one impact)
        f = c.pop("file", None) or pk.pick(c.pop("pool", None) or pools.get(c["kind"]) or [], t)
        if not f:
            continue
        cue = {"t": round(max(0.0, t), 2), "file": f, "vol": c["vol"], "why": c["why"]}
        for k in ("until", "align"):
            if c.get(k) is not None:
                cue[k] = c[k]
        if c["kind"] == "riser":
            top = peak_info(sfx_path(f))["peak"]
            if t - top < 0.3 or any(t - top < b - 0.05 and t > a + 0.3 for a, b in cw):   # no room for the build, or it would build up
                continue                                            # over a real clip's own voice (a pill right after it): the hit stays
        accepted.append(dict(cue, kind=c["kind"]))
    accepted.sort(key=lambda c: c["t"])
    for c in accepted:                                             # a whoosh only lives until the next cut
        c.pop("kind", None)
    d = {"v": 2, "auto": {"family": fam, "engine": engine, "serious": serious, "gap": gap, "payoffs": payoffs}, "cues": accepted}
    if no_sfx:
        d["auto"]["no_sfx"] = ("the member chose Without sound effects" if chose_off else
                               f"the render already has the engine's own sound effects ({where})" if n_e else "the member's rules")
    sb = (_clip_built(slug).get("sound_bed") or {}) if engine == "stream clip" else {}
    if engine == "stream clip":
        payoffs = []                                               # no generic risers on a stream clip (the room carries the payoff)
        accepted = [c for c in accepted if "riser" not in c["file"] and c.get("why") not in ("payoff hit", "riser into the payoff")]
        d["cues"] = accepted
    if not no_music and not _has_music(slug, info) and total > 6:
        rm, tm = _moods(rules)                                     # the member's rules about the music win over the words' mood
        mood, why, avoid = _bed_mood(text, rm, sb, taste_mood=tm)  # ...then their taste's (where the topic allows it), the clip
        #                                                            style's bed, then the topic (deaths: somber)
        if rm == "":
            print("[sound] WARNING: the member's rules talk about the music but name no mood the studio can match - this bed is picked "
                  "by the words; change it by the rules if needed (`sounddesign music \"<mood>\"`, then cues.json \"music\" \"file\")")
        f = _pick_music(mood, total, avoid, why)
        if f:
            sents = _sentences(words)
            lifts = [round(t, 2) for t, s in sents if total * 0.2 <= t <= total * 0.8 and re.match(r"(but|so|now|however|here|then|instead|yet)\b", s.lower())
                     and all(abs(t - p) > 3 for p in payoffs)][:max(1, int(total // 60))]
            stops = [[round(p, 2), 1.5] for p in payoffs if p < total - 3.5]
            d["music"] = {"file": f, "db": -21 if short else -23, "from": 0, "to": round(total, 2), "stops": stops, "lifts": lifts[:3], "tail": True,
                          "mood": mood, "by": "auto"}
            if sb.get("db") is not None:                           # the stream style's own bed level + the drop-out before the payoff
                pt = _clip_built(slug).get("payoff_t")
                sp = float(sb.get("stop_before_payoff") or 0)
                d["music"].update(db=float(sb["db"]), lifts=[],
                                  stops=[[round(max(0.0, pt - sp), 2), sp]] if (pt is not None and sp) else [])
    p = SD(slug, "cues.json")
    if os.path.exists(p):                                          # never lose an agent's design: back it up first
        b = SD(slug, "cues.before_auto.json")
        k = 2
        while os.path.exists(b):
            b = SD(slug, f"cues.before_auto.{k}.json"); k += 1
        os.replace(p, b); print(f"[sound] existing cues.json kept as {os.path.relpath(b, ROOT)}")
    json.dump(d, open(p, "w", encoding="utf-8"), indent=1)
    if chose_off:
        mus_ = (d.get("music") or {}).get("file") or ("the render's own music" if _has_music(slug, info) else "none")
        print(f"[sound] auto --no-sfx ({engine}): WITHOUT sound effects (the member's choice) - voice + music only ({mus_}), "
              f"-14 LUFS master -> {os.path.relpath(p, ROOT)}")
    else:
        print(f"[sound] auto ({engine}, family {fam}{', serious' if serious else ''}): {len(accepted)} cues in {len(moments)} moments + {len(accents)} accents, "
              f"{len(payoffs)} payoff riser(s), music: {(d.get('music') or {}).get('file', 'none')} -> {os.path.relpath(p, ROOT)}")
        check(slug)
    if apply_ and video and os.path.exists(video):
        if not d["cues"] and not d.get("music") and not no_sfx:   # nothing to place and no bed fits (the topic forbids every
            print("[sound] no sound placed, " + ("the render's own music stays" if _has_music(slug, info) else "no bed fits")
                  + " - the voice is mastered as it is (-14 LUFS)")   # piece here): the voice is still mastered - never "no usable
            return apply(slug, video, no_sfx=True)        # cues" (the sound pass failed and the raw render was delivered)
        return apply(slug, video, no_sfx=no_sfx)
    return p


# ------------------------------------------------------------------ fetch: a sound the library does not have (an animal, a specific machine ...)
def _trim(src, dst, max_len=6.0):
    """keep the sound itself: from the first onset above the noise floor to where it has decayed (<= max_len s), 44.1 k stereo"""
    import numpy as np, librosa, soundfile as sf
    wav = src + ".44k.wav"                                           # YouTube gives webm / m4a: decode with ffmpeg first
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ar", "44100", "-ac", "2", wav], check=True)
    y, sr = librosa.load(wav, sr=44100, mono=False)
    mono = y.mean(axis=0) if y.ndim > 1 else y
    rms = librosa.feature.rms(y=mono, frame_length=2048, hop_length=512)[0]
    if not len(rms) or rms.max() <= 0:
        return None
    db = 20 * np.log10(rms / rms.max() + 1e-9)
    loud = np.where(db > -28)[0]
    if not len(loud):
        return None
    a = max(0, loud[0] - 2) * 512
    pk = int(np.argmax(rms)); end = pk
    if (pk * 512 - a) / sr > max_len * 0.6:                       # the loudest moment comes late (a long ambience / compilation): keep around it
        a = max(0, pk * 512 - int(0.6 * sr))
    while end < len(rms) - 1 and db[end] > -32 and (end * 512 - a) / sr < max_len:
        end += 1
    b = min(len(mono), end * 512 + 2048)
    seg = (y[:, a:b] if y.ndim > 1 else y[a:b])
    fade = min(int(0.03 * sr), seg.shape[-1] // 4)
    if fade:
        ramp = np.linspace(1, 0, fade)
        seg = seg.copy(); seg[..., -fade:] *= ramp
    sf.write(dst, seg.T if seg.ndim > 1 else seg, sr)
    return round(seg.shape[-1] / sr, 2)


def _web_index():
    return _j(os.path.join(WEB, "INDEX.json"), {}) or {}


def _save_web(name, title, src_url, source, licence, raw, credit=None, gate=None):
    os.makedirs(WEB, exist_ok=True)
    out = os.path.join(WEB, name)
    d = _trim(raw, out)
    if not d:
        return None
    meta = {"title": title, "url": src_url, "source": source, "license": licence, "dur": d, **({"credit": credit} if credit else {})}
    ears = gate.check(out) if gate else None                       # EARS (optional): does the trimmed sound match what was asked for?
    if ears and ears.get("decision") == "reject":
        _set_aside(name, out, meta, ears, gate.what)
        return None
    return _index_web(name, meta, ears)


@contextlib.contextmanager
def _web_lock(wait=30.0):
    """one writer of library/sfx_web/INDEX.json at a time across processes: range designers can `fetch` at the same time, and two
    read-modify-writes lost entries (a lost Openverse entry = a missing CC BY credit line + a blind 8-s check). A lock file made with
    O_EXCL; one older than 60 s (a killed fetch) is taken over; after `wait` s it writes anyway (never stuck). Windows: while the holder
    removes the lock file it is "delete pending" and a new O_EXCL gets PermissionError - that is a held lock too (waited for), not a
    folder that refuses the file. Yields whether this writer holds the lock."""
    os.makedirs(WEB, exist_ok=True)
    lk, t0, mine = os.path.join(WEB, ".index.lock"), time.time(), False
    while True:
        try:
            os.close(os.open(lk, os.O_CREAT | os.O_EXCL | os.O_WRONLY)); mine = True; break
        except (FileExistsError, PermissionError):
            with contextlib.suppress(OSError):
                if time.time() - os.path.getmtime(lk) > 60:
                    os.remove(lk); continue
            if time.time() - t0 > wait:
                break
            time.sleep(0.05)
        except OSError:                                            # a folder that refuses the lock file: as before, no lock
            break
    try:
        yield mine
    finally:
        if mine:
            with contextlib.suppress(OSError):
                os.remove(lk)


def _index_web(name, meta, ears=None, note=""):
    with _web_lock() as mine:                                      # read + add + write as one step (several fetches at once)
        idx = _web_index()
        idx[name] = dict(meta, **({"ears": ears} if ears else {}))  # (the lock's holder writes in place rather than lose the entry)
        _put_json(os.path.join(WEB, "INDEX.json"), idx, inplace_ok=mine, indent=1, ensure_ascii=False)
    print(f"[sound] + {name} ({meta['dur']}s) - {meta['title'][:50]} [{meta['source']}]" + note + (_ears_tag(ears) if ears else ""))
    return name


ASIDE = "_rejected"                                                # library/sfx_web/_rejected: downloads ears set aside (EARS only)
ASIDE_DAYS = 30


def _set_aside(name, path, meta, ears, what):
    """EARS: a download that does not sound like the request is kept aside in library/sfx_web/_rejected/ with its scores - never
    deleted at once, never used, never remembered as bad (the next fetch that finds it hears it again); gone after 30 days"""
    import time
    qd = os.path.join(WEB, ASIDE)
    os.makedirs(qd, exist_ok=True)
    os.replace(path, os.path.join(qd, name))
    rj = os.path.join(qd, "REJECTED.json")
    d = _j(rj, {}) or {}
    now = time.time()
    for k in [k for k, v in d.items() if now - (v.get("at") or now) > ASIDE_DAYS * 86400]:
        try:
            os.remove(os.path.join(qd, k))
        except OSError:
            pass
        d.pop(k, None)
    d[name] = dict(meta, request=what, ears=ears, at=int(now))
    json.dump(d, open(rj, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    zs = ", ".join(f"'{q}' z {z:+.1f}" for q, z in (ears.get("zs") or {}).items()) or f"z {ears['z']:+.1f}"
    print(f"[sound] ears: set aside {name} - it does not sound like '{what}' ({zs}" + (", near-silent" if ears.get("why") else "")
          + (f"; sounds more like {ears['like']}" if ears.get("like") else "") + f") -> library/sfx_web/{ASIDE} (kept, not used) - trying the next one")


def _recheck(name, gate):
    """EARS: a sound an earlier fetch set aside, heard again for THIS request instead of downloading it again: "kept" (back in
    library/sfx_web + INDEX.json), "aside" (still sounds wrong: the next candidate) or None (not aside / could not check: as usual)"""
    qd = os.path.join(WEB, ASIDE)
    q = os.path.join(qd, name)
    if not gate or not os.path.exists(q):
        return None
    rj = os.path.join(qd, "REJECTED.json")
    d = _j(rj, {}) or {}
    meta = d.get(name)
    if not meta:
        return None
    e = gate.check(q)
    if not e.get("decision"):
        return None
    if e["decision"] == "reject":
        print(f"[sound] ears: {name} (set aside before) still does not sound like '{gate.what}' (z {e['z']:+.1f}) - not used")
        return "aside"
    os.replace(q, os.path.join(WEB, name))
    d.pop(name, None)
    json.dump(d, open(rj, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    _index_web(name, {k: meta[k] for k in ("title", "url", "source", "license", "dur", "credit") if k in meta}, e,
               note=f" (set aside by an earlier fetch, heard again for '{gate.what}': kept)")
    return "kept"


def _ears_tag(e):
    """the fetch line's ears note: the verdict, a WEAK flag, or why the download was not checked"""
    if e.get("decision") == "weak":
        return f" | ears: WEAK match z {e['z']:+.1f} - prefer another file, or ask the member to listen to it first" + (f" (sounds more like {e['like']})" if e.get("like") else "")
    if e.get("decision"):
        return f" | ears: {e['verdict']} z {e['z']:+.1f}"
    if "another ears job" in str(e.get("unchecked")):              # said once for the whole fetch
        return ""
    return f" | ears: not checked ({e.get('skipped') or e.get('unchecked')})"


def _ears_gate():
    """EARS (optional, studio/ears.py): a FetchGate that hears every download of this fetch command - None (= the fetch as before)
    when ears is not installed or RONA_NO_EARS=1"""
    try:
        from studio import ears as _ears
        return _ears.FetchGate() if _ears.available() else None
    except Exception as ex:                                        # noqa: BLE001 - ears never breaks a fetch
        print(f"[sound] ears: skipped ({str(ex)[:80]})")
        return None


def _yt_park(gate):
    """EARS: another process holds the PC's YouTube lock, so this fetch is about to wait - free the warm ears model (and the PC's
    ears lock) first; it starts again at the next download"""
    if not gate:
        return
    try:
        from studio.ytlock import LOCK
        pid = open(LOCK).read().strip()
    except Exception:                                              # noqa: BLE001 - no lock file: nobody holds it
        return
    if pid and pid != str(os.getpid()):
        gate.park()


GENERIC = {"sound", "sounds", "effect", "effects", "sfx", "closing", "opening", "close", "open", "loud", "small", "big", "short", "long", "soft",
           "hard", "fast", "slow", "heavy", "light", "distant", "close", "single", "the", "and", "with"}


def fetch(what, n=2, youtube=True):
    """find + download + trim a sound effect the library lacks -> library/sfx_web/<name>.wav (this PC only, with its source).
    1. Mixkit (free licence: OK in monetised videos, no credit needed; files may not be redistributed -> never shipped in the repo)
    1b. Openverse (api.openverse.org: real recordings, mostly Freesound) - ONLY CC0 / CC BY (commercial use OK; CC BY = the credit
        line is kept in INDEX.json "credit" -> the video description); never NC / ND / SA
    2. YouTube "<what> sound effect" (the segment only; prefer uploads saying royalty-free / no copyright; the URL is kept for credits)
    `what` may be a list: several sounds in one command (with EARS they share one listening process).
    EARS installed (optional, studio/ears.py): each trimmed download is heard against "a <what>" and "the sound of a <what>"; only
    when both score z < 2.4 is it set aside (library/sfx_web/_rejected, with its scores - the next fetch hears it again) and the next
    candidate tried; 2.4-2.8 is kept with a WEAK flag; the score is kept in INDEX.json "ears" (short UI / foley requests: not checked)"""
    gate = _ears_gate()
    got = []
    try:
        for w in ([what] if isinstance(what, str) else list(what)):
            got += _fetch(w, n, youtube, gate.ask(w) if gate else None)
    finally:
        if gate:
            gate.close()
    return got


def _fetch(what, n, youtube, gate):
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import tempfile, urllib.request
    words = [w for w in re.findall(r"[a-z]+", what.lower()) if len(w) > 2]
    slug = re.sub(r"[^a-z0-9]+", "-", what.lower()).strip("-")[:40]
    got, tmp = [], tempfile.mkdtemp(prefix="sfxweb_")
    for tag in dict.fromkeys(["-".join(words[:2]), words[0] if words else "", words[-1] if words else ""]):
        if not tag or len(got) >= n:
            continue
        try:
            h = urllib.request.urlopen(urllib.request.Request(f"https://mixkit.co/free-sound-effects/{tag}/", headers={"User-Agent": "Mozilla/5.0"}),
                                       timeout=30).read().decode("utf-8", "ignore")
        except Exception:
            continue
        titles = [t.strip() for t in re.findall(r'class="item-grid-card__title"[^>]*>([^<]+)<', h)]
        mp3s = list(dict.fromkeys(re.findall(r"https://assets\.mixkit\.co/[^\"\s]+?\.mp3", h)))
        need = [w for w in words if w not in GENERIC] or words      # the specific words (cybertruck, wolf, jet) must ALL be in the title
        hit = lambda t: sum(w[:5] in t.lower() for w in need)
        k_min = len(need) if len(need) <= 2 else -(-2 * len(need) // 3)   # 3+ words: 2 of 3 is enough ("Stadium joy shouting crowd")
        cands = [c for c in zip(titles, mp3s) if hit(c[0]) >= k_min]
        cands.sort(key=lambda x: (-hit(x[0]), -sum(w in x[0].lower() for w in words)))
        for title, url in cands:
            if len(got) >= n:
                break
            name = f"web-mixkit-{re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:40]}.wav"
            if name in got:
                continue
            if name in _web_index():
                got.append(name); continue
            rc = _recheck(name, gate)                                  # EARS: set aside by an earlier fetch -> heard again
            if rc == "kept":
                got.append(name); continue
            if rc == "aside":
                continue
            raw = os.path.join(tmp, "m.mp3")
            if gate:
                gate.prepare()                                       # EARS: its model loads while this file downloads
            try:
                open(raw, "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read())
            except Exception:
                continue
            r = _save_web(name, title, url, "Mixkit", "Mixkit Sound Effects Free License (use in videos OK, no redistribution)", raw, gate=gate)
            if r:
                got.append(r)
    if len(got) < n:
        got += _openverse(what, words, n - len(got), tmp, got, gate)
    if len(got) < n and youtube:
        import yt_dlp
        from studio.shorts import _ydl_cookies, yt_lock                 # research/.yt.lock: one YouTube session on this PC at a time
        from studio import netproxy                                      # the member's download proxy (optional)
        _yt_park(gate)                                                   # EARS: no warm model held while waiting for YouTube
        with yt_lock(), yt_dlp.YoutubeDL(netproxy.apply({"quiet": True, "no_warnings": True, "extract_flat": True})) as y:
            res = (y.extract_info(f"ytsearch10:{what} sound effect", download=False) or {}).get("entries") or []
        def score(e):
            t = (e.get("title") or "").lower()
            return (sum(w in t for w in words) + (1.5 if "sound effect" in t or "sfx" in t else 0) + (1 if re.search(r"royalty|no copyright|free", t) else 0)
                    - (3 if (e.get("duration") or 0) > 600 else 0) - (2 if re.search(r"compilation|1 hour|10 hours|meme", t) else 0))
        need = [w for w in words if w not in GENERIC] or words
        GAME = r"dota|fortnite|minecraft|roblox|league of legends|valorant|overwatch|warcraft|pokemon|mario|zelda|gta|call of duty|halo|skyrim|elden|movie|film|netflix|disney|marvel|anime"
        ok_res = [e for e in res if all(w[:5] in (e.get("title") or "").lower() for w in need)   # never "the horn" for "the door"
                  and not re.search(GAME, (e.get("title") or "").lower())]                      # game / film rips are someone's copyrighted asset
        if not ok_res:
            print(f"[sound] YouTube: no title with all of {need} - try other words (e.g. the object + the action)")
        for e in sorted(ok_res, key=lambda e: -score(e))[:4]:
            if len(got) >= n:
                break
            name = f"web-yt-{slug}-{e['id']}.wav"
            if name in _web_index():
                got.append(name); continue
            rc = _recheck(name, gate)                                  # EARS: set aside by an earlier fetch -> heard again
            if rc == "kept":
                got.append(name); continue
            if rc == "aside":
                continue
            o = {"quiet": True, "no_warnings": True, "noplaylist": True, "cookiefile": _ydl_cookies(), "format": "bestaudio/best",
                 "outtmpl": os.path.join(tmp, e["id"] + ".%(ext)s"), "socket_timeout": 60}
            try:
                from yt_dlp.utils import download_range_func
                o["download_ranges"] = download_range_func(None, [(0, 40)])
                from studio import ytrange                         # ffmpeg asks in 10 MB pieces (YouTube paces one open request)
                ytrange.section_opts(o)
                _yt_park(gate)
                with yt_lock(), yt_dlp.YoutubeDL(netproxy.apply(o)) as y:
                    if gate:
                        gate.prepare()
                    y.extract_info(f"https://www.youtube.com/watch?v={e['id']}")
            except Exception as ex:
                print(f"[sound] skip {e['id']}: {str(ex)[:60]}"); continue
            f = next(iter(glob.glob(os.path.join(tmp, e["id"] + ".*"))), None)
            if not f:
                continue
            r = _save_web(name, e.get("title") or what, f"https://www.youtube.com/watch?v={e['id']}", "YouTube",
                          "check the upload (prefer royalty-free / no-copyright uploads); credit the URL if asked", f, gate=gate)
            if r:
                got.append(r)
    print(f"[sound] {what}: {len(got)} sound(s) -> library/sfx_web: {', '.join(got) or 'none found'}")
    return got


def _openverse(what, words, n, tmp, have, gate=None):
    """Openverse audio search: CC0 / CC BY only, short sound effects whose title names every specific word -> library/sfx_web"""
    import urllib.parse, urllib.request
    need = [w for w in words if w not in GENERIC] or words
    q = urllib.parse.urlencode({"q": " ".join(need) or what, "license": "cc0,by", "page_size": 20})
    try:
        d = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://api.openverse.org/v1/audio/?{q}",
                                                                     headers={"User-Agent": "RONA-Reaper/1.0"}), timeout=30).read())
    except Exception as e:
        print(f"[sound] Openverse: {str(e)[:80]}"); return []
    hit = lambda t: sum(w[:5] in (t or "").lower() for w in need)
    k_min = len(need) if len(need) <= 2 else -(-2 * len(need) // 3)
    res = [r for r in d.get("results") or [] if r.get("url") and hit(r.get("title")) >= k_min
           and (r.get("license") or "") in ("cc0", "by") and 0 < (r.get("duration") or 0) <= 30000]
    res.sort(key=lambda r: (-hit(r.get("title")), (r.get("duration") or 0)))
    got = []
    for r in res:
        if len(got) >= n:
            break
        name = f"web-ov-{re.sub(r'[^a-z0-9]+', '-', (r.get('title') or what).lower()).strip('-')[:40]}.wav"
        if name in have or name in got:
            continue
        if name in _web_index():
            got.append(name); continue
        rc = _recheck(name, gate)                                  # EARS: set aside by an earlier fetch -> heard again
        if rc == "kept":
            got.append(name); continue
        if rc == "aside":
            continue
        raw = os.path.join(tmp, "ov." + (r.get("filetype") or "mp3"))
        if gate:
            gate.prepare()
        try:
            open(raw, "wb").write(urllib.request.urlopen(urllib.request.Request(r["url"], headers={"User-Agent": "RONA-Reaper/1.0"}), timeout=60).read())
        except Exception:
            continue
        lic = f"CC {'0' if r['license'] == 'cc0' else 'BY'} {r.get('license_version') or ''}".strip()
        x = _save_web(name, r.get("title") or what, r.get("foreign_landing_url") or r["url"], f"Openverse ({r.get('source') or '?'})", lic, raw,
                      credit=r.get("attribution") if r["license"] == "by" else None, gate=gate)
        if x:
            got.append(x)
    return got


# ------------------------------------------------------------------ music: Kevin MacLeod beds (incompetech.com, CC BY 4.0)
def _web_music():
    return _j(os.path.join(MUSIC, "INDEX.json"), {}) or {}


def music(mood, n=3, avoid=None):
    """pieces whose feel / description / title / instruments match the mood words -> library/music_web/<file>.mp3 (this PC only).
    CC BY 4.0: free in monetised videos WITH the credit line (sound/CREDITS.txt after apply) in the description. avoid: feels a piece
    must not have (the automatic pick for a death / disaster: never grooving / bouncy / upbeat / bright)"""
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import urllib.parse, urllib.request
    os.makedirs(MUSIC, exist_ok=True)
    cache = os.path.join(MUSIC, "pieces.json")
    if not os.path.exists(cache) or os.path.getsize(cache) < 1000:
        open(cache, "wb").write(urllib.request.urlopen(urllib.request.Request(MACLEOD + "pieces.json", headers={"User-Agent": "Mozilla/5.0"}),
                                                       timeout=60).read())
    pieces = json.load(open(cache, encoding="utf-8"))
    words = [w for w in re.findall(r"[a-z]+", mood.lower()) if len(w) > 2]

    def score(p):
        feel, desc = (p.get("feel") or "").lower(), (p.get("description") or "").lower()
        hay = " ".join([feel, desc, (p.get("title") or "").lower(), (p.get("instruments") or "").lower()])
        sc = sum(2 * (w[:5] in feel) + (w[:5] in hay) for w in words)
        m = re.match(r"(\d+):(\d+):(\d+)", p.get("length") or "")
        ln = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) if m else 0
        vocal = re.search(r"vocal|voice|choir|sing|featuring|lyrics", hay)       # "featuring ..." = a guest band / singer
        loud = re.search(r"\bmetal\b|\brock\b|guitar solo", hay) and not re.search(r"metal|rock|guitar", mood.lower())
        return sc - (5 if vocal else 0) - (3 if loud else 0) - (2 if ln and ln < 45 else 0) - (1 if ln > 420 else 0)
    best = [p for p in sorted(pieces, key=lambda p: -score(p)) if score(p) > 0 and not _avoided(p, avoid)][:n]
    idx, got = _web_music(), []
    for p in best:
        f = p["filename"]
        if f not in idx:
            try:
                data = urllib.request.urlopen(urllib.request.Request(MACLEOD + "mp3-royaltyfree/" + urllib.parse.quote(f),
                                                                     headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
            except Exception as ex:
                print(f"[music] skip {f}: {str(ex)[:60]}"); continue
            open(os.path.join(MUSIC, f), "wb").write(data)
            idx[f] = {"title": p["title"], "feel": p.get("feel"), "length": p.get("length"), "bpm": p.get("bpm"),
                      "credit": f'"{p["title"]}" Kevin MacLeod (incompetech.com) Licensed under Creative Commons: By Attribution 4.0 License '
                                'http://creativecommons.org/licenses/by/4.0/'}
            json.dump(idx, open(os.path.join(MUSIC, "INDEX.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        got.append(f)
        print(f"[music] {f}  ({p.get('length')}, {p.get('bpm')} bpm) - {p.get('feel')} - {(p.get('description') or '')[:70]}")
    print(f"[music] {mood}: {len(got)} piece(s) in library/music_web" + ("" if got else " - try other mood words"))
    return got


def peaks(files=None):
    """measure (and cache) where every library sound peaks"""
    fs = files or sorted(glob.glob(os.path.join(SFX, "*.wav")) + glob.glob(os.path.join(WEB, "*.wav")))
    for f in fs:
        p = f if os.path.exists(f) else sfx_path(f)
        if p:
            i = peak_info(p)
            if files:
                print(f"  {os.path.basename(p)}: peak {i['peak']} s, onset {i['onset']} s, {i['dur']} s")
    _save_peaks()
    print(f"[sound] peaks cached for {len(fs)} files")


AUDIO_LIBS = {"soundfile": "soundfile", "librosa": "librosa", "scipy": "scipy"}   # module -> pip name: the mix reads / filters with them


def _need_audio_libs():
    """stop BEFORE any work when the mix's audio libraries are missing (not in requirements.txt before 2026-10-30: a member
    without the voice-cloning setup got a traceback halfway through apply) - one line with the exact install command"""
    import importlib.util
    miss = [pip for mod, pip in AUDIO_LIBS.items() if importlib.util.find_spec(mod) is None]
    if miss:
        sys.exit(f"[sound] missing Python packages: {', '.join(miss)} - install them with: \"{sys.executable}\" -m pip install {' '.join(miss)}")


def _ledger(slug, do, t0):
    """the sound step in projects/<slug>/effort.json (studio/effort.py: what each effort costs, measured): brief = how many designers
    start (0 on a Without request), merge / gaps / apply = when they end - best-effort, never stops a step; a podcast clip (slug:clip)
    has none"""
    try:
        if ":" in str(slug):
            return
        from studio import effort as EF
        new = lambda *f: os.path.exists(SD(slug, *f)) and os.path.getmtime(SD(slug, *f)) >= t0 - 1
        if do == "brief":
            rj = _j(SD(slug, "ranges.json")) if new("ranges.json") else None
            n = len((rj or {}).get("ranges") or []) if isinstance(rj, dict) else 0
            EF.ledger(slug, "sound", P(slug), do="brief", agents=n if n > 1 else 1 if new("brief.md") else 0)
        elif do == "gaps":
            EF.ledger(slug, "gaps", P(slug), do="gaps", agents=1 if new("gaps.md") else 0)
        else:
            EF.ledger(slug, "gaps" if do == "apply" else "sound", P(slug), do=do)
    except Exception:                                              # noqa: BLE001
        pass


def _tt_span(slug):
    """(video-time item 13) the sound step's start / end in the video's time table (studio/timetable.py) - a podcast clip
    (slug:clip) has none; never what stops a step"""
    try:
        if ":" in str(slug):
            return contextlib.nullcontext()
        from studio import timetable as TT
        return TT.span(slug, "sound", pdir=P(slug))
    except Exception:                                              # noqa: BLE001
        return contextlib.nullcontext()


def main(a):
    """the command line (see the module docstring)"""
    from studio import progress
    progress.live_output()                                         # agents run it through a pipe: an emoji in a sound's title never crashes it
    t0 = time.time()
    if len(a) < 1 or a[0] not in ("brief", "check", "apply", "fetch", "music", "gaps", "auto", "measure", "peaks", "migrate", "estimate", "listen",
                                  "ears", "merge") or (len(a) < 2 and a[0] not in ("peaks", "estimate")):
        sys.exit(__doc__)
    flag = lambda k: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None    # --ranges 3 / --part r2 / --family cc0 / --music x
    vals = {a[i + 1] for i, x in enumerate(a[:-1]) if x in ("--ranges", "--part", "--family", "--music")}
    pos = lambda: [x for x in a[2:] if not x.startswith("--") and x not in vals]          # the positional arguments (a video, an out file)
    if a[0] == "apply" or (a[0] == "auto" and "--no-apply" not in a):   # auto applies at the end: fail before its agent work
        _need_audio_libs()
    choice = False if "--no-sfx" in a else True if "--sfx" in a else None    # None = the member's choice (options.sfx)
    if a[0] == "estimate":                                         # estimate <kind> [seconds[,seconds...]] [count] [--single]
        p_ = [x for x in a[1:] if not x.startswith("--")]
        e = estimate(p_[0] if p_ else "long", p_[1] if len(p_) > 1 else None, p_[2] if len(p_) > 2 else 1, single="--single" in a)
        print(e["text"]); print("Without: " + e["without"]); return
    if a[0] == "ears":                                             # ears setup|status|match|prune (studio/ears.py)
        from studio import ears as _ears
        _ears.main(a[1:]); return
    if a[0] == "listen":                                           # listen <slug> [video_sd.mp4]
        v = [x for x in a[2:] if not x.startswith("--")]
        listen(a[1], v[0] if v else None); return
    if a[0] == "music":                                            # music "<mood words>" [n]
        music(a[1], int(a[2]) if len(a) > 2 and a[2].isdigit() else 3); return
    if a[0] == "fetch":                                            # fetch "<what>" ["<what 2>" ...] [n] [--no-youtube]
        rest = [x for x in a[2:] if not x.startswith("--")]              # the 1st argument is always a sound ("808" too);
        ws = [a[1]] + [x for x in rest if not x.isdigit()]                # each further quoted argument is one more sound
        n_ = next((int(x) for x in rest if x.isdigit()), 2)
        fetch(ws[0] if len(ws) == 1 else ws, n_, youtube="--no-youtube" not in a)
    elif a[0] == "peaks":
        peaks(a[1:] or None)
    elif a[0] == "brief":                                          # brief <slug> [video] [--sfx] [--ranges N] [--family F] [--music FILE]
        v = pos()
        n = flag("--ranges")
        if n is not None and not n.isdigit():
            sys.exit("brief <slug> [video] --ranges <how many designers, 1-6>")
        with _tt_span(a[1]):                                       # (the time table: the sound step starts with its brief)
            brief(a[1], v[0] if v else None, sfx=choice, ranges=int(n) if n else None, family_=flag("--family"), music_=flag("--music"))
        _ledger(a[1], "brief", t0)
    elif a[0] == "merge":
        if merge(a[1]) is None:
            sys.exit(1)
        _ledger(a[1], "merge", t0)
    elif a[0] == "auto":                                           # auto <slug> [video] [--no-apply] [--no-sfx | --sfx]
        v = [x for x in a[2:] if not x.startswith("--")]
        with _tt_span(a[1]):                                       # (the time table: Autopilot's sound pass / the final mix)
            auto(a[1], v[0] if v else None, apply_="--no-apply" not in a, no_sfx=None if choice is None else not choice)
    elif a[0] == "check":                                          # check <slug> [--part r<k>]
        check(a[1], part=flag("--part"))
    elif a[0] == "gaps":                                           # gaps <slug> [--sfx]
        gaps(a[1], sfx=choice)
        _ledger(a[1], "gaps", t0)
    elif a[0] == "migrate":
        migrate(a[1])
    elif a[0] == "measure":
        measure(a[1], a[2] if len(a) > 2 else None)
    else:
        v = pos()
        if not v:
            sys.exit("apply <slug> <video.mp4> [out.mp4] [--stems] [--ears] [--no-sfx] [--force]")
        with _tt_span(a[1]):                                       # (the time table: the mix - the sound step's end)
            apply(a[1], v[0], v[1] if len(v) > 1 else None, stems="--stems" in a, force="--force" in a,
                  no_sfx=None if choice is None else not choice, ears="--ears" in a)
        _ledger(a[1], "apply", t0)


if __name__ == "__main__":
    main(sys.argv[1:])
