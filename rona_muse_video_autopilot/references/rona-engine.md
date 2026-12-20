# Rona's engine on Muse (Settings `engine` = `rona`)

Rona Studio's long-form pipeline ships unchanged in `$SKILL_DIR/engine/` (studio/, the app/ modules it imports, the
style packs' code; the Rona commit it came from is in `engine/RONA_COMMIT`). Muse runs it the way Rona's own Claude
console does: it runs Rona's commands, and where Rona starts parallel agents, Muse starts parallel workers.

## The root
Rona's commands run inside one writable folder, `$WORK/rona` (`rona_engine.py setup` makes it):
- `studio/`, `app/`, `config.py`, ... : links to `$SKILL_DIR/engine/` (an update replaces the engine; setup relinks)
- `library/`: the engine's own library files (style pack code, indexes, licences) + the asset pack (phase 5)
- `projects/<ID>/`: one Rona project per sheet row (the row's ID), next to Muse's own job folder `$WORK/jobs/<ID>/`
- Python packages: `$WORK/tools/rona_pylib/py<version>` (`rona_engine.py deps`, from `engine/requirements-muse.txt`)

Run any engine command with `python3 $SKILL_DIR/scripts/rona_engine.py run <module> <args>`: it runs
`python -m <module>` in the root with the right paths and ends with one JSON line. The engine's own output (its
`[plan]` lines, NOT DONE messages, warnings) is printed above that line: read it.

## The bridge: a sheet row -> a Rona project
`rona_engine.py job --job $WORK/jobs/<ID> ...` copies `voice.mp3` and `script.txt`, makes Rona's `words.json`
(`{"duration", "audio", "words": [{"w", "s", "e"}]}`: AI33's word timings when the transcript has them, else the
script's words spread over the transcript's cues) and `job.json` with Rona's request options:
`style`, `captions`, `sfx`, `license` (auto | cc | any), `match` (exact | fast), `effort` (full | fast), `ai_broll`
(0 | few | some), `rules` (the row's Notes + channel_notes: Rona's member rules beat the style's defaults).

## Styles
`rona_engine.py styles` lists every long-form style of Rona's catalog and style packs: Consumer News, Top List,
Discovery, Documentary, Deep Dive, Car Investigation, Flight Test, Naval Power, Comic Lore, Movie Explainer and the
packs (archive_desk, archive_desk_plus, apex_tier, collage_paper, deep_wild, dispatch, parallax_archive, red_protocol,
redmap, teal_dossier, wartech, footy_prime). Left out: GTA 6 (gamehype, gta_*), the 9:16 Instagram packs (ig_*),
Stickman and 3D. `ready: false` (Viet Documentary: Rona builds it by hand with studio.hookdoc) is listed but never
picked yet.

Each style is Rona's own design: its theme (fonts, colours, CSS), its motion templates and its planner rules. Nothing
is randomised inside a style; variety comes from the style picked at random per video (among the ones that fit the
video, never one of the channel's last 3: `$WORK/state/style_history.json`) and from Rona's planner, which plans every
video's shots and templates from its own script. A repeat check against the channel's earlier videos comes in phase 6.

## The plan (Rona's planner agents)
`studio.plan_agents split <ID> --subject "<1-4 words | none>"` cuts the voice-over into parts at its longest pauses
(about one per 35 sentences, at most 12) and writes one prompt per part, complete on its own: the house rules (the
LINE CHECK: every shot shows exactly what is said over it), the style's templates with their parameters, the part's
sentences with their start times. One worker per part, all at once, writes `plan_parts/c<k>.json`. `merge` joins
them and runs Rona's plan checks on the whole video (sentence starts, the style's shot lengths, numbers only as said,
templates, list mode, the subject's own films) -> `plan.json`. Planner agents plan their own graphics, so Rona's
separate graphics pass (for Gemini plans) is not run.

## Footage (Rona's fetch)
`studio.fetch <ID>` finds a clip or picture for every shot of `plan.json`: first the named subject's own films (cut
into clean takes in `pool/`), then YouTube (Creative Commons first), Wikimedia Commons and Openverse photos, with
Rona's checks on every pick (titles: trailers, games, re-uploads, stock previews; files: black, still, slides,
watermarks, burnt-in captions; the same source never twice within 45 s). With `deps --gate on` the picture check
(SigLIP on CPU) scores each candidate against the line. Results: `media/shot_<n>.*`, `sources.json` (source,
licence, credit per shot), `rejected.jsonl` (why a pick was refused).

