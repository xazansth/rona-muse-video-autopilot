# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Feature flags for updates that are built but not released yet.

V35 (stickman, V3.5): the stickman engine (studio/stickman) is finished for 9:16 shorts and 16:9 long-form, but members do not see it
until the release: no Shorts Studio card, no Style catalog "Stickman" styles, Script Reaper refuses format=stickman. Turn it on for
tests on this PC only with the environment variable RONA_V35=1 (set it before starting the studio: `$env:RONA_V35 = "1"` in PowerShell,
`export RONA_V35=1` on a Mac), or flip V35_DEFAULT below at release time.

DOC3D (3D Doc Studio, BETA 2026-10-25): the page's "3D Doc Studio" tab (3D documentaries in a built-in or reaped look + "Clone a 3D
channel's style"). On by default with a BETA badge; RONA_DOC3D=0 hides the tab and makes /api/doc3d* refuse (old requests still load).

ASSISTANT (the "AI assistant" tab, BETA, built 2026-11-20 - ON for every member since the owner's release, 2026-11-25): one place for
everything the member's Claude does for the channel (Your channel: the numbers summed up, what Claude proposes, the lessons of every
upload, the extra YouTube Studio tables; Autopilot; Posting: the switch, the upload queue, each ready video's thumbnail - ChatGPT first -
and its Post on YouTube box). It has no tab button: the AI assistant card of the Reaper Intelligence tab opens it (/assistant#<step>).
RONA_ASSISTANT=0 turns it off on one PC: /assistant and /api/assistant* answer 404, no lesson is written, Claude's own pick (autopilot
idea) is refused, no AI assistant card on Reaper Intelligence, and the Thumbnail area puts Arena first again. RONA_ASSISTANT=1 forces
it on (`$env:RONA_ASSISTANT = "1"` in PowerShell before starting the studio).

