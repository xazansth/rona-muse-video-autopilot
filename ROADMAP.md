# Rona Muse Video Autopilot: the plan

Rona Muse is Muse Video Autopilot (sheet in, finished video in Google Drive out, on a 06:00 / 18:00 schedule) rebuilt on
Rona Studio's editing process. Scope: **video style, quality, editing and uploading to Drive.** Muse is the agent that
does the work: it writes, plans, searches, downloads, reviews (in parallel), renders and uploads. No Gemini key, no
cookies, no proxies, no localhost page, no Pexels / Pixabay.

The old Muse autopilot roadmap (v5, frames and boxes and the rest) is kept in `docs/muse-autopilot-roadmap-v5.md`.

## Kept from Muse Video Autopilot
- the Sheet (`Videos`, `Dashboard`, `Settings`), Status / Step / Progress, `REDO` / `SKIP`
- the 06:00 and 18:00 schedule, run lock, retries, exact failure reasons in the row
- AI33 for voice, speech-to-text and music; keys only in Muse's Secure Vault
- Drive upload, the PC relay for videos over 1 GB, full quality first
- self-update from GitHub (`stable` / `main`) with selftest and rollback
- the per-video random recipe (palette, fonts, text effects, pacing, card sets)

## Ported from Rona Studio
1. **Styles: every long-form one, random per video** (or named in the row's `Style`)
   - catalog: Viet Documentary (hookdoc), Consumer News, Top List, Discovery, Documentary, Deep Dive,
     Car Investigation, Flight Test, Naval Power, Game Hype, Comic Lore, Movie Explainer
   - packs: archive_desk, archive_desk_plus, apex_tier, collage_paper, deep_wild, dispatch, parallax_archive,
     red_protocol, redmap, teal_dossier, wartech, footy_crt, footy_narrative, footy_prime, footy_punch
2. **Script**: Rona's Script Reaper method (hook first, story check, fact-check budget)
3. **Plan shots**: one main subject per video, the style's motion templates, the graphics pass
4. **Find footage**: YouTube, Wikimedia Commons, Openverse, Europeana, Internet Archive, Vimeo; the subject's own
   photos first; a photo before a card. Licence: Automatic / Creative Commons only / Every licence.
   Matching: Exact (8 tries, 5 min a shot) / Faster (4 tries, 2 min a shot). Clips vs photos mix.
5. **Footage review + line check**: parallel Muse agents compare 3 frames of every shot with its words; misses get
   new footage
6. **Build scenes**: Rona's HyperFrames composition + the sound-design pass (sound effects With / Without)
7. **Render in parts** on Muse's CPU (slow is fine)
8. **Render doctor**: black / frozen frames found, cause named (join / shot / render), fixed, checked again (max 2
   rounds), new footage when a clip is the cause
9. **Final QC**: codec, loudness, flashes, freezes (Muse autopilot's `qc.py` checks merged in)
10. **CREDITS.md + footage-rights list** (every non-CC clip with its times), **chapters** for the description

## New in Rona Muse
1. **No template look**: style x recipe x structure x template mix differs per video, plus a **repeat check**
   against the channel's earlier videos (YouTube's inauthentic / mass-produced content rule)
2. **YouTube monetization check** at three points
   - script: original, adds value, advertiser-friendly, facts sourced
   - edit: limits on third-party clip length and share, transformed and narrated over (reused content rule)
   - thumbnail + title: match the video, not misleading, nothing shocking, sexual or violent
3. **Thumbnails made by Muse**: several AI-image thumbnails per video, ranked, saved to Drive, `Thumbnail` column
4. **AI images and clips in B-roll** (Off / A few / Some): never a real person's likeness, a brand or fake
   evidence; the delivery note reminds you to tick YouTube's "altered or synthetic content" box when it applies
5. **`Policy` column** next to `Quality`: pass, or a warning with its reason

## Left out
Pexels / Pixabay; Gemini, WhisperX, cookies, proxies, the localhost page, GPU setup, cloud GPU render; gta_* and
ig_* styles; 3D Documentary, 3D Shorts, Stickman (for now); Shorts, Head Cast / Facecam, Clipping Farm, Live Clip
Watcher; Ideation, Niche Finder, Channel Autopilot, YouTube posting; the Editor window, Premiere / CapCut export,
add-ons market, membership, bug reports. Muse autopilot's own ffmpeg renderer is replaced by Rona's renderer.

## Phases
| # | Phase | State |
|---|---|---|
| 1 | Base repo from Muse Video Autopilot v6.0.4, renamed; Pexels and Pixabay removed | done |
| 2 | Rona's engine in `engine/`; styles, random pick among fitting styles, planner agents, script method | done |
| 3 | Footage search: Rona's sources and options, photo fallback | done |
| 4 | Footage review / line check with parallel Muse agents, re-fetch of misses | done |
| 5 | HyperFrames build, sound design, render in parts, render doctor, final QC | done |
| 6 | Repeat check, monetization check, thumbnails, AI B-roll | done (V0005) |
| 7 | One test video per style family on Muse, reviewed frame by frame, then `stable` | running (4 tests: Dispatch, Documentary, Archive Desk, Discovery) |

## Phase 2 notes
- The engine is Rona's code unchanged (`engine/`, from Rona commit in `engine/RONA_COMMIT`); Muse drives it through
  `scripts/rona_engine.py`. Settings `engine`: `muse` (default until phase 5) or `rona`.
- Per-video variety inside a style is NOT randomised: Rona's styles are designed looks (theme colours, fonts, CSS);
  a random accent would break them. Variety = a random fitting style per video + Rona's per-script plan; the repeat
  check in phase 6 adds the rest.
- Viet Documentary (hookdoc) is listed but not picked: Rona builds it by hand (studio.hookdoc). A later phase.
- The engine still carries Rona's GTA, Stickman, 3D, Shorts and desktop modules (cross-imports); they are never run.
  Prune them once phase 5 runs end to end with tests.
- Asset pack (fonts, sfx, light leaks, backdrops, maps, icons, style pack media; ~450 MB): a public GitHub release,
  downloaded by `rona_engine.py setup` (phase 5).

## Phase 3 notes
- Footage is Rona's own `studio.fetch`, unchanged. Muse's differences are only Rona's switches, set by
  `rona_engine.py` (MUSE_ENV): no Chrome login (FETCH_COOKIES_BROWSER=""), no community library (needs a Rona
  membership), yt-dlp kept current by `deps` once a day instead of Rona's own updater.
- The picture check (SigLIP) runs on CPU: `deps --gate on` installs CPU torch + transformers; off -> RONA_NO_GATE.
- Python packages live in `$WORK/tools/rona_pylib/py<version>`: compiled packages only load in the Python they
  were built for.
- Website screenshots need headless Chrome (phase 5 installs it with HyperFrames); until then those shots get a photo.

## Phase 4 notes
- Review is Rona's own `studio.review` (split, merge, redo, hardmiss, cards). Muse's workers read the same batch prompts
  Rona's review agents read; they need to see images (the contact sheets).
- The contact sheets need Rona's fonts, so the asset pack started here: release `assets-v1` holds `fonts.zip`
  (Google Fonts, OFL / Apache, licences inside). `rona_engine.py setup` installs parts listed in ASSET_PARTS once and
  records them in `library/.assets.json`. Phase 5 adds the other folders to the release (licences checked per folder).

## Phase 5 notes
- The render is Rona's `render_parts --detach`; Muse polls `app.status check`. `render-tools` installs Node packages
  (HyperFrames 0.7.111, as Rona pins it) and HyperFrames' Chrome into `$WORK/tools/hf_cache`.
- Asset pack: release `assets-v1` now holds every folder the build reads (fonts, sfx, fx, bg, icons, maps, emoji,
  Collage Paper textures); the owner confirmed the rights to the unlicensed-looking folders (fx, bg, icons, textures).
  Stock clips (no stock footage) and style-pack preview videos are left out.
- `footage_licence` default is `cc`: Rona's `auto` took 6 of 9 test shots from standard-licence uploads (claimable).
- `deliver` keeps Rona's private list of claimable clips out of the description (`description_credits.txt`).
- Sound designers sometimes skip the music bed: the skill adds one with `sounddesign music` when cues.json has none.
- `engine` stays `muse` by default until test videos on Muse pass (phase 7).

## First Muse test (2026-12-10, V0001, 3 min, USS Iowa, Dispatch style)

DONE: in Drive with sound (-14.2 LUFS), credits and QC sheet; quality 90/100. Times: footage 29 min (44 shots), review split 53 s,
render 3 parts of 12-18 min (2 h 50 min wall clock with restarts), sound 1 min apply, deliver 2 min 40 s, upload 1 min 23 s.

Found and fixed (all on main): /tmp is a 512 MB tmpfs (pip, render: TMPDIR under $WORK); HyperFrames telemetry card; numpy 2.5 /
OS scipy / OpenCV 5 broke the picture check and face finder (Rona's pins, rona_pylib-only version check, YuNet model vendored);
style_pack re-downloaded every setup; soundfile/librosa missing; a run ended its turn after a background step; Muse restarts
killed detached steps (restart rule); Sheets connector pauses stopped the run (batched writes, wait out the pause); render sized
from the host's RAM, not the container's (cgroup limit -> RONA_RENDER_WORKERS / RONA_PART_VIDEOS); YouTube search fallback
through the Data API (custom.youtube).

Not fixed, for later: Muse's outbound network was down ~1 h 15 min (nothing to fix in the skill: steps wait it out); Rona has no
"YouTube unreachable" switch for one connection, so a dead YouTube costs 2 min 41 s a search (an upstream Rona change); the GTA 6
tier prints a harmless error in hardmiss (no switch in Rona); `update.py apply --channel stable` fails while there is no stable
branch (phase 7 makes it). The test video kept 25 weak shots (the redo could not search during the outage) and a 1.3 s freeze.

## Second Muse test (2026-12-10, V0002, 3 min, Hoover Dam, Documentary style)

DONE, quality 100/100, 3:05, -14.1 LUFS, every source free-licensed. On 30576d4.

- Times: update 1m28s, setup/deps/render-tools 8 s, selftest --live 1m32s (all ok, youtube_api "key works", render speed 3.93),
  script (3 researchers caught a myth in the hook; 4 length cuts) about 7 min, tts 43 s, plan 25 shots, footage 22m50s
  (+ retry 6m25s), review 46 s, redo 14m39s (15 of 20 fixed), 2nd look, hardmiss + 3 cards, render 1h09m in 2 parts
  (38.0 + 29.2 min, no restart, no doctor, no freeze), sound 50 cues + bed, deliver 1m57s, upload 1m10s.
- Worked on Muse: the restart rule (footage killed 2.5 min in, restarted, finished), batched sheet writes (no rate limit),
  the temp folder, render limits from the container memory (no frozen footage), soundfile/librosa, update.py.
- Found and fixed:
  - the picture check never ran: its model was not downloaded before the run (huggingface.co did not answer mid-run) ->
    deps downloads it (c0cbe9e); then "protobuf not found": pip --target in separate calls deleted the shared google/
    folder -> one pip call, a package counts only if it imports (2d83579)
  - a finished background step woke nothing; the run sat an hour until a person wrote -> `rona_engine.py wait <ID>` as
    Muse's own background command (b3d5fd6); a pgrep loop did the same for this run's render and woke Muse on time
  - the done row write put Quality one column left again -> SKILL rule: row writes by header, read back
- Open: 7 of 28 shots still weak (YouTube download skipped some shots: "no download lane"; Rona suggests proxy logins,
  which this setup does not use); the "dark tense" music search failed with IncompleteRead (fallback bed used).

## Third Muse test (2026-12-10/11, V0003, 10 min, The Great Molasses Flood, Archive Desk style)

DONE, quality 90/100 with WEAK 89/113, 9:25, -14.0 LUFS. On eec7312 (later fixes told to Muse during the run).
Total 9h56m (18:00 to 03:57), with about 6 Muse runtime restarts, every one recovered by Muse itself.

- Times: update 1m23s, deps 6m39s (installed protobuf; picture model cached), selftest ok (render speed 3.89),
  netcheck 29/29 (the person approved the site cards), script 1,519 words (6 research fixes), tts 564 s, plan 111 shots,
  footage 1h56m (+ retry-missing, + retry-skipped cleared 6 of 7), review 104 of 113 to fix, redo of all 104 for hours
  with restarts (23 new clips), 2nd look, hardmiss 2 + 3 cards, render about 3h04m in 8 parts + a doctor round,
  sound 159 cues + bed, deliver 6m41s, upload 7m50s (747 MB, first try).
- Verified: c0cbe9e + 2d83579 (the picture check ran), b3d5fd6 (Muse renewed `wait` itself after every restart and
  never sat idle), the row-by-header rule (Quality and Notes landed in the right columns).
- Found and fixed: the plan merge dropped 17 article_page overlays (JSON keys arrived as text) -> e67bb77 (also in
  Rona Studio 7c7e88f, listed in engine/PATCHES.md); Muse asked for a proxy refresh -> run --retry-skipped once, never
  ask (fbc7689); the 104-shot redo took hours -> redo cap of 40, longest on screen first (2cfa6db); weak videos looked
  done -> the WEAK W/N flag, CHECK BEFORE UPLOAD in Notes and Needs you on the Dashboard (c9cd2ed, worked first time).
- Open: thin period footage (89 of 113 weak, 34 with no footage, holding a neighbouring picture); a 0.9 s join freeze at
  70 s that two re-renders did not change and a 3 s freeze at 206 s where shot 40's clip ran out; deliver QC lists
  many short freezes and slowed windows; Muse restarts keep killing detached steps. Ideas not decided: archive.org /
  Library of Congress film sources, AI images for weak shots, Pexels for modern texture shots only.

## Archive films (after the third test)

`rona_engine.py archive <ID>` runs after the first review and before redo-pick: the review's misses get free film footage from
the Internet Archive, Wikimedia Commons video and NASA (public domain, CC0, CC BY), picked by the picture check, cut a little
longer than the shot. Filled shots skip the redo and go to the 2nd look. Local test on 5 Molasses-Flood-era shots (16 min,
then 6 min for one shot again): a 1906 Market Street film for "a horse-drawn wagon on a city street" (0.79, very good), a
locomotive cab for "an old steam train" (0.73, weak), and on a 2nd try a 1941 Pearl Harbor newsreel for "ships in a harbor"
(0.56: right picture, wrong event - the picture check cannot tell place or year, so the 2nd look must judge every fill).
First Muse run (V0004): every search failed with CERTIFICATE_VERIFY_FAILED - Muse re-signs HTTPS with its own root, and common.py trusted only certifi's list, which under the engine's package folder lacks it -> the system store plus certifi; a shot whose searches all failed on the network is no longer marked as tried, and 3 in a row stop the step. Most of its time is film downloads (whole files, at most 200 MB each); --max-min 40 caps it. Possible
next: the Library of Congress' films, and a title check against the video's own place and year.

## Fourth Muse test (2026-12-11, V0004, 7 min, How the Golden Gate Bridge was built, Discovery style)

DONE in 6h13m (13:45 start, 19:58 done), 06:58, quality 90, WEAK 60/86 (flagged CHECK BEFORE UPLOAD). 84 shots planned
(86 after splits); footage 49 min + 9 min retry for 2 empty shots; 1st review: 74 of 84 to fix. Archive step (after the SSL
fix): 33 of 40 filled in 25.3 min (18 Commons, 15 archive.org), both empty shots filled - but the 2nd look passed only 3 of
the 33 (period film of the bridge, not the line's own detail: the net, the catwalks, the scaffold fall); the redo of the
other 40 also passed 3 of 33. Hardmiss 5, cards 3. Render: 2 Muse restarts (killed at part 2, then during the doctor's
re-render of part 6) cost about 1 h; the doctor left 2 freezes (join at 353.9 s, 3 s lost frames at 384.7 s). Lessons: the
line check is stricter than the picture check for history lines - either count period film as fitting for "the era" lines or
search the archive for the line's own detail; 33 fills came from 15 films, so cap the uses per film; Muse restarts are now
the biggest time cost.

## After the fourth test (2026-12-11)

Watched frame by frame (every 3 s):
- **Subtitles on the style's own words**: Discovery's `karaoke` statement ("HIS FIRST DESIGN WAS SO UGLY") is drawn at y 930,
  on the subtitle line, and says the same words: both showed on top of each other (0:30, 3:03). Engine patch: the statement
  turns the subtitles off while it is on screen (`ctx.caps_off`, see `engine/PATCHES.md`). Other styles' bottom labels
  (consumer `point_label`, hookdoc `hd_label` / `hd_pill`, insolite `fact_box`, comiclore `cl_caption`) sit near the same line:
  check them in their style's test.
- **Named people never shown** (Strauss got a Jacksonville drawbridge): new step `rona_engine.py people` after the footage. A
  real person checked on Wikidata gets their own free photo in the shot that first names them, and Rona's photo treatments
  draw the name tag. With no free photo, the shot gets a name card instead. Local test on the V0004 names: Strauss (public
  domain) and Roosevelt (CC BY) got photos; Moisseiff, Ellis, Zampa (only CC BY-SA) and Morrow got name cards. Kermit Moore
  and Donald Bryan were skipped (no article naming the bridge).
- **Archive fills judged on the line's detail, then looked at**: searched and scored for the reviewer's fix and the shot's
  must_show without the subject's words; one film fills at most 2 shots. A local test showed the picture check still cannot
  tell "cable spinning on the catwalk" from opening-day film of the finished bridge (0.976): the step now cuts up to 3 moments
  a shot (`--stage find`), one Muse worker looks at their 3-frame strips and picks one or none (`review/archive_pick.json`),
  and `--stage apply` fills only the picked shots, so the refused shots get the redo instead of keeping a wrong film.
- Still open: a modern crisis-line sign at 4:03 on a safety-net line (an off-topic, sensitive picture the review passed);
  newsreel intertitles ("FINAL TRIBUTES TO GREAT STATESMAN", 5:09) in archive fills; Muse restarts during the render (2 in
  V0004, about 1 h).

## Phase 6 notes
- **Thumbnails** (`thumbs.py`, `rona_engine.py thumbs make|apply`, step 10b): Rona's own thumbmaker (10 finished thumbnails from
  the video's own pictures, SigLIP keeps guns and blood off them; free) and, with `thumbnails` = `own+ai33`, 2 AI33 pictures
  fitted to 1920x1080. One worker looks at the numbered pick sheet, refuses what is misleading, shocking, an AI-made real person
  or a logo, ranks the best 3 and judges the title. They go to Drive with the video; `Thumbnail` = the best one's link.
  Not Arena (Rona's AI flow needs the member's login there).
- **Monetization check** (`policy.py`, `references/monetization.md`): the script (unfriendly words counted, the title's
  promise, Muse's own reading against a checklist), the edit (one source over 20 %, unfree clips over 15 % or 10 s,
  unnarrated stretches, the synthetic-content note for AI images) and the thumbnail / title (the pick worker). `Policy` =
  `pass` or `warn: ...`; a warning never stops a video.
- **Repeat check** (`policy.py repeat` / `remember`, `$WORK/channel_history.json`): style within 3 videos, music within 5,
  opening line, title pattern ("how the X was built" a 3rd time), clips shared with an earlier video, thumbnail layout 3 in a
  row. The style rotation itself was already in `pick-style` (never one of the last 3).
- **AI B-roll** (`rona_engine.py aibroll`): Rona's `studio.aibroll` picks the shots (no real person, brand or evidence) and
  writes the prompts; each picture is made with AI33 (550 credits, capped by `ai_images_max_per_video`) and added with
  `--via ai33` (engine patch: the credit says AI33).
- Sheet schema 5: `Thumbnail` and `Policy` columns, `thumbnails` setting (added by the usual migration).
- Tested locally: policy checks on a fake job (all warnings fire), the thumbnail sheet / pick / apply with stand-in pictures,
  the AI33 credit. Not yet tested: Rona's maker and AI33 images on Muse.

## Fifth Muse test (V0005, done 2026-12-12 02:47)
- DONE in 5h13m: Quality 90, WEAK 56/92 (CHECK BEFORE UPLOAD), Policy pass, 3 thumbnails (Rona's own, magazine / mosaic /
  fanned cards; 0 refused; title pass), repeat history started (1 video). Drive:
  https://drive.google.com/file/d/1Hft0PLA8BlpEf4_XVL7PTNTwBzXCtjDM/view - folder
  https://drive.google.com/drive/folders/1D6AvwA1wTapTYd9L5XpOfR_YianjJnWM
- Phase 6 on Muse: policy script / edit / repeat / final, thumbs make / pick / apply, upload of the thumbnails, remember: all
  worked first time. Muse restarted twice (archive find, render) and recovered both times.
- Watched (user's download, 7:44): good archive look, photos and films match the lines, dates/counters/name labels clean.
  Fixed after watching: a quote page at 2:54 drew one sentence at 29 px in the top-left of a blank white page (article_page
  now sets a short quote large and centred); a re-enactor's museum talk (someone else's video, twice) and a decayed film at
  1:48 now get flagged by the screen check; the thumbnail words were the title cut short (Muse now gives a 2-3 word hook).
- Wright brothers, Archive Desk+. Found and fixed during the run (fc61763 and the next commit):
  - a relative `--job` put `style.json` under the rona root: every job path is now made absolute;
  - the people step dropped Wilbur Wright as "the same person" as Orville (same surname): only a title ("President
    Roosevelt") or the same first name now means the same person;
  - Lilienthal and Langley were skipped because the shot where the name starts was a card: it now looks ahead ~6 s;
  - the reviewer called Orville's portrait a hard miss (the line was about his machine): redo-pick and the archive step now
    leave the people step's portraits alone.
- AI b-roll: Rona's picker found no shot that suits an AI image in a history video (every line is a real person, place or
  event) - correct, 0 credits.

## Built while V0005 rendered (no new test yet)
- Commons photo pool in the archive step (thin old topics), the screen check (hotline signs, intertitles, gore, guns, logos),
  every style's bottom label hides the subtitles under it. Tested locally: the screen flags V0004's hotline sign and an
  intertitle and passes a newspaper line; the pool found 254 free Wright-brothers photos and offered a 1903 glider photo for
  the glider line; apply turns a picked photo's shot into a photo shot.

## AI33 only for the voice (2026-12-12, the user's decision)
- Own voice-over -> transcribed on Muse's CPU (faster-whisper), no AI33. AI b-roll pictures and AI thumbnails -> Muse's own
  image tool. No AI33 music, sound effects or pictures; `engine` defaults to `rona`.

## How to work on any phase
Change the code on `main`, test locally with `dev/`, then on Muse with "test the newest version", review the video
frame by frame, and only then move it to `stable`. Run `python rona_muse_video_autopilot/scripts/selftest.py`
before every commit.


## Live install and schedule test (new Muse account, 2026-12-12)
- Fresh install from the README's one message: skill, AI33 key (secure page), netcheck 37/37, selftest (render speed 5.4-5.75),
  engine + picture check + render tools, sheet + Drive folder, voice George. About 50 minutes, most of it the 1.8 GB of packages.
- V0001 "The Discovery of Tutankhamun's Tomb" (2 min, made with the user there): DONE 2:16, Dispatch, Policy pass, QC clean,
  WEAK 11/27 (thin free footage of the tomb). One Muse restart in the render: recovered (part 2 re-rendered).
- Schedules: 06:00 and 18:00 daily created. The 06:00 run fired on time, saw V0001's run lock and stood down (Succeeded).
- V0002 "How the Hoover Dam was built" (2 min) made by a one-time SCHEDULED run with nobody touching it: started 07:08:05 on
  time, auto-updated 99beca0 -> 5c73fc8, DONE 2:04, Archive Desk, Policy pass, QC clean, WEAK 14/23, no approval card asked.
  Muse's run history shows "Queued" for a run that is running (misleading label, Muse's side).
- Found and fixed during the night (all pushed):
  - the picture-check model failed behind Muse's proxy through Hugging Face's Xet path: downloads without Xet
  - setup went idle after a background step: setup now waits on its own background steps
  - approval cards: Muse judges each request, so netcheck's bare pages passed while the run's real searches (background work,
    `runtime.detached_exec`) were asked: youtube.com / www.youtube.com (also HTTPS/TLS), googlevideo.com, ytimg.com,
    wikimedia.org, wikipedia.org, huggingface.co. Settings have no way to add a site by hand. New setup step `tools-check`:
    a real YouTube search + thumbnail + 2 s download and a real topic search on Commons, Wikipedia, Wikidata, Openverse,
    Archive.org and NASA, as background work, so these cards come at setup. Its first version returned a second "ok" key
    (TypeError) - fixed
  - the picture check re-checked Hugging Face at every load: offline once the model is cached
  - screen check: video game footage (a Crimson Desert clip filled a Tutankhamun shot) is flagged; "dead body" split from gore
    and allowed on burial / mummy / tomb lines (a Carter documentary moment was dropped)
  - people step: Dispatch's layout shots counted as cards, so Howard Carter got no portrait - a layout shot can hold one
- Still open: YouTube bot checks on Muse's IP close the YouTube lane for some shots in every run (no cookies / proxies by
  design), so free archives carry most shots; WEAK counts stay high on thin-footage topics.

### After watching V0001 / V0002 (fixed before `stable`, 2026-12-12)
- Dispatch's wire headline broke words mid-word and ran off the strip: letters grouped per word, the first line sized to fit.
- Three V0001 shots were AI-generated video of Howard Carter (channel "Redrawn AI"), one V0002 shot another channel's cartoon
  documentary ("HGDocu"): the YouTube filter reads the channel too; the screen check flags AI-made credits and docu channels.
- Upright phone videos in baked-in black bars (V0001 1:54): flagged by the screen check.
- Modern stock on 1930s lines (V0002 block walls, a gutter): Rona's archive mode never turned on because the scripts spell years
  in words - era() now reads them. `stable` = 74d4e34. First video on it: watch it before promoting anything newer.
- Second live install (2026-12-12): this Muse machine gives Puppeteer its own Chromium (`/opt/hatch/bin/hatch-chromium-sandbox`,
  no network) that refuses a debugging port, so motion graphics setup failed ("use --remote-debugging-pipe"). The motion
  renderer now launches Chrome with `pipe: true` (tested locally with Puppeteer's own Chrome too).

### Second account's test video (V0001 Tutankhamun, 2:09, watched 2026-12-12)
- Clean otherwise: real Carter / Carnarvon / Gerigar photos, no AI shots, no docu cartoons, Dispatch not used. Muse flagged
  CHECK BEFORE UPLOAD (12 of 24 shots weak); the weak lines became text cards (8 s "ROBBED TWICE THEN FORGOTTEN",
  "NO CURSE INSCRIPTION").
- A Burton stereo card (the same photo twice side by side) filled 0:38-0:44, and an upright museum photo with black bars baked
  into the file sat boxed inside its card at 1:55: the screen step now repairs every downloaded photo in place first (bars
  trimmed with gate._bar_box; a stereo card found by matching the photo with itself shifted 38-62% of its width keeps its left
  copy - real Commons stereo cards 0.59-0.95, ordinary photos and panoramas at most 0.45).
- Words-only cards now leave the screen after 3.5 s (a typed date after 3 s) and the picture next to them takes the rest of
  the line (`hf_build._cap_word_cards`, in memory at build time; plan `card_max` 0 turns it off). Lists keep their line.

## Scheduled V0002 review (elephants, 21:01, 2026-12-14)
Found in the user's review and our frame check, and fixed:
- Captions and cuts up to 4 s ahead of the voice (AI33's cues spread linearly): whisper alignment of the script words.
- The same horror music bed ("Welcome to HorrorLand") on two videos, one about elephants: no repeat of the last 5, random
  among close matches, no horror pieces on calm topics.
- The same "WATCH THIS NEXT" end screen every time: end screen switched off for every video (the user's call).
- A "POLICE ACTIVITY" bodycam clip and a whale clip under visualizer bars: branded clips refused by title / channel.
- Render time (14 parts 19.5 h + 2 doctor rounds 4 h): 24 fps, CRF 21, one doctor round on Muse. Expected about 25-30%
  less render time; the rest is Muse's CPU (one part at a time). 8-12 minute videos stay the practical length.
- Upload (2.1 GB failed twice, then a 1h48m HEVC encode): over 1 GB goes straight to an H.264 fit (minutes).
- Styles: Documentary offered 6 of its 14 built elements, Discovery 4 of 9, Consumer 3 of 9, Car Investigation 10 of 13:
  9 more offered (each test-rendered); Documentary asks for a varied graphic every 20-40 s.
- Approval cards during renders (fonts.googleapis.com, raw.githubusercontent.com, timed out in background work every
  part): HyperFrames' font lookup, skills check and self-update stopped in-process (hf_offline.cjs + env switches).
- "HTTPS/TLS connection to www.youtube.com" cards (about 20 timed out in V0002's footage step): fetch's internet check
  opened a bare socket past Muse's proxy; it now asks through the proxy. rawpixel.com (Openverse photo files) added to netcheck.
- V0004 review: captions/cuts ran 1-3 s ahead (AI33's transcript skipped the listen) - fixed; Captions column now
  none/keywords/kinetic/full/style as the sheet says; Openverse only from approved hosts.
- V0004 graphics: name / place straps lifted above the subtitle line; name, fact and key-word labels left out on a shot
  that holds another shot's picture, and the planners told to put them only on a picture of what they name; the
  Documentary stat and map types its unit / place inside the shot ("264 battal" fixed); a still on screen over 6.5 s is
  cut into closer details of itself every ~4 s; past-era searches refuse hits titled modern / re-enactment / game.
- V0004 picture fit: a photo search that names a particular thing (Machapuchare, Pokhara, a person) takes only a photo whose
  title / tags / description name it - "Annapurna, Nepal mountain" no longer passes on 'nepal' + 'mountain'. The engine's
  country / state list (library/maps/geo countries50m + admin1_50m) was never shipped - now it is, so the place test knows
  countries and states on Muse too (and maps draw). Redo and archive step: 60 misses (was 40).
- Approval cards for google.com (studio.fetch) and mobile.events.data.microsoft.com (the word alignment): the page-screenshot
  Chrome now runs with its background traffic off; onnxruntime 1.32's usage events (faster-whisper's voice filter) are
  switched off before it starts.
Still open:
- Picture fit of YouTube clips is still judged by the picture check alone (a clip title seldom names the line's thing).
- A garbage dump on a line about hearing, an officials' meeting for "scientists": picture-to-line fit is still the weakest step.