On Muse, `rona_engine.py` sets Rona's own switches (MUSE_ENV): no Chrome login, no community library, yt-dlp kept
current by `deps` once a day. Website screenshots need the headless Chrome phase 5 installs; until then those shots
get a photo.

## Review (Rona's team review)
`studio.review split` draws contact sheets (3 frames per shot next to the words said over it) and deals them into
batches; one worker per batch judges every shot (does it show exactly what is said? no presenters, burnt-in text,
watermarks, slides, renders...) and writes `review/b<N>.result.json`; `merge` collects the misses with the reviewers'
searches; `redo` fetches only those shots (a shot keeps its clip when nothing better comes); a 2nd and last look checks
the changed shots; `hardmiss` + one card-picker worker + `cards` place what is still wrong (the video's own films first,
then a device of the style, a text card last). At build time a words-only card (a statement / stat card, a typed date) on a
long line stays 3.5 s (a date 3 s) and the picture next to it takes the rest (`hf_build._cap_word_cards`; plan `card_max`,
default 4.7 s, 0 = off); list cards keep their whole line.

## Asset pack
Public release `assets-v1` of this repo (~285 MB): fonts, sfx (CC0 / Kenney), fx (light leaks, film burns, money rain),
bg (backdrop loops), icons, maps (NASA, Natural Earth, GeoNames), emoji, the Collage Paper textures. Rona's stock clips
and style-pack preview videos are left out. `setup` downloads the parts in `ASSET_PARTS` once into
`$WORK/rona/library/<folder>/` (`library/.assets.json` records them).