LINK ("Link your channel", BETA, built 2026-11-20 - ON for every member since the owner's release, 2026-11-25): the first card on HOME.
RONA_LINK=0 turns it off on one PC (no card: GET /api/link answers 404, so app/static/linkchannel.js keeps it hidden; every /api/link*
route answers 404; `python -m studio.aplink` says it is not on); with LINK_DEFAULT False the AI assistant (assistant()) brings it too.

TASTE (Reaper Intelligence Phase 1, "Say it once", BETA since 2026-11-23): the member's lasting edit preferences in their own words
(studio/taste.py, library/taste/taste.json) go into every later long video's plan prompts (Gemini, the planner and graphics agents)
and its sound brief; `app.status show` prints them, `done` says what was applied. On by default, the 3D Doc Studio pattern;
RONA_TASTE=0 turns it off on one PC (no taste file read or written; the taste adds nothing to any prompt - 1a's rules block for
Gemini and 1b's rate line are fixes and stay); TASTE_DEFAULT = False turns it off for everyone.

REAPER_STYLE ("Rona Studio builds the style from your niche", Reaper Intelligence phase 2, BETA - built 2026-11-23 dark, like LINK): the
niche study (studio/nichestudy.py: how 3 of the niche's best videos are edited, measured once per niche) and the composer that builds
the style from it + the member's script. While off a member sees and gets nothing of it: no NICHE STUDY line in `app.status show`,
`python -m studio.nichestudy run` refuses, nothing is downloaded or written. RONA_REAPER_STYLE=1 turns it on for tests on this PC;
unlike LINK its release needs no owner step - the main PC's release commit flips REAPER_STYLE_DEFAULT once the composer's samples are
checked (a verified build of the feature the owner asked for); after that RONA_REAPER_STYLE=0 turns it off on one PC.

REVERSE (the niche blueprint, "reverse-engineer my niche" - Builder 3, built 2026-11-22, its real runs 11-23): ON for every member
since 2026-11-27 (the owner: "push everything that is done and switch it on"). RONA_REVERSE=0 turns it off on one PC
(`python -m studio.nichereverse ...` then says it is not on, and every /api/niche/blueprint route answers 404).

IMGENGINE (the image engine, release 1, built 2026-12-06 - ON for every member since its release the same day): generation 4 of the photo-treatment chooser
(studio/photofx.py). More of a video's photos get one of the eleven treatments, under variety rules instead of the neighbour
refusal, with a reason kept for every photo left plain; and every treatment wears the member's own colours, grounds and type
instead of the house values. Read in studio/photofx.py only (photofx.engine()); the drawer draws what a pick's keys ask for.
A video the earlier generation picked (its plan record says "gen": 3) keeps its treatments and their look, and a video it
began - a part of it built (a render, a Fast export or the page's build made its part folders) or picked on the assembly line,
its record saying no "gen" - is picked by generation 3 on every later build, in the studio's own look: one generation a video
(REPAIR 2). The way in for one video: its record's "gen" set to 4, then a full render. RONA_IMGENGINE=0 turns it off on one PC (`$env:RONA_IMGENGINE = "0"` in PowerShell before
starting the studio): generation 3 again. A video BUILT while it is off is picked by generation 3 and then stays generation 3
when the switch comes back - a rollback is sticky per video. IMGENGINE_DEFAULT = False turns it off for everyone.

DRAIN (the grey drain, the image engine's device D1, built 2026-12-07 - ON for every member as shipped): on a few plain full-frame
colour photos the picture loses its colour while the narrator says the line where the story turns bad, and stays grey to the cut.
studio/meaning.py finds those lines once after the plan (projects/<slug>/meaning.json), studio/drain.py picks the photos (a shot
key "drain"), the page builder draws them. Read in studio/drain.py and studio/meaning.py only (drain()). RONA_DRAIN=0 turns it off
on one PC (`$env:RONA_DRAIN = "0"` in PowerShell before starting the studio): `python -m studio.meaning run` writes nothing, no
shot gets a "drain" key and the page draws none - the plan, the pages and every export are as before. With no meaning.json, or
none of its lines on a photo that can take it, the same. DRAIN_DEFAULT = False turns it off for everyone.

FOOTDESIGN (the image engine, build-order step 2a, built 2026-12-06 - ON for every member since image engine release 2, 2026-12-08,
the owner's yes of 2026-12-07): design on the footage (studio/footdesign.py and its drawer studio/footdesign_draw.py). A style video's planned
name / number / tag / list overlays on its footage clips are drawn again in the member's own style profile (the style's filed
"footage_text", else its own look, else a neutral - never a house look), landing on the spoken word, beside the person and off every
face on the page's own clip, at about one labelled footage shot in five after the hook (never more than one in three) - the ones over
that budget play as planned (left out only where the style files its own footage_text rate). The member's own rules come first:
rules that forbid graphics or text on clips = nothing drawn in their video; rules that limit graphics = only the planner's overlays
redrawn, nothing added (no bed, no crossing) and nothing left out (footdesign.member_rules). Read where it acts, before the module is imported (plan_gemini.finish, slice, render_parts --only,
hf_build, Fast export's estimate; Premiere reads the pages' notes). RONA_FOOTDESIGN=0 / false / no / off turns it off on one PC
(the line RONA_FOOTDESIGN=0 in the studio's env file, then a studio restart - studio_env reads that file first, then the
environment); any other value it cannot read as on (a typo) is off too -
the path members had before is the safe side; off, nothing is picked, drawn or written - the plan, the pages and the exports are as
before, byte for byte, and FOOTBED and FOOTCROSS (they act only with it on) are off with it. One generation a video: a style plan
made while it is off has no record and stays as planned; a video a part of which was built before it stays as planned (its
record's "gen" set to 1, then a full render, brings it in). FOOTDESIGN_DEFAULT = False turns it off for everyone.

FOOTBED (the image engine, build-order step 2b, built 2026-12-07 - ON for every member since image engine release 2, 2026-12-08,
the owner's yes of 2026-12-07): the footage bed (studio/footbed.py, part of design on the footage). Under a proof card FOOTDESIGN draws on a
footage clip - a number the narrator says, a list whose rows land on their words, a short claim the narrator reads word for word -
the playing clip is pushed back: a flat colour veil, or, where the style's footage_text files a blur, the clip's own blurred copy
baked by ONE FFmpeg pass at build (still one video a shot; its seconds in the page note); while the card's sentence runs on, the
card stays fixed over up to 3 more clean clips cutting underneath. One bed every 45 s at most, never an extra labelled shot, never
over a close face, never in a video whose member's rules forbid or limit graphics. It acts only with FOOTDESIGN on (FOOTDESIGN off = no bed, whatever RONA_FOOTBED says). RONA_FOOTBED=0 / false / no
/ off turns it off on one PC (the line RONA_FOOTBED=0 in the studio's env file, then a studio restart - studio_env reads that file first, then the
environment; any other value it cannot read as
on is off too); off, studio/footbed.py is never imported and the plan, the pages and the exports are FOOTDESIGN's, byte for byte
(one write: a record the bed stamped "gen": 2 is set back to 1 at its next slice and stays 1 - one generation a video). The way in
for one video: its record's "gen" set to 2, then a full render. FOOTBED_DEFAULT = False turns it off for everyone.

FOOTCROSS (the image engine, build-order step 2c, built 2026-12-07 - ON for every member since image engine release 2, 2026-12-08,
the owner's yes of 2026-12-07): what crosses the cut (studio/footcross.py, part of design on the footage). A number or a label FOOTDESIGN draws on
a footage clip - or a number the narrator says too near its cut for a card of its own - keeps its place over up to 3 more clean clips
or plain photos while its sentence runs (5-9 s, one at a time, about 6 per 10 minutes over the whole video; never in a video whose
member's rules forbid or limit graphics); a value of the same
measure said on one of those shots changes in place on its word (its digits roll, it counts or it swaps - the style's own number tempo; a year rolls only
its changing digits); where the style's footage_text files a step band, a process told across several clips gets one band along
the bottom whose steps light on their words. Word-timed, in the member's own style (the neutral where it is silent), on the page's
top track (never a second video), carried across a render part's join in its built state. It acts only with FOOTDESIGN on
(FOOTDESIGN off = no crossing, whatever RONA_FOOTCROSS says; with FOOTBED on too, beds come first). RONA_FOOTCROSS=0 / false / no /
off turns it off on one PC (the line RONA_FOOTCROSS=0 in the studio's env file, then a studio restart - studio_env reads that file first, then the
environment; any other value it cannot read as
on is off too); off, studio/footcross.py is never imported and the plan, the pages and the exports are FOOTDESIGN's (and FOOTBED's),
byte for byte (one write: a record the crossing stamped "gen" 3 or 4 is set back to 1 or 2 at its next slice and stays there - one
generation a video). The way in for one video: its record's "gen" set to 3 (4 with the bed), then a full render. FOOTCROSS_DEFAULT =
False turns it off for everyone.

CAMERA (the camera - image engine release 2, built 2026-12-06 - ON for every member since the release, 2026-12-08, the owner's yes of
2026-12-07):
on a plan whose style FILES a camera (the style's "camera" key in studio/stylekeys.py; studio/stillmotion.py camera_on / assign),
a plain photo holds unless the picture and the spoken word call for a move that style makes, a long still gets a second framing on
a word, footage plays as filmed unless the style files a footage camera (the motion grammar's neutral where the filed key is
silent). A style that files no camera key keeps today's camera exactly - the still-move picker and the clips' push (fix round of
2026-12-08: nothing writes the key yet; the reap's own camera read is release 3). Among the plans that file one: only cuts-only plans whose stills are the picker's, never a GTA style. One camera a
video: a video a page of which was built before the camera (its page has no <html data-camera="v1">) keeps the old camera on every
later build. RONA_CAMERA=0 / false / no / off turns it off on one PC (the line RONA_CAMERA=0 in the studio's env file, then a studio
restart - studio_env reads that file first, then the environment; any other value it cannot read as on is off too): every page and export byte for byte as before the release (a page built
with the camera keeps it in its exports). A still whose grey drain asks for it (DRAIN on) gets the study's calm push in place of its
move (stillmotion.calm: 1.00 -> 1.03 over 4.0 s, centred; the page's <html data-calm>). CAMERA_DEFAULT = False turns it off for everyone.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os

V35_DEFAULT = True                      # released 2026-10-23: every member sees Stickman Studio (RONA_V35=0 hides it)


def v35():
    """stickman (V3.5) visible: RONA_V35=1 / true / on in the environment, or V35_DEFAULT"""
    v = os.environ.get("RONA_V35")
    if v is None:
        return V35_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


DOC3D_DEFAULT = True                    # BETA since 2026-10-25: every member sees 3D Doc Studio (RONA_DOC3D=0 hides it)


def doc3d():
    """3D Doc Studio (BETA) visible: RONA_DOC3D=1 / true / on in the environment, or DOC3D_DEFAULT"""
    v = os.environ.get("RONA_DOC3D")
    if v is None:
        return DOC3D_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


TASTE_DEFAULT = True                    # BETA since 2026-11-23: every member's taste is remembered (RONA_TASTE=0 turns it off)


def taste():
    """the member's remembered edit taste (BETA, studio/taste.py) on: RONA_TASTE=1 / true / on in the environment, or TASTE_DEFAULT"""
    v = os.environ.get("RONA_TASTE")
    if v is None:
        return TASTE_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


SCENEMEM_DEFAULT = True                 # (RI3 M1, the owner's decision 1: on for everyone, with an off switch) the local scene memory


def scenemem():
    """the local scene memory (RI3 M1, studio/scenemem.py) on: RONA_SCENEMEM=1 / true / on in the environment (0 / false / off: off),
    else SCENEMEM_DEFAULT - the member's own switch is `python -m studio.scenemem off` (scenemem.on() reads both)"""
    v = os.environ.get("RONA_SCENEMEM")
    if v is None:
        return SCENEMEM_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


ASSISTANT_DEFAULT = True                # released 2026-11-25 (the owner): every member has the AI assistant, opened from Reaper Intelligence; RONA_ASSISTANT=0 turns it off on one PC


def assistant():
    """the AI assistant tab visible (+ its routes and the lessons): RONA_ASSISTANT=1 / true / on in the environment, or ASSISTANT_DEFAULT"""
    v = os.environ.get("RONA_ASSISTANT")
    if v is None:
        return ASSISTANT_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


SWAP_DEFAULT = True                     # Autopilot's title / thumbnail swap test (BETA): released 2026-11-27 (the owner: "push everything
#                                         that is done and switch it on") - still the member's own setting, OFF until they turn it on, and
#                                         even on Claude asks for each video before a published one changes (the release review C14);
#                                         RONA_SWAP=0 turns it off on one PC


def swap():
    """the swap test may run (the member's own setting decides then): RONA_SWAP=1 / true / on in the environment, else SWAP_DEFAULT"""
    v = os.environ.get("RONA_SWAP")
    if v is not None:
        return v.strip().lower() in ("1", "true", "on", "yes")
    return SWAP_DEFAULT


LINK_DEFAULT = True                     # released 2026-11-25 (the owner: SWITCH EVERYTHING ON): every member sees HOME's Link your channel card; RONA_LINK=0 turns it off on one PC


def link():
    """Link your channel (BETA, ON for every member since 2026-11-25) on: RONA_LINK=1 / true / on in the environment = on, any other
    value = off on this PC (RONA_LINK=0); not set = LINK_DEFAULT or the AI assistant (it shows the card's line)"""
    v = os.environ.get("RONA_LINK")
    if v is not None:
        return v.strip().lower() in ("1", "true", "on", "yes")
    return LINK_DEFAULT or assistant()


REAPER_STYLE_DEFAULT = True             # the niche study + composer (BETA): ON for every member since 2026-11-24 (owner: "turn it on"); RONA_REAPER_STYLE=0 turns it off on one PC


def reaper_style():
    """Rona Studio builds the style from the niche (niche study + composer, BETA) on: RONA_REAPER_STYLE=1 / true / on in the environment,
    else REAPER_STYLE_DEFAULT (RONA_REAPER_STYLE=0 turns it off on one PC once it is released)"""
    v = os.environ.get("RONA_REAPER_STYLE")
    if v is None:
        return REAPER_STYLE_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


REVERSE_DEFAULT = True                  # the niche blueprint ("reverse-engineer my niche", BETA): ON since 2026-11-27; RONA_REVERSE=0 turns it off on one PC


def reverse():
    """the niche blueprint on: RONA_REVERSE=1 / true / on in the environment, or REVERSE_DEFAULT"""
    v = os.environ.get("RONA_REVERSE")
    if v is None:
        return REVERSE_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


PHOTOFX_DEFAULT = True                  # photo treatments (2026-12-03): ON for every member; RONA_PHOTOFX=0 turns them off on one PC


def photofx():
    """photo treatments (studio/photofx.py: some of a video's photos get a treatment - a card (framed on a grid, a print, a two-up,
    a name tag, a stack, a circle) or one small piece of type on the full-frame photo (a corner chip, a short title, a name bar, a
    spotlight, a big number) - the rest stay plain) on: RONA_PHOTOFX=1 / true / on in the environment, or PHOTOFX_DEFAULT
    (RONA_PHOTOFX=0 turns them off on one PC: no pick is made and none is drawn - the plan, the pages and the exports are as before)"""
    v = os.environ.get("RONA_PHOTOFX")
    if v is None:
        return PHOTOFX_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


IMGENGINE_DEFAULT = True                # released 2026-12-06 (the image engine, release 1): generation 4 of the photo-treatment chooser + the member's own skin for every member (RONA_IMGENGINE=0 turns it off on one PC; a video picked by generation 3 stays as it is)


def imgengine():
    """the image engine (release 1: studio/photofx.py generation 4 - far more photos get one of the eleven treatments, every
    treatment in the member's own style) on: RONA_IMGENGINE=1 / true / on / yes in the environment, else IMGENGINE_DEFAULT.
    Read in studio/photofx.py only (photofx.engine()); the drawer draws what a pick's keys ask for"""
    v = os.environ.get("RONA_IMGENGINE")
    if v is None:
        return IMGENGINE_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


DRAIN_DEFAULT = True                    # (2026-12-07, the grey drain) ON for every member, as every finished feature is (RONA_DRAIN=0 turns it off on one PC; no tag file = no drain)


def drain():
    """the grey drain (the image engine's device D1: studio/meaning.py tags the lines that turn bad, studio/drain.py picks the photos
    that lose their colour on them) on: RONA_DRAIN=1 / true / on / yes in the environment, else DRAIN_DEFAULT. Read in
    studio/drain.py and studio/meaning.py only"""
    v = os.environ.get("RONA_DRAIN")
    if v is None:
        return DRAIN_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


_STUDIO_ENV = {}                        # name -> ((env file, its mtime, its size, the environment's value), (value, where)): see studio_env


def studio_env(name):
    """(value, where) of one of image engine release 2's switches (RONA_FOOTDESIGN, RONA_FOOTBED, RONA_FOOTCROSS, RONA_CAMERA), read the
    way RONA_BALANCE and RONA_MIX_DEFAULT are (studio/mix.py _env): through the studio's own env reader, studio.netproxy._where - the
    studio's env file first (its last line wins), then the process environment - so a line RONA_FOOTDESIGN=0 in that file turns its
    part off for every run, the console's slice / hf_build / render_parts and the page's runner alike (fix round 3 of 2026-12-08:
    they were environment-only, and nothing but a Gemini client loads that file). where: ".env" / "environment" / "" (not set; an
    empty value counts as not set - the default applies). These are read per shot and per overlay: one stat a call, the file read
    again only when it changed (or the environment's value did). Any failure of the reader: the environment alone"""
    try:
        from studio import netproxy
        path = netproxy.ENV_FILE
        try:
            st = os.stat(path)
            key = (path, st.st_mtime_ns, st.st_size, os.environ.get(name))
        except OSError:
            key = (path, None, None, os.environ.get(name))
        hit = _STUDIO_ENV.get(name)
        if hit is None or hit[0] != key:
            v, w = netproxy._where(name)
            v = str(v or "").strip()
            hit = _STUDIO_ENV[name] = (key, (v, w if v else ""))
        return hit[1]
    except Exception:                                     # noqa: BLE001 - a settings read never stops a build
        v = str(os.environ.get(name) or "").strip()
        return (v, "environment") if v else ("", "")


def _switch(name):
    """the switch's value through studio_env, None when it is not set (or set to '' - the default applies)"""
    return studio_env(name)[0] or None


FOOTDESIGN_DEFAULT = True              # (image engine 2a) design on the footage: ON since release 2, 2026-12-08 (the owner's yes of 2026-12-07); RONA_FOOTDESIGN=0 turns it off on one PC


def footdesign():
    """design on the footage (studio/footdesign.py: a style video's planned name / number / tag / list overlays on its footage
    clips drawn again in the member's own style profile, on the spoken word, beside the person and off faces, under a budget - the
    rest played as planned (left out only where the style files its own footage_text rate)) on: RONA_FOOTDESIGN=1 / true / on / yes
    in the studio's env file or the environment (studio_env), any other value off (0 / false / no / off - a value it
    cannot read is off too: the path members had before is the safe side), not set: FOOTDESIGN_DEFAULT (True since release 2). Off,
    nothing is picked, drawn or written: the plan, the pages and the exports are as before, byte for byte - and footbed() /
    footcross() act only with it on"""
    v = _switch("RONA_FOOTDESIGN")
    if v is None:
        return FOOTDESIGN_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


FOOTBED_DEFAULT = True                  # (image engine 2b) the footage bed under FOOTDESIGN's proof cards: ON since release 2, 2026-12-08; RONA_FOOTBED=0 turns it off on one PC (it acts only with footdesign() on)


def footbed():
    """the footage bed (studio/footbed.py: a veil or the style's baked blur under FOOTDESIGN's said numbers, word-timed lists and
    read-out claims on footage, the card fixed over up to 3 clean clips cutting underneath) on: RONA_FOOTBED=1 / true / on / yes in
    the studio's env file or the environment (studio_env), any other value off (a value it cannot read too: the safe side), not set: FOOTBED_DEFAULT (True since release
    2). It acts only with footdesign() on (studio/footdesign.py _bed() reads both) - off, nothing is picked, drawn, baked or
    written"""
    v = _switch("RONA_FOOTBED")
    if v is None:
        return FOOTBED_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


FOOTCROSS_DEFAULT = True                # (image engine 2c) what crosses the cut (bridges, a value changing in place, the filed step band): ON since release 2, 2026-12-08; RONA_FOOTCROSS=0 turns it off on one PC (it acts only with footdesign() on)


def footcross():
    """what crosses the cut (studio/footcross.py: FOOTDESIGN's said numbers and labels held across up to 3 cuts, a next value
    rolling / counting / swapping in place on its word, a filed step band lighting each step on its word) on: RONA_FOOTCROSS=1 /
    true / on / yes in the studio's env file or the environment (studio_env), any other value off (a value it cannot read too: the
    safe side), not set: FOOTCROSS_DEFAULT
    (True since release 2). It acts only with footdesign() on (studio/footdesign.py _cross() reads both; footbed() on too: beds
    first) - off, nothing is picked, drawn or written"""
    v = _switch("RONA_FOOTCROSS")
    if v is None:
        return FOOTCROSS_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


MINISUBS_DEFAULT = True                 # (2026-12-08) the minimal subtitles, the owner's new type: ON for every member; RONA_MINISUBS=0 turns them off on one PC


def minisubs():
    """the minimal subtitles (studio/plan_gemini.py caption_default: a new plan's "caption_look": "minimal" - one line that follows
    the sentence, the words as written, white bold type in a quiet dark box, gone in pauses; studio/hf_build.CAP_MINI) on:
    RONA_MINISUBS=1 / true / on / yes in the studio's env file or the environment (studio_env), any other value off (a value it
    cannot read too: the usual subtitles are the safe side), not set: MINISUBS_DEFAULT (True). Off: a new plan keeps the usual bold
    subtitles. The editor tab switches it (studio/switches.py "subtitles": this PC in the gear, one video in More choices); a style
    that brings its own subtitles keeps them either way, and a video planned already keeps its own (switches.set_video changes it)"""
    v = _switch("RONA_MINISUBS")
    if v is None:
        return MINISUBS_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")


CAMERA_DEFAULT = True                   # the camera (image engine release 2): ON since 2026-12-08 (the owner's yes of 2026-12-07); RONA_CAMERA=0 turns it off on one PC


def camera():
    """the camera (studio/stillmotion.py camera_on / assign - image engine release 2): a plain photo holds unless the picture and the
    spoken word call for a move the member's style makes (a product on white: a centred push; a place on a scene-setting line: a slow
    pan; a tall page: a tilt; a quoted document: a step recut onto the line), a plain still over 6 s gets a second framing on a spoken
    word, footage plays as filmed unless the style files a footage camera - sizes and speeds from the style's "camera" key
    (studio/stylekeys.py), the grammar's neutral where the style is silent, never a house move - only on a plan whose style files
    that key (a style without one keeps the picker and the clips' push, stillmotion.camera_on). On: RONA_CAMERA=1 / true / on / yes
    in the studio's env file or the environment (studio_env), any other value off (0 / false / no / off - a value it cannot read
    too: the safe side), not set or empty:
    CAMERA_DEFAULT (True since release 2). Off: the still-move picker and the clips' push + punch-ins members had before - every
    page and export byte for byte as before; a page built with the camera keeps it in its exports: <html data-camera="v1">; a video
    the old camera began keeps it (stillmotion.began_old)"""
    v = _switch("RONA_CAMERA")
    if v is None:
        return CAMERA_DEFAULT
    return v.strip().lower() in ("1", "true", "on", "yes")
