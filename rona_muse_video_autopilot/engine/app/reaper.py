# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""VIDEO REAPER console tool: Claude turns a member's reference video into their own style (see the video-reaper skill, .claude/skills/video-reaper/SKILL.md).
The page (http://localhost:8765, section "Video Reaper") saves user_styles/<id>/request.json + ref/ with status "waiting".

  python -m app.reaper list                                  requests (waiting first)
  python -m app.reaper show <id>                             name, niche, notes, reference files + the member's RULES (also: python -m app.status rules <id>)
                                                             + a CHANNEL request's picked videos (user_styles/<id>/channel.json)
CHANNEL ANALYZER (V5, 2026-11-15, studio/chananalyze.py - Rona: "the tool first analyses the channel ... once it is done, the second
button unlocks"): the Video Reaper tab is ONE path - Analyze the channel (step 1, on its own on this PC) -> the Channel report on the
page -> Reap this style (step 2: start / set refuse with ANALYZE FIRST until the report exists; show prints it and stops) + Save their
script format. A request without request.json "analysis" (the train cards, gta6.html, from-style, the Niche Finder, doc3dclone,
requests made before V5) keeps the flow below as it is.
  python -m app.reaper analyze <link | @handle | id> [--n 3] [--kind long|short] [--name "..."] [--niche "..."] [--again]
                                                             step 1 in its own process (pick -> own -> fetch, the video sent CUT, never
                                                             downloaded twice -> their scripts -> analyze -> study -> research/
                                                             REPORT.json + REPORT.md, then their script format + their sound); --here
                                                             runs it in this console; --only format writes the format again (after a
                                                             failure); an analysed id prints its report (--again re-picks)
  python -m app.reaper report <id> [--wait]                  where step 1 is (step k/n, minutes left), why it stopped, or the report's
                                                             CHAT lines + the page link; --wait follows it up to ~8 min (exit 0
                                                             analysed / 1 stopped / 3 still running)
  python -m app.reaper save-format <id>                      their script format into the member's Script Reaper formats (held until then)
The page's slider "How many videos to learn from" (1-30): 1 = the uploaded video only (a normal request, everything below as always);
2-30 = a CHANNEL request (request.json "channel" {"url", "n", "kind"}): python -m studio.reapchannel pick <id> -> fetch <id> -> analyze <id>
(the channel's top N outliers, less of each video as N grows; each prints its time estimate), then read research/CHANNEL_STYLE.md +
LOOK at research/dev_*.jpg instead of one reference (the video-reaper skill).
  python -m app.reaper start <id>                            mark it running
  python -m app.reaper set <id> <stage> <pct> [detail]       stage = analyse|breakdown|build|preview  (moves the page's progress bar)
  python -m app.reaper sheets <id> [every_s] [--video <f>]   overview contact sheets of the WHOLE reference (one frame every 2 s by
                                                             default) -> research/sheet_NN.jpg (+ cut rhythm); research/sheets.json
                                                             records it; the member's own video also gets SHOTLIST.md's INVENTORY
                                                             skeleton (--video: another file -> research/sheets_<name>/)
  python -m app.reaper own <id>                              a channel request made from a video: that video (the one the member
                                                             sent) downloaded WHOLE once into ref/ (fetch takes only windows of it)
  python -m app.reaper study <id> [--fps 10] [--force]       EVERY shot of the references (studio.doc3d.study: cut / dissolve / dip,
                                                             length, light, colour, camera speed; sheets of each shot's first / middle /
                                                             last frame) -> research/study/<ref>/ + research/SHOTLIST.md (a row per shot
                                                             for Claude to describe; new references appended, filled rows kept) +
                                                             research/BREAKDOWN.md with the measured numbers (only when missing). A
                                                             channel request: its top 3 videos' first 2 windows; one reference: whole up
                                                             to 8 min, else 3 windows (ref_open / ref_mid / ref_end, in the video's time)
  python -m app.reaper seq <id> name:start:dur[:fps] ...     strips of moments (4 fps; :10 to count a fast pop-in's frames) -> research/seq/<name>.jpg
  python -m app.reaper zoom <id> <t> [<t> ...]               full-size frames -> research/f_<t>.jpg
  python -m app.reaper clips <id> name:start:dur ...        cut demo clips (no text on them!) from the reference -> demo_src/<name>.mp4 (+ .jpg still)
  python -m app.reaper scaffold <id>                         write a working theme.py skeleton to build on (never overwrites)
  python -m app.reaper preview <id> [--no-slots]             run theme.py demo(), turn what it lays out into a plan and build it with
                                                             hf_build like every video (projects/_reapprev_<id>, the STYLE's plan keys:
                                                             its camera, cuts, template timing; each clip shows what demo() laid at that
                                                             moment, never slowed down), render it, encode preview.mp4 + poster.jpg (+
                                                             research/preview.json: where each template is drawn in the reel, the ones it
                                                             left out and why); a demo the renderer cannot follow renders its own page with a
                                                             WARNING. --no-slots: the typeset fallback instead of the member's own slot
                                                             files (the preview to share - an add-on export leaves out one that shows them)
  python -m app.reaper compare <id> [--ours <video>]         research/devices.json -> research/compare_NN.jpg: every device's reference
                                                             frame | ours (the demo reel at its "ours" time) + 6-frame motion strips
  python -m app.reaper borrow <id> --find "<what the device does>" [--n 8]
                                                             the studio's own templates that draw it (catalog styles, style packs - the GTA
                                                             packs' Neon Atlas map, zoom on a detail, gauge, phone, wanted HUD -,
                                                             studio/motion*.py), best first, a frame of each + one sheet of them all
                                                             (research/borrow/find_<what>.jpg) - before a one-off or a template from scratch
  python -m app.reaper borrow <id> <key> --as <id>_<what> [--name "<device>"] [--colors auto|keep|#a,#b,#c,#d] [--fonts auto|keep]
                                                             that template (its key, or its bare name when one style shows it) in THIS style's
                                                             colours + fonts (studio/reapborrow.py through the Animation Builder's runtime
                                                             recolouring): theme.py's BORROWED block, devices.json's
                                                             device ("borrowed": "<key>"; a one-off of that name becomes it) and a frame of it
                                                             (research/borrow/<id>_<what>.png); like every device it needs 2 sightings, its
                                                             compare and its MATCH.md + AUDIT.md lines. borrow <id> --list | --drop <id>_<what>
  python -m app.reaper slots <id>                            the member's OWN files this style shows (theme.py SLOTS + a borrowed map's
                                                             map_img): a game / brand logo, a person's photo, a map + its credit chip
  python -m app.reaper slot <id> <slot> <file> [--name "A|B"] [--credit "MAP: ..."]
                                                             one into user_styles/<id>/slots/ (studio/reapslots.py; never a file of the reap
                                                             or a frame of the studied video, never packed into an add-on); the templates
                                                             that show it use it, else their typeset fallback; --clear [--name ...]
  python -m app.reaper check <id>                            theme.py loads, THEME / TEMPLATES / STYLE / demo present, preview present
                                                             (a borrowed template still on this PC) + what the PRECISION PROTOCOL still lacks
                                                             + WARNING lines, never a refusal (2026-11-16): a template's own numeric `hold`
                                                             (reserved: `life` / `hold_s`), a list that cannot show each line on its word
  python -m app.reaper done <id>                             check + the precision protocol (study, a filled SHOTLIST.md and BREAKDOWN.md,
                                                             devices.json covering every template with 2 sightings each, a compare newer
                                                             than the last change, MATCH.md with MATCH / CLOSE - why for every device),
                                                             then mark ready (the style appears in the catalog); check's WARNING lines
                                                             too, never a refusal (2026-11-16: the flow show prints ends with done)
COMPLETE + HONEST (2026-11-14, two members' reaps of a GTA 6 channel; check / done refuse, each with what to do): a one-off seen
twice (2 videos, or 2 times in one: SHOTLIST.md rows / the INVENTORY / its own sightings) - a device, a helper or `borrow`; a [name]
in SHOTLIST.md devices.json does not list, a shot that shows a graphic without its [name]; one moment proving two devices, 2
sightings of one moment; the member's own video without its whole-video sheets (sheets.json) + SHOTLIST.md INVENTORY (`own` first
for a channel request's video); a studied video in another look (its BREAKDOWN.md "## Looks" line, CHANNEL_STYLE.md's measured
background), neither swapped (studio.reapchannel swap) nor kept with a why; MATCH.md without research/AUDIT.md (a second look, newer
than the last compare, a line + its compare page per device) or claiming more than it; a '?' of doubt in SHOTLIST.md / BREAKDOWN.md
(words on screen in "double quotes" aside). 2026-11-15 review: a one-off that names a video ('v2: <its graphics>'), lists 3+ graphics
or says no moment it is seen; a compare of a reel that is not a real render of theme.py as it is now (research/preview.json missing,
through the demo's page, from an older preview, a reel older than theme.py, another video than the reel) and a device whose template
the reel does not show at its "ours" (left out, cut short at the next template's shot, or started later). Review 3 (2026-11-15): one
look = ONE line per studied video in BREAKDOWN.md's "## Looks" ("vN: same look" / "vN: other look - <what>" / "vN: kept - <why>"),
never read out of a sentence; a '?' right after a letter, a digit, ) ] ! or the closing quote of "words on screen" is a question,
any other '?' is doubt.
PRECISION PROTOCOL (2026-11-07, catalog + clip styles; `show` prints it): members' clones came out loose because their requests were
loose - every reap now studies every shot, proves each device (2 sightings, its frames, its font / colours / position) and compares
the clone with the reference side by side before `done` lets it into the catalog.
EFFORT (2026-11-12, studio/effort.py - request.json options.effort, the Video Reaper tab's choice): Full = the protocol above, today's;
Faster = the same protocol with its study on the top 2 videos and one compare round (`show` prints the Faster one, its EFFORT block
says which runs - or to ask the member once); a NICHE MATCH reap always runs Full.
  python -m app.reaper error <id> <message>

STICKMAN LOOK requests (request.json "format": "stickman" + "stickman": {"aspect"}; Stickman Studio's "Clone a stickman channel's style",
V3.5): the result is a stickman THEME (user_styles/<id>/theme.json STICKMAN) loaded by the engine with "theme": "<id>". `show` prints the
flow: reapchannel pick / fetch (windows) -> python -m studio.stickclone features / zoom / scaffold / preview / compare -> done.

3D DOCUMENTARY LOOK requests (request.json "format": "doc3d" + "doc3d": {"aspect": "16:9"}; 3D Doc Studio's "Clone a 3D channel's style",
BETA): the result is a 3D Doc Studio look (user_styles/<id>/theme.json DOC3D) loaded by doc.json "theme": "<id>". `show` prints the flow:
reapchannel pick / fetch (windows; or doc3dclone windows --from <a file on this PC>) -> python -m studio.doc3dclone features / zoom /
scaffold / compare / preview -> done.

DRAWN / 3D CHANNEL (2026-11-15: two members reaped a hand-drawn cartoon channel and a vector explainer as catalog styles - a refusal
first, then stock footage in every scene): analyze (a channel request) or study (an upload: a frame sample - never `show`, which never
loads the picture model; a GPU install holding its lock = "not measured yet", nothing saved, never a wait) measure every shot
-> research/drawn.json (studio.reapchannel drawn_stats: drawn | look | footage - the '3d render' picture and studied videos that
disagree only ask for a LOOK; no picture model = "off", the agent's eyes decide); `show` prints its plan before the precision flow
- for a FINISHED style only the command that makes its drawn look when it is measured drawn, nothing else (the 2026-11-15 check of
d1498e0; the command: `drawn <finished id>` below).
  python -m app.reaper drawn <id> [--to stickman|doc3d] [--aspect 16:9|9:16]   this request becomes a Stickman Studio look clone (3D:
                                                             a 3D Doc Studio look, 16:9) with its fetched windows + research kept;
                                                             the catalog build (theme.py, preview, reel, demo clips) waits in
                                                             catalog_build/ (refuses a Head Cast / stickman / 3D / Animation Builder
                                                             request; one measured as filmed needs --to)
  python -m app.reaper drawn <finished id> [--to stickman|doc3d] [--aspect 16:9|9:16]   (2026-11-15, Rona's default 4) a FINISHED
                                                             style stays as it is (ready, in the catalog); its drawn look is a NEW
                                                             "<name> drawn" request made from what it has - its fetched windows
                                                             (refs/), the member's own video, channel.json and the research a look
                                                             reads (the analysis + its frames cache, drawn.json, CHANNEL_STYLE.md,
                                                             dev_*.jpg): hard links where the volume allows, else copies (a file the
                                                             studio rewrites in place: always a copy), never its theme.py, preview or
                                                             catalog build - switched as above, nothing downloaded again. Refused: a
                                                             drawn look of the same channel made / being made (named: one per
                                                             channel), a built-in pack, --to doc3d in 9:16, the UNDO state (done puts
                                                             it back first). No windows on disk (an upload, a one-link style's video
                                                             downloaded whole): its video is the look's reference, copied the same
                                                             way; neither windows nor a video: the pick of a NEW request, said so.
                                                             The 2026-11-15 review of 9dba3d3: ONE copy at a time (a 2nd waits for
                                                             user_styles/.drawn_copy.lock, then the one-look check names the 1st);
                                                             with windows the member's own video comes along only as a hard link
                                                             (the look reads the windows); the copies never leave less than 6 GB
                                                             free (fetch's rule) - refused, nothing made
  python -m app.reaper drawn <id> --undo                     the catalog request it was (request.json + its catalog build as before)
                                                             + the choice recorded (research/drawn.json "kept"); a look COPIED from a
                                                             finished style (not finished itself): the copy discarded - its folder,
                                                             the finished style untouched - then `drawn <finished id> --to ...` again
  python -m app.reaper drawn <id> --keep [--commentary | --filmed]   a catalog style stays (recorded with why: the member's wish /
                                                             a channel commenting ON drawn works / judged filmed by eye - show and a
                                                             video's app.status show stop offering the drawn path; a finished style too)
  python -m app.reaper drawn <id> --look                     a FINISHED style: the member chose its drawn look for their videos
                                                             (research/drawn.json "look": app.status show never asks again, a video in it
                                                             is built in that look). --keep / --look / --undo are refused while
                                                             user_styles.download_ref has a finished style reopened (done puts it back first)

HEAD CAST STYLE requests (request.json "format": "headcast", + "headcast": {"aspect"}; the Head Cast Studio tab's "Train my own style"):
the member's look for TALKING-HEAD edits, a preset dict instead of templates. The same flow with these steps:
  python -m app.reaper hcfeatures <id>                       cuts / shots per min, brightness, saturation, face share of the reference
                                                             (a channel request: of every fetched video) -> nearest built-in preset +
                                                             the differences -> research/HEADCAST_NOTES.md + hcfeatures.json
  sheets / seq / zoom as above (captions kind / size / position, titles, cards, colours, punch-ins)
  python -m app.reaper scaffold <id>                         theme.py with HEADCAST = {"base": <nearest>, "name": <member's name>, ...}
                                                             -> keep only the keys that differ (studio/headcast_styles.py PRESETS schema)
  python -m app.reaper preview <id> [--raw <video>] [--secs 20] [--use-ref]   studio.facecam on a talking-head sample with --style <id>
                                                             (new / ingest / cut / auto / make --workers 2) -> preview.mp4 (15 s) +
                                                             poster.jpg. Sample: --raw, else the member's newest Head Cast upload (their
                                                             own recording), else it stops and asks for one (--use-ref: the reference,
                                                             local + private only). No talking-head sample ships in git. Needs >= 3 GB
                                                             free RAM, >= 8 GB disk. A qc problem after the render keeps the preview.
  python -m app.reaper done <id>                             check (HEADCAST loads, base known, no creator name, preview) -> ready: the
                                                             style shows in Head Cast Studio with a YOUR STYLE badge (never the catalog)
A request made from a LINK (slider at 1) is status "downloading" until the page server has fetched ref/ref.mp4; `start` waits for it.
  python -m app.reaper fetch <id> [--force]                  download a link request's reference again in this console (list / show /
                                                             start say INTERRUPTED when no process runs it; the page server also resumes
                                                             interrupted downloads when it starts)
Head Cast preview sample: --raw <clip>, else the member's newest Head Cast upload; with neither it stops and asks for a clip (--use-ref =
a LOCAL look on a stretch of the reference: request.json "preview_src": "reference", never packed into a shared add-on).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, functools, glob, json, os, re, subprocess, sys, time, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import user_styles as U  # noqa: E402

STAGES = {"analyse": (0, 35), "breakdown": (35, 50), "build": (50, 80), "preview": (80, 100)}


def is_hc(r):
    """a Head Cast Studio style request ("format" headcast; "headcast" survives a reapchannel pick that rewrites "format")"""
    return r.get("format") == "headcast" or bool(r.get("headcast"))


def is_stick(r):
    """a Stickman Studio "Clone a stickman channel's style" request (V3.5): the result is a stickman THEME (theme.json STICKMAN)"""
    return r.get("format") == "stickman" or bool(r.get("stickman"))


STICK_FLOW = """STICKMAN LOOK REQUEST ({aspect}): rebuild the channel's drawn LOOK (stick figures, cartoon, vector) as a new stickman theme (the stickman skill, .claude/skills/stickman/SKILL.md: "Stickman Studio" B).
  1. python -m studio.reapchannel pick {id} [--n 1]  ->  fetch {id}      (windows of the video(s) under the YouTube lock; ONE run at a time;
     reapchannel analyze is NOT needed for a stickman look; a request switched by `python -m app.reaper drawn {id}` has its reference
     already - fetched windows or its upload: go to 2)
  2. python -m studio.stickclone features {id}      -> research/sheet_*.jpg + STICK_NOTES.md (measured colours, horizon, line weight,
     accents, cut rhythm, nearest built-in theme). LOOK at every sheet; zoom frames: python -m studio.stickclone zoom {id} v1_w1 <t>
  3. break it down by eye: background colour / texture, line weight, figure proportions + head shape, face, hands / feet, colour accents,
     text / caption style, set style, camera moves, pacing -> research/BREAKDOWN.md; + the channel's recurring GRAPHICS (place / date
     tags, name plates, chapter cards, big numbers, charts, calendars, maps - research/CHANNEL_STYLE.md + every dev_*.jpg of a switched
     request, else the sheets): one line each in BREAKDOWN.md "## Graphics" = what, where, font, colour, entrance + the engine item that
     draws it (text + "box" / "rot" / "font", counter, graph / bars, whiteboard, a "window" panel + "tag", icons, chapter cards) or
     "not drawn yet: <what>" (no engine item yet: a new option in step 4 when it comes back in every video)
  4. python -m studio.stickclone scaffold {id}      -> theme.json {{"STICKMAN": ...}} from the nearest theme + measured colours; edit it
     (fig: head / lw / ol / hands / hand_k / fstyle eyes pupil|tall|dot|oval + mouth open; scene: bg / palette sky soil sun / caption_style /
     text_stroke / cam_dy; "sets": which sets to use (flat_land, village, void white cards, the painted sets); "accept": the look rules
     + one line per graphic and its item). The figure and the sets BY EYE: the nearest theme is a colour + line-weight guess (campaign =
     a round outlined head + a filled coat body; whatif's vec_* sets + bloom / haze = lamp-lit vector rooms).
     New engine options when the look needs one (studio/stickman/*.js) - keep old scenes unchanged.
  5. a ~45-60 s sample on an ORIGINAL script in the niche (projects/<slug>, "theme": "{id}", every graphic once) -> render --workers 2 ->
     python -m studio.stickclone compare {id} projects/<slug>/out/video.mp4 -> LOOK at out/compare.jpg, fix, max 2 rounds
  6. python -m studio.stickclone preview {id}       -> preview.mp4 + poster.jpg;  python -m app.reaper done {id}
  Never the reference's characters, names, logos, text, maps / photos or audio - the look only; a real person the channel draws (a CEO,
  a politician) = a GENERIC figure in the look, which may carry a name plate saying who it is (a "text" item with "box") - never that
  person's likeness: not their face, not their trademark hair or glasses."""


def is_doc3d(r):
    """a 3D Doc Studio "Clone a 3D channel's style" request (BETA): the result is a 3D documentary LOOK (theme.json DOC3D)"""
    return r.get("format") == "doc3d" or isinstance(r.get("doc3d"), dict)


DOC3D_FLOW = """3D DOCUMENTARY LOOK REQUEST (16:9): rebuild the channel's 3D documentary LOOK as a 3D Doc Studio look (the 3d-documentary skill, .claude/skills/3d-documentary/SKILL.md, part B).
  1. python -m studio.reapchannel pick {id} [--n 1]  ->  fetch {id}      (WINDOWS of the video(s) under the YouTube lock; ONE run at a time;
     reapchannel analyze is NOT needed). A video already on this PC: python -m studio.doc3dclone windows {id} --from <file> (no download);
     an upload in ref/ is measured as it is; a request switched by `python -m app.reaper drawn {id} --to doc3d` has its windows already.
  2. python -m studio.doc3dclone features {id}      -> research/sheet_*.jpg, study_*/ (every shot), dev_*.jpg (2D devices) + DOC3D_NOTES.md
     (brightness / contrast, grade tints, key / fill / practical light colours, haze, vignette, depth of field, camera moves, shot length,
     transitions, palette, 2D devices, the nearest built-in look). LOOK at every sheet; zoom: python -m studio.doc3dclone zoom {id} v1_w1 <t>
  3. by eye -> research/BREAKDOWN.md: set types, people style (faceless? clothes, era), light sources, camera (lens, height, CCTV / over-the-
     shoulder), every 2D device (layout, colours, closest free font in library/fonts), pacing
  4. python -m studio.doc3dclone scaffold {id}      -> theme.json {{"DOC3D": ...}} from the nearest built-in look + the measurement; edit it
     BY EYE (studio/doc3d/looks.py lists every key: look / grade / light / dof, casefile palette + fonts, people, set templates "sets" for
     {{"like": ...}}, camera, pacing, devices, voice, accept). New engine items only in studio/doc3d/extras.js - old docs unchanged.
  5. a 45-60 s sample on an ORIGINAL script in the niche (projects/<slug>, doc.json "theme": "{id}"): voice -> preview -> render --workers 2 ->
     python -m studio.doc3dclone compare {id} projects/<slug>/out/video.mp4 -> LOOK at out/compare.jpg, fix, max 2 rounds
  6. python -m studio.doc3dclone preview {id} --from projects/<slug>/out/video.mp4 [--at <s>]  -> preview.mp4 + poster.jpg;  python -m app.reaper done {id}
  Never the reference's characters, names, logos / watermark, text, footage, maps / photos or audio - the look only."""


# ---------------------------------------------------------------- DRAWN / 3D CHANNEL (2026-11-15, the reaper style-match handoff's 11-15
# member cases: a hand-drawn cartoon business channel and a vector explainer were reaped on the Video Reaper page - their Claude first
# refused "can't copy frame for frame", then the video maker filled every scene with stock footage. Rona: the reaper detects a drawn /
# vector channel from its own analyse and routes the member to the drawn path BY ITSELF, with one plain line why - never a refusal
# first, never silently a stock-footage video). The measure + its calibration: studio/reapchannel.py drawn_stats.
DRAWN_KEYS = ("format", "stickman", "doc3d", "detail")      # what `drawn` changes in request.json - --undo puts each back as it was
DRAWN_TELL = {"stickman": "Their videos are drawn, not filmed, so I'm rebuilding their drawn look in Stickman Studio - real footage "
                          "would never look like it.",
              "doc3d": "Their videos are 3D animation, not filmed, so I'm rebuilding their 3D look in 3D Doc Studio - real footage "
                       "would never look like it."}
NOT_YET = "not drawn yet (no engine item: a new option when it comes back in every video)"
STICK_ITEMS = {   # a catalog device label (studio/reapchannel.py GRAPHIC_P) -> the stickman item that draws it ("" = no graphic)
    "date card": 'a "text" item with "box" (a place / date tag)', "title card": 'a chapter card (beat "chapter") or a "text" item',
    "text on black": 'a "void" beat with "bg": "#000" + a "text" item ("font": "hand") - or a chapter card',
    "quote card": 'a "text" item on a "void" beat', "big number": 'a "text" item ("font": "hand", "in": "write") or a "counter"',
    "chart": '"bars" / "graph"', "timeline": '"line" + "text" items', "checklist": 'a "whiteboard" ("strike") or "check" / "cross" items',
    "crossed-out icons": '"icons" with "cross": true', "infographic": '"icons" + "text" items', "diagram": 'a "whiteboard" + "arrow" items',
    "lower third": 'a "text" item with "box" (a name plate)', "headline over picture": 'a "text" item with "box" over the scene',
    "split screen": 'two "window" panels', "framed inset": 'a "window" panel with its "tag"',
    "portrait card": 'a generic figure in a "window" panel with its "tag" (never a real person\'s likeness)',
    "character card": "", "logo card": "", "end screen": "",
    "map": NOT_YET, "route map": NOT_YET, "globe": NOT_YET, "document": NOT_YET, "newspaper": NOT_YET, "screenshot": NOT_YET,
    "framed photos": NOT_YET, "photo collage": NOT_YET, "3d render": NOT_YET}


def _catalog(r):
    """a catalog / clip-style reap - the only kind the drawn routing reads (never a stickman / 3D / Head Cast look, an Animation
    Builder style)"""
    return not (is_stick(r) or is_doc3d(r) or is_hc(r) or r.get("anim_builder"))


def _finished(r):
    """(2026-11-15 check of d1498e0) a FINISHED style - ready, a built-in pack, or one user_styles.download_ref reopened (its UNDO
    record): `drawn` refuses it, so `show` never prints the in-place switch for it, nor a measure that never comes"""
    return r.get("status") == "ready" or bool(r.get("pack")) or isinstance(r.get("undo"), dict)


def _style_url(r):
    """the link a drawn look of this style's channel is picked from: its channel, else its own link - for a style download_ref
    reopened, the link it had (never the side video downloaded over it: the 2026-11-15 check)"""
    ch = r.get("channel")
    u = r.get("undo") if isinstance(r.get("undo"), dict) else None
    return ((ch.get("url") if isinstance(ch, dict) else ch) or ((u.get("keep") or {}).get("url") if u else r.get("url"))
            or "<its channel link>")


def _drawn_files(r):
    """the request's videos a frame sample reads (an upload, a link's ref/ref.mp4, fetched windows)"""
    return [U.path(r["id"], f) for f in r.get("files") or [] if f.lower().endswith(VID_EXT) and os.path.isfile(U.path(r["id"], f))]


def drawn_now(r, measure=True):
    """what is measured of a catalog request's picture (studio.reapchannel drawn_info: research/drawn.json, an older analysis' own
    cache) - else, with measure, a frame sample of its videos now (drawn_check: the picture model once, ~20-60 s; a GPU install
    holding its lock = not measured yet, nothing saved); never while its reference downloads or its pick / fetch / analyze runs,
    never on a finished style (`done` verified its research), never again after a "no picture model" marker until the model can
    measure (2026-11-15 review: 24 grabs on every show). measure="show" (2026-11-15 check of d1498e0: show loaded PyTorch + SigLIP
    and waited behind a GPU install): never the model - study / analyze measure; only a PC with the picture check switched off
    (RONA_NO_GATE) gets its free "not measured" marker -> dict or None"""
    from studio import reapchannel as RC
    d = RC.drawn_info(r["id"])
    if ((d or {}).get("verdict") or not measure or not _catalog(r) or r.get("status") in ("downloading", "ready")
            or isinstance(r.get("undo"), dict) or ((d or {}).get("off") and not RC.drawn_retry(d))
            or (measure == "show" and not os.environ.get("RONA_NO_GATE"))):
        return d
    lk = RC._j(RC._lock_path(r["id"]))
    fs = _drawn_files(r)
    if not fs or (lk and RC._lock_alive(lk) and lk.get("pid") != os.getpid()):   # (V5: the Channel Analyzer's own hold is no other run)
        return d
    try:
        return RC.drawn_check(r["id"], fs) or d
    except Exception as e:                                # noqa: BLE001 - a measure that fails never stops show / study
        print(f"[drawn] not measured: {str(e)[:160]}")
        return d


def _pc(x):
    return f"{int(round((x or 0) * 100))} %"


def _drawn_aspect(r, want=None):
    """--aspect, else the channel's: a Shorts request / channel = 9:16, else 16:9"""
    c = r.get("channel") if isinstance(r.get("channel"), dict) else {}
    return want or ("9:16" if c.get("kind") == "short" or r.get("format") == "short" else "16:9")


def _drawn_sheets(d):
    return "research/drawn_sheet.jpg" if (d or {}).get("by") == "sample" else "research/v<N>/w<K>_sheet_*.jpg + research/dev_*.jpg"


def _drawn_per(d):
    """'v1 80 %, v2 79 %; ' - each studied video (a sample: each video sampled), when there are several"""
    from studio import reapchannel as RC
    pv = RC.drawn_per(d)
    return pv + "; " if pv else ""


def drawn_block(r, d):
    """(2026-11-15) what `show` prints BEFORE the precision flow of a catalog request: the DRAWN CHANNEL plan (every studied video
    drawn: LOOK at the sheets, then one line to the member), a DRAWN OR FILMED? / 3D-ANIMATED OR FILMED? look (borderline numbers,
    studied videos that disagree, the '3d render' picture - never a switch on the numbers alone), NOT MEASURED (no picture model:
    the eyes decide), the choice once kept (worded by its why), one line while nothing is measured yet (a request in progress only);
    a FINISHED style (ready, a pack, reopened by download_ref): the command that makes its drawn look when measured drawn and never
    kept (`drawn <id>` copies its windows - the pick of a new request only without them, 2026-11-15), else nothing (2026-11-15 check
    of d1498e0); "" for a channel measured as
    filmed (and for any other kind of request). A NICHE MATCH request asks the member first: they chose a catalog style (2026-11-15
    review: the 3D number fired on filmed footage, one animated video of 3 made a 'drawn' channel, a no-model PC heard of a plan that
    never came)"""
    from studio import reapchannel as RC
    from studio import effort as EF
    sid, d = r["id"], dict(d or {})
    v = d["verdict"] = RC.route_verdict(d)                # (a saved verdict follows today's bars: never an old '3d')
    if not _catalog(r) or v == "footage":
        return ""
    if _finished(r):                                      # (2026-11-15 check) a FINISHED style: never the in-place plan `drawn` refuses,
        if v != "drawn" or d.get("kept"):                 # nothing at all unless it is measured drawn and nobody kept it - then its
            return ""                                     # drawn look is a NEW request, made only when the member asks for it
        url = _style_url(r)
        looks = []                                        # (the check of 97a1e8c: a look of the same channel already being made, or the
        with contextlib.suppress(Exception):              # member's --look choice, was never named here - a reap agent following the
            from app import status as ST                  # pick line built a 2nd look; app.status names them the same way)
            looks = ST._drawn_looks(sid, r.get("name") or sid)
        chose = (" The member chose its drawn look (research/drawn.json \"look\"): its videos are built in it." if d.get("look") else "")
        if looks:                                         # (2026-11-16: video=False - no video waits here, nothing is picked)
            its = ST._drawn_look_line(r.get("name") or sid, url, looks, sid, video=False)
            return (f"DRAWN CHANNEL, A FINISHED STYLE - measured: {_pc(d.get('share'))} of the studied picture time is drawn "
                    f"({_drawn_per(d)}filmed channels measure under 15 %). It stays as it is: {its}.{chose}")
        # (2026-11-15, Rona's default 4) the command that makes it: `drawn <id>` copies the windows the style has - or, with none,
        # its own video (the 2026-11-15 review of 9dba3d3); the pick of a NEW request only when neither is on disk
        undo = isinstance(r.get("undo"), dict)            # (2026-11-16: reopened by download_ref it is out of the catalog - never "ready")
        return (f"DRAWN CHANNEL, A FINISHED STYLE - measured: {_pc(d.get('share'))} of the studied picture time is drawn ({_drawn_per(d)}"
                "filmed channels measure under 15 %). " + (f"python -m app.reaper done {sid} puts it back in the catalog first (UNDO "
                "above). " if undo else "") + "It stays as it is" + ("" if undo else " (ready, in the catalog)") + "; its drawn look is "
                f"made only when the member asks for it: {RC.drawn_make(sid, r, url)}. A video in this style asks the member once "
                "(python -m app.status show <video>: its DRAWN STYLE block)." + chose)
    k = d.get("kept") or {}
    if k:
        if not v:
            return ""
        if k.get("why") == "commentary":
            return (f"A CATALOG STYLE - its channel comments ON drawn works it did not draw (recorded: python -m app.reaper drawn {sid} "
                    "--keep --commentary): the catalog flow below; its videos show the works' own clips / panels (CLAUDE.md "
                    "\"Commentary niches\"), never a drawn look.")
        if k.get("why") == "filmed":
            return (f"FILMED, BY EYE (recorded: python -m app.reaper drawn {sid} --keep --filmed): the sheets show filmed footage in most "
                    "shots - the catalog flow below.")
        return (f"DRAWN CHANNEL, A CATALOG STYLE BY THE MEMBER'S CHOICE (python -m app.reaper drawn {sid} --keep / --undo): the "
                "catalog flow below - the drawn scenes are its base layer (never a device), its templates rebuild the text, map and card "
                "devices, and its videos show real footage, not the drawings (the member chose it).")
    filmed = f"python -m app.reaper drawn {sid} --keep --filmed, then the catalog flow below"
    niche = (f"  (a NICHE MATCH request: the member chose the catalog style {r.get('base_style')} for their video "
             f"{r.get('for_request') or '-'} - ASK them ONCE before a drawn / 3D path: \"Your niche's videos are drawn, not filmed - "
             f"shall I make your video as a drawn look, or keep {r.get('base_style')} tuned to your niche over real footage?\"; "
             f"{r.get('base_style')}: python -m app.reaper drawn {sid} --keep)\n") if EF.is_niche(r) else ""
    if not v:
        if d.get("off"):
            return (f"DRAWN OR FILMED? - NOT MEASURED: {d.get('why') or RC.OFF_WHY.get(d['off'], d['off'])}, so nothing measures the "
                    "picture here - your eyes decide, BEFORE the catalog flow (never a refusal). LOOK at the sheets (research/v<N>/w<K>_"
                    f"sheet_*.jpg; an upload: python -m app.reaper sheets {sid} 2 -> research/sheet_*.jpg):\n" + niche
                    + f"  - mostly drawn / cartoon / vector scenes: the drawn path - one plain line to the member (\"{DRAWN_TELL['stickman']}\"), "
                    f"then python -m app.reaper drawn {sid}\n"
                    f"  - mostly 3D-animated scenes: python -m app.reaper drawn {sid} --to doc3d (a 3D Doc Studio look)\n"
                    f"  - mostly filmed footage (a few animated maps or cards): {filmed}.")
        return ("A drawn / cartoon / vector channel is never refused: once its videos are here, study / analyze measure whether they are "
                "drawn and this command prints that plan before the catalog flow.")
    sheets, per = _drawn_sheets(d), _drawn_per(d)
    if v == "drawn":
        if EF.is_niche(r):                                # (2026-11-15 review) the member chose a catalog style for their video: ask
            base, vid = r.get("base_style"), r.get("for_request") or "<their video>"
            tell = (f"ASK the member ONCE (a NICHE MATCH request: they chose the catalog style {base} for their video {vid}): \"Your "
                    f"niche's videos are drawn, not filmed - shall I make your video as a drawn look in Stickman Studio, or keep {base} "
                    f"tuned to your niche over real footage?\" - the drawn look: step 2 (their video is then BUILT in it: python -m "
                    f"app.status show {vid} says how); {base}: python -m app.reaper drawn {sid} --keep")
        else:
            tell = (f"tell the member now, in ONE plain line in their language, then go on without waiting: \"{DRAWN_TELL['stickman']}\" "
                    "(the video-reaper skill, \"A drawn / cartoon / vector channel\")")
        one = (f"  1. LOOK at the sheets first ({sheets}): drawn / cartoon / vector scenes in most shots -> {tell}; filmed footage in most "
               f"shots -> {filmed}.\n")
        return (f"DRAWN CHANNEL - measured: {_pc(d.get('share'))} of the studied picture time is drawn ({per}filmed channels measure "
                "under 15 %).\nIts drawings ARE the style, so it is rebuilt the way it is made: as a DRAWN LOOK in Stickman Studio - the "
                "stickman engine draws every pixel (heads, bodies, outlines, flat colours, sets, light, pace) - plus the channel's "
                "recurring graphics as the engine's items. Never answer that it can't be copied frame for frame; never real footage in "
                "place of the drawings.\n" + one +
                f"  2. python -m app.reaper drawn {sid}   -> this request becomes a Stickman Studio look clone ({_drawn_aspect(r)}); its "
                "fetched windows and research stay (no new download), its catalog build waits in catalog_build/ (--undo puts it back); "
                "show then prints the STICKMAN LOOK flow.\n"
                "  3. The graphics: every device of research/CHANNEL_STYLE.md + its dev_*.jpg (else the sheets) -> the engine item that "
                "draws it (that flow's steps 3-5; `drawn` lists them); one it cannot draw yet = a new engine option or \"not drawn yet\" in "
                "BREAKDOWN.md - never a list of those to the member. A real person it draws (a CEO): a generic figure (a name plate may "
                "say who it is), never the likeness.\n"
                "  Not this path: a channel that comments ON drawn works it did not draw (anime / cartoon clips, comic panels - CLAUDE.md "
                f"\"Commentary niches\"): python -m app.reaper drawn {sid} --keep --commentary; a member who wants a catalog style anyway: "
                f"python -m app.reaper drawn {sid} --keep.\n"
                f"ONLY AFTER python -m app.reaper drawn {sid} --keep (a catalog style stays) - the catalog flow:")
    why = RC.drawn_look_why(d)
    if why == "3d":
        head = (f"3D-ANIMATED OR FILMED? - measured: the '3d render' picture is {d.get('three') or 0:.2f} of the studied time - it is on "
                "3D-animated scenes, and also on dark filmed footage (deep sea, space, products) and CGI stock b-roll: only your eyes "
                f"tell them apart. LOOK at the sheets ({sheets}) and decide - never a switch on this number alone:\n")
    elif why == "mixed":
        head = (f"DRAWN OR FILMED? - measured: {_pc(d.get('share'))} of the studied picture time is drawn, but the studied videos disagree "
                f"({per}a drawn channel is drawn in every one). LOOK at each video's sheets ({sheets}) and decide - never a switch on "
                "these numbers alone; a video in another look than the rest (an animated special among filmed videos, or the reverse) is "
                f"swapped: python -m studio.reapchannel swap {sid} <N> \"<what differs>\" -> fetch -> analyze (never the member's own video):\n")
    else:
        head = (f"DRAWN OR FILMED? - measured: {_pc(d.get('share'))} of the studied picture time is drawn ({per}borderline: drawn channels "
                f"measure 30 %+, filmed ones under 15 %). LOOK at the sheets ({sheets}) and decide - never a switch on these numbers alone:\n")
    three = why == "3d" or (d.get("three") is not None and d["three"] >= RC.THREED_LOOK)
    return (head + niche
            + f"  - mostly drawn / cartoon / vector scenes: the drawn path - one plain line to the member (\"{DRAWN_TELL['stickman']}\"), "
            f"then python -m app.reaper drawn {sid}\n"
            + (f"  - mostly 3D-animated scenes (people, rooms, miniature sets made in 3D): one plain line to the member "
               f"(\"{DRAWN_TELL['doc3d']}\"), then python -m app.reaper drawn {sid} --to doc3d (a 3D Doc Studio look, BETA)\n" if three else "")
            + f"  - mostly filmed footage (a few animated maps or cards, CGI shots): {filmed}.")


def stick_graphics(sid):
    """(2026-11-15) the recurring graphics a drawn look carries: research/channel_style.json's STYLE / single-video devices (text
    devices too) -> one line each with the stickman item that draws it, or NOT_YET; [] without a channel analysis (the sheets then)"""
    from studio import reapchannel as RC
    st = RC._j(U.path(sid, "research", "channel_style.json")) or {}
    out = []
    for dv in st.get("devices") or []:
        if not dv.get("k") or dv.get("class") not in ("style", "single", "occasional", "mixed"):
            continue
        lab = str(dv.get("label") or "")
        if dv.get("class") == "mixed":                    # (2026-11-16: the look check - several graphics in one group)
            item = (f"MIXED - about {(dv.get('look_check') or {}).get('graphics') or '?'} different graphics: split them by eye first, "
                    "then the closest item for each")
        elif dv.get("kind") == "text":
            item = 'a "text" item - its colour, "font": "hand" / "marker", "box" when it sits on a plate'
        else:
            item = STICK_ITEMS.get(lab, 'by eye: the closest item ("text", "window", "icons", "whiteboard") or ' + NOT_YET)
        what = item or "the drawn scenes themselves (figure + set) - no graphic"
        out.append(f"dev_{dv['k']} {lab} ({dv.get('n_videos')}/{st.get('videos')} videos, {dv.get('occurrences')}x) -> {what}")
    return out


CATALOG_BUILD = ("theme.py", "preview.mp4", "poster.jpg", "reel.mp4", "demo_src", "demo_pack", "hf")   # what the catalog flow builds
ASIDE, LOOK_ASIDE = "catalog_build", "drawn_build"    # user_styles/<id>/<these>/ (2026-11-15 review): the catalog build while the
# request is a drawn look (a leftover theme.py listed the finished look as a catalog style too, its old reel passed `done`), and the
# drawn look's own reel after an --undo
LOOK_FILES = ("theme.json",)   # (2026-11-15 check of d1498e0) the drawn look's own theme (stickclone / doc3dclone scaffold): --undo
# sets it aside too - left beside the restored theme.py, the catalog style was also a stickman / 3D Doc look (the engine, Autopilot)


def _move(home, names, src, dst):
    """move each of names from home/src to home/dst ("" = home itself) -> the names moved; one that cannot move (a file open in
    another program) puts the moved ones back and raises OSError - never half a build in each place"""
    import shutil
    done = []
    try:
        for nm in names:
            a_, b_ = os.path.join(home, src, nm), os.path.join(home, dst, nm)
            if not os.path.exists(a_):
                continue
            os.makedirs(os.path.dirname(b_), exist_ok=True)
            if os.path.isdir(b_) and not os.path.islink(b_):
                shutil.rmtree(b_)                         # (an older copy of the same build: the one moving now replaces it)
            elif os.path.exists(b_):
                os.remove(b_)
            os.replace(a_, b_)
            done.append(nm)
    except OSError:
        for nm in reversed(done):
            with contextlib.suppress(OSError):
                os.replace(os.path.join(home, dst, nm), os.path.join(home, src, nm))
        raise
    return done


def _to_look(r, to, asp, moved=(), **extra):
    """the switch itself (2026-11-15): request.json becomes a Stickman / 3D Doc look request - drawn_from keeps what it changes, the
    catalog build moved aside and extra (copied_from: a finished style's copy) -, the member's earlier choice is cleared. One code for
    `drawn` of a request in progress and of a finished style's copy, so both switch the same way"""
    from studio import reapchannel as RC
    r["drawn_from"] = {"at": round(time.time(), 1), "to": to, "keys": {k: r[k] for k in DRAWN_KEYS if k in r}, "moved": list(moved), **extra}
    for k in ("stickman", "doc3d"):
        r.pop(k, None)
    r.update(format=to, **({"stickman": {"aspect": asp}} if to == "stickman" else {"doc3d": {"aspect": "16:9"}}),
             detail="Claude is rebuilding the channel's drawn look for Stickman Studio" if to == "stickman" else
             "Claude is rebuilding the channel's 3D look for 3D Doc Studio")
    U.write(r)
    RC.drawn_choice(r["id"], kept=None)                   # (a switch after an earlier --keep: the member chose the drawn path now)


def _look_next(sid, to, asp):
    """after a switch (2026-11-15): the one line for the member, the look's flow and the channel's graphics with their engine items"""
    print(f"Tell the member (ONE plain line, their language): \"{DRAWN_TELL[to]}\"\n")
    print(STICK_FLOW.format(id=sid, aspect=asp) if to == "stickman" else DOC3D_FLOW.format(id=sid))
    g = stick_graphics(sid) if to == "stickman" else []
    if g:
        print("\nTHE CHANNEL'S GRAPHICS (research/CHANNEL_STYLE.md - the labels are a model's guess: LOOK at each dev_<k>.jpg) -> step 3:\n"
              + "\n".join(f"  - {x}" for x in g))


# ---------------------------------------------------------------- a FINISHED drawn style's drawn look (2026-11-15, Rona's default 4 -
# rona-admin status/2026-11-14-rona-answers.md, its 15:45 section: "a finished drawn catalog style: copy its existing windows instead of
# downloading again"). `drawn <finished id>` used to refuse and send the agent to `reapchannel pick <link> --name "<name> drawn"`, which
# downloaded the same windows a second time; it now makes that NEW request from what the finished style already has and switches it
# like a request in progress - the finished style stays as it is (ready, in the catalog, every file untouched).
LOOK_COPY = ("channel.json", "research/channel_style.json", "research/CHANNEL_STYLE.md", "research/palette.png", "research/drawn.json",
             "research/drawn_sheet.jpg")          # + research/dev_*.jpg, the window sheets research/v<N>/ and the two caches below
LOOK_COPY_DIRS = (".frames", ".drawn")            # research/.frames = the analysis' frames cache (its drawn verdict, analyze's reuse),
#                                                   research/.drawn = a frame sample's. Never the catalog's own research (SHOTLIST.md,
#                                                   BREAKDOWN.md, MATCH.md, devices.json, study/, the whole-video sheets): the look
#                                                   writes its own, and never theme.py, the preview or the catalog build


COPY_LOCK = ".drawn_copy.lock"   # user_styles/<this> (2026-11-15 review of 9dba3d3): ONE drawn copy at a time, held from the one-look
COPY_WAIT_S = 300.0              # check to the new request.json - two `drawn <finished id>` a second apart both passed the check (the
#                                  copy writes its request.json last) and made two looks; on one slug the loser's cleanup deleted the
#                                  winner's folder. Another copy holding it: this one waits up to COPY_WAIT_S, then is refused


def _linkable(rel):
    """a file the studio never rewrites in place - a reference video, a frame or thumbnail of the analysis cache, a window sheet: a
    hard link is safe there because EVERY writer of those REPLACES the file instead of writing into it - the rule (2026-11-15 review
    of 9dba3d3), for any new writer of refs/, ref/ or these research files too: reapchannel fetch removes v<N>_* before it downloads
    (V5, checked 2026-11-16: also before it cuts them from the whole video on this PC, _cut_windows), _window_pass removes a window's
    sheets / frames / thumbs before ffmpeg writes new ones, linkdl (download_ref, `own`) os.replace-s a
    finished download, doc3dclone windows encodes into a temp file + os.replace (ffmpeg -y straight onto refs/v1_w<K>.mp4 wrote
    through the link into the finished style's own window). Every other file (the JSON and .md files, emb.npz, dev_*.jpg,
    palette.png, cuts.txt - written in place) is copied, so a later write in the look never reaches the finished style"""
    r_ = rel.replace("\\", "/")
    return (r_.lower().endswith(VID_EXT) or bool(re.fullmatch(r"research/\.frames/[^/]+\.(jpg|thumbs)", r_))
            or bool(re.fullmatch(r"research/v\d+/w\d+_sheet_\d+\.jpg", r_)))


def _copy_in(src, dst, link, copy=True):
    """one file of a finished style into its drawn look: a hard link where the volume allows (no second copy of a video on the disk),
    else - with copy - a copy with its time kept (analyze's caches stay valid) -> "link", "copy", or None (no link and copy=False:
    drawn_copy decides first what the copies need)"""
    import shutil
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if link:
        try:
            os.link(src, dst)
            return "link"
        except OSError:                                   # (FAT / exFAT, a network drive: a copy then)
            pass
    if not copy:
        return None
    shutil.copy2(src, dst)
    return "copy"


def _free_bytes(p):
    """free bytes on p's disk - the copy's guard (a selftest stand-in replaces it)"""
    import shutil
    return shutil.disk_usage(p).free


def _size(n):
    return f"{n / 2 ** 30:.1f} GB" if n >= 2 ** 30 else f"{max(1, round(n / 2 ** 20))} MB"


@contextlib.contextmanager
def _copy_lock(sid):
    """user_styles/.drawn_copy.lock (O_EXCL: pid, style, time) around a finished style's copy, from the one-look check to the new
    request.json (2026-11-15 review of 9dba3d3): another copy holding it -> wait up to COPY_WAIT_S (the one-look check then names
    its look), else refused; a lock whose process is gone (a closed terminal, a crash) is taken over"""
    from studio.fslock import drop_stale, excl_open
    from studio.joblock import _alive
    p = os.path.join(U.DIR, COPY_LOCK)
    os.makedirs(U.DIR, exist_ok=True)
    t0, said = time.time(), False
    while True:
        try:
            fd = excl_open(p)
        except FileExistsError:
            info = None
            with contextlib.suppress(OSError, ValueError):
                with open(p, encoding="utf-8") as fh:
                    info = json.load(fh)
            if isinstance(info, dict):
                stale = not _alive(int(info.get("pid") or -1))
            else:                                         # (being written - or its holder died before it wrote: an old one is stale)
                try:
                    stale = time.time() - os.path.getmtime(p) > 30
                except OSError:
                    stale = False                         # (gone already: the create is tried again)
            if stale and drop_stale(p):
                continue
            who = f"{info.get('style')}, pid {info.get('pid')}" if isinstance(info, dict) else "another run"
            if time.time() - t0 >= COPY_WAIT_S:
                sys.exit(f"{sid}: another drawn look is being copied right now ({who}) - nothing copied: run python -m app.reaper drawn "
                         f"{sid} again once it is done (one drawn look per channel: it then names that look)")
            if not said:
                print(f"[drawn] another drawn look is being copied ({who}) - waiting for it ...", flush=True)
                said = True
            time.sleep(0.25)
            continue
        try:
            os.write(fd, json.dumps({"pid": os.getpid(), "style": sid, "at": round(time.time(), 1)}).encode())
        finally:
            os.close(fd)
        break
    try:
        yield
    finally:
        for _ in range(20):                               # (Windows: a waiter reading it holds it for a moment)
            try:
                os.remove(p)
                break
            except FileNotFoundError:
                break
            except OSError:
                time.sleep(0.05)


def _reserve(name):
    """a NEW user_styles/<slug>/ made by THIS run (os.mkdir, never exist_ok - 2026-11-15 review of 9dba3d3): a folder another run made
    under the same name is never written into, and a copy that fails removes only its own -> (slug, its path)"""
    for _ in range(50):
        s = U.slug(name)
        p = os.path.join(U.DIR, s)
        try:
            os.mkdir(p)
            return s, p
        except FileExistsError:                           # (taken since the slug was chosen: the next free one)
            continue
    sys.exit(f"no free folder name for \"{name}\" in {U.DIR} - nothing copied")


def _copied_from(r):
    """the finished style a drawn look was COPIED from (request.json drawn_from.copied_from), else None"""
    f = r.get("drawn_from") if isinstance(r, dict) else None
    return f.get("copied_from") if isinstance(f, dict) else None


def _fin_out(fin):
    """(2026-11-16, the review of fd9c5e9) the finished style fin is out of the catalog right now: user_styles.download_ref reopened it
    (its request.json "undo") - `python -m app.reaper done <fin>` puts it back; `drawn <fin>` and its --keep are refused until then"""
    try:
        return isinstance(U.read(fin).get("undo"), dict)
    except Exception:                                     # noqa: BLE001 - (gone or unreadable: nothing to put back)
        return False


def _copy_way(sid, fin, to=None, asp=None, again=True):
    """(2026-11-15 review of 9dba3d3) the way out of a drawn look COPIED from the finished style fin - the wrong look (a LOOK at the
    sheets says 3D, another aspect, the member changed their mind): its --undo discards the copy, then fin's copy again (2026-11-16:
    fin reopened by download_ref - out of the catalog: `done <fin>` first, `drawn <fin>` is refused until then)"""
    redo = f"python -m app.reaper drawn {fin} --to {to or 'stickman|doc3d'}" + (f" --aspect {asp}" if asp else "")
    if _fin_out(fin):
        back = f"python -m app.reaper done {fin} puts it back"
        return (f"python -m app.reaper drawn {sid} --undo discards this copy ({fin} stays as it is - download_ref took it out of the "
                "catalog" + (f"), then {back}, then {redo}" if again else f": {back})"))
    return (f"python -m app.reaper drawn {sid} --undo discards this copy ({fin} stays as it is, in the catalog)"
            + (f", then {redo}" if again else ""))


def _one_look(r, url, to=None, asp=None):
    """refused when a drawn look of this finished style's channel is made or being made (app.status _drawn_looks: one per channel -
    the check of d1498e0), named; one COPIED from this style, not finished yet: the way to redo it (_copy_way, the 2026-11-15 review
    of 9dba3d3 - nothing named it)"""
    sid, looks = r["id"], []
    with contextlib.suppress(Exception):
        from app import status as ST
        looks = ST._drawn_looks(sid, r.get("name") or sid)
    if not looks:
        return
    line = ST._drawn_look_line(r.get("name") or sid, url, looks, sid, video=False)   # (2026-11-16: a copy refused - no video, no pick)
    mine = [x for x in looks if _copied_from(x) == sid and x.get("status") != "ready"]
    case = ""                                             # (2026-11-16, the review of fd9c5e9) what a video in this style does, as
    with contextlib.suppress(Exception):                  # app.status says it: built in the look once the member chose it (--look),
        from studio import reapchannel as RC              # else asked once
        case = RC.drawn_style(sid)[0]
    vid = {"chosen": "is built in it", "ask": "asks the member once"}.get(case)
    sys.exit(f"{sid}: {line}" + ("" if "one drawn look per channel" in line else " (one drawn look per channel" + (f": a video in this "
             f"style {vid} - python -m app.status show <video>" if vid else "") + ")") + (f"; another look of {sid} (another --to / "
             f"--aspect): {_copy_way(mine[0]['id'], sid, to, asp)}" if mine else "") + " - nothing copied")


def _drop_copy(r, f, why="member"):
    """python -m app.reaper drawn <a look COPIED from a finished style> --undo (2026-11-15 review of 9dba3d3: its --undo, a 2nd copy
    and --to were all refused, so a copy made as the wrong look could never be redone): the copy is discarded while it is not
    finished - its whole folder (the hard links and copies, and what the look made in it), moved aside in one step first (a file held
    open: nothing changed) -; the finished style stays as it is (a hard link removed leaves its file as it was). Then `drawn
    <finished id> [--to] [--aspect]` copies it again"""
    import shutil
    from studio import reapchannel as RC
    sid, fin = r["id"], f["copied_from"]
    kind = "3D Doc" if is_doc3d(r) else "Stickman"
    out = _fin_out(fin)                                   # (2026-11-16: fin reopened by download_ref - out of the catalog until done)
    first = f"python -m app.reaper done {fin} (it puts {fin} back in the catalog), then " if out else ""
    if r.get("status") == "ready":
        sys.exit(f"{sid}: its {kind} look is finished and stays (in {kind} Studio) - copied from {fin}, which stays " + (
                 f"as it is (download_ref took it out of the catalog: python -m app.reaper done {fin} puts it back)" if out else
                 "in the catalog as it is") + "; nothing changed")
    lk = RC._j(RC._lock_path(sid))
    if (lk and RC._lock_alive(lk)) or U.download_alive(sid):
        what = f"{lk.get('what') or 'a run'} (pid {lk.get('pid')})" if lk and RC._lock_alive(lk) else "a download"
        sys.exit(f"{sid}: {what} works on it now - wait for it, then python -m app.reaper drawn {sid} --undo again (nothing changed)")
    home = os.path.join(U.DIR, sid)
    gone = os.path.join(U.DIR, f".undone_{sid}_{os.getpid()}_{int(time.time() * 1000)}")
    for k in range(20):
        try:
            os.rename(home, gone)                         # (one step: the look is gone as a request, or nothing changed)
            break
        except OSError as e:
            if k == 19 or not isinstance(e, PermissionError):
                sys.exit(f"{sid}: nothing changed - a file of it is open in another program ({e}): close it (a video player, the page's "
                         f"preview), then python -m app.reaper drawn {sid} --undo again")
            time.sleep(0.05)
    with contextlib.suppress(OSError):
        os.remove(os.path.join(gone, "request.json"))     # (anything a program still holds stays behind - never listed as a request)
    shutil.rmtree(gone, ignore_errors=True)
    print(f"{sid}: discarded - the {kind} look copied from the finished style {fin} (its hard links and copies, and what the look made "
          f"in it); {fin} stays as it is (" + ("every file untouched - download_ref took it out of the catalog" if out else "ready, in "
          "the catalog, every file untouched") + f"). Its drawn look again, as the right look: {first}python -m app.reaper drawn {fin} "
          "[--to stickman|doc3d] [--aspect 16:9|9:16]"
          + (f"; the member keeps {fin} as a catalog style ({'its channel comments ON drawn works' if why == 'commentary' else 'filmed, by eye'}"
             f"): {first}python -m app.reaper drawn {fin} --keep --{why}" if why != "member" else ""))


def _retarget(txt, a, b):
    """a copied text names the new request b, never the finished style a: its commands (`reapchannel seq <a> ...` - a strip run from
    the look's CHANNEL_STYLE.md wrote into the finished style), its paths (user_styles/<a>/...) and its "id" (2026-11-15)"""
    e, end = re.escape(a), r"(?![\w-])"
    txt = re.sub(r"((?:app\.reaper|studio\.\w+) +[a-z][\w-]* +)" + e + end, lambda m: m.group(1) + b, txt)
    txt = re.sub(r"(user_styles(?:\\\\|\\|/))" + e + end, lambda m: m.group(1) + b, txt)
    return re.sub(r'("id": *")' + e + '"', lambda m: m.group(1) + b + '"', txt)


def drawn_copy(r, to=None, asp=None):
    """python -m app.reaper drawn <a FINISHED style> [--to stickman|doc3d] [--aspect 16:9|9:16] (2026-11-15, Rona's default 4): a NEW
    "<name> drawn" request made from what the finished style already has (LOOK_COPY: its fetched windows, the member's own video,
    channel.json, the research a look reads - _linkable ones hard-linked where the volume allows, the rest copied and _retarget-ed),
    switched like a request in progress (_to_look); the finished style stays as it is. Refused, nothing copied: the UNDO state, a
    built-in pack, measured filmed without --to, --to doc3d in 9:16, a drawn look of the same channel made or being made (named: one
    per channel - a copy of this style not finished yet: its --undo first, _copy_way). The 2026-11-15 review of 9dba3d3: ONE copy at
    a time (_copy_lock, from the one-look check to the new request.json; the folder _reserve-d by this run - a failed copy removes only
    its own); no windows on disk (an upload, a one-link style's video downloaded whole): its video is the look's reference, copied the
    same way (neither: the pick of a NEW request, said so); with windows the member's own video comes along only as a hard link (the
    look reads its windows: a copy of it only filled the disk); the copies never leave less than reapchannel.MIN_FREE_GB free (fetch's
    rule) - refused, nothing made"""
    import shutil
    from studio import reapchannel as RC
    sid = r["id"]
    nm = str(r.get("name") or sid)[:30]
    if isinstance(r.get("undo"), dict):                   # (2026-11-16: then drawn_make's line - `drawn <id>` only with its windows
        sys.exit(f"{sid}: put it back first: python -m app.reaper done {sid} - user_styles.download_ref took this finished style out of "
                 f"the catalog (UNDO); then its drawn look: {RC.drawn_make(sid, r, _style_url(r))} - nothing copied")   # or its video)
    if r.get("pack"):
        sys.exit(f"{sid} is a built-in style pack (the same for every member), not a member's own style - never copied into a drawn look; "
                 "nothing copied")
    d = RC.drawn_info(sid) or {}
    if not to and d.get("verdict") == "footage":
        sys.exit(f"{sid} measured as FILMED ({_pc(d.get('share'))} of its picture time is drawn; drawn channels measure 30 %+): there is "
                 f"no drawn look to rebuild - LOOK at the sheets ({_drawn_sheets(d)}); drawn after all: python -m app.reaper drawn {sid} "
                 "--to stickman - nothing copied")
    want = (to, asp)                                      # (as asked: the way to redo a copy repeats them)
    to, asp = to or "stickman", _drawn_aspect(r, asp)
    if to == "doc3d" and asp != "16:9":
        sys.exit(f"{sid}: 3D Doc Studio makes 16:9 documentaries only (this is a 9:16 / Shorts style) - its 3D look in 16:9: python -m "
                 f"app.reaper drawn {sid} --to doc3d --aspect 16:9; a 3D short: the 3D Shorts Studio (the 3d-shorts skill) - nothing copied")
    url = _style_url(r)
    _one_look(r, url, *want)                              # (one drawn look per channel - the check of d1498e0: a 2nd one was built)
    home = os.path.join(U.DIR, sid)
    with _copy_lock(sid):                                 # (2026-11-15 review of 9dba3d3: ONE copy at a time, from the check to the
        _one_look(r, url, *want)                          # new request.json - a copy that finished while this one waited is named)
        wins = RC.drawn_windows(sid, r)
        own = RC.drawn_own(sid, r)                        # (the member's own video(s): with no windows, the look's reference)
        if not wins and not own:
            sys.exit(f"{sid} is a finished style - it stays as it is; its drawn look: {RC.drawn_make(sid, r, url)}")
        rels = [x for x in LOOK_COPY if os.path.isfile(os.path.join(home, x))]
        res = os.path.join(home, "research")
        rels += sorted(os.path.relpath(p, home).replace("\\", "/") for p in glob.glob(os.path.join(res, "dev_*.jpg")))
        for sub in sorted(os.listdir(res)) if os.path.isdir(res) else []:
            if (re.fullmatch(r"v\d+", sub) or sub in LOOK_COPY_DIRS) and os.path.isdir(os.path.join(res, sub)):
                for root_, _ds, fs in os.walk(os.path.join(res, sub)):
                    rels += sorted(os.path.relpath(os.path.join(root_, f), home).replace("\\", "/") for f in fs)
        new, dst = _reserve(f"{nm} drawn")                # (a folder only this run made: never another run's, even on one slug)
        how, left, todo = {"link": 0, "copy": 0}, [], []
        try:
            for rel in wins + own + rels:                 # 1. hard links (nothing written on the disk) ...
                if _linkable(rel) and _copy_in(os.path.join(home, rel), os.path.join(dst, rel), True, copy=False):
                    how["link"] += 1
                elif rel in own and wins:                 # (no hard link: the look reads the windows - stickclone / doc3dclone refs/
                    left.append(rel)                      # first -, so a copy of the member's whole video only filled the disk)
                    with contextlib.suppress(OSError):
                        os.rmdir(os.path.dirname(os.path.join(dst, rel)))
                else:
                    todo.append(rel)
            need = sum(os.path.getsize(os.path.join(home, x)) for x in todo)
            free = _free_bytes(dst)                       # 2. ... the copies only when they leave MIN_FREE_GB free (fetch's rule: the
            if free - need < RC.MIN_FREE_GB * 2 ** 30:    #    copy filled the disk until ENOSPC - a render or the page server with it)
                shutil.rmtree(dst, ignore_errors=True)
                sys.exit(f"{sid}: nothing made - its drawn look needs {_size(need)} of copies" + (" (this disk has no hard links)"
                         if how["link"] == 0 and need else "") + f" and only {free / 2 ** 30:.1f} GB are free ({RC.MIN_FREE_GB} GB must "
                         f"stay free, as for fetch): free some disk space, then python -m app.reaper drawn {sid} again")
            for rel in todo:
                how[_copy_in(os.path.join(home, rel), os.path.join(dst, rel), False)] += 1
                if not _linkable(rel) and rel.lower().endswith((".md", ".json", ".txt")):
                    with contextlib.suppress(OSError, ValueError):      # (a text it cannot read stays as it was copied)
                        p = os.path.join(dst, rel)
                        t0 = open(p, encoding="utf-8", newline="").read()
                        t1 = _retarget(t0, sid, new)
                        if t1 != t0:
                            open(p, "w", encoding="utf-8", newline="").write(t1)
            vids = [x for x in wins + own if x not in left]
            nr = {"id": new, "name": f"{nm} drawn", "niche": r.get("niche") or "", "notes": r.get("notes") or "", "files": vids,
                  "status": "running", "stage": "analyse", "pct": 30, "detail": "", "created": time.time(),
                  **{k: r[k] for k in ("channel", "options", "url", "source") if k in r}}
            if isinstance(r.get("sent_video"), dict) and r["sent_video"].get("file") in vids:
                nr["sent_video"] = r["sent_video"]        # (the video the member sent: its whole-video sheets are made for it)
            _to_look(nr, to, asp, copied_from=sid)
        except OSError as e:
            shutil.rmtree(dst, ignore_errors=True)        # (the folder _reserve made for THIS run; a hard link removed leaves the style's
            sys.exit(f"{sid}: nothing made - a file could not be copied into {new} ({e}): free some disk space or close the program "
                     f"that holds it, then python -m app.reaper drawn {sid} again")   # file as it was)
    got = [x for x in own if x not in left]
    print(f"{new}: a NEW {'STICKMAN LOOK' if to == 'stickman' else '3D DOCUMENTARY LOOK'} request \"{nr['name']}\" ({asp}) - the drawn "
          f"look of the finished style {sid}, which stays as it is (ready, in the catalog). Made from what {sid} already has, nothing "
          "downloaded again: " + (f"its {len(wins)} fetched window(s) in refs/" + (f", the member's own video ({', '.join(got)})" if got
                                                                                    else "") if wins else
                                  f"its video ({', '.join(got)}) - the look's reference, read as it is (no windows to fetch),")
          + (", channel.json" if "channel.json" in rels else "") + " and the research the look reads (whatever it has of: "
          "CHANNEL_STYLE.md, channel_style.json, dev_*.jpg, the window sheets, the analysis' frames cache, drawn.json, the frame sample) - "
          f"{how['link']} hard link(s), {how['copy']} copied file(s)"
          + (f"; the member's own video ({', '.join(left)}) stays in {sid} only - this disk has no hard links, and the look reads the "
             "windows (a copy would only fill the disk)" if left else "")
          + f"; never its theme.py, preview or catalog build. Step 1 is done: go on with {new} from step 2. The wrong look (3D after a "
          f"LOOK at the sheets, another aspect)? {_copy_way(new, sid)}.")
    _look_next(new, to, asp)


def drawn_switch(r, a):
    """python -m app.reaper drawn <id> [--to stickman|doc3d] [--aspect 16:9|9:16] [--undo | --keep | --look] [--commentary | --filmed]
    (2026-11-15) - see the docstring"""
    from studio import reapchannel as RC
    from studio import effort as EF
    sid, o = r["id"], list(a)
    opt = lambda k: o[o.index(k) + 1] if k in o and o.index(k) + 1 < len(o) else None
    to, asp = opt("--to"), opt("--aspect")
    why = "commentary" if "--commentary" in o else "filmed" if "--filmed" in o else "member"
    if (("--to" in o and to not in ("stickman", "doc3d")) or ("--aspect" in o and asp not in ("16:9", "9:16"))
            or ("--commentary" in o and "--filmed" in o) or (why != "member" and "--keep" not in o and "--undo" not in o)
            or ("--look" in o and any(x in o for x in ("--keep", "--undo", "--to", "--aspect", "--commentary", "--filmed")))):
        sys.exit(f"usage: python -m app.reaper drawn {sid} [--to stickman|doc3d] [--aspect 16:9|9:16] [--undo | --keep | --look] "
                 "[--commentary | --filmed]   (--commentary: its channel comments ON drawn works it did not draw; --filmed: the sheets "
                 "show filmed footage - both only with --keep / --undo; --look: the member chose a finished style's drawn look, alone)")
    f = r.get("drawn_from")
    home = os.path.join(U.DIR, sid)
    if isinstance(r.get("undo"), dict) and any(x in o for x in ("--undo", "--keep", "--look")):
        sys.exit(f"{sid}: put it back first: python -m app.reaper done {sid} - user_styles.download_ref took this finished style out of "
                 "the catalog, and done puts it back only while nothing else changed (research/drawn.json is part of that); then run "
                 "this again (2026-11-15 check)")
    if "--look" in o:                                     # (2026-11-15 check) the member chose a FINISHED style's drawn look for their
        if not _catalog(r) or r.get("pack"):              # videos: recorded, so app.status show never asks again (every video asked)
            sys.exit(f"{sid}: not a member's own catalog style ({r.get('format') or 'a built-in pack'}) - nothing to record")
        if r.get("status") != "ready":
            sys.exit(f"{sid} is still being made: its drawn look is this request itself - python -m app.reaper drawn {sid} switches it "
                     "(--look records the choice for a FINISHED style's videos)")
        dd = RC.drawn_info(sid) or {}                     # (the check of 97a1e8c: --look on a filmed style changed nothing, and on an
        if RC.route_verdict(dd) != "drawn":               # unmeasured one it wrote drawn.json, which stopped its measure for good)
            sys.exit(f"{sid}: not measured as a drawn channel ({'not measured yet' if not dd.get('verdict') else 'measured: ' + str(RC.route_verdict(dd))})"
                     " - --look records the member's choice only for a style its DRAWN STYLE block asked about (python -m app.status "
                     "show <video>); nothing recorded")
        RC.drawn_choice(sid, look=True)
        # (2026-11-16) the one command is drawn_make's line, as app.status prints it: `drawn <id>` only with its windows or its video
        # on disk, else the pick of a NEW request - "the windows it has" was printed for an upload too, and drawn refuses one with none.
        # (2026-11-16, the review of fd9c5e9) a drawn look of its channel ready / being made is named instead, as show names it - the
        # copy command then made a 2nd look, which `drawn` refuses (one per channel)
        nm, url, looks = r.get("name") or sid, _style_url(r), []
        with contextlib.suppress(Exception):
            from app import status as ST
            looks = ST._drawn_looks(sid, nm)
        print(f"{sid}: the member chose its drawn look - recorded (research/drawn.json \"look\"): a video in this style is BUILT in that "
              "look, never asked again (python -m app.status show <video> says how); " + (ST._drawn_look_line(nm, url, looks, sid,
              video=False) if looks else f"the one command that makes it: {RC.drawn_make(sid, r, url)}"))
        return
    if "--undo" in o:
        if not isinstance(f, dict):
            sys.exit(f"{sid}: nothing to undo - `drawn` never switched this request (a member who keeps a catalog style: python -m "
                     f"app.reaper drawn {sid} --keep)")
        if f.get("copied_from"):                          # (2026-11-15) a look copied from a FINISHED style never was a catalog request:
            return _drop_copy(r, f, why)                  # its --undo discards the copy (the review of 9dba3d3: it was refused)
        if r.get("status") == "ready":
            sys.exit(f"{sid}: its {'3D' if is_doc3d(r) else 'drawn'} look is finished and stays (in {'3D Doc' if is_doc3d(r) else 'Stickman'} "
                     "Studio) - a catalog style of the same channel is a new Video Reaper request")
        look = back = []                                  # (2026-11-15 review) the look's own reel waits in drawn_build/, the catalog
        try:                                              # build comes back as it was (a switch made before: nothing was moved)
            if isinstance(f.get("moved"), list):
                look = _move(home, CATALOG_BUILD + LOOK_FILES, "", LOOK_ASIDE)   # (+ its theme.json: the 2026-11-15 check)
                try:
                    back = _move(home, [x for x in f["moved"] if x in CATALOG_BUILD], ASIDE, "")
                except OSError:
                    _move(home, look, LOOK_ASIDE, "")
                    raise
            else:                                         # (a switch made before the build moved aside: the look's theme.json at least)
                look = _move(home, LOOK_FILES, "", LOOK_ASIDE)
        except OSError as e:
            sys.exit(f"{sid}: nothing changed - a file of the build could not move ({e}): close the program that holds it (a video "
                     f"player, the page's preview), then python -m app.reaper drawn {sid} --undo again")
        with contextlib.suppress(OSError):
            os.rmdir(os.path.join(home, ASIDE))
        keys = f.get("keys") or {}
        for k in DRAWN_KEYS:
            if k in keys:
                r[k] = keys[k]
            else:
                r.pop(k, None)
        r.pop("drawn_from", None)
        U.write(r)
        RC.drawn_choice(sid, kept="undo", why=why)
        print(f"{sid}: the catalog request it was (request.json as before the switch" + (f", its catalog build back: {', '.join(back)}"
              if back else "") + (f"; the look's own {', '.join(look)} in {LOOK_ASIDE}/" if look else "") + ") - the choice is recorded "
              f"(research/drawn.json \"kept\"): python -m app.reaper show {sid} prints the catalog flow (PRECISION PROTOCOL)")
        return
    if "--keep" in o:
        if not _catalog(r):
            cf = _copied_from(r)
            sys.exit(f"{sid}: not a catalog request ({r.get('format')})" + (f" - `drawn` switched it: python -m app.reaper drawn {sid} "
                                                                         "--undo puts the catalog request back" if isinstance(f, dict)
                                                                         and not cf else "")
                     + (f" - a look copied from the finished style {cf}, which IS the catalog style (" + (f"python -m app.reaper "
                        f"done {cf} first - download_ref took it out of the catalog -, then " if _fin_out(cf) else "") + "python -m "
                        f"app.reaper drawn {cf} --keep{' --' + why if why != 'member' else ''} records the member's choice there); this "
                        f"copy: {_copy_way(sid, cf, again=False)}" if cf and r.get("status") != "ready" else ""))
        RC.drawn_choice(sid, kept="keep", why=why)
        print(f"{sid}: " + {"commentary": "its channel comments ON drawn works it did not draw - a catalog style",
                            "filmed": "filmed, by eye - a catalog style"}.get(why, "the member keeps a catalog style")
              + " - recorded (research/drawn.json \"kept\"): show prints the catalog flow without the drawn plan, and a video in this "
              "style is made as usual" + (" with the works' own clips / panels" if why == "commentary" else " with its usual sources")
              + " - never asked again")
        return
    if is_stick(r) or is_doc3d(r):
        cf = _copied_from(r)                              # (the review of 9dba3d3: a copy made as the wrong look had no way out named)
        sys.exit(f"{sid} is already a {'3D Doc' if is_doc3d(r) else 'Stickman'} Studio look request (python -m app.reaper show {sid} prints "
                 "its flow)" + (f" - python -m app.reaper drawn {sid} --undo puts the catalog request back" if isinstance(f, dict)
                                and not cf else "")
                 + (f" - another look of {cf}: {_copy_way(sid, cf, to, asp)}" if cf and r.get("status") != "ready" else ""))
    if is_hc(r):
        sys.exit(f"{sid} is a Head Cast Studio style (talking-head edits), never a drawn look - a drawn channel's look is a new Video Reaper "
                 "request: python -m studio.reapchannel pick <its link> --n 3 --name \"<name>\" -> python -m app.reaper drawn <new id>")
    if r.get("status") == "ready" or isinstance(r.get("undo"), dict) or r.get("pack"):   # (2026-11-15, Rona's default 4) a FINISHED
        return drawn_copy(r, to, asp)                     # style stays; its drawn look = a NEW request made from what it has
    d = RC.drawn_info(sid) or {}
    if not to and d.get("verdict") == "footage":
        sys.exit(f"{sid} measured as FILMED ({_pc(d.get('share'))} of its picture time is drawn; drawn channels measure 30 %+): there is "
                 f"no drawn look to rebuild - LOOK at the sheets ({_drawn_sheets(d)}); drawn after all: python -m app.reaper drawn {sid} "
                 "--to stickman")
    to = to or "stickman"                                 # (2026-11-15 review: a 3D look only by --to doc3d, after a LOOK - never
    asp = _drawn_aspect(r, asp)                           # from the '3d render' number, it fires on dark filmed footage too)
    if to == "doc3d" and asp != "16:9":
        sys.exit(f"{sid}: 3D Doc Studio makes 16:9 documentaries only (this is a 9:16 / Shorts request) - its 3D look in 16:9: python -m "
                 f"app.reaper drawn {sid} --to doc3d --aspect 16:9; a 3D short: the 3D Shorts Studio (the 3d-shorts skill)")
    try:                                                  # (2026-11-15 review) the catalog build waits aside: never listed as a catalog
        moved = _move(home, CATALOG_BUILD, "", ASIDE)     # style next to the finished look, never its reel passed off as the look's
    except OSError as e:
        sys.exit(f"{sid}: nothing changed - its catalog build could not move to {ASIDE}/ ({e}): close the program that holds it (a video "
                 f"player, the page's preview), then python -m app.reaper drawn {sid} again")
    _to_look(r, to, asp, moved)                           # (2026-11-15: the same switch as a finished style's copy)
    wins = RC.drawn_windows(sid, r)                       # (a Short taken whole, refs/v<N>_full.mp4, is a fetched window too)
    ups = [x for x in _drawn_files(r) if "/refs/" not in x.replace("\\", "/")]
    have = (f"its {len(wins)} fetched window(s) in refs/ stay - step 1 is done (no new download)" if wins else
            f"the reference here ({', '.join(os.path.relpath(x, U.path(sid)).replace(chr(92), '/') for x in ups)}) is read as it is - "
            "no download" if ups else "nothing fetched yet: step 1 first")
    print(f"{sid}: now a {'STICKMAN LOOK' if to == 'stickman' else '3D DOCUMENTARY LOOK'} request ({asp}) - it was a catalog request; {have}; "
          f"research/ stays" + (f", its catalog build ({', '.join(moved)}) waits in {ASIDE}/" if moved else "")
          + (f"; an earlier look's theme.json waits in {LOOK_ASIDE}/ (copy it back to go on with it)"
             if os.path.isfile(os.path.join(home, LOOK_ASIDE, "theme.json")) else "")
          + f". Undo: python -m app.reaper drawn {sid} --undo")
    if EF.is_niche(r):                                    # (2026-11-15 review) a NICHE MATCH: the member's video is built in the look
        vid = r.get("for_request") or "<their video>"
        print(f"NICHE MATCH: this request tuned the catalog style {r.get('base_style')} for the video {vid} - once this look is done, "
              f"that video is BUILT in it, not by the automatic planner: python -m app.status show {vid} says how (never use-style)")
    _look_next(sid, to, asp)                              # (2026-11-15: the same next steps as a finished style's copy)


def _hc_aspect(r):
    a = (r.get("headcast") or {}).get("aspect") or r.get("aspect")
    return a if a in ("16:9", "9:16") else "16:9"


def _ref(r):
    vids = [f for f in r["files"] if f.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))]
    if not vids:
        if r.get("channel"):
            sys.exit(f"a channel request: python -m studio.reapchannel pick {r['id']} -> fetch {r['id']} -> analyze {r['id']} first "
                     "(then sheets / clips work on refs/v1_w1.mp4; any other video: python -m studio.reapchannel seq|zoom <id> vN_wK ...)")
        sys.exit("no reference video in this request")
    return U.path(r["id"], vids[0])


def _dur(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout
    return float(out.strip() or 0)


def _sheet_src(r, video=None):
    """the video `sheets` covers: the request's first reference (the member's own video when there is one), or --video <file in the
    style folder | a study name | a reference name>"""
    if not video:
        return _ref(r)
    for c in (U.path(r["id"], video), video):
        if os.path.isfile(c):
            return os.path.abspath(c)
    mj = U.path(r["id"], "research", "study", video, "meta.json")
    if os.path.exists(mj):
        return U.path(r["id"], json.load(open(mj, encoding="utf-8"))["video"])
    f = next((f for f in r.get("files") or [] if os.path.splitext(os.path.basename(f))[0] == video), None)
    if f:
        return U.path(r["id"], f)
    sys.exit(f"--video {video}: no such file in user_styles/{r['id']} (a path like ref/ref.mp4, or a reference name like v1_w1)")


def sheets(r, every=5, video=None):
    """one frame every <every> s of the WHOLE video -> research/sheet_NN.jpg (another video than the first reference: research/
    sheets_<name>/) + cuts.txt; research/sheets.json records which file, how often, how long (done checks the member's own video was
    sheeted whole); for the member's own video SHOTLIST.md gets its INVENTORY skeleton"""
    src = _sheet_src(r, video)
    try:
        dflt = os.path.normcase(os.path.abspath(_ref(r))) == os.path.normcase(os.path.abspath(src))
    except SystemExit:
        dflt = False
    stem = os.path.splitext(os.path.basename(src))[0]
    out = U.path(r["id"], "research") if dflt else U.path(r["id"], "research", f"sheets_{stem}")
    os.makedirs(out, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", f"fps=1/{every},scale=320:-2,tile=6x9", os.path.join(out, "sheet_%02d.jpg")], check=True)
    # cut rhythm: scene changes
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-vf", "scale=320:-2,select='gt(scene,0.32)',showinfo", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    ts = [float(x.split("pts_time:")[1].split()[0]) for x in p.stderr.splitlines() if "pts_time:" in x]
    d = _dur(src); gaps = [b - a for a, b in zip([0] + ts, ts + [d]) if b > a]
    gaps.sort()
    med = gaps[len(gaps) // 2] if gaps else 0
    txt = f"duration {d:.0f}s, {len(ts)} cuts, median shot {med:.1f}s, shots<2s {sum(g < 2 for g in gaps)}, shots>8s {sum(g > 8 for g in gaps)}\n"
    open(os.path.join(out, "cuts.txt"), "w").write(txt + " ".join(f"{t:.1f}" for t in ts))
    per = 54 * every                                       # 6 x 9 tiles per sheet; ffmpeg's fps=1/N keeps the LAST frame of each N-s slot
    n = max(1, -(-int(-(-d // every)) // 54)) if d else len(glob.glob(os.path.join(out, "sheet_*.jpg")))   # THIS pass's sheets (an older,
    rel = os.path.relpath(src, U.path(r["id"])).replace("\\", "/")                                     # longer pass may have left more)
    rec = _sheets_rec(r["id"])
    rec[rel] = {"every": every, "duration": round(d, 2), "sheets": n, "dir": os.path.relpath(out, U.path(r["id"])).replace("\\", "/"),
                "at": time.time()}
    json.dump(rec, open(U.path(r["id"], "research", "sheets.json"), "w", encoding="utf-8"), indent=1)
    print(f"{n} sheets in {out} (one frame every {every}s, 6 per row, index from 0: time = (sheet-1)*{per} + index*{every} + {every / 2:g} s)\n{txt}")
    own, _ = _own_videos(r)
    o = next((x for x in own if x["rel"] == rel), None)
    if o:                                                  # the member's own video: its INVENTORY is written from these sheets
        _inventory_skeleton(r, o, own, d, n, every, os.path.relpath(out, U.path(r["id"], "research")).replace("\\", "/"))
        print(f"-> the member's own video, all {_mmss(d)}: LOOK at every sheet and list in SHOTLIST.md's INVENTORY every recurring graphic "
              f"it shows, with its times ('- [name] m:ss, m:ss-m:ss') - the windowed study alone is not enough")


def own(r, max_h=1080):
    """python -m app.reaper own <id>: the video a CHANNEL request was made from (its seed pick: the video the member sent), downloaded
    WHOLE once into ref/ (studio.linkdl: <= 1080p - zoom / sheets measure font sizes on it -, the YouTube lock, the disk check) -
    reapchannel fetch CUTS its windows from that file (scaled to 720p, no second download), and the member's own video is inventoried in
    full (sheets <id> 2 + SHOTLIST.md's INVENTORY). The page it read is kept in request.json "sent_video" "info" (its length, date,
    chapters, description: the cut windows' meta). The request keeps its status."""
    sid = r["id"]
    own_, miss = _own_videos(r)
    if not _seed(r):
        sys.exit(f"{sid}: no video the member sent in a channel request - nothing to download (an upload or a link request has its video "
                 f"in ref/ already: python -m app.reaper sheets {sid} 2)")
    if not miss:
        o = next((x for x in own_ if x["seed"]), {})
        print(f"{sid}: the video the member sent is already here whole ({o.get('rel')}) - python -m app.reaper sheets {sid} 2"
              + ("" if o.get("rel") == "ref/ref.mp4" else f" --video {o.get('rel')}")); return
    from studio import linkdl
    rel = "ref/ref.mp4" if not os.path.exists(U.path(sid, "ref", "ref.mp4")) else f"ref/sent_{miss['id']}.mp4"
    os.makedirs(U.path(sid, "ref"), exist_ok=True)
    lk = U._dl_lock(sid)
    if not lk:
        sys.exit(f"{sid}: a download of this request's reference is already running - wait for it, then run own again")
    page = {}

    def _keep(info):                                      # (V5) the page this download read, in the same locked session (no 2nd read)
        page.update({"duration": info.get("duration"), "upload_date": info.get("upload_date"),
                     "chapters": [{"start_time": c.get("start_time"), "title": c.get("title")} for c in info.get("chapters") or []
                                  if isinstance(c, dict)][:60],
                     "description": (info.get("description") or "")[:1500], "tags": (info.get("tags") or [])[:30],
                     "categories": info.get("categories"), "width": info.get("width"), "height": info.get("height"), "fps": info.get("fps"),
                     "view_count": info.get("view_count")})
    try:
        print(f"[own] v{miss.get('n')} \"{(miss.get('title') or '')[:60]}\" ({_mmss(miss.get('dur'))}): the whole video into {rel} ...", flush=True)
        info = linkdl.download(miss["url"], U.path(sid, rel), max_s=3 * 3600, max_h=max_h, vet=_keep)
    except linkdl.LinkError as e:
        sys.exit(f"[own] {e}")
    finally:
        with contextlib.suppress(OSError):
            os.remove(lk)
    r = U.read(sid)
    r["files"] = [rel] + [f for f in r.get("files") or [] if f != rel]
    r["sent_video"] = {"id": miss["id"], "file": rel, "title": info.get("title") or miss.get("title"), "duration": info.get("duration")}
    if page:
        r["sent_video"]["info"] = page
    U.write(r)
    print(f"[own] {rel} ({info.get('mb')} MB) - next: python -m app.reaper sheets {sid} 2 (all of it) -> LOOK at every sheet -> "
          f"SHOTLIST.md's INVENTORY")


def _shotlist_head(r):
    head = ("# SHOT LIST - every shot of the references (python -m app.reaper study)\n"
            "Fill the last 4 columns by LOOKING at research/study/<ref>/sheet_NN.jpg (row = one shot: its first / middle / last frame).\n"
            "on screen = what the picture shows; layers / device = EVERYTHING drawn over it, by its device name (captions, a title card, a\n"
            "counter, a map pin, an arrow, a lower third, a vignette, grain) or 'none'; camera = still / push in / pull out / pan / tilt /\n"
            "handheld / drone / zoom punch / whip; text = the words on screen or '-'. 'same as #12' is fine. `done` refuses while a '?' of\n"
            "doubt is left - one that does not end a word ('?', 'dur ?', '(?)', '???', '#?'); right after a letter, a digit, ) ] ! or\n"
            "the closing quote of \"words on screen\" a '?' is a question. 'at' = seconds in that reference (zoom / seq use it: a window of a long video - ref_mid ... - is in\n"
            "the video's own time). Every graphic by its device name in [brackets] - the name it has in devices.json (a device, a helper,\n"
            "a one-off, never_copied): [stat chip] \"WITNESSES 0\" top-left, a drawn background too ([stage] with a [grid floor]).\n"
            "Words on screen go in \"double quotes\" (\"???\", \"[LIVE] NOW\": a '?' or a [..] inside them is what the screen shows;\n"
            "single quotes are apostrophes to the tool). The member's own video gets an '## INVENTORY' section from its whole-video\n"
            "sheets (python -m app.reaper sheets <id> 2).\n")
    if _fast(r):                                         # (effort Faster: the one-line row of a plain-footage shot)
        head += ("FASTER (the member's choice): a plain-footage shot (nothing drawn over it) takes ONE line - 'footage - <what>, <camera\n"
                 "move>' in on screen, '-' in the other three; every device shot in full.\n")
    return head


def _inventory_skeleton(r, o, own, d, n, every, sub):
    """SHOTLIST.md: '## INVENTORY <name>' for the member's own video, once (its '- ?' line asks for the list; never over one there)"""
    p = U.path(r["id"], "research", "SHOTLIST.md")
    old = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    heads = re.findall(r"(?m)^## +(INVENTORY\b.*)$", old, re.I)
    if any(len(own) == 1 or re.search(rf"(?i)\b{re.escape(o['stem'])}\b", h) for h in heads):
        return
    where = "research/" + ("" if sub == "." else sub + "/") + f"sheet_01-{n:02d}.jpg"
    sk = (f"## INVENTORY {o['stem']} (the member's own video, all {_mmss(d)} - {where}, one frame every {every:g} s)\n\n"
          "One line per recurring graphic the WHOLE video shows, with every time it shows (m:ss) and its name as in devices.json, e.g.\n"
          "`- [stat chip] 0:41, 4:04-4:08, 9:48`. Nothing on screen for a while: `- none: 12:00-13:30`.\n- ?\n")
    open(p, "w", encoding="utf-8").write((old.rstrip() + "\n\n" if old else _shotlist_head(r) + "\n") + sk)
    print(f"[sheets] research/SHOTLIST.md: + '## INVENTORY {o['stem']}' to fill from these sheets")


def seq(r, specs):
    """name:start:dur[:fps] -> research/seq/<name>.jpg, 6 frames a row (fps 4 by default; 8-12 to count the frames of a fast pop-in)"""
    src = _ref(r); out = U.path(r["id"], "research", "seq"); os.makedirs(out, exist_ok=True)
    for spec in specs:
        name, a, d, *f = spec.split(":")
        fps = max(1.0, min(30.0, float(f[0]))) if f and f[0] else 4.0
        rows = max(1, (int(float(d) * fps) + 5) // 6)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", a, "-t", d, "-i", src, "-vf", f"fps={fps:g},scale=320:-2,tile=6x{rows}", "-frames:v", "1",
                        os.path.join(out, name + ".jpg")], check=True)
        print(os.path.join(out, name + ".jpg") + (f"  ({fps:g} fps: frame k = {a} + k/{fps:g} s)" if fps != 4.0 else ""))


def zoom(r, ts):
    src = _ref(r); out = U.path(r["id"], "research"); os.makedirs(out, exist_ok=True)
    for t in ts:
        f = os.path.join(out, f"f_{t}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", t, "-i", src, "-frames:v", "1", "-q:v", "3", f], check=True); print(f)


def clips(r, specs):
    src = _ref(r); out = U.path(r["id"], "demo_src"); os.makedirs(out, exist_ok=True)
    for spec in specs:
        name, a, d = spec.split(":")
        f = os.path.join(out, name + ".mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", a, "-t", d, "-i", src, "-an", "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
                        "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", f], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{float(d) / 2:.2f}", "-i", f, "-frames:v", "1", "-q:v", "3", f[:-4] + ".jpg"], check=True)
        print(f)


# ---------------------------------------------------------------- PRECISION (2026-11-07, Rona: members' clones came out loose
# because their requests were loose - "be super precise like I do with you: analyse the shots across multiple videos, really see how
# the videos were edited, not just lazy"). Every catalog / clip-style reap now studies EVERY shot of its references, proves every
# device with its sightings and measurements, and compares the clone with the reference side by side - `done` refuses until it did.
VID_EXT = (".mp4", ".mov", ".mkv", ".webm", ".m4v")
STUDY_MAX_S = 480            # a single reference up to 8 min is studied whole, shot by shot; a longer one in 3 windows:
STUDY_WINDOWS = (("open", lambda d: 0.0, 150.0), ("mid", lambda d: d * 0.45, 90.0), ("end", lambda d: max(0.0, d - 80.0), 75.0))
STUDY_VIDEOS, STUDY_WINS = 3, 2      # a channel request: the top 3 videos' first 2 windows (opening + middle), shot by shot
#                                     (~7.5 min - CHANNEL_STYLE.md's montages cover what repeats across all of them)
# (2026-11-15, review 3's check: step 2 of both flows says the doubt rule in one clause - "does not end a word" alone refused WAIT...?
# or 40%? with no rule to read - and step 1 that a video CHANNEL_STYLE.md measured as different needs its why on a "same look" line)
PRECISION_FLOW = """PRECISION PROTOCOL - every Video Reaper style, whatever the member typed. A short request is no reason for a quick pass:
the member wants their competitor's style FRAME-EXACT: measured, proven and compared - however short their request was.
 1. MORE THAN ONE VIDEO - a style is what REPEATS. A request from a YouTube link with the slider at 1: python -m studio.reapchannel
    pick {id} --n 3 -> fetch {id} -> analyze {id} (the video sent stays #1; say it in one line: "I'm also studying 2 more of their
    best videos so I clone what they always do, not one video's accidents"). An uploaded file: ask ONCE for 2 more videos (or the
    channel) of the same style; without them go on with the one. ONE LOOK: BREAKDOWN.md's "## Looks" gives ONE line per studied
    video, exactly "vN: same look", "vN: other look - <what differs>" or "vN: kept - <why it stays although its look differs>" - a
    video CHANNEL_STYLE.md measured as different needs "vN: same look - <why, 4+ words>" (or other look / kept); a video in another
    look (an older template, another format) is swapped: python -m studio.reapchannel swap {id} <N> "<what differs>" -> fetch ->
    analyze -> study (never the member's own video: keep it, or mark the others).
 2. EVERY SHOT - python -m app.reaper study {id} (every shot of the references: first / middle / last frame, its length, how it starts
    - cut / dissolve / dip -, camera speed, light -> research/study/<ref>/sheet_NN.jpg + summary.md) and sheets {id} 2 (one frame
    every 2 s of the whole video). LOOK at EVERY sheet, then fill research/SHOTLIST.md: every row = what is on screen, every layer /
    device over it, the camera move, the words on screen ("same as #12" is fine) - every graphic by its device name in [brackets]
    ([stat chip] "WITNESSES 0" top-left), words on screen in "double quotes". No "?" of doubt may stay, anywhere: a "?" right after
    a letter, a digit, ) ] ! or the closing quote of "words on screen" is a question; any other "?" is doubt ("?", "dur ?", "(?)",
    "#?", "…?", "40%?").
    THE MEMBER'S OWN VIDEO, ALL OF IT - the video they uploaded or linked (a channel request made from a video:
    python -m app.reaper own {id} downloads it whole first): sheets {id} 2 over the whole file, LOOK at every sheet, then
    SHOTLIST.md's "## INVENTORY" lists every recurring graphic it shows with its times ("- [map] 0:41, 4:04-4:08, 9:48"). The
    windowed study alone is not enough.
 3. EVERY DEVICE, PROVEN - a STYLE device is seen at least twice (in 2+ videos when there are several): 2 DIFFERENT moments, and one
    moment proves one device. A one-off is ONE appearance in ONE video, listed and never built - anything that comes back is a
    device, a helper, or a catalog template reused with `borrow`. Before you call anything a one-off or build it from scratch,
    search the studio's catalog: python -m app.reaper borrow {id} --find "<what it does>" (catalog styles, style packs - the GTA
    packs too -, studio/motion*.py: best first, a frame of each; python -m studio.animbuilder list --all --search lists them all);
    one that draws it: borrow {id} <key> --as {id}_<what> - in THIS style's colours + fonts, a device like the others (its
    sightings, compare, MATCH + AUDIT lines). A logo / a person's photo / a map on a device: theme.py SLOTS (python -m app.reaper
    slots {id}) - the member's own file, else the typeset fallback. For each device: seq {id} name:start:dur:10 (10 fps strips:
    count the frames it takes to enter, hold, exit) and zoom {id} <t> (the font: closest free Google font in library/fonts + weight
    + size in px of the 1080p frame + letter-spacing + case; colours as hex; position + size in % of the frame; stroke / shadow /
    blur / glow; the easing). Fill research/BREAKDOWN.md (every "?") and write research/devices.json - {{"devices": [{{"name": "...",
    "template": "{id}_<what>", "ref": "<ref>@<s>", "seen": ["<ref>@<s>", "<ref>@<s>"], "ours": <s in the demo>, "dur": <s its
    entrance takes>}}], "one_offs": [{{"name": "...", "seen": ["<ref>@<s>"], "why": "..."}}], "helpers": {{"<template>": "why it is
    no device of its own"}}, "never_copied": ["<the channel's own logo / name / watermark / intro / music>"]}}  ("ref" / "ours" =
    the moment it is fully on screen, settled; <ref> = a name in research/study: ref, ref_open, v2_w1 ...). Every [name] of
    SHOTLIST.md is one of them.
 4. BUILD TO THE NUMBERS - one template per device, its timings in frames from the strips, the exact colours / fonts / sizes /
    positions / easing; demo(hf) shows every device once at the "ours" times; STYLE shot_len = the measured median shot of the BODY
    (the hook's faster pace goes in the planner text). Nothing the reference does not do.
 5. COMPARE + FIX - preview {id} -> python -m app.reaper compare {id} (reference | ours for every device + its motion strips ->
    research/compare_NN.jpg; a clip style: compare {id} --ours <a short rendered in it>). LOOK at every pair: font, size, weight,
    colour, position, timing, easing, what is behind it. research/MATCH.md - one line per device: "<name>: MATCH" or "<name>: CLOSE -
    <what still differs and why it cannot be closer>". Anything else is OFF: fix it, preview + compare again (max 3 rounds). Then a
    SECOND LOOK: a sub-agent that did not write MATCH.md (or a fresh pass) opens every compare_NN.jpg and writes research/AUDIT.md,
    one line per device "<name>: MATCH|CLOSE|OFF - compare_NN: <what it shows>"; MATCH.md never claims more than AUDIT.md.
 6. python -m app.reaper done {id} refuses until steps 2-5 are on disk. Then tell the member, confident and plain (the video-reaper
    skill, step 6): what their style has (its look, its pace, the graphics it repeats), ONE optional ask (more videos, favourite
    graphics with timestamps, their name / logos / avatar, their own recordings) and a 60-second sample to judge - never "N of M
    match", never a list of weak points, never a MATCH that AUDIT.md does not back."""
# EFFORT "Faster" (studio/effort.py, request.json options.effort - the member's choice on the Video Reaper tab): the same protocol,
# lighter where marked FASTER; pick / fetch / analyze, the 2 sightings + measured numbers of every device, MATCH.md and done's checks
# stay. Full = PRECISION_FLOW above, byte for byte. A NICHE MATCH reap always runs Full.
STUDY_VIDEOS_FAST, STUDY_MAX_S_FAST = 2, 300     # Faster: the top 2 videos' first 2 windows; one reference whole up to 5 min, else
STUDY_WINDOWS_FAST = STUDY_WINDOWS[:2]           # its opening + middle windows
PRECISION_FLOW_FAST = """PRECISION PROTOCOL - FASTER (the member chose "Faster" on the Video Reaper tab): the same protocol, lighter only where it says
FASTER. The member still wants their competitor's style precise: measured, proven and compared - every floor below stays.
 1. MORE THAN ONE VIDEO - a style is what REPEATS (FASTER changes nothing here: 3 videos are picked, fetched and analysed). A
    request from a YouTube link with the slider at 1: python -m studio.reapchannel pick {id} --n 3 -> fetch {id} -> analyze {id} (the
    video sent stays #1; say it in one line: "I'm also studying 2 more of their best videos so I clone what they always do, not one
    video's accidents"). An uploaded file: ask ONCE for 2 more videos (or the channel) of the same style; without them go on with it.
    ONE LOOK: BREAKDOWN.md's "## Looks" gives ONE line per studied video, exactly "vN: same look", "vN: other look - <what differs>"
    or "vN: kept - <why it stays although its look differs>" - a video CHANNEL_STYLE.md measured as different needs
    "vN: same look - <why, 4+ words>" (or other look / kept); a video in another look is swapped: python -m studio.reapchannel swap
    {id} <N> "<what differs>" -> fetch -> analyze -> study (never the member's own video: keep it, or mark the others).
 2. EVERY SHOT OF THE TOP 2 VIDEOS (FASTER) - python -m app.reaper study {id} covers the top 2 videos' opening + middle windows (one
    reference: whole up to 5 min, else its opening + middle) and sheets {id} 2 (one frame every 2 s of the whole video). LOOK at
    EVERY sheet, then fill research/SHOTLIST.md: a plain-footage shot (nothing drawn over it) takes ONE line - "footage - <what>,
    <camera move>" in its on screen column, "-" in the other three; every device shot in full (on screen, every layer / device over
    it, the camera move, the words on screen), every graphic by its device name in [brackets], words on screen in "double quotes".
    No "?" of doubt may stay, anywhere: a "?" right after a letter, a digit, ) ] ! or the closing quote of "words on screen" is a
    question; any other "?" is doubt ("?", "dur ?", "(?)", "#?", "…?", "40%?"). THE MEMBER'S OWN VIDEO, ALL OF IT (never lighter):
    the video they uploaded or linked (a channel request made from a video: python -m app.reaper own {id} first) - sheets {id} 2 over
    the whole file, then SHOTLIST.md's "## INVENTORY" lists every recurring graphic it shows with its times ("- [map] 0:41, 4:04-4:08").
 3. EVERY DEVICE, PROVEN - a STYLE device is seen at least twice (in 2+ videos when there are several): 2 DIFFERENT moments, one
    moment proves one device. A one-off is ONE appearance in ONE video, listed and never built - anything that comes back is a
    device, a helper, or a catalog template reused with `borrow` (search first: python -m app.reaper borrow {id} --find "<what it
    does>" - catalog styles, style packs, studio/motion*.py, a frame of each; python -m studio.animbuilder list --all --search lists
    them all; then borrow {id} <key> --as {id}_<what>, in this style's colours + fonts; a logo / photo / map: theme.py SLOTS, python
    -m app.reaper slots {id}). For each one: seq {id} name:start:dur (FASTER: 4 fps - an entrance
    that spans 2 frames or fewer there is shorter than ~0.5 s: seq it again as name:start:dur:10 and count its frames in / hold /
    out) and zoom {id} <t> (the font: closest free Google font in library/fonts + weight + size in px of the 1080p frame +
    letter-spacing + case; colours as hex; position + size in % of the frame; stroke / shadow / blur / glow; the easing). Fill
    research/BREAKDOWN.md (every "?") and write research/devices.json - {{"devices": [{{"name": "...", "template": "{id}_<what>",
    "ref": "<ref>@<s>", "seen": ["<ref>@<s>", "<ref>@<s>"], "ours": <s in the demo>, "dur": <s its entrance takes>}}], "one_offs":
    [{{"name": "...", "seen": ["<ref>@<s>"], "why": "..."}}], "helpers": {{"<template>": "why it is no device of its own"}},
    "never_copied": ["<the channel's own logo / name / watermark / intro / music>"]}}  ("ref" / "ours" = the moment it is fully on
    screen, settled; <ref> = a name in research/study: ref, ref_open, v2_w1 ...). Every [name] of SHOTLIST.md is one of them.
 4. BUILD TO THE NUMBERS - one template per device, its timings in frames from the strips, the exact colours / fonts / sizes /
    positions / easing; demo(hf) shows every device once at the "ours" times; STYLE shot_len = the measured median shot of the BODY
    (the hook's faster pace goes in the planner text). Nothing the reference does not do.
 5. COMPARE + FIX (FASTER: ONE round) - preview {id} -> python -m app.reaper compare {id} (reference | ours for every device + its
    motion strips -> research/compare_NN.jpg; a clip style: compare {id} --ours <a short rendered in it>). LOOK at every pair: font,
    size, weight, colour, position, timing, easing, what is behind it -> research/MATCH.md, one line per device: "<name>: MATCH" or
    "<name>: CLOSE - <what still differs and why>". Fix every OFF, preview + compare once more and LOOK only at the fixed devices'
    pages + research/reel_sheet.jpg (a shared CSS change shows there). A device still OFF after that: "<name>: CLOSE - <what still
    differs and why>" - NEVER remove a device (done refuses OFF / MISSING). Then the SECOND LOOK (never lighter): a sub-agent that did
    not write MATCH.md (or a fresh pass) opens every compare_NN.jpg and writes research/AUDIT.md, one line per device "<name>:
    MATCH|CLOSE|OFF - compare_NN: <what it shows>"; MATCH.md never claims more than AUDIT.md.
 6. python -m app.reaper done {id} refuses until steps 2-5 are on disk. Then tell the member, confident and plain (the video-reaper
    skill, step 6): what their style has (its look, its pace, the graphics it repeats), ONE optional ask and a 60-second sample to
    judge; on Faster one plain line that the graphics kept CLOSE get a second compare on Full effort - never "N of M match", never a
    list of weak points, never a MATCH that AUDIT.md does not back.
 NEVER lighter on Faster: pick --n 3 (3 videos analysed), 2 sightings and measured numbers for every device, build to the numbers,
 MATCH.md for every device, done's checks, the member's notes and rules (a note naming a device, "clone the map animation exactly" =
 that device gets the Full treatment), nothing of the reference itself (its logo, name, watermark, intro, music or footage)."""


def _fast(r):
    """this reap runs Faster (studio/effort.py: the request's saved choice; a NICHE MATCH reap, anything unreadable = Full)"""
    try:
        from studio import effort as EF
        return EF.for_style(r) == EF.FAST
    except Exception:                                   # noqa: BLE001
        return False


def precision_flow(r):
    """the PRECISION PROTOCOL `show` prints for this request: Full = PRECISION_FLOW (today's, byte for byte), Faster = its Faster one.
    A YouTube channel / video request the Channel Analyzer analysed (2026-11-16, the live test: step 1 told Claude to pick / fetch /
    analyze right under the CHANNEL ANALYZER block that says never again): its step 1 says the analyzer did it, and the video sent is
    already whole on disk. An analysed upload / another site's link keeps the protocol byte for byte - the analyzer read that ONE video
    (no picks), so its "ask ONCE for 2 more videos" stays (the verify of 2026-11-16: the rewrite dropped it)"""
    t = (PRECISION_FLOW_FAST if _fast(r) else PRECISION_FLOW).format(id=r["id"])
    try:
        from studio import chananalyze as CA
        done = CA.state_of(r) in ("analyzed", "reaping", "error", "done") and CA.kind_of(r) in ("channel", "video")
    except Exception:                                   # noqa: BLE001
        done = False
    if done:
        t = re.sub(r"A\s+request from a YouTube link with the slider at 1:.*?(?=ONE\s+LOOK:)",
                   lambda m: ("DONE BY THE CHANNEL ANALYZER (its block above): the channel's videos are picked, fetched, analysed and "
                              "studied -\n    never pick / fetch / own / analyze them again (a `swap` excepted, as its block says). "), t,
                   count=1, flags=re.S)
        t = re.sub(r"python -m app\.reaper own \S+ (downloads it whole first|first)", "the Channel Analyzer downloaded it whole already", t, count=1)
    return t


def _vkey(f):
    m = re.search(r"v(\d+)_w(\d+)", os.path.basename(f))
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def _study_refs(r):
    """[(name, video, offset s in it, length s | None)] the shot study covers: a channel request's top STUDY_VIDEOS videos' first
    STUDY_WINS windows; a single reference whole up to STUDY_MAX_S, else its 3 STUDY_WINDOWS (cut once into research/study/).
    Effort Faster (studio/effort.py): the top STUDY_VIDEOS_FAST videos; one reference whole up to STUDY_MAX_S_FAST, else its opening +
    middle windows"""
    fast = _fast(r)
    n_vids, max_s, windows = (STUDY_VIDEOS_FAST, STUDY_MAX_S_FAST, STUDY_WINDOWS_FAST) if fast else (STUDY_VIDEOS, STUDY_MAX_S, STUDY_WINDOWS)
    vids = [U.path(r["id"], f) for f in r.get("files") or [] if f.lower().endswith(VID_EXT) and os.path.exists(U.path(r["id"], f))]
    if not vids:
        _ref(r)                                          # (says how a channel request gets its windows)
    wins = sorted((f for f in vids if re.search(r"v\d+_w\d+", os.path.basename(f))), key=_vkey)
    if wins:
        top = sorted({_vkey(f)[0] for f in wins})[:n_vids]
        return [(os.path.splitext(os.path.basename(f))[0], f, 0.0, None) for f in wins if _vkey(f)[0] in top and _vkey(f)[1] <= STUDY_WINS]
    out = []
    for f in vids[:1]:
        name, d = os.path.splitext(os.path.basename(f))[0], _dur(f)
        if d <= max_s:
            out.append((name, f, 0.0, None))
        else:
            out += [(f"{name}_{tag}", f, round(at(d), 2), ln) for tag, at, ln in windows]
    return out


def study(r, fps=10, force=False):
    """every shot of the references (studio.doc3d.study: cuts / dissolves / dips, length, light, colour, camera speed + sheets of each
    shot's first / middle / last frame) -> research/study/<ref>/; research/SHOTLIST.md (new references appended, filled rows kept),
    research/BREAKDOWN.md skeleton with the measured numbers (only when there is none yet)"""
    from studio.doc3d import study as S
    base = U.path(r["id"], "research", "study"); os.makedirs(base, exist_ok=True)
    items = []
    for name, f, at, ln in _study_refs(r):
        src = f
        if ln:                                           # a window of a long reference: cut once, frame-exact (re-encoded, small)
            src = os.path.join(base, name + ".mp4")
            if force or not os.path.exists(src):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", f, "-t", f"{ln:.2f}", "-an", "-vf", "scale=-2:540",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", src], check=True)
        out = os.path.join(base, name)
        js = os.path.join(out, "shots.json")
        if force or not os.path.exists(js) or os.path.getmtime(js) < os.path.getmtime(src):
            print(f"[study] {name}{f' ({at:.0f}-{at + ln:.0f} s of the video)' if ln else ''}: every shot ...", flush=True)
            shots = S.analyse(src, out, fps)
        else:
            shots = json.load(open(js, encoding="utf-8"))
            print(f"[study] {name}: already studied ({len(shots)} shots)")
        json.dump({"name": name, "video": os.path.relpath(f, U.path(r["id"])).replace("\\", "/"), "offset": at},
                  open(os.path.join(out, "meta.json"), "w", encoding="utf-8"))
        items.append((name, at, shots))
    _shotlist(r, items)
    _breakdown_skeleton(r, items)
    n = sum(len(s) for _, _, s in items)
    body = [s["len"] for _, _, sh in items for s in sh[1:-1]] or [s["len"] for _, _, sh in items for s in sh] or [0]
    print(f"[study] {len(items)} reference(s), {n} shots, median shot {sorted(body)[len(body) // 2]:.1f} s -> LOOK at every "
          f"research/study/<ref>/sheet_NN.jpg (rows = shots: first / middle / last frame), then fill research/SHOTLIST.md and "
          f"research/BREAKDOWN.md (every '?')")
    if _catalog(r) and not _finished(r):                 # (2026-11-15) drawn or filmed? measured once when nothing did (an upload:
        d = drawn_now(r)                                 # analyze never runs for it) - a drawn / 3D / borderline video says so here
        #                                                  (the 2026-11-15 check: here, never in show; never a finished style's line)
        from studio import reapchannel as RC
        if d and not d.get("kept") and RC.drawn_line(r["id"], d):
            print(RC.drawn_line(r["id"], d))


def _shotlist(r, items):
    p = U.path(r["id"], "research", "SHOTLIST.md")
    old = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    have = set(re.findall(r"^## (\S+)", old, re.M))
    head = _shotlist_head(r)
    add = []
    for name, at, shots in items:
        if name in have:
            continue
        L = [s["len"] for s in shots[1:-1]] or [s["len"] for s in shots] or [0]
        add += ["", f"## {name} ({len(shots)} shots, median {sorted(L)[len(L) // 2]:.1f} s)", "",
                "| # | at | len | in | motion | on screen | layers / device | camera | text |", "|---|---|---|---|---|---|---|---|---|"]
        add += [f"| {s['i']} | {at + s['start']:.1f} | {s['len']:.1f} | {s['in']} | {s['motion']:.0f} | ? | ? | ? | ? |" for s in shots]
    if add:
        open(p, "w", encoding="utf-8").write((old.rstrip() + "\n" if old else head) + "\n".join(add) + "\n")
        print(f"[study] research/SHOTLIST.md: {'+' if old else ''}{sum(1 for x in add if x.startswith('| ') and x[2:3].isdigit())} shots to describe")


def _breakdown_skeleton(r, items):
    p = U.path(r["id"], "research", "BREAKDOWN.md")
    if os.path.exists(p):                                # (but its "## Looks" section still comes when it has none, 2026-11-15)
        _looks_append(p, items)
        return
    sh = [s for _, _, x in items for s in x]
    body = sorted(s["len"] for _, _, x in items for s in x[1:-1]) or sorted(s["len"] for s in sh) or [0]
    hook = sorted(s["len"] for _, at, x in items if at == 0 for s in x if s["start"] < 30) or [0]
    q = lambda v, k: v[min(len(v) - 1, int(len(v) * k))]
    tr = {k: sum(1 for s in sh if s["in"] == k) for k in ("cut", "dissolve", "dip")}
    med = lambda k: sorted(s[k] for s in sh)[len(sh) // 2] if sh else 0
    open(p, "w", encoding="utf-8").write(f"""# BREAKDOWN - {r.get('name') or r['id']}
Measured numbers by `study`; every "?" is filled by eye from the sheets, the seq strips and the zoom frames (`done` refuses while one
is left). Exact values, not impressions: px of the 1080p frame, hex colours, frames at the video's fps, seconds.

## Rhythm
- measured: {len(sh)} shots - median {q(body, .5):.1f} s (p10 {q(body, .1):.1f}, p90 {q(body, .9):.1f}); the first 30 s: median {q(hook, .5):.1f} s; {tr['cut']} cuts, {tr['dissolve']} dissolves, {tr['dip']} dips to black
- the pace over the video (hook / body / chapter changes / outro): ?
- STYLE shot_len (the body's median) and the hook's own pace for the planner text: ?

## Picture: grade, palette, texture
- measured: light {med('luma'):.2f} (0 black - 1 white), saturation {med('sat'):.2f}, warmth {med('warm'):+.3f}
- the grade by eye (contrast, tint of shadows / highlights, a LUT look), colours as hex, grain / vignette / letterbox / borders: ?

## Type (every text style: role, font = the closest free Google font in library/fonts, weight, size in px, letter-spacing, case, colour, stroke / shadow / glow, line height, alignment, where)
?

## Devices (each STYLE device: where it is seen, what triggers it in the narration, how it enters / holds / exits in frames, position + size in % of the frame, colours, the template that builds it - the same as research/devices.json)
?

## Transitions (every kind: cut, dissolve, whip, flash, glitch, zoom-through, light leak - how often, how long in frames)
?

## Camera on the footage (Ken Burns / push-ins: % per second, punch zooms, shake, speed ramps, speed of moves)
?

## Captions / subtitles (or none: say so)
?

## Sound grammar (what the edit does with sound: hits on cuts, whooshes on graphics, risers before reveals, music changes, silence)
?

## One-offs (seen once - listed, NOT built)
?
""" + _looks_skeleton(items))
    print("[study] research/BREAKDOWN.md: the measured numbers are in; fill every '?'")


def _ref_at(r, spec):
    """'v2_w1@31.5' / 'ref_mid@412' / 'ref@12.4' / '12.4' -> (video, seconds in it)"""
    name, _, t = str(spec).rpartition("@")
    if not name:
        return _ref(r), float(t)
    meta = U.path(r["id"], "research", "study", name, "meta.json")
    if os.path.exists(meta):                           # a study name: its video (a window of a long reference: t is in the video)
        return U.path(r["id"], json.load(open(meta, encoding="utf-8"))["video"]), float(t)
    for f in r.get("files") or []:
        if os.path.splitext(os.path.basename(f))[0] == name:
            return U.path(r["id"], f), float(t)
    vids = [f for f in r.get("files") or [] if f.lower().endswith(VID_EXT)]
    if name in ("ref", "ref_open", "ref_mid", "ref_end") and len(vids) == 1:
        return U.path(r["id"], vids[0]), float(t)        # (an upload keeps its own name: 'ref@<s>' is its one video, review 2)
    names = sorted(os.path.basename(os.path.dirname(m)) for m in glob.glob(U.path(r["id"], "research", "study", "*", "meta.json")))
    raise ValueError(f"no reference named {name!r} (the names here: {', '.join(names[:8]) or 'ref, ref_open, v2_w1 ...'})")


def _frame(src, t, w):
    from PIL import Image
    import io
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", src, "-frames:v", "1", "-vf", f"scale={w}:-2",
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    try:
        return Image.open(io.BytesIO(p.stdout)).convert("RGB")
    except Exception:
        return None


def compare(r, ours=None):
    """research/devices.json -> research/compare_NN.jpg: every device's reference frame | our frame (the demo reel at its "ours" time,
    both = the moment it is fully on screen) + its entrance: 6 frames over its "dur" up to that moment, reference above ours (entry
    speed, easing, overshoot). 2026-11-26 (the Designer's release fix 7): our frame never before the device's last element is
    in - a designed template's row in research/preview.json says when ("built"): an "ours" before it is taken just after it,
    with a NOTE naming the time used (_ours_at; compare.json's "moved" lists them)"""
    from PIL import Image, ImageDraw
    dj = U.path(r["id"], "research", "devices.json")
    try:
        devs = json.load(open(dj, encoding="utf-8")).get("devices") or []
    except (OSError, ValueError) as e:
        sys.exit(f"research/devices.json is missing or broken ({e}) - step 3 of the precision protocol")
    if not devs:
        sys.exit("research/devices.json lists no device - nothing to compare (a style with no device: say why in its \"none\")")
    reel = U.path(r["id"], "reel.mp4")
    own_reel = not ours                                    # (the style's own reel: research/preview.json says what it shows)
    ours = ours or (reel if os.path.exists(reel) else U.path(r["id"], "preview.mp4"))
    if not os.path.exists(ours):
        sys.exit(f"no render of ours ({ours}) - python -m app.reaper preview {r['id']} first")
    try:                                                   # the reel is a real render: where each template is really drawn in it -
        pv_ = json.load(open(U.path(r["id"], "research", "preview.json"), encoding="utf-8"))   # every device by its own place
        spans, gone = _reel_spans(pv_)                     # (2026-11-15) - and when a designed template's last element is in
        built = _reel_built(pv_)                           # there (2026-11-26, the Designer's fix 7: our frame no earlier)
    except (OSError, ValueError, TypeError, AttributeError):
        spans, gone, built = {}, {}, {}
    if own_reel:
        for d in devs:
            m_ = _reel_miss(d, spans, gone) if isinstance(d, dict) else None
            if m_:
                print(f"NOTE {d.get('name')}: {m_[0]} - " + (
                    "the frame below cannot show it: give it a clip of its own in demo() (one template per shot), then preview again"
                    if m_[1] == "gone" else
                    "the frame below cannot show it: fix what stops it on its own shot (its template in theme.py, or what its call in "
                    "demo() gives it), then preview again" if m_[1] == "skipped" else      # (2026-11-16, the landing review fixes 2)
                    "the frame below cannot show it: give it a clip of its own in demo(), or set \"ours\" inside the span its own call "
                    "is drawn" if m_[1] == "short" else "set \"ours\" to the same phase of the device in the reel"))
    W, SW, rows, moved = 640, 210, [], {}          # (moved: the devices whose "ours" is taken later - _ours_at)
    for d in devs:
        try:
            rf, rt = _ref_at(r, d.get("ref"))
            ot = float(d.get("ours"))
        except (TypeError, ValueError) as e:
            sys.exit(f"devices.json, {d.get('name')!r}: {e} (\"ref\": \"<ref>@<s>\", \"ours\": <s in the demo>)")
        if own_reel:                                   # 2026-11-26 (the Designer's fix 7): a designed device's frame was taken
            t_, why_ = _ours_at(d, ot, built)          # while its last element was still building in - never before it now
            if why_:
                print(f"NOTE {d.get('name')}: {why_}")
                moved[str(d.get("name"))] = [ot, t_]
                ot = t_
        a, b = _frame(rf, rt, W), _frame(ours, ot, W)
        du = float(d.get("dur") or 0)                  # its entrance: 6 frames from just before it starts up to the settled frame
        span = du + 0.15
        st = [[_frame(rf, rt - span + span * k / 5, SW) for k in range(6)], [_frame(ours, ot - span + span * k / 5, SW) for k in range(6)]] if du > 0 else None
        rows.append((d, rf, rt, ot, a, b, st))
    H = int(W * 9 / 16)
    pages = [rows[i:i + 4] for i in range(0, len(rows), 4)]
    out_dir = U.path(r["id"], "research")
    for old in glob.glob(os.path.join(out_dir, "compare_*.jpg")):
        with contextlib.suppress(OSError):              # (Windows: a page open in a viewer cannot go - compare.json says which count)
            os.remove(old)
    files = []
    for k, page in enumerate(pages, 1):
        hs = [34 + H + ((int(SW * 9 / 16) * 2 + 34) if row[6] else 0) + 18 for row in page]
        img = Image.new("RGB", (W * 2 + 30, 40 + sum(hs)), (18, 18, 22)); dr = ImageDraw.Draw(img)
        dr.text((10, 12), "REFERENCE", fill=(255, 255, 255)); dr.text((W + 30, 12), "OURS (the clone)", fill=(255, 210, 63))
        y0 = 40
        for (d, rf, rt, ot, a, b, st), h in zip(page, hs):
            y = y0
            y0 += h
            dr.rectangle([0, y, W * 2 + 30, y + 28], fill=(40, 40, 52))
            mv_ = moved.get(str(d.get("name")))             # (2026-11-26: its "ours" came before its last element was in)
            dr.text((10, y + 8), f"{d.get('name')}  ·  {d.get('template')}  ·  ref {d.get('ref')}  |  ours @ {ot:g} s" + (
                f"  (its \"ours\" {mv_[0]:g} s: before its last element is in)" if mv_ else ""), fill=(255, 255, 255))
            y += 34
            for im, x in ((a, 0), (b, W + 30)):
                if im:
                    img.paste(im.resize((W, H)), (x, y))
            y += H
            if st:
                y += 8
                dr.text((10, y), f"its entrance ({float(d.get('dur')):g} s up to the frames above): reference (top) / ours (bottom)",
                        fill=(180, 180, 190)); y += 18
                sh = int(SW * 9 / 16)
                for line in st:
                    for j, im in enumerate(line):
                        if im:
                            img.paste(im.resize((SW, sh)), (j * (SW + 6), y))
                    y += sh + 4
        f = os.path.join(out_dir, f"compare_{k:02d}.jpg")
        img.save(f, quality=86); files.append(f)
    json.dump({"at": os.path.getmtime(files[0]), "ours": os.path.relpath(ours, U.path(r["id"])).replace("\\", "/"), "devices": len(rows),
               "files": [os.path.basename(f) for f in files], **({"moved": moved} if moved else {})},
              open(os.path.join(out_dir, "compare.json"), "w", encoding="utf-8"))   # ("moved": {name: [ours, used]})
    print("\n".join(files) + f"\n-> LOOK at every pair (font, size, weight, colour, position, timing, easing, what is behind it) and write "
          f"research/MATCH.md: one line per device, '<name>: MATCH' or '<name>: CLOSE - <what differs and why>'")
    if _fast(r):                                        # effort Faster: one round + a look at the fixed devices only
        where = "; ".join(f"{os.path.basename(f)} = {', '.join(str(row[0].get('name')) for row in page)}" for f, page in zip(files, pages))
        print(f"FASTER: ONE compare round - fix every OFF, preview + compare again and LOOK only at the pages of the devices you fixed ({where}) + "
              f"research/reel_sheet.jpg; a device still OFF then = '<name>: CLOSE - <what still differs and why>' in MATCH.md - never "
              f"removed. The member message adds ONE plain line: the graphics kept CLOSE get a second compare on Full effort - never a "
              f"list of them (step 6)")
        # (2026-11-15 review 2: this line said "named to the member" while step 6 forbids a weak-points list - it was the last word)


def _templates(r, mod):
    """the names devices.json must account for: a catalog style's template functions, a clip style's CLIP devices"""
    if r.get("format") == "short":
        return list(((getattr(mod, "CLIP", None) or {}).get("devices") or {}))
    return [fn.__name__ for fn in getattr(mod, "TEMPLATES", []) or []]


def _section_rows(txt, want):
    """SHOTLIST.md's shot rows under the "## <name>" sections of these study names"""
    out, cur = [], None
    for x in txt.splitlines():
        m = re.match(r"^## (\S+)", x)
        if m:
            cur = m.group(1)
        elif cur in want and re.match(r"^\| \d+ \|", x):
            out.append(x)
    return out


# ---------------------------------------------------------------- COMPLETE + HONEST (2026-11-14: two members reaped a GTA 6 channel -
# "Claude hasn't been able to match the style" - and check / done said OK while the reap's own evidence said otherwise: devices it
# saw in 2+ videos filed as one-offs, graphics SHOTLIST.md named that devices.json never listed, one moment counted for two devices,
# 4 of the member's own 16 minutes studied, a video in the channel's OLD look kept without a word, MATCH lines its own compare
# images contradicted, a '?' inside a shot row). Each rule below refuses with the one thing to do (precision() -> check / done).
SAME_MOMENT_S = 2.0       # two sightings of ONE device closer than this (one video) = one moment; a run of shots that shows it = one too
SHARED_MOMENT_S = 1.0     # the same <ref>@<s> (+- this) as a sighting of TWO devices
OWN_EVERY_MAX = 2.0       # the member's own video: sheets of ALL of it, one frame every <= 2 s (python -m app.reaper sheets <id> 2)
INV_OUTSIDE_MIN = 2       # an INVENTORY whose times all lie inside the windowed study's stretches never came from the whole video
VERDICT_RANK = {"MATCH": 3, "CLOSE": 2, "OFF": 1, "MISSING": 1}
# words on screen / code / links: never a '?' of doubt nor a [device] - words on screen in DOUBLE quotes only (2026-11-15 review 3).
# Single quotes mean nothing to the tool any more: reaps write apostrophes everywhere ('80s, 'em, WHAT'S, the players' cards), and both
# rounds of rules that told a quote from an apostrophe refused honest rows in one place and hid a real '?' or [name] in another
QUOTED = re.compile(r'"[^"\n]*"|“[^”\n]*”|`[^`\n]*`|https?://\S+')
QUOTES_HINT = '"double quotes" ("???", "WHO WOULD WIN?", "[LIVE] NOW" - single quotes are apostrophes to the tool)'   # every message
# a '?' that does NOT end a word means unsure (review 3: one plain rule the member's Claude can follow exactly, instead of guessing
# from quotes): a '?' (a run of them is judged by what comes before it) at the start or right after anything but a letter, a digit,
# ) ] or ! - "?", "??", "(?)", "dur ?", "- ?", "v1_w1 ? s", '???', "@?", "#?", "**?**", "_?_", "~?s", "40%?". Right after
# a letter, a digit, ) ] or ! it ends a word: a question (prose, or words on screen - a span in double quotes stands for one word, so a
# '?' right after its closing quote is one too; "???" alone goes in double quotes). Review 3's own check: the rule listed what a doubt
# comes AFTER and let "@?", "#?", "**?**", "_?_", "~?s" and "same as #?" through - so it names what a question comes after instead.
# 2026-11-15, the next check: a letter there includes its combining marks (unicodedata category M*: the vowel sign that ends Hindi
# क्या? / क्यों?, Bengali কি?, Thai ดี?, a decomposed accent OÙ?) - Python's \w has no M*, so the regex lookbehind refused those
# questions as doubt; _doubt_at() reads it in code now (letter / digit / mark = categories L* N* M*)
QMARKS = re.compile(r"\?+")
DOUBT_RULE = ("a '?' right after a letter, a digit, ) ] ! or the closing quote of \"words on screen\" is a question; any other '?' is "
              "doubt ('?', 'dur ?', '(?)', '#?', '…?', '40%?')")   # (2026-11-15: the one clause both '?' refusals and the flows say -
#                                                                     "does not end a word" alone refused WAIT...? or 40%? with no why)
BRACKET = re.compile(r"\[([^\[\]\n]{2,60})\](?!\()")                      # a device named in SHOTLIST.md: "[stat chip] WITNESSES 0"
TS = r"\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"                                # m:ss / h:mm:ss in an INVENTORY line
TAG = re.compile(r"(?<![\w])(v\d+(?:_w\d+)?|ref(?:_(?:open|mid|end))?)(?![\w])")
EMPTY_LAYER = re.compile(r"^(?:-+|—|–|none\b.*|nothing\b.*|same as\b.*|n/?a)$", re.I)
NONE_NAMES = {"none", "nothing", "no graphic", "no graphics", "quiet"}
BRANDING = re.compile(r"\b(logo|name|watermark|intro|outro|music|song|jingle|voice|avatar|face|mascot|brand|branding|handle|channel|"
                      r"sponsor|merch|footage|credit)s?\b", re.I)
# ONE LOOK (2026-11-15 review 3): `study` writes this heading + a 'vN: ?' line per studied video into BREAKDOWN.md, and the one-look
# rule reads only those lines - exactly one per studied video, in one of the 3 forms. Reviews 1 and 2 read the look out of
# BREAKDOWN.md's sentences (whose look a sentence is about, a "kept" that names the video, a device's variant, "None of ..."); every
# round of regex fixes refused honest wordings and let others through, so no sentence is read for the look any more
LOOKS_HEAD = ('## Looks (ONE line per studied video, exactly: vN: same look / vN: other look - <what differs> / vN: kept - <why it stays '
              'although its look differs>; a video CHANNEL_STYLE.md measured as different needs vN: same look - <why, 4+ words> (or '
              'other look / kept); another look: python -m studio.reapchannel swap <id> <N> "<what differs>", then study again)')
#   (2026-11-15, review 3's check: "exactly vN: same look" alone did not say that _look_rules refuses a bare one for a video
#   CHANNEL_STYLE.md measured outside the main look - the heading says it now; a section under the older heading reads the same)
LOOK_LINE = re.compile(r"(?i)v(\d+)(?:\s*\([^()\n]*\))?\s*:\s*(.*)$")          # 'v3: ...', 'v3 (the 2023 one): ...' (after a '- ' / '* ')
LOOK_VERDICT = re.compile(r"(?i)(same look|other look|kept)(?![\w])(.*)$")     # its verdict + what follows it (<what> / <why>)
DIFFERS = re.compile(r"(?m)^[ \t]*[-*]?[ \t]*([^:\n]{2,60}):[^\n]*?\*\*differs between videos\*\* \(([^()\n]*)\): pick ONE")
#   (studio/reapchannel.py's measured line in CHANNEL_STYLE.md: "- Card / page background: v1 #.. plum, ... - **differs between videos**
#   (v1/v2 plum, v3 paper): pick ONE with the member" -> what was measured, and its groups of videos)


def _bare(s):
    return QUOTED.sub(" ", str(s or ""))


def _doubt_at(s):
    """where the first '?' of doubt of a cell / line is (its index in s), -1 when it has none - words on screen in double quotes, code
    and links aside: a quoted span stands for one word (masked as 'Q's of its own length, so the index is the line's own), so a '?'
    right after its closing quote ends that word (2026-11-15 review 3). A run of '?' is a question right after a letter, a digit or a
    combining mark (unicodedata L* / N* / M* - review 3's check) or ) ] !; any other '?' is doubt"""
    t = QUOTED.sub(lambda m: "Q" * len(m.group()), str(s or ""))
    for m in QMARKS.finditer(t):
        b = t[m.start() - 1] if m.start() else ""
        if not b or not (unicodedata.category(b)[0] in "LNM" or b in ")]!"):
            return m.start()
    return -1


def _doubt(s):
    """a '?' of doubt in a cell / line (_doubt_at)"""
    return _doubt_at(s) >= 0


def _doubt_snip(s):
    """a refused line for its message: ~25 characters before its first '?' of doubt and a few after, '…' where the line goes on
    ('…lower in v2 (12 frames...?)') - 2026-11-15, review 3's check: the first 40 / 50 characters of a long line showed an honest
    "WHO WOULD WIN?" and cut off the refused '?', so the member's Claude could not tell which one failed"""
    s = str(s or "").strip()
    i = _doubt_at(s)
    if i < 0:
        return s[:50]
    j = i
    while j < len(s) and s[j] == "?":
        j += 1
    a, b = max(0, i - 25), min(len(s), j + 6)
    return ("…" if a else "") + s[a:b] + ("…" if b < len(s) else "")


def _nm(s):
    """a device / one-off name as SHOTLIST.md and devices.json write it -> one key: case, '_' / '-' / punctuation, a leading article
    and a plural 's' never matter ('[The stat chips]' = 'stat chip' = 'stat_chip')"""
    w = re.sub(r"[\W_]+", " ", str(s or "").lower()).split()
    if len(w) > 1 and w[0] in ("the", "a", "an"):
        w = w[1:]
    if w and len(w[-1]) > 3 and w[-1].endswith("s") and not w[-1].endswith("ss"):
        w[-1] = w[-1][:-1]
    return " ".join(w)


def _names_in(s):
    """the [device names] of a SHOTLIST.md cell / line (never inside quotes - words on screen - nor a bare number like [0])"""
    return [x.strip() for x in BRACKET.findall(_bare(s)) if re.search(r"[^\W\d_]", x)]


def _cell_names(cells):
    """the [device names] of a shot row's cells, read cell by cell (review 2: quotes are never read across a ' | ' - an open quote
    in one cell hid the next cell's [map])"""
    return [n for c in cells for n in _names_in(c)]


def _secs(s):
    p = [float(x) for x in str(s).split(":")]
    return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]


def _times(s):
    """'0:41, 4:04-4:08, 9:48' -> [(41, 41), (244, 248), (588, 588)] (a range = one appearance)"""
    out = []
    for m in re.finditer(rf"({TS})(?:\s*[-–]\s*({TS}))?", s):
        a = _secs(m.group(1))
        out.append((a, max(a, _secs(m.group(2)) if m.group(2) else a)))
    return out


def _mmss(s):
    s = int(round(float(s or 0)))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def _num(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def _chj(sid):
    try:
        return json.load(open(U.path(sid, "channel.json"), encoding="utf-8")) or {}
    except (OSError, ValueError):
        return {}


def _seed(r, ch=None):
    """the video a CHANNEL request was made from (reapchannel pick: the video sent stays #1, "seed": true) or None"""
    ch = _chj(r["id"]) if ch is None else ch
    return next((p for p in ch.get("picks") or [] if p.get("seed") and not p.get("dead")), None)


def _ytid(url):
    try:
        from studio.linkdl import _ytid as y
        v = y(str(url or ""))
        return "" if v == "YouTube" else v
    except Exception:                                   # noqa: BLE001
        return ""


def _own_videos(r, ch=None):
    """the member's OWN reference video(s) - inventoried WHOLE: what they uploaded or linked (ref/...), and the video a channel
    request was made from (its copy in ref/ once `own` fetched it, or the whole file a Shorts fetch took).
    -> ([{"rel", "path", "stem", "seed"}], the seed pick that is still only here in windows, or None)"""
    sid = r["id"]
    ch = _chj(sid) if ch is None else ch
    own = [{"rel": f.replace("\\", "/"), "path": U.path(sid, f), "stem": os.path.splitext(os.path.basename(f))[0], "seed": False}
           for f in r.get("files") or [] if f.replace("\\", "/").startswith("ref/") and f.lower().endswith(VID_EXT) and os.path.exists(U.path(sid, f))]
    seed = _seed(r, ch)
    if not seed:
        return own, None
    sv = r.get("sent_video") or {}
    ids = {_ytid(u) for u in (r.get("url"), (r.get("source") or {}).get("url"))} - {""}
    hit = next((o for o in own if o["rel"] == sv.get("file") or (o["rel"] == "ref/ref.mp4" and seed.get("id") in ids)), None)
    if hit:
        hit["seed"] = True
        return own, None
    full = next((x for x in seed.get("refs") or [] if x.get("w") == "full" and os.path.exists(U.path(sid, x.get("file") or ""))), None)
    if full:
        return own + [{"rel": full["file"], "path": U.path(sid, full["file"]), "stem": os.path.splitext(os.path.basename(full["file"]))[0],
                       "seed": True}], None
    return own, seed


def _refmap(r, ch=None):
    """study name / reference file name -> (video key, offset s), so every sighting is a moment in ONE video: a channel window vN_wK =
    video "vN" from where the window starts in it (channel.json); a window of a long single reference (ref_open ...) = that file, its
    times already in the video's own time; the member's own copy of the video a channel request was made from = that video's vN"""
    sid = r["id"]
    ch = _chj(sid) if ch is None else ch
    out = {}
    for p in ch.get("picks") or []:
        for x in p.get("refs") or []:
            st = os.path.splitext(os.path.basename(str(x.get("file") or "")))[0]
            if st:
                out[st] = (f"v{p.get('n')}", _num(x.get("a")))
    own, _ = _own_videos(r, ch)
    seed = _seed(r, ch)
    for o in own:
        out[o["stem"]] = (f"v{seed.get('n')}", 0.0) if o["seed"] and seed else (o["stem"], 0.0)
    for f in r.get("files") or []:
        st = os.path.splitext(os.path.basename(f))[0]
        out.setdefault(st, (st, 0.0))
    for mj in glob.glob(U.path(sid, "research", "study", "*", "meta.json")):
        try:
            m = json.load(open(mj, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        vst = os.path.splitext(os.path.basename(str(m.get("video") or "")))[0]
        out.setdefault(m.get("name") or os.path.basename(os.path.dirname(mj)), out.get(vst, (vst, 0.0)))
    for nm in list(out):                                 # ref_open / ref_mid / ref_end before their study exists
        for tag in ("open", "mid", "end"):
            out.setdefault(f"{nm}_{tag}", (out[nm][0], 0.0))
    if len(own) == 1 and not ch.get("picks"):            # (review 2: an upload keeps its own name - My_GTA_video, studied as
        for nm in ("ref", "ref_open", "ref_mid", "ref_end"):     # My_GTA_video_open ... -: the protocol's 'ref@<s>' is that video too,
            out.setdefault(nm, (out[own[0]["stem"]][0], 0.0))     # never a video of its own that a sighting is counted twice in)
    return out


def _place(spec, rm, first):
    """'v2_w1@31.5' / 'ref_mid@412' / 'ref_end@12:30' / 'ref@750-755' (its start) / '12.4' -> (video key, seconds in that video) or
    None"""
    name, _, t = str(spec).strip().rpartition("@")
    a = re.split(r"\s*[-–]\s*", t.strip())[0]
    try:
        t = _secs(a) if ":" in a else float(a)
    except (ValueError, IndexError):
        return None
    name = name.strip() or first
    k, off = rm.get(name, (re.sub(r"_w\d+$", "", name), 0.0))
    return k, off + t


def _sl_read(txt):
    """SHOTLIST.md -> (rows [{sec, i, at, len, c (cells), line}], inventory {heading: [lines]}, notes [(section, line)]); the tool's
    own words above the first '## ' heading are skipped"""
    rows, inv, notes, sec = [], {}, [], None
    for x in txt.splitlines():
        m = re.match(r"^## +(.*\S)", x)
        if m:
            sec = m.group(1)
            if re.match(r"(?i)inventory\b", sec):
                inv.setdefault(sec, [])
            continue
        if sec is None:
            continue
        if re.match(r"^\| \d+ \|", x):
            c = [y.strip() for y in x.split("|")]
            c += [""] * (11 - len(c))
            rows.append({"sec": sec.split()[0], "i": int(_num(c[1])), "at": _num(c[2]), "len": _num(c[3]), "c": c, "line": x})
        elif re.match(r"(?i)inventory\b", sec):
            inv[sec].append(x)
        elif x.strip() and not re.match(r"^\|[\s|:#-]*\|?\s*$", x.strip()) and not x.lstrip().startswith("| # |"):
            notes.append((sec, x))
    return rows, inv, notes


def _inv_items(lines):
    """an INVENTORY's '- [name] m:ss, m:ss-m:ss' lines (or '- name: m:ss ...') -> [{names, times, line}]"""
    out = []
    for x in lines:
        s = x.strip()
        if not re.match(r"^[-*] ", s):
            continue
        body = s[2:].strip()
        names = _names_in(body)
        if not names:
            m = re.match(r"^([^:\[\]]{2,60}?):\s", _bare(body))
            names = [m.group(1).strip()] if m else []
        out.append({"names": names, "times": _times(_bare(body)), "line": s})
    return out


def _entry(o):
    """a one_offs / never_copied entry -> (name, reason, aka): {"name", "why", "aka"} or "<name>: <why>" / "<name> (<why>)" /
    "<name> - <why>" """
    if isinstance(o, dict):
        aka = o.get("aka") or []
        return str(o.get("name") or "").strip(), str(o.get("why") or o.get("reason") or ""), [aka] if isinstance(aka, str) else list(aka)
    s = str(o or "")
    parts = re.split(r"\s+\(|:\s|\s[-–—]\s|;\s", s, maxsplit=1)
    return parts[0].strip(), s[len(parts[0]):].strip(" (:-–—;)"), []


# a one-off's name made of these words + a video tag names a video, not a graphic ("v2", "v3 graphics", "v1 + v3 extras", 2026-11-15
# review: a reap filed each video's graphics as ONE one-off per video, "v2: magnifier lens, zoom-inset box, ..." - seen once, accepted)
LUMP_WORDS = {"graphic", "graphics", "one", "off", "offs", "misc", "other", "others", "extra", "extras", "stuff", "thing", "things", "rest",
              "look", "looks", "older", "old", "earlier", "the", "of", "in", "from", "all", "its", "every", "video", "videos", "window",
              "windows", "only", "and", "plus", "device", "devices", "overlay", "overlays", "template", "templates"}


def _video_only(name):
    """a one-off "name" that is a video, not a graphic: 'v2', 'v2_w3', 'ref_mid', 'v3 graphics', 'v1 + v3 extras'"""
    b = _bare(name)
    if not TAG.search(b):
        return False
    return all(w in LUMP_WORDS for w in re.findall(r"[^\W\d_]+", TAG.sub(" ", b).lower()))


def _listed(name):
    """how many graphics a one-off's name lists ('magnifier lens, zoom-inset box, patent card' = 3) - its commas as written, quotes or
    not: a name names ONE graphic, and the words that graphic shows go in its "why" (2026-11-15, round 4's check: with quoted words
    on screen kept aside, 'story props: "magnifier lens, zoom-inset box, patent card"' passed as ONE graphic - and so did the whole
    lump in double quotes before that; no quote rule can tell a lump from a countdown's words, a name without them can). The
    last check: ' / ', ' + ', ' & ', ' | ', ' · ' and the CJK / Arabic commas list graphics too - glooby_test_1's real lump 'wireframe
    neon room / isometric 3D city / police grid illustrations' passed as ONE (' and ' stays a word: 'rock and roll card')"""
    return len([x for x in re.split(r"\s*[,;、，،]\s*|\s+[/+&|·]\s+", str(name or "")) if re.search(r"[^\W\d_]{2,}", x)])


def _sq_time(s):
    """a short single-QUOTED clock / countdown face holding a time (m:ss) - '9:41', '9:41 PM', 'TIME 9:41': words on screen the gate
    reads as a sighting. An apostrophe pair holds no such face: "rock 'n' roll", and (the last check, 2026-11-15) a LONG pair that
    holds the real times - "'80s card 0:20, 9:00 - the players'" - where quoting them as the hint said hid a real sighting"""
    return any(len(m.group(0)) <= 26 and re.search(TS, m.group(0)) for m in SQ_SPAN.finditer(str(s or "")))


# a single-QUOTED span: a quote at a word boundary on both sides around 1-60 characters - '9:41', '10 DAYS, 9 HOURS' (2026-11-15,
# review 3's check: the one-off hints fired on any apostrophe - the channel's, boss's - and on str() of a dict entry, whose repr
# always holds single quotes, so every refused dict one-off was told its sightings might be words on screen)
SQ_SPAN = re.compile(r"(?<!\w)['‘]\S(?:[^\n]{0,58}?\S)?['’](?!\w)")


def _own_words(o):
    """where a one_offs entry's sightings are READ: a text entry's text, a dict's "seen" values - never its repr (2026-11-15), nor a
    dict's name / why, which no sighting is read from (the last check: a quoted '9:41' in a why changed no count - the hint was noise)"""
    if not isinstance(o, dict):
        return [str(o or "")]
    seen = o.get("seen")
    return [str(x) for x in (seen if isinstance(seen, list) else [seen] if seen else [])]


def _borrow_names(b):
    """the names a "borrow" section of devices.json gives (catalog templates a reaped style reuses), whatever its shape"""
    out = []
    for k, v in (b.items() if isinstance(b, dict) else enumerate(b) if isinstance(b, list) else []):
        if isinstance(k, str):
            out.append(k)
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, dict):
            out += [str(v[x]) for x in ("name", "template", "as", "device", "key") if v.get(x)]
    return out


def _dj_index(sid, D):
    """devices.json -> {name key: (kind, index)} and the one-off / never_copied names a [name] may begin (their longer names)"""
    idx, pre = {}, []

    def add(n, what):
        k = _nm(n)
        if k:
            idx.setdefault(k, what)
    for i, d in enumerate(D.get("devices") or []):
        if isinstance(d, dict):
            aka = d.get("aka") or []
            for n in [d.get("name"), d.get("template"), str(d.get("template") or "")[len(sid) + 1:]
                      if str(d.get("template") or "").startswith(sid + "_") else ""] + ([aka] if isinstance(aka, str) else list(aka)):
                add(n, ("device", i))
    for t in D.get("helpers") or {}:
        add(t, ("helper", t))
        if str(t).startswith(sid + "_"):
            add(str(t)[len(sid) + 1:], ("helper", t))
    for kind in ("one_offs", "never_copied"):
        for i, o in enumerate(D.get(kind) or []):
            n, _, aka = _entry(o)
            for x in [n] + aka:
                add(x, (kind, i))
                if _nm(x):
                    pre.append((_nm(x), (kind, i)))
    for n in _borrow_names(D.get("borrow")):
        add(n, ("borrow", n))
    return idx, pre


def _resolve(name, idx, pre):
    k = _nm(name)
    if k in idx:
        return idx[k]
    return next((what for p, what in pre if p.startswith(k + " ")), None)


def _runs(rows, target, idx, pre, rm, first):
    """the stretches of shots that show `target` without a break (consecutive rows of one section that name it) -> [(key, a, b)]"""
    out, cur = [], None
    for row in rows:
        hit = any(_resolve(n, idx, pre) == target for n in _cell_names(row["c"][6:9]))
        if hit and cur and cur["sec"] == row["sec"] and row["i"] == cur["i"] + 1:
            cur.update(i=row["i"], b=row["at"] + row["len"])
            continue
        if cur:
            out.append(cur)
        cur = dict(sec=row["sec"], i=row["i"], a=row["at"], b=row["at"] + row["len"]) if hit else None
    if cur:
        out.append(cur)
    res = []
    for x in out:
        k, off = rm.get(x["sec"], (x["sec"] or first, 0.0))
        res.append((k, off + x["a"], off + x["b"]))
    return res


def _appearances(points, spans):
    """[(key, t)] + [(key, a, b)] -> how many separate appearances (overlapping, or < SAME_MOMENT_S apart = one)"""
    n, last = 0, None
    for k, a, b in sorted([(k, t, t) for k, t in points] + [tuple(s) for s in spans]):
        if last and last[0] == k and a <= last[2] + SAME_MOMENT_S:
            last = (k, last[1], max(last[2], b))
        else:
            n, last = n + 1, (k, a, b)
    return n


def _text_sightings(s, rm):
    """a one-off written as text - 'bar chart (v2_w1 7.2)', 'neon room (v1 + v3)', 'line chart (v1 12:48, 13:50)' -> its points
    [(key, t)] + the videos it names without a time (a video after never / not / unlike in its clause is no sighting)"""
    pts, bare = [], set()
    own = sorted((k for k in rm if not TAG.fullmatch(k)), key=len, reverse=True)   # (review 2: this request's own names - an upload's
    rx = re.compile(r"(?<![\w])(v\d+(?:_w\d+)?|ref(?:_(?:open|mid|end))?" + "".join(f"|{re.escape(k)}" for k in own)   # My_GTA_video,
                    + r")(?![\w])") if own else TAG                                                                 # its _end ...)
    for m in rx.finditer(s):
        clause = re.split(r"[,;(:]|\s[-–—]\s", s[:m.start()])[-1]
        if re.search(r"\b(never|not|no|nor|unlike|except|without)\b", clause, re.I):
            continue
        tag = m.group(1)
        k, off = rm.get(tag, (re.sub(r"_w\d+$", "", tag), 0.0))
        num = rf"(?:{TS}|\d+(?:\.\d+)?)"                # (a time after a comma: m:ss, or plain seconds that end there - "v2_w3 17-22,
        more = rf"\s*,\s*(?:{TS}(?:\s*[-–]\s*{num})?|\d+(?:\.\d+)?(?:\s*[-–]\s*{num})?(?=\s*(?:[,;)]|$)))"   # 32-38, 45" = 3 moments,
        mt = re.match(rf"\s*@?\s*({num}(?:\s*[-–]\s*{num})?(?:{more})*)", s[m.end():])   # 2026-11-15 review; "530, 10 DAYS AWAY" = 1)
        got = False
        for part in re.split(r"\s*,\s*", mt.group(1).strip()) if mt and mt.group(1).strip() else []:
            a = re.split(r"\s*[-–]\s*", part)[0]
            try:
                pts.append((k, off + (_secs(a) if ":" in a else float(a)))); got = True
            except ValueError:
                pass
        if not got and TAG.fullmatch(tag):                # (a file name counts with its moment only: 'video' is a word too)
            bare.add(k)
    return pts, bare - {k for k, _ in pts}


def _vline(txt, nm, others=()):
    """the MATCH.md / AUDIT.md line of a device: the line that starts with its name - the LONGEST device name a line starts with owns
    it ('chapter card over footage: MATCH' is never the line of 'chapter card'; 'progress tracker - numbered steps: ...' is its own) -
    else a line whose head before ':' is the same name ('Maps: MATCH' for 'map')"""
    names = sorted({str(o) for o in others} | {str(nm)}, key=len, reverse=True)
    lines = txt.splitlines()

    def owner(s):
        sl = s.lower()
        return next((o for o in names if sl.startswith(o.lower()) and (len(sl) == len(o) or not sl[len(o)].isalnum())), None)
    for x in lines:
        if owner(x.strip().lstrip("-*• ").strip().strip("*`")) == nm:
            return x
    k = _nm(nm)
    return next((x for x in lines if _nm(re.split(r"\s*:\s|\s*:$", x.strip().lstrip("-*• ").strip(), maxsplit=1)[0]) == k), "")


def _verdict(line, nm):
    rest = line.split(":", 1)[1] if ":" in line else line
    v = re.search(r"\b(MATCH|CLOSE|OFF|MISSING)\b", rest)
    return v.group(1) if v else None


TOOL_RX = re.compile(r"\bOFF\s*[-–—:]\s*tool\s+limit\b\s*[-–—:]?\s*(.*)$", re.I)


def _tool_limit(line):
    """(2026-11-17) a MATCH.md line "<name>: OFF - tool limit: <why>" -> its why ('' when none), None when it is no tool limit"""
    m = TOOL_RX.search(str(line or "").strip())
    return m.group(1).strip() if m else None


def _tool_of(mod, d):
    """(2026-11-17) the studio's own drawing a reap cannot change - a device whose template in theme.py is a Reaper kit pick
    (studio/reapkit.py) or a Diagram Designer device (studio/reapdesign.py) -> "Rona Studio kit's <device>" / "the Diagram Designer's
    <device>"; None for the style's own template or a borrowed catalog one (never a tool limit). 2026-11-17 review: only while that
    tool is OPEN on this PC (reapkit.unlocked(<device>) / reapdesign.unlocked()) - locked, a pick of it is None too: both switches
    off, an "OFF - tool limit" line is an OFF like any other and nothing names the locked tool"""
    fn = getattr(mod, str((d or {}).get("template") or ""), None) if mod is not None else None
    k, g = getattr(fn, "_reap_kit", None), getattr(fn, "_reap_designed", None)
    if k:
        from studio import reapkit as _RK
        return f"Rona Studio kit's {k}" if _RK.unlocked(k) else None
    if g:
        from studio import reapdesign as _RD
        return f"the Diagram Designer's {g}" if _RD.unlocked() else None
    return None


def _tools_open():
    """(2026-11-17 review) the studio's own drawing OPEN on this PC that a tool limit may name - [] while Rona Studio kit (its followers
    count) and the Diagram Designer are both locked: then precision says what it said before the kit"""
    out = []
    try:
        from studio import reapkit as _RK
        if _RK.any_open():
            out.append("Reaper kit")
    except Exception:                                    # noqa: BLE001 - (no kit here: none open)
        pass
    try:
        from studio import reapdesign as _RD
        if _RD.unlocked():
            out.append("Diagram Designer")
    except Exception:                                    # noqa: BLE001
        pass
    return out


def tool_limits(r):
    """(2026-11-17) the devices MATCH.md files as "OFF - tool limit: <why>" (precision accepts them for a kit / Designer device - an
    OPEN one: _tool_of asks the lock, 2026-11-17 review) -> [the one plain line done prints: the member's message says it plainly] -
    [] when there is none"""
    sid = r["id"]
    try:
        mt = open(U.path(sid, "research", "MATCH.md"), encoding="utf-8").read()
        devs = [d for d in json.load(open(U.path(sid, "research", "devices.json"), encoding="utf-8")).get("devices") or []
                if isinstance(d, dict) and d.get("name")]
        mod = U._load(sid)
    except Exception:                                    # noqa: BLE001 - (precision has said what is missing)
        return []
    names, rows = [str(d["name"]) for d in devs], []
    for d in devs:
        line = _vline(mt, str(d["name"]), names)
        lim = _tool_limit(line) if line and _verdict(line, d["name"]) == "OFF" else None
        tool = _tool_of(mod, d)
        if lim and tool:
            rows.append(f"{d['name']} ({tool}: {lim})")
    if not rows:
        return []
    return [f"[done] TOOL LIMIT - say it plainly in your message to the member, in one line: the studio cannot draw "
            f"{'this graphic' if len(rows) == 1 else 'these graphics'} like the channel yet - " + "; ".join(rows)]


def _complete(r, want, txt_sl, D, devs, mod):
    """the COMPLETE + HONEST rules (a)-(g) on top of precision(): a list of plain problems, each with what to do"""
    sid, P = r["id"], []
    ch = _chj(sid)
    rm = _refmap(r, ch)
    first = os.path.splitext(os.path.basename(next((f for f in r.get("files") or [] if f.lower().endswith(VID_EXT)), "ref")))[0]
    rows, inv, notes = _sl_read(txt_sl or "")
    fast = _fast(r)
    scope = [x for x in rows if not fast or x["sec"] in want]                       # Faster: the studied references' rows only
    # (g) a '?' of doubt (_doubt_at - one that does not end a word, the same rule in every column since 2026-11-15 review 3): inside a
    # described shot, the INVENTORY, a note (an unfilled '?' cell: the "still '?'" line above). Each is quoted where its refused '?'
    # is, and the message says the rule itself (2026-11-15, review 3's check: a line's first 40 characters hid the refused '?')
    qs = [f"{x['sec']} #{x['i']}: {_doubt_snip(next(c for c in x['c'][6:10] if _doubt(c)))}" for x in scope
          if not any(c.strip() == "?" for c in x["c"][6:10]) and any(_doubt(c) for c in x["c"][6:10])]
    qs += [f"INVENTORY: {_doubt_snip(ln)}" for sec, ls in inv.items() for ln in ls if _doubt(ln)]
    qs += [f"{sec.split()[0]}: {_doubt_snip(ln)}" for sec, ln in notes if (not fast or sec.split()[0] in want) and _doubt(ln)]
    if qs:
        P.append(f"SHOTLIST.md: a '?' inside {len(qs)} line(s) ({'; '.join(qs[:4])}) - {DOUBT_RULE}: LOOK again (zoom / seq) and write "
                 f"what it is; words on screen go in {QUOTES_HINT}")
    if D is None:
        return P
    idx, pre = _dj_index(sid, D)
    # (b) every graphic SHOTLIST.md names is in devices.json; every shot that shows a graphic names it
    where = {}
    for x in scope:
        for n in _cell_names(x["c"][6:9]):
            where.setdefault(n, []).append(f"{x['sec']} #{x['i']}")
    for sec, ls in inv.items():
        for it in _inv_items(ls):
            for n in it["names"]:
                where.setdefault(n, []).append("INVENTORY")
    for sec, ln in notes:
        for n in _names_in(ln):
            where.setdefault(n, []).append(sec.split()[0])
    unknown = [n for n in where if _nm(n) not in NONE_NAMES and not _resolve(n, idx, pre)]
    if unknown:
        known = sorted({_nm(d.get("name")) for d in devs if isinstance(d, dict) and d.get("name")})
        P.append(f"SHOTLIST.md names {len(unknown)} graphic(s) devices.json does not list: "
                 + "; ".join(f"[{n}] ({', '.join(where[n][:3])})" for n in unknown[:6])
                 + " - add each to devices.json as a device (2 sightings), a helper, a one-off with its reason (seen ONCE), or "
                   "never_copied (the channel's own logo / name / watermark / intro / music); or write the name it has there (words "
                   f"on screen go in {QUOTES_HINT}: a [..] inside them is what the screen shows, never a device)"
                 + (f" (devices now: {', '.join(known[:14])})" if known else ""))
    unnamed = [f"{x['sec']} #{x['i']} '{x['c'][7][:40]}'" for x in scope
               if x["c"][7].strip() and x["c"][7].strip() != "?" and not EMPTY_LAYER.match(x["c"][7].strip())
               and not _cell_names(x["c"][6:9])]
    if unnamed:
        P.append(f"SHOTLIST.md: {len(unnamed)} shot(s) show a graphic without naming their device ({'; '.join(unnamed[:4])}) - write each "
                 "graphic's device name in [brackets], the name it has in devices.json ([stat chip] \"WITNESSES 0\" top-left); words on "
                 f"screen in {QUOTES_HINT}; nothing drawn by the edit (the game's own HUD, a sign in the footage) = 'none (<what>)'")
    # (a) a one-off is ONE appearance in ONE video
    inv_items = [(sec, it) for sec, ls in inv.items() for it in _inv_items(ls)]
    own, _ = _own_videos(r, ch)

    def inv_key(sec):
        st = next((o["stem"] for o in own if len(own) == 1 or re.search(rf"(?i)\b{re.escape(o['stem'])}\b", sec)), first)
        return rm.get(st, (st, 0.0))

    def spans_of(target):
        sp = list(_runs(scope, target, idx, pre, rm, first))
        for sec, it in inv_items:
            if any(_resolve(n, idx, pre) == target for n in it["names"]):
                k, off = inv_key(sec)
                sp += [(k, off + a, off + b) for a, b in it["times"]]
        return sp
    for i, o in enumerate(D.get("one_offs") or []):
        name, why, _ = _entry(o)
        if not name:
            P.append("devices.json: a one-off with no name - {\"name\": \"<its name in SHOTLIST.md>\", \"seen\": [\"<ref>@<s>\"], \"why\": \"...\"}")
            continue
        one = ("a one-off is ONE graphic seen ONCE: one entry per graphic, each with its own sighting - {\"name\": \"<its [name] in "
               "SHOTLIST.md>\", \"seen\": [\"<ref>@<s>\"], \"why\": \"...\"}; a graphic that comes back (in another video, or later in the "
               "same one) is a device, a helper or a borrowed catalog template")
        brand = (" - the channel's own logo / name / watermark / intro / music go in \"never_copied\"" if BRANDING.search(name) else "")
        if _video_only(name):                              # (2026-11-15 review: "v2: magnifier lens, zoom-inset box, ..." was ONE entry)
            P.append(f"devices.json one-off {name!r} names a video, not a graphic - {one}")
            continue
        if _listed(name) >= 3:                             # (2026-11-15, review 3's check: always where words on screen inside a
            P.append(f"devices.json one-off {name!r} lists {_listed(name)} graphics - {one}{brand} (the words a graphic shows go in "
                     "its \"why\", never in its name)")  # name go: its "why" (round 4's check: quotes in a name hid a lump's commas)
            continue
        if len(re.findall(r"[^\W\d_]{2,}", why)) < 3:
            P.append(f"devices.json one-off {name!r} has no reason - say why it is one per video ({{\"name\", \"seen\", \"why\"}} or "
                     f"'<name>: <why>')" + brand)
        if isinstance(o, dict):
            pts, bare = [p for p in (_place(s, rm, first) for s in o.get("seen") or []) if p], set()
        else:
            pts, bare = _text_sightings(str(o), rm)
        sp = spans_of(("one_offs", i))
        n = _appearances(pts, sp) + len(bare - {k for k, _ in pts} - {k for k, *_ in sp})
        if n < 2 and not pts and not sp and not brand:     # (a one-off is proven like a device: by the moment it shows)
            here = list(dict.fromkeys(list(want) + [first]))[:6]   # (review 2: the names THIS request's sightings take - an upload's own)
            ex = here[-1] if here else "ref"
            P.append(f"devices.json one-off {name!r} says no moment it is seen - give its one sighting: \"seen\": [\"{ex}@<s>\"] (<s> = "
                     f"seconds or m:ss in that video; the names here: {', '.join(here)}), or '{name} ({ex} <s>): <why>', or name it in "
                     f"the SHOTLIST.md shot that shows it - {one}")
            continue
        if n >= 2:
            P.append(f"devices.json one-off {name!r} is seen {n} times (" + ", ".join(
                [f"{k}@{t:g}" for k, t in pts[:3]] + [f"{k} {_mmss(a)}" for k, a, _ in sp[:3]] + sorted(bare)[:2])
                + ") - what comes back is part of the style, never a one-off (a one-off is ONE appearance in ONE video): build it as a "
                  f"device (2 sightings, measured), reuse a catalog template that already draws it in this style's colours (`borrow` - "
                  f"python -m app.reaper borrow {sid} --find \"<what it does>\", then borrow {sid} <key> --as {sid}_<what> --name "
                  f"\"{name}\": the one-off becomes that device), or name it as part of the device it belongs to (a helper); "
                  "an entry that lists two different graphics becomes one entry each"
                + ("; the channel's own logo / name / watermark / intro / music go in \"never_copied\"" if BRANDING.search(name) else "")
                # (review 3's check: a clock's '9:41' in single quotes read as a 2nd sighting, and the message never said where it goes;
                # 2026-11-15 again: only a single-quoted SPAN in the entry's own words or the INVENTORY lines that name it - never str(o)
                # nor a lone apostrophe, which put the hint on every dict one-off and on "boss's phone")
                + (f"; a time or a count read here may be words on screen (a clock, a countdown): put those words in {QUOTES_HINT}"
                   if any(_sq_time(x) for x in _own_words(o)) or any(           # (a quoted TIME - round 4's check: "'80s ... the
                       _sq_time(it["line"]) for _s, it in inv_items                  # players'" is no quote, and a real 9:00 put in
                       if any(_resolve(x, idx, pre) == ("one_offs", i) for x in it["names"]))   # double quotes stops counting)
                   else ""))
    for o in D.get("never_copied") or []:
        name, why, _ = _entry(o)
        if not BRANDING.search(f"{name} {why}"):
            P.append(f"devices.json never_copied {name!r}: only the channel's OWN branding stays out (its logo, name, watermark, intro / "
                     "outro, music) - a graphic of the edit is a device, a helper or a one-off")
    # (c) one moment proves one device; 2 sightings = 2 different moments
    pts = {}
    for i, d in enumerate(devs):
        for s in d.get("seen") or [] if isinstance(d, dict) else []:
            p = _place(s, rm, first)
            if p:
                pts.setdefault(i, []).append((p[0], p[1], str(s)))
    for i, d in enumerate(devs):
        if not isinstance(d, dict) or len(d.get("seen") or []) < 2 or str(d.get("once") or "").strip():
            continue
        runs = _runs(scope, ("device", i), idx, pre, rm, first)
        groups = []
        for k, t, s in sorted(pts.get(i, [])):
            run = next((j for j, (rk, a, b) in enumerate(runs) if rk == k and a - .5 <= t <= b + .5), None)
            g = next((g for g in groups if g["k"] == k and (abs(g["t"] - t) < SAME_MOMENT_S or (run is not None and g["run"] == run))), None)
            if g:
                g["t"], g["run"] = t, g["run"] if g["run"] is not None else run
            else:
                groups.append({"k": k, "t": t, "run": run})
        if len(groups) < 2:
            P.append(f"devices.json {d.get('name')!r}: its {len(d.get('seen'))} sightings ({', '.join(map(str, d.get('seen')[:4]))}) are ONE "
                     "moment (the same time, or one appearance that runs on through the shots in between) - a style device needs 2 "
                     "different moments it appears (another video, or another time it comes back), else it is a one-off")
    said = set()
    for i in pts:
        for j in pts:
            if j <= i:
                continue
            for k1, t1, s1 in pts[i]:
                hit = next((s2 for k2, t2, s2 in pts[j] if k2 == k1 and abs(t1 - t2) <= SHARED_MOMENT_S), None)
                if hit and (i, j) not in said:
                    said.add((i, j))
                    P.append(f"devices.json: the same moment ({s1} / {hit}) is a sighting of both {devs[i].get('name')!r} and "
                             f"{devs[j].get('name')!r} - one moment proves one device: if they are one device in two looks, make them ONE "
                             "device (the look a parameter); if both really show at that instant, keep it for one and give the other "
                             "its own 2 moments")
    return P


def _own_rules(r, want, txt_sl):
    """(d) the member's OWN video, all of it: its whole-video sheets pass (research/sheets.json) + SHOTLIST.md's INVENTORY of it"""
    sid, P = r["id"], []
    ch = _chj(sid)
    own, miss = _own_videos(r, ch)
    if miss:
        P.append(f"the video the member sent (v{miss.get('n')} \"{(miss.get('title') or '')[:60]}\") is only on this PC in windows - their own "
                 f"video is studied WHOLE: python -m app.reaper own {sid} downloads it once (the YouTube lock), then python -m app.reaper "
                 f"sheets {sid} 2 and its INVENTORY in SHOTLIST.md")
    if not own:
        return P
    rec = _sheets_rec(sid)
    _, inv, _ = _sl_read(txt_sl or "")
    seed = _seed(r, ch)
    try:
        studied = _study_refs(r)
    except SystemExit:
        studied = []
    try:
        first = _ref(r)                                  # what `sheets <id>` takes without --video
    except SystemExit:
        first = None
    for o in own:
        d = _dur(o["path"])
        s = rec.get(o["rel"]) or {}
        if not (s and _num(s.get("every"), 99) <= OWN_EVERY_MAX + 1e-6 and abs(_num(s.get("duration")) - d) <= max(2.0, d * 0.01)
                and _num(s.get("at")) + 1 >= os.path.getmtime(o["path"])):
            more = "" if first and os.path.normcase(os.path.abspath(first)) == os.path.normcase(os.path.abspath(o["path"])) else f" --video {o['rel']}"
            P.append(f"the member's own video {o['rel']} ({_mmss(d)}) has no whole-video sheets pass yet: python -m app.reaper sheets {sid} 2"
                     f"{more} (one frame every 2 s of ALL of it) -> LOOK at every sheet and write SHOTLIST.md's INVENTORY of it - the windowed "
                     "study alone is not enough")
        if txt_sl is None:
            continue
        secs = [h for h in inv if len(own) == 1 or re.search(rf"(?i)\b{re.escape(o['stem'])}\b|{re.escape(o['rel'])}", h)]
        if not secs:
            P.append(f"SHOTLIST.md has no INVENTORY of the member's own video {o['rel']}: add '## INVENTORY {o['stem']}' - one line per "
                     "recurring graphic the WHOLE video shows (its sheets), with every time it shows: '- [name] m:ss, m:ss-m:ss, ...', "
                     "every name also in devices.json")
            continue
        items = [it for h in secs for it in _inv_items(inv[h]) if it["times"]]
        if not items:
            P.append(f"the INVENTORY of {o['rel']} lists no graphic with its times yet: '- [name] m:ss, m:ss, ...' for every recurring graphic "
                     "its sheets show")
            continue
        late = sorted({a for it in items for a, _ in it["times"] if a > d + 2})
        if late:
            P.append(f"the INVENTORY of {o['rel']}: {', '.join(_mmss(a) for a in late[:3])} is past the end of the video ({_mmss(d)})")
        cov = [(at, at + (ln or d)) for _, f, at, ln in studied
               if os.path.normcase(os.path.abspath(f)) == os.path.normcase(os.path.abspath(o["path"]))]
        if o["seed"] and seed:
            names = {n for n, *_ in studied}
            cov += [(_num(x.get("a")), _num(x.get("b"))) for x in seed.get("refs") or []
                    if os.path.splitext(os.path.basename(str(x.get("file") or "")))[0] in names]
        if sum(b - a for a, b in cov) < 0.9 * d:
            outside = [a for it in items for a, _ in it["times"] if not any(x - 2 <= a <= y + 2 for x, y in cov)]
            if len(outside) < INV_OUTSIDE_MIN:
                P.append(f"the INVENTORY of {o['rel']}: every time it lists is inside the stretches the shot study already covered ("
                         + (", ".join(f"{_mmss(a)}-{_mmss(b)}" for a, b in cov[:4]) or "-") + f") - it must come from the WHOLE video: LOOK "
                         f"at all of its sheets ({_mmss(d)}, research/sheet_NN.jpg) and list what the rest of it shows")
    return P


def _looks_skeleton(items):
    """BREAKDOWN.md's '## Looks' section for a study of 2+ videos (2026-11-15 review 3): LOOKS_HEAD - the 3 exact forms - and a 'vN: ?'
    line per studied video, which the '?' rule refuses until each holds its verdict; '' when one video is studied"""
    vs = sorted({int(m.group(1)) for m in (re.match(r"v(\d+)_w\d+$", n) for n, *_ in items) if m})
    return ("\n" + LOOKS_HEAD + "\n" + "".join(f"v{n}: ?\n" for n in vs)) if len(vs) > 1 else ""


def _looks_append(p, items):
    """an EXISTING BREAKDOWN.md with no '## Looks' section, 2+ videos studied: the section + a 'vN: ?' line per studied video appended
    at its end, the rest of the file untouched (in its own line ends). 2026-11-15, review 3's check: study wrote it only into a new
    BREAKDOWN.md, so a reap started before review 3 (glooby_test_1 / 3) or by a one-video study widened to a channel never got it"""
    sk = _looks_skeleton(items)
    if not sk:
        return
    raw = open(p, "rb").read()
    if _look_lines(raw.decode("utf-8", "replace"))[1]:
        return
    nl = "\r\n" if b"\r\n" in raw else "\n"
    st = os.stat(p)                # (round 4's check: the tool's own skeleton write must never count as Claude's update of the file -
    with open(p, "ab") as f:       # it moved the mtime past a swap and cleared "BREAKDOWN.md was written before v3 was swapped")
        f.write((("" if not raw or raw.endswith(b"\n") else nl) + sk.replace("\n", nl)).encode("utf-8"))
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
    print("[study] research/BREAKDOWN.md: + its \"## Looks\" section - fill the 'vN: ?' line of each studied video")


def _words(s):
    """the words (2+ letters) of a reason: a 'kept' / 'same look' reason needs 4 of them"""
    return len(re.findall(r"[^\W\d_]{2,}", str(s or "")))


def _after(s):
    """what follows a Looks verdict -> its <what> / <why>: ' - torn paper' / ': the member asked' / ' (the white card)'"""
    s = s.strip()
    if s.startswith("(") and s.endswith(")"):
        s = s[1:-1]
    return re.sub(r"^[\s\-–—:,;.]+", "", s).strip()


def _look_lines(txt):
    """BREAKDOWN.md -> ({n: [(verdict | None, its <what> / <why>, the line)]} of its '## Looks' section, True when it has that section):
    'v3: other look - torn paper' -> {3: [("other look", "torn paper", ...)]}; a line that opens with a video in none of the 3 forms ->
    (None, ...). The section's other lines, and every sentence outside it, are never read for the look (2026-11-15 review 3)"""
    got, has, on = {}, False, False
    for ln in txt.splitlines():
        if re.match(r"#{1,2}\s", ln):                    # (a '#' / '##' heading ends the section, a '###' one inside it does not)
            on = bool(re.match(r"(?i)##\s+Looks\b", ln))
            has = has or on
            continue
        if not on:
            continue
        s = re.sub(r"\*\*|`", "", re.sub(r"^[-*]\s+", "", ln.strip())).strip().strip('"“”')   # (a '- ' / '* ' bullet, bold, quotes)
        m = LOOK_LINE.match(s)
        if m:
            v = LOOK_VERDICT.match(m.group(2).strip())
            got.setdefault(int(m.group(1)), []).append((v.group(1).lower(), _after(v.group(2)), ln.strip()) if v else
                                                       (None, m.group(2).strip(), ln.strip()))
        elif re.match(r"(?i)v\d+(?![\w])", s):          # ('v3 is in an older look', 'v3 - other look': no 'v3:' label)
            got.setdefault(int(re.match(r"(?i)v(\d+)", s).group(1)), []).append((None, s, ln.strip()))
    return got, has


def _look_rules(r, want):
    """(e) one look (2026-11-15 review 3): BREAKDOWN.md's '## Looks' gives ONE line per studied video - "vN: same look", "vN: other look
    - <what differs>" or "vN: kept - <why it stays although its look differs>" -, and CHANNEL_STYLE.md's measured "differs between
    videos" line is held against those lines. A video in another look is swapped (never the member's own video) or kept with why;
    every refusal names the exact line to write or the command to run"""
    sid, P = r["id"], []
    ch = _chj(sid)
    vids = {int(m.group(1)) for m in (re.match(r"v(\d+)_w\d+$", n) for n in want) if m}
    swaps = {}
    for s in ch.get("swaps") or []:
        swaps[s.get("n")] = max(swaps.get(s.get("n"), 0), _num(s.get("at")))
    bdp = U.path(sid, "research", "BREAKDOWN.md")
    if not os.path.exists(bdp):
        return P                                         # (precision() says it is missing)
    bd, bd_mt = open(bdp, encoding="utf-8").read(), os.path.getmtime(bdp)
    for n, at in sorted(swaps.items()):                  # (the new vN may not be fetched yet: the breakdown is out of date anyway)
        if bd_mt + 1 < at:
            new = next((s.get("new_title") for s in reversed(ch.get("swaps") or []) if s.get("n") == n), None)
            P.append(f"BREAKDOWN.md was written before v{n} was swapped (now \"{(new or '?')[:50]}\"): fetch / analyze, study the new v{n} "
                     f"(python -m app.reaper study {sid}), then update BREAKDOWN.md for it - its \"## Looks\" line too")
    if len(vids) < 2:
        return P                                         # (one video studied: there is no Looks section to fill)
    got, has = _look_lines(bd)
    if not has:
        P.append(f"BREAKDOWN.md has no \"## Looks\" section, and {len(vids)} videos are studied ({', '.join(f'v{n}' for n in sorted(vids))}): "
                 f"add it with ONE line per studied video, each exactly \"vN: same look\", \"vN: other look - <what differs>\" or \"vN: "
                 f"kept - <why it stays although its look differs>\" (only these lines are read for the look - no sentence of BREAKDOWN.md is)")
        return P
    seed = _seed(r, ch)
    own_n = seed.get("n") if seed else None              # (the video a channel request was made from: the member's own, never swapped)

    def forms(n):
        return f'"v{n}: same look", "v{n}: other look - <what differs>" or "v{n}: kept - <why it stays although its look differs>"'
    odd = {}                                             # CHANNEL_STYLE.md measured these videos outside its largest group (a tie: the
    csp = U.path(sid, "research", "CHANNEL_STYLE.md")   # group of the member's own video, else the first one) - each needs its why
    g = DIFFERS.search(open(csp, encoding="utf-8").read()) if os.path.exists(csp) else None
    if g:
        groups = [([int(v) for v in re.findall(r"v(\d+)", tg)], nm.strip()) for tg, _, nm in
                  (part.strip().partition(" ") for part in g.group(2).split(", "))]
        groups = [x for x in groups if x[0]]
        big = max([len(x[0]) for x in groups] or [0])
        top = [x for x in groups if len(x[0]) == big]
        main = next((x for x in top if own_n in x[0]), top[0]) if top else None
        for x in groups:
            for n in x[0] if x is not main else []:
                if n in vids and swaps.get(n, 0) <= os.path.getmtime(csp):
                    odd[n] = (g.group(1).strip().lower(), x[1], "/".join(f"v{k}" for k in main[0]), main[1], g.group(2))
    for n in sorted(vids):
        if swaps.get(n, 0) > bd_mt + 1:
            continue                                     # (its line is about the video swapped out: said above)
        ls = got.get(n) or []
        if not ls:
            P.append(f"BREAKDOWN.md \"## Looks\" has no line for v{n}: add ONE line, exactly {forms(n)}")
            continue
        if len(ls) > 1:
            P.append(f"BREAKDOWN.md \"## Looks\" has {len(ls)} lines for v{n} (" + "; ".join(f'"{x[2][:60]}"' for x in ls[:3])
                     + f"): keep ONE, exactly {forms(n)}")
            continue
        verdict, rest, line = ls[0]
        if verdict is None:
            P.append(f"BREAKDOWN.md \"## Looks\": \"{line[:120]}\" " + (
                "is not filled yet - LOOK at its sheets next to the other videos'" if re.fullmatch(r"\?+", rest) else
                "is no verdict the tool reads") + f" - write v{n}'s line as exactly {forms(n)}")
        elif verdict == "other look" and n == own_n:
            P.append(f"BREAKDOWN.md \"## Looks\" says v{n} is in another look (\"{line[:120]}\"), but v{n} is the member's own video (the "
                     f"one this request was made from): it is never swapped - its look is the one they want. Write \"v{n}: kept - <why it "
                     f"stays although its look differs>\", or \"v{n}: same look\" and mark each video that differs from it \"vN: other look "
                     f"- <what differs>\" (then swap those: python -m studio.reapchannel swap {sid} <N> \"<what differs>\")")
        elif verdict == "other look":
            what = (rest or "<what differs>").replace('"', "'")[:100]
            P.append(f"BREAKDOWN.md \"## Looks\" says v{n} is in another look (\"{line[:120]}\"): a style is ONE look - swap it for the "
                     f"channel's next video: python -m studio.reapchannel swap {sid} {n} \"{what}\", then python -m studio.reapchannel fetch "
                     f"{sid}, python -m studio.reapchannel analyze {sid} and python -m app.reaper study {sid}, and write the new v{n}'s "
                     f"line; or keep it: \"v{n}: kept - <why it stays although its look differs>\". Only one device looks different in "
                     f"v{n}? That is that device's variant, no other look: \"v{n}: same look\"")
        elif verdict == "kept" and _words(rest) < 4:
            P.append(f"BREAKDOWN.md \"## Looks\": \"{line[:120]}\" keeps v{n} without its reason - write \"v{n}: kept - <why it stays "
                     f"although its look differs>\", the reason in 4+ words")
        elif verdict == "same look" and n in odd and _words(rest) < 4:      # (a bare "same look" of a video measured as another one)
            what, nm, mtags, mnm, grp = odd[n]
            alt = (f"or \"v{n}: kept - <why it stays although its look differs>\" (the member's own video is never swapped)" if n == own_n
                   else f"or \"v{n}: other look - <what differs>\" (then swap it: python -m studio.reapchannel swap {sid} {n} \"<what "
                        f"differs>\") or \"v{n}: kept - <why it stays although its look differs>\"")
            P.append(f"CHANNEL_STYLE.md measured v{n}'s {what} as {nm} and {mtags}'s as {mnm} (\"differs between videos ({grp})\"), while "
                     f"BREAKDOWN.md \"## Looks\" says \"{line[:80]}\": write why that is no look change - \"v{n}: same look - <why the "
                     f"measured {what} difference is no look change>\" (4+ words) - {alt}")
    return P


def _audit_rules(r, devs, names, cmp_, mt):
    """(f) the SECOND LOOK: research/AUDIT.md, written after the last compare by a look that did not write the verdicts, backs every
    MATCH / CLOSE line - a line it downgraded never stays MATCH"""
    sid, P = r["id"], []
    res = U.path(sid, "research")
    ap = os.path.join(res, "AUDIT.md")
    if not os.path.exists(ap):
        return [f"research/AUDIT.md is missing: a SECOND look checks every verdict before done - a sub-agent that did not write the "
                f"verdicts (or a fresh pass) opens every research/compare_NN.jpg and writes one line per device '<name>: MATCH|CLOSE|OFF - "
                f"compare_NN: <what it shows>'; it strips any MATCH the images contradict (the video-reaper skill, step 5)"]
    if cmp_ and os.path.getmtime(ap) + 1 < max(os.path.getmtime(f) for f in cmp_):
        return ["research/AUDIT.md is older than the last compare: the second look runs again on the new compare pages"]
    at = open(ap, encoding="utf-8").read()
    try:
        files = [os.path.splitext(f)[0] for f in json.load(open(os.path.join(res, "compare.json"), encoding="utf-8")).get("files") or []]
    except (OSError, ValueError):
        files = []
    for k, nm in enumerate(names):
        page = files[k // 4] if k // 4 < len(files) else f"compare_{k // 4 + 1:02d}"
        line = _vline(at, nm, names)
        v = _verdict(line, nm) if line else None
        if not v:
            P.append(f"AUDIT.md has no line for {nm!r}: the second look gives every device its own verdict ('{nm}: MATCH|CLOSE|OFF - "
                     f"{page}: <what it shows>')")
            continue
        if page not in line:
            P.append(f"AUDIT.md's line for {nm!r} names no compare page - the second look opens {page}.jpg and says what it shows "
                     f"('{nm}: {v} - {page}: ...')")
        ml = _vline(mt, nm, names)
        mv = _verdict(ml, nm) if ml else None
        if mv and VERDICT_RANK.get(mv, 0) > VERDICT_RANK.get(v, 0):
            snip = line.strip().lstrip("-*• ")[:110]
            if v in ("OFF", "MISSING"):
                P.append(f"the second look says {nm!r} is {v} (\"{snip}\"): fix it, preview + compare again, then a new AUDIT.md")
            else:
                P.append(f"MATCH.md says {nm!r} is {mv} - it claims more than the second look (AUDIT.md: \"{snip}\"): write '{nm}: {v} - <what "
                         f"differs>' in MATCH.md, or fix it (preview + compare + a new AUDIT.md)")
    return P


def _reel_spans(pv):
    """research/preview.json -> ({template: [(on, off | None, demo, demo_end)]} where the reel draws each call of it - and where demo()
    made that call -, {template: [its left_out records]})"""
    spans, gone = {}, {}
    for x in (pv or {}).get("templates") or []:
        if isinstance(x, dict) and x.get("type"):
            a = _num(x.get("reel"), None)
            if a is not None:
                spans.setdefault(x["type"], []).append((a, _num(x.get("end"), None), _num(x.get("demo"), None), _num(x.get("demo_end"), None)))
    for x in (pv or {}).get("left_out") or []:
        if isinstance(x, dict) and x.get("type"):
            gone.setdefault(x["type"], []).append(x)
    return spans, gone


def _reel_built(pv):
    """research/preview.json -> {template: [(on, off | None, built | None)]}: where the reel draws each call of it and when that
    call's last element is in there - its row's "built", which a designed template says (2026-11-26, the Designer's fix 7; any
    other template, an older record: None). _reel_spans keeps its 4-tuples: _reel_miss unpacks them"""
    out = {}
    for x in (pv or {}).get("templates") or []:
        if isinstance(x, dict) and x.get("type"):
            a = _num(x.get("reel"), None)
            if a is not None:
                out.setdefault(x["type"], []).append((a, _num(x.get("end"), None), _num(x.get("built"), None)))
    return out


def _ours_at(d, ot, built):
    """the moment compare takes device d's frame of ours at (2026-11-26, the Designer's release fix 7: it took a designed
    template's "ours" while its last element was still building in): the row of its own call (built: _reel_built - the call of
    its template whose [reel, end] holds ot) says when its last element is in; an "ours" before that is taken 0.1 s after it,
    never in the call's last 0.05 s -> (time, the note saying so | None). No "built" (any other template, an older preview):
    its "ours" as it is"""
    rows = (built or {}).get(str(d.get("template") or "")) if isinstance(d, dict) else None
    row = next((x for x in rows or [] if x[0] - 0.05 <= ot <= (x[1] if x[1] is not None else 1e9) + 0.05), None)
    if row is None or row[2] is None or not row[2] > ot:
        return ot, None
    t = round(min(row[2] + 0.1, (row[1] if row[1] is not None else 1e9) - 0.05), 3)
    if not t > ot:
        return ot, None
    s2 = lambda v: f"{v:.2f}" if abs(v - round(v, 2)) < 1e-9 else f"{v:.3f}"   # noqa: E731 - (2.70; 6.605 as it is)
    return t, (f"its \"ours\" ({ot:g} s) comes before its last element is in ({s2(row[2])} s in the reel) - our frame is "
               f"taken at {s2(t)} s; set its \"ours\" to {s2(t)} in devices.json")


def _reel_call(o, sp, gs):
    """the call of a template a device's "ours" belongs to - the one demo() made at that moment (its [demo, demo_end] holds it, else
    the nearest): ("span", (on, off, demo, demo_end)) when the reel draws it, ("gone", its left_out record) when the preview left it
    out (2026-11-15 review 2: two devices of one template - the first one's drawn call hid the second one's left-out call), or None"""
    def far(a, b):
        b = a if b is None else b
        return 0.0 if a - 0.05 <= o <= b + 0.05 else min(abs(o - a), abs(o - b))
    cands = [(far(s[2] if s[2] is not None else s[0], s[3] if s[3] is not None else s[1]), 0, "span", s) for s in sp]
    cands += [(far(_num(g.get("demo")), _num(g.get("demo_end"), None)), 1, "gone", g) for g in gs if _num(g.get("demo"), None) is not None]
    return min(cands, key=lambda c: c[:2])[2:] if cands else None


def _reel_miss(d, spans, gone):
    """(why, "gone" | "skipped" | "short" | "before" | "after") when the reel does not show device d's template at its "ours"
    (research/preview.json: where each call of a template is drawn - every device by its OWN call, also the later devices of a shared
    template) - None when it does, or when the record cannot tell (a template drawn inside another, an old record without spans).
    "gone" = left out for one template per shot (a clip of its own); "skipped" = the renderer skipped it on its own shot, or its call
    drew nothing - the why says why (2026-11-16, the phase 2 landing review fixes 2: a clip of its own does not help it);
    "short" = its own call is cut short by the next template's shot; the remedies never point at a call made for another device"""
    t = d.get("template")
    o = _num(d.get("ours"), None) if not isinstance(d.get("ours"), bool) else None
    if o is None or not t:
        return None
    sp, gs = spans.get(t) or [], gone.get(t) or []
    if any(a - 0.05 <= o <= (b if b is not None else 1e9) + 0.05 for a, b, *_ in sp):
        return None
    c = _reel_call(o, sp, gs)
    if c is None:
        return None
    if c[0] == "gone":
        why = str(c[1].get("why") or "the renderer did not draw it")
        one = c[1].get("cause") == "shot" or (not c[1].get("cause") and "one template per shot" in why.lower())
        return (f"its template {t} is not in the reel at its \"ours\" ({o:g} s): the preview left that call out "
                f"({why[:240]})"), ("gone" if one else "skipped")
    a, b, _d0, d1 = c[1]
    if o < a or b is None:
        return f"its \"ours\" ({o:g} s) is before its template starts in the reel ({a:.2f} s - research/preview.json)", "before"
    if d1 is not None and b < d1 - 0.1 and o <= d1 + 0.05:             # (the demo keeps it on past where the reel ends it)
        return (f"at its \"ours\" ({o:g} s) the reel does not show its template {t}: it is drawn {a:.2f}-{b:.2f} s there, cut short at "
                f"the next template's shot (research/preview.json)"), "short"
    return (f"at its \"ours\" ({o:g} s) the reel does not show its template {t}: its call is drawn {a:.2f}-{b:.2f} s there "
            f"(research/preview.json)"), "after"


def _reel_rules(r, res, cj):
    """(h) the reel the compare paired IS the style's real render (2026-11-15 review: done accepted a compare made on a stale reel, on
    the demo-page fallback and on a reel from before the preview was a real render): a catalog style's compare reads the reel itself,
    research/preview.json says it went through hf_build, written by today's preview (v3: each template's place in the reel, the ones
    the renderer skipped left out with why - 2026-11-16) ->
    ([problems], the preview record | None)"""
    sid, P = r["id"], []
    if r.get("format") == "short" or r.get("anim_builder"):
        return P, None                                   # (a clip style compares a short rendered in it: --ours)
    ours = str(cj.get("ours") or "").replace("\\", "/")
    if ours and ours not in ("reel.mp4", "preview.mp4"):
        P.append(f"the compare paired the devices with {ours}, not the style's reel - python -m app.reaper compare {sid} (it reads "
                 f"reel.mp4, the preview's real render)")
    try:
        pv = json.load(open(os.path.join(res, "preview.json"), encoding="utf-8"))
    except (OSError, ValueError):
        pv = None
    if not isinstance(pv, dict):
        P.append(f"research/preview.json is missing: the reel was not made by today's preview (demo() through hf_build, the renderer "
                 f"of every video) - python -m app.reaper preview {sid}, then python -m app.reaper compare {sid} again")
        return P, None
    if pv.get("through") != "hf_build":
        P.append(f"the reel is the demo's own page, NOT a real render (research/preview.json: {str(pv.get('why') or pv.get('through'))[:180]}) "
                 f"- fix what it names, then python -m app.reaper preview {sid} and compare {sid} again")
        return P, None
    if _num(pv.get("v"), 1) < PREVIEW_V:
        P.append(f"the reel was made by an older preview (research/preview.json " + (
            "without where each template is drawn in it; its footage ran 0.72 s late" if _num(pv.get("v"), 1) < 2 else
            "from before the preview left out a template the renderer skipped - it could list one as drawn")   # (v2: 2026-11-16)
            + f") - python -m app.reaper preview {sid}, then python -m app.reaper compare {sid} again")
        return P, None
    return P, pv


def _sheets_rec(sid):
    try:
        return json.load(open(U.path(sid, "research", "sheets.json"), encoding="utf-8")) or {}
    except (OSError, ValueError):
        return {}


def precision(r):
    """what the precision protocol still lacks before `done` (a catalog or clip style; the Head Cast / stickman / 3D looks have their
    own flows) -> [plain-words problems with the command that fixes each], [] = done may run"""
    if is_hc(r) or is_stick(r) or is_doc3d(r):
        return []
    sid, res, P = r["id"], U.path(r["id"], "research"), []
    try:
        want = [n for n, *_ in _study_refs(r)]
    except SystemExit as e:
        return [str(e)]
    sd = os.path.join(res, "study")
    miss = [n for n in want if not os.path.exists(os.path.join(sd, n, "shots.json"))]
    if miss:
        P.append(f"no shot study of {', '.join(miss)}: python -m app.reaper study {sid} (then LOOK at every research/study/<ref>/sheet_NN.jpg)")
    sl = os.path.join(res, "SHOTLIST.md")
    txt_sl = None
    if os.path.exists(sl):
        txt = txt_sl = open(sl, encoding="utf-8").read()
        nos = [n for n in want if not re.search(rf"^## {re.escape(n)}\b", txt, re.M)]
        rows = [x for x in txt.splitlines() if re.match(r"^\| \d+ \|", x)]
        if _fast(r):                                    # Faster: the rows of the studied references only (a 3rd video's section
            rows = _section_rows(txt, want)             # from a Full study before the switch never blocks done)
        open_ = [x for x in rows if any(c.strip() == "?" for c in x.split("|")[6:10])]
        if nos:
            P.append(f"SHOTLIST.md has no section for {', '.join(nos)}: python -m app.reaper study {sid} adds it")
        if open_:
            P.append(f"SHOTLIST.md: {len(open_)} of {len(rows)} shots still '?' - LOOK at their sheets and describe each one (on screen / "
                     f"layers / camera / text)")
    elif not miss:
        P.append(f"research/SHOTLIST.md is missing: python -m app.reaper study {sid} writes it")
    P += _own_rules(r, want, txt_sl)                     # (d) the member's own video, all of it (2026-11-14)
    bd = os.path.join(res, "BREAKDOWN.md")
    if not os.path.exists(bd):
        P.append(f"research/BREAKDOWN.md is missing: python -m app.reaper study {sid} starts it with the measured numbers")
    else:                                                # (g) a '?' of doubt under its headings (_doubt_at: one that does not end a word)
        body = re.split(r"(?m)^(?=## )", open(bd, encoding="utf-8").read(), maxsplit=1)
        q = [x for x in (body[1] if len(body) > 1 else "").splitlines() if _doubt(x)]
        if q:                                            # (each line quoted where its refused '?' is + the rule: 2026-11-15, as above)
            P.append(f"BREAKDOWN.md: {len(q)} '?' left (" + "; ".join(_doubt_snip(x) for x in q[:3]) + f") - {DOUBT_RULE}: measure them "
                     f"(seq / zoom) and fill them; words on screen go in {QUOTES_HINT}")
    P += _look_rules(r, want)                            # (e) one look across the studied videos
    dj = os.path.join(res, "devices.json")
    try:
        D = json.load(open(dj, encoding="utf-8"))
        devs = D.get("devices") or []
    except (OSError, ValueError) as e:
        D, devs = None, []
        P.append(f"research/devices.json is missing or broken ({type(e).__name__}) - every STYLE device with its sightings, its "
                 f"template, \"ref\" and \"ours\" times (python -m app.reaper show {sid} prints the layout)")
    try:
        mod = U._load(sid)
    except Exception:                                   # (check() says why)
        mod = None
    if D is not None and mod:
        tpl, helpers = _templates(r, mod), dict(D.get("helpers") or {})
        if not devs and not str(D.get("none") or "").strip():
            P.append("devices.json lists no device: every style has some (titles, labels, captions, transitions) - or say in \"none\" "
                     "why this one truly has none")
        for d in devs:
            nm = str(d.get("name") or "?")
            bad = [k for k in ("name", "template", "ref", "ours") if d.get(k) in (None, "")]
            if bad:
                P.append(f"devices.json {nm!r}: no {', '.join(bad)}")
            elif d["template"] not in tpl:
                P.append(f"devices.json {nm!r}: its template {d['template']!r} is not in theme.py ({', '.join(tpl) or 'none'})")
            elif d.get("borrowed"):                       # a borrowed catalog template (python -m app.reaper borrow): the same one
                fb = next((f for f in getattr(mod, "TEMPLATES", []) or [] if getattr(f, "__name__", "") == d["template"]), None)
                have = getattr(fb, "_reap_borrowed", None)
                if not have or d["borrowed"] not in (have, have.split(":")[-1]):     # (its key, or the template's bare name)
                    P.append(f"devices.json {nm!r}: \"borrowed\": \"{d['borrowed']}\", but theme.py's {d['template']} "
                             + (f"borrows {have}" if have else "is a template of its own") + f" - borrow the one it draws (python -m "
                             f"app.reaper borrow {sid} {d['borrowed']} --as {d['template']} --replace) or write the right \"borrowed\"")
            if len(d.get("seen") or []) < 2 and not str(d.get("once") or "").strip():
                P.append(f"devices.json {nm!r}: seen {len(d.get('seen') or [])} time(s) - a style device needs 2 sightings (\"seen\"), "
                         f"else it is a one-off (not built) or say in \"once\" why it is one per video (an opening title, an end card)")
        unused = [t for t in tpl if t not in {d.get("template") for d in devs} and t not in helpers]
        if unused:
            P.append(f"theme.py builds {', '.join(unused)}, which no device in devices.json uses - nothing the reference does not do "
                     f"(remove it, or name its device; a shared helper goes in \"helpers\" with why)")
        # (j) withdrawn 2026-11-15 review 3: reading STYLE "planner" sentences against plan "cut_mix" refused honest planner texts
        # and missed others, and check / done have no channel for a note that does not block - the video-reaper skill's build step
        # says it instead (a shot's own "transition" beats cut_mix: only for one-off moments)
        P += _complete(r, want, txt_sl, D, devs, mod)   # (a) one-offs (b) names (c) moments (g) '?' inside a shot (2026-11-14)
        names = [str(d.get("name")) for d in devs if d.get("name")]
        try:                                            # the pages of the LAST compare (an old one a viewer held open never counts)
            cj = json.load(open(os.path.join(res, "compare.json"), encoding="utf-8")) or {}
            cmp_ = [os.path.join(res, f) for f in cj.get("files") or []]
            cmp_ = [f for f in cmp_ if os.path.exists(f)]
        except (OSError, ValueError, AttributeError):
            cj, cmp_ = {}, sorted(glob.glob(os.path.join(res, "compare_*.jpg")))
        cj = cj if isinstance(cj, dict) else {}
        ours_rel = str(cj.get("ours") or "").replace("\\", "/")
        reel_f = U.path(sid, ours_rel) if ours_rel else next(
            (f for f in (U.path(sid, "reel.mp4"), U.path(sid, "preview.mp4")) if os.path.exists(f)), None)   # what the compare paired
        tp_m = os.path.getmtime(U.path(sid, "theme.py")) if os.path.exists(U.path(sid, "theme.py")) else 0
        newest = max([os.path.getmtime(f) for f in (U.path(sid, "theme.py"), U.path(sid, "preview.mp4"), dj, reel_f or "")
                      if f and os.path.exists(f)] or [0])
        pv = None
        if devs and not cmp_:
            P.append(f"no side-by-side compare yet: python -m app.reaper preview {sid} -> python -m app.reaper compare {sid} "
                     f"(-> research/compare_NN.jpg), LOOK at every pair")
        elif devs:
            q_, pv = _reel_rules(r, res, cj)              # (h) the reel it paired is a real render of theme.py as it is (2026-11-15)
            P += q_
            if reel_f and os.path.exists(reel_f) and os.path.getmtime(reel_f) + 1 < tp_m:
                P.append(f"the reel the compare paired ({ours_rel or os.path.basename(reel_f)}) is older than the last change to theme.py: "
                         + (f"render a short in the style again (python -m studio.clipper), then python -m app.reaper compare {sid} --ours "
                            f"<it>" if r.get("format") == "short" else
                            f"the compare shows templates the style no longer draws - python -m app.reaper preview {sid} (a real render "
                            f"of theme.py as it is now), then python -m app.reaper compare {sid} again"))
            elif min(os.path.getmtime(f) for f in cmp_) + 1 < newest:
                P.append(f"the compare is older than the last change (theme.py / preview / devices.json): python -m app.reaper compare {sid} again")
        if pv:                                            # (i) every device's template on screen in the reel at its "ours" (2026-11-15)
            spans, gone = _reel_spans(pv)
            on_call = {}                                  # (a drawn call -> the devices whose "ours" it shows)
            for d in devs:
                m_ = _reel_miss(d, spans, gone) if isinstance(d, dict) else None
                if not m_:
                    o_ = _num(d.get("ours"), None) if isinstance(d, dict) and not isinstance(d.get("ours"), bool) else None
                    sp_ = next((s for s in spans.get(d.get("template")) or [] if o_ is not None
                                and s[0] - 0.05 <= o_ <= (s[1] if s[1] is not None else 1e9) + 0.05), None) if isinstance(d, dict) else None
                    if sp_:
                        on_call.setdefault((d.get("template"), sp_[:2]), []).append(str(d.get("name") or d.get("template")))
                    continue
                why, kind = m_
                nm = str(d.get("name") or d.get("template"))
                P.append(f"devices.json {nm!r}: " + (
                    f"{why} - give it a clip of its own in demo() (the renderer draws ONE template per shot: a second one on a clip gets a "
                    f"shot of its own, or is left out when it starts under {MIN_SHOT:g} s after the first), then preview + compare again"
                    if kind == "gone" else
                    f"{why} - it already had its own shot and clip: fix what stops it there (theme.py's {d.get('template')}, or what "
                    f"its call in demo() gives it), then preview + compare again"     # (2026-11-16, the landing review fixes 2)
                    if kind == "skipped" else
                    f"{why} - the next template's shot ends it (one template per shot): give it a clip of its own in demo(), or set its "
                    f"\"ours\" inside the span its own call is drawn, then preview + compare again"
                    if kind == "short" else
                    f"{why}: set \"ours\" to the same phase of the device in the reel (or move its call in demo()), then compare again"))
            for (t_, (a_, b_)), nms in on_call.items():      # (2026-11-15 review 2: an "ours" moved into the call of another device)
                if len(nms) > 1:
                    P.append(f"devices.json {', '.join(repr(x) for x in nms)}: their \"ours\" all point at ONE call of {t_} in the reel "
                             f"({a_:.2f}-{(b_ if b_ is not None else a_):.2f} s), so the compare shows one device for all of them - each "
                             f"device is its own call in demo(): give each one a clip of its own there and set its \"ours\" inside its own "
                             f"call, then preview + compare again")
        mp = os.path.join(res, "MATCH.md")
        if devs and not os.path.exists(mp):
            P.append("research/MATCH.md is missing: one line per device - '<name>: MATCH' or '<name>: CLOSE - <what differs and why>'")
        elif devs:
            mt = open(mp, encoding="utf-8").read()
            for nm in names:
                line = _vline(mt, nm, names)                 # its own line ('chapter card over footage:' is not 'chapter card')
                v = _verdict(line, nm) if line else None
                if not v:
                    P.append(f"MATCH.md has no verdict for {nm!r} (MATCH / CLOSE - why)")
                elif v in ("OFF", "MISSING"):                 # 2026-11-17 (the Glooby re-reap, "For both phases"): HONEST - a Reaper
                    dv = next((d for d in devs if isinstance(d, dict) and str(d.get("name")) == nm), {})   # kit / Diagram Designer
                    tool, lim = _tool_of(mod, dv), _tool_limit(line)                   # device the STUDIO cannot draw closer yet is
                    if v == "OFF" and tool and lim is not None and _words(lim) >= 3:   # "OFF - tool limit: <why>" (both reaps wrote
                        continue                                                       # 14 of them CLOSE: done refused an OFF)
                    fb_ = getattr(mod, str(dv.get("template") or ""), None)
                    # (2026-11-17 review: the tools OPEN here - none while both are locked: then "OFF - tool limit" is an OFF like any
                    #  other, the text it always got, nothing named; a locked tool's own pick too)
                    opn = _tools_open() if v == "OFF" and lim is not None and not tool else []
                    if v == "OFF" and tool and lim is not None:
                        P.append(f"MATCH.md: {nm!r} is OFF - tool limit without its why - '{nm}: OFF - tool limit: <what {tool} cannot "
                                 f"draw yet, in 3+ words>'")
                    elif opn and not getattr(fb_, "_reap_kit", None) and not getattr(fb_, "_reap_designed", None):
                        P.append(f"MATCH.md: {nm!r} says 'OFF - tool limit', but its template {dv.get('template')!r} is "
                                 + (f"a borrowed catalog template ({getattr(fb_, '_reap_borrowed')})" if getattr(fb_, "_reap_borrowed", None)
                                    else "the style's own") + f" - a tool limit is only a {' or '.join(opn)} device (the "
                                 "studio's own drawing): fix it, preview + compare again")
                    else:
                        P.append(f"MATCH.md: {nm!r} is {v} - fix it, preview + compare again"
                                 + (f" (when {tool} itself cannot draw it closer: '{nm}: OFF - tool limit: <why>')" if tool and v == "OFF"
                                    else ""))
                elif v == "CLOSE" and not re.search(r"CLOSE\s*[-:–]\s*\S{3}", line):
                    P.append(f"MATCH.md: {nm!r} is CLOSE without saying what still differs and why")
            if cmp_:                                     # (f) the second look backs every verdict (2026-11-14)
                P += _audit_rules(r, devs, names, cmp_, mt)
    elif txt_sl is not None or D is not None:            # theme.py / devices.json not there yet: what SHOTLIST.md + devices.json
        P += _complete(r, want, txt_sl, D, devs, mod)   # already say ((g) a '?' inside a shot; (a)-(c) once devices.json loads)
    return P


SCAFFOLD = '''"""__NAME__ - a Video Reaper style (user_styles/__ID__/theme.py, stays on this computer).
Rebuilt by Claude from the member's reference video. Breakdown: research/BREAKDOWN.md.
Every template: def __ID___<what>(ctx, t0, dur, **params) -> adds HTML to ctx (ctx.clip / ctx.bg / ctx.media) and GSAP lines to ctx.js.
Plans use it as shot["template"] = {"type": "__ID___<what>", ...}; params named bg / src / img default to the shot's own footage.
"""
import os

ID = "__ID__"
HERE = os.path.dirname(os.path.abspath(__file__))
ACCENT, INK, PAPER = "#E63946", "#111111", "#F4F1EA"        # <- the reference's palette


def _m():
    from studio import motion as M
    return M


def _bg(ctx, src, t0, dur, flt="", push=1.05):
    """full-frame footage / photo with a slow push (and optional CSS filter, e.g. "brightness(.5) grayscale(.6)")"""
    b = ctx.bg(src, t0, dur, move="none")
    if flt:
        ctx.js.append(f'tl.set("#{b}",{{filter:"{flt}"}},{t0:.3f});')
    ctx.js.append(f'tl.fromTo("#{b}",{{scale:1}},{{scale:{push},duration:{dur:.2f},ease:"none"}},{t0:.3f});')
    return b


def _media(ctx, src, t0, dur, track=12):
    """footage inside a card: a video must be its own timed clip element (the renderer needs that), a photo is a plain <img>"""
    rel = ctx.media(src)
    if str(src).lower().endswith((".mp4", ".mov", ".webm")):
        return (f'<video id="{ctx.uid("uv")}" class="clip" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                f'data-media-start="0.3" data-volume="0" muted playsinline src="{rel}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"></video>')
    return f'<img src="{rel}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover"/>'


def _sound(ctx, src, t0, dur, vol=1.0, start=0.3):
    """a real clip's OWN sound under a template (a bodycam clip, a 911 call): an <audio> clip of the page. Give the file as a
    template param ("sound": "pool/x.mp4") - the renderer resolves a path relative to the project before the template runs; a file
    that is still not found is SAID (never a silent clip without a word). The sound pass ducks the music under the shot by itself."""
    if not src:
        return None
    if not os.path.exists(src):
        print(f"[__ID__] WARNING: sound file not found: {src} - this clip plays without its sound")
        return None
    hf = getattr(ctx, "hf", None)
    if not hf:                                              # (a context without a page folder: its own copy)
        rel = ctx.media(src)
    else:                                                   # NEVER ctx.media for a video: it makes the picture copy WITHOUT sound
        import shutil, subprocess
        md = os.path.join(hf, "media")
        os.makedirs(md, exist_ok=True)
        name = f"snd{len(os.listdir(md))}_" + os.path.splitext(os.path.basename(src))[0].replace(" ", "_")
        ext = os.path.splitext(src)[1].lower()
        if ext in (".mp3", ".m4a", ".aac", ".wav", ".ogg", ".opus", ".flac"):
            dst = os.path.join(md, name + ext)
            shutil.copy(src, dst)
        else:                                               # a video clip: its sound track alone
            dst = os.path.join(md, name + ".m4a")
            r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vn", "-c:a", "aac", "-b:a", "192k", dst],
                               capture_output=True, text=True)
            if r.returncode or not os.path.exists(dst) or not os.path.getsize(dst):
                print(f"[__ID__] WARNING: no sound could be read from {src} - this clip plays without its sound")
                return None
        rel = "media/" + os.path.basename(dst)
    eid = ctx.uid("snd")
    ctx.els.append(f'<audio id="{eid}" class="clip" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="30" '
                   f'data-media-start="{start}" data-volume="{vol}" src="{rel}"></audio>')
    return eid


def _type(M, s, cls="ul"):
    """letters as spans grouped per word (type-on effects that still wrap)"""
    return " ".join('<span style="display:inline-block;white-space:nowrap">' + "".join(f'<span class="{cls}">{M.esc(c)}</span>' for c in w) + "</span>"
                    for w in s.split(" "))


# ============================================================ TEMPLATES (replace these two examples with the reference's devices)
# A device the studio already draws (a map with pins, a zoom on a detail, a gauge, a phone ...): python -m app.reaper borrow __ID__
#   --find "<what it does>", then borrow __ID__ <key> --as __ID___<what> - it joins the end of this file in this style's colours + fonts.
# A logo / a person's photo / a map on a device: SLOTS = {"logo": {"kind": "logo", "what": "<where it shows>"}} and, in the template,
#   pic = SL.logo(ctx, ID, name) or <its typeset name>   (SL = studio.reapslots - the member's own file, else the fallback; slots __ID__)
def __ID___title(ctx, t0, dur, text, bg=None):
    """example: footage dims, a title types in at the centre"""
    M = _m()
    if bg:
        _bg(ctx, bg, t0, dur, "brightness(.5)")
    eid = ctx.clip(f'<div class="__ID__-title">{_type(M, text)}</div>', t0, dur, 14)
    ctx.js.append(f'tl.fromTo("#{eid} .ul",{{opacity:0}},{{opacity:1,duration:0.01,stagger:0.05}},{t0 + 0.2:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


def __ID___card(ctx, t0, dur, src, caption=""):
    """example: a stage with a footage card that pops in and a caption"""
    M = _m()
    ctx.clip('<div class="__ID__-stage"></div>', t0, dur, 10)
    eid = ctx.clip(f'<div class="__ID__-card">{_media(ctx, src, t0, dur)}</div><div class="__ID__-cap">{M.esc(caption)}</div>', t0, dur, 12)
    ctx.js.append(f'tl.fromTo("#{eid} .__ID__-card",{{opacity:0,scale:0.9}},{{opacity:1,scale:1,duration:0.45,ease:"back.out(1.6)"}},{t0 + 0.1:.3f});'
                  f'tl.fromTo("#{eid} .__ID__-cap",{{opacity:0,y:12}},{{opacity:1,y:0,duration:0.35}},{t0 + 0.5:.3f});')
    M.exit_fade(ctx, f"#{eid}", t0 + dur, d=0.3)


TEMPLATES = [__ID___title, __ID___card]

CSS = """
.__ID__-title{position:absolute;left:160px;width:1600px;top:470px;text-align:center;font-family:'UI';font-weight:800;font-size:96px;color:#fff;
  text-shadow:0 6px 24px rgba(0,0,0,.6)}
.__ID__-stage{position:absolute;inset:0;background:__INK__}
.__ID__-card{position:absolute;left:360px;top:160px;width:1200px;height:675px;border-radius:24px;overflow:hidden;box-shadow:0 30px 70px rgba(0,0,0,.5)}
.__ID__-cap{position:absolute;left:0;width:1920px;top:880px;text-align:center;font-family:'UI';font-weight:700;font-size:44px;color:#fff}
""".replace("__INK__", INK)

# fonts: files in library/fonts (free Google fonts are fine; download into library/fonts and add here)
THEME = {"accent": ACCENT, "hl_h": "100%", "faces": [("UI", "Inter.ttf", "100 900")], "css": CSS}

# catalog entry + planner instructions (the planner places these templates on the spoken words)
STYLE = {
    "name": "__NAME__",
    "niche": "__NICHE__",
    "tagline": "<one line: what this style looks like>",
    "description": "<2-3 sentences: footage, rhythm, graphics, palette>",
    "templates": ["Title", "Card"],
    "formats": ["long"],
    "plan": {"burns": 0, "cuts_only": True, "wipes": 0, "glitch": False, "icons": False, "money_rain": False},
    # + the style's own grammar where BREAKDOWN.md measured something else than the renderer's defaults (the video-reaper skill, step 4):
    #   "footage_motion", "cut_mix" + "dissolve_len", "lands", "sfx_map", "captions_on_cards", "photo_fx"
    "shot_len": "4-6",
    "planner": """STYLE: __NAME__
- Shots 4-6 s, hard cuts, real footage of the exact thing named.
- Templates (shot "template"; bg/src default to the shot's own footage):
  {{"type":"__ID___title","text":"<2-5 word title>"}} at each new section
  {{"type":"__ID___card","caption":"<what is shown, 2-4 words>"}} for a key object
""",
}


def demo(hf):
    """python -m app.reaper preview __ID__  -> renders this reel (every template once) as the catalog preview"""
    import shutil
    M = _m()
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(hf)
    ctx = M.Ctx(hf, theme=ID)
    S = lambda f: os.path.join(HERE, "demo_src", f)
    clips = sorted(f for f in os.listdir(os.path.join(HERE, "demo_src")) if f.endswith(".mp4"))
    t = 0.0
    __ID___title(ctx, t, 4.0, "__NAME__", bg=S(clips[0])); t += 4.0
    __ID___card(ctx, t, 4.5, S(clips[min(1, len(clips) - 1)]), "Example caption"); t += 4.5
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(M.page(ctx, t))
'''


def _hc_refs(r):
    """the reference video(s) of a Head Cast request: the upload / downloaded ref, else a channel request's fetched windows (one per video)"""
    vids = [U.path(r["id"], f) for f in r.get("files") or [] if f.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))]
    vids = [v for v in vids if os.path.exists(v)]
    if not vids:
        seen = {}
        for f in sorted(glob.glob(U.path(r["id"], "refs", "v*_w*.mp4"))):
            seen.setdefault(os.path.basename(f).split("_")[0], f)
        vids = list(seen.values())[:10]
    if not vids:
        sys.exit("no reference video yet" + (f" - a channel request: python -m studio.reapchannel pick {r['id']} -> fetch {r['id']} first"
                                             if r.get("channel") else ""))
    return vids


def hcfeatures(r):
    """reference features -> nearest built-in Head Cast preset + plain differences -> research/HEADCAST_NOTES.md + hcfeatures.json"""
    from statistics import mean
    from studio import headcast_styles as HS
    vids = _hc_refs(r); out = U.path(r["id"], "research"); os.makedirs(out, exist_ok=True)
    per = []
    for v in vids:
        print(f"[hcfeatures] {os.path.basename(v)} ...", flush=True)
        try:
            per.append(dict(HS.features(v, start=0.0 if len(vids) > 1 else None), file=os.path.relpath(v, U.path(r["id"])).replace("\\", "/")))
        except Exception as e:
            print(f"[hcfeatures] {v}: {e}")
    if not per:
        sys.exit("no reference could be measured (ffmpeg / opencv failed)")
    def _mean(k):          # (face None = not measured - OpenCV's face model did not load, bug 2026-11-12: never averaged as 0 %)
        v = [x[k] for x in per if x[k] is not None]
        return round(mean(v), 2) if v else None
    f = {k: _mean(k) for k in ("cuts", "shots", "bright", "sat", "face")}
    pct = lambda v: "not measured" if v is None else f"{int(v * 100)} %"   # noqa: E731 - the face share column
    near = HS.nearest(f); best = near[0][1]; notes = HS.notes_for(f, best)
    sugg = []
    sh = f.get("shots") or f["cuts"]
    if sh:
        sugg.append(f'"punch_every": {max(1.5, min(12.0, round(60 / max(sh, .1), 1)))},      # one punch-in / angle change every ~{round(60 / max(sh, .1), 1)} s')
    if any("brighter" in n for n in notes):
        sugg.append('"grade": "brightness(1.08) contrast(1.02) saturate(1.05)",')
    elif any("darker" in n for n in notes):
        sugg.append('"grade": "contrast(1.15) brightness(.92) saturate(1.05)",')
    json.dump({"features": f, "videos": per, "nearest": near[:4], "base": best, "notes": notes, "suggest": sugg},
              open(os.path.join(out, "hcfeatures.json"), "w", encoding="utf-8"), indent=1)
    p = HS.preset(best)
    md = [f"# Head Cast style notes - {r['name']} ({r['id']})", "",
          f"Output the member asked for: {_hc_aspect(r)}. Measured on {len(per)} video(s) (a body stretch of each, 2.5 min max).", "",
          "| video | hard cuts / min | shots / min (incl. punch-ins) | brightness | saturation | face share |", "|---|---|---|---|---|---|"]
    md += [f"| {x['file']} | {x['cuts']} | {x['shots']} | {x['bright']} | {x['sat']} | {pct(x['face'])} |" for x in per]
    md += [f"| **mean** | {f['cuts']} | {f['shots']} | {f['bright']:.0f} | {f['sat']:.0f} | {pct(f['face'])} |", "",
           "Nearest built-in presets (distance, lower = closer): " + ", ".join(f"{n} ({d})" for d, n in near[:4]), "",
           f"**Base for HEADCAST: `{best}`** ({p['name']}: {p.get('tagline', '')})", "",
           "Differences vs the base:"] + [f"- {n}" for n in notes or ["none measured - the base already matches on cuts, light, colour and face share"]]
    md += ["", "Suggested HEADCAST overrides (check them on the sheets first):"] + [f"    {x}" for x in sugg or ["(none)"]]
    md += ["", "Next: `python -m app.reaper sheets " + r["id"] + "` and LOOK (caption kind / size / position, accent colour, titles, cards,",
           "stages, how often a graphic appears) -> `scaffold " + r["id"] + "` -> edit HEADCAST (only the keys that differ) -> `preview " + r["id"] + "` -> `done`.",
           "Rules: the style's name is the member's own; never the creator's name, logo, footage, music or copy in the style or a video."]
    open(os.path.join(out, "HEADCAST_NOTES.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(json.dumps({"features": f, "nearest": near[:3], "base": best, "notes": notes}, indent=1))
    print("wrote", os.path.join(out, "HEADCAST_NOTES.md"))


SCAFFOLD_HC = '''"""__NAME__ - a Head Cast Studio style trained with the Video Reaper (user_styles/__ID__/theme.py, stays on this computer).
HEADCAST = a preset in the studio/headcast_styles.py PRESETS schema: "base" = the nearest built-in preset (python -m app.reaper hcfeatures
__ID__ -> research/HEADCAST_NOTES.md), then ONLY the keys that differ, measured on the reference (sheets / seq / zoom).
studio.headcast_styles.preset("__ID__") merges it over the base; the editor: python -m studio.facecam new <slug> <raw> --style __ID__.
Keys (as in the built-in presets): c {ac, ac2, tx, mu, stage, line, card} colours - grade (CSS filter on the speaker) - vignette -
punch [scales] / punch_every s / push - captions {"16:9": {...}, "9:16": {mode words|keywords|off, n, kind, y, size}} (per aspect, only
what differs) - title lower|keyword|card|side|none - full (stage look) - full_max - every {title, slam, stat, sticker, note: s between
auto beats} - trans - music {bpm, db} - sfx {...} - polish {...} - faces [(family, file in library/fonts, weight)] + head / body / ui.
Never the creator's name, logo, footage, music or copy: "name" is the member's own name for the style.
"""

HEADCAST = {
    "base": "__BASE__",
    "name": "__NAME__",
    "tagline": "<one line in plain words: what the edit looks like>",
    "aspect": "__ASPECT__",
__NOTES__}
'''


def scaffold_hc(r):
    f = U.path(r["id"], "theme.py")
    if os.path.exists(f):
        sys.exit("theme.py already exists - edit it")
    fj = U.path(r["id"], "research", "hcfeatures.json")
    hf = json.load(open(fj, encoding="utf-8")) if os.path.exists(fj) else {}
    if not hf:
        print(f"[scaffold] no research/hcfeatures.json yet (python -m app.reaper hcfeatures {r['id']}): base gadzhi for now")
    notes = "".join(f"    # measured: {n}\n" for n in hf.get("notes") or []) + "".join(f"    # {x}\n" for x in hf.get("suggest") or [])
    txt = (SCAFFOLD_HC.replace("__ID__", r["id"]).replace("__NAME__", re.sub(r"[\\\s]+", " ", r["name"]).replace('"', "'")).replace("__BASE__", hf.get("base") or "gadzhi")
           .replace("__ASPECT__", _hc_aspect(r)).replace("__NOTES__", notes))
    open(f, "w", encoding="utf-8").write(txt)
    print("wrote", f, f"(base {hf.get('base') or 'gadzhi'})")


def _hc_sample(r, raw=None, use_ref=False):
    """(video, what, start, kind) for the Head Cast preview: --raw, else the member's newest Head Cast upload (their own recording), else
    - only with --use-ref - a stretch of the REFERENCE: then the preview shows the creator's footage, so it is marked private
    (request.json "preview_src": "reference") and studio/addons.py never packs it into a shared add-on"""
    if raw:
        if not os.path.exists(raw):
            sys.exit(f"no such video: {raw}")
        return os.path.abspath(raw), "the video you gave (--raw)", 0.0, "raw"
    rows = []
    for jf in glob.glob(os.path.join(ROOT, "projects", "*", "job.json")):
        try:
            j = json.load(open(jf, encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if isinstance(j, dict) and j.get("kind") == "headcast":
            for c in [j.get("audio")] + [os.path.basename(x) for x in glob.glob(os.path.join(os.path.dirname(jf), "raw.*"))]:
                if c and os.path.exists(os.path.join(os.path.dirname(jf), c)) and c.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v")):
                    rows.append((j.get("created") or 0, os.path.join(os.path.dirname(jf), c), j.get("slug"))); break
    if rows:
        _, f, slug = max(rows)
        return f, (f"the member's own recording (Head Cast request {slug}) - their face is in the preview: if they share this style as an "
                   "add-on, the preview goes with it (tell them)"), 0.0, "own"
    if not use_ref:
        sys.exit("no talking-head sample for the preview: the member has no Head Cast upload yet. Ask them for a short clip of themselves "
                 f"talking (or any clean talking-head clip you may use) -> python -m app.reaper preview {r['id']} --raw <clip>. Only for a "
                 "LOCAL look: --use-ref previews on a stretch of the reference (the creator's footage: marked private, never shared).")
    v = _hc_refs(r)[0]
    return v, "a stretch of the REFERENCE (the creator's footage: a LOCAL preview only, marked private, never packed into an add-on)", max(0.0, _dur(v) * 0.3), "reference"


def _free_ram_gb():
    try:
        from studio.clean_cuts import _ram_gb
        return _ram_gb()[1]
    except Exception:
        return None


def preview_hc(r, raw=None, secs=20.0, use_ref=False):
    """the Head Cast style on a short talking-head sample: studio.facecam new / ingest / cut / auto / make (--workers 2) -> preview.mp4
    (the first 15 s of the edit; a 20 s sample gives `auto` room for a title / card / stat beat inside the density limits)"""
    import shutil
    from studio import headcast_styles as HS
    sid = r["id"]
    p = HS.preset(sid)
    if not p or not p.get("user"):
        err = HS.user_style_error(sid)
        sys.exit(f"your style {sid} failed to load: {err}" if err else
                 f"theme.py has no working HEADCAST dict yet (python -m app.reaper scaffold {sid}, then edit it)")
    ram, disk = _free_ram_gb(), shutil.disk_usage(ROOT).free / 2 ** 30
    if disk < 8 or (ram is not None and ram < 3):
        sys.exit(f"not now: {disk:.0f} GB free disk (needs 8), {ram if ram is None else round(ram, 1)} GB free RAM (needs 3) - wait for the "
                 "other render / free space, then run preview again")
    src, what, a, kind = _hc_sample(r, raw, use_ref)
    secs = max(8.0, min(25.0, float(secs)))
    aspect = _hc_aspect(r)
    slug = f"_hcprev_{sid}"
    pd = os.path.join(ROOT, "projects", slug)
    shutil.rmtree(pd, ignore_errors=True)
    os.makedirs(U.path(sid, "research"), exist_ok=True)
    sample = U.path(sid, "research", "hc_sample.mp4")
    print(f"[preview] sample = {what}: {os.path.basename(src)} from {a:.1f} s, {secs:.0f} s, {aspect}", flush=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.2f}", "-t", f"{secs:.2f}", "-i", src, "-vf", "scale=-2:'min(1080,ih)'",
                    "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", sample], check=True)
    fc = lambda *x, check=True: subprocess.run([sys.executable, "-m", "studio.facecam", *x], cwd=ROOT, check=check)
    fc("new", slug, sample, "--style", sid, "--aspect", aspect)
    for step in ("ingest", "cut", "auto"):
        fc(step, slug)
    mk = fc("make", slug, "--workers", "2", check=False)       # build -> render -> sheet -> qc: a qc problem must not lose the render
    short = os.path.join(pd, "out", "short.mp4")
    if mk.returncode and not os.path.exists(short):
        sys.exit(f"facecam make failed (exit {mk.returncode}) and made no video - look at projects/{slug}/")
    if mk.returncode:
        print(f"[preview] WARNING: facecam make exited {mk.returncode} after the render (qc / sheet) - the preview uses out/short.mp4; "
              "read the [qc] lines above and LOOK at the sheet before `done`")
    outs = [short] if os.path.exists(short) else sorted((f for f in glob.glob(os.path.join(pd, "out", "*.mp4")) if not f.endswith("_raw.mp4")),
                                                         key=os.path.getmtime)
    if not outs:
        sys.exit(f"facecam made no video - look at projects/{slug}/")
    out = outs[-1]
    scale = "scale=1280:720" if aspect == "16:9" else "scale=720:1280"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-t", "15", "-vf", scale, "-c:v", "libx264", "-crf", "30", "-preset", "slow",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", U.path(sid, "preview.mp4")], check=True)
    t = min(3.0, _dur(out) / 3)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.1f}", "-i", out, "-frames:v", "1", "-vf", scale, "-q:v", "4", U.path(sid, "poster.jpg")], check=True)
    for nm in ("sheet.jpg", "beats.jpg", "cuts.jpg"):
        if os.path.exists(os.path.join(pd, "out", nm)):
            shutil.copy(os.path.join(pd, "out", nm), U.path(sid, "research", "hc_preview_" + nm))
    rq = U.read(sid); rq["preview_src"] = kind; U.write(rq)       # "reference" = the creator's footage: never shared (studio/addons.py)
    print("preview ready:", U.path(sid, "preview.mp4"), f"(sample: {what})\n| LOOK at", U.path(sid, "research", "hc_preview_sheet.jpg"),
          f"+ hc_preview_beats.jpg; fix theme.py HEADCAST and run preview again, or projects/{slug}/facecam.json + facecam make {slug} "
          f"(`done` removes projects/{slug})")


def _creator_names(r):
    """names that must never be in a member's style name / tagline: the reference channel (downloaded source / channel handle) + the
    creators the built-in presets were studied on"""
    from studio import headcast_styles as HS
    out = {x for p in HS.PRESETS.values() for x in [str(p.get("ref") or "").split(" (")[0]] if " " in x}
    out |= {x.replace("é", "e") for x in out}
    # single names too ("Denzel Bright", "Iman look", "Sanchez serif" passed before): every surname + the distinctive first names;
    # common first names (Alex, Dan, Chris, Ali, Leo, Louis, Graham) and plain words (Key, Stage, Diary) stay allowed - a member may
    # name a style after themselves. Matched as whole words.
    out |= {"gadzhi", "iman", "sander", "hormozi", "yomi", "denzel", "duff", "abdaal", "koe", "codie", "sanchez", "williamson", "stephan",
            "mrwhosetheboss", "bartlett", "doac"}
    out |= {"blackfiles", "black files", "shortary", "vzion"}            # the 3D documentary channels the doc3d looks were studied on
    src = r.get("source") or {}
    if src.get("uploader"):
        out.add(str(src["uploader"]))
    for k in ("channel_name", "ref_channel"):                            # a channel name the member typed on the form
        if r.get(k):
            out.add(str(r[k]))
    out |= _upload_names(r)
    c = r.get("channel") if isinstance(r.get("channel"), dict) else {}
    m = re.search(r"/@([\w.-]{3,})", str(c.get("url") or ""))
    if m:
        out.add(m.group(1))
    return {x.lower() for x in out if len(x) >= 3}


def _upload_names(r):
    """an uploaded / local reference has no uploader field: the channel name a downloader left in the file (artist / album_artist /
    uploader / channel tags) or beside it (<file>.info.json, <file>.title.txt: "Title - Channel" / "Channel: ...")"""
    out = set()
    files = [U.path(r["id"], f) for f in r.get("files") or []] + [str((r.get("source") or {}).get("path") or "")]
    for f in [x for x in files if x and os.path.exists(x)]:
        try:
            tg = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags", "-of", "json", f], capture_output=True,
                                           text=True, timeout=30).stdout or "{}").get("format", {}).get("tags", {})
        except Exception:                                              # noqa: BLE001 - a probe failure never blocks the check
            tg = {}
        out |= {str(v) for k, v in tg.items() if k.lower() in ("artist", "album_artist", "author", "uploader", "channel", "publisher") and v}
        base = os.path.splitext(f)[0]
        for side in (base + ".info.json", f + ".info.json"):
            if os.path.exists(side):
                try:
                    j = json.load(open(side, encoding="utf-8"))
                    out |= {str(j[k]) for k in ("uploader", "channel", "uploader_id") if j.get(k)}
                except Exception:                                      # noqa: BLE001
                    pass
        for side in (base + ".title.txt", f + ".title.txt"):
            if os.path.exists(side):
                t = open(side, encoding="utf-8", errors="replace").read().strip()
                m = re.search(r"(?:channel|by|uploader)\s*[:\-]\s*(.+)$", t, re.I | re.M) or re.search(r"\s[-|]\s([^-|]{3,40})$", t)
                if m:
                    out.add(m.group(1).strip())
    return {x.lstrip("@") for x in out}


def check_hc(r, mod, need_preview=True):
    from studio import headcast_styles as HS
    hc = getattr(mod, "HEADCAST", None)
    if not isinstance(hc, dict):
        return ["theme.py has no HEADCAST dict (python -m app.reaper scaffold <id> writes one)"]
    probs = []
    base = HS.ALIASES.get(str(hc.get("base") or "").lower(), str(hc.get("base") or "").lower())
    if base not in HS.PRESETS:
        probs.append(f"HEADCAST base {hc.get('base')!r} is not a built-in preset ({', '.join(HS.PRESETS)})")
    for k in ("name", "tagline"):
        v = str(hc.get(k) or "")
        if not v.strip() or v.strip().startswith("<"):
            probs.append(f"HEADCAST has no real {k}")
        vl = v.lower().replace("é", "e")
        bad = [n for n in _creator_names(r) if re.search(r"(?<![a-z0-9])" + re.escape(n) + r"(?![a-z0-9])", vl)]
        if bad:
            probs.append(f"HEADCAST {k} names a creator / channel ({', '.join(sorted(bad))}) - use the member's own words")
    p = HS.preset(r["id"])
    if not p or not p.get("user"):
        probs.append("studio.headcast_styles.preset(<id>) does not resolve this style")
    elif not isinstance(p.get("captions"), dict) or not {"16:9", "9:16"} <= set(p["captions"]):
        probs.append("HEADCAST captions must keep both aspects (16:9 and 9:16) - override per aspect only")
    if need_preview and not os.path.exists(U.path(r["id"], "preview.mp4")):
        probs.append(f"preview.mp4 missing (python -m app.reaper preview {r['id']})")
    return probs


def _theme_text(s):
    """a style's name / niche as theme.py writes it inside its strings - the module docstring, STYLE "name" / "niche", the planner
    text, demo()'s title (security report 1, H-05, 2026-11-22). A channel's display name becomes a style's name (the Channel
    Analyzer, the Niche Finder's Clone this style) and scaffold() wrote it there as it was: a name built as '"+str(print(1))+"' was
    code that ran on every import of studio.motion, a " or a trailing backslash a theme.py that never loaded. scaffold_hc's rule
    (runs of backslashes + white space -> one space, " -> '), and control characters dropped (white space ones -> a space)"""
    s = re.sub(r"[\x00-\x1f\x7f]", lambda m: " " if m.group().isspace() else "", str(s or ""))
    return re.sub(r"[\\\s]+", " ", s).replace('"', "'").strip()


def _style_literals(sid):
    """(H-05 defence in depth) theme.py READ with ast, never run: [] when its STYLE's "name" and "niche" are plain texts (or there is
    no STYLE dict to read: a Head Cast / clipper style, a broken file - check() says what the load says), else what is wrong. A
    theme.py scaffolded from a crafted channel name before _theme_text holds code there, and loading it would run that code"""
    import ast
    try:
        tree = ast.parse(open(U.path(sid, "theme.py"), encoding="utf-8").read())
    except (OSError, SyntaxError, ValueError):
        return []
    out = []
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)
                and any(isinstance(t, ast.Name) and t.id == "STYLE" for t in node.targets)):
            continue
        for k, v in zip(node.value.keys, node.value.values):
            if (isinstance(k, ast.Constant) and k.value in ("name", "niche")
                    and not (isinstance(v, ast.Constant) and isinstance(v.value, str))):
                out.append(f"theme.py line {v.lineno}: STYLE[{k.value!r}] is code, not a plain text ({ast.unparse(v)[:80]}) - it runs "
                           f"each time the studio loads this style, so check never loads it: write it as a plain \"...\" text")
    return out


def scaffold(r):
    if is_hc(r):
        return scaffold_hc(r)
    if is_stick(r):
        from studio import stickclone
        return stickclone.scaffold(r["id"])
    if is_doc3d(r):
        from studio import doc3dclone
        return doc3dclone.scaffold(r["id"])
    f = U.path(r["id"], "theme.py")
    if os.path.exists(f):
        sys.exit("theme.py already exists - edit it")
    name = _theme_text(r["name"]) or r["id"]                # (H-05: never the raw name - it could close the string it stands in)
    niche = _theme_text(r.get("niche")) or name
    open(f, "w", encoding="utf-8").write(SCAFFOLD.replace("__ID__", r["id"]).replace("__NAME__", name).replace("__NICHE__", niche))
    print("wrote", f)


def _old_reel(r):
    """(2026-11-15 review) a request `drawn` switched: its preview.mp4 must be the look's own reel, made after the switch - the catalog
    reel it had passed `done` and showed stock footage as the drawn look -> the problem, or None"""
    f, p = r.get("drawn_from"), os.path.join(U.DIR, r["id"], "preview.mp4")
    if not isinstance(f, dict) or not os.path.exists(p) or os.path.getmtime(p) >= float(f.get("at") or 0) - 1:
        return None
    return (f"preview.mp4 is older than the switch to a {'3D' if is_doc3d(r) else 'drawn'} look (python -m app.reaper drawn): the catalog "
            f"reel, not this look - python -m studio.{'doc3dclone' if is_doc3d(r) else 'stickclone'} preview {r['id']}"
            + (" --from <the sample's out/video.mp4>" if is_doc3d(r) else ""))


def check(r, need_preview=True):
    problems = []
    if is_stick(r):                                       # a stickman look: theme.json STICKMAN loads + the preview reel
        from studio.stickman import themes as T
        th = T.load_user(r["id"])
        if not th:
            return [f"user_styles/{r['id']}/theme.json (STICKMAN with a 'scene' dict) missing or broken"]
        for k in ("fig", "accept"):
            if k not in th:
                problems.append(f"STICKMAN has no {k}")
        if need_preview and not os.path.exists(U.path(r["id"], "preview.mp4")):
            problems.append(f"preview.mp4 missing (python -m studio.stickclone preview {r['id']})")
        elif need_preview and _old_reel(r):
            problems.append(_old_reel(r))
        return problems
    if is_doc3d(r):                                       # a 3D documentary look: theme.json DOC3D loads + resolves + the preview reel
        return check_doc3d(r, need_preview)
    lit = _style_literals(r["id"])                        # (H-05: a STYLE name / niche that is code - refused before any load)
    if lit:
        return lit
    try:
        mod = U._load(r["id"])
    except Exception as e:
        return [f"theme.py does not load: {e}"]
    if not mod:
        return ["theme.py missing"]
    if is_hc(r):                                          # a Head Cast Studio style: HEADCAST preset dict (studio/headcast_styles.py)
        return check_hc(r, mod, need_preview)
    if r.get("format") == "short":                        # a clipper style: CLIP dict used by studio/clipper.py
        clip = getattr(mod, "CLIP", None)
        if not clip:
            return ["theme.py has no CLIP dict (clipper style, see studio/clipstyles.py for the keys)"]
        for k in ("name", "layout", "caption", "css", "faces"):
            if k not in clip:
                problems.append(f"CLIP has no {k}")
        if need_preview and not os.path.exists(U.path(r["id"], "preview.mp4")):
            problems.append("preview.mp4 missing (render a short with python -m studio.clipper, then copy it as preview.mp4 720x1280)")
        return problems
    for k in ("THEME", "TEMPLATES", "STYLE", "demo"):
        if not hasattr(mod, k):
            problems.append(f"theme.py has no {k}")
    for fn in getattr(mod, "TEMPLATES", []):
        if not fn.__name__.startswith(r["id"] + "_"):
            problems.append(f"template {fn.__name__} must be named {r['id']}_<what> (avoids clashes with built-in templates)")
        key = getattr(fn, "_reap_borrowed", None)         # a borrowed catalog template (python -m app.reaper borrow): its source here?
        if key:
            try:
                from studio import animbuilder_rt as _RT
                gone = _RT.source(getattr(fn, "_reap_pick", None) or {}) is None
            except Exception:                             # noqa: BLE001
                gone = True
            if gone:
                problems.append(f"theme.py borrows {key} as {fn.__name__}, and that template is not on this PC (its style was removed or "
                                f"renamed): it would draw nothing - borrow it again (python -m app.reaper borrow {r['id']} --find "
                                f"\"<what>\") or drop it (borrow {r['id']} --drop {fn.__name__})")
        if getattr(fn, "_reap_kit", None):                # 2026-11-16: a Reaper kit pick (studio/reapkit.py, ON since 2026-11-27) that
            from studio import reapkit as _RK              # cannot draw here (locked, a device this studio lacks) - said, done refuses
            problems += _RK.check_pick(r["id"], fn)
    with contextlib.suppress(OSError):                    # 2026-11-16 review: theme.py's own code that calls the kit (outside its KIT
        _tt = open(U.path(r["id"], "theme.py"), encoding="utf-8").read()   # block) while it is locked - said, done refuses
        if "reapkit" in _tt or "_RK" in _tt:
            from studio import reapkit as _RK
            problems += _RK.check_theme(r["id"], _tt)
    st = getattr(mod, "STYLE", {}) or {}
    for k in ("name", "niche", "tagline", "description", "templates", "plan", "shot_len", "planner"):
        if k not in st:
            problems.append(f"STYLE has no {k}")
    tn = [getattr(fn, "__name__", "") for fn in getattr(mod, "TEMPLATES", []) or []]
    if (tn and "planner" in st and not r.get("anim_builder")        # (an Animation Builder style: studio/animbuilder.py check judges it)
            and not any(re.search(r"\b" + re.escape(n) + r"\b", st.get("planner") or "") for n in tn)):
        problems.append(f"STYLE['planner'] names none of its TEMPLATES ({', '.join(tn[:6])}{' ...' if len(tn) > 6 else ''}): the "
                        "planners would never use them - its videos would come out with footage and generic overlays only (2026-11-22, "
                        "the owner's Signal). Name each one in the planner notes: when to use it + its JSON ({\"type\": \"<name>\", ...})")
    if need_preview and not os.path.exists(U.path(r["id"], "preview.mp4")):
        problems.append("preview.mp4 missing (python -m app.reaper preview <id>)")
    return problems


def template_warnings(r):
    """(2026-11-16) what `python -m app.reaper check <id>` and `done <id>` (the review of fd9c5e9: the flow show prints ends with done)
    add about a reaped catalog style's own templates, as WARNING lines - never a refusal (check() and done's checks are unchanged): a
    template whose `hold` is a NUMBER of its own (its seconds on screen) and is not drawn for a Hold (gtakit.takes_hold - R2, bug
    mwelel3h: `hold` is the renderer's word for staying on through the next cuts, and a member's chapter card that got a Hold stopped
    every part on `hold + 1.4`) -> `life` or `hold_s`; a list template that cannot show each line on its word (tplsync.list_hint - R4,
    bug mwdmfoyt: a member's stack came in at its own pace). Judged as the renderer meets them: a NICHE MATCH copy linked to the
    catalog template it calls (user_styles._link_catalog, as studio.motion links it - gta_reveal_cards' hold=0 IS a Hold); a borrowed
    / Animation Builder wrapper belongs to the style it comes from."""
    import inspect
    if is_stick(r) or is_doc3d(r) or is_hc(r) or r.get("format") == "short" or r.get("anim_builder") or _style_literals(r["id"]):
        return []                                         # (_style_literals: check() refuses it unloaded - H-05)
    try:
        mod = U._load(r["id"])
        from studio import gtakit as GK, motion as M, tplsync as TS
    except Exception:                                     # noqa: BLE001 - (check() says what does not load)
        return []
    if not mod:
        return []
    with contextlib.suppress(Exception):
        U._link_catalog(M, mod)
    out = []
    for fn in getattr(mod, "TEMPLATES", None) or []:
        name = getattr(fn, "__name__", "")
        if not callable(fn) or getattr(fn, "_reap_borrowed", None) or getattr(fn, "_ab_wrapper", False):
            continue
        try:
            ps = inspect.signature(fn).parameters
        except (TypeError, ValueError):
            continue
        d = ps["hold"].default if "hold" in ps else None
        if isinstance(d, (int, float)) and not isinstance(d, bool) and not GK.takes_hold(fn):
            out.append(f"{name}(..., hold={d!r}): `hold` is reserved - the renderer's word for staying on through the next cuts (a "
                       f"gtakit.Hold for a template drawn for one). This one gets its own number, but call its seconds on screen `life` "
                       f"or `hold_s` (theme.py, demo() and STYLE's planner text) - or set {name}.hold_span = True when it is drawn "
                       f"for a Hold (studio/gtakit.py)")
        hint = TS.list_hint(fn, ps)
        if hint:
            out.append(f"{name} shows its list at its own pace, never each line as it is said: {hint}")
    return out


def check_doc3d(r, need_preview=True):
    from studio.doc3d import looks as LK
    th = LK.load_user(r["id"])
    if not th:
        return [f"user_styles/{r['id']}/theme.json (a DOC3D dict) missing or broken (python -m studio.doc3dclone scaffold {r['id']})"]
    probs = []
    for k in ("name", "tagline", "accept"):
        v = str(th.get(k) or "")
        if not v.strip() or "<" in v:
            probs.append(f"DOC3D {k} is still a placeholder - write it by eye")
    words = f"{th.get('name', '')} {th.get('tagline', '')}".lower()
    bad = [n for n in _creator_names(r) if re.search(r"(?<![a-z0-9])" + re.escape(n) + r"(?![a-z0-9])", words)]
    if bad:
        probs.append(f"DOC3D name / tagline names the reference channel ({', '.join(sorted(bad))}) - use the member's own words")
    try:
        lk = dict(th.get("look") or {})
        if lk.get("preset"):
            import studio.doc3d as D
            D.resolve_look(lk)
    except SystemExit as e:
        probs.append(f"DOC3D look does not resolve: {e}")
    for nm, st in (th.get("sets") or {}).items():
        if not isinstance(st, dict) or st.get("type") not in ("diorama", "map", "studio", "room", "street"):
            probs.append(f"set template {nm}: unknown type {(st or {}).get('type') if isinstance(st, dict) else st!r}")
    if need_preview and not os.path.exists(U.path(r["id"], "preview.mp4")):
        probs.append(f"preview.mp4 missing (python -m studio.doc3dclone preview {r['id']} --from <the sample's out/video.mp4>)")
    elif need_preview and _old_reel(r):
        probs.append(_old_reel(r))
    return probs


# ============================================================ the preview IS a real render (2026-11-14)
# Two members' reaps of a GTA 6 channel: demo() laid the clean clips back to back (a foot() helper) and the reel never went through
# the renderer, so compare_NN.jpg never showed what a real video does to the style - the push / punch-ins on every clip, a fade on
# every cut, the templates' timing. Now demo() is recorded and turned into a plan that hf_build builds like any video (with the
# STYLE's plan keys - studio/stylekeys.py), and that page is the reel. A demo the renderer cannot follow: its own page + a WARNING.
PREV = "_reapprev_"                                       # projects/_reapprev_<id>: the preview's own build (removed by `done`)
MIN_SHOT = 0.8                                            # a 2nd template this soon on one clip: one template per shot (left out)
REEL_MEDIA0 = 0.3                                         # hf_build plays every shot clip from 0.3 s of its file (data-media-start)
PREVIEW_V = 3                                             # research/preview.json: 2 = the demo's own footage timing + each template's
#                                                           place in the reel ("reel" -> "end") + the ones it left out (2026-11-15);
#                                                           3 = a template the renderer skipped / whose call drew nothing is left out
#                                                           with why (2026-11-16, the phase 2 landing review fixes 2: a v2 record
#                                                           listed it as drawn - done passed its device; _reel_rules asks for a new one)
#                                                           2026-11-26 (the Designer's fix 7): a row's "built" - when a designed
#                                                           template's last element is in - came with no new version: an older
#                                                           record has none (compare keeps its "ours"); v4 would refuse every
#                                                           member's reap in progress


def _kit_locked(e):
    """(2026-11-17 round 2) e is Rona Studio kit's lock refusing a template on this PC (studio/reapkit.py LOCKED_MSG) - never another
    error of a template"""
    try:
        from studio import reapkit as RK
    except Exception:                                     # noqa: BLE001 - no kit here: no lock to meet
        return False
    return RK.LOCKED_MSG in str(e)


def _demo_record(mod, hf):
    """run theme.py demo(hf) and record what it lays out: every call it makes of one of its TEMPLATES (name, t0, dur, the params it
    gave), the footage it lays itself (its own top-level <video> clips / ctx.bg pictures: file, t0, dur, kind) and the reel's length
    (M.page). The demo's own page is written as always (the fallback)."""
    import inspect
    from studio import motion as M
    from studio import gtakit as GK
    rec = {"calls": [], "foot": [], "total": None, "depth": 0, "bad": [], "locked": [], "copies": {}}
    real_ctx, real_page, ctxs = M.Ctx, M.page, []

    class _Els(list):
        """ctx.els that remembers, for every element, whether the demo laid it itself (not one of its templates)"""
        def _mark(self, n, at=None):
            top = self.__dict__.setdefault("top", [])
            v = [rec["depth"] == 0] * n
            if at is None:
                top.extend(v)
            else:
                top[at:at] = v

        def append(self, x):
            self._mark(1)
            super().append(x)

        def insert(self, i, x):
            self._mark(1, i if i >= 0 else max(0, len(self) + i))
            super().insert(i, x)

        def extend(self, xs):
            xs = list(xs)
            self._mark(len(xs))
            super().extend(xs)

        def __iadd__(self, xs):
            self.extend(xs)
            return self

        def pop(self, i=-1):
            self.__dict__.setdefault("top", []).pop(i)
            return super().pop(i)

        def __delitem__(self, i):
            del self.__dict__.setdefault("top", [])[i]
            super().__delitem__(i)

        def remove(self, x):
            del self[self.index(x)]

    class _Ctx(real_ctx):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.els = _Els()
            ctxs.append(self)

        def media(self, src):                             # (2026-11-17) which file each copy in media/ is: _demo_plan finds an
            rel = super().media(src)                      # official clip's moment by the file demo() cut (gtakit.pack_cut)
            rec["copies"][os.path.join(self.hf, *rel.split("/"))] = src
            return rel

    def _page(ctx, total, *a, **k):
        rec["total"] = float(total)
        return real_page(ctx, total, *a, **k)

    def wrap(fn):
        sig = inspect.signature(fn)
        names = list(sig.parameters)

        def w(*a, **k):
            top = rec["depth"] == 0
            if top:
                try:
                    args = dict(sig.bind(*a, **k).arguments)
                    args.pop(names[0], None)
                    t0, dur = float(args.pop(names[1])), float(args.pop(names[2]))
                    for n_, p_ in sig.parameters.items():
                        if n_ in args and p_.kind == p_.VAR_KEYWORD:
                            args.update(args.pop(n_))
                        elif n_ in args and p_.kind == p_.VAR_POSITIONAL:
                            raise TypeError(f"*{n_}: values without a name a plan can give")
                    # (2026-11-17, review fixes) a gtakit.Hold - a demo holds its template over the next cuts as hf_build does
                    # (Hold.demo, dur = the held length) - is the plan's hold hf_build resolves into it: the cuts it spans. It was
                    # no JSON: gta_briefing's and gta_guide's reels stayed the demo's own page, never the renderer's camera
                    args = {n_: (v_.n if isinstance(v_, GK.Hold) else v_) for n_, v_ in args.items()}
                    json.dumps(args)                       # (a plan.json holds it - a Python object there cannot be rendered)
                    rec["calls"].append((fn.__name__, t0, dur, args))
                except (TypeError, ValueError, KeyError, IndexError) as e:
                    rec["bad"].append(f"{fn.__name__}: {type(e).__name__}: {str(e)[:120]}")
            rec["depth"] += 1
            try:
                return fn(*a, **k)
            except ValueError as e:
                # 2026-11-17 (the Glooby re-reap, round 2 - kitfast/rr3_preview1.log): a template Rona Studio kit's LOCK refuses (a
                # pick of a device locked on this PC - a layout device while only the followers are open, any pick with both
                # switches off - or a style's own code that calls the kit) stopped the whole preview with this ValueError. Its
                # call stays recorded: the reel's build skips it on its shot with the renderer's ONE warning line (the shot keeps
                # its footage) and the record says why - the demo goes on
                if top and _kit_locked(e):
                    rec["locked"].append((fn.__name__, f"{type(e).__name__}: {str(e)[:160]}"))
                    return None
                raise
            finally:
                rec["depth"] -= 1
        w.__name__ = fn.__name__
        w.__dict__.update(getattr(fn, "__dict__", {}))   # (2026-11-17, review fixes) the template's own attributes: a demo reads
        return w                                         # its hold_after (gta_reveal's Hold.demo(after=...) stopped the preview)
    lst = getattr(mod, "TEMPLATES", None)
    saved_list = list(lst) if isinstance(lst, list) else None
    wrapped, saved_mod, saved_m = {}, {}, {}
    for f in saved_list or []:
        try:
            wrapped[f.__name__] = wrap(f)
        except (TypeError, ValueError, AttributeError):    # (no signature: called as it is, never recorded)
            continue
    try:
        M.Ctx, M.page = _Ctx, _page
        for n_, w_ in wrapped.items():                     # the demo calls them by name - from theme.py or from studio.motion
            if callable(getattr(mod, n_, None)):
                saved_mod[n_] = getattr(mod, n_)
                setattr(mod, n_, w_)
            if callable(getattr(M, n_, None)):
                saved_m[n_] = getattr(M, n_)
                setattr(M, n_, w_)
        if saved_list is not None:
            lst[:] = [wrapped.get(getattr(f, "__name__", ""), f) for f in saved_list]
        mod.demo(hf)
    finally:
        M.Ctx, M.page = real_ctx, real_page
        for n_, f in saved_mod.items():
            setattr(mod, n_, f)
        for n_, f in saved_m.items():
            setattr(M, n_, f)
        if saved_list is not None:
            lst[:] = saved_list
    for c in ctxs:
        for e, top in zip(list(c.els), getattr(c.els, "top", None) or []):
            m = re.search(r'<(video|img)\b[^>]*?\ssrc="(media/[^"]+)"', e) if top else None
            ds, dd = re.search(r'data-start="([\d.]+)"', e), re.search(r'data-duration="([\d.]+)"', e)
            if not (m and ds and dd) or (m.group(1).lower() == "img" and not re.search(r'<img\b[^>]*\bclass="[^"]*\bfull\b', e)):
                continue                                   # (a picture the demo draws as decoration is no footage)
            f = os.path.join(c.hf, *m.group(2).split("/"))
            ms = re.search(r'data-media-start="([\d.]+)"', e)   # (where in its file the demo plays it from: ctx.bg(start=...) too)
            if os.path.isfile(f):
                rec["foot"].append((f, float(ds.group(1)), float(dd.group(1)), "video" if m.group(1).lower() == "video" else "image",
                                    float(ms.group(1)) if ms else 0.0))
    return rec


def _anchor(tp):
    """the word a template shows (its number >= 10, else its first name word): said where the demo put it, the renderer lands it there"""
    from studio import tplsync as TS
    nums = TS._tpl_nums(tp)
    if nums:
        v = sorted(nums)[0]
        return str(int(v)) if float(v).is_integer() else f"{v:g}"
    toks = TS._name_toks(tp)
    return toks[0] if toks else None


def _demo_plan(r, mod, rec, hf):
    """the recorded demo -> a real project (plan, sources, words, total, files, notes, demo times). Its footage and the gaps between
    become shots at the demo's own times; each template goes on the shot it starts in - a stage template in a gap on a shot of its
    own (the clip before it under the stage, as the planner gives every shot footage), a 2nd template on one clip on a shot of its own
    (that clip carries on) - with the word it shows said where the demo put it, so hf_build lands it there whenever its own rules
    (tplsync, the style's "lands") do. ValueError = the renderer cannot follow this demo (why)."""
    from studio import tplsync as TS
    from studio import styles as SS
    from studio import stylekeys as SK
    from studio import gtakit as GK
    st, th = getattr(mod, "STYLE", None), getattr(mod, "THEME", None)
    if not isinstance(st, dict) or not isinstance(th, dict):
        raise ValueError("theme.py has no STYLE / THEME")
    # (2026-11-17, bug mwjmxkk5 follow-up) a clip / still demo() cut from Rockstar's pack through gtakit.pack_vf (its out=) carries its
    # moment into the reel's sources ("gta6", + its own "hud"): hf_build gives it the camera a member's video gives that moment
    # (data-cam="pack", one push to 1.06; a HUD moment the 1.2 % drift), never the plain video camera's 1.40 punch-in. Its file stays
    # the demo's own cut (framing, slow-down, timing); a file pack_vf never framed stays {"platform": "demo"} as before
    pack_of = lambda p: GK.pack_cut((rec.get("copies") or {}).get(p, p)) if p else None   # noqa: E731
    if rec["bad"]:
        raise ValueError("; ".join(rec["bad"][:3]))
    calls = sorted(rec["calls"], key=lambda c: c[1])
    if not calls:
        raise ValueError("demo() calls none of its TEMPLATES itself")
    foot = sorted(rec["foot"], key=lambda f: f[1])
    total = rec["total"] or max([c[1] + c[2] for c in calls] + [f[1] + f[2] for f in foot])
    seg = lambda t: next((f for f in foot if f[1] - 1e-3 <= t < f[1] + f[2] - 1e-3), None)
    cuts, notes = {}, []                                  # shot start -> [its footage segment, the template that starts it]

    def mark(t, f, c=None):
        t = round(max(0.0, t), 3)
        if t < total - 0.1:
            old = cuts.get(t) or [None, None]
            cuts[t] = [f if f is not None else old[0], c or old[1]]
    mark(0.0, seg(0.0))
    for f in foot:
        mark(f[1], f)
        if not any(abs(g[1] - (f[1] + f[2])) < 1e-3 for g in foot):
            mark(f[1] + f[2], None)                       # (a gap after the clip)
    on_clip, late, dropped = {}, {}, []
    for c in calls:
        f = seg(c[1])
        if f is None:                                     # a stage template: no clip of the demo under it
            mark(c[1], None, c)
        elif id(f) not in on_clip:                        # the clip's template: from its cut, on its word when it comes later
            on_clip[id(f)] = c
            if c[1] - f[1] <= 0.05:
                mark(f[1], f, c)
            else:
                late[round(f[1], 3)] = c
        elif c[1] - max([f[1]] + [x[1] for x in calls if seg(x[1]) is f and x[1] < c[1]]) < MIN_SHOT:
            why = f"it starts {c[1] - f[1]:.2f} s into a clip that already shows a template - the renderer draws ONE template per shot"
            notes.append(f"{c[0]} at {c[1]:.2f} s is left out: {why} (give it a clip of its own in demo())")
            dropped.append({"type": c[0], "demo": round(c[1], 3), "demo_end": round(c[1] + c[2], 3), "why": why,
                            "cause": "shot"})                     # (2026-11-16, fixes 2: its remedy IS a clip of its own - _reel_miss)
        else:
            mark(c[1], f, c)                              # a 2nd template on one clip: a shot of its own, the clip carries on
    times = sorted(cuts)
    demo_src = U.path(r["id"], "demo_src")
    spare = sorted(os.path.join(demo_src, x) for x in os.listdir(demo_src)
                   if x.lower().endswith((".mp4", ".mov", ".webm", ".m4v"))) if os.path.isdir(demo_src) else []
    shots, reg, files, words, demo_at, lens, media = [], {}, {}, [], {}, {}, {}
    fix = lambda v: (os.path.join(hf, *v.split("/")) if isinstance(v, str) and v.startswith("media/") and
                     os.path.isfile(os.path.join(hf, *v.split("/"))) else [fix(x) for x in v] if isinstance(v, list) else v)
    for i, t in enumerate(times):
        end = times[i + 1] if i + 1 < len(times) else total
        f, c = cuts[t]
        c = c or late.get(t)
        sid = i + 1
        s = {"id": sid, "start": t, "kind": "video", "queries": ["demo"], "must_show": "demo shot", "overlays": []}
        # 2026-11-16 review: a follower (fn.shot_cam - Rona Studio kit's ring / bracket / spotlight) that demo() gave its own clip (src=)
        # with no clip laid under it: THAT clip is its shot's footage, from its start as the demo measured it - the renderer follows the
        # shot's picture, never src (the first demo_src clip it got had no face: the reel skipped it)
        own = fix((c[3] or {}).get("src")) if f is None and c else None
        own = own if isinstance(own, str) and os.path.isfile(own) and getattr(getattr(mod, c[0], None), "shot_cam", False) else None
        if f is not None:
            src, kind, off = f[0], f[3], max(0.0, t - f[1])
        elif own:
            src, kind, off = own, ("video" if own.lower().endswith((".mp4", ".mov", ".webm", ".m4v", ".mkv")) else "image"), 0.0
        else:                                             # a stage in a gap: footage under the stage - the nearest clip before it,
            need = end - t + 0.9                          # else after it, else a demo_src clip, long enough not to be slowed down;
            cands = ([g for g in reversed(foot) if g[1] < t] + [g for g in foot if g[1] >= t]   # none is: a still of the nearest one
                     + [(x, 0.0, 0.0, "video", 0.0) for x in spare])
            ln_ = lambda p: lens[p] if p in lens else lens.setdefault(p, _dur(p))
            g = next((g for g in cands if g[3] != "video" or ln_(g[0]) >= need), None)
            src, kind, off = (g[0], g[3], 0.0) if g else ((cands[0][0], "image", -1.0) if cands else (None, None, 0.0))
        if src:
            name = f"c{sid}_" + re.sub(r"[^\w.-]", "_", os.path.basename(src)) + (".jpg" if off < 0 else "")
            # the moment of its file the demo shows at this cut (its own data-media-start + how far into the clip the shot starts);
            # a stage's footage in a gap is no moment of the demo (it plays from its start)
            media[sid] = (name, src, kind, off < 0, (f[4] if len(f) > 4 else 0.0) + off if f is not None else (0.0 if own else None))
            reg[str(sid)] = {"platform": "demo", "title": "demo clip", "file": f"pool/{name}", "kind": kind, "from": 0,
                             "to": round(end - t + 1.0, 2), **(pack_of(src) or {})}
            s["kind"] = "video" if kind == "video" else "image"
        if c:
            tp = {"type": c[0], **{k: fix(v) for k, v in c[3].items()}}
            s["template"] = tp
            demo_at[sid] = (c[1], c[1] + c[2])
            if c[1] > t + 0.05:
                w = _anchor(tp)
                if w:
                    words.append({"w": w, "s": round(c[1] + TS.LEAD, 3), "e": round(c[1] + TS.LEAD + 0.3, 3)})
                else:
                    notes.append(f"{c[0]}: no word it shows (a number of 10 or more, a name) - the renderer starts it on its cut, "
                                 f"{c[1] - t:.2f} s before the demo did")
        shots.append(s)
    sp = {k: v for k, v in (st.get("plan") or {}).items() if k not in ("smash_every", "whip_every")}
    plan = {"subject": "", "da": {"accent": th.get("accent") or "#FFFFFF", "background": th.get("background") or "#0A0A0A",
                                  "text": "#FFFFFF"},
            **SS.BASE_PLAN, **sp, "motion": True, "theme": r["id"], "style": r["id"], "captions": False, "word_captions": False,
            "shots": shots}
    # (2026-11-17, review fixes) a reel of Rockstar's official footage (its sources carry their pack moment: pack_of) is a GTA 6 video -
    # studio.gta6.six_video read the preview's empty words.json as "not about GTA 6" and gtakit.no_six blanked gta_countdown's "GTA 6"
    # chip (the demo's own page keeps it); a STYLE whose plan says "gta6" decides that itself
    if "gta6" not in plan and any(GK.pack_moment(e) for e in reg.values()):
        plan["gta6"] = True
    # each shot clip as the renderer plays it (2026-11-15 review: the reel showed every clip 0.72 s further in than demo() laid it, and
    # a demo clip cut to the length the demo shows was slowed 1.3-1.7x): hf_build starts a clip `lead` s before its cut (0.42 s, a
    # longer dissolve of the style's) and plays its file from REEL_MEDIA0 s - the pool copy starts that much before the demo's own
    # moment (its first frame held when the demo's file starts later) and is long enough for the whole shot (its last frame held)
    cutg = SK.cut_grammar(plan, shots, log=None)
    for k, s in enumerate(shots):
        m = media.get(s["id"])
        if not m:
            continue
        name, src, kind, still, moment = m
        end = shots[k + 1]["start"] if k + 1 < len(shots) else total
        lead = ((SK.lead(plan, cutg, s, k) if (cutg and cutg.get(s["id"])) else SK.T) if k else 0.0)
        pre = min(lead, float(s["start"]))                # (hf_build: the clip starts at max(cut - lead, 0))
        files[name] = {"src": src, "kind": kind, "still": still,
                       "from": round(moment - REEL_MEDIA0 - pre, 3) if moment is not None else 0.0,
                       "len": round(REEL_MEDIA0 + pre + (end - float(s["start"])) + 0.3, 3), "pre": round(pre, 3)}
    return plan, reg, sorted(words, key=lambda w: w["s"]), total, files, notes, demo_at, dropped


class _Said:
    """sys.stdout while the preview's hf_build runs: every line printed as always, and kept - why a template is not in the reel (its
    skip line, what a call that drew nothing said) goes into research/preview.json (2026-11-16, the phase 2 landing review fixes 2)"""
    def __init__(self, out):
        self.out, self.parts = out, []

    def write(self, s):
        self.parts.append(s)
        return self.out.write(s)

    def __getattr__(self, name):
        return getattr(self.out, name)


def _preview_build(r, mod, hf):
    """the reel's page, built the way a real video is: demo() recorded -> a plan -> hf_build (projects/_reapprev_<id>, the STYLE's
    plan keys included) -> (its hf folder, research/preview.json's record); (None, record) = the demo's own page (why)"""
    import shutil
    import wave
    from studio import stylekeys as SK
    rec = _demo_record(mod, hf)
    info = {"through": "demo", "at": round(time.time(), 1)}
    if r.get("anim_builder"):
        return None, dict(info, why="an Animation Builder reel (its own page)", quiet=True)
    if not isinstance(getattr(mod, "STYLE", None), dict) or not getattr(mod, "TEMPLATES", None):
        return None, dict(info, why="theme.py has no STYLE / TEMPLATES", quiet=True)
    try:
        plan, reg, words, total, files, notes, demo_at, dropped = _demo_plan(r, mod, rec, hf)
    except (ValueError, OSError) as e:
        for n_, why_ in rec.get("locked") or []:          # (2026-11-17 round 2: no build to skip a locked kit pick in its own line -
            print(f"[preview]   WARNING {n_} skipped - {why_} (it stays its own footage)")   # said here, once)
        return None, dict(info, why=str(e))
    slug = PREV + r["id"]
    proj = os.path.join(ROOT, "projects", slug)
    shutil.rmtree(proj, ignore_errors=True)
    os.makedirs(os.path.join(proj, "pool"), exist_ok=True)
    for name, m in files.items():
        src, dst = m["src"], os.path.join(proj, "pool", name)
        if m["still"]:                                    # (a still of a clip under a stage: no clip is long enough for the gap)
            rr = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.3", "-i", src, "-frames:v", "1", "-q:v", "3", dst],
                                capture_output=True)
            if rr.returncode or not os.path.isfile(dst):
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-frames:v", "1", "-q:v", "3", dst], capture_output=True)
            continue
        if m["kind"] == "video" and src.lower().endswith((".mp4", ".mov", ".webm", ".m4v")) and _demo_clip(src, dst, m["from"], m["len"]):
            continue
        shutil.copy(src, dst)
    wav = os.path.join(proj, "voice.wav")
    with wave.open(wav, "w") as w_:                       # (a demo has no voice-over: a silent one of the reel's length)
        w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(16000)
        w_.writeframes(b"\0\0" * int(16000 * (total + 0.5)))
    json.dump(plan, open(os.path.join(proj, "plan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(reg, open(os.path.join(proj, "sources.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump({"words": words, "duration": round(max(total - 0.4, 0.5), 3), "audio": wav},
              open(os.path.join(proj, "words.json"), "w", encoding="utf-8"), ensure_ascii=False)
    from studio import motion as M, hf_build as HB
    M.THEMES[r["id"]] = mod.THEME                         # this style as theme.py holds it NOW (an older load of it may still be
    for f in getattr(mod, "TEMPLATES", []) or []:         # on studio.motion in a long-running process)
        if f.__name__ != "reaper_scene":                  # (the scenes' one interpreter is never a member's - RI3 SC1 review)
            setattr(M, f.__name__, f)
    with contextlib.suppress(Exception):
        U._link_catalog(M, mod)
    drawn, depth, held = [], [0], {}                      # every template the build draws, where it really is: (type, t0, dur)
    blank = []                                            # ... and every call that returned having drawn nothing (2026-11-16 below)
    failed = []                                           # ... and every call that raised - hf_build skipped it: (type, t0, its error)
    built_of = {}                                         # ... and when each drawn call's last element is in: (type, t0) -> s
    said = _Said(sys.stdout)                              # (the build's lines, printed as always and kept: why a template is not drawn)
    # a template ON its shot's cut that plays the shot's own pool clip (a bg / src demo() left empty - hf_build fills it with that
    # clip): its copy starts where the shot clip shows the demo's moment (2026-11-15 review 2: the pool clip starts 0.72 s before the
    # demo's moment for the shot clip's lead-in, so ctx.bg(start=0) held its first frame 0.3-0.72 s and then ran that much behind).
    # hf_build re-times a template that starts AFTER its cut itself (tplsync.carry_footage); this does the same for one on the cut
    from studio import tplsync as TS
    cut_of = {}                                           # shot start -> (its pool clip, its clip's start in the reel)
    for s in plan["shots"]:
        rg = reg.get(str(s["id"])) or {}
        m = files.get(os.path.basename(str(rg.get("file") or "")))
        if m and m["kind"] == "video" and not m["still"]:
            cut_of[round(float(s["start"]), 3)] = (rg["file"], float(s["start"]) - float(m.get("pre") or 0.0))

    def _rec(fn):
        @functools.wraps(fn)                              # (its signature, name, module and attributes: hf_build reads them)
        def w(*a, **k):
            top, n0, j0, p0 = depth[0] == 0, 0, 0, len(said.parts)
            if top:
                n0 = len(getattr(a[0], "els", None) or []) if a else 0
                j0 = len(getattr(a[0], "js", None) or []) if a else 0
                with contextlib.suppress(Exception):      # 2026-11-26 (the Designer's fix 7): when THIS call's last
                    a[0]._built_at = None                 # element is in, never an earlier one's (ctx._built_at, below)
            depth[0] += 1
            try:
                out = fn(*a, **k)
            except Exception as e:                        # 2026-11-16 (the landing review fixes 2): hf_build skips it - its error goes
                if top:                                   # into left_out (check / done print the record, no build log)
                    with contextlib.suppress(TypeError, ValueError, IndexError, KeyError):
                        failed.append((fn.__name__, float(a[1] if len(a) > 1 else k["t0"]), f"{type(e).__name__}: {str(e)[:160]}"))
                raise
            finally:
                depth[0] -= 1
            if top:                                       # 2026-11-16 review: recorded once it RETURNED - one hf_build skipped (it
                with contextlib.suppress(TypeError, ValueError, IndexError, KeyError):   # raised) was listed as drawn
                    c_ = a[0] if a else None              # 2026-11-16 (the phase 2 landing review): ... and DREW something - a call that
                    #   returned having drawn nothing (a borrowed template's skip, phase 3's locked device, a park around one) was drawn
                    grew = len(getattr(c_, "els", None) or []) > n0 or len(getattr(c_, "js", None) or []) > j0
                    rec_ = (fn.__name__, float(a[1] if len(a) > 1 else k["t0"]), float(a[2] if len(a) > 2 else k["dur"]))
                    if grew:
                        drawn.append(rec_)
                        b_ = getattr(c_, "_built_at", None)   # (2026-11-26: what it said of when its last element is in -
                        if isinstance(b_, (int, float)) and not isinstance(b_, bool):   # a dict of its own, never in rec_ or
                            built_of[(rec_[0], round(rec_[1], 3))] = float(b_)          # blank: blank's [3] is what it said)
                    else:                                 # (+ what the call itself printed: why it drew nothing - fixes 2)
                        blank.append(rec_ + ("".join(said.parts[p0:]),))
            if top and cut_of:
                with contextlib.suppress(Exception):      # (never stops the build: the copy keeps its own start then)
                    t0 = float(a[1] if len(a) > 1 else k["t0"])
                    hit = next((v for st, v in cut_of.items() if abs(st - t0) <= 0.05), None)
                    if hit:
                        TS.carry_footage(a[0].els, n0, hit[0], hit[1])
            return out
        return w
    for f in getattr(mod, "TEMPLATES", []) or []:
        n_ = getattr(f, "__name__", "")
        if n_ and callable(getattr(M, n_, None)):
            held[n_] = getattr(M, n_)
            setattr(M, n_, _rec(held[n_]))
    cwd, sfx = os.getcwd(), os.environ.get("RONA_NO_AUTO_SFX")
    os.environ["RONA_NO_AUTO_SFX"] = "1"                   # (preview.mp4 is silent: no engine sounds to place)
    try:
        os.chdir(ROOT)
        with contextlib.redirect_stdout(said):
            HB.build(slug)
    except (Exception, SystemExit) as e:                  # noqa: BLE001 - a template the renderer stops on: the demo's page + why
        return None, dict(info, why=f"the renderer stopped on it - {type(e).__name__}: {str(e)[:200]}", project=f"projects/{slug}")
    finally:
        os.chdir(cwd)
        for n_, f in held.items():
            setattr(M, n_, f)
        if sfx is None:
            os.environ.pop("RONA_NO_AUTO_SFX", None)
        else:
            os.environ["RONA_NO_AUTO_SFX"] = sfx
    tpls, shots, left, log = [], plan["shots"], list(dropped), "".join(said.parts)
    for i, s in enumerate(shots):
        if not s.get("template"):
            continue
        typ, end = s["template"]["type"], (shots[i + 1]["start"] if i + 1 < len(shots) else total)
        d0, d1 = demo_at.get(s["id"], (s["start"], end))
        x = next((x for x in drawn if x[0] == typ and s["start"] - 0.01 <= x[1] < end + 0.01), None)
        if x is None:                                     # (in the plan, never drawn: hf_build skipped it - why goes into the record)
            # 2026-11-16 (the phase 2 landing review fixes 2): check / done print this record with no build log above them - the why
            # is the renderer's own (its error, its skip line, what a call that drew nothing said), and cause "renderer": it had a
            # shot and a clip of its own, so the remedy is to fix it (_reel_miss "skipped"), never a clip of its own
            err = next((f[2] for f in failed if f[0] == typ and s["start"] - 0.01 <= f[1] < end + 0.01), None)
            nil = next((b for b in blank if b[0] == typ and s["start"] - 0.01 <= b[1] < end + 0.01), None)
            sk = re.search(r"shot " + re.escape(str(s["id"])) + ": " + re.escape(typ) + r" skipped - ([^\n]+)", log)
            if err or sk:
                why = "the renderer skipped it on its shot - " + (err or sk.group(1).strip()[:200])
            elif nil is not None:
                lines_ = [ln.strip() for ln in nil[3].splitlines() if ln.strip()]
                why = "its call drew nothing on its shot" + (" - it said: " + lines_[-1][:200] if lines_ else "")
            else:
                why = "the renderer did not draw it on its shot"
            left.append({"type": typ, "demo": round(d0, 3), "demo_end": round(d1, 3), "why": why, "cause": "renderer"})
            notes.append(f"{typ} at {d0:.2f} s is not in the reel: {why}")
            continue
        on, off = x[1], x[1] + x[2]
        tpls.append({"type": typ, "shot": s["id"], "demo": round(d0, 3), "demo_end": round(d1, 3), "reel": round(on, 3), "end": round(off, 3)})
        b_ = built_of.get((typ, round(on, 3)))            # 2026-11-26 (the Designer's fix 7): when its last element is in -
        if b_ is not None:                                # compare takes its device's "ours" no earlier (_ours_at); PREVIEW_V
            tpls[-1]["built"] = round(min(b_, off - 0.05), 3)   # stays 3: an older record has none
        if off < d1 - 0.1:                                # (cut short: the next template's shot starts before the demo takes it off)
            notes.append(f"{typ} is drawn {on:.2f}-{off:.2f} s in the reel, the demo keeps it on until {d1:.2f} s: the next template's shot "
                         f"ends it (the renderer draws ONE template per shot) - give each template a clip of its own in demo(), or put its "
                         f"device's \"ours\" inside {on:.2f}-{off:.2f} s")
    return os.path.join(proj, "hf"), dict(info, through="hf_build", v=PREVIEW_V, project=f"projects/{slug}", shots=len(shots),
                                          templates=tpls, left_out=left, keys=SK.describe(plan), notes=notes)


def _demo_clip(src, dst, start, length):
    """a demo clip as the renderer must play it to show demo()'s own moments: from `start` s of src for `length` s, re-encoded -
    before src's start / past its end its first / last frame held (a demo clip is cut to the length the demo shows; the renderer plays
    0.72 s of lead-in and a little after its cut, and slowed a clip that was short of that) -> True when it is written"""
    head = max(0.0, -start)
    have = max(0.0, _dur(src) - max(0.0, start))
    tail = max(0.0, length - head - have) + 0.2
    rr = subprocess.run(["ffmpeg", "-y", "-v", "error"] + (["-ss", f"{start:.3f}"] if start > 0.001 else []) + [
        "-i", src, "-an", "-vf", f"tpad=start_mode=clone:start_duration={head:.3f}:stop_mode=clone:stop_duration={tail:.3f}",
        "-t", f"{length:.3f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", dst], capture_output=True)
    return not rr.returncode and os.path.isfile(dst) and _dur(dst) >= length - 0.1


def preview(r, no_slots=False):
    """the style's reel (demo() through hf_build) -> preview.mp4 / poster.jpg / research/preview.json. no_slots (--no-slots) = the
    templates draw their typeset fallback instead of the member's own slot files: the preview to SHARE (an add-on export leaves out
    a preview that shows them - research/preview_src.json records which ones it drew)"""
    sid = r["id"]
    mod = U._load(sid)
    hf = U.path(sid, "hf")
    try:                                                  # what demo() renders from (demo_src/ + demo_pack/): the add-on export
        from studio import addons as _A                   # stops on a preview older than its demo clips (research/preview_src.json)
        _fp = _A.demo_fingerprint(U.path(sid))
    except Exception:                                     # noqa: BLE001 - only that check needs it
        _A = _fp = None
    from studio import reapslots as SL
    with SL.track(off=no_slots) as used:                  # the member's slot files the templates draw (none with --no-slots)
        page_dir, pv = _preview_build(r, mod, hf)         # demo() (it writes hf/index.html) -> a plan -> hf_build: a real render
    if no_slots:
        print("[preview] --no-slots: the templates draw their typeset fallback, never the member's own slot files (a preview to share)")
    elif used:
        print(f"[preview] it shows the member's own slot files ({', '.join(sorted(used)[:6])}): fine for their own catalog - an add-on "
              f"export leaves this preview out; python -m app.reaper preview {sid} --no-slots makes one to share")
    if page_dir:
        print(f"[preview] a real render: demo() -> {pv['project']} ({pv['shots']} shots, {len(pv['templates'])} templates) built by "
              f"hf_build, the renderer of every video" + (f", with the style's own grammar: {'; '.join(pv['keys'])}" if pv["keys"] else
                                                         " (no style keys: the renderer's own camera on the footage and its own cuts)"))
        for x in pv["templates"]:
            if abs(x["reel"] - x["demo"]) > 0.05:
                print(f"[preview]   {x['type']} starts at {x['reel']:.2f} s in the reel (the demo said {x['demo']:.2f} s - the renderer's "
                      f"rule for it): its device's \"ours\" in devices.json moves with it")
        for n_ in pv.get("notes") or []:
            print(f"[preview]   {n_}")
    else:
        page_dir = hf
        print(f"[preview] the demo's own page ({pv['why']})" if pv.get("quiet") else
              f"[preview] WARNING: this reel is the demo's own page, NOT a real render ({pv['why']}) - the renderer's camera on the "
              f"footage, its cuts and its template timing are not in it, so compare cannot show them: fix that, then preview again")
    js = open(os.path.join(page_dir, "index.html"), encoding="utf-8").read()
    # the page goes to node as UTF-8 (node reads stdin as utf8): text=True alone used the PC's code page - on Windows cp1252, where
    # '≈' / '·' / any non-Latin letter stopped every preview with a UnicodeEncodeError (two members' reaps, 2026-11-14)
    chk = subprocess.run(["node", "-e", "const h=require('fs').readFileSync(0,'utf8');const m=[...h.matchAll(/<script>([\\s\\S]*?)<\\/script>/g)];"
                          "for(const s of m){new Function(s[1])}"], input=js, capture_output=True, encoding="utf-8", errors="replace")
    if chk.returncode:
        sys.exit("timeline JS has a syntax error - fix theme.py:\n" + chk.stderr[-600:])
    npx = "npx.cmd" if os.name == "nt" else "npx"
    reel = U.path(sid, "reel.mp4")
    from studio import vendor; vendor.localize(page_dir)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    subprocess.run([npx, "--prefix", ROOT, "hyperframes", "render", "-o", reel, "-q", "draft", "--sdr"], cwd=page_dir, check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", reel, "-vf", "scale=1280:720", "-c:v", "libx264", "-crf", "30", "-preset", "slow",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", U.path(sid, "preview.mp4")], check=True)
    t = min(3.0, _dur(reel) / 3)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.1f}", "-i", reel, "-frames:v", "1", "-vf", "scale=1280:720", "-q:v", "4",
                    U.path(sid, "poster.jpg")], check=True)
    os.makedirs(U.path(sid, "research"), exist_ok=True)   # (a built-in pack's first preview on a PC: no research/ folder yet)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", reel, "-vf", "fps=1,scale=320:-2,tile=8x8", "-frames:v", "1", U.path(sid, "research", "reel_sheet.jpg")], check=True)
    with contextlib.suppress(OSError):                    # what the reel is: compare reads where each template really starts
        json.dump({k: v for k, v in pv.items() if k != "quiet"}, open(U.path(sid, "research", "preview.json"), "w", encoding="utf-8"),
                  indent=1, ensure_ascii=False)
    if _A is not None and _fp is not None:
        _A.note_preview_sources(U.path(sid), _fp, slots=sorted(used))
    print("preview ready:", U.path(sid, "preview.mp4"), "| look at", U.path(sid, "research", "reel_sheet.jpg"))


NICHE_NOTE = ("NICHE MATCH: start FROM the catalog style {cat} ({base}) - its templates are already in theme.py, each wrapping the "
              "catalog's own template. Study the member's niche videos (the channel / links below) with the PRECISION PROTOCOL, then: keep "
              "the templates those videos also use and restyle them to the measured numbers (fonts, colours, sizes, timing), add the "
              "devices the niche uses that the catalog style lacks, delete the ones the niche never uses (TEMPLATES + the planner text). "
              "Links: {links}")


def _style_args(argv):
    """from-style's arguments -> (target, links, name, niche)"""
    links, rest, name, niche, i = [], [], None, None, 0
    while i < len(argv):
        x = argv[i]
        if x in ("--name", "--niche") and i + 1 < len(argv):
            name, niche = (argv[i + 1], niche) if x == "--name" else (name, argv[i + 1]); i += 2; continue
        (links if re.match(r"(https?://|@)", x) else rest).append(x); i += 1
    return (rest[0] if rest else None), links, name, niche


def from_style(argv):
    """python -m app.reaper from-style <slug | catalog style id> [<YouTube links>...] [--name "..."] [--niche "..."]
    NICHE MATCH (2026-11-07 - Rona: the catalog styles were built in earlier updates; a member's Deep Dive video came out with logos,
    loose cuts and late text, while a style tuned to the member's own niche gives the precise result): a Video Reaper request that
    starts FROM the catalog style - theme.py wraps every template its planner names (same parameters, so the build fills a template's
    footage as before), the catalog's look (THEME) and planner text come with it -, its channel = the member's first link (3 of its
    best videos: the precision protocol's "more than one video"). A request slug takes the style and the links from its job.json
    (the page's "Make it match your niche" box: options.niche_refs) and remembers the new style id (options.niche_style); the
    request's rules come along (options.rules: `show` prints them for the reap). It always runs on FULL effort, whatever the video's
    effort (studio/effort.py): the tuned style is saved and reused for every later video."""
    from studio import styles as S
    target, links, name, niche = _style_args(argv)
    if not target:
        sys.exit("usage: python -m app.reaper from-style <request slug | catalog style id> [<YouTube links of the niche>...] [--name ...] [--niche ...]")
    slug, job, jp = None, None, os.path.join(ROOT, "projects", target, "job.json")
    if os.path.exists(jp):
        slug, job = target, json.load(open(jp, encoding="utf-8"))
        o = job.get("options") or {}
        style = o.get("base_style") or o.get("style")
        links = list(dict.fromkeys(links + list(o.get("niche_refs") or [])))
    else:
        style = target
    st = S.get(style) if style else None
    if not st:
        sys.exit(f"{style!r} is not a style of the catalog (python -m studio.styles lists them)")
    if st.get("user"):
        sys.exit(f"{st['name']} is already the member's own reaped style - it IS their niche (nothing to tune)")
    from studio.reapchannel import ref_check
    good = [x for x in (ref_check(u)[0] for u in links) if x]
    if not good:
        sys.exit("NICHE MATCH needs 1-3 YouTube links of the member's niche (videos, or a channel / @handle): ask the member for them")
    niche = (niche or (job or {}).get("title") or st.get("niche") or "my niche").strip()
    name = (name or f"{st['name']} · my niche").strip()[:40]
    r = U.new_request(name, niche[:80], NICHE_NOTE.format(cat=st["name"], base=style, links=" ".join(good[:3])), [])
    r.update({"base_style": style, "niche_refs": good[:3], "channel": {"url": good[0], "n": 3, "kind": None}})
    if slug:
        r["for_request"] = slug
    rules = str(((job or {}).get("options") or {}).get("rules") or "").strip()
    if rules:                                            # the member's rules beat the style defaults - the reap reads them too
        r["options"] = dict(r.get("options") or {}, rules=rules)
    U.write(r)
    seed_theme(r, st)
    os.makedirs(U.path(r["id"], "research"), exist_ok=True)
    open(U.path(r["id"], "research", "BASE_STYLE.md"), "w", encoding="utf-8").write(
        f"# The catalog style this one starts from: {st['name']} ({style})\n\n- niche: {st.get('niche')}\n- tagline: {st.get('tagline')}\n"
        f"- description: {st.get('description')}\n- templates: {', '.join(st.get('templates') or [])}\n- plan: {json.dumps(st.get('plan') or {})}\n"
        f"- shot length: {st.get('shot_len')}\n\n## Its planner text (theme.py STYLE has it with this style's template names)\n\n"
        f"{st.get('planner') or ''}\n\n## Tune it (NICHE MATCH)\nKeep / restyle / add / drop each template against the niche videos' "
        "measured devices (research/BREAKDOWN.md, devices.json, MATCH.md - the precision protocol). Never their footage, logo, "
        "music or words.\n")
    if slug:
        o = job.setdefault("options", {})
        o["niche_style"] = r["id"]
        tmp = jp + ".tmp"
        json.dump(job, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        os.replace(tmp, jp)
    print(f"NICHE MATCH request {r['id']} ('{name}') - starts from the catalog style {st['name']}; studies {good[0]} (3 of its best "
          f"videos){' + ' + str(len(good) - 1) + ' more link(s) in its notes' if len(good) > 1 else ''}.\n"
          f"  theme.py: {len(_seeded(r['id']))} catalog templates wrapped as {r['id']}_<name> - research/BASE_STYLE.md\n"
          + ("  the member's rules came along from the request (show prints them in its RULES block)\n" if rules else "")
          + "  effort: always FULL for a NICHE MATCH reap (the tuned style is saved and reused for every later video)\n"
          f"  next: python -m app.reaper show {r['id']}   (the CHANNEL REQUEST + PRECISION PROTOCOL steps; scaffold is not needed)\n"
          + (f"  then: python -m app.status use-style {slug} {r['id']}   -> the request uses the tuned style; make the video as usual\n" if slug else ""))
    return r


def _seeded(sid):
    try:
        return re.findall(r"^def (" + re.escape(sid) + r"_\w+)\(", open(U.path(sid, "theme.py"), encoding="utf-8").read(), re.M)
    except OSError:
        return []


def seed_theme(r, st):
    """user_styles/<id>/theme.py for a NICHE MATCH request: every template the catalog style's planner names, wrapped as <id>_<name>
    with the catalog function's own parameters (the build fills bg / src / img from the shot's footage by those names), its THEME
    (the catalog CSS + this style's additions) and its STYLE (the planner text with the new names). Never the GTA UI end screen
    (2026-11-26): its line keeps the real name - plan_gemini's placement and checks, review.fill and hf_build key every end-screen
    rule on it (a <id>_gta_ui_endscreen was snapped, split or drawn mid-video, and the house devices added a 2nd line); a style's
    own "end_screen": False comes along (Teal Dossier's own ending: plan_gemini.own_no_end)"""
    import inspect, pprint
    from studio import motion as M
    sid = r["id"]
    names = [n for n in dict.fromkeys(re.findall(r'"type"\s*:\s*"([A-Za-z0-9_]+)"', st.get("planner") or ""))
             if callable(getattr(M, n, None)) and n != "gta_ui_endscreen"]   # (the end screen keeps its own name: above)
    defs = []
    for n in names:
        fn = getattr(M, n)
        try:
            ps = list(inspect.signature(fn).parameters.values())[3:]
        except (TypeError, ValueError):
            continue
        sig, call, kw = [], [], False
        for p in ps:
            if p.kind == p.VAR_POSITIONAL:
                sig.append(f"*{p.name}"); call.append(f"*{p.name}"); kw = True
            elif p.kind == p.VAR_KEYWORD:
                sig.append(f"**{p.name}"); call.append(f"**{p.name}")
            else:
                if p.kind == p.KEYWORD_ONLY and not kw:
                    sig.append("*"); kw = True
                sig.append(p.name if p.default is p.empty else f"{p.name}={p.default!r}")
                call.append(f"{p.name}={p.name}")
        doc = (inspect.getdoc(fn) or n).splitlines()[0].replace('"""', "'")[:150]
        defs.append(f'def {sid}_{n}(ctx, t0, dur{", " if sig else ""}{", ".join(sig)}):\n    """catalog {n}: {doc}"""\n'
                    f'    return _m().{n}(ctx, t0, dur{", " if call else ""}{", ".join(call)})\n')
    planner = st.get("planner") or ""
    for n in names:
        planner = re.sub(r'("type"\s*:\s*")' + re.escape(n) + r'"', r"\g<1>" + f'{sid}_{n}"', planner)
    name, niche = _theme_text(r["name"]) or sid, _theme_text(r.get("niche"))   # (H-05: as scaffold() - the docstring holds the name)
    style = {"name": name, "niche": niche, "tagline": f"{st['name']}, tuned to {niche}"[:120],
             "description": f"Starts from the catalog style {st['name']} and is tuned by Claude to the member's niche videos. "
                            + str(st.get("description") or "")[:300],
             "templates": list(st.get("templates") or []), "formats": list(st.get("formats") or ["long"]),
             "plan": dict(st.get("plan") or {}), "shot_len": st.get("shot_len") or "5-9", "planner": planner,
             **({"end_screen": False} if st.get("end_screen") is False else {})}   # (its own ending: plan_gemini.own_no_end)
    txt = (f'"""{name} - a Video Reaper style tuned to the member\'s niche (user_styles/{sid}/theme.py, stays on this computer).\n'
           f'NICHE MATCH: it starts FROM the catalog style "{st["name"]}" ({r["base_style"]}): every template below wraps the catalog\'s own\n'
           "template. Keep the ones the niche videos use - restyle them to the measured numbers (in CSS below, or by replacing a\n"
           "body) -, add the niche's own devices as new templates, delete what the niche never uses (here, in TEMPLATES and in the\n"
           'planner text). Breakdown: research/BREAKDOWN.md (precision protocol); the catalog style: research/BASE_STYLE.md."""\n'
           f"import os\n\nID = {sid!r}\nBASE_THEME = {st.get('theme') or r['base_style']!r}\nHERE = os.path.dirname(os.path.abspath(__file__))\n\n\n"
           "def _m():\n    from studio import motion as M\n    return M\n\n\n"
           "# ============================================================ the catalog style's templates (the starting point)\n"
           + "\n\n".join(defs) + "\n\n"
           f"TEMPLATES = [{', '.join(f'{sid}_{n}' for n in names)}]\n\n"
           'CSS = """\n/* the niche\'s own look on top of the catalog CSS (colours, fonts, sizes measured in research/BREAKDOWN.md) */\n"""\n\n\n'
           "def _theme():\n"
           "    try:\n        from studio import motion as M\n        base = M.THEMES.get(BASE_THEME)\n    except Exception:\n        base = None\n"
           "    if base is None:                                # a style pack as the base: load its own theme.py\n"
           "        try:\n            from studio import user_styles as US\n            base = getattr(US._load(BASE_THEME), 'THEME', None)\n"
           "        except Exception:\n            base = None\n"
           "    t = dict(base or {})\n    t['css'] = (t.get('css') or '') + CSS\n    return t\n\n\nTHEME = _theme()\n\n"
           f"STYLE = {pprint.pformat(style, width=130, sort_dicts=False)}\n\n\n"
           "def demo(hf):\n"
           '    """python -m app.reaper preview <id> -> every template once at its device\'s "ours" time (precision step 5): write it after the build"""\n'
           "    raise SystemExit('demo(hf) is not written yet: build the tuned templates first, then use each one once here (precision step 5)')\n")
    open(U.path(sid, "theme.py"), "w", encoding="utf-8").write(txt)
    return names


def main(a):
    from studio.reapslots import console_utf8           # (2026-11-15, review 3's check: check / show / done print the member's own
    console_utf8()                                       # words - Hindi, an emoji - and a cp1252 console crashed check midway)
    cmd = a[0] if a else "list"
    if cmd == "list":
        from studio import chananalyze as CA
        rows = U.requests()
        gated = lambda x: CA.gate(x) is not None           # (V5) a request still in step 1 sorts after the waiting ones Claude can reap:
        for r in sorted(rows, key=lambda x: (x["status"] != "waiting", gated(x), x["created"])):   # "reap my style" never takes it
            dl = r["status"] == "downloading"
            print(f'{r["id"]:30s} {r["status"]:8s} {(r.get("dl_pct") or 0) if dl else r["pct"]:3d}%  "{r["name"]}"  niche="{r["niche"]}"  files={r["files"]}'
                  + (f'  format={r["format"]}' if r.get("format") else "")
                  + (f'  (INTERRUPTED: python -m app.reaper fetch {r["id"]})' if dl and not U.download_alive(r["id"]) else "")
                  + CA.list_suffix(r))
        if not rows:
            print("no Video Reaper requests")
        return
    if cmd == "from-style":                                  # NICHE MATCH: a catalog style tuned to the member's niche videos
        return from_style(a[1:])
    if cmd in ("analyze", "report", "save-format"):          # (V5) the Channel Analyzer: step 1, its report, the script format
        from studio import chananalyze as CA
        sys.exit(CA.cli(a))
    if len(a) < 2:
        sys.exit(__doc__)
    r = U.read(a[1])
    if r.get("format") == "shortstyle" or isinstance(r.get("shortstyle"), dict):   # a saved Shorts Studio format, not a Reaper request
        sys.exit(f"{r['id']} is a saved SHORT style (Shorts Studio -> My short styles), not a Video Reaper request: "
                 f"python -m app.shorts_req style {r['id']} (rename-style / delete-style; save-style <slug> --update {r['id']} refreshes it)")
    if r.get("anim_builder") and cmd not in ("preview", "check"):   # an Animation Builder style (studio/animbuilder.py): its reel only
        sys.exit(f"{r['id']} is an Animation Builder style - nothing to reap: edit it in the Animation Builder tab or python -m "
                 f"studio.animbuilder edit {r['id']} (show / check / refresh / reel)")
    if r.get("headcast") and r.get("format") != "headcast":   # reapchannel pick sets "format" short / long by the channel: keep headcast
        r["format"] = "headcast"; U.write(r)
    if cmd == "borrow":                                   # a template the studio already draws, in this style's colours + fonts (B4)
        from studio import reapborrow as RB
        sys.exit(RB.cli(r, a[2:]))
    if cmd in ("slots", "slot"):                          # the member's own logo / photo / map files the style shows (B8)
        from studio import reapslots as SL
        sys.exit(SL.cli(r, cmd, a[2:]))
    if cmd == "drawn":                                    # (2026-11-15) a drawn / 3D channel: this request -> its drawn look (or back)
        return drawn_switch(r, a[2:])
    if cmd == "show":
        from app.reqtool import rules_block
        print(json.dumps(r, indent=1, ensure_ascii=False)); print(rules_block(r, style_first=True))
        if r.get("status") == "downloading":
            print(f"\nSTILL DOWNLOADING the reference from its link: {r.get('detail')} - wait until it is 'waiting'" if U.download_alive(r["id"]) else
                  f"\nDOWNLOAD INTERRUPTED ({r.get('detail')}): python -m app.reaper fetch {r['id']} downloads the reference again")
        if isinstance(r.get("undo"), dict):                # (a finished style a mistaken download_ref took out of the catalog)
            print(f"\nUNDO: this style was finished until user_styles.download_ref downloaded a video over its reference - python -m "
                  f"app.reaper done {r['id']} puts it back as it was (its own reference too) when nothing else changed since")
        if isinstance(r.get("analysis"), dict) and _catalog(r):   # (V5) the Channel Analyzer: step 1 first, then reap FROM it
            from studio import chananalyze as CA
            g = CA.gate(r)
            if g:                                          # no CHANNEL REQUEST next: lines, no drawn / precision block yet
                print("\n" + g + "\n[plan] " + CA.plan_words(r))
                return
            blk = CA.show_block(r)
            if blk:
                print("\n" + blk)
        if is_stick(r):
            print("\n" + STICK_FLOW.format(id=r["id"], aspect=(r.get("stickman") or {}).get("aspect") or "16:9"))
            g = stick_graphics(r["id"]) if isinstance(r.get("drawn_from"), dict) else []
            if g:                                         # (2026-11-15) a drawn channel switched here: the graphics its look carries
                print("\nTHE CHANNEL'S GRAPHICS (research/CHANNEL_STYLE.md - the labels are a model's guess: LOOK at each dev_<k>.jpg) -> "
                      "step 3:\n" + "\n".join(f"  - {x}" for x in g))
        if is_doc3d(r):
            print("\n" + DOC3D_FLOW.format(id=r["id"]))
            if r.get("local_ref"):
                print(f"  local reference: {r['local_ref'].get('file')} - windows {r['local_ref'].get('windows')} already in refs/ (no download needed)")
        cf = _copied_from(r)                              # (the 2026-11-15 review of 9dba3d3: a copy made as the wrong look had no way out)
        if cf and (is_stick(r) or is_doc3d(r)) and r.get("status") != "ready":
            back = (f" - download_ref took it out of the catalog: python -m app.reaper done {cf} puts it back" if _fin_out(cf) else
                    ", in the catalog")                   # (2026-11-16: reopened by download_ref, cf is out of the catalog until done)
            print(f"\nCOPIED from the finished style {cf} (it stays as it is{back}). The wrong look (3D after a LOOK at the sheets, another "
                  f"aspect, the member changed their mind): {_copy_way(r['id'], cf)} [--aspect 16:9|9:16]")
        if not (is_stick(r) or is_doc3d(r) or is_hc(r)):
            db = drawn_block(r, drawn_now(r, "show"))       # (2026-11-15) a drawn / 3D / borderline channel: its plan BEFORE the
            if db:                                          # catalog flow (never a refusal first; PRECISION_FLOW itself unchanged;
                #                                             the 2026-11-15 check: show never loads the picture model - study does)
                print("\n" + db)
            print("\n" + precision_flow(r))
            from studio import effort as EF                 # the member's effort choice (Full / Faster) - or ask them once
            eb = EF.reap_block(r)
            if eb:
                print(eb)
            left = precision(r) if r.get("status") not in ("waiting", "downloading") else []
            if left:
                print("\nSTILL TO DO for this style:\n" + "\n".join(f"  - {x}" for x in left))
            with contextlib.suppress(Exception):            # the member's own files it can show (studio/reapslots.py)
                from studio import reapslots as _SL
                dec = _SL.declared(r["id"]) if os.path.exists(U.path(r["id"], "theme.py")) else {}
                if dec:
                    filled = (_SL.index(r["id"]).get("slots") or {})
                    print("\nSLOTS (the member's own files, all optional - ask ONCE, step 6): " + ", ".join(
                        f"{k} {len(filled.get(k) or [])} file(s)" for k in dec) + f" - python -m app.reaper slots {r['id']}")
        if is_hc(r):
            print(f"\nHEAD CAST STYLE REQUEST ({_hc_aspect(r)}): a look for talking-head edits, built as a HEADCAST preset dict, not templates.\n"
                  f"  python -m app.reaper hcfeatures {r['id']}  -> research/HEADCAST_NOTES.md (nearest preset + differences)\n"
                  f"  sheets / seq / zoom {r['id']} (LOOK: captions, colours, titles, cards, punch-ins) -> scaffold {r['id']} -> edit HEADCAST\n"
                  f"  preview {r['id']} [--raw <clean talking-head clip>] -> LOOK at research/hc_preview_sheet.jpg -> done {r['id']}\n"
                  "  Never the creator's name, logo, footage, music or copy; the style's name is the member's own.")
        if r.get("channel") or os.path.exists(os.path.join(U.DIR, r["id"], "channel.json")):
            from studio import reapchannel as RC
            c = r.get("channel"); url = c.get("url") if isinstance(c, dict) else c
            n = (c.get("n") if isinstance(c, dict) else None) or 5; kind = (c.get("kind") if isinstance(c, dict) else None) or "long"
            ch = RC._cj(r["id"])
            k = len([p for p in ch.get("picks") or [] if not p.get("dead")]) if ch else n     # what pick really found
            print(f"\nCHANNEL REQUEST{' - ' + url if url else ''}: the style comes from the channel's top {k} outlier video{'' if k == 1 else 's'}{', not one' if k > 1 else ''}"
                  + (f" (asked for {n}: {ch.get('fewer') or 'fewer usable videos'})" if ch and k < n else ""))
            print(RC.table(ch) if ch else f"not picked yet: python -m studio.reapchannel pick {r['id']}")
            est = RC.estimate(r["id"], ch) if ch else None
            an_req = isinstance(r.get("analysis"), dict)     # (V5 critic: a Channel Analyzer request's step 1 is done - never a
            if not an_req:                                   # [plan] or "next: fetch / analyze" line for it; a swap says its own)
                print("[plan] " + (RC.plan_line(est) if est else
                                   (f"{n} Shorts, each taken whole" if kind == "short" else f"{n} videos x {RC.plan_label(n, kind)}") + ": about "
                                   f"{RC.nominal_minutes(n, kind)} min of download + analysis on {RC._dev_name(RC.an_device())}"))
            for w in RC.warnings(r["id"]):
                print(f"WARNING: {w}")
            lk = RC._j(RC._lock_path(r["id"]))
            if lk and RC._lock_alive(lk):
                print(f"RUNNING NOW: {lk.get('what')} (pid {lk['pid']}) - wait for it, never start a 2nd pick / fetch / analyze")
            st = os.path.join(U.DIR, r["id"], "research", "CHANNEL_STYLE.md")
            done = (RC._j(os.path.join(U.DIR, r["id"], "research", "channel_style.json")) or {}).get("videos")
            if an_req:
                if RC.swapped_since(r["id"], r):
                    print(f"next (after the swap): python -m studio.reapchannel fetch {r['id']} -> analyze {r['id']} -> python -m app.reaper "
                          f"study {r['id']} (the new video; the Channel report is written again by itself)")
                return
            if est and est["to_fetch"]:
                print(f"next: python -m studio.reapchannel fetch {r['id']} ({est['to_fetch']} video(s) to download) -> analyze {r['id']}, then read research/CHANNEL_STYLE.md"
                      + (f" (the one there now covers {done} video(s): out of date)" if os.path.exists(st) else ""))
            elif os.path.exists(st) and est and done != est["videos"]:
                print(f"next: python -m studio.reapchannel analyze {r['id']} (CHANNEL_STYLE.md covers {done} video(s), {est['videos']} are fetched now)")
            else:
                print(f"analysis: {st} - read it + LOOK at research/dev_*.jpg and palette.png (steps 2-3 use it instead of one reference)"
                      if os.path.exists(st) else f"next: python -m studio.reapchannel fetch {r['id']} -> analyze {r['id']}, then read research/CHANNEL_STYLE.md")
        return
    if cmd == "sheets":
        o = a[2:]
        video = o[o.index("--video") + 1] if "--video" in o and o.index("--video") + 1 < len(o) else None
        every = [x for x in o if re.fullmatch(r"\d+(?:\.\d+)?", x) and x != video]
        sheets(r, int(float(every[0])) if every else 2, video); return
    if cmd == "own":                                      # a channel request's own video (the one the member sent), whole
        own(r); return
    if cmd == "seq":
        seq(r, a[2:]); return
    if cmd == "zoom":
        zoom(r, a[2:]); return
    if cmd == "clips":
        clips(r, a[2:]); return
    if cmd == "study":
        o = a[2:]
        study(r, float(o[o.index("--fps") + 1]) if "--fps" in o and o.index("--fps") + 1 < len(o) else 10, force="--force" in o); return
    if cmd == "compare":
        o = a[2:]
        compare(r, o[o.index("--ours") + 1] if "--ours" in o and o.index("--ours") + 1 < len(o) else None); return
    if cmd == "scaffold":
        scaffold(r); return
    if cmd == "hcfeatures":
        hcfeatures(r); return
    if cmd == "check":
        if r.get("anim_builder"):                         # made from other styles' animations: no reference, nothing to prove
            print("\n".join(check(r)) or "OK (theme.py, preview)")
            print("precision protocol: not needed (an Animation Builder style)"); return
        p = check(r)
        if p and _style_literals(r["id"]):                # (H-05: refused unloaded - precision / the warnings would load it)
            print("\n".join(p)); return
        q = precision(r)
        print("\n".join(p) or "OK (theme.py, preview)")
        for w in template_warnings(r):                    # (2026-11-16: never a refusal - done does not wait on them)
            print(f"WARNING: {w}")
        print("precision protocol: " + ("\n  - ".join([""] + q) if q else "OK")); return
    if cmd == "preview":
        if is_hc(r):
            o = a[2:]
            raw = o[o.index("--raw") + 1] if "--raw" in o and o.index("--raw") + 1 < len(o) else None
            secs = float(o[o.index("--secs") + 1]) if "--secs" in o and o.index("--secs") + 1 < len(o) else 20.0
            preview_hc(r, raw, secs, use_ref="--use-ref" in o); return
        if is_stick(r):
            from studio import stickclone
            stickclone.preview(r["id"]); return
        if is_doc3d(r):
            from studio import doc3dclone
            o = a[2:]
            doc3dclone.preview(r["id"], o[o.index("--from") + 1] if "--from" in o and o.index("--from") + 1 < len(o) else None); return
        if "--no-slots" in a[2:]:                         # (the preview to share: the typeset fallback, never the member's files)
            preview(r, no_slots=True); return
        preview(r); return
    if cmd == "fetch":                                    # a link request whose download stopped (page server restarted / YouTube block)
        if not r.get("url"):
            sys.exit(f"{r['id']}: not a link request (the reference was uploaded)")
        if r.get("status") not in ("downloading", "error") and os.path.exists(U.path(r["id"], "ref", "ref.mp4")) and "--force" not in a:
            sys.exit(f"{r['id']}: the reference is already downloaded ({r['status']}) - `fetch {r['id']} --force` downloads it again")
        sys.exit(0 if U.download_ref(r["id"], r["url"]) else 1)
    if cmd in ("start", "set"):                           # (V5) a Channel Analyzer request: step 2 only once its report exists
        from studio import chananalyze as CA
        g = CA.gate(r)
        if g:
            print(g)
            sys.exit(1)
    if cmd == "start" and r.get("status") == "downloading":
        alive = U.download_alive(r["id"])
        sys.exit(f"{r['id']}: the reference is still downloading ({r.get('detail')}) - wait until it says waiting" if alive else
                 f"{r['id']}: the reference download was INTERRUPTED ({r.get('detail')}) - python -m app.reaper fetch {r['id']} downloads it again")
    if cmd == "start":
        c = r.get("channel")
        r.update(status="running", stage="analyse", pct=2, detail=(f"Claude is studying the channel's top {c.get('picked') or c.get('n') or 5} videos" if isinstance(c, dict)
                 else "Claude is studying the channel") if c else "Claude is watching your video")
        r.pop("error", None)
        if isinstance(r.get("analysis"), dict) and _catalog(r) and r["analysis"].get("state") == "analyzed":
            from studio import chananalyze as CA           # (V5) step 1 is done: the bar starts at the breakdown, never at 2 %
            r.update(stage="breakdown", pct=max(int(r.get("pct") or 0), 35), detail="Claude is building your style from the analysis")
            print(CA.start_line(r))
        if not (is_stick(r) or is_doc3d(r) or is_hc(r)):
            print(f"PRECISION PROTOCOL: every shot, the member's own video in full, every device proven, compared side by side and "
                  f"checked by a second look - python -m app.reaper show {r['id']} prints the 6 steps; done refuses until they are on disk."
                  + (" (Faster: the top 2 videos studied shot by shot, one compare round - no device is ever removed.)" if _fast(r) else ""))
            d = drawn_now(r, measure=False)               # (2026-11-15) measured drawn / 3D / borderline: its plan comes first
            from studio import reapchannel as RC
            if d and not d.get("kept") and RC.drawn_line(r["id"], d):
                print(RC.drawn_line(r["id"], d))
    elif cmd == "set":
        stage, pct = a[2], int(float(a[3])); lo, hi = STAGES.get(stage, (0, 100))
        r.update(status="running", stage=stage, pct=max(r.get("pct", 0), lo + (hi - lo) * min(pct, 100) // 100), detail=" ".join(a[4:]) or r.get("detail", ""))
    elif cmd == "done":
        if isinstance(r.get("undo"), dict) and U.download_alive(r["id"]):
            sys.exit(f"{r['id']}: user_styles.download_ref is still downloading over this finished style's reference - wait until it "
                     f"ends, then python -m app.reaper done {r['id']} puts the style back as it was")
        back, why_ = U.undo(r["id"])                      # a FINISHED style a mistaken user_styles.download_ref turned into a request
        if back:                                          # again (2026-11-15 review 2): nothing but its reference changed -> back as
            r = U.read(r["id"])                           # it was, its own reference too (today's checks are for new work)
            print(r["id"], r["status"], f'{r.get("pct", 0)}%', r.get("detail", ""), f"- {why_}"); return
        if back is False:
            r = U.read(r["id"])
            if isinstance(r.get("undo"), dict):           # (its own reference could not come back by itself: that first)
                sys.exit(f"{r['id']}: this style was finished, then user_styles.download_ref took it out of the catalog - {why_}")
            print(f"[done] this style was finished, then user_styles.download_ref took it out of the catalog: {why_} - so done runs "
                  f"today's checks on it (python -m app.reaper check {r['id']} lists what they ask)")
        for w in template_warnings(r):                    # (2026-11-16, the review of fd9c5e9: show's printed flow ends with done, never
            print(f"WARNING: {w}")                        # check - the same WARNING lines here too, still never a refusal)
        p = check(r)
        if p:
            sys.exit("not ready:\n" + "\n".join(p))
        q = precision(r)
        if q:
            sys.exit("not ready - the precision protocol (python -m app.reaper show " + r["id"] + " prints it) still lacks:\n"
                     + "\n".join(f"  - {x}" for x in q))
        for ln in tool_limits(r):                         # 2026-11-17: a kit / Designer device "OFF - tool limit" - done accepts it,
            print(ln)                                     # and the member's message says it plainly (the video-reaper skill, step 6)
        u_ = r.pop("undo", None)                          # (ready under today's checks: a reference download_ref kept is not needed)
        if isinstance(u_, dict) and u_.get("ref"):
            with contextlib.suppress(OSError):
                os.remove(os.path.join(U.DIR, r["id"], "ref", u_["ref"]))
        r.update(status="ready", stage="done", pct=100, detail="Your stickman look is in Stickman Studio" if is_stick(r) else
                 "Your 3D look is in 3D Doc Studio" if is_doc3d(r) else "Your style is in Head Cast Studio" if is_hc(r) else
                 "Your clip style is in the Podcast Reaper" if r.get("format") == "short" else "Your style is in the catalog")
        import shutil
        if is_hc(r):                                      # the preview's scratch project (~50 MB; its sheets are in research/)
            shutil.rmtree(os.path.join(ROOT, "projects", f"_hcprev_{r['id']}"), ignore_errors=True)
        shutil.rmtree(os.path.join(ROOT, "projects", f"{PREV}{r['id']}"), ignore_errors=True)   # (the reel's own build: preview.mp4 holds it)
    elif cmd == "error":
        r.update(status="error", error=" ".join(a[2:]), detail=" ".join(a[2:]))
    U.write(r); print(r["id"], r["status"], f'{r["pct"]}%', r.get("detail", ""))
    if cmd == "done" and r.get("status") == "ready" and not (is_stick(r) or is_doc3d(r) or is_hc(r)) and r.get("format") != "short":
        try:                                    # (2026-11-30) the NEXT STEP block: one question with what to do next (studio/suggest.py)
            from studio import suggest as _SG
            _SG.emit("style_reaped", item=r["id"])
        except Exception:                       # noqa: BLE001 - a suggestion never stops this
            pass


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