## Build, render, sound, delivery
`studio.render_parts <ID> --detach` slices the video into ~1-minute parts, builds each part's HyperFrames page
(`hf_build`: the style's templates, footage, photo treatments, captions), renders several parts at once in headless
Chrome, joins them and runs QC; its render doctor finds every black / frozen moment and fixes it (re-render, re-cut).
`render-tools` installs what it needs: Node >= 20, HyperFrames (the version Rona pins, engine/package.json) and its
Chrome (`$WORK/tools/hf_cache`, linked from `~/.cache/hyperframes`).

The sound pass is Rona's sound design: `brief` -> one designer worker (three for a video over 6 minutes, then `merge`)
picks every sound by file name -> a Kevin MacLeod music bed (CC BY 4.0) -> `gaps` + a gap-filler worker -> `check` ->
`apply` -> `<ID>_sd.mp4` at -14 LUFS.

`rona_engine.py deliver` runs the card gate and the final QC and hands `out/video.mp4`, `CREDITS.md` and
`description_credits.txt` (free-licence sources + music only) to the Drive upload, which is the `muse` engine's.

## Real people on screen

`rona_engine.py people <ID> [--max 8] [--dry]` runs `scripts/people_photos.py` after the footage, before the first review.
The names come from the voice-over (2-4 capitalised words in a row; a first name may start the sentence). Each is looked up
on Wikidata, and only a human who belongs in the video is taken: their English Wikipedia article names the video's subject, or
the name has a title (President, General ...) and the person was alive at the last year the narrator said. One shot per person:
the shot where the name is first said (the next one when that is a graphic or a card). Its photo: the Wikidata image, else a
Commons file whose name holds the whole name; public domain, CC0 or CC BY only, at least 300 px on its short side, saved as
`media/shot_<n>_person.jpg` with `person` and `person_fill` in `sources.json`. The shot's must_show becomes the name as said
(Rona's photo treatments put a name tag / name bar / round portrait only on a face whose spoken name the must_show holds), its
kind becomes image, and the old must_show / queries / kind are kept in `person_was`. A style whose own templates show names
(Discovery: `photofx.CHARACTER` never draws its name tag or name bar), or photo treatments switched off: the portrait gets
the name card below as well. No free photo: the shot keeps its footage
and gets a `lower_third` overlay (the name, the Wikidata role as its kicker) in the style's look. `projects/<ID>/people.json`
keeps who was done or skipped, so a rerun changes nothing twice. Found in the fourth Muse test: Strauss, Moisseiff, Ellis,
Morrow and Zampa were named and never shown.

## Archive films before the redo

`rona_engine.py archive <ID> [--max 60] [--ids 3,7] [--detach]` runs `scripts/archive_films.py` on the review's misses (no
footage first, then hard, then soft, the longest on screen first). For each shot it searches the Internet Archive (public-domain
and CC films: newsreels, educational and industrial films), Wikimedia Commons video and NASA with the reviewer's search words and
the shot's own, and the video's subject once for all shots. Licences: public domain, CC0 and CC BY only (share-alike would bind
the whole video; non-commercial and no-derivatives forbid a monetised edit). Each film is downloaded whole once (at most 300 MB,
6 GB a run; WebM cannot be read in pieces over the web and piece reads trip Wikimedia's rate limit), 10 frames are sampled away
from its titles and end credits, and Rona's picture check (SigLIP, the gate's own prompts and maths) scores them against what
the shot must show. The best frame wins at 0.3 or more (Rona's library floor) and, on a shot that had a clip, at 0.05 above
that clip's own score. A piece a little longer than the shot (no clip that runs out and freezes) is cut around it, its black
bars cropped, filled to 1920x1080 at 30 fps: `media/shot_<n>_ia.mp4`, with platform `archive.org` / `wikimedia-video` /
`nasa`, the page, author and licence in `sources.json` (CREDITS.md lists it). A moment of a film is used once a video.
`review/archive.json` keeps what it tried and filled (with the old entry), so a restart goes on where it stopped.
Stages (`--stage`): `find` (the default) does all of the above but cuts up to 3 moments a shot from different films
(`media/shot_<n>_ia<k>.mp4`, a 3-frame strip each in `review/archive/<n>_<k>.jpg`) and writes
`review/archive_pick.prompt.md`; one worker looks at the strips and writes `review/archive_pick.json` (shot -> moment or
null); `apply` fills the picked shots and deletes the rest, whose shots go to the redo. `all` is the old way (the picture
check alone picks), for a run with no worker.
`redo-pick` leaves the filled shots out of the redo and lists them as `archive_filled`: they go to the 2nd look with the
redo's shots. Scored for the line's own detail (the reviewer's fix and the shot's must_show) and searched with it
(the detail with the subject, then the detail alone), not for the subject: in the fourth Muse test any film of the bridge
passed the picture check, and the 2nd look then passed 3 of 33 fills. One film fills at most 2 shots of a video. Needs the picture check (`deps --gate on`); without it the step refuses rather than pick blind. Found in the
third Muse test: a 1919 topic had 89 of 113 shots weak after hours of YouTube redo.

## A capped redo

`rona_engine.py redo-pick <ID> [--max 60]` ranks the review's misses (`review/misses.json`) for the redo: no footage at all,
then hard misses, then soft, the longest on screen first within each. It returns `redo` (the ids to search again, at most
`--max`) and `left` (they keep their clip and go to hardmiss / cards). A redo searches hard shots at about 2.5 minutes each on
Muse, so 40 is about 1.5 hours and a 10-minute video stays inside one 12-hour schedule slot.

## Waiting for a background step

`rona_engine.py wait <ID> [--max-min 45]` blocks until the video's engine processes (`studio.fetch`, `studio.review`,
`studio.render_parts`, `studio.renderdoctor`, `studio.sounddesign`, `studio.plan_agents`, `archive_films.py` with that ID on
their command line, read from /proc) have all ended, printing the newest `[progress]` line every 5 minutes. It returns `{"state": "done"}`, or
`{"state": "running"}` at the time limit (start it again). Run it as Muse's own background command after every detached step:
its end is what wakes the run, since a detached process that finishes wakes nothing.

## Licences and monetization
`footage_licence` = `cc` (the default) keeps every clip Creative Commons or public domain. `auto` also takes a named
subject's own films under the standard YouTube licence (Rona's own default): they look right but their owners can
claim the video; CREDITS.md lists them first and the row's Notes says how many.

## Photos of the subject, and the last picture check (after the fifth test)
- **Commons photo pool** (`scripts/commons_pool.py`, inside the archive step's find stage): the subject's Wikimedia Commons
  categories (the best 4 plus 12 subcategories; public domain, CC0, CC BY; at least 600 px wide; up to 400 photos) are scored
  with the picture check for each weak line, and the best 1-2 are offered next to the film moments, marked PHOTO. The pick
  worker chooses; a picked photo turns the shot into a photo shot (Rona pans it). V0005 (the Wright brothers, 1896-1905) left
  56 of 92 shots weak: films of the time are few, its photos are many (254 in the test pool). The Library of Congress is
  behind a bot check and is never used. `RONA_NO_COMMONS_POOL=1` turns the pool off.
- **Screen** (`scripts/screen_check.py`, `rona_engine.py screen`): first repairs every downloaded photo in place (black
  bars baked into the file trimmed, a stereo card cut to its left copy: `repaired`). Then, before hardmiss, 3 frames of every clip and photo (not the
  channel's own cards and graphics, not the people step's portraits) against what must never be in the video, whatever the
  line: a suicide / crisis-hotline sign, an old film's title card or a page of text (allowed when the line is about a document,
  a newspaper, a sign or a letter), gore, a gun pointed at the camera, a logo. From V0005: someone else's presenter in a clip (a
  person talking to the camera, a talk to an audience; flag at 0.12, photos exempt) and a badly damaged film (black blotches;
  flag at 0.4) - V0005's re-enactor talk scored 0.15-0.21 and its decayed film 0.50-0.60, ordinary frames 0.00-0.02. From the
  live install: video game footage (flag at 0.85), a dead body allowed on tomb / burial / mummy lines, and three checks with no
  model: a clip whose credit line (title / channel) says it was made by AI, a clip from a channel with "docu" in its name
  (another channel's documentary), and an upright phone video inside black side bars (the picture under 60% of the width in 2
  of the 3 frames; 4:3 archive film stays). SigLIP zero-shot against ordinary pictures
  (tested: V0004's hotline sign 1.00, an intertitle 0.95, ordinary frames under 0.13; flag at 0.6). `--hardmiss` adds the
  flagged shots to hardmiss's ids; `--drop` after the cards takes the clip off a shot still flagged, and Rona's build holds
  the picture next to it.
- **Bottom labels** (engine patch): Consumer's point labels, Hook Doc's labels and pills, Insolite's fact boxes and Comic
  Lore's captions hide the subtitles under them, as Discovery's karaoke does.

## AI33 only for the voice (2026-12-12)
- A row with its own voice-over: `rona_engine.py transcribe --job <dir>` (faster-whisper "base", int8 on Muse's CPU, the audio
  decoded by ffmpeg; about 6 s for 45 s of audio in testing) writes `transcript.json` word times and `script.txt`. No AI33.
- AI b-roll: `rona_engine.py aibroll pick <ID> --level few|some` lists the shots and prompts; Muse makes each picture with its
  own image tool and saves it at `save_as`; `rona_engine.py aibroll add <ID>` puts them in (credit "AI image (Muse)", engine
  patch `VIA["muse"]`). Rona's picker chooses only lines no camera filmed (the past, space, inside a body, the future):
  a history video often gets none.
- Thumbnails: `thumbnails` = `own+muse` -> Muse makes 2 pictures into `<dir>/thumb_ai/`, `thumbs make --ai-dir` adds them.
- Settings: `engine` defaults to `rona`; `sfx_source` to `builtin`; the `ai33` music / `ai33_image` visuals / `own+ai33`
  values count as their Muse or free twins.

## Scheduled V0002 fixes (2026-12-14)
- **Caption and cut sync**: `rona_engine.py job` first runs `align_voice`: faster-whisper "base" listens to the AI33 voice
  (`transcribe --align`, writes only `job/align.json`), and `words_json` matches the script's words to the heard words
  (difflib, unmatched words spread between anchors). Used when 60% or more match; else the old SRT spread, logged. AI33's
  cues alone put captions and cuts up to 4 s early in a 21-minute video; aligned, the error was 0.08 s at most in testing.
- **Captions option**: with Rona's engine `captions` is on or off; `style` means on (Rona's subtitles: one line in a dark box
  that follows the sentence). Captions are on screen whenever someone speaks; that is the design.
- **Music**: a bed used in the last 5 videos is passed over (`library/music_web/recent.json`), the pick is random among the
  close matches, and a horror / creepy piece only beds a mood that asks for one (engine patch, `sounddesign._pick_music`).
- **End screen: none.** Switched off (`gtaui/endscreen.ENDSCREEN_ON = False`, the user's call): the same end screen on many
  channels made with this skill is a template. The last shot keeps its own footage; scripts end on a payoff, no call to action.
- **Branded clips**: a hit whose title or channel says bodycam, police activity, dashcam, visualizer, lyrics, reaction,
  meme or prank is refused at search (`fetch.branded`) and flagged by `screen_check.py` (`branded`).
- **Render speed on Muse** (`MUSE_ENV`): 24 fps (a fifth fewer frames to capture), CRF 21 (smaller file), one render-doctor
  round (V0002's second round re-rendered 2 parts for 2 hours to the same frames). A video's upload over 1 GB goes straight to
  `fit_size.py` (H.264 veryfast unless under 3 Mbit/s: minutes, not V0002's 1h48m HEVC encode).
- **More elements per style**: Documentary's planner now offers 11 elements (was 6) with "never the same twice in a row";
  Discovery, Consumer News and Car Investigation got the built-in elements they were missing. The catalog packs and the other
  built-in styles already offer every element they have.
- **No approval cards from the render** (2026-12-14, Muse's approval history: fonts.googleapis.com and
  raw.githubusercontent.com cards timed out during every render part): HyperFrames asked Google Fonts for fonts the page
  already embeds, ran a daily GitHub skills check and an update check that can self-install a newer HyperFrames.
  `env_of` sets HYPERFRAMES_NO_UPDATE_CHECK / NO_AUTO_INSTALL / SKIP_SKILLS and NODE_OPTIONS `--require
  scripts/rona_shim/hf_offline.cjs`, which answers those three hosts with an immediate 404 in-process (the same result a
  timed-out card gave, without the wait). Tested: frames identical to a render that fetched the fonts.
- **No "HTTPS/TLS connection to www.youtube.com" cards from the footage step** (2026-12-14, about 20 timed out
  during V0002): fetch's internet check (`_net_ok`, run after every failed or empty shot and every 30 s in an outage)
  opened a bare socket to www.youtube.com:443. Muse lets programs out only through its HTTPS proxy, so it saw a direct TLS
  connection and asked; the youtube.com website rule does not cover that card. With a proxy in the environment the check
  now sends a HEAD request through it, like the downloads (a site that answers at all = online). rawpixel.com (photo files
  that Openverse results point to) is in netcheck's list.

### V0004 review (2026-12-16)
- **Captions and cuts 1-3 s ahead of the voice**: `align_voice` skipped listening whenever a word-timed transcript.json
  existed - and AI33 always sends one, with estimated times. Now only a transcript heard on Muse (transcribe_local,
  it has "language") skips the listen; AI33 voices are always aligned (`align.json`, the log's `words: aligned ...`).
- **Captions column honoured**: `none`/`keywords` no subtitle line; `kinetic` bold word-by-word (plan `caption_look`
  "pop"); `full`/`style` the quiet one-line subtitles. Before, everything but `none` became the one-line subtitles.
- **Timed-out approval cards from footage**: Openverse limited to its Flickr and Wikimedia providers (RONA_OV_SOURCES).
  archive.org and nasa.gov still need an "Always allow this site" answered on a background card once.
- **Straps on the subtitles**: with a subtitle line drawn, the bottom-left straps (name, place, kicker) sit above it
  (hf_build `CAP_LIFT`). Fact boxes on the subtitle line already turn the subtitles off while they show.
- **Labels on the wrong picture**: a shot with no footage of its own holds the shot before's picture; its name / fact /
  key-word labels are left out there (the build log: `label left out`). The planner notes say a name strap goes only on
  that person, a fact box only on a picture of what it names, never a mood line.
- **Cut units**: the Documentary `stat_type` / `map_circle` type their unit / place inside the shot's time.
- **One photo held 8-12 s**: a still over 6.5 s on screen cuts to closer details of itself every ~4 s (`still_cuts`).
- **Wrong peaks for Machapuchare**: a photo search (Openverse, Commons) that names a particular thing - a word capitalised
  in the search, or said capitalised over the shot; never a country / state / generic word - takes only a photo whose title,
  tags or description name it (`photo_names` / `names_photo`). The country / state files the place test reads
  (`engine/library/maps/geo`) now ship with the skill. Redo and archive step limit 60 (was 40).
- **google.com and Microsoft cards (2026-12-20)**: the page-screenshot Chrome in `studio.fetch` runs with Chrome's background
  traffic off (`_SHOT_FLAGS`: no updates, safe browsing, sync, metrics); `transcribe_local.py` switches onnxruntime's usage
  events off (`disable_telemetry_events`) before faster-whisper's voice filter starts - onnxruntime 1.32 on Linux sent them to
  mobile.events.data.microsoft.com. Without that switch the filter is left off and onnxruntime never starts.
- **Modern footage on WWII lines**: a search for a past era (a year before 1990, a decade, archival, world war) refuses
  hits titled re-enactment, airsoft, a war game, Leopard 2, Bundeswehr, Ukraine, a 2010s/2020s year (`wrong_era`).
