# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Smart finder: the member's own footage library (library/smart/ - index.db + clips/ + images/, on this PC).

Every clip and picture a finished video's REVIEW KEPT goes in; the next video's first fetch takes from it before any search (no
YouTube request, no download for the shots it fills) and today's fetch does the rest. Build stages 1 + 2 of the 2026-11-13
smart-sourcing design (rona-admin status/2026-11-13-smart-sourcing-design.md) with Rona's answers of 2026-11-14.

ON FOR EVERY MEMBER since 2026-11-17 (the owner, 08:50: "either way users will test and we will catch bugs"), after the boat
re-test's fixes (the unknown-class rule, the 30-day rule counting a use whose clip stayed on screen, review fill's softer live rule,
a countdown's number is no model): UNLOCKED and GROW below are True - every member's library grows from their finished videos (the
disk cap, trim and the free-disk floor hold), and since THE OPEN LIBRARY's release (2026-12-07, below) the footage step takes from
it from the member's first video; only on a PC that turned the open library off (RONA_SMARTLIB_OPEN=0) does the niche lock hold
again - from 10 finished videos in one niche (before that only a HARD shot - one the fetch would otherwise end NOTHING FOUND - may
take a clip of its own subject: THE HARD SHOT). Its
What's new entry is library/whatsnew.json's "2026-11-17-smart-finder" (on top). The release switch stays as ONE switch for a future
lock (cloud.UNLOCKED's pattern): UNLOCKED = False brings "coming soon" back on every REUSE path and on the page (its greyed card)
and lets a tester's RONA_SMARTLIB_UNLOCK / RONA_SMARTLIB_NEED count again; that lock's own unlock then needs a NEW What's new id
(closing the popup marks every id in the file seen - studio/whatsnew.py mark_seen). The kill switch RONA_NO_SMARTLIB=1 (the
environment) turns Smart finder off on one PC: no reuse and no growing (killed). THE OPEN LIBRARY (2026-12-01, below; its ONE
switch RONA_SMARTLIB_OPEN, ON for every member since 2026-12-07 - the line RONA_SMARTLIB_OPEN=0 in the studio's .env turns it off on
one PC): no niche lock - reuse from the first video - and the first fetch takes
a row before the search only at a strong, fresh match; every other shot goes on to the community library and a fresh search, the
library its fallback after it (before the closest clip).

  python -m studio.smartlib status [<slug>]          the library (items, size, videos), "reuse on from the first video" and the
                                                     videos per niche (the open library off: "X/10 videos in this niche")
  python -m studio.smartlib search <slug> <shot>     the library rows for that shot: picture-check score, or why one is left out
                                                     (the open library: before the search or after it only, and why)
  python -m studio.smartlib ingest <slug>            a finished video's kept shots -> the library (every join does it by itself)
  python -m studio.smartlib backfill [--again]       every finished video's kept shots (the first ingest runs it by itself)
  python -m studio.smartlib forget <id>              one row out of the library, its file and its uses too
  python -m studio.smartlib set smart_reuse on|off   reuse earlier clips from the first video (on by default; the open library
                                                     off: once the niche is unlocked)
  python -m studio.smartlib set reuse_days <N>       not reused in the same channel's videos for N days (30; 0 = off)
  python -m studio.smartlib set cap_gb <N|auto>      the library's disk cap (auto: 20 GB, never more than 10 % of the free disk)
  python -m studio.smartlib set share on|off         the community library's sharing (not on yet - nothing is shared)
  python -m studio.smartlib trim                     the library down to its cap now (files go, their rows stay)
  python -m studio.smartlib niche <slug> "<niche>"   name the niche of a finished video (its niche counts it;
                                                     X/10 with the open library off)
  python -m studio.smartlib niche --unnamed "<niche>"   ...of every finished video that names no niche yet

INGEST (stage 1) - after the join writes CREDITS.md (app/jobs.py s_join; studio/render_parts.py join_and_qc: the console render, the
assembly line, the cloud join): after_join starts `ingest <slug> --join` as its own process (projects/<slug>/smartlib.log, a low CPU
priority) - the join never waits for it nor fails by it; only for a reviewed video of this studio's projects/ (a test's fixture
never starts one). Only the shots the review KEPT (kept_shots), and only from a video with a review VERDICT: the team review's
merged misses.json (review/, an assembly part's review/p<K>/) or the member's approval of the page's own review. The line check
alone (`review lines`: lines.txt / lines.json name no verdict - its misses live in the console's head and the final report) and a
look dealt out but never merged (split.json) store nothing. Never a shot the last look still calls a miss, a shot of a look batch
that was never merged / NOT DONE (no row for it), a round-1 miss whose clip a redo kept, a clip a redo kept or brought after the
shot's last look (sources.json "kept": the redo's "still a miss"; "redo_at" newer than that look), a Faster near miss, a card, a
website screenshot, library/stock, an AI image or another creator's gameplay; nothing from a video whose licence mode forbids
reuse (reuse_forbidden: a commentary video - its footage is the work, fair use judged for THAT video -, a GTA 6 video, a request
with "no_reuse"). One row per item: a COPY of media/shot_<id>.* (never a link - a later `ffmpeg -y` on the project's file would
write into the library) cut to the window the fetch's own cut test cleared (its sources.json from - to: fetch.clean_offset checks
the clip's first shot + 1.5 s; the 3 s past it - fetch.EXTRA - were only room to step around a cut, never checked and never on
screen), the original sources.json entry (url, title, channel, licence, YouTube id + window, whether its channel is verified)
+ the licence class (cc / standard / unknown) + the credit line, the words said over the shot, its must_show, its names / places
(with their states) / species as fetch reads them, the SigLIP frame embedding of the copy (gate's 2 frames, with the model +
gate._GATE_V), the dHash of a picture, the niche / channel, the project, dates and uses. The same YouTube moment (windows
overlapping half) or the same picture (url, dHash) from another video is that row again: one more use - and when that row's file
is gone (deleted by hand or by a disk cleaner, a cleanup's file-less row) this shot's copy becomes its file again, with its window,
size and embedding. One writer at a time (library/smart/.lock, pid + stale rule as studio/joblock.py; held for one item at a time,
so a fetch's use never waits behind a long ingest); a copy a killed ingest left half-way (clips/.in_*) goes at the next ingest.
BACKFILL - the first ingest (and every later one: a Fast-export video never joins here) ingests the finished videos the library has
not seen yet (Rona's answer 4: only the shots review kept, while media/ still holds them; free_space removes media/). Their
videos count toward the niche even with nothing left to copy. ONE background step at a time (_worker, library/smart/.worker): a
join while another join's step runs stores its own video only, without the picture check - never two backfills side by side,
each with SigLIP loaded. A join's backfill writes its lines about the member's OTHER videos into the library's own log
(library/smart/ingest.log), never into projects/<slug>/smartlib.log: a bug report carries a project's newest logs.

THE LIBRARY ROUND (stage 2) - fetch_round, studio.fetch's FIRST fetch (no redo), before subject films and any lane: every shot with
no sources.json entry yet (video / image, not a card / screenshot / extinct-animal line) is matched against the rows - kind, the
request's licence (a Creative-Commons-only shot never gets a standard-licence row: fetch's own ccq), the shot's avoid / avoid_channels
/ avoid_photos / avoid_lib, not used in this video, not used in another video of THIS channel in the last 30 days (Rona's answer 1,
reuse_days), long enough (fetch's SHORT_TAKE), an archive video only archive rows, the ENTITY rule (_entity_why: the row must name
the line's species - never another species -, the animal of an animal line (never a namesake: Shark Tank's "sharks"), the subject
it is about, the names it says, its own places - never a place namesake: Abilene, Kansas for Abilene, Texas), then scored with the
picture check (gate's own maths on the stored frames, one text pass a shot) and kept >= FLOOR (0.3, review fill's FILL_MIN).
Best pairs first; fetch.Claims holds the rest exactly as for a download (a YouTube window once, MAX_USES / MIN_GAP_S, a picture
on screen once by url and dHash - no row twice in a video). Before the copy, the first fetch's own checks run on the row's file
with THIS line's words (_copy_checks): a source cut / black flash in the part this shot shows (fetch.has_cut over its length + the
transitions - all of the copy when it is slowed to fit), then what the redo runs on a new clip (review._fetch_checks, the same
gate functions): the title / channel / re-upload rules, another channel's logo / watermark / captions / ticker (the line's own
broadcaster's corner bug passes: gate.owner_mark), a slide, black / a still; a picture's logo / flat-graphic tests (never a subject
photo's, as in the fetch). A line about screens, documents or logos keeps its marks (gate.DOC_WORDS / LOGO_LINE) - THIS line, never
the one the row was kept for. The copy lands as media/shot_<id>.*, and sources.json gets the original entry + "lib": <row>
(CREDITS.md credits the upload unchanged); the use is recorded at once. Shots it does not fill go through today's fetch unchanged.

THE LOCK (Rona 2026-11-14; kept as it is on 2026-11-22: "The library's 10-videos-in-one-niche lock + the 30-day rule STAY as they
are"): reusing earlier clips waits until the member has finished NEED (10) videos in the
SAME niche (niche_of: the niche the request names, else its channel - the Autopilot channel its run was made for (a run from before
runs kept it: the first channel's, autopilot._run_cid's rule; never the Autopilot channel of today) or the request's channel name -,
else the member's own style for one niche - a Video Reaper style or a NICHE MATCH tune. A catalog style is no niche (Documentary
holds shark, aviation and history videos alike) and an Autopilot video whose run file is gone has no known channel: such a video
counts toward no niche and its round stays locked (stage 4's niche choice names it). niche_count: every finished video of the
niche in projects/ - past ones too, reviewed or not - and a removed project folder while the library holds its clips). Ingest runs
from day one, so the library grows while locked. lock_status() / `status` give the page its "X/10 videos in this niche" (stage 4
shows it - only while the lock holds); settings smart_reuse (on by default once unlocked) and reuse_days live in
library/smart/settings.json. What the lock holds: every ORDINARY shot - the first fetch's round (fetch_round), the redo tier
(Tier: a redo shot before any search) and review fill / hardmiss (Fill). What it does not hold: ONE step, THE HARD SHOT
below - and nothing at all while THE OPEN LIBRARY's switch is on (below: the owner's words of 2026-12-01 take the lock away;
the 30-day rule stays) - every member's default since its release of 2026-12-07: the lock holds only on a PC that turned the
open library off (RONA_SMARTLIB_OPEN=0).

THE HARD SHOT (2026-12-01): a shot the fetch would otherwise end NOTHING FOUND - its searches ran TO THEIR END, its photo step found
no photo of the line and nothing after it filled the shot (the closest clip, the wiki / web / library-stock steps; a redo shot with
an old clip keeps that one) - asks the library through reuse_ok(hard=True) (studio.fetch._hard_lib), whatever its niche's count. A
search cut short (the fetch's "partly" / "yt_skipped" reasons: every search came back empty, a failed search, lookup or download,
a slow or blocked lane, bot checks, an old yt-dlp) makes no hard shot: that 'nothing found' keeps its reason and the next run /
--retry-missing / --retry-skipped searches it again first (the hardlib review, 2026-12-01). Rona's own
order for such a shot (2026-11-15, quoted at fetch.py's photo step): "(1) a PHOTO of that exact thing, with the calm still moves,
(2) a clip of the same subject this member already downloaded, (3) only then a card" - step 2 sat behind this lock, so the shot
went from its photo step straight to the card; and his words of 2026-11-30: the smart finder that uses clips "should be on when
sourcing is slow and the shot is hard to find". The niche lock is for shots a search can still fill; this shot's search is over and
the only thing left after it is a card. Everything else holds for it: the licence mode (reuse_forbidden: never a GTA 6 / commentary
/ no-reuse video - the fetch never asks on a GTA 6 or commentary video at all), the kill switch, the release switch, smart_reuse off,
the 30-day rule (reuse_days: never a row used in another video of the same channel within 30 days - _Round), every filter of the
round and the entity / subject rule (_Round.why, _entity_why), FLOOR, the first fetch's own checks on the copy with THIS line's
words (_copy_checks: a cut in the part it shows, marks, slides, a still, the title rules) plus the fetch's face check
(fetch.has_talking_head: every check a downloaded clip gets), the run's Claims. Its entry says "lib_hard" and the fetch's line
"[hard shot] your library #N ..."; a stand-in like a photo (a later redo of the shot whose YouTube search the lanes cut short gives
it back marked "yt_skipped": --retry-skipped searches it again; an offline run never takes one: fetch._weak).

THE OPEN LIBRARY (2026-12-01, the owner: "the smart finder also shouldn't be locked to 10 videos, it's on by default, reaper knows
if there are enough clips or useful clips he needs, it's his call anyway, it should check on broader search - what worked for Barndo
Central a month ago might not work again so adapt to what's new"). ONE switch: RONA_SMARTLIB_OPEN (open_lib - .env's line first, then
the environment: 1 / on = on, 0 / off = off, not set = OPEN_DEFAULT). RELEASED 2026-12-07: OPEN_DEFAULT = True, on for every
member, on the owner's word in chat ("switch off has to be switched on. Since it was green. We will test it later.") - his timed run
on the main PC (his sourcing rule: a change to how the fetch searches is timed on the reference plan first - working minutes, tries
and the NOTHING FOUND count) comes LATER and is no longer a condition of the release. TURNING IT OFF ON ONE PC: the line
RONA_SMARTLIB_OPEN=0 in the studio's .env (the env file the studio reads, below; read at every round, no restart) - the niche lock
holds again there, exactly as before the release; RONA_SMARTLIB_OPEN=0 in the environment works too, and the .env line wins over it.
THE TIMED RUN, LATER (the lock against the open library, both takes on the main PC): (a) the switch's line - RONA_SMARTLIB_OPEN=0
for the take with the niche lock, RONA_SMARTLIB_OPEN=1 (or no line) for the open take - goes into the env file the
studio READS - netproxy.ENV_FILE: the file RONA_NETPROXY_ENV names when the studio was started with it set (a no-proxy copy of .env),
else this studio folder's .env -, read again at every round (no restart). Never a console variable alone: an Autopilot / page video
runs in the studio server's own environment (app/jobs.py env), which a variable set in another console never reaches - only a
studio stopped and started fresh from that console has it (python -m app.open --restart and the page's Restart start the new studio
with the OLD one's environment: app/server.py _ENV0), and the env file's own RONA_SMARTLIB_OPEN line beats it; (b) `python -m
studio.smartlib status`, run with the studio's own RONA_NETPROXY_ENV, says whether "the open library is on" and where it read the switch
(open_where: that env file or the console's environment); the take's own proof is in its fetch log - the round's last line names
"the open library (RONA_SMARTLIB_OPEN)" (where the switch is set; a member's run, where nothing sets it, says "the open
library"); (c) A / B takes on different channel names - the round records its picks at once and the
30-day rule then hides them from the same channel's next video - and take B fetches BEFORE take A's join: the join ingests A's kept
clips as NEW rows kept today (strong, fresh: 0.5), so a B fetched after it fills its lines from A's own downloads and measures A,
not the library. A copy of the library per take (RONA_SMARTLIB_DIR) reaches a take only through the studio's own environment: it is
read once, when the studio starts (LIB - never through the env file), so only a studio started fresh from a console that has it
set uses it; (d) beside the minutes and the tries compare the footage step's last line (N from your library, N from the community
library, N with nothing found, N without YouTube), the closest clips ("using the closest clip"), the shots the round sent to the
search (its "#K waits (match, last kept, needs)" lines) and the ones the library filled after it ("[after the search]"). Its release
(2026-12-07) set OPEN_DEFAULT = True (RONA_SMARTLIB_OPEN=0 now turns it off on one PC) and changed, in the same commit, every text
that stated the 10-video lock as the default (tools/smartlib_selftest.py section 39 fails a release that leaves one):
app/static/guide/index.html's THREE Smart finder sentences (the footage step's "once you have 10 finished videos in one
niche", the note "Smart finder starts after 10 finished videos", the Good to know box's "starts after 10 finished
videos"), the chat-first skill's Smart finder line ("from 10 finished videos in one niche" - that skill is at its size limit:
the same length, never a longer line), the make-video skill's Smart finder sentence ("only from 10 finished videos in the niche (until then ... locked ...)"), its open-library
sentence (no longer kept off for the owner's run) and its "Smart finder in the redo (from 10 videos in the niche", the page's
sf.card_intro / sf.card_intro_shared (7 languages - they now show only on a PC that turned the open library off, so they name no
number), a NEW What's new entry (the old entries stay as they were; section 39 looks for one that names your library's first video
or the 10 videos), the words that kept the switch to the owner's run - this text's and the make-video skill's: they now say how
RONA_SMARTLIB_OPEN=0 turns the open library OFF on one PC (section 39 fails a release that keeps them) - and the selftest checks that
test the niche lock as the default (tools/smartlib_selftest.py - section 39 (a) too - and tools/hardlib_selftest.py: they set
RONA_SMARTLIB_OPEN=0 in the test's own .env). While it is on:
(1) NO NICHE LOCK: reuse_ok passes every video from its first - one of no known niche too - on every reuse path (the round, the redo
tier, fill / hardmiss); the licence mode, the kill switch, the release switch and smart_reuse off still say no, in that order.
lock_status / status / show_line / the page (open: true - "from your first video") never show an X/10; the niche is only counted.
(2) RONA STUDIO'S CALL, shot by shot, in the first fetch's round: a row fills a shot BEFORE its search only at a STRONG, FRESH match -
its picture-check score >= strong_bar(its age). STRONG = 0.5 for a row a review kept today: review.POOL_FILL_MIN, the code's own
"shows the line this well - it goes before the rest" bar; the right picks measured on this PC scored 0.44-0.99 (fetch.POOL_SURE's
note) and the right fill lends 0.48 or more (review.FILL_MIN's), the wrong ones under 0.1 - FLOOR 0.3 sits between the two, a
strong match above every measured right pick's low end. FRESHNESS on the model's own scale (the score is sigmoid(117.3 x cosine -
12.9): a straight line in the score sat on the curve's flat end - 0.99 at 59 days, a cosine no right pick reaches): the odds the bar
asks for x AGE_ODDS (3) every AGE_DAYS (30) - 0.51 at 1 day, 0.59 at 10, 0.75 at 30, 0.84 at 45, 0.90 at 59 -, and a row kept
STALE_DAYS (60) or more ago never fills a shot before its search. The age (_Round.age) = the days since a review last kept a clip
of the row that a SEARCH found (its newest "kept" use: that video's finish), else since it was added: a reuse of the row that a
review kept is a "kept_lib" use (_put_item) and never makes it fresh again - one fallback reuse never turns a 90-day-old row new,
and a row that went before the search and was kept still ages; an ingest from before "kept_lib" wrote such a reuse "kept" (every
library reuse a review kept since 11-17): _Round reads it as the reuse it was when that video's sources.json names this library's
row on the shot (_reused - _put_item's own test), with no write and no migration. WITHIN ONE CHANNEL the bar starts at 0.75: a
row comes back to the channel that kept it only after REUSE_DAYS (the 30-day rule), so a one-channel member's rows meet the 30-day
bar at best (another channel's videos: from 0.5). The best pairs go first by the score minus the age term (a fresher row beats an
older one that scores a little higher). Every other shot - its best row weaker or older: one line each, "#K waits (match, last
kept, needs)" - goes on to the community library's own round and today's search (below), and the library stays its fallback AFTER
the search, at FLOOR, of any age: (3) studio.fetch._lib_after, right after the shot's photo step - BEFORE the closest clip (a clip
the picture check refused), the wiki / web / library-stock steps and a card (Rona's order: a photo of that thing, then a clip of
its own subject the member downloaded, then a card) - "[after the search] your library #K ..."; a search cut short (the lanes, bot
checks, every search empty, a failed search or download) takes the row all the same, as a stand-in marked "yt_skipped" (the lanes'
reason, else fetch.CUT_SKIP): --retry-skipped searches it again, the stand-in kept when nothing better comes - never 'nothing
found' where the member's own library shows the line; the entry is "lib_hard" (fetch._weak: never offline, _stand_in). A CUT_SKIP
stand-in is no YouTube skip for the brain's Faster rule (fetch._finish's skipped_yt counts the lanes', HD's and an old yt-dlp's
only: the switch off, such a shot ends 'nothing found' with its "partly", which the brain never counted either). A library pick
that a redo or --retry-skipped REPLACES with another clip never shipped: its "picked" use becomes "replaced" (fetch._redo_end ->
replaced) and the 30-day rule reads it like a refused one - only while its clip is still on a screen of that video (_on_screen),
never a refusal of the row. (4) THE REDO TIER (Tier.pick,
before a redo's search): the same strong, fresh gate - a weaker or older row waits for the redo's new searches and comes back after
them (_lib_after; a soft miss only above its old clip). Review fill / hardmiss: FLOOR, any age (after the redo: the last step before
a card). (5) THE COMMUNITY LIBRARY keeps its own round: other members' rows go first at FLOOR (no age is known - on a PC with no
download proxy for every shot it has rows for, the owner's 2026-11-30 decision: a kept window is one download where a search costs
up to 8); only a community row that is the same clip as a row of the member's OWN library that can still fill a shot
(_Round.own_twin: its YouTube window, film frame or picture's url; its file there) is held to that row's bar (communitylib._ask_judge),
that row its fallback after the search - the member's own month-old clip never comes back first through the community library;
the round's lines say where the shots it leaves go. What it does not change:
the 30-day rule (REUSE_DAYS, the owner's 11-22 decision - switch on or off, since the smart-open review it holds across the two
libraries: a row of this library and the community row of the same window are one clip, _Round.twin_recent - a film's frame by its
second, a picture by its url, never by a dHash alone: different pictures of one shape - the Moon, Jupiter, a glow on black -
hash a bit apart, fetch.PIC_DEGEN), FLOOR, the entity / subject rule and every copy check, GTA 6 / commentary / no-reuse videos
(never).

TWO LOCKS, never mixed up: the NICHE LOCK above (Rona's rule: reusing earlier clips waits for 10 videos in one niche - every
ordinary shot; only THE HARD SHOT is outside it, for the reason above; it holds only while THE OPEN LIBRARY is off - on a PC whose
.env says RONA_SMARTLIB_OPEN=0 since the release of 2026-12-07; none while it is on, every member's default) and
the RELEASE SWITCH (our rule for untested features, cloud.UNLOCKED's pattern): UNLOCKED = True since the unlock (2026-11-17, above;
it was False until then). In a future lock (False) every REUSE path (the round, the redo tier, fill) is off for members - one line
a run: "[fetch] your library: coming soon" (nothing at all on a GTA 6 / commentary / no-reuse video). Growing the library is under
NEITHER lock (Rona's answer 4 + his unlock rule: past videos' kept clips count and are backfilled) - GROW waited for stage 6's
run 0 (the 11-16 review: a member's first backfill copies, cuts and embeds every kept shot of every finished video, up to the cap,
right after their next join, at a low CPU priority, one background step at a time) and is True since the unlock too, like
UNLOCKED. The cap holds during every copy, never under FREE_FLOOR_GB free, and the library never sits in a cloud-synced folder
(LIB: OneDrive / iCloud -> the per-user app folder). A video whose voice-over is not English (studio.vlang; a language vlang
has no words for too) reuses like an English one since the "x F2" commit (2026-11-17): the rows' readings are English, so its
lines are read in English - their English caption must_show_en (a plan made before it: its first 2 searches, gate.wanted's words)
for the species and the picture check, the English names of what is said over them (fetch._en_names: the map files' countries /
states in the studio's languages, big places, common names - 'Floride' is Florida) for the names and places (_en_view, _en_line);
the rows it stores carry the same English readings. A line in a script with no Latin letter (Arabic ...) takes a row only with
its own English caption: no name of it can be read in English otherwise (_Line.blind). Testers only, in a future lock (.env or
the environment): RONA_SMARTLIB_UNLOCK=1, RONA_SMARTLIB_GROW=1, RONA_SMARTLIB_NEED=<n> (the niche lock's 10 - honoured only while
UNLOCKED is False: since the unlock it is ignored, so Rona's 10 can never be lowered by an env var; THE OPEN LIBRARY is no tester's
switch: on for every member since 2026-12-07, it has no lock at all, and its RONA_SMARTLIB_OPEN=0 brings the 10 back on one
PC). Kill switch (the environment): RONA_NO_SMARTLIB=1 - no reuse (reuse_ok) and no growing (growing, after_join). Never
locked - the way out always works: status, search, forget, set, trim, niche, embed.

STAGE 3 - the library in the redo (studio.fetch._do_shot asks Tier.pick before any search of a redo / assembly-line shot: a soft
miss only for a row that beats its old clip, a hard / empty one at FLOOR - THE OPEN LIBRARY: only a strong, fresh match there, the
rest after the redo's search; the run's own Claims), in review fill / hardmiss
(fill_pick: after the job's own clips, before a card - once per video, SRC_CAP per source video, never the clip of the shot before),
the first fetch's round also fills a kept 'nothing found' shot, avoid_lib + refuse(): a refused library shot's row learns it and
retires at RETIRE_AT (2) refusals; the subject lock in the entity rule (3b: a subject video's generic line takes only rows of THIS
subject). The rows' embeddings are scored in one product a shot (_score_rows).
STAGE 4 - the disk cap (cap_bytes: the member's cap_gb or 20 GB, never more than 10 % of the free disk + the library's own bytes),
trim() (retired rows first, then the oldest last use, then the oldest added; never a row picked in the last 48 h nor a file Windows
holds open; the ROW stays, file-less), free_space's store before a project's media/ goes, the niche a past video belongs to
(library/smart/niches.json, `niche`), the page's settings + its X/10 line (app/smartlib_api.py, app/static/smartfinder.js).
STAGE 6's FIX - THE ENTRY LOCK (the boat test, 2026-11-16: in a top list 8 of 10 library shots showed ANOTHER entry's boat on
lines that say "she" - picture scores 0.99, explorer yachts look alike): every row knows what it SHOWS - "about", the list entry of
the line it was kept for (shot_entry) or that video's one subject, stored at ingest; a row from before the column reads it from its
source project's plan.json (in memory in every reuse path, stored by the background step's about_pass - never a write inside a
fetch) - plus the model names its title / must_show write and the entries of this list it names (_things). In a top list such a
row goes only to the shots of THAT entry or to a line that names the thing ("another entry's subject: the row shows Arksen 85, this
shot is about Hanse Explorer"); in a one-subject video a row of ANOTHER named subject never fills a line that does not name it (the
subject lock, extended); a row that names nothing stays usable on any shot. The round, the redo tier and fill / hardmiss all judge
rows through _entity_why (_lock_why), and `search` shows the reason.
ROUND 2 (the 11-16 verifier): what a clip SHOWS (shows) reads its TITLE first - a lone name as its head ("Alioth - ...", "LATITUDE |
..."), a yard ("Latitude Yachts"), a code model ("Sanlorenzo SX88", "Oasis 40M"), the entries of this list -, then the names of the
line it was kept for, then that line's entry / subject - unless its title shows only scenery or a place (the Svalbard drone and the
Lofoten sailing film kept on Latitude / Dirona lines stay usable on any shot); a category subject ("explorer yachts") is no
subject; a lower-case voice-over / a name said with its number names a thing; a shot whose countdown heading its plan's list missed
("7. Polar Bound": studio.listheads, stale_shots) belongs to no entry until it is planned again; review fill's OWN pool lends a
top list's clips under the same lock (PoolLock - live for every member, the library's clip by its row).
THE RE-TEST (2026-11-17, not passed - fixed below): (a) THE UNKNOWN THING - library row #20 (the Svalbard drone kept "from yacht"
on run A's Latitude line) showed a tall ship it does not name and filled a Polar Bound line at 0.90. A row that shows an instance
of a class (a boat, a vehicle, an aircraft, a train, a building, a person: _classes of its title + the must_show it was kept for -
_shown) and names none is an UNKNOWN one: never on a line about a NAMED thing of that class (its list entry, the video's one
subject; the class of each: the words of its shots - _thing_classes); scenery with no such object stays usable (_unknown_why).
(b) The 30-day rule counts a use the review marked "refused" while its clip STAYED in that video (the redo kept it - run B's
shot 23) or that video cannot be read (_on_screen). (c) Review fill's lent clip (PoolLock - LIVE for every member's top-list fill,
never behind the lock): the re-test lent shot 17's "Sailing Florence" clip (the yacht Florence's vlog) to a Northabout line. The
library's whole rule on it (_entity_why) cut that fill from 45 shots with a donor to 22 - Rona, 2026-11-17: "1 softer", "not
everyone is doing boats" - so fill has its own SOFT rule (_live_why): a donor is refused only when it names, or was kept for, a
specific thing of the line's class that is not the line's own (the entry lock on what it shows, the uploader's own thing - a
series named after one, "Sailing Florence": _uploader_things -, another model, another species); an unknown / generic one of the
class, scenery and a place it does not name pass (fill is the last step before a card). The library keeps its whole rule.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import array, contextlib, json, math, os, re, shutil, sqlite3, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")


def _synced(root):
    """is this studio folder inside a cloud-synced folder? Windows: under %OneDrive% / %OneDriveConsumer% / %OneDriveCommercial%
    (members keep the studio there: the 11-12 OneDrive <Arabic name> bug); a Mac: under ~/Documents, ~/Desktop or ~/Library/Mobile
    Documents (iCloud Drive's "Desktop & Documents")"""
    if os.name == "nt":
        tops = [os.environ.get(k) for k in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial")]
    elif sys.platform == "darwin":
        h = os.path.expanduser("~")
        tops = [os.path.join(h, "Documents"), os.path.join(h, "Desktop"), os.path.join(h, "Library", "Mobile Documents")]
    else:
        tops = []
    r = os.path.normcase(os.path.realpath(os.path.abspath(root)))
    for t in tops:
        if t:
            t = os.path.normcase(os.path.realpath(os.path.abspath(t)))
            if r == t or r.startswith(t.rstrip("/" + os.sep) + os.sep):
                return True
    return False


def _lib_dir(root=None):
    """where the library lives (stage 4.1b): library/smart/ of the studio folder - except in a cloud-synced folder, where up to 20 GB
    would upload to the member's own cloud (OneDrive's free 5 GB fills and stops syncing their other files) and SQLite's WAL files
    meet the sync client: then the per-user app folder, Team mode's pattern (teamflag.base / root8) - %LOCALAPPDATA%/rona/smart/
    <root8>/, ~/Library/Application Support/rona/smart/<root8>/. RONA_SMARTLIB_DIR = a folder of the tester's choice"""
    root = root or ROOT
    if os.environ.get("RONA_SMARTLIB_DIR"):
        return os.path.abspath(os.environ["RONA_SMARTLIB_DIR"])
    if not _synced(root):
        return os.path.join(root, "library", "smart")
    try:
        from studio import teamflag as TF
        return os.path.join(os.path.dirname(TF.base()), "smart", TF.root8(root))
    except Exception:                                  # noqa: BLE001 - (no team module: the same place by hand)
        import hashlib
        b = (os.path.join(os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local"), "rona")
             if os.name == "nt" else os.path.join(os.path.expanduser("~"), "Library", "Application Support", "rona"))
        r8 = hashlib.sha256(os.path.normcase(os.path.realpath(root)).encode("utf-8")).hexdigest()[:8]
        return os.path.join(b, "smart", r8)


LIB = _lib_dir()
NEED = 10                    # finished videos in the niche before the library round runs (Rona's unlock rule, 2026-11-14)
FLOOR = 0.3                  # the least picture-check score a library row needs for a shot (= review.FILL_MIN: a clip lent by fill)
STRONG = 0.5                 # THE OPEN LIBRARY (the module text): the least score a row needs to fill a shot BEFORE its search, for a
#                              row a review kept today (= review.POOL_FILL_MIN: "shows the line this well" - it goes before the rest)
AGE_ODDS, AGE_DAYS = 3.0, 30.0   # ...older: the odds that bar asks for (p / (1 - p)) x AGE_ODDS every AGE_DAYS since a review last kept
#                              a clip of the row a SEARCH found - on the picture check's own logit, linear in its cosine (0.75 at 30
#                              days, 0.90 just before STALE_DAYS), never the saturating end of its curve (the smart-open review)
STALE_DAYS = 60              # a row last kept this long ago (two of REUSE_DAYS) never fills a shot before its search - only after it
REUSE_DAYS = 30              # not reused in another video of the same channel for this many days (Rona's answer 1; settings)
EMB_DIM = 768                # SigLIP base: 768 numbers a frame
LOCK_STALE_S = 600           # the writer lock is held for one item (ms - s): older = left by a killed process
LOCK_WAIT_S = 300
WORKER_STALE_S = 24 * 3600   # the background step's lock (.worker) is held for a whole backfill: only a gone process or this age
#                              (a pid Windows gave to another program) makes it stale
LOG_MAX = 2_000_000          # the library's own log (ingest.log): over this, its newest half is kept
TOOL_KINDS = {"podcast", "shorts", "headcast", "stickman", "doc3d"}     # (app.status.TOOLS: desks that are no b-roll video)
KINDS = {"youtube": "video", "wikimedia": "image", "openverse": "image", "web-image": "image", "youtube-frame": "image"}
ENTRY_KEYS = ("platform", "id", "title", "channel", "author", "url", "license", "from", "to", "kind", "pics", "portrait", "query")
CUT_SLACK = 0.25             # a copy this much longer than its window (sources.json from - to) is cut to it at ingest (fetch.EXTRA)
VIEW_IN, VIEW_OUT = 0.3, 0.42  # hf_build: a shot plays its clip from 0.3 s on (data-media-start) for its length + 0.42 s (transitions)
NO_NICHE = ""                # niche_of: no niche known - counts toward none, unlocks nothing
RETIRE_AT = 2                # refusals (each a video + shot) that retire a row: never offered again (the design, 2026-11-13)
CAP_GB = 20                  # the disk cap: 20 GB or 10 % of the free disk, whichever is smaller (Rona's answer 2) - a member
CAP_SHARE = 0.10             # may LOWER it (cap_gb 0-20), never raise it
FREE_FLOOR_GB = 18           # no copy into the library while the disk has less free (2 x assembly.RENDER_FREE_GB: the next render)
PICK_HOLD_S = 48 * 3600      # trim never takes the file of a row picked this recently (a fetch / a review may still copy it)
NICHE_MAX = 80               # characters of a niche name (the page's field, `niche`)
_TL = threading.local()      # .held = this thread holds the writer lock (nested writes never wait for themselves)
_TLOCK = threading.RLock()

# ---------------------------------------------------------------- THE RELEASE SWITCH (cloud.UNLOCKED's pattern - see the module text)
UNLOCKED = True              # True = reusing earlier clips for every member (since the unlock, 2026-11-17); False = a future lock
GROW = True                  # the library grows from every finished video (Rona's answer 4) under the cap, above the free-disk
#                              floor (since the unlock, 2026-11-17); a future lock of the growing = GROW and UNLOCKED False
COMING = "coming soon (Smart finder is being tested) - every shot searches as before"   # (said only in a future lock)
OFF = "off on this PC (RONA_NO_SMARTLIB=1) - every shot searches as before"             # (the kill switch's line)
OPEN_DEFAULT = True          # THE OPEN LIBRARY's switch (RONA_SMARTLIB_OPEN, open_lib - the module text): released 2026-12-07 on the
#                              owner's word - on for every member; RONA_SMARTLIB_OPEN=0 in the studio's .env turns it off on one PC
# (The unlock's What's new entry lived here as UNLOCK_NOTES while locked - it is library/whatsnew.json's "2026-11-17-smart-finder"
# now, on top.)


def _switch(name):
    """a tester's switch: 1 / true / yes / on, read NOW through netproxy._get (.env's line first, then the environment)"""
    try:
        from studio import netproxy
        v = netproxy._get(name)
    except Exception:                                  # noqa: BLE001 - a settings read never unlocks by accident
        v = os.environ.get(name) or ""
    return str(v).strip().lower() in ("1", "true", "yes", "on")


def unlocked():
    """THE release switch every REUSE path asks (through reuse_ok): UNLOCKED (True since the unlock, 2026-11-17), or - only while it
    is False, a future lock - a tester's RONA_SMARTLIB_UNLOCK=1. status / search / forget / set / trim / niche never ask it"""
    return bool(UNLOCKED) or _switch("RONA_SMARTLIB_UNLOCK")


def killed():
    """the kill switch RONA_NO_SMARTLIB=1 (the environment): Smart finder off on this PC - no reuse (reuse_ok: the round, the redo
    tier, fill) and no growing (growing: the join's ingest, backfill, free_space's store); the way out (status, search, forget,
    set, trim, niche) still works. While reuse was locked it only had the growing to stop - since the unlock it stops both"""
    return bool(os.environ.get("RONA_NO_SMARTLIB"))


def growing():
    """does the library grow (the join's ingest, backfill, free_space's store)? GROW / UNLOCKED (both True since the unlock), or -
    in a future lock - a tester's RONA_SMARTLIB_GROW=1; never with the kill switch RONA_NO_SMARTLIB=1"""
    if killed():
        return False
    return bool(GROW or UNLOCKED) or _switch("RONA_SMARTLIB_GROW")


def open_lib():
    """THE OPEN LIBRARY's one switch (2026-12-01, the module text): RONA_SMARTLIB_OPEN, read NOW through netproxy._get (.env's line
    first, then the environment) - 1 / true / yes / on = on, 0 / false / no / off = off, not set (or anything else) = OPEN_DEFAULT.
    On: no niche lock for any reuse path (reuse_ok) and the first fetch's round takes a row before the search only at a strong,
    fresh match (strong_bar); the kill switch, the release switch and smart_reuse off still win (reuse_ok asks them first)"""
    try:
        from studio import netproxy
        v = netproxy._get("RONA_SMARTLIB_OPEN")
    except Exception:                                  # noqa: BLE001 - (no netproxy: the environment alone)
        v = os.environ.get("RONA_SMARTLIB_OPEN") or ""
    v = str(v or "").strip().lower()
    if v in ("1", "true", "yes", "on"):
        return True
    if v in ("0", "false", "no", "off"):
        return False
    return bool(OPEN_DEFAULT)


def open_where():
    """where THIS process read THE OPEN LIBRARY's switch - `status`'s line for the timed run's check (b): the env file netproxy reads
    (netproxy.ENV_FILE: RONA_NETPROXY_ENV's file when that is set - a no-proxy copy of .env -, else the studio folder's .env), this
    console's environment, or not set (OPEN_DEFAULT). A studio reads the same only when it runs with the same env file / was started
    fresh from this console (the module text's THE TIMED RUN (a)) -> the words. The switch's own value only, never another one"""
    try:
        from studio import netproxy
        v, where = netproxy._where("RONA_SMARTLIB_OPEN")
        f = netproxy.ENV_FILE
    except Exception:                                  # noqa: BLE001 - (no netproxy: the environment alone)
        v = os.environ.get("RONA_SMARTLIB_OPEN", "").strip()
        where, f = ("environment" if v else ""), None
    v = " ".join(str(v or "").split())[:12]
    if where == ".env":
        return f"RONA_SMARTLIB_OPEN={v} in {f}"
    if where == "environment":
        return (f"RONA_SMARTLIB_OPEN={v} in this console's environment (no line in {f})" if f else
                f"RONA_SMARTLIB_OPEN={v} in this console's environment")
    return f"RONA_SMARTLIB_OPEN not set - OPEN_DEFAULT ({'on' if OPEN_DEFAULT else 'off'})"


def strong_bar(days):
    """THE OPEN LIBRARY: the least picture-check score a row needs to fill a shot BEFORE its search, by its age (days since a review
    last kept a clip of it that a SEARCH found - _Round.age): STRONG for a row kept today, and the odds it asks for x AGE_ODDS every
    AGE_DAYS - on the model's own logit (the score is sigmoid(scale x cosine + bias)): 1 day 0.51, 10 days 0.59, 30 days 0.75, 45
    days 0.84, 59 days 0.90 - so the bar rises evenly in the picture check's evidence; a straight line in the score itself sat on the
    curve's flat end (0.99 at 59 days: no right pick reaches it) -> the bar, or None: a row last kept STALE_DAYS or more ago, or of
    no known age, never fills a shot before its search (the search goes first; the library is its fallback after it - fetch.
    _lib_after, the redo, review fill - at FLOOR)"""
    try:
        d = float(days)
    except (TypeError, ValueError):
        return None
    if d != d or d >= STALE_DAYS:                       # (NaN: no known age)
        return None
    lg = math.log(STRONG / (1.0 - STRONG)) + math.log(AGE_ODDS) * max(0.0, d) / AGE_DAYS
    return round(1.0 / (1.0 + math.exp(-lg)), 4)


def reuse_from():
    """where reusing starts, in a line's words: "from 10 videos in the niche" (the niche lock) / "open from the first video" (THE
    OPEN LIBRARY) - review's hardmiss line"""
    return "open from the first video" if open_lib() else f"from {need()} videos in the niche"


def need():
    """the niche lock's count: NEED (10, Rona's rule) - a tester's RONA_SMARTLIB_NEED=<n> only while UNLOCKED is False (a future
    lock): since the unlock no env var can lower Rona's 10"""
    if not UNLOCKED:
        try:
            from studio import netproxy
            n = int(str(netproxy._get("RONA_SMARTLIB_NEED") or "").strip() or 0)
        except Exception:                              # noqa: BLE001
            n = 0
        if n > 0:
            return n
    return NEED


class Busy(RuntimeError):
    pass


def _p(*a):
    return os.path.join(LIB, *a)


def _j(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _say(m):
    """one whole line through netproxy.say's line lock: the redo tier is made and asked in a fetch lane's thread, where a bare
    print mixed with another lane's line (the 11-16 review: tier()'s 'coming soon' line on every member's redo fetch)"""
    try:
        from studio import netproxy
    except Exception:                                  # noqa: BLE001 - (no netproxy: a plain line)
        print(m, flush=True)
        return
    netproxy.say(m)


# ---------------------------------------------------------------- settings (library/smart/settings.json, this PC only)
def settings():
    s = _j(_p("settings.json"), {}) or {}
    s = s if isinstance(s, dict) else {}
    try:
        days = int(s.get("reuse_days", REUSE_DAYS))
    except (TypeError, ValueError):
        days = REUSE_DAYS
    try:
        cap = float(s["cap_gb"]) if s.get("cap_gb") not in (None, "", "auto") else None
    except (TypeError, ValueError):
        cap = None
    return {"smart_reuse": s.get("smart_reuse"), "reuse_days": max(0, days),
            "cap_gb": round(min(max(cap, 0.0), CAP_GB), 1) if cap is not None else None,
            "share": s.get("share") is not False,      # (the community library: share my kept clips' index rows - on unless turned off)
            "share_shapes": s.get("share_shapes") in (None, True)}   # (RI3 M2b: the shared scene memory - on unless turned off;
    #                                                                   anything but true / missing reads as off, as shapeshare reads it)


def set_setting(key, value):
    """smart_reuse on|off, reuse_days N (0-365), cap_gb N (0-20: a member may lower Rona's 20 GB, never raise it) | auto, share on|off
    (studio/communitylib.py: this PC's kept clips go into the community index - asking it stays on) -> the settings; a bad value
    raises ValueError (the page: 400), an unknown key SystemExit. A lower cap trims (the caller: trim())"""
    if key not in ("smart_reuse", "reuse_days", "cap_gb", "share", "share_shapes"):
        raise SystemExit(f"unknown setting {key!r} (smart_reuse on|off, reuse_days <N>, cap_gb <N|auto>, share on|off, "
                         f"share_shapes on|off)")
    if key in ("share", "share_shapes"):
        v = value if isinstance(value, bool) else str(value).strip().lower()
        if v not in (True, False, "1", "on", "true", "yes", "0", "off", "false", "no"):
            raise ValueError(f"{key} is on or off")
        value = v is True or v in ("1", "on", "true", "yes")
    elif key == "smart_reuse":
        if isinstance(value, bool):
            pass
        elif str(value).strip().lower() in ("1", "on", "true", "yes"):
            value = True
        elif str(value).strip().lower() in ("0", "off", "false", "no"):
            value = False
        else:
            raise ValueError("smart_reuse is on or off")
    elif key == "reuse_days":
        value = int(value)
        if not 0 <= value <= 365:
            raise ValueError("reuse_days is 0-365")
    else:
        if value is None or str(value).strip().lower() in ("", "auto", "none"):
            value = None
        else:
            value = float(value)
            if not 0 <= value <= CAP_GB:
                raise ValueError(f"cap_gb is 0-{CAP_GB} (GB) or auto")
    os.makedirs(LIB, exist_ok=True)
    s = _j(_p("settings.json"), {}) or {}
    s[key] = value
    tmp = _p(f"settings.json.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(s, fh, indent=1)
    os.replace(tmp, _p("settings.json"))
    if key == "share" and value is False:              # (the community library: what waited never leaves this PC - D5)
        with contextlib.suppress(Exception):
            from studio import communitylib as CL
            CL.share_off()
    if key in ("share", "share_shapes") and value is False:   # (RI3 M2b: the shared scene memory's kept table goes too)
        with contextlib.suppress(Exception):
            from studio import shapeshare as SS
            SS.shapes_off()
    return settings()


# ---------------------------------------------------------------- the index (SQLite: safe with several processes)
SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
  id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, file TEXT, bytes INTEGER, w INTEGER, h INTEGER, dur REAL, fps REAL,
  platform TEXT, src_id TEXT, url TEXT, src_from REAL, src_to REAL, total REAL, title TEXT, channel TEXT, author TEXT,
  license TEXT, lic TEXT, credit TEXT, entry TEXT,
  subject TEXT, head TEXT, line TEXT, must_show TEXT, names TEXT, places TEXT, species TEXT, archive INTEGER DEFAULT 0, match REAL,
  emb BLOB, emb_model TEXT, emb_v INTEGER, dhash TEXT, pics TEXT,
  niche TEXT, chan TEXT, project TEXT, shot INTEGER, added REAL, last_used REAL, uses INTEGER DEFAULT 0,
  refused_for TEXT DEFAULT '[]', retired INTEGER DEFAULT 0, about TEXT);
CREATE INDEX IF NOT EXISTS items_src ON items(platform, src_id);
CREATE TABLE IF NOT EXISTS uses (item INTEGER NOT NULL, slug TEXT NOT NULL, chan TEXT, niche TEXT, shot INTEGER NOT NULL, at REAL,
  how TEXT, PRIMARY KEY (item, slug, shot));
CREATE INDEX IF NOT EXISTS uses_chan ON uses(chan, at);
CREATE TABLE IF NOT EXISTS projects (slug TEXT PRIMARY KEY, niche TEXT, label TEXT, chan TEXT, finished REAL, ingested REAL,
  kept INTEGER, added INTEGER, known INTEGER, skipped TEXT);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
"""


def _db():
    os.makedirs(LIB, exist_ok=True)
    c = sqlite3.connect(_p("index.db"), timeout=60)
    c.row_factory = sqlite3.Row
    with contextlib.suppress(sqlite3.DatabaseError):
        c.execute("PRAGMA journal_mode=WAL")           # (readers - a fetch's round - never wait for a writer)
    c.execute("PRAGMA busy_timeout=60000")
    c.executescript(SCHEMA)
    if "about" not in {r[1] for r in c.execute("PRAGMA table_info(items)")}:
        with contextlib.suppress(sqlite3.OperationalError):    # (stage 6, the entry lock: a library made before the column gets it
            c.execute("ALTER TABLE items ADD COLUMN about TEXT")   # once - NULL = not read yet, about_pass / _rows fill it; another
            c.commit()                                         # process may have added it a moment before)
    return c


@contextlib.contextmanager
def _conn():
    c = _db()
    try:
        yield c
        c.commit()
    finally:
        c.close()


def _alive(pid):
    from studio.joblock import _alive as a
    try:
        return a(int(pid))
    except (TypeError, ValueError):
        return False


@contextlib.contextmanager
def _writer(wait=None):
    """ONE writer at a time (library/smart/.lock: {pid, at}; a lock whose process is gone or older than LOCK_STALE_S is stale - the
    studio/joblock.py rule). Held around one item's check-and-write only. Nested in the same thread: no second wait. wait = s
    before Busy (None: LOCK_WAIT_S)"""
    wait = LOCK_WAIT_S if wait is None else wait
    if getattr(_TL, "held", 0):
        _TL.held += 1
        try:
            yield
        finally:
            _TL.held -= 1
        return
    from studio.fslock import excl_open, drop_stale
    with _TLOCK:
        os.makedirs(LIB, exist_ok=True)
        lp, t0 = _p(".lock"), time.time()
        while True:
            try:
                fd = excl_open(lp)
                os.write(fd, json.dumps({"pid": os.getpid(), "at": time.time()}).encode())
                os.close(fd)
                break
            except FileExistsError:
                info = _j(lp, None)
                try:
                    age = time.time() - os.path.getmtime(lp)
                except OSError:
                    continue                           # (gone meanwhile: try again at once)
                if (isinstance(info, dict) and not _alive(info.get("pid"))) or age > LOCK_STALE_S or (info is None and age > 5):
                    if drop_stale(lp):
                        continue
                if time.time() - t0 > wait:
                    raise Busy(f"the library is busy (another process writes it: {info}) - try again")
                time.sleep(0.05)
        _TL.held = 1
        try:
            yield
        finally:
            _TL.held = 0
            for i in range(40):                        # Windows: a waiter reading the lock's pid blocks the delete for a moment
                try:
                    os.remove(lp)
                    break
                except FileNotFoundError:
                    break
                except OSError:
                    time.sleep(0.025)


def _uid(c):
    """this library's own id (meta "lib_uid": random, made with index.db) on an open connection"""
    r = c.execute("SELECT v FROM meta WHERE k='lib_uid'").fetchone()
    if r is None:
        import secrets
        c.execute("INSERT OR IGNORE INTO meta (k, v) VALUES ('lib_uid', ?)", (secrets.token_hex(8),))
        c.commit()
        r = c.execute("SELECT v FROM meta WHERE k='lib_uid'").fetchone()
    return r["v"]


def uid_here():
    """this library's uid, or None when this PC has no library yet (never made by asking)"""
    try:
        return lib_uid() if os.path.isfile(_p("index.db")) else None
    except sqlite3.DatabaseError:
        return None


def lib_uid():
    """this library's own id - written next to "lib" in sources.json (2b.1): a "lib" id of another library (a project from another
    PC, Team mode, a library deleted and made again - its ids start at 1 again) is never taken for this library's row"""
    with contextlib.closing(_db()) as c:
        return _uid(c)


def _agrees(r, e, dh=None):
    """row r holds the item of sources.json entry e: the same YouTube moment (windows overlapping half the shorter one), the same
    frame of a film, the same picture (url or dHash)"""
    plat = e.get("platform")
    if r["platform"] != plat:
        return False
    if plat == "youtube":
        if not e.get("id") or r["src_id"] != e.get("id"):
            return False
        a, b, x, y = _num(e.get("from")), _num(e.get("to")), _num(r["src_from"]), _num(r["src_to"])
        return min(b, y) - max(a, x) >= 0.5 * max(0.1, min(b - a, y - x))
    if plat == "youtube-frame":
        return bool(e.get("id")) and r["src_id"] == e.get("id") and abs(_num(r["src_from"]) - _num(e.get("from"))) < 1.0
    if e.get("url") and r["url"] == e.get("url"):
        return True
    if dh is not None and r["dhash"]:
        from studio import fetch as F
        return F.same_pic(dh, r["dhash"])
    return False


def _own_row(c, e, dh=None):
    """the row a sources.json entry's "lib" names, only when it is THIS library's row (the same lib_uid) of THIS item (_agrees) ->
    its id, else None - the entry is then matched like any kept shot (_same_item)"""
    try:
        rid = int(e.get("lib"))
    except (TypeError, ValueError):
        return None
    if not e.get("lib_uid") or str(e["lib_uid"]) != _uid(c):
        return None
    r = c.execute("SELECT * FROM items WHERE id=?", (rid,)).fetchone()
    return rid if r is not None and _agrees(r, e, dh) else None


def refuse_entry(e, slug, shot, why, root=None):
    """a library shot (sources.json "lib") the review refused - review redo's targets, _redo_check's refusal of a new library clip
    -> its row learns it (refuse), only when the entry is this library's row of that item (_own_row). -> refuse's answer or None"""
    if not (isinstance(e, dict) and e.get("lib")) or not os.path.isfile(_p("index.db")):
        return None
    dh = None
    if e.get("kind") == "image" and e.get("file"):
        from studio import fetch as F
        f = os.path.join(root or os.path.join(PROJ, slug), *str(e["file"]).split("/"))
        dh = F.pic_hash(f) if os.path.isfile(f) else None
    with contextlib.closing(_db()) as c:
        rid = _own_row(c, e, dh)
    return refuse(rid, slug, shot, why) if rid is not None else None


def add_use(item, slug, chan, niche, shot, at=None, how="kept"):
    """item used by shot `shot` of video `slug` (channel / niche keys) at `at` (s since epoch). One row per (item, video, shot): again =
    its `how` (and channel / niche) updated, never its time - a pick that the review then kept keeps its pick's time (the 30-day rule
    reads it) and becomes "kept_lib" (_put_item: a reuse never makes its row fresh again - _Round.age)"""
    at = time.time() if at is None else float(at)
    with _writer(), _conn() as c:
        c.execute("INSERT INTO uses (item, slug, chan, niche, shot, at, how) VALUES (?,?,?,?,?,?,?) ON CONFLICT(item, slug, shot) "
                  "DO UPDATE SET how=excluded.how, chan=excluded.chan, niche=excluded.niche", (int(item), slug, chan, niche, int(shot), at, how))
        c.execute("UPDATE items SET uses=(SELECT COUNT(*) FROM uses WHERE item=?), last_used=(SELECT MAX(at) FROM uses WHERE item=?) "
                  "WHERE id=?", (int(item), int(item), int(item)))


def refuse(item, slug, shot, why, chan=None, niche=None, near=False):
    """a library shot the review refused (review redo's targets, _redo_check's refusal of a new library clip, ingest's refused
    shots): its row learns it - refused_for gets {slug, shot, why, at} once per video + shot, a "refused" use is recorded - and at
    RETIRE_AT refusals the row is retired (never offered again: the round, the redo tier, fill). near = a Faster near miss (close,
    not exact): stored with "near" - `search` shows it - never counted toward retiring. -> "retired" / "refused" / "near" / None (no
    such row)"""
    if chan is None or niche is None:
        job = _job(slug)
        chan = channel_of(job) if chan is None else chan
        niche = niche_of(slug, job)[0] if niche is None else niche
    with _writer(), _conn() as c:
        r = c.execute("SELECT refused_for, retired FROM items WHERE id=?", (int(item),)).fetchone()
        if r is None:
            return None
        try:
            rf = json.loads(r["refused_for"] or "[]")
        except ValueError:
            rf = []
        old = next((x for x in rf if isinstance(x, dict) and x.get("slug") == slug and str(x.get("shot")) == str(shot)), None)
        if old is None:
            rf.append(dict({"slug": slug, "shot": int(shot), "why": str(why or "")[:200], "at": round(time.time())},
                           **({"near": True} if near else {})))
        elif not near and old.get("near"):            # (a near miss of that shot judged again as a real miss)
            old.pop("near", None)
            old["why"] = str(why or "")[:200]
        ret = 1 if (r["retired"] or sum(1 for x in rf if isinstance(x, dict) and not x.get("near")) >= RETIRE_AT) else 0
        c.execute("UPDATE items SET refused_for=?, retired=? WHERE id=?", (json.dumps(rf), ret, int(item)))
    if near:
        return "retired" if ret else "near"
    add_use(int(item), slug, chan, niche, int(shot), None, "refused")
    return "retired" if ret else "refused"


def replaced(e, slug, shot):
    """a library pick that a redo REPLACED with another clip before any review kept it (studio.fetch._redo_end: THE OPEN LIBRARY's
    stand-in that --retry-skipped searched again and found a clip for, a round / redo-tier pick a later redo replaced), or one the
    fetch let go because the internet went down right after it (studio.fetch._shot: NetDown - nothing of that shot is saved): its
    "picked" use (this library's row the entry names - "lib" + "lib_uid") becomes "replaced". The 30-day rule then reads it like a
    refused one - it holds the channel only while its clip is still on a screen of that video (_Round, _on_screen) - and trim no
    longer holds its file for the pick; never a refusal of the row (refused_for, RETIRE_AT), never a keep. A kept / refused use
    stays as it is -> True when a use was relabelled"""
    if not (isinstance(e, dict) and e.get("lib") and e.get("lib_uid")) or not os.path.isfile(_p("index.db")):
        return False
    try:
        item, shot = int(e["lib"]), int(shot)
    except (TypeError, ValueError):
        return False
    with _writer(), _conn() as c:
        if str(e["lib_uid"]) != _uid(c):
            return False                               # (another library's row: a project from another PC, Team mode)
        return c.execute("UPDATE uses SET how='replaced' WHERE item=? AND slug=? AND shot=? AND how='picked'",
                         (item, str(slug), shot)).rowcount > 0


# ---------------------------------------------------------------- niche / channel / finished videos / the lock
def _job(slug, root=None):
    j = _j(os.path.join(root or os.path.join(PROJ, slug), "job.json"), {}) or {}
    return j if isinstance(j, dict) else {}


def _norm(s):
    return " ".join(re.findall(r"[a-z0-9]+", str(s or "").lower()))


def _ap_channel(o):
    """an Autopilot video's channel (key "yt:<cid>", the channel's name) or None: the cid its run was made for (runs/<rid>.json). A
    run from before runs kept their channel (2026-10-25) belongs to the FIRST channel - the one whose files sit in the Autopilot
    folder itself (dir ""): autopilot._run_cid's own rule -, never to today's Autopilot channel (a channel set up later would take
    the old channel's videos and unlock with none of its own). A run file that is gone (the page's Remove card) = not known"""
    rid = o.get("autopilot")
    if not rid:
        return None
    d = os.environ.get("RONA_AUTOPILOT_DIR") or os.path.join(ROOT, "library", "autopilot")
    r = _j(os.path.join(d, "runs", os.path.basename(str(rid)) + ".json"), None)
    if not isinstance(r, dict):
        return None
    st = _j(os.path.join(d, "state.json"), {}) or {}
    st = st if isinstance(st, dict) else {}
    cid = r.get("cid")
    if not cid:
        first = None
        with contextlib.suppress(Exception):
            from studio import autopilot as AP
            first = next((c for c in AP.channels(st) + list(st.get("archived") or [])
                          if isinstance(c, dict) and not c.get("dir")), None)
        cid = (first or {}).get("cid") or (st.get("channel") or {}).get("cid")
    if not cid:
        return None
    name = next((c.get("name") for c in (st.get("channels") or []) + list(st.get("archived") or []) + [st.get("channel") or {}]
                 if isinstance(c, dict) and c.get("cid") == cid and c.get("name")), None)
    return f"yt:{cid}", name or str(cid)


def channel_of(job):
    """the channel a video is made for (the 30-day rule's 'per channel'): the Autopilot channel, else the request's channel name,
    else "" (the member's one unnamed channel)"""
    o = (job or {}).get("options") or {}
    ap = _ap_channel(o)
    if ap:
        return ap[0]
    ch = _norm(o.get("channel"))
    return f"channel:{ch}" if ch else ""


def _own_style(sid):
    """a style the member made for ONE niche - a Video Reaper style or a NICHE MATCH tune (user_styles/<id>/request.json, never a
    style pack nor a catalog style): app.reaper's "the member's own reaped style - it IS their niche" -> its request, or None"""
    sid = str(sid or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", sid):
        return None
    r = _j(os.path.join(ROOT, "user_styles", sid, "request.json"), None)
    return r if isinstance(r, dict) and not r.get("pack") else None


def niche_of(slug=None, job=None):
    """(key, label) of a video's niche - Rona's "10 videos in the SAME niche (count per niche/channel)": the niche the request
    names (options.niche - the page's choice, stage 4), else its channel (the Autopilot channel its run was made for, or the channel
    name the request gives), else the member's own style for one niche (a NICHE MATCH tune - options.niche_style -, a Video Reaper
    style). Else (NO_NICHE, ...): no niche is known - a catalog style is no niche (Documentary holds shark, aviation and history
    videos alike; a NICHE MATCH request keeps its catalog base_style) and an Autopilot video whose run is gone has no known channel:
    it counts toward no niche and unlocks nothing until stage 4's niche choice names it"""
    job = job if job is not None else _job(slug)
    o = job.get("options") or {}
    if _norm(o.get("niche")):
        return f"niche:{_norm(o.get('niche'))}", str(o.get("niche")).strip()[:NICHE_MAX]
    named = niches().get(str(slug or job.get("slug") or "")) if (slug or job.get("slug")) else None
    if _norm(named):                                   # (a past video the member named: `niche` / the page's list - stage 4)
        return f"niche:{_norm(named)}", str(named).strip()[:NICHE_MAX]
    ap = _ap_channel(o)
    if ap:
        return ap[0], ap[1]
    ch = str(o.get("channel") or "").strip()
    if _norm(ch):
        return f"channel:{_norm(ch)}", ch
    for sid in (o.get("niche_style"), o.get("style")):
        r = _own_style(sid)
        if r:
            return f"style:{str(sid).strip()}", str(r.get("niche") or r.get("name") or o.get("style_name") or sid).strip()
    return NO_NICHE, "no niche named"


def niches():
    """{slug: niche} the member named for past videos (library/smart/niches.json - `niche`, the page's list)"""
    d = _j(_p("niches.json"), {}) or {}
    return {str(k): str(v) for k, v in d.items() if isinstance(v, str) and v.strip()} if isinstance(d, dict) else {}


def set_niche(slugs, niche):
    """name the niche of finished videos (a past video the request named none for: a catalog style, no channel name) -> the slugs
    named. niche "" = the name taken back. A request's own options.niche still wins (niche_of reads it first)"""
    niche = " ".join(str(niche or "").split())[:NICHE_MAX]
    if niche and not _norm(niche):
        raise ValueError("a niche needs a letter or a digit")
    slugs = [s for s in dict.fromkeys(str(x) for x in slugs) if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", s)]
    with _writer():
        d = niches()
        for s in slugs:
            if niche:
                d[s] = niche
            else:
                d.pop(s, None)
        os.makedirs(LIB, exist_ok=True)
        tmp = _p(f"niches.json.{os.getpid()}.tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1, ensure_ascii=False)
        os.replace(tmp, _p("niches.json"))
    if os.path.isfile(_p("index.db")):                 # (an ingested video's rows / record follow its new niche)
        key = f"niche:{_norm(niche)}" if niche else None
        with _writer(), _conn() as c:
            for s in slugs:
                k = key or niche_of(s)[0]
                c.execute("UPDATE projects SET niche=?, label=? WHERE slug=?", (k, niche or niche_of(s)[1], s))
                c.execute("UPDATE uses SET niche=? WHERE slug=?", (k, s))
    return slugs


def unnamed():
    """the finished videos that name no niche (niche_of -> NO_NICHE), oldest first: [(slug, title)] - the page's list to name them"""
    out = []
    for s, job, fin in sorted(finished_videos(), key=lambda x: x[2]):
        if not niche_of(s, job)[0]:
            o = job.get("options") or {}
            out.append((s, str(job.get("title") or o.get("title") or s)))
    return out


def _finished(root, slug, job):
    """when a video was finished (s since epoch) or None: its joined final (out/<slug>.mp4 / _sd.mp4), else a request marked done"""
    for f in (f"{slug}_sd.mp4", f"{slug}.mp4"):
        p = os.path.join(root, "out", f)
        if os.path.isfile(p):
            return os.path.getmtime(p)
    fast = os.path.join(root, "out", "fast")             # (stage 4.9: a Fast export - Premiere / CapCut - finished it too: its record)
    if os.path.isdir(fast):
        import glob as _g
        for p in [os.path.join(fast, "capcut.json")] + sorted(_g.glob(os.path.join(_g.escape(fast), "*_premiere", "manifest.json"))):
            if os.path.isfile(p):
                return os.path.getmtime(p)
    if (job or {}).get("status") == "done":
        try:
            return os.path.getmtime(os.path.join(root, "job.json"))
        except OSError:
            return time.time()
    return None


def finished_videos():
    """[(slug, job, finished)] every finished b-roll video in projects/ (never a render part, a desk's request - shorts, podcast,
    head cast, stickman, 3D -, or a folder with no plan)"""
    out = []
    try:
        names = sorted(os.listdir(PROJ))
    except OSError:
        return out
    for d in names:
        root = os.path.join(PROJ, d)
        if re.search(r"_p\d+$", d) or not os.path.isdir(root):
            continue
        job = _job(d, root)
        if not job and not os.path.isfile(os.path.join(root, "plan.json")):
            continue
        if job.get("kind") in TOOL_KINDS:
            continue
        fin = _finished(root, d, job)
        if fin:
            out.append((d, job, fin))
    return out


def niche_count(niche, exclude=None):
    """finished videos of that niche: the ones in projects/ now + the ones whose clips the library holds (a removed project folder
    still counts when its video gave the library something; a removed one that gave nothing - a test's fixture too - does not).
    NO_NICHE counts nothing: videos of no known niche are never one niche together"""
    if not niche:
        return 0
    seen = {s for s, job, _ in finished_videos() if niche_of(s, job)[0] == niche}
    if os.path.isfile(_p("index.db")):
        with contextlib.closing(_db()) as c:
            seen |= {r["slug"] for r in c.execute(
                "SELECT p.slug FROM projects p WHERE p.niche=? AND p.finished IS NOT NULL AND EXISTS (SELECT 1 FROM uses u WHERE "
                "u.slug=p.slug AND u.how != 'refused')", (niche,))}
    seen.discard(exclude)
    return len(seen)


def lock_status(slug=None, niche=None, job=None):
    """the lock for a video (or a niche key): {niche, label, count, need, unlocked, reuse, open, line} - line = "X/10 videos in
    this niche" (the page's, stage 4) with the open library off; with it on (the default) the open line below. reuse = the
    round runs: unlocked and smart_reuse not turned off. open = THE OPEN LIBRARY's switch is on (open_lib): no niche lock -
    every video is unlocked from its first, one of no known niche too, and its line says so (the niche's count is only told,
    never an X/10)"""
    if niche is None:
        niche, label = niche_of(slug, job)
    else:
        label = niche.split(":", 1)[-1]
    k = need()
    if open_lib():                                     # (THE OPEN LIBRARY: no wait for any niche - Rona Studio decides shot by shot)
        n = niche_count(niche, exclude=slug) if niche else 0
        return {"niche": niche or NO_NICHE, "label": label, "count": n, "need": k, "unlocked": True, "open": True,
                "reuse": settings()["smart_reuse"] is not False,
                "line": "open from your first video" + (f" - {n} finished video(s) in this niche" if niche else "")}
    if not niche:                                      # (no niche known: never unlocked - its videos count toward none)
        return {"niche": NO_NICHE, "label": label, "count": 0, "need": k, "unlocked": False, "reuse": False, "open": False,
                "line": f"0/{k} videos in this niche - no niche named (the request's niche or channel name, its Autopilot channel "
                        f"or your own style for the niche counts them)"}
    n = niche_count(niche, exclude=slug)
    un = n >= k
    st = settings()
    return {"niche": niche, "label": label, "count": n, "need": k, "unlocked": un, "open": False,
            "reuse": bool(un and st["smart_reuse"] is not False), "line": f"{min(n, k)}/{k} videos in this niche"}


def reuse_ok(slug, job=None, plan=None, hard=False):
    """may this video reuse earlier clips (the round, the redo tier, fill)? -> (True, "") or (False, the line to print - "" = say
    nothing): the video's licence mode first (reuse_forbidden: a GTA 6 / commentary / no-reuse video never hears of the library),
    the kill switch (killed: RONA_NO_SMARTLIB=1), the release switch (unlocked), the niche lock (lock_status: X/10 in the same
    niche), smart_reuse. Every REUSE path asks this one function. Any voice-over language since "x F2" (2026-11-17): a non-English
    video's lines are read in English (_en_view).
    hard=True - THE HARD SHOT only (the module text; studio.fetch._hard_lib asks it for a shot it would otherwise end NOTHING FOUND,
    after its photo step): the niche lock - its count and a video of no known niche - does not hold for that one shot; every other
    rule above does, in the same order. Every other caller leaves it False: their shots stay behind the lock - unless THE OPEN
    LIBRARY's switch is on (open_lib): then no caller has a niche lock, and every other rule holds as for hard=True"""
    job = job if job is not None else _job(slug)
    plan = plan if plan is not None else (_j(os.path.join(PROJ, slug, "plan.json"), {}) or {})
    if reuse_forbidden(plan, job, slug):
        return False, ""
    if killed():
        return False, OFF
    if not unlocked():
        return False, COMING
    if hard or open_lib():                             # (the member's own "off" still holds - the HOME card's Reuse tick)
        if settings()["smart_reuse"] is False:
            return False, "reuse is off (python -m studio.smartlib set smart_reuse on) - every shot searches as before"
        return True, ""
    st = lock_status(slug, job=job)
    if not st["unlocked"]:
        return False, (f"locked - {st['line']}" + ("" if not st["niche"] else f" ({st['label']})")
                       + f"; reusing your earlier clips starts at {st['need']} videos in one niche - your library still grows "
                         f"with every finished video")
    if not st["reuse"]:
        return False, "reuse is off (python -m studio.smartlib set smart_reuse on) - every shot searches as before"
    return True, ""


# ---------------------------------------------------------------- what the review kept
def _lst(path):
    d = _j(path, [])
    return d if isinstance(d, list) else []


def _seen_now(root, e):
    """the clip a review row judged, compared by its entry fields (review._seen: platform, video / title / url, window)"""
    e = e or {}
    return [e.get("platform"), e.get("id") or e.get("title") or e.get("url"), e.get("from"), e.get("to")]


def _same(seen, e):
    if not isinstance(seen, list) or len(seen) < 4:
        return True                                    # (an old row without its clip: the clip it judged is the shot's)
    return list(seen[:4]) == _seen_now(None, e)


def _num(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def _when(stamp):
    """a sources.json "kept" stamp (the redo's local "%Y-%m-%d %H:%M:%S") -> s since epoch; None = unreadable"""
    try:
        return time.mktime(time.strptime(str(stamp).strip(), "%Y-%m-%d %H:%M:%S"))
    except (TypeError, ValueError, OverflowError):
        return None


def _unjudged(d):
    """the shots of the look review/split.json last dealt out in this review folder that no merged verdict covers -> {id}: a batch
    with no result file, a broken one or no row for them (merge's NOT DONE), or every shot of the look when it was never merged
    (misses.json missing or older than the split). Rows are read as merge reads them (review._rows / _row)"""
    sp = _j(os.path.join(d, "split.json"), {}) or {}
    at = _num(sp.get("at")) if isinstance(sp, dict) else 0.0
    if not at:
        return set()
    from studio import review as RV
    every, out = set(), set()
    for pr in sorted(f for f in (os.listdir(d) if os.path.isdir(d) else []) if re.fullmatch(r"b\d+\.prompt\.md", f)):
        b = pr[:-len(".prompt.md")]
        bj = _j(os.path.join(d, b + ".json"), None)
        want = {int(k) for k in bj if str(k).isdigit()} if isinstance(bj, dict) else set()
        every |= want
        try:
            got = {r["id"] for r in map(RV._row, RV._rows(os.path.join(d, b + ".result.json"))) if r}
        except (OSError, ValueError, TypeError, AttributeError):
            got = set()
        out |= want - got
    try:
        merged = os.path.getmtime(os.path.join(d, "misses.json")) >= at - 2.0
    except OSError:
        merged = False
    return out if merged else every


def kept_shots(slug=None, root=None, plan=None, reg=None, job=None):
    """(kept ids, {refused id: why}, reviewed: why or "") - the shots with footage the review KEPT. Reviewed = a review VERDICT
    exists: the team review's merged misses.json (review/, review/p<K>/) or the member's approval of the page's own review. The line
    check alone (lines.txt / lines.json) and a split never merged write no verdict: nothing is known kept. Refused: a row of the last
    look's misses.json (any severity, its clip or a newer one no look saw); a shot of the last look whose batch has no merged row
    (NOT DONE, never merged - _unjudged); a round-1 miss (misses_before_redo) whose clip a redo kept or replaced, unless the 2nd look
    (split.json's ids after redone.json) passed it; a clip no look saw after a redo - sources.json "kept" (the redo kept the refused
    clip: "still a miss") or "redo_at" newer than the shot's last look (split.json at for its ids, else full_at; the member's
    approval on the page); a Faster near miss (near.json - close, not exact). The assembly line's review/p<K>/ files too"""
    root = root or os.path.join(PROJ, slug)
    plan = plan if plan is not None else (_j(os.path.join(root, "plan.json"), {}) or {})
    reg = reg if reg is not None else (_j(os.path.join(root, "sources.json"), {}) or {})
    job = job if job is not None else _job(slug, root)
    rv = os.path.join(root, "review")
    dirs = [rv] + sorted(os.path.join(rv, d) for d in (os.listdir(rv) if os.path.isdir(rv) else []) if re.fullmatch(r"p\d+", d))
    o = job.get("options") or {}
    rst = (job.get("stages") or {}).get("review") or {}
    page_ok = not o.get("auto_approve") and o.get("runner") not in ("claude", "autopilot") and rst.get("status") == "done"
    team = any(os.path.isfile(os.path.join(d, "misses.json")) for d in dirs)
    if not (team or page_ok):
        return set(), {}, ""
    refused, seen_at = {}, {}
    page_at = (_num(rst.get("ended")) or time.time()) if page_ok else 0.0
    ids = [s.get("id") for s in plan.get("shots") or [] if isinstance(s, dict) and isinstance(s.get("id"), int)]
    for d in dirs:
        for m in _lst(os.path.join(d, "misses.json")):
            if isinstance(m, dict) and str(m.get("id", "")).isdigit() and m.get("ok") is not True:
                refused.setdefault(int(m["id"]), "the review's last look lists it as a miss")
        for i in sorted(_unjudged(d)):
            refused.setdefault(i, "no look judged it: its review batch was never merged (NOT DONE)")
    for d in dirs:
        sp, rd = _j(os.path.join(d, "split.json"), {}) or {}, _j(os.path.join(d, "redone.json"), {}) or {}
        sp, rd = (sp if isinstance(sp, dict) else {}), (rd if isinstance(rd, dict) else {})
        some = {int(i) for i in sp["ids"] if str(i).isdigit()} if isinstance(sp.get("ids"), list) else None
        at = _num(sp.get("at"))
        full = _num(sp.get("full_at")) or (at if some is None else 0.0)
        for i in ids:                                  # (when a look of this folder last saw each shot: a look at some shots at
            t = at if some is not None and i in some else full   # its "at", the round's full look at its "full_at")
            seen_at[i] = max(seen_at.get(i, 0.0), t)
        look2 = set()
        if some and rd.get("at") and at >= _num(rd["at"]):
            look2 = some
        for m in _lst(os.path.join(d, "misses_before_redo.json")):
            if not isinstance(m, dict) or not str(m.get("id", "")).isdigit() or m.get("ok") is True:
                continue
            i = int(m["id"])
            if i in refused or i in look2:
                continue                               # (the 2nd look judged it: misses.json says so when it still misses)
            refused[i] = ("a miss whose clip the redo kept" if _same(m.get("seen"), reg.get(str(i)))
                          else "redone after the review - no look saw its new clip")
        nr = _j(os.path.join(d, "near.json"), {}) or {}
        for i in (nr.get("ids") or []) if isinstance(nr, dict) else []:
            if str(i).isdigit():
                refused.setdefault(int(i), "close, not exact (a Faster near miss)")
    for i in ids:                                      # a clip no look saw after a redo (a redo named by hand, --hard, too)
        e = reg.get(str(i)) or {}
        last = max(seen_at.get(i, 0.0), page_at)
        if e.get("kept"):
            t = _when(e["kept"])
            if t is None or t > last:
                refused.setdefault(i, "a miss whose old clip the redo kept (sources.json 'kept') - no later look passed it")
        if _num(e.get("redo_at")) > last:
            refused.setdefault(i, "redone after its last look - no look saw its new clip")
    kept = set()
    for s in plan.get("shots") or []:
        e = reg.get(str(s.get("id"))) or {}
        if (s.get("kind") != "card" and isinstance(s.get("id"), int) and s["id"] not in refused and e.get("file")
                and e.get("kind") != "card"):
            kept.add(s["id"])
    return kept, refused, ("the team review" if team else "the member approved the page's review")


def reuse_forbidden(plan, job=None, slug=None):
    """why a video's footage may never be reused in another video (its licence mode), or None"""
    plan, o = plan or {}, (job or {}).get("options") or {}
    if plan.get("no_reuse") or o.get("no_reuse"):
        return "the request says no reuse"
    if plan.get("commentary") is True or o.get("commentary") is True:
        return "a commentary video: its footage is the work itself (fair use is judged for that video only)"
    try:
        from studio import commentary as CM
        if CM.for_plan(plan, None)[0]:
            return "a commentary video: its footage is the work itself (fair use is judged for that video only)"
    except Exception:                                  # noqa: BLE001
        pass
    if gta_video(plan, job, slug):
        return "a GTA 6 video: game footage (the official pack, other creators' gameplay)"
    return None


def gta_video(plan, job=None, slug=None, root=None):
    """a GTA 6 video - plan "gta6", a gta_* style, else GTA 6 Farm's own test on its lines (gta6._gta_project: a fifth of them name
    GTA 6 / Leonida / Vice City ...) - with or without the official pack on this PC (gta6.wants() is False without one). Its
    footage is never reused, and fetch's photo-before-a-card step never runs there (the official-moment tier needs its 'nothing
    found' entries)"""
    plan, o = plan or {}, (job or {}).get("options") or {}
    if plan.get("gta6") is True or str(o.get("style") or "").startswith("gta_"):
        return True
    if plan.get("gta6") is None and plan.get("shots"):  # (no decision in the plan: GTA 6 Farm's own test - a fifth of its lines)
        try:
            from studio import gta6 as G6
            wp = os.path.join(root, "words.json") if root else (os.path.join(PROJ, slug, "words.json") if slug else "")
            words = ((_j(wp, {}) or {}).get("words") or []) if wp else []
            S, rows = plan["shots"], []
            for k, s in enumerate(S):
                a = float(s.get("start", 0))
                b = float(S[k + 1].get("start", a + 8.0)) if k + 1 < len(S) else a + 8.0
                rows.append((k, s, a, b, " ".join(str(w.get("w", "")) for w in words
                                                  if isinstance(w.get("s"), (int, float)) and a - 0.05 <= w["s"] < b - 0.05)))
            return bool(G6._gta_project(plan, rows))
        except Exception:                              # noqa: BLE001
            return False
    return False


def lic_class(e):
    """a sources.json entry's licence as the library filters it: "cc" (Creative Commons / public domain / Commons' free licences),
    "standard" (a YouTube upload without CC), "unknown" (a web image of an all-licence request, a frame of a film)"""
    lic = str((e or {}).get("license") or "").lower()
    plat = (e or {}).get("platform")
    if re.search(r"creative commons|\bcc[- ]?(?:by|0|zero|pd)\b|^cc\b|public domain|\bpd\b|cc0|gfdl|free art", lic):
        return "cc"
    if plat in ("wikimedia", "openverse"):
        return "cc"
    if plat == "youtube":
        return "standard"
    return "unknown"


def _credit(e):
    return " | ".join(str(x) for x in (e.get("title") or "", e.get("channel") or e.get("author") or "", e.get("url") or "-"))


def _ingestable(e, shot):
    """why a kept shot's entry never goes into the library, or None"""
    if not isinstance(e, dict) or not e.get("file"):
        return "no footage"
    if (shot or {}).get("kind") in ("card", "screenshot") or e.get("kind") == "card":
        return "a card / website screenshot"
    plat = e.get("platform")
    if plat not in KINDS:
        return f"{plat or 'no platform'}: never stored (website screenshots, library stock, AI images, own gameplay)"
    if e.get("creator") is True or e.get("ai"):
        return "another creator's gameplay / an AI image"
    if e.get("gta6") or e.get("game") or "commentary" in str(e.get("license") or "").lower():
        return "game footage / a commentary excerpt (the GTA 6 pack: official trailers used as commentary)"
    if KINDS[plat] != (e.get("kind") or KINDS[plat]):
        return "kind"
    return None


# ---------------------------------------------------------------- stand-in points (the selftest replaces these)
def _probe(path):
    """(w, h, seconds, fps) of a clip; a picture: (w, h, None, None)"""
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size[0], im.size[1], None, None
    except Exception:                                  # noqa: BLE001 - no picture: a clip
        pass
    import subprocess
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:"
                              "format=duration", "-of", "json", path], capture_output=True, text=True, errors="replace",
                             timeout=60).stdout                # (D1 + D2 extras: a cp1252 byte of a non-English path never raises)
        d = json.loads(out or "{}")
        s = (d.get("streams") or [{}])[0]
        a, _, b = str(s.get("r_frame_rate") or "0/1").partition("/")
        fps = float(a) / float(b or 1) if float(b or 1) else None
        return s.get("width"), s.get("height"), float((d.get("format") or {}).get("duration") or 0) or None, fps
    except Exception:                                  # noqa: BLE001
        return None, None, None, None


def _embed(path, src=None):
    """the frame embeddings gate.score() judges a clip by (frames 0.3 / 0.7, each 768 numbers) -> [[...], [...]] or None (the picture
    check off). The project file's own disk-cache entry when the fetch / review scored it (gate.emb_key: no model call), else
    gate.clip_emb on that file (the library's copy holds the same frames; a temp name would only leave a cache entry nobody reads)"""
    if os.environ.get("RONA_NO_GATE"):
        return None
    from studio import gate as G
    t = None
    if src:
        with contextlib.suppress(Exception):
            t = G.emb_load(G.emb_key(src))
    if t is None:
        t = G.clip_emb(src if src and os.path.isfile(src) else path)
    if t is None:
        return None
    return [[float(x) for x in row] for row in t.tolist()]


def _stack(blobs):
    """the stored embeddings as few tensors as their frame counts: {frames: (tensor [n, frames, 768], [their places in blobs])} - a
    blob that holds no whole frame is in none (it scores 0.0)"""
    import torch
    groups = {}
    for k, b in enumerate(blobs):
        b = bytes(b or b"")
        if b and not len(b) % (EMB_DIM * 4):
            groups.setdefault(len(b) // (EMB_DIM * 4), []).append((k, b))
    out = {}
    for f, kb in groups.items():
        buf = bytearray(b"".join(b for _, b in kb))
        out[f] = (torch.frombuffer(buf, dtype=torch.float32).view(len(kb), f, EMB_DIM), [k for k, _ in kb])
    return out


def _score_rows(blobs, texts):
    """gate.score_emb for many stored embeddings at once: the same prompts ("a photo of ..."), the same text embeddings, logit
    scale / bias, sigmoid and best frame, 4 decimals (gate._emb_score's maths) - one text pass for the shot and ONE product for all
    its rows (stage 3.1: the row-by-row loop made 1.5 M small products for a 5,000-row library and 300 shots).
    None = no picture check here (RONA_NO_GATE, no model)"""
    texts = [t for t in (texts or []) if t and str(t).strip()]
    if os.environ.get("RONA_NO_GATE") or not texts:
        return None
    from studio import gate as G
    M = G._load()
    if not M:
        return None
    import torch
    prompts = ["a photo of " + t.strip().lower() for t in texts]
    for attempt in (0, 1):
        try:
            txt = G._text_emb(M, prompts)
            m = M["m"]
            scale, bias = float(m.logit_scale.detach().exp()), float(m.logit_bias.detach())
            out = [0.0] * len(blobs)
            with torch.no_grad():
                for f, (t, where) in _stack(blobs).items():
                    best = torch.sigmoid(t @ txt.T * scale + bias).amax(dim=(1, 2))     # [n, frames, wordings] -> [n]
                    for k, v in zip(where, best.tolist()):
                        out[k] = round(float(v), 4)
            return out
        except Exception as e:                         # noqa: BLE001
            if attempt == 0 and M.get("dev") == "cuda" and G._cuda_err(e):
                G._gpu_to_cpu(e)
                continue
            _say(f"[library] score failed: {str(e)[:100]}")   # (a lane's thread too: one whole line)
            return None


def _cut(path, secs):
    """the copy cut to its first `secs` seconds in place (a stream copy: the same frames, no re-encode) - the window the fetch's own
    cut test cleared; raises when ffmpeg cannot (the item is then not stored: never a tail nobody checked)"""
    import subprocess
    tmp = path + ".cut" + (os.path.splitext(path)[1] or ".mp4")
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-t", f"{float(secs):.3f}", "-map", "0:v:0", "-c", "copy",
                            "-an", tmp], capture_output=True, text=True, errors="replace", timeout=300)
        if r.returncode or not os.path.isfile(tmp) or not os.path.getsize(tmp):
            raise RuntimeError(f"ffmpeg could not cut the copy to {float(secs):.2f} s ({(r.stderr or '').strip()[-120:]})")
        os.replace(tmp, path)
    finally:
        with contextlib.suppress(OSError):
            os.remove(tmp)


def _spawn(args, log):
    """the ingest as its own detached process WITH studio.smartlib's marker (F3, bug mwfjey50: it loads torch for the embeddings -
    a step that ends with torch loaded can hang in a DLL's process-detach; __main__ ends it the hard way: detach.ending)"""
    from studio import detach
    detach.spawn(args, log, env=dict(detach.marked_env("studio.smartlib"), PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1"),
                 cwd=ROOT)                             # (2b.4: a cp1252 log + an Arabic / "Café" title never stops the ingest)


# ---------------------------------------------------------------- the line's words and entities (fetch's own readings)
def _cx(root, plan, slug=None, en=False):
    """a fetch context with fetch's own setup of the voice-over's names, places and species (fetch._names_setup) - the shots get
    their "end" as fetch._setup gives it. en = the library's own reading (the round, the redo tier's rows, fill, search, ingest):
    the video's language too (cx.lang, as fetch._setup reads it - fetch's non-English rules and _en_view follow it); False = as
    before it (review fill's PoolLock: a live rule of every member, unchanged)"""
    from studio import fetch as F, subjectpool as SP
    cx = F._Ctx()
    cx.root, cx.slug, cx.plan = root, slug, plan
    if en:
        try:
            from studio import vlang
            cx.lang = vlang.video_lang(root)
        except Exception:                              # noqa: BLE001 - unread: English, as a context built by hand
            cx.lang = None
    words = _j(os.path.join(root, "words.json"), {}) or {}
    shots = plan.get("shots") or []
    for a, b in zip(shots, shots[1:]):
        a["end"] = b.get("start", 0)
    if shots:
        shots[-1]["end"] = float(words.get("duration") or (shots[-1].get("start", 0) + 8.0)) + 0.5
    cx.vw = words.get("words") or []
    try:
        from studio import commentary as CM
        cx.com = bool(CM.for_plan(plan, None)[0])
    except Exception:                                  # noqa: BLE001
        cx.com = False
    cx.subj_word = SP.subject_word(plan.get("subject"))
    cx.any_lic = bool(plan.get("any_license") or cx.com)
    cx.named_all = bool(plan.get("topic") or plan.get("list"))
    cx.lic_choice = ""                                 # (2026-11-30) the member's own footage licence choice, as the fetch reads
    try:                                               #  it (studio/footage.py): "any" = every licence for every shot, "cc" =
        from studio import footage as FP               #  Creative Commons only whatever the plan says (never a commentary video)
        cx.lic_choice = FP.licence(slug, job=_j(os.path.join(root, "job.json"), {}) or {})
    except Exception:                                  # noqa: BLE001 - unreadable = the plan's own rule
        pass
    if not cx.com and cx.lic_choice == "any":
        cx.any_lic = True
    elif not cx.com and cx.lic_choice == "cc":
        cx.any_lic = False
    cx.ccq = lambda q: not (cx.com or cx.lic_choice == "any"
                            or (cx.any_lic and (cx.named_all or (cx.subj_word and cx.subj_word in str(q or "").lower()))))
    try:
        F._names_setup(cx)
    except Exception:                                  # noqa: BLE001 - no names: the rows' words and the score decide
        cx.vruns, cx.vsaid, cx.multi, cx.vplaces, cx.setting, cx.vpaired = [], set(), [], set(), set(), {}
        cx.sp_head, cx.vspecies, cx.vwords, cx.vsp_alias = "", {}, [], {}
    return cx


def _said(cx, shot):
    a, b = float(shot.get("start", 0)) - 0.3, float(shot.get("end", float(shot.get("start", 0)) + 8.0))
    return " ".join(str(w.get("w", "")) for w in cx.vw if isinstance(w.get("s"), (int, float)) and a <= w["s"] < b)


# ---------------------------------------------------------------- x F2 (2026-11-17): a non-English voice-over's lines in English
# The rows' readings are English (their uploads' titles, the lines they were kept for): a French line finds no species and names
# 'Floride' - a great-white row could fill its tiger-shark line, a Florida row was "another place" there. Read from the plan's
# English words: each shot's English caption must_show_en, else its first 2 searches (gate.wanted's words), and the English names
# of what is said over it (fetch._en_names). Fetch's own context is never changed: the redo tier shares it with the running fetch
def _en_text(shot, own=False):
    """a shot's English words: its caption must_show_en (own=True: never a split piece's parent's - fetch._line_species' rule),
    else its first 2 searches (" . " between them: a species phrase never runs from one search into the next)"""
    cap = "" if own and shot.get("ms_parent") else " ".join(str(shot.get("must_show_en") or "").split())
    return cap or " . ".join(" ".join(str(q).split()) for q in (shot.get("queries") or [])[:2] if q and str(q).strip())


def _en_head(texts, shots):
    """the animal the English words name the most: a SPECIES_HEADS word in a third of the shots or more (2 at least) - when the
    subject gives none (written in the voice-over's language: "Grand requin blanc"). Turning the species rule on only refuses"""
    from studio import subjectpool as SP
    n = {}
    for t in texts:
        for h in {SP._one(w) for w in re.findall(r"[a-z]+", str(t).lower())} & SP.SPECIES_HEADS:
            n[h] = n.get(h, 0) + 1
    best = max(n.items(), key=lambda x: (x[1], x[0]), default=("", 0))
    return best[0] if best[1] >= max(2, shots / 3) else ""


def _gaz_place(name):
    """an English name is a place the English gazetteer knows: a country / state, a town of TOWN_FILE, a sea / region, a name with
    a place word ("North Sea", "Lake Geneva")"""
    from studio import subjectpool as SP
    n = " ".join(str(name or "").lower().split())
    g = SP.gazetteer()
    return bool(n) and (n in g["names"] or n in (g.get("towns") or {}) or n in _REGIONS or bool(SP.PLACE_WORD.search(n)))


def _en_view(cx):
    """the video-wide English readings of a non-English voice-over (cx.lang - gate.foreign) -> {"head", "vspecies", "alias",
    "vsaid"}: the species readings fetch._names_setup makes from the voice-over, made from every shot's English words (_en_text)
    and the subject; vsaid = the names the voice-over says anywhere (cx.vsaid) + their English names and the exonyms its words
    hold (place_reason lets a place said anywhere through, as on an English video). None = an English video, a commentary one,
    a context built by hand: every reading as before"""
    from studio import gate as G, subjectpool as SP
    if getattr(cx, "com", False) or not G.foreign(getattr(cx, "lang", None)):
        return None
    plan = getattr(cx, "plan", None) or {}
    shots = [s for s in plan.get("shots") or [] if isinstance(s, dict)]
    texts = [t for t in (_en_text(s) for s in shots) if t]
    subj = plan.get("subject_full") or plan.get("subject") or ""
    head, vsp, alias = "", {}, {}
    with contextlib.suppress(Exception):
        head = SP.species_head(subj, texts) or _en_head(texts, len(shots))
    if head:
        with contextlib.suppress(Exception):
            vsp = SP.video_species(head, texts, subj)
            alias = SP.species_aliases(head, texts)
    said = {str(s).lower() for s in getattr(cx, "vsaid", ()) or ()}
    with contextlib.suppress(Exception):                # (the English names as the voice-over's own words read them - its
        #                                                 language's table, never a sentence's first word, never the tail of a
        #                                                 longer written name: the 11-17 review's "Long Island" was Iceland)
        vo = " ".join(str(w.get("w", "")) for w in getattr(cx, "vw", None) or getattr(cx, "vwords", None) or () if isinstance(w, dict))
        said |= {e.lower() for _raw, e in SP.english_places(vo, getattr(cx, "lang", None))}
    return {"head": head, "vspecies": vsp, "alias": alias, "vsaid": said}


def _en_line(cx, shot):
    """a non-English line in English -> (its English words - _en_text own: the species and the line's own text -, the English
    names of what is said over it - fetch._en_names over its name runs and the exonyms its words hold -, the words to count as
    SAID: what is said, with its accents off too ("Pelé" says 'pele', "Gaudí ... Família" 'gaudi' / 'familia': the searches are
    English), the line's own English caption must_show_en ("Poutine" is said where the caption writes Putin; an Arabic line's
    names only come this way - the 11-17 review: fetch._shot_names kept no name of them) and those English names)"""
    from studio import fetch as F, subjectpool as SP
    a, b = float(shot.get("start", 0)) - 0.3, float(shot.get("end", float(shot.get("start", 0)) + 8.0))
    runs = [r["name"] for r in getattr(cx, "vruns", None) or () if isinstance(r, dict) and a <= _num(r.get("s")) < b
            and str(r.get("name") or "").lower() not in SP.MONTHS_DAYS and not str(r.get("name") or "").isdigit()]
    names = []
    with contextlib.suppress(Exception):
        names = list(F._en_names(cx, shot, runs))
    said = set(F._spoken(cx, shot))
    said |= {SP._exo_key(w) for w in said}
    said |= set(F._pwords("" if shot.get("ms_parent") else str(shot.get("must_show_en") or "")))
    said |= {w for n in names for w in F._pwords(n)}
    return _en_text(shot, own=True), names, said - {""}


def _shot_meta(cx, shot, en=None):
    """what the library keeps about the line a clip was kept for. en = the video's English view (_en_view - a non-English
    voice-over): its names, places and species as the round reads such a line (_Line), in English - the rows meet English lines"""
    from studio import fetch as F
    names, places, species = [], [], []
    if en is not None:
        with contextlib.suppress(Exception):
            ln = _Line(cx, shot, en)
            names, species = ln.names, [list(r) for r in ln.lsp.values()]
            places = [[p, sorted(getattr(cx, "vpaired", {}).get(p.lower()) or ())] for p in ln.own_pl]
    else:
        with contextlib.suppress(Exception):
            names = F._shot_names(cx, shot)
        with contextlib.suppress(Exception):
            places = [[p, sorted(getattr(cx, "vpaired", {}).get(p.lower()) or ())] for p in F._line_places(cx, shot, setting=False)]
        with contextlib.suppress(Exception):
            species = [list(r) for r in F._line_species(cx, shot)[0].values()]
    head = (en or {}).get("head", "") if en is not None else getattr(cx, "sp_head", "") or ""
    return {"line": _said(cx, shot), "must_show": str(shot.get("must_show") or ""), "names": names, "places": places,
            "species": species, "head": head or "", "subject": str(cx.plan.get("subject") or ""),
            "archive": 1 if cx.plan.get("archive") else 0, "about": about_of(cx.plan, shot, _cx_stale(cx))}


# ---------------------------------------------------------------- ingest
def _same_item(c, e, dh):
    """the row that already holds this item: the same YouTube moment (windows overlapping half the shorter one), the same frame of a
    film, the same picture (url or dHash) - or None"""
    plat = e.get("platform")
    if plat == "youtube" and e.get("id"):
        a, b = float(e.get("from") or 0), float(e.get("to") or 0)
        for r in c.execute("SELECT id, src_from, src_to FROM items WHERE platform='youtube' AND src_id=? AND kind='video'", (e["id"],)):
            x, y = float(r["src_from"] or 0), float(r["src_to"] or 0)
            if min(b, y) - max(a, x) >= 0.5 * max(0.1, min(b - a, y - x)):
                return r["id"]
        return None
    if plat == "youtube-frame" and e.get("id"):
        r = c.execute("SELECT id FROM items WHERE platform='youtube-frame' AND src_id=? AND ABS(src_from - ?) < 1.0",
                      (e["id"], float(e.get("from") or 0))).fetchone()
        return r["id"] if r else None
    if e.get("url"):
        r = c.execute("SELECT id FROM items WHERE kind='image' AND url=?", (e["url"],)).fetchone()
        if r:
            return r["id"]
    if dh is not None:
        from studio import fetch as F
        for r in c.execute("SELECT id, dhash FROM items WHERE kind='image' AND dhash IS NOT NULL"):
            if F.same_pic(dh, r["dhash"]):
                return r["id"]
    return None


def _window(e):
    """a clip entry's window (to - from, s): the part of its file the fetch's own cut test cleared (fetch.clean_offset: the shot +
    1.5 s from the clip's start; a subject film's take, a rushes cut: the whole cut) - 0.0 = not known"""
    w = _num((e or {}).get("to")) - _num((e or {}).get("from"))
    return w if w > 0.5 else 0.0


def _prepare(e, src, kind, tmp, embed):
    """the library's copy of a kept shot: src copied to tmp (a COPY, never a link - a later ffmpeg -y on the project's file), cut to
    its window when the file runs past it (a clip the fetch did not trim holds fetch.EXTRA = 3 s more: room to step around a cut,
    never checked and never on screen - a longer shot would show it), probed and embedded (the project file's own cache entry only
    when the copy is that file unchanged) -> (bytes, w, h, dur, fps, embedding blob or None)"""
    shutil.copyfile(src, tmp)
    w, h, dur, fps = _probe(tmp)
    whole = True
    if kind == "video":
        win = _window(e)
        if win and dur and float(dur) > win + CUT_SLACK:
            _cut(tmp, win)
            w, h, dur, fps = _probe(tmp)
            whole = False
    emb = _embed(tmp, src if whole else None) if embed else None
    blob = array.array("f", [float(x) for row in emb for x in row]).tobytes() if emb else None
    return os.path.getsize(tmp), w, h, dur, fps, blob


def _gone(c, rid):
    """a row that lost its file (deleted by hand or by a disk cleaner, a cleanup's file-less row) and is not retired -> True"""
    r = c.execute("SELECT file, retired FROM items WHERE id=?", (int(rid),)).fetchone()
    return bool(r) and not r["retired"] and (not r["file"] or not os.path.isfile(_p(*str(r["file"]).split("/"))))


def _sweep_tmp():
    """the half-made copies a killed ingest left (clips/.in_<pid>_*, images/.in_<pid>_*): gone once their process is gone (or an
    hour old - a pid Windows gave to another program)"""
    now = time.time()
    for sub in ("clips", "images"):
        try:
            names = os.listdir(_p(sub))
        except OSError:
            continue
        for f in names:
            m = re.match(r"\.in_(\d+)_", f)
            if not m or int(m.group(1)) == os.getpid():
                continue
            p = _p(sub, f)
            try:
                old = now - os.path.getmtime(p) > 3600
            except OSError:
                continue
            if old or not _alive(m.group(1)):
                with contextlib.suppress(OSError):
                    os.remove(p)


def _verified(root):
    """the YouTube ids this project's search memory (searches.json) and subject films saw on a VERIFIED channel - kept with the row:
    gate.owner_mark (the line's own broadcaster's corner bug, footage round 3 batch 12) needs it when the round reuses the clip"""
    from studio import fetch as F
    out = set()
    sj = _j(os.path.join(root, "searches.json"), {}) or {}
    for s in (sj.get("searches") or []) if isinstance(sj, dict) else []:
        for h in (s.get("hits") if isinstance(s, dict) else None) or []:
            if isinstance(h, dict) and h.get("id") and h.get("channel_is_verified") is True:
                out.add(h["id"])
    fj = _j(os.path.join(root, "pool", F.FILMS_FILE), {}) or {}
    for f in (fj.get("films") or []) if isinstance(fj, dict) else []:
        if isinstance(f, dict) and f.get("id") and f.get("verified") is True:
            out.add(f["id"])
    return out


def _put_item(slug, sid, e, src, meta, chan, niche, fin, embed=True, verified=False, room=None):
    """one kept shot -> a new row (copy, probe, hash, embedding) or one more use of the row that holds it -> "added" / "known" /
    "restored": that row had lost its file - this shot's copy is its file again (its window, size, dHash and embedding with it;
    its credit and the line it was first kept for stay) / "full": no room for its copy (room(bytes) False: the disk cap, the free
    disk's floor). A library shot the review kept is its own row only when sources.json's "lib" is THIS library's row of THIS item
    (_own_row: lib_uid + _agrees) - else it is matched like any kept shot. The copy and the embedding are made outside the lock;
    the check-and-write under it (two ingests never add - nor restore - an item twice). Its use: "kept" - or "kept_lib" when the shot
    IS that library row's reuse (the smart-open review): a reuse the review kept never makes the row fresh again (_Round.age: only
    a clip a search found and a review kept does - THE OPEN LIBRARY's "adapt to what's new"); every other reader counts it as a use"""
    from studio import fetch as F, gate as G
    kind = KINDS[e["platform"]]
    dh = F.pic_hash(src) if kind == "image" else None
    mine = {}

    def which(c):
        own = _own_row(c, e, dh) if e.get("lib") else None
        mine["lib"] = own is not None                   # (this shot is that row's own reuse: "kept_lib")
        return own if own is not None else _same_item(c, e, dh)
    how = lambda: "kept_lib" if mine.get("lib") else "kept"   # noqa: E731
    with contextlib.closing(_db()) as c:
        ex = which(c)
        gone = ex is not None and _gone(c, ex)
    if ex is not None and not gone:
        add_use(ex, slug, chan, niche, sid, fin, how())
        return "known"
    if room is not None and not room(os.path.getsize(src)):
        return "full"
    sub = "clips" if kind == "video" else "images"
    os.makedirs(_p(sub), exist_ok=True)
    ext = os.path.splitext(src)[1].lower() or (".mp4" if kind == "video" else ".jpg")
    tmp = _p(sub, f".in_{os.getpid()}_{threading.get_ident()}_{sid}{ext}")
    try:
        size, w, h, dur, fps, blob = _prepare(e, src, kind, tmp, embed)
        ent = {k: e[k] for k in ENTRY_KEYS if k in e}
        if verified:
            ent["verified"] = True
        now = time.time()
        with _writer(), _conn() as c:
            ex = which(c)
            if ex is None:
                cur = c.execute(
                    "INSERT INTO items (kind, bytes, w, h, dur, fps, platform, src_id, url, src_from, src_to, total, title, channel, author, "
                    "license, lic, credit, entry, subject, head, line, must_show, names, places, species, archive, match, emb, emb_model, "
                    "emb_v, dhash, pics, niche, chan, project, shot, added, about) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,"
                    "?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (kind, size, w, h, dur, fps, e.get("platform"), e.get("id"), e.get("url"),
                     float(e.get("from") or 0), float(e.get("to") or 0), e.get("total"), e.get("title"), e.get("channel"), e.get("author"),
                     e.get("license"), lic_class(e), _credit(e), json.dumps(ent, ensure_ascii=False), meta["subject"], meta["head"],
                     meta["line"], meta["must_show"], json.dumps(meta["names"]), json.dumps(meta["places"]), json.dumps(meta["species"]),
                     meta["archive"], e.get("match"), blob, G.MODEL if blob else None, G._GATE_V if blob else None,
                     f"{dh:016x}" if dh is not None else None, json.dumps(e.get("pics") or []), niche, chan, slug, int(sid), now,
                     meta.get("about", "")))
                new = cur.lastrowid
                rel = f"{sub}/{new}{ext}"
                os.replace(tmp, _p(*rel.split("/")))
                c.execute("UPDATE items SET file=? WHERE id=?", (rel, new))
                c.commit()
                add_use(new, slug, chan, niche, sid, fin, "kept")
                return "added"
            if _gone(c, ex):                           # its file is gone: this copy is its file again (a later video kept it)
                r = c.execute("SELECT entry, pics FROM items WHERE id=?", (ex,)).fetchone()
                old = json.loads(r["entry"] or "{}")
                if kind == "video" or e.get("platform") == "youtube-frame":
                    old.update({k: e[k] for k in ("from", "to") if k in e})    # (its window: the copy's own, overlapping the row's)
                pics = e.get("pics") if e.get("pics") else json.loads(r["pics"] or "[]")
                old["pics"] = pics
                rel = f"{sub}/{ex}{ext}"
                os.replace(tmp, _p(*rel.split("/")))
                c.execute("UPDATE items SET file=?, bytes=?, w=?, h=?, dur=?, fps=?, src_from=?, src_to=?, total=COALESCE(?, total), "
                          "entry=?, pics=?, emb=?, emb_model=?, emb_v=?, dhash=COALESCE(?, dhash) WHERE id=?",
                          (rel, size, w, h, dur, fps, float(old.get("from") or 0), float(old.get("to") or 0), e.get("total"),
                           json.dumps(old, ensure_ascii=False), json.dumps(pics or []), blob, G.MODEL if blob else None,
                           G._GATE_V if blob else None, f"{dh:016x}" if dh is not None else None, ex))
                c.commit()
                add_use(ex, slug, chan, niche, sid, fin, how())
                return "restored"
        add_use(ex, slug, chan, niche, sid, fin, how())
        return "known"
    finally:
        with contextlib.suppress(OSError):
            os.remove(tmp)


def _record(slug, niche, label, chan, fin, **kw):
    with _writer(), _conn() as c:
        c.execute("INSERT INTO projects (slug, niche, label, chan, finished, ingested, kept, added, known, skipped) VALUES "
                  "(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(slug) DO UPDATE SET niche=excluded.niche, label=excluded.label, chan=excluded.chan, "
                  "finished=excluded.finished, ingested=excluded.ingested, kept=excluded.kept, added=excluded.added, "
                  "known=excluded.known, skipped=excluded.skipped",
                  (slug, niche, label, chan, fin, time.time(), kw.get("kept", 0), kw.get("added", 0), kw.get("known", 0), kw.get("skipped")))


def ingest(slug, embed=True, say=None, root=None):
    """a finished video's KEPT shots -> the library (see the module text) -> {slug, kept, added, known, skipped}"""
    say = say or _say
    root = root or os.path.join(PROJ, slug)
    out = {"slug": slug, "kept": 0, "added": 0, "known": 0, "restored": 0, "full": 0, "skipped": None}
    plan, reg, job = _j(os.path.join(root, "plan.json"), None), _j(os.path.join(root, "sources.json"), None), _job(slug, root)
    if not isinstance(plan, dict) or not isinstance(reg, dict):
        out["skipped"] = "no plan.json / sources.json"
        return out
    fin = _finished(root, slug, job)
    if not fin:
        out["skipped"] = "not finished (no joined video, not marked done)"
        return out
    niche, label = niche_of(slug, job)
    chan = channel_of(job)
    why = reuse_forbidden(plan, job, slug)
    kept, refused, reviewed = kept_shots(slug, root, plan, reg, job)
    if why or not reviewed:
        out["skipped"] = why or ("no review verdict on it (the team review's merged misses.json, or the member's approval of the "
                                 "page's review - the line check alone writes none): nothing is known kept")
        _record(slug, niche, label, chan, fin, skipped=out["skipped"])
        say(f"[library] {slug}: nothing stored - {out['skipped']}")
        return out
    _sweep_tmp()
    cx = _cx(root, plan, slug, en=True)
    en = _en_view(cx)                                  # (x F2: a non-English video's rows get English readings)
    by = {s.get("id"): s for s in plan.get("shots") or []}
    ver = _verified(root)
    cap, have = cap_bytes()
    left = {"have": have, "why": None}

    def room(n):                                       # (stage 4.1: the cap holds DURING the copy - a first backfill of dozens
        if left["have"] + n > cap:                     #  of videos stops adding at it; never under FREE_FLOOR_GB free: the
            left["why"] = left["why"] or f"your library is at its cap ({_size(cap)})"   # next render needs its temp frames)
            return False
        try:
            free = _disk_free(LIB)
        except OSError:
            free = 0
        if free - n < FREE_FLOOR_GB * 1e9:
            left["why"] = left["why"] or f"under {FREE_FLOOR_GB} GB free on the disk"
            return False
        left["have"] += n
        return True
    for sid in sorted(kept):
        e, shot = reg.get(str(sid)) or {}, by.get(sid) or {}
        if _ingestable(e, shot):
            continue
        src = os.path.join(root, *str(e["file"]).split("/"))
        if not os.path.isfile(src):
            continue                                   # (free_space took media/: the shot is lost to the library)
        out["kept"] += 1
        try:
            how = _put_item(slug, sid, e, src, _shot_meta(cx, shot, en), chan, niche, fin, embed,
                            verified=e.get("platform") == "youtube" and e.get("id") in ver, room=room)
            out[how] += 1
        except Busy:
            raise
        except Exception as ex:                        # noqa: BLE001 - one bad file never stops the others
            say(f"[library] {slug} shot {sid}: not stored ({type(ex).__name__}: {str(ex)[:100]})")
    # a library shot the review refused: its row learns it - only when a look SAW this library clip (2b.2: misses.json's "seen" =
    # the current entry; a row without "seen" judged the shot's clip), a Faster near miss as "near" (never retires); "not judged"
    # reasons (NOT DONE, redone after the look) store nothing - fill / the redo tier put library rows on shots whose look judged
    # the OLD clip
    looks = _looks(root)
    for sid, w in refused.items():
        e = reg.get(str(sid)) or {}
        if not e.get("lib"):
            continue
        try:
            f = os.path.join(root, *str(e.get("file") or "-").split("/"))
            dh = None
            if e.get("kind") == "image" and os.path.isfile(f):
                from studio import fetch as F
                dh = F.pic_hash(f)
            with contextlib.closing(_db()) as c:
                rid = _own_row(c, e, dh)
            if rid is None:
                continue
            if str(w).startswith("close, not exact"):
                refuse(rid, slug, sid, w, chan, niche, near=True)
            elif any(_same(m.get("seen"), e) for m in looks.get(int(sid), [])):
                refuse(rid, slug, sid, w, chan, niche)
        except Busy:
            raise
        except Exception as ex:                        # noqa: BLE001
            say(f"[library] {slug} shot {sid}: its refusal not recorded ({type(ex).__name__}: {str(ex)[:80]})")
    _record(slug, niche, label, chan, fin, kept=out["kept"], added=out["added"], known=out["known"] + out["restored"])
    say(f"[library] {slug}: {out['added']} new item(s), {out['known'] + out['restored']} already in the library"
        + (f" ({out['restored']} of them had lost their file: this video's copy is their file again)" if out["restored"] else "")
        + f" ({out['kept']} kept shot(s) with their file; {len(refused)} refused by the review)"
        + (f" - {out['full']} not copied: {left['why']}" if out["full"] else ""))
    return out


def _looks(root):
    """{shot id: [the review rows that judged it]} - misses.json and misses_before_redo.json of review/ and each review/p<K>/"""
    rv = os.path.join(root, "review")
    dirs = [rv] + sorted(os.path.join(rv, d) for d in (os.listdir(rv) if os.path.isdir(rv) else []) if re.fullmatch(r"p\d+", d))
    out = {}
    for d in dirs:
        for name in ("misses.json", "misses_before_redo.json"):
            for m in _lst(os.path.join(d, name)):
                if isinstance(m, dict) and str(m.get("id", "")).isdigit() and m.get("ok") is not True:
                    out.setdefault(int(m["id"]), []).append(m)
    return out


def show_line(slug, job=None):
    """app.status show's SMART FINDER line: the niche lock's X/10 + this video's library shots (sources.json "lib"; THE HARD SHOT's
    named apart - "lib_hard": a shot nothing else showed, before the niche's 10 videos too) - "" for a video whose licence mode
    forbids reuse (commentary, GTA 6, no_reuse)"""
    job = job if job is not None else _job(slug)
    plan = _j(os.path.join(PROJ, slug, "plan.json"), {}) or {}
    if reuse_forbidden(plan, job, slug):
        return ""
    ls = lock_status(slug, job=job)
    reg = _j(os.path.join(PROJ, slug, "sources.json"), {}) or {}
    mine = sorted(int(k) for k, v in reg.items() if str(k).isdigit() and isinstance(v, dict) and v.get("lib") and v.get("file"))
    hard = [k for k in mine if (reg.get(str(k)) or {}).get("lib_hard")]
    head = "SMART FINDER (your own clip library, this PC): " + (
        OFF.split(" - ")[0] if killed() else
        f"{COMING.split(' - ')[0]}" if not unlocked() else
        ("the open library (no niche lock: a row fills a shot before its search only at a strong, fresh match - every other shot "
         + ("goes on to the community library and a fresh search" if _community_on() else "is searched fresh")
         + ", your library its fallback after the search)" if ls.get("open") else
         "unlocked" if ls["unlocked"] else f"reusing earlier clips starts at {ls['need']} videos in one niche"))
    after = ("after the search - nothing it found showed their lines" if ls.get("open") else
             "hard shots - nothing else showed their lines")
    return (head + f" - {ls['line']}" + (f" ('{ls['label']}')" if ls["niche"] else "")
            + (f" - {len(mine)} shot(s) of this video came from your library: {','.join(map(str, mine))}"
               + (f" ({len(hard)} of them {after}: {','.join(map(str, hard))})" if hard else "")
               + " (sources.json \"lib\": review them like any other shot)" if mine else ""))


def recorded(slug):
    """has the library recorded this finished video (ingested, even with nothing to keep)?"""
    if not os.path.isfile(_p("index.db")):
        return False
    with contextlib.closing(_db()) as c:
        return c.execute("SELECT 1 FROM projects WHERE slug=?", (slug,)).fetchone() is not None


def backfill(again=False, say=None):
    """every finished video the library has not recorded yet (again: all of them) -> [ingest results]"""
    say = say or _say
    with contextlib.closing(_db()) as c:
        known = set() if again else {r["slug"] for r in c.execute("SELECT slug FROM projects")}
    res = []
    for slug, job, fin in sorted(finished_videos(), key=lambda x: x[2]):
        if slug in known:
            continue
        res.append(ingest(slug, say=say))
    with _writer(), _conn() as c:
        c.execute("INSERT OR REPLACE INTO meta (k, v) VALUES ('backfill_at', ?)", (str(round(time.time())),))
    if res:
        say(f"[library] backfill: {len(res)} finished video(s), {sum(r['added'] for r in res)} new item(s)")
    return res


def forget(item_id):
    with _writer(), _conn() as c:
        r = c.execute("SELECT file FROM items WHERE id=?", (int(item_id),)).fetchone()
        if r is None:
            return False
        c.execute("DELETE FROM uses WHERE item=?", (int(item_id),))
        c.execute("DELETE FROM items WHERE id=?", (int(item_id),))
    if r["file"]:
        with contextlib.suppress(OSError):
            os.remove(_p(*r["file"].split("/")))
    return True


def after_join(slug, proj=None):
    """the join hook (app/jobs.py s_join after CREDITS.md; studio/render_parts.py join_and_qc - the console render, the assembly
    line, the cloud join): `python -m studio.smartlib ingest <slug> --join` as its own process, its output in
    projects/<slug>/smartlib.log - the join never waits for it and never fails by it. Only a project of THIS studio's projects/
    folder (never a test's temp project) with a review verdict (kept_shots: nothing else has a shot the review kept - the line check
    alone, a test's fixture in projects/ start none); RONA_NO_SMARTLIB=1 = off; the library not growing (growing(): GROW / UNLOCKED
    - both True since the unlock, 2026-11-17 -, in a future lock a tester's RONA_SMARTLIB_GROW=1) = off. The process is _join: one
    background step at a time, the backfill's lines in the library's own log. -> True when it was started"""
    try:
        if killed() or not growing():
            return False
        proj = os.path.abspath(proj or os.path.join(PROJ, slug))
        if (os.path.normcase(os.path.dirname(proj)) != os.path.normcase(os.path.abspath(PROJ))
                or not os.path.isfile(os.path.join(proj, "sources.json")) or not kept_shots(slug, proj)[2]):
            return False
        _spawn([sys.executable, "-m", "studio.smartlib", "ingest", slug, "--join"], os.path.join(proj, "smartlib.log"))
        return True
    except Exception:                                  # noqa: BLE001 - never what fails a join
        return False


# ---------------------------------------------------------------- the library round (stage 2)
def _rows(c):
    out = []
    for r in c.execute("SELECT * FROM items WHERE retired=0 AND file IS NOT NULL"):
        r = dict(r)
        if not os.path.isfile(_p(*str(r["file"]).split("/"))):
            continue                                   # (its file is gone: the next video that keeps the item brings it back)
        for k in ("names", "places", "species", "pics", "refused_for"):
            try:
                r[k] = json.loads(r.get(k) or "[]")
            except ValueError:
                r[k] = []
        out.append(r)
    for r in out:                                      # (a row stored before the entry lock's column: its source plan's entry /
        if r.get("about") is None:                     #  subject, read here in memory - never a write inside a fetch: the
            r["about"] = _about_lazy(r)                #  background step's about_pass stores it)
    return out


def _stale_emb(r):
    from studio import gate as G
    return not r.get("emb") or r.get("emb_model") != G.MODEL or r.get("emb_v") != G._GATE_V


def _current(rows):
    """(the rows with a current embedding, how many wait for one) - the reuse paths (round, redo tier, fill) never embed: after a
    model / _GATE_V change or free_space's embed=False rows that would be thousands of frames inside the fetch's locks and Team
    mode's YouTube turn (2b.5). The join's background ingest (embed_pass) and `embed` by hand embed them"""
    ok = [r for r in rows if not _stale_emb(r)]
    return ok, len(rows) - len(ok)


def embed_pass(say=None):
    """the rows with no / an old embedding, embedded from the library's own copy - the background `ingest --join`'s last step (low
    priority, after its own items) and `python -m studio.smartlib embed` - never inside a fetch -> how many got one"""
    say = say or _say
    if not os.path.isfile(_p("index.db")) or os.environ.get("RONA_NO_GATE"):
        return 0
    with contextlib.closing(_db()) as c:
        stale = [r for r in _rows(c) if _stale_emb(r)]
    if not stale:
        return 0
    got = len(_refresh_emb(stale))
    say(f"[library] {got} of {len(stale)} row(s) got their picture check now")
    return got


def _refresh_emb(rows):
    """rows with no embedding (ingested while the picture check was off) or one of another model / frame maths: embedded again
    from their file (left out of the round when that fails)"""
    from studio import gate as G
    keep = []
    for r in rows:
        if not _stale_emb(r):
            keep.append(r)
            continue
        emb = _embed(_p(*str(r["file"]).split("/")))
        if not emb:
            continue
        r["emb"] = array.array("f", [float(x) for row in emb for x in row]).tobytes()
        r["emb_model"], r["emb_v"] = G.MODEL, G._GATE_V
        with contextlib.suppress(Exception), _writer(), _conn() as c:
            c.execute("UPDATE items SET emb=?, emb_model=?, emb_v=? WHERE id=?", (r["emb"], G.MODEL, G._GATE_V, r["id"]))
        keep.append(r)
    return keep


def _words(text):
    from studio import fetch as F
    return set(F._pwords(text))


def _has_word(ws, w):
    return w in ws or w + "s" in ws or (w.endswith("s") and w[:-1] in ws)


# ---------------------------------------------------------------- what a row SHOWS: the entry lock (stage 6, 2026-11-16)
# The boat test (rona-admin status/2026-11-16-smart-finder-stage6.md): a top list's lines say "she" / "the boat" and name nothing,
# so 8 of run B's 10 library shots showed ANOTHER entry's boat (the Arksen 85 on Hanse Explorer lines, Turmoil, Latitude, Alioth)
# at picture scores of 0.99 - explorer yachts look alike - and the review passed 5 of them. A shot's list entry is its subject.
def shot_entry(plan, shot):
    """the list entry a shot of a top list belongs to (plan_gemini.apply_list: the shot's "entry") - "" for a plan with no list and
    for a shot of no entry: the intro before the first entry, an entry that names nothing (apply_list leaves those without one -
    never the entry before it). A piece review fill cut off a long shot (its 2nd cut: the same must_show and searches - fill gives
    it its entry since 2026-11-16) is its parent's: the shots right before it with the same words"""
    plan, shot = plan or {}, shot or {}
    if not plan.get("list"):
        return ""
    e = " ".join(str(shot.get("entry") or "").split())
    if e or not (shot.get("must_show") or shot.get("queries")):
        return e
    S = sorted((s for s in plan.get("shots") or [] if isinstance(s, dict)), key=lambda s: _num(s.get("start")))
    k = next((i for i, s in enumerate(S) if s is shot or (s.get("id") == shot.get("id") and shot.get("id") is not None)), None)
    if k is None:
        return ""
    for s in reversed(S[:k]):
        if s.get("must_show") != shot.get("must_show") or list(s.get("queries") or []) != list(shot.get("queries") or []):
            return ""
        e = " ".join(str(s.get("entry") or "").split())
        if e:
            return e
    return ""


def stale_shots(plan, words):
    """the shots of a top list whose entry its plan may have WRONG (stage 6, round 2): the boat test's run B was planned before list
    mode read a bare countdown heading ("7. Polar Bound" with no "Number" - studio.listheads), so its list had no Polar Bound and
    lines 28-40 were labelled Northabout. Every shot from a bare heading its list does not have up to the list's next entry ->
    {shot id} (set(): no list, no such heading, no words). Those shots count as shots of NO entry - the review's batch prompt gives
    them no ENTRY line, the entry lock no named row their line does not name - until the video is planned again"""
    if not (plan or {}).get("list") or not words:
        return set()
    from studio import listheads as LH
    toks = [str(w.get("w", "")) if isinstance(w, dict) else "" for w in words]
    lt = [_num(e.get("t")) for e in plan["list"] if isinstance(e, dict)]
    miss = [_num(words[i].get("s")) for i, _n, a in LH.heads(toks) if a == i + 1
            and not any(abs(_num(words[i].get("s")) - t) < 1.5 for t in lt)]
    if not miss:
        return set()
    marks = sorted([(t, False) for t in lt] + [(t, True) for t in miss])
    out = set()
    for s in plan.get("shots") or []:
        if isinstance(s, dict):
            last = [m for t, m in marks if t <= _num(s.get("start")) + 0.5]   # (plan_gemini.apply_list's own rule)
            if last and last[-1]:
                out.add(s.get("id"))
    return out


def _cx_stale(cx):
    """stale_shots of a fetch / round context, read once (its plan and the voice-over's words)"""
    got = getattr(cx, "_stale_ids", None)
    if got is None:
        try:
            got = stale_shots(getattr(cx, "plan", None) or {}, getattr(cx, "vw", None) or [])
        except Exception:                              # noqa: BLE001 - never what stops a fetch: the plan's entries as they are
            got = set()
        with contextlib.suppress(Exception):
            cx._stale_ids = got
    return got


def _subj(plan):
    s = " ".join(str((plan or {}).get("subject") or "").split())
    return "" if s.lower() in ("the topic", "topic") else s


def _named(s):
    """a name of one real thing: plan_gemini.named_subject's own rule - a capitalised word or a model number ("Hanse Explorer",
    "Nordhavn 41"; never "explorer yachts", "sleep habits", "the topic"). (Here, not imported: plan_gemini loads Gemini's
    package, and the fetch never imports it)"""
    s = " ".join(str(s or "").split())
    return bool(s) and s.lower() not in ("the topic", "topic") and any(w[:1].isupper() or any(c.isdigit() for c in w)
                                                                      for w in s.split())


def _named_subj(plan):
    """the plan is about ONE named subject (not a topic explainer, not a list) -> its subject, or "" (_named)"""
    plan = plan or {}
    s = _subj(plan)
    return s if s and not (plan.get("topic") or plan.get("list")) and _named(s) else ""


def about_of(plan, shot, stale=()):
    """what a clip kept for this shot is about - the row's "about" (stored at ingest): the shot's list entry in a top list
    (shot_entry; "" for a shot of a stale_shots span - the plan may have it wrong), the video's one NAMED subject in a video about
    one subject ("Hanse Explorer"; never a category such as "explorer yachts" - the 11-16 verifier: such a row was refused on
    every entry line), "" in a topic explainer, a video with no subject or a list line of no entry"""
    plan = plan or {}
    if plan.get("list"):
        return "" if (shot or {}).get("id") in (stale or ()) else shot_entry(plan, shot)
    return _named_subj(plan)


_PLANS, _PLK = {}, threading.Lock()                    # the lazy "about": a project's plan.json read once a process (path -> (mtime, plan))


def _plan_of(slug):
    p = os.path.join(PROJ, str(slug), "plan.json")
    try:
        m = os.path.getmtime(p)
    except OSError:
        return None
    with _PLK:
        got = _PLANS.get(p)
    if got and got[0] == m:
        return got[1]
    pl = _j(p, None)
    pl = pl if isinstance(pl, dict) else None
    with _PLK:
        _PLANS[p] = (m, pl)
    return pl


def _stale_of(slug, plan):
    """stale_shots of a source project (its words.json read once a process, as _plan_of reads its plan)"""
    p = os.path.join(PROJ, str(slug), "words.json")
    try:
        m = os.path.getmtime(p)
    except OSError:
        return set()
    key = ("stale", p)
    with _PLK:
        got = _PLANS.get(key)
    if got and got[0] == m and got[2] is plan:
        return got[1]
    w = _j(p, {}) or {}
    st = stale_shots(plan, w.get("words") if isinstance(w, dict) else w)
    with _PLK:
        _PLANS[key] = (m, st, plan)
    return st


def _about_lazy(r):
    """the "about" of a row stored before the column (NULL): its source project's plan.json (projects/<project>: the shot it was
    kept for), while that project is there and the shot still has the line the row was kept for (its must_show) -> about_of; None
    = not known (the project is gone or planned again): the row's stored subject stands in for it (_things)"""
    slug = str(r.get("project") or "")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", slug):
        return None
    plan = _plan_of(slug)
    if not plan:
        return None
    shot = next((s for s in plan.get("shots") or [] if isinstance(s, dict) and str(s.get("id")) == str(r.get("shot"))), None)
    if shot is None or str(r.get("must_show") or "") != str(shot.get("must_show") or ""):
        return None
    return about_of(plan, shot, _stale_of(slug, plan) if plan.get("list") else ())


def about_pass(say=None):
    """the rows stored before the "about" column, filled from their source project's plan.json (_about_lazy) - the lazy upgrade of
    the ONE background step (`ingest --join`, after its backfill) and of `ingest` / `backfill` by hand, never inside a fetch (the
    round, the redo tier and fill read it the same way in memory: _rows). A row whose project is gone stays NULL -> how many got it"""
    if not os.path.isfile(_p("index.db")):
        return 0
    with contextlib.closing(_db()) as c:
        todo = [dict(r) for r in c.execute("SELECT id, project, shot, must_show FROM items WHERE about IS NULL")]
    got = [(a, r["id"]) for r in todo for a in [_about_lazy(r)] if a is not None]
    if got:
        with _writer(), _conn() as c:
            c.executemany("UPDATE items SET about=? WHERE id=? AND about IS NULL", got)
        (say or _say)(f"[library] {len(got)} row(s) now know the entry / subject of the line they were kept for (the entry lock)")
    return len(got)


_MODEL_SKIP = set("""top number no nr ep episode episodes part parts pt vol volume season series day days week weeks month months
year years chapter level stage phase round gen generation version edition mark mk type model class grade size page room under over
than about around only just after before since from with for and the of in on at by to into vs versus least more most million
billion thousand hundred dozen""".split())
_MODEL_UNITS = set("""feet foot ft meter meters metre metres km kilometer kilometers kilometre kilometres mile miles nm nautical knot
knots kn kt kts mph kmh kph ton tons tonne tonnes kg kilos pound pounds lb lbs hp kw kilowatt kilowatts horsepower guest guests crew
people passengers cabins berths days hours minutes seconds years months weeks percent degrees""".split())
_MODEL_GEAR = {"mavic", "dji", "gopro", "hero", "osmo", "avata", "insta360", "iphone", "pixel", "galaxy"}   # (the camera, not the thing)
_MODEL_TOK = re.compile(r"[^\W_]+(?:-[^\W_]+)*")


_CODE_MODEL = re.compile(r"[A-Z]{1,3}\d{2,4}[A-Z]?")      # "SX88", "Y85", "A320" (as written: capitals - "ep212" is no model)
_CODE_SKIP = {"EP", "PT", "CH", "NO", "NR", "VOL", "S", "E", "H", "X", "MP", "HD", "UHD", "PC", "FPS", "ISO"}


def _models(text):
    """the model names a title / must_show writes: a word right before its number ("Arksen 85", "ARKSEN 85!", "Nordhavn 52#82",
    "Krogen 55'", "SeaXplorer 105"), one token of letters - digits ("F-35") or of capitals + digits after its name ("Sanlorenzo
    SX88", "Princess Y85" - the 11-16 verifier), a length in capital M right after its name ("Benetti Oasis 40M") -> [(normalised,
    as written)]. Never a size / a year / 4K / 1080p / 60fps (_NOT_MODEL - "68m former tugboat" stays a size), a count before its
    unit ("550 miles", "45 meter"), a price ("9.5 million"), an episode / part / top-10 number, a camera or drone ("Mavic 3"), a
    number of 4+ digits (a file's "geograph.org.uk - 4658")"""
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", str(text or ""))
    toks = [(m.group(0), m.start(), m.end()) for m in _MODEL_TOK.finditer(s)]
    out = []

    def named(k):                                      # (a capitalised word of 3+ letters right before token k: its make)
        if k < 1:
            return ""
        p, _pa, pb = toks[k - 1]
        return p if (re.fullmatch(r"[^\W\d_]{3,}", p) and p[:1].isupper() and p.lower() not in _MODEL_SKIP
                     and p.lower() not in _MODEL_GEAR and re.fullmatch(r" {1,2}", s[pb:toks[k][1]])) else ""
    for i, (w, _a, b) in enumerate(toks):
        wl = w.lower()
        if re.fullmatch(r"[a-z]{1,3}-\d{1,3}[a-z]?", wl):
            out.append((wl, w))
            continue
        if _CODE_MODEL.fullmatch(w) and re.match(r"[A-Z]+", w).group(0) not in _CODE_SKIP and not _NOT_MODEL.match(wl):
            mk = named(i)
            out.append((f"{mk.lower()} {wl}".strip(), f"{mk} {w}".strip()))
            continue
        if re.fullmatch(r"\d{2,3}M", w) and named(i):
            out.append((f"{named(i).lower()} {wl}", f"{named(i)} {w}"))
            continue
        if i + 1 >= len(toks):
            break
        n, na, nb = toks[i + 1]
        nl = n.lower()
        if (not re.fullmatch(r"[^\W\d_]{3,}", w) or wl in _MODEL_SKIP or wl in _MODEL_GEAR or not re.fullmatch(r"\d{1,3}[a-z]{0,2}", nl)
                or _NOT_MODEL.match(nl) or not re.fullmatch(r" {1,2}|\s?[#:]\s?|-", s[b:na])):
            continue
        nxt = toks[i + 2][0].lower() if i + 2 < len(toks) else ""
        if nxt in _MODEL_UNITS or (s[nb:nb + 1] in (".", ",") and nxt.isdigit()):
            continue
        out.append((f"{wl} {nl}", f"{w} {n}"))
    return out


def _same_thing(a, b):
    """two names of one thing: every word of one in the other ("Nordhavn 52" / "Dirona Nordhavn 52", "Arksen" / "Arksen 85")"""
    from studio import subjectpool as SP
    return bool(_norm(a)) and bool(_norm(b)) and (SP.has_name(a, b) or SP.has_name(b, a))


# WHAT A CLIP SHOWS (stage 6, round 2 - the 11-16 verifier: rows that named another boat only by a proper name or a code model -
# "LATITUDE | Exploring the Arctic", "Alioth - The Northwest Passage", "Latitude Yachts", names ["alioth"], "Sanlorenzo SX88" -
# passed when their entry was unknown, and every row of a list video was locked to the entry of the line it was kept for, the
# Svalbard drone and the Lofoten sailing film too). The evidence in its order: (1) its TITLE - the upload's own words about it;
# (2) the line it was kept for - its must_show and names (what that line wanted; the review kept the clip for it); (3) the entry /
# subject of that line, unless its title shows only scenery or a place. A thing of a kind = a boat / vehicle / building (_KIND)
_KIND = re.compile(r"\b(?:super-?|mega-?|giga-?)?(?:yachts?|boats?|ships?|vessels?|trawlers?|tugs?|tugboats?|icebreakers?|catamarans?|"
                   r"trimarans?|sailboats?|cutters?|schooners?|ketch(?:es)?|sloops?|cruisers?|cruise|liners?|ferry|ferries|"
                   r"submarines?|dinghy|dinghies|hulls?|decks?|helidecks?|bridge|cabins?|saloons?|salons?|galley|interiors?|"
                   r"walk-?throughs?|onboard|aboard|cars?|supercars?|hypercars?|trucks?|buses|tanks?|trains?|locomotives?|"
                   r"motorcycles?|motorbikes?|planes?|jets?|aircraft|airliners?|airplanes?|helicopters?|rockets?|spacecraft|"
                   r"mansions?|villas?|penthouses?|castles?|palaces?|skyscrapers?)\b", re.I)
_SCENERY = re.compile(r"\b(?:drones?|aerials?|fpv|[4-8]k|uhd|hdr|footage|cinematic|time-?lapse|time lapse|hyperlapse|landscapes?|"
                      r"scenery|scenic|nature|relax(?:ing|ation)?|calm(?:ing)?|ambien(?:t|ce)|meditation|screensaver|wildlife|"
                      r"b-?roll|stock|royalty|panoramas?|sunsets?|sunrises?|views?|bird'?s[- ]eye)\b", re.I)
_PW = (r"(?:seas?|oceans?|coast|coastline|islands?|isles?|strait|straits|passage|sound|bay|gulf|harbou?r|port|cape|fjords?|glaciers?|"
       r"river|lake|lakes|mountains?|mount|valley|canyon|desert|peninsula|archipelago|quay|beach|reef|channel|inlet|lagoon|point|"
       r"county|fort|city|town|village|plains?|forest)")
_PLACE_W = re.compile(rf"\b{_PW}\b", re.I)
_REGIONS = set("""arctic antarctic antarctica caribbean mediterranean pacific atlantic baltic adriatic aegean siberia patagonia scandinavia
svalbard lofoten galapagos hebrides sahara amazon himalaya himalayas alps andes riviera polynesia micronesia melanesia""".split())
# capitalised words of a title that never are a name on their own (a title written in Title Case capitalises every word)
_GENERIC = set("""the a an this that these those my our your his her their its why how what when where who which inside watch exploring
explore explored visiting visit top best worst new old big biggest small smallest huge giant massive ultimate epic insane crazy amazing
incredible unbelievable stunning beautiful luxury luxurious breaking news update updates review reviews tour tours trailer teaser
documentary episode ep part chapter day days week vlog vlogs live official full final introducing meet behind life living sailing
cruising boating fishing diving flying driving walking hiking travel travels trip journey voyage expedition expeditions adventure
adventures arctic antarctic ocean sea ice storm storms winter summer spring autumn fall night morning evening wildlife animals music
song interview podcast highlights compilation footage drone aerial timelapse cinematic relaxing walkthrough tutorial guide tips facts
history story stories mystery secrets truth shorts short clip clips video videos film films movie photos photo pictures gallery
explorer explorers super mega giga superyacht superyachts yacht yachts boat boats ship ships vessel vessels polar northern southern
eastern western north south east west northwest northeast southwest southeast classic wooden steel aluminium aluminum electric motor
fast private custom famous world worlds global international national royal grand great little first last next more most onboard
aboard home house building built launch launching trials test testing crossing delivery refit conversion rescue disaster crash
sinking wreck fire captain crew owner owners guests charter charters""".split())
_BUILDER = re.compile(r"\b([A-Z][\w'’-]{2,})\s+(?:Yachts|Shipyards?|Boatyard|Boats|Shipbuilding)\b")
# THE UNKNOWN THING (the boat re-test, 2026-11-17 - not passed): library row #20, "Svalbard in 4K | Calming Cinematic Arctic Drone
# Footage", kept from run A's Latitude line as scenery ("Svalbard coast seen from yacht"), shows a small square-rigged TALL SHIP in
# the bay. Its title names no boat, so the row named nothing (shows: a scenery title) and filled a Polar Bound line - a 14.6 m
# motor yacht - at a picture score of 0.90 for "small motor yacht navigating ice field". A clip that shows an instance of a CLASS
# and names NO specific one is an UNKNOWN one of it: never on a line about a NAMED thing of that class (_unknown_why). What a clip
# shows of a class is read from the words the library stores (_shown): its upload's title and the must_show of the line it was
# kept for (the picture that line wanted - the review kept the clip for it); a row with no must_show: its title alone. The rows
# keep no picture tags, and the frame embeddings cannot tell a tall ship of a few pixels from drift ice (row #20 scored 0.90 for
# a motor yacht) - so no picture probe decides it. Scenery with no such object stays usable on every line
_CLASS_ORDER = ("boat", "aircraft", "vehicle", "train", "building", "person")   # (a tie: the thing a line says "she" / "it" of)
_CLASS_RX = {
    "boat": re.compile(r"\b(?:\w*boats?|(?:super|mega|giga)-?yachts?|yachts?|yachting|ships?|warships?|battleships?|flagships?|"
                       r"steamships?|vessels?|sailing|sails?|trawlers?|tugs?|icebreakers?|catamarans?|trimarans?|schooners?|"
                       r"ketch(?:es)?|sloops?|cutters?|ferry|ferries|liners?|submarines?|dinghy|dinghies|frigates?|destroyers?|"
                       r"tankers?|freighters?|barges?|kayaks?|canoes?|hulls?|helidecks?)\b", re.I),
    "aircraft": re.compile(r"\b(?:(?:air|aero|sea|float|bi)?planes?|aircraft|airliners?|jetliners?|jets?(?![\s-]*skis?\b)|bombers?|"
                           r"helicopters?|choppers?|gliders?|airships?|blimps?|zeppelins?|rockets?|spacecraft|spaceships?|"
                           r"space shuttles?|fuselages?)\b", re.I),
    "vehicle": re.compile(r"\b(?:(?:super|hyper|race)?cars?|sedans?|coupes?|suvs?|hatchbacks?|convertibles?|roadsters?|pick-?ups?|"
                          r"trucks?|lorry|lorries|(?:mini)?vans?|bus|buses|motorcycles?|motorbikes?|scooters?|jeeps?|limousines?|"
                          r"limos?|taxis?|vehicles?|automobiles?)\b", re.I),
    "train": re.compile(r"\b(?:trains?|locomotives?|trams?|streetcars?|railcars?)\b", re.I),
    "building": re.compile(r"\b(?:mansions?|villas?|penthouses?|castles?|palaces?|skyscrapers?)\b", re.I),
    "person": re.compile(r"\b(?:m[ae]n|wom[ae]n|boys?|girls?|guys?|person|persons|gentlem[ae]n|lady|ladies|sailors?|skippers?|"
                         r"captains?|navigators?|drivers?|astronauts?|soldiers?|ceos?|founders?|billionaires?|millionaires?|"
                         r"entrepreneurs?|business(?:m[ae]n|wom[ae]n)|actors?|actress(?:es)?|singers?|rappers?|athletes?|"
                         r"footballers?|players?|fisherm[ae]n|divers?|climbers?|mountaineers?|presidents?)\b", re.I)}


def _classes(text):
    """the classes of thing a text names an instance of: "Svalbard coast seen from yacht" -> {"boat"}, "Young sailor on yacht deck"
    -> {"boat", "person"}; a drone film, a strait, a shipyard -> set() (the drone is the camera)"""
    t = str(text or "")
    return {k for k, rx in _CLASS_RX.items() if rx.search(t)}


def _shot_cls(s):
    """the classes a shot's own words name: its must_show (+ its English caption) and its first 3 searches"""
    return _classes(" . ".join([str(s.get("must_show") or ""), str(s.get("must_show_en") or "")]
                               + [str(q) for q in (s.get("queries") or [])[:3]]))


def _main_class(shots):
    """the class most of these shots name - a third of them at least (one of one, one of three) - a tie by _CLASS_ORDER -> "" """
    n = {}
    for s in shots:
        for k in _shot_cls(s):
            n[k] = n.get(k, 0) + 1
    need = max(1, -(-len(shots) // 3))
    got = [(-v, _CLASS_ORDER.index(k), k) for k, v in n.items() if v >= need]
    return min(got)[2] if got else ""


def _thing_classes(cx):
    """{a NAMED thing a line can be about: its class} - read once a context: each entry of a top list (the class its own shots
    name, _main_class; an entry whose shots name none: the whole list's - a list of boats), the video's one named subject
    (_named_subj: every shot's). A stale_shots span belongs to no entry (its plan may have it wrong)"""
    got = getattr(cx, "_tcls", None)
    if got is not None:
        return got
    plan = getattr(cx, "plan", None) or {}
    shots = [s for s in plan.get("shots") or [] if isinstance(s, dict)]
    out = {}
    if plan.get("list"):
        st, by = _cx_stale(cx), {}
        for s in shots:
            e = "" if s.get("id") in st else shot_entry(plan, s)
            if e:
                by.setdefault(e, []).append(s)
        whole = _main_class([s for ss in by.values() for s in ss])
        out = {e: _main_class(ss) or whole for e, ss in by.items()}
    else:
        subj = _named_subj(plan)
        if subj:
            out[subj] = _main_class(shots) or min(_classes(subj), key=_CLASS_ORDER.index, default="")
    with contextlib.suppress(Exception):
        cx._tcls = out
    return out


def _shown(r, ev):
    """the classes a library row / a lent clip shows (_classes): its upload's title and the must_show of the line it was kept for
    (the picture that line wanted; a row with no must_show: its title alone) - read once a round"""
    got = ev["memo"].get("cls")
    if got is None:
        got = ev["memo"]["cls"] = _classes(f"{r.get('title') or ''} . {r.get('must_show') or ''}")
    return got


def _unknown_why(ln, cls, what="the row"):
    """THE UNKNOWN THING: a clip that names nothing (shows: []) but shows an instance of a class (cls: _shown) on a line about a
    NAMED thing of that class (ln.about_cls: its list entry, the video's one subject - a line that says "she") -> the reason, or
    None. A line about no named thing (an intro, a topic explainer's line) or about a thing of another class: usable as before;
    a line that NAMES a thing in its own words already takes only a row that names it (_entity_why's names)"""
    for thing, k in getattr(ln, "about_cls", None) or ():
        if k in (cls or ()):
            return f"an unknown {k}: {what} shows a {k} and names none - this line is about {thing}"
    return None


def _line_kinds(cx, ln):
    """the classes of thing a line is about (_thing_classes): its own named thing's (_Line.about_cls - its list entry, the video's
    one subject); a line of no entry (an intro, a heading its plan missed): every entry's - a top list of boats: a boat"""
    ks = {k for _t, k in getattr(ln, "about_cls", None) or () if k}
    return ks or {k for k in _thing_classes(cx).values() if k}


# THE UPLOADER'S OWN THING (review fill's live rule, _live_why - Rona, 2026-11-17: "1 softer", "not everyone is doing boats"): the
# boat re-test's fill lent shot 17's "Arctic Ocean Crossing – 550 miles Offshore | Sailing Florence Ep.215" - the yacht Florence's
# own vlog - to a Northabout line. Its title names no thing the way shows() reads one (no list entry, no model, no lone name, no
# yard): its SERIES does - a class word, then the name of the one thing the series is about ("Sailing Florence", "Captain Joe").
# Read where an upload writes its series: a part of its title right before an episode number, or the uploader's own name when its
# title repeats it (a channel name alone can be a magazine's). Never a country / state / region ("Sailing Norway"), a word of
# _GENERIC, a media word ("Car Throttle", "Yacht Report": no thing's name), a gerund ("Truck Hauling"), a phrase ("Sailing the
# Northwest Passage", "Sailing for Science", "Yachting with Fernando": its host), a series of another class
_EPISODE = re.compile(r"\b(?:ep(?:isode)?s?)\s*\.?\s*#?\s*\d{1,4}\b", re.I)
_SERIES_PART = set("de la le les el los las del di da van von der den".split())       # (inside a name: "Sailing La Vagabonde")
_SERIES_STOP = set("the a an of with and on in at by for to from into vs or".split())  # (a phrase, never one thing's name)
_MEDIA = set("""show shows report reports news tv channel channels media magazine monthly weekly daily network club hub central
nation insider trend trends talk talks throttle simulator spotting spotter spotters trader buyer buyers sales hire rental rentals
academy school lab garage works factory studio studios productions experts pros masters fans tube official""".split())


def _uploader_things(r, kinds=None):
    """THE UPLOADER'S OWN THING of a clip / a row (its title, its channel): the series it belongs to, named after ONE thing of a
    class - its first word a class word (_CLASS_RX: "Sailing", "Captain", "Truck"), then that thing's name ("Florence") ->
    [(name, class, series)], the classes of kinds only (None: any)"""
    from studio import subjectpool as SP
    title, ch = str(r.get("title") or ""), " ".join(str(r.get("channel") or "").split())
    cands = []
    for seg in re.split(r"\s+[-–—|]\s+|\s*\|\s*|\s*:\s+", title):
        m = _EPISODE.search(seg)
        if m and m.start() > 0:
            cands.append(seg[:m.start()])                 # ("Sailing Florence Ep.215" -> "Sailing Florence")
    if ch and re.search(rf"(?<![\w'’]){re.escape(ch)}(?![\w'’])", title, re.I):
        cands.append(ch)                                  # (its title repeats the uploader's name: its own series)
    big, out, seen = SP.gazetteer()["names"], [], set()
    for cand in cands:
        toks = re.findall(r"[^\W\d_][\w'’-]*", cand)
        if not 2 <= len(toks) <= 4:
            continue
        k = next((k for k, rx in _CLASS_RX.items() if (kinds is None or k in kinds) and rx.fullmatch(toks[0])), None)
        core = [w for w in toks[1:] if w.lower() not in _SERIES_PART and not any(rx.fullmatch(w) for rx in _CLASS_RX.values())]
        bad = lambda w: (len(w) < 3 or w.lower() in _GENERIC or w.lower() in _MEDIA or w.lower() in _REGIONS or w.lower() in big
                         or bool(_SCENERY.fullmatch(w)) or bool(_PLACE_W.fullmatch(w)) or (len(w) > 5 and w.lower().endswith("ing")))
        if not k or not core or any(w.lower() in _SERIES_STOP for w in toks[1:]) or any(bad(w) for w in core):
            continue
        name = " ".join(_cap(w) for w in core)
        if name.lower() in big or _norm(name) in seen:
            continue
        seen.add(_norm(name))
        out.append((name, k, " ".join(cand.split())))
    return out


def _is_place(name, texts=(), places=()):
    """name (lower case, one or more words) is a PLACE: the gazetteer (countries, states, towns), a sea / region (_REGIONS), one of
    the row's own places (fetch's place reading of its line: "Port Rush" for Portrush), or written next to a place word in its
    title / must_show / line ("Svalbard coast", "Lancaster Sound", "Cape Chaluskin", "Isle of Skye")"""
    from studio import subjectpool as SP
    n = " ".join(str(name or "").lower().split())
    if not n:
        return False
    g = SP.gazetteer()
    if n in g["names"] or n in (g.get("towns") or {}) or n in _REGIONS:
        return True
    flat = n.replace(" ", "")
    for p in places or ():
        pn = " ".join(str(p[0] if isinstance(p, (list, tuple)) and p else p).lower().split())
        if pn and (pn == n or pn.replace(" ", "") == flat or n in pn.split()):
            return True
    esc = re.escape(n)
    rx = re.compile(rf"(?<![\w'’]){esc}(?:['’]s)?\s+{_PW}\b|\b{_PW}\s+(?:of\s+)?{esc}(?![\w'’])", re.I)
    return any(rx.search(str(t or "")) for t in texts)


def _title_place(title, places=()):
    """the title names a place: the gazetteer's places (subjectpool.title_places), a sea / region, a name before / after a place
    word ("Arctic Ocean Crossing", "Lancaster Sound", "Cape Horn"), or one of the row's own places"""
    from studio import subjectpool as SP
    t = str(title or "")
    with contextlib.suppress(Exception):
        loc, reg, _tw = SP.title_places(t)
        if loc or reg:
            return True
    if re.search(rf"\b[A-Z][\w'’-]+\s+(?i:{_PW})\b|\b(?i:{_PW})\s+(?:of\s+)?[A-Z]", t):
        return True
    if set(_mtoks(t)) & _REGIONS:
        return True
    return any(SP.has_name(t, str(p[0] if isinstance(p, (list, tuple)) and p else p)) for p in places or () if p)


def _free_title(title, places=()):
    """a title of scenery or a place and of no thing of a kind ("Svalbard in 4K | Calming Cinematic Arctic Drone Footage", "Sailing
    Lofoten in Norway", "DJI Mavic 3 drone Northwest Passage"): its clip shows no entry - never "Inside the 89ft Yacht", nor a title
    that says nothing ("Dockside Morning Routine": the line it was kept for decides)"""
    t = str(title or "")
    if _KIND.search(t):
        return False
    return bool(_SCENERY.search(t)) or _title_place(t, places)


def _cap(w):
    return w.capitalize() if w.isupper() and len(w) > 3 else w


def _head_name(title, texts=(), places=(), line=""):
    """the title's head when it is a lone NAME: one word, or one-two words in capitals, before its first " - " / " | " / ": " (or
    the whole title) - "Alioth - The Northwest Passage - 2019", "LATITUDE | Exploring the Arctic", "Northabout" -> "Alioth" /
    "Latitude" / "Northabout"; never a word of _GENERIC / a kind / a place word, a place (_is_place: "Portrush" with its row's
    "Port Rush"), a scenery title's head ("Svalbard in 4K | ..."), a word its own line says in lower case -> "" when none"""
    t = re.sub(r"^\s*File:\s*", "", str(title or ""), flags=re.I)
    t = re.sub(r"\.(?:jpe?g|png|gif|webp|tiff?)\s*$", "", t, flags=re.I)
    if not t.strip() or _SCENERY.search(t):
        return ""
    head = re.split(r"\s+[-–—|]\s+|\s*\|\s*|\s*:\s+|\s+:\s*", t, maxsplit=1)[0].strip(" \"'“”‘’.,!?")
    ws = head.split()
    if not ws or len(ws) > 2 or (len(ws) == 2 and not all(w.isupper() and len(w) >= 3 for w in ws)):
        return ""
    if not all(re.fullmatch(r"[^\W\d_][\w'’-]{2,}", w) and w[:1].isupper() for w in ws):
        return ""
    lw = [w.lower().strip("'’") for w in ws]
    if any(w in _GENERIC or _KIND.fullmatch(w) or _SCENERY.fullmatch(w) or _PLACE_W.fullmatch(w) for w in lw):
        return ""
    if _is_place(" ".join(lw), texts, places) or any(_is_place(w, texts, places) for w in lw):
        return ""
    if line and any(re.search(rf"(?<![\w'’]){re.escape(w)}(?![\w'’])", str(line)) for w in lw):
        return ""                                      # (its own line says it in lower case: a word, not a name)
    return " ".join(_cap(w) for w in ws)


def _builders(title, texts=(), places=()):
    """the yards a title names before "Yachts" / "Shipyard" / "Boats" ("Latitude Yachts", "Icon Yachts'") - never a word of
    _GENERIC ("Explorer Yachts", "Luxury Yachts") nor a place"""
    out = []
    for m in _BUILDER.finditer(str(title or "")):
        w = m.group(1).strip("'’")
        if w.lower() not in _GENERIC and not _KIND.fullmatch(w) and not _PLACE_W.fullmatch(w) and not _is_place(w.lower(), texts,
                                                                                                                  places):
            out.append(_cap(w))
    return out


def _name_things(names, ms, title, line, places, about):
    """the names of the line a clip was kept for (fetch._shot_names) that are a THING the clip shows: only when its must_show or
    title shows a thing of a kind (C5: names ["alioth"] on "Explorer yacht in Arctic ice"), never a place, a word of _GENERIC,
    a word its own line says in lower case ("polar charters", "icon yachts") or a word of its own entry -> [names as written]"""
    if not (_KIND.search(str(ms or "")) or _KIND.search(str(title or ""))):
        return []
    aw = set(_mtoks(about))
    out = []
    for n in names or ():
        nl = " ".join(str(n or "").lower().split())
        if (len(nl) < 3 or nl.isdigit() or nl in _GENERIC or nl in aw or _KIND.fullmatch(nl) or _SCENERY.fullmatch(nl)
                or _PLACE_W.fullmatch(nl) or _is_place(nl, (title, ms, line), places)):
            continue
        if line and re.search(rf"(?<![\w'’]){re.escape(nl)}(?![\w'’])", str(line)):
            continue
        m = None
        for t in (line, title, ms):
            m = m or re.search(rf"(?<![\w'’]){re.escape(nl)}(?![\w'’])", str(t or ""), re.I)
        out.append(_cap(m.group(0)) if m and m.group(0)[:1].isupper() else nl.title())
    return out


def _about_named(title, about):
    """the title names the clip's entry / subject: a word of it (not its number, not a word of _GENERIC) - "Nordhavn 52 Video Tour"
    for Dirona Nordhavn 52, "File:Ship Hanse Explorer.jpg", "LATITUDE | ..." """
    tw = set(_mtoks(title))
    return any(_has_word(tw, w) for w in _mtoks(about) if not w.isdigit() and len(w) >= 3 and w not in _GENERIC)


def shows(plan, title, must_show="", names=(), about="", places=(), line=""):
    """the named things a clip SHOWS - the entry / subject lock's evidence (a library row: _things; a clip of the video itself:
    PoolLock), [names as written], [] = it names nothing (a generic clip: usable on any shot). about = the entry / subject of the
    line it was kept for. (1) Its TITLE: that about when the title names it, the entries of THIS list, the models ("Arksen 85",
    "Sanlorenzo SX88"), a lone name as its head ("Alioth - ...", "LATITUDE | ..."), a yard ("Latitude Yachts") - the title wins:
    "Alioth - The Northwest Passage" kept for a Latitude line shows Alioth. (2) Else the line it was kept for: the entries / models
    its must_show + names name and the names of a thing (_name_things), with its about. (3) Else its about, unless the title shows
    only scenery or a place (_free_title: the Svalbard drone, the Lofoten sailing film, the Mavic 3 drone over the Northwest
    Passage stay free). Never a place, never a plain word"""
    from studio import subjectpool as SP
    out, seen = [], set()

    def add(n):
        n = " ".join(str(n or "").split())
        if _norm(n) and _norm(n) not in seen:
            seen.add(_norm(n))
            out.append(n)
    title, ms, about = str(title or ""), str(must_show or ""), " ".join(str(about or "").split())
    ents = [n for e in plan.get("list") or [] for n in [e.get("name") if isinstance(e, dict) else e]
            if isinstance(n, str) and n.strip()]
    texts = (title, ms, line)
    if about and _about_named(title, about):
        add(about)
    for n in ents:
        if SP.has_name(title, n):
            add(n)
    for _k, m in _models(title):
        add(m)
    add(_head_name(title, texts, places, line))
    for b in _builders(title, texts, places):
        add(b)
    if out:
        return out
    nm = " ".join(str(x) for x in names or ())
    l2 = [n for n in ents if SP.has_name(f"{ms} {nm}", n)] + [m for _k, m in _models(ms)]
    l2 += _name_things(names, ms, title, line, places, about)
    if l2:
        for n in [about] + l2:
            add(n)
        return out
    if about and not _free_title(title, places):
        add(about)
    return out


def _things(r, ev, plan):
    """what a library row SHOWS (shows), read once a round: its title, its line's must_show / names / places / words, its "about"
    (a row stored before the column: its source plan's - _about_lazy -, its project gone: its stored NAMED subject)"""
    got = ev["memo"].get("things")
    if got is None:
        about = r.get("about") if r.get("about") is not None else r.get("subject")
        about = about if _named(about) else ""         # (a category stored as one - "explorer yachts" - is no named thing)
        got = ev["memo"]["things"] = shows(plan, r.get("title"), r.get("must_show"), r.get("names") or [], about,
                                           r.get("places") or [], r.get("line") or "")
    return got


def _lock_core(plan, ln, things, rt=None, what="the row", cls=()):
    """3c - THE ENTRY LOCK (stage 6) and the subject lock's named part on what a clip SHOWS (things: shows) for line ln -> the
    reason, or None. A top list (plan "list"): a clip that shows a named thing goes only to the shots of THAT entry (it shows the
    entry - with its yard, its old name, its place) or to a line that names every thing it shows - another entry's / another boat's
    clip is refused, on a line that says "she" too; a shot of no entry (the intro, a stale_shots span) takes only clips that name
    nothing, or what its line names. A video about one NAMED subject: a clip of ANOTHER named subject is refused on every line that
    does not name it (one that names the subject's own word with another number - a Sunseeker 68 in a Sunseeker 76 video - is the
    model rule's: _model_why; rt = the row's words). A clip that names nothing stays usable on any shot - unless it shows an
    instance of the class of the named thing the line is about (cls: _shown - the boat re-test's tall ship): _unknown_why"""
    if not things:
        return _unknown_why(ln, cls, what)
    if plan.get("list"):
        want = ln.entry
        if want and any(_same_thing(t, want) for t in things):
            return None
        left = [t for t in things if not ln.names_thing(t)]
        if not left:
            return None
        return (f"another entry's subject: {what} shows {left[0]}, this shot is about {want}" if want else
                f"a named subject: {what} shows {left[0]} - this line belongs to no entry of the list (an intro, an entry that "
                f"names nothing, a heading its plan missed) and does not name it")
    subj = _named_subj(plan)
    if not subj or any(_same_thing(t, subj) for t in things):
        return None                                    # (no subject, "--subject none", a topic / category video: no lock)
    sw = ln.sw
    for t in things:
        if ln.names_thing(t):
            continue
        if sw and rt is not None and _has_word(set(_mtoks(t)), sw) and _has_word(rt, sw):
            continue                                   # (the subject's own word in the row's words, another number: _model_why's)
        return f"the subject lock: {what} shows {t}, this video is about {subj} - the line does not name {t}"
    return None


def _lock_why(cx, ln, r, ev, what="the row"):
    """3b + 3c - THE SUBJECT LOCK (stage 3.7) and THE ENTRY LOCK (stage 6) for a library row (or a clip review fill lends - what =
    "the clip": PoolLock): _lock_core on what it SHOWS (_things) and the classes it shows (_shown: the unknown thing), then 3b -
    in a video about one subject (not a topic explainer, not a list) a line that names nothing takes only rows about THIS subject
    (the row was kept for it, or its words name the subject's word) -> the reason, or None"""
    plan = getattr(cx, "plan", None) or {}
    rt = set(_mtoks(" ".join(str(r.get(k) or "") for k in ("title", "subject", "must_show"))))
    why = _lock_core(plan, ln, _things(r, ev, plan), rt, what, _shown(r, ev))
    if why or plan.get("list"):
        return why
    subj = _subj(plan)
    if not subj or plan.get("topic"):
        return None                                    # (no subject - "--subject none" too - or a topic explainer: no lock)
    sw = ln.sw
    if not ln.about and not (ln.names or ln.own_pl or ln.lsp):
        if _norm(subj) not in (_norm(r.get("about")), _norm(r.get("subject"))) and not (sw and _has_word(ev["words"], sw)):
            return (f"a video about {subj}: this row was kept in a video about {r.get('about') or r.get('subject') or 'something else'} "
                    f"and does not name {subj} (the subject lock - a line that names nothing takes only clips of the video's own subject)")
    return None


_LATIN = re.compile(r"[A-Za-zÀ-ÖØ-öø-ɏ]")             # a Latin letter (accents too): a script English search words can match


class _Line:
    """one shot's own reading, made ONCE for every row it meets (fetch's: its species, places, names, the words said over it).
    en = the video's English view (_en_view: a non-English voice-over - x F2, 2026-11-17): the line read in English - its species
    from its English words (_en_line: the caption must_show_en, else its first 2 searches), its names from its searches said in
    English (fetch._shot_names on what is said + the English names of it), its places + the English names of the places said, the
    names said anywhere in English too (vsaid); None = fetch's readings as they are (an English video, review fill's PoolLock)"""

    def __init__(self, cx, shot, en=None):
        from studio import fetch as F, subjectpool as SP
        spoken = F._spoken(cx, shot)
        self.vsaid = getattr(cx, "vsaid", ()) or ()
        self.vspecies = getattr(cx, "vspecies", None) if en is None else en.get("vspecies")
        # (the 11-17 review: a line whose words are in a script with no Latin letter - Arabic, Cyrillic, Chinese ... - names its
        # things in letters no English search word matches: "تسلا موديل إس" never names the Tesla its searches say. Without its
        # own English caption it takes no library row at all - _entity_why)
        said0 = _said(cx, shot)
        self.blind = (en is not None and not str("" if shot.get("ms_parent") else shot.get("must_show_en") or "").strip()
                      and bool(said0.strip()) and not _LATIN.search(said0))
        if en is None:
            self.head = getattr(cx, "sp_head", "") or ""
            self.lsp, self.ltext = F._line_species(cx, shot)
            seen, en_ms, en_names = spoken, "", []
            self.names = F._shot_names(cx, shot)
        else:
            en_ms, en_names, said_en = _en_line(cx, shot)
            self.head = en.get("head") or ""
            self.lsp = (SP.line_species(self.head, "", en_ms, en.get("vspecies"), en.get("alias")) if self.head and en_ms
                        else {})
            self.ltext = en_ms
            seen = said_en | set(F._pwords(en_ms))
            self.names = F._shot_names(cx, shot, said=said_en)
            self.vsaid = en.get("vsaid") or self.vsaid
        q0 = str((shot.get("queries") or [""])[0] or "").lower()
        self.sw = getattr(cx, "subj_word", "") or ""
        self.about = bool(self.sw) and (self.sw in q0 or _has_word(seen, self.sw))
        self.animal = bool(self.head) and (bool(self.lsp) or self.about or _has_word(seen, self.head))
        self.lplaces = F._line_places(cx, shot)
        self.own_pl = F._line_places(cx, shot, setting=False) if self.lplaces else []
        if en is not None:                             # (the places said, in English: 'Floride' is Florida - x F2)
            add = [n for n in en_names if _gaz_place(n)]
            self.lplaces = self.lplaces + [p for p in add if p.lower() not in {x.lower() for x in self.lplaces}]
            self.own_pl = self.own_pl + [p for p in add if p.lower() not in {x.lower() for x in self.own_pl}]
        self.sp_words = {w for raw in self.lsp.values() for w in raw}
        said = said0
        self.stoks = _mtoks(said)                      # (what is said over it, for 2b.3: a model said with its number)
        self.key = (tuple(sorted(" ".join(v) for v in self.lsp.values())), self.ltext, tuple(self.own_pl), tuple(self.lplaces))
        # (stage 6, the entry lock) its list entry, and what it names itself: its words + its own must_show (never a split piece's
        # parent's), with the words written as a NAME - a capital in the voice-over's name runs over it, in its must_show after
        # the first word, or a name its searches give (fetch._shot_names): "high latitudes" never names the yacht Latitude
        # (round 2: a shot of a stale_shots span - a countdown heading its plan's list does not have - counts as a shot of no entry)
        self.entry = "" if shot.get("id") in _cx_stale(cx) else shot_entry(getattr(cx, "plan", None) or {}, shot)
        # (the boat re-test, 2026-11-17) the NAMED thing this line is about - its list entry, else the video's one named subject -
        # with its class (_thing_classes): a clip that shows an unknown one of that class never fills it (_unknown_why)
        plan_ = getattr(cx, "plan", None) or {}
        thing = self.entry if plan_.get("list") else _named_subj(plan_)
        k = _thing_classes(cx).get(thing, "") if thing else ""
        self.about_cls = [(thing, k)] if k else []
        self.lower = _lower_vo(cx)
        ms = "" if shot.get("ms_parent") else str(shot.get("must_show") or "")
        self.ltxt = f"{said} {ms}"
        self.vo_txt = self.ltxt                        # (the voice-over's own words: names_thing's lower-case leniency reads these
        #                                                alone - never the English caption / names added below, the 11-17 review)
        a, b = float(shot.get("start", 0)) - 0.3, float(shot.get("end", float(shot.get("start", 0)) + 8.0))
        caps = {str(n).lower() for n in self.names}
        for run in getattr(cx, "vruns", None) or ():
            if isinstance(run, dict) and a <= _num(run.get("s")) < b:
                caps |= set(_mtoks(run.get("name")))
        caps |= {w.lower() for w in _MODEL_TOK.findall(ms)[1:] if w[:1].isupper()}
        if en is not None:                             # (x F2: its English caption is its must_show in English - never its
            cap = "" if shot.get("ms_parent") else " ".join(str(shot.get("must_show_en") or "").split())   # searches - and the
            self.ltxt = f"{self.ltxt} {cap} {' '.join(en_names)}"                                         # names said, in English
            caps |= {w.lower() for w in _MODEL_TOK.findall(cap)[1:] if w[:1].isupper()}
            caps |= {t for n in en_names for t in _mtoks(n)}
        self.caps = caps

    def names_thing(self, t):
        """the line itself names thing t: every word of it said over the shot or in its own must_show, one of them (not its number)
        written as a name (self.caps) - or, the case left aside (round 2, the 11-16 verifier: "unlike the arksen 85, she ..."), a
        voice-over written in lower case (_lower_vo) when its OWN words name t (vo_txt - a non-English line's English caption and
        names must pass the capital test: an Arabic voice-over has no capitals, and "Storm clouds over the open sea" never names
        the yacht Sea Cloud - x F2's review, 2026-11-17), or t with its number said as one ("arksen 85": a number makes it a name;
        "high latitudes" still never names the yacht Latitude)"""
        from studio import subjectpool as SP
        if not SP.has_name(self.ltxt, t):
            return False
        ws = [w for w in _mtoks(t) if not w.isdigit()]
        if not ws or any(w in self.caps for w in ws) or (self.lower and SP.has_name(self.vo_txt, t)):
            return True
        tt, st = _mtoks(t), self.stoks
        return len(tt) > 1 and any(ch.isdigit() for ch in t) and any(st[k:k + len(tt)] == tt for k in range(len(st) - len(tt) + 1))


def _lower_vo(cx):
    """the voice-over is written in lower case (a transcript with no capitals - 1 % of its words or fewer, "I" left aside): a name
    there is its words alone (_Line.names_thing) - read once a context"""
    got = getattr(cx, "_lower", None)
    if got is None:
        al = [str(w.get("w", "")) for w in getattr(cx, "vw", None) or () if isinstance(w, dict) and str(w.get("w", ""))[:1].isalpha()]
        caps = sum(1 for w in al if w[:1].isupper() and w.rstrip(".,!?;:").replace("’", "'") not in ("I", "I'm", "I've", "I'll", "I'd"))
        got = len(al) >= 5 and caps <= 0.01 * len(al)
        with contextlib.suppress(Exception):
            cx._lower = got
    return got


def _ev(r):
    """a row's evidence, read once a round: what its upload's title and its own line (must_show, names, places, species) say"""
    e = r.get("_ev")
    if e is None:
        rsp = [" ".join(x) for x in r.get("species") or [] if x]
        rhead = r.get("head") or ""
        txt = " ".join([str(r.get("title") or ""), str(r.get("must_show") or "")] + [str(n) for n in r.get("names") or []]
                       + [str(p[0]) for p in r.get("places") or [] if p] + [f"{s} {rhead}".strip() for s in rsp])
        ptxt = "; ".join([str(r.get("title") or "")] + [f"{p[0]}, {s.title()}" if s else str(p[0])
                                                        for p in r.get("places") or [] if p for s in (p[1] or [""])])
        e = r["_ev"] = {"words": _words(txt), "rsp": rsp, "head": rhead, "ptxt": ptxt, "memo": {}}
    return e


_NOT_MODEL = re.compile(r"^(?:\d{1,2}k|\d{3,4}p|\d+fps|\d+(?:st|nd|rd|th)|(?:19|20)\d\d|\d+s|\d+x|\d+(?:mm|cm|m|ft|kg|hp|kw|mph|kmh|kn))$")


def _mtoks(text):
    """a text's tokens for the model rule: lower case, a hyphen kept inside ("f-35")"""
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(text or "").lower())


def _model_near(toks, word):
    """the model tokens next to `word` in toks: the first token holding a digit among the 2 after it ("sunseeker 76", "sunseeker
    manhattan 68"), else the one right before it ("f-35 lightning") - never a year, 4K, 1080p, 60fps, a size, never a countdown's
    number (the boat re-test's verifier, 2026-11-17: "Number 9. Hanse Explorer." read 'hanse 9', and review fill's donor check
    refused the HANSE EXPLORER clip on that heading line): one right after "number" / "no" / "nr", a bare number right before
    the name ("7. Polar Bound" - a code before its name has letters: "f-35") -> {normalised}"""
    w = str(word or "").lower()
    if not w:
        return set()
    out = set()
    for i, t in enumerate(toks):
        if t == w or t == w + "s" or (w.endswith("s") and t == w[:-1]):
            got = next((toks[j] for j in (i + 1, i + 2) if j < len(toks) and re.search(r"\d", toks[j])
                        and not _NOT_MODEL.match(toks[j]) and toks[j - 1] not in ("number", "no", "nr")), None)
            if (got is None and i > 0 and re.search(r"\d", toks[i - 1]) and not toks[i - 1].isdigit()
                    and not _NOT_MODEL.match(toks[i - 1])):
                got = toks[i - 1]
            if got:
                out.add(got.replace("-", ""))
    return out


def _model_why(cx, ln, r, ev, other_only=False):
    """2b.3 - the model numbers the subject word and the line's names leave out (subjectpool.subject_word("Sunseeker 76") =
    "sunseeker"; fetch._shot_names drops pure digits): a row that names the video's subject word names its model too (unless its
    own video had this very subject) and never ANOTHER model next to it; a name the line says with its number ("the Learjet 45")
    takes only a row naming that number next to it -> the reason, or None. other_only (review fill's live rule, _live_why): only
    ANOTHER model named - a clip that names no model passes"""
    if "mt" not in ev:
        ev["mt"] = _mtoks(" ".join([str(r.get("title") or ""), str(r.get("subject") or ""), str(r.get("must_show") or "")]))
        ev["mtn"] = {t.replace("-", "") for t in ev["mt"]}
    rt, rtn = ev["mt"], ev["mtn"]
    subj = str((getattr(cx, "plan", None) or {}).get("subject") or "").strip()
    sm = {t.replace("-", "") for t in _mtoks(subj) if re.search(r"\d", t) and not _NOT_MODEL.match(t)}
    sw = ln.sw
    said_sm = _model_near(ln.stoks, sw) if sw else set()   # (the line says the subject's word with a number: "the Learjet 45")
    want = said_sm or sm
    if want and sw and _has_word(set(rt), sw):
        other = _model_near(rt, sw) - want
        if other:
            return (f"another model: '{sw} {sorted(other)[0]}' - " + (f"the line says {sw} {sorted(said_sm)[0]}" if said_sm
                                                                       else f"the video is about {subj}"))
        if not other_only and not (want & rtn) and (said_sm or _norm(r.get("subject")) != _norm(subj)):
            return (f"the line says {sw} {sorted(said_sm)[0]} - this row does not name that model" if said_sm
                    else f"does not name the model of {subj} (only '{sw}')")
    for n in ln.names:
        nw = str(n).lower().split()[-1] if str(n).strip() else ""
        if not nw or nw == sw:
            continue                                   # (the subject's word: decided above)
        lm = _model_near(ln.stoks, nw)
        if lm:
            other = _model_near(rt, nw) - lm
            if other:
                return f"another model: '{n} {sorted(other)[0]}' - the line says {n} {sorted(lm)[0]}"
            if not other_only and not (lm & rtn):
                return f"the line says {n} {sorted(lm)[0]} - this row does not name that model"
    return None


def _entity_why(cx, ln, r, what="the row"):
    """the literal-footage rule for a library row on this line (ln: _Line) -> the reason it may not fill it, or None. The row's
    evidence: its upload's title and its own line's must_show / names / places (with their states) / species - what its review
    kept it for -, and for the subject / entry lock what it SHOWS (_things: the entry / subject of that line, model names; the
    class of thing it shows: the unknown thing). The cheap word tests first; fetch's species / place readings once per row and
    line reading (memo). Review fill's lent clip meets the same rule (PoolLock: what = "the clip")"""
    from studio import subjectpool as SP
    if getattr(ln, "blind", False):                    # (x F2's review: no word of it can name a thing in English - _Line.blind)
        return ("its words are in a script English names cannot be read from and it has no English caption (must_show_en) - "
                "no library row on it")
    ev, head = _ev(r), ln.head
    rhead, evw = ev["head"], ev["words"]
    # 1. species: the row names the line's species - never another one (fetch's species_reason on its title + its own species)
    if ln.lsp:
        why = ev["memo"].get(("sp", ln.key))
        if why is None:
            sptxt = ". ".join([str(r.get("title") or "")] + [f"{s} {head}" for s in ev["rsp"]])
            if (rhead != head or not any(_has_word(evw, w) for w in ln.sp_words)
                    or not SP.species_named(sptxt, head, ln.lsp)):
                why = f"does not show the line's species ({' / '.join(' '.join(v) + ' ' + head for v in ln.lsp.values())})"
            else:                                      # (ln.vspecies: the video's species - a non-English video's from English)
                why = SP.species_reason(sptxt, head, ln.lsp, getattr(ln, "vspecies", getattr(cx, "vspecies", None)), ln.ltext,
                                        ln.own_pl) or ""
            ev["memo"][("sp", ln.key)] = why
        if why:
            return why
    it = "this " + (str(what).split() or ["row"])[-1]   # ("this row"; review fill's lent clip: "this clip")
    # 2. the animal of an animal line: the row's own video was about that animal (never a namesake: Shark Tank's "sharks")
    if ln.animal and rhead != head:
        return (f"a namesake: the line is about the {head}, {it}'s video was about {r.get('subject') or 'something else'}"
                + ("" if rhead else " (no animal)"))
    if ln.about and not head and rhead and (ln.sw == rhead or any(ln.sw in s.split() for s in ev["rsp"])):
        return f"a namesake: '{ln.sw}' is an animal in {it}'s video ({r.get('subject')})"
    # 3. the subject a line is about, and the names it says
    if ln.about and not _has_word(evw, ln.sw):
        return f"the line is about {cx.plan.get('subject')} - {it} does not name it"
    for n in ln.names:
        if not _has_word(evw, n):
            return f"the line names '{n}' - {it} does not"
    # 4. places: the line's own places named, and never another place (a namesake town in another state)
    for p in ln.own_pl:
        if not SP.has_name(ev["ptxt"] + "; " + str(r.get("must_show") or ""), p):
            return f"the line names {p} - {it} does not"
    if ln.lplaces:
        why = ev["memo"].get(("pl", ln.key))
        if why is None:                                # (ln.vsaid: the names said anywhere - a non-English video's in English too)
            why = ev["memo"][("pl", ln.key)] = SP.place_reason(ev["ptxt"], ln.lplaces, getattr(ln, "vsaid", None) or
                                                               getattr(cx, "vsaid", ()), getattr(cx, "vpaired", None)) or ""
        if why:
            return why
    # 4b. the MODEL (2b.3, Rona's literal rule: "the named model, not a similar one") - a Sunseeker 68 is no Sunseeker 76
    why = _model_why(cx, ln, r, ev)
    if why:
        return why
    # 3b / 3c. THE SUBJECT LOCK and THE ENTRY LOCK (stage 3.7; stage 6): what the row SHOWS is what this line is about - another
    # entry's boat never on a line of this entry that says "she", another named subject never in a one-subject video, a boat it
    # does not name never on a line about a named boat (_lock_why). Last: a row the rules above refuse keeps their reason
    return _lock_why(cx, ln, r, ev, what)


def _live_why(cx, ln, r, ev, what="the clip"):
    """REVIEW FILL's own rule for a donor clip on line ln (PoolLock: every member's top-list fill - it is NOT behind the Smart
    finder's lock). Rona, 2026-11-17: "1 softer" - "not everyone is doing boats": the library's whole rule (_entity_why) cut the
    boat re-test's fill from 45 shots with a donor to 22 (280 refusals for a name the line says that the clip does not, 172 for
    an unknown boat, 83 for a place) - more weak clips kept, more text cards, and fill is the last step before a card. A donor is
    refused ONLY when it names, or was kept for, a SPECIFIC thing of the line's class that is not the line's own: the entry lock
    on what it SHOWS (another entry, another named boat / car / person / plane ... - _lock_core, never the unknown thing), the
    uploader's own thing (a series named after one: "Sailing Florence" - _uploader_things), another model of a name the line
    says with its number, another species. A donor that names nothing specific - a generic or an unknown one of the class,
    scenery - or that misses a place, a name or a model the line says stays allowed -> the reason, or None. The library keeps
    its whole rule (_entity_why + the unknown thing): a row reaches every video of the niche, a lent clip only its own"""
    from studio import subjectpool as SP
    plan = getattr(cx, "plan", None) or {}
    things = _things(r, ev, plan)
    rt = set(_mtoks(" ".join(str(r.get(k) or "") for k in ("title", "subject", "must_show"))))
    why = _lock_core(plan, ln, things, rt, what)       # (no classes passed: an unknown one of a class is no refusal here)
    if why:
        return why
    kinds = _line_kinds(cx, ln)
    if kinds and not (ln.entry and any(_same_thing(t, ln.entry) for t in things)):
        for name, k, series in _uploader_things(r, kinds):
            if _lock_core(plan, ln, [name], rt, what):  # (its own entry, a thing its line names: usable)
                return (f"another named {k}: {what} comes from '{series}', the {k} {name}'s own series - "
                        + (f"this shot is about {ln.entry}" if ln.entry else "this line does not name it"))
    why = _model_why(cx, ln, r, ev, other_only=True)
    if why:
        return why
    head = ln.head
    if ln.lsp and head:                                # (another species named - never "names none of it")
        sptxt = ". ".join([str(r.get("title") or "")] + ([f"{s} {head}" for s in ev["rsp"]] if ev["head"] == head else []))
        why = SP.species_reason(sptxt, head, ln.lsp, getattr(ln, "vspecies", None), ln.ltext, ln.own_pl)
        if why:
            return why
    return None


def _on_screen(r, item, slug, uid, seen):
    """the 30-day rule's reading of a use the review marked "refused" (the boat re-test, 2026-11-17: run B kept the library's
    Svalbard drone on its shot 23 - the review called it a soft miss, so its use is "refused", the redo found nothing better and
    KEPT it - and the same channel's next video got the row again 9 hours later): it counts when its clip STAYED in that video -
    the video's sources.json (read once a video: seen) still holds this row on a shot ("lib" = this library's row, or the same
    moment / picture: _agrees) - or when that cannot be read (its project gone or moved: counted - never a repeat by a guess). A
    refused clip the redo replaced is on no screen -> True / False"""
    if r is None:
        return True                                    # (a row the round never offers anyway: retired, its file gone)
    reg = _reg_of(slug, seen)
    if reg is None:
        return True
    for e in reg.values():
        if (isinstance(e, dict) and e.get("file") and e.get("kind") != "card"
                and ((str(e.get("lib") or "") == str(item) and str(e.get("lib_uid") or "") == str(uid)) or _agrees(r, e))):
            return True
    return False


def _reg_of(slug, seen):
    """another video's sources.json for the 30-day rule and the age (projects/<slug>/sources.json, read once a video: seen) -> its
    dict, or None (the project gone or moved, a bad file, a slug that is no folder name)"""
    slug = str(slug or "")
    if slug not in seen:
        reg = _j(os.path.join(PROJ, slug, "sources.json"), None) if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", slug) else None
        seen[slug] = reg if isinstance(reg, dict) else None
    return seen[slug]


def _reused(x, item, slug, shot, uid, seen):
    """is a "kept" use of row `item` (x: its items row - platform, window, url, project, shot) the row's own REUSE? An ingest from
    before "kept_lib" (the smart-open fix review) wrote every library reuse a review kept as "kept" - with its pick's time - and
    nothing relabels it, so a 70-day-old row reused 5 days ago read 5 days old. It is a reuse when that video's sources.json entry
    for the shot names THIS library's row of this item ("lib" + "lib_uid", _agrees: _put_item's own _own_row test) - never the
    row's own first keep (its project + shot). A video that cannot be read, or whose shot shows another clip: counted as before
    (a keep). Read in memory only (seen: _on_screen's cache) - no write inside a fetch -> True / False"""
    if not isinstance(x, dict) or (str(x.get("project") or "") == str(slug or "") and _num(x.get("shot")) == _num(shot)):
        return False
    e = (_reg_of(slug, seen) or {}).get(str(shot))
    return (isinstance(e, dict) and str(e.get("lib") or "") == str(item) and bool(uid) and str(e.get("lib_uid") or "") == str(uid)
            and _agrees(x, e))


def _as_entry(r):
    """a library / community row as the sources.json entry it was kept from (_agrees' entry)"""
    return {"platform": r.get("platform"), "id": r.get("src_id"), "from": r.get("src_from"), "to": r.get("src_to"),
            "url": r.get("url")}


class _Clips:
    """rows indexed by what makes two of them the SAME clip (_agrees: one YouTube window - overlapping half the shorter one -, one
    frame of a film, one picture by its url) - a row of this library and a community row hold the same clip under two ids
    (communitylib.as_row: minus the index's id). Never a picture by its dHash alone (the smart-open fix review): pictures of one
    shape - the Moon, Jupiter, a limb-darkened planet, a glow or a small disc on black - hash a bit apart (fetch.PIC_DEGEN's note),
    and a wrong twin holds a DIFFERENT picture out of the channel for 30 days (twin_recent) or behind the member's own row's bar
    (own_twin). find(row) -> the value of the first indexed row whose clip is row's, or None"""

    def __init__(self):
        self.by = {}

    def __bool__(self):
        return bool(self.by)

    @staticmethod
    def _keys(x):
        p = x.get("platform")
        if p in ("youtube", "youtube-frame"):
            return [("v", p, str(x.get("src_id")))] if x.get("src_id") else []
        return [("u", str(x.get("url")))] if x.get("url") else []

    def add(self, x, val):
        x = {k: x.get(k) for k in ("kind", "platform", "src_id", "src_from", "src_to", "url", "dhash")}
        for k in self._keys(x):
            self.by.setdefault(k, []).append((x, val))

    def find(self, r, skip=None):
        e = _as_entry(r)
        for k in self._keys(r):
            for x, val in self.by.get(k, ()):
                if (skip is None or not skip(val)) and _agrees(x, e):     # (no dHash: a picture by its url only)
                    return val
        return None


def _community_clip(slug, shot, cid, seen):
    """the clip a community row put on shot `shot` of video `slug` (its sources.json entry with "community": cid; read once a video:
    seen, _on_screen's own cache) as a row of _Clips, or None (the video gone, the shot changed since). A film's frame: its second
    is the entry's from / to (communitylib._take_pic since the smart-open fix review; an older take's 0 matches no frame)"""
    e = (_reg_of(slug, seen) or {}).get(str(shot))
    if not isinstance(e, dict) or str(e.get("community") or "") != str(cid):
        return None
    return {"kind": e.get("kind"), "platform": e.get("platform"), "src_id": e.get("id"), "src_from": e.get("from"),
            "src_to": e.get("to"), "url": e.get("url"), "dhash": None}


class _Round:
    """what one video's round needs to judge rows: its plan / context / sources.json, channel, the rows and their uses"""

    def __init__(self, slug, root=None, cx=None):
        """cx = a running fetch's own context (the redo tier: its plan, its live sources.json, its names / places / species
        readings - never read twice); None = read from the project's files (the round, fill, search)"""
        self.slug = slug
        self.root = root or os.path.join("projects", slug)
        if cx is not None:
            self.plan, self.reg, self.cx = cx.plan, cx.reg, cx
            if not hasattr(cx, "vw"):                  # (fetch's context reads no words.json: what is said over a shot)
                cx.vw = (_j(os.path.join(self.root, "words.json"), {}) or {}).get("words") or []
        else:
            self.plan = _j(os.path.join(self.root, "plan.json"), {}) or {}
            self.reg = _j(os.path.join(self.root, "sources.json"), {}) or {}
        self.job = _job(slug, self.root)
        self.chan = channel_of(self.job)
        self.niche = niche_of(slug, self.job)[0]
        if cx is None:
            self.cx = _cx(self.root, self.plan, slug, en=True)
        self.en = _en_view(self.cx)                    # (x F2: a non-English voice-over's lines read in English - never a change
        #                                                to the running fetch's own context: the tier's lines get their own)
        self.days = settings()["reuse_days"]
        self.lk = threading.Lock()                     # (the redo tier's lanes: one row once per video - picks under it)
        with contextlib.closing(_db()) as c:
            self.uid = _uid(c)
            self.rows = _rows(c)
            self.here = {}                             # item -> shots of THIS video that use it
            self.recent = {}                           # item -> (days ago, video) of a use in another video of this channel
            self.kept_at = {}                          # item -> when a review last kept a clip of it a SEARCH found (its newest
            now = time.time()                          #  "kept" use - never "kept_lib", a reuse: THE OPEN LIBRARY's freshness)
            byid, seen, shot_of, src, kept = {r["id"]: r for r in self.rows}, {}, {}, {}, {}
            self.mine, self.added = _Clips(), {}       # the rows this library can still give (their file there, not retired): a
            for r in c.execute("SELECT id, kind, platform, src_id, src_from, src_to, url, dhash, added, project, shot FROM items"):
                src[r["id"]] = dict(r)                 # community row's twin - that row is its fallback after the search (own_twin)
                self.added[r["id"]] = _num(r["added"])
                if r["id"] in byid:
                    self.mine.add(src[r["id"]], r["id"])
            for u in c.execute("SELECT * FROM uses"):
                if u["how"] == "kept":
                    kept.setdefault(u["item"], []).append((_num(u["at"]), str(u["slug"]), u["shot"]))
                if u["slug"] == slug:
                    self.here.setdefault(u["item"], set()).add(u["shot"])
                elif (self.days and (u["chan"] or "") == self.chan and u["at"] and now - u["at"] < self.days * 86400
                      and (u["how"] not in ("refused", "replaced")      # (refused by a review / replaced by a redo before any
                           or _on_screen(byid.get(u["item"]), u["item"], u["slug"], self.uid, seen))):   # review: on screen?)
                    d = (now - u["at"]) / 86400
                    if u["item"] not in self.recent or d < self.recent[u["item"]][0]:
                        self.recent[u["item"]] = (d, u["slug"])
                        shot_of[u["item"]] = u["shot"]
        for it, ks in kept.items():                    # the age: its newest "kept" use that was no REUSE of the row (_reused - an
            for t, v, sh in sorted(ks, reverse=True):  # ingest from before "kept_lib" wrote the review's kept reuses "kept" too)
                if not _reused(src.get(it), it, v, sh, self.uid, seen):
                    self.kept_at[it] = t
                    break
        # the 30-day rule across the two libraries (the smart-open review): the clips those recent uses showed - a row of this
        # library by its own window, a community row by the entry its video's sources.json holds for it (communitylib.as_row's id
        # is minus the index's id, never one of these rows) - so the SAME clip under the other id is held too (why)
        self.recent_clips = _Clips()
        for it, (d, v) in self.recent.items():
            x = src.get(it) if it > 0 else _community_clip(v, shot_of.get(it), -it, seen)
            if x:
                self.recent_clips.add(x, (d, v, it))
        self.bans, self.lines, self._tw = {}, {}, {}

    def chan_bans(self, shot):
        from studio import fetch as F
        if shot.get("id") not in self.bans:
            try:
                self.bans[shot.get("id")] = F._chan_bans(self.cx, shot)
            except Exception:                          # noqa: BLE001
                self.bans[shot.get("id")] = set()
        return self.bans[shot.get("id")]

    def why(self, shot, r):
        """why row r may not fill this shot (every filter but the score and the Claims), or None"""
        from studio import fetch as F
        want = "image" if shot.get("kind") == "image" else "video"
        if r["kind"] != want:
            return f"kind: a {r['kind']} for a {want} shot"
        q0 = (shot.get("queries") or [""])[0]
        if r.get("lic") == "standard" and self.cx.ccq(q0):
            return "licence: a standard-licence upload for a Creative-Commons-only shot"
        if r.get("lic") == "unknown" and not self.cx.any_lic:
            return "licence: an unknown-licence picture for a Creative-Commons-only request"
        if r.get("src_id") and r["src_id"] in (shot.get("avoid") or []):
            return "avoided: the review refused this upload for this shot"
        if r["id"] in (shot.get("avoid_lib") or []):
            return "avoided: the review refused this library row for this shot"
        cb = F._chan_banned(self.chan_bans(shot), r.get("channel"))
        if cb:
            return cb
        for p in shot.get("avoid_photos") or []:
            if isinstance(p, dict) and ((p.get("url") and p["url"] == r.get("url"))
                                        or (p.get("dhash") and r.get("dhash") and F.same_pic(p["dhash"], r["dhash"]))):
                return "avoided: the review refused this picture for this shot"
        if self.here.get(r["id"], set()) - {shot.get("id")}:
            return "used in this video already"
        if r["id"] in self.recent:
            d, v = self.recent[r["id"]]
            return (f"used in another video of this channel {d:.0f} day(s) ago ({v}) - not reused within {self.days} days "
                    f"(python -m studio.smartlib set reuse_days N)")
        tw = self.twin_recent(r)
        if tw is not None:                             # (the same clip under the other library's id - the smart-open review)
            d, v, it = tw
            return (f"the same clip as {'your library #' + str(it) if it > 0 else 'community #' + str(-it)}, used in another "
                    f"video of this channel {d:.0f} day(s) ago ({v}) - not reused within {self.days} days (python -m "
                    f"studio.smartlib set reuse_days N)")
        if r["kind"] == "video":
            need = float(shot.get("end", shot.get("start", 0) + 4.0)) - float(shot.get("start", 0))
            have = float(r.get("dur") or 0) or (float(r.get("src_to") or 0) - float(r.get("src_from") or 0))
            if have + 0.05 < max(F.TAKE_MIN, need * F.SHORT_TAKE):
                return f"too short ({have:.1f} s for a {need:.1f} s shot)"
        if self.plan.get("archive") and not r.get("archive"):
            return "an archive video: modern footage never fills its lines"
        return _entity_why(self.cx, self.line(shot), r)

    def line(self, shot):
        k = shot.get("id")
        if k not in self.lines:
            self.lines[k] = _Line(self.cx, shot, self.en)
        return self.lines[k]

    def age(self, r):
        """THE OPEN LIBRARY's freshness: the days since a review last kept a clip of row r that a SEARCH found - its newest "kept"
        use: the finish of the newest such video (a backfilled old video's is its own old finish) -, else when the row was added;
        None = unknown. A reuse of the row that a review kept is "kept_lib" (_put_item) and never counts: one fallback reuse never
        makes a 90-day-old row new again, and a row that went before the search and was kept still ages (the smart-open review) -
        nor does a reuse an older ingest wrote "kept" (_reused: its video's sources.json names this row on the shot)"""
        return self.age_id(r.get("id"), r.get("added"))

    def age_id(self, item, added=None):
        """age() of a row of this library by its id (a community row's twin: own_twin)"""
        t = self.kept_at.get(item) or _num(added if added is not None else self.added.get(item))
        return max(0.0, (time.time() - t) / 86400.0) if t > 0 else None

    def twin_recent(self, r):
        """the 30-day rule across the two libraries: a use in another video of this channel within reuse_days of the SAME clip
        as row r under another id (a community row of this library's own window, or the other way round - _Clips: a picture by its
        url, never a near dHash) -> (days ago, video, its item id) or None. One answer a row (the round asks it for every shot)"""
        k = r.get("id")
        if k not in self._tw:
            self._tw[k] = self.recent_clips.find(r, skip=lambda val: val[2] == k) if self.recent_clips else None
        return self._tw[k]

    def own_twin(self, r):
        """the row of THIS library that is the same clip as community row r (_Clips: its YouTube window, film frame or picture's url)
        and can still fill a shot (its file there, not retired), or None - THE OPEN LIBRARY holds that community row to this row's own
        bar, this row its fallback after the search (communitylib._ask_judge); a row whose file is gone holds back nothing"""
        k = ("own", r.get("id"))
        if k not in self._tw:
            self._tw[k] = self.mine.find(r, skip=lambda val: val == r.get("id"))
        return self._tw[k]

    def shots(self, ids=None, redo=False):
        """the shots the first fetch's round may fill: no sources.json entry yet - or a kept 'nothing found' (a resumed run's card,
        --retry-missing: stage 3.4) - video / image, never a card, a screenshot or an extinct animal's line. redo=True (a redo's own
        shots - communitylib.plan_round's redo, 2026-12-01): each of ids whatever its entry (the redo replaces the clip it has)"""
        from studio import fetch as F
        out = []
        for s in self.plan.get("shots") or []:
            e = self.reg.get(str(s.get("id")))
            if (s.get("kind") in ("video", "image") and not s.get("url") and not s.get("nofilm_name")
                    and (redo or e is None or F._nothing(e)) and (ids is None or s.get("id") in ids)):
                out.append(s)
        return out

    def score(self, shot, rows):
        """the rows' picture-check scores for this shot's words; None = no picture check on this PC. A shot with no words to match
        (no must_show, no searches) scores 0 everywhere - nothing fills it, the other shots go on"""
        from studio import gate as G
        if not rows:
            return []
        texts = G.wanted(shot, getattr(self.cx, "lang", None))   # (x F2: a non-English line's English words - never its
        if not texts:                                             # must_show in the voice-over's language)
            return [0.0] * len(rows)
        sc = _score_rows([r["emb"] for r in rows], texts)
        return None if sc is None else list(sc)


def candidates(slug, sid, root=None):
    """every library row for one shot of a video, accepted ones first (best score first): [{id, score, why, title, project}]
    - `search`'s list. No lock and no Claims (the round adds both)"""
    rd = _Round(slug, root)
    shot = next((s for s in rd.plan.get("shots") or [] if str(s.get("id")) == str(sid)), None)
    if shot is None:
        raise SystemExit(f"{slug} has no shot {sid}")
    rd.rows = _refresh_emb(rd.rows)
    out, ok = [], []
    for r in rd.rows:
        w = rd.why(shot, r)
        (ok if not w else out).append((r, w))
    sc = rd.score(shot, [r for r, _ in ok]) if ok else []
    res = []
    for (r, _), s in zip(ok, sc or [None] * len(ok)):
        res.append({"id": r["id"], "score": s, "why": None if s is not None and s >= FLOOR else
                    ("no picture check here" if s is None else f"under the {FLOOR} floor (match {s:.3f})"),
                    "title": r.get("title"), "project": r.get("project"), "near": _nears(r), "days": rd.age(r)})
    res.sort(key=lambda x: (x["why"] is not None, -(x["score"] or 0)))
    return res + [{"id": r["id"], "score": None, "why": w, "title": r.get("title"), "project": r.get("project"), "near": _nears(r)}
                  for r, w in out]


def _open_note(c):
    """`search`'s word on an accepted row under THE OPEN LIBRARY: does it fill the shot before its search (a strong, fresh match:
    strong_bar of its age) or only after it (the hard shot, the redo, review fill)?"""
    d, bar = c.get("days"), strong_bar(c.get("days"))
    when = f"last kept {d:.0f} day(s) ago" if d is not None else "its age unknown"
    if bar is not None and (c.get("score") or 0) >= bar:
        return f"  - before the search ({when}: a strong, fresh match needs {bar:.2f})"
    return ("  - after the search only (" + (f"{when}: a strong, fresh match needs {bar:.2f}" if bar is not None else
                                             f"{when}: a row kept {STALE_DAYS}+ days ago never goes before the search") + ")")


def _nears(r):
    """how many videos called this row's clip close, not exact (a Faster near miss - stored, never retires it)"""
    return sum(1 for x in r.get("refused_for") or [] if isinstance(x, dict) and x.get("near"))


def _copy_checks(rd, shot, r, path, score, face=False):
    """the first fetch's own checks on a library row's file for THIS line -> the first reason it may not fill the shot, or None.
    A clip: a source cut / dissolve / black flash in the part this shot shows (fetch.has_cut over its length + the transitions - the
    whole copy when it is shorter and slowed to fit: the row was kept for another shot, maybe a shorter one); then what the redo
    runs on a new clip (review._fetch_checks - the gate's own functions, never a copy): the title / channel / re-upload rules (an
    archive video: modern footage too), another channel's logo / watermark / captions / ticker (gate.overlay_reason: the line's own
    broadcaster's corner bug passes - gate.owner_mark, with the channel's verified mark the row kept), a slide, black / a still, the
    picture check's slide score; a picture: a logo / flat graphic by its name or pixels (a search's picture - never a subject photo
    nor a frame of a film, as in the fetch), a mark, a slide. The line's words are THIS line's (the subject + what is said over it +
    its must_show, never a search's): a mark or a logo kept for a line about screens / logos (gate.DOC_WORDS / LOGO_LINE) never
    reaches an ordinary line. face=True (THE HARD SHOT, 2026-12-01): a clip also gets the fetch's face check right after its cut
    check (fetch.has_talking_head - every downloaded clip's): the one shot outside the niche lock carries every check a new clip gets"""
    from studio import fetch as F, gate as G, review as RV
    cx, plan = rd.cx, rd.plan
    if r["kind"] == "video":
        need = float(shot.get("end", float(shot.get("start", 0)) + 4.0)) - float(shot.get("start", 0))
        view = need + VIEW_IN + VIEW_OUT
        have = _num(r.get("dur"))
        if F.has_cut(path, min(have, view) if have > 0 else view):
            return f"a source cut / black flash in the part this shot shows (its first {min(have, view) if have > 0 else view:.1f} s)"
        if face and F.has_talking_head(path):
            return "a talking head (the fetch's face check)"
    e = json.loads(r.get("entry") or "{}")
    e.update(platform=r.get("platform"), kind=r["kind"], title=r.get("title") or e.get("title"),
             channel=r.get("channel") or e.get("channel"), url=r.get("url") or e.get("url"))
    if r.get("platform") == "youtube-frame":
        e["pool"] = True                               # (a frame of a film is no search's picture: fetch logo-tests those only)
    said = _said(cx, shot)
    # (the rebase onto main, mwi43ab8: a gate.LineWords - the text-screen test reads what is said over the shot ALONE, never the
    # subject: "online gambling" kept text screens on every line; review._redo_check builds it the same way. The stock-site title
    # rule comes in through title_reason by itself)
    line = G.LineWords(" ".join([str(plan.get("subject") or ""), said, str(shot.get("must_show") or "")]),
                       said or str(shot.get("text") or ""))
    okw = {}
    if r.get("platform") == "youtube" and not getattr(cx, "com", False):
        with contextlib.suppress(Exception):
            own = G.owner_mark(F._owner_text(cx, shot), r.get("title"), r.get("channel"), e.get("verified"))
            okw = {"owner": own} if own else {}
    return RV._fetch_checks(path, e, line, score, bool(plan.get("archive")), **okw)


def _take(rd, claims, s, r, v, media, say, prefix="[fetch]", prepare=None, face=False):
    """row r (picture-check score v) for shot s, through every rule a download meets: Claims (a YouTube window once, MAX_USES,
    MIN_GAP_S; a picture inside a clip's black bars once), the first fetch's own checks with THIS line's words (_copy_checks - no
    copy is made for a row they refuse), a picture once by url + dHash (Claims.photo - claimed on the library's own file, the same
    pixels, BEFORE any copy: in review fill / hardmiss media/shot_<id>.<ext> is the shot's own current file, and a refused claim
    after the copy had overwritten it, then deleted it - the shot "kept its old clip" with no file; the 11-16 review), then the copy
    as media/shot_<id>.<ext> -> its sources.json entry (the original upload's + "lib": the row; a subject photo or a film's frame
    also "pool": true - review._fetch_checks never logo-tests those, as the fetch) or None. Never removes a file it did not make.
    The use is the caller's to record. prepare(rel) runs right before the copy lands (review fill: whoever else plays
    media/shot_<id>.<ext> gets its own copy first). face: _copy_checks' (THE HARD SHOT's)"""
    from studio import fetch as F
    sid = s.get("id")
    tok = None
    if r.get("platform") == "youtube" and r.get("src_id"):
        a, b = float(r.get("src_from") or 0), float(r.get("src_to") or 0)
        tok = claims.reserve(str(sid), r["src_id"], float(r.get("total") or 600), a, max(0.1, b - a), float(s.get("start", 0)))
        if tok is None:
            return None                                # (a window / video this video holds already: MAX_USES, MIN_GAP_S)
    pics = F._hex_pics(r.get("pics"))
    if pics and claims.pic_seen(pics):
        claims.release(tok)
        return None
    src = _p(*str(r["file"]).split("/"))
    try:                                               # the fetch's own checks with THIS line's words, on the row's file
        bad = _copy_checks(rd, s, r, src, v, face=face)
    except Exception as ex:                            # noqa: BLE001 - a check that cannot run never lets a row through
        bad = f"its checks could not run ({type(ex).__name__}: {str(ex)[:60]})"
    if bad:
        claims.release(tok)
        say(f"{prefix} shot {sid}: your library #{r['id']} left out - {str(bad)[:110]}")
        return None
    if r["kind"] == "image" and not claims.photo(r.get("url") or f"lib:{r['id']}", src):
        claims.release(tok)
        return None                                    # (the same picture is on screen already - nothing of the shot's touched)
    ext = os.path.splitext(src)[1].lower() or (".mp4" if r["kind"] == "video" else ".jpg")
    dest = F._shot_file(media, sid, ext)               # (2026-12-01: a refused clip another program still holds keeps the shot's
    rel = F._media_rel(dest)                           #  name - the copy goes to the next free one: fetch._shot_file)
    tmp = dest + f".{os.getpid()}.{threading.get_ident()}.lib"
    try:
        shutil.copyfile(src, tmp)
        if prepare:
            prepare(rel)
        F._swap(tmp, dest)                             # (2026-12-01: a shot file another program holds - a redo shot's old clip
    except OSError:                                    #  playing in the Editor window - retried for fetch.LOCK_WAIT_S, then given up)
        claims.release(tok)                            # (the picture stays claimed: at worst no later shot shows it - never twice)
        F._rm(tmp)                                     # (only the copy this call made: the shot's own file stays as it was)
        return None
    if tok:
        claims.commit(tok, float(r.get("src_from") or 0), float(r.get("src_to") or 0))
    claims.pic_add(pics)
    ent = json.loads(r.get("entry") or "{}")
    # a subject photo / a film's frame stays one for the checks after this one (review._redo_check's soft branch: _fetch_checks
    # never logo-tests those - a plane against a clear sky is "flat"; the 11-16 review). "query" stays "library": an original
    # "hand-cut" would make review._route send the shot to `rushes` and clean_cuts treat it as this video's own hand pick
    pool = r["kind"] == "image" and (ent.get("query") == "subject photos" or bool(ent.get("pool"))
                                     or r.get("platform") == "youtube-frame")
    ent.pop("verified", None)                          # (the library's own note for the round's checks)
    ent.pop("pool", None)                              # (never another video's pool file name)
    ent.update(file=rel, kind=r["kind"], query="library", match=v, lib=r["id"], lib_uid=getattr(rd, "uid", None),
               lib_from=r.get("project"))
    if pool:
        ent["pool"] = True
    return ent


def _best(rd, s, extra=None):
    """the rows that may fill shot s, best first: [(score, row)] at FLOOR or more - every filter of the round (why), then ONE
    picture-check product for the shot; extra(row, score) -> False drops one more (the redo's bar). None = no picture check here"""
    ok = [r for r in rd.rows if not rd.why(s, r)]
    if not ok:
        return []
    sc = rd.score(s, ok)
    if sc is None:
        return None
    out = [(v, r) for r, v in zip(ok, sc) if v is not None and v >= FLOOR and (extra is None or extra(r, v))]
    out.sort(key=lambda x: (-x[0], x[1]["id"]))
    return out


def fetch_round(slug, say=None, ids=None):
    """the library round of a video's FIRST fetch (studio.fetch, before any lane starts) - the module text says what it does.
    -> the shot ids it filled ([] when locked, off, empty or nothing fits)"""
    say = say or _say
    t0 = time.time()                                     # (its seconds from its very start: the library's own read counts too)
    root = os.path.join("projects", slug)                # (as studio.fetch: projects/ of the folder it runs in)
    if os.path.normcase(os.path.abspath(root)) != os.path.normcase(os.path.abspath(os.path.join(PROJ, slug))):
        return []                                        # (a project outside this library's projects/ - a test's: never mixed)
    plan, job = _j(os.path.join(root, "plan.json"), {}) or {}, _job(slug, root)
    ok, why = reuse_ok(slug, job, plan)
    if not ok:
        if why:                                        # (2b.6: a GTA 6 / commentary / no-reuse video hears nothing of it)
            say(f"[fetch] your library: {why}")
        return []
    strong = open_lib()                                # THE OPEN LIBRARY: a row before the search only at a strong, fresh match -
    sw = "the open library" + ("" if "not set - OPEN_DEFAULT" in open_where() else " (RONA_SMARTLIB_OPEN)")   # the round's last
    #   line names the switch only where this PC set it (a tester's run: its fetch log's proof it ran open) - plain words for a member
    if not os.path.isfile(_p("index.db")) and strong:
        say(f"[fetch] your library: {sw} - empty on this PC yet: every shot searches as before")
    if not os.path.isfile(_p("index.db")):
        return []
    rd = _Round(slug, root)
    todo = rd.shots(ids)
    if not rd.rows or not todo:
        if strong:
            say(f"[fetch] your library: {sw} - " + ("no clip with its file in it yet" if not rd.rows else "no shot left for it")
                + ": every shot searches as before")
        return []
    rd.rows, wait = _current(rd.rows)
    if wait:
        say(f"[fetch] your library: {wait} row(s) wait for their picture check (the next finished video's background step - or "
            f"python -m studio.smartlib embed) - the others are used now")
    pairs, later = [], {}                          # (rank, score, shot, row, bar); later = shot id -> (score, row, bar) of its best
    for s in todo:                                 # row: the shots left to the search (their rows weaker or older than a strong,
        got = _best(rd, s)                         # fresh match)
        if got is None:
            say("[fetch] your library: no picture check on this PC - the library round needs it (every shot searches as before)")
            return []
        if not strong:
            pairs += [(v, v, s, r, None) for v, r in got]
            continue
        fit = []                                   # (ranked by the score minus its age term: a fresher row beats an older one
        for v, r in got:                           #  that scores a little higher)
            bar = strong_bar(rd.age(r))
            if bar is not None and v >= bar:
                fit.append((round(v - (bar - STRONG), 4), v, s, r, bar))
        if got and not fit:
            later[s.get("id")] = (got[0][0], got[0][1], strong_bar(rd.age(got[0][1])))
        pairs += fit
    # where a shot the open library leaves to the search goes next: the community library's own round (other members' rows first
    # - on a PC with no download proxy for every shot it has rows for, the owner's 2026-11-30 decision), then today's search
    nxt = ("go on to the community library and a fresh search first" if strong and _community_on() else "are searched fresh first")
    for k, (v, r, bar) in later.items():           # (the timed run: each shot the bar sent to the search, its best row's score,
        d = rd.age(r)                              #  age and bar - how many good rows the bar skipped)
        say(f"[fetch] shot {k}: your library #{r['id']} waits (match {v:.3f}, "
            + (f"last kept {d:.0f} day(s) ago" if d is not None else "its age unknown")
            + (f" - a strong, fresh match needs {bar:.2f}" if bar is not None else
               f" - a row kept {STALE_DAYS}+ days ago never goes before its search")
            + "): this shot " + ("goes on to the community library and a fresh search" if "community" in nxt else "is searched fresh")
            + " first, your library its fallback after the search")
    fit_ids = {p[2].get("id") for p in pairs}
    done, changed, checked = set(), {}, set()

    def rest():
        """what the round did not fill, in words: the shots it left to the search (the open library), the shots whose rows a check
        left out (each its own line above: a cut, a mark, a slide ... - or the run's Claims: a window / picture this video holds)
        and the ones whose row another shot of this video took (one row once a video)"""
        out, kind = [], "strong, fresh " if strong else ""
        if strong and later:
            out.append(f"{len(later)} other shot(s) with a weaker or older row {nxt}, your library their fallback after the search")
        chk = checked - done
        if chk:
            out.append(f"{len(chk)} shot(s) whose {kind}row a check left out (its line above) search as before")
        took = fit_ids - done - checked
        if took:
            out.append(f"{len(took)} shot(s) whose {kind}row another shot of this video took search as before")
        return "; ".join(out)

    def nothing():
        r_ = rest()
        if fit_ids:
            return f"[fetch] your library: none of its rows passed for these {len(todo)} shots - {r_}" + (
                f" - {sw} ({time.time() - t0:.0f} s)" if strong else "")
        if strong and later:
            return (f"[fetch] your library: no strong, fresh match for these {len(todo)} shots - {r_} - {sw} "
                    f"({time.time() - t0:.0f} s)")
        return (f"[fetch] your library: nothing in it fits these {len(todo)} shots - every shot searches as before"
                + (f" - {sw} ({time.time() - t0:.0f} s)" if strong else ""))
    if not pairs:
        say(nothing())
        return []
    from studio import fetch as F, srcjson as SJ
    order = {s.get("id"): i for i, s in enumerate(plan.get("shots") or [])}
    pairs.sort(key=lambda x: (-x[0], order.get(x[2].get("id"), 0), x[3]["id"]))
    claims = F.Claims(rd.reg, {str(s.get("id")): s.get("start", 0) for s in rd.plan.get("shots") or []}, root=root)
    media = os.path.join(root, "media")
    os.makedirs(media, exist_ok=True)
    used = set()
    for _, v, s, r, bar in pairs:
        sid = s.get("id")
        if sid in done or r["id"] in used:
            continue
        ent = _take(rd, claims, s, r, v, media, say)
        if ent is None:
            checked.add(sid)                           # (a check or the run's Claims left this row out for this shot)
            continue
        changed[str(sid)] = ent
        done.add(sid)
        used.add(r["id"])
        say(f"[fetch] shot {sid}: your library #{r['id']} '{str(r.get('title') or '')[:60]}' (match {v:.3f}"
            + (f", last kept {rd.age(r) or 0:.0f} day(s) ago - a strong, fresh match needs {bar:.2f}" if bar is not None else "")
            + ")")
    if not changed:
        say(nothing())
        return []
    out = SJ.merge(os.path.join(root, "sources.json"), changed, [str(s.get("id")) for s in plan.get("shots") or []], keep=True)
    if out is None:                                    # (Windows kept the file: fetch._setup takes the kept merge back in)
        say("[fetch] your library: sources.json was busy - the fetch takes the library shots in from its saved copy")
    now = time.time()
    for k, ent in changed.items():
        with contextlib.suppress(Exception):
            add_use(ent["lib"], slug, rd.chan, rd.niche, int(k), now, "picked")
    ids_ = sorted(int(k) for k in changed)
    r_ = rest()
    say(f"[fetch] your library: {len(ids_)} of {len(rd.plan.get('shots') or [])} shots (no search, no download): "
        f"{','.join(map(str, ids_))} - the review looks at them like any other shot"
        + (f"; {sw}: only a strong, fresh match fills a shot before its search" + (f" - {r_}" if r_ else "")
           + f" ({time.time() - t0:.0f} s)" if strong else (f"; {r_}" if r_ else "")))
    return ids_


def _community_on():
    """the community library is asked on this PC (communitylib.active: released, no kill switch) - False when it cannot be told"""
    try:
        from studio import communitylib as CL
        return bool(CL.active())
    except Exception:                                  # noqa: BLE001
        return False


# ---------------------------------------------------------------- stage 3: the redo tier, fill
class Tier:
    """the library inside a REDO fetch (studio.fetch._setup makes ONE per redo / assembly-line run - None while reuse_ok says no):
    a redo shot asks it before any search (fetch._do_shot, after its subject film / the empty shot's pool photo). Its bar: a SOFT
    miss takes a row only when it beats its old clip for the shot's words (not gate.soft_worse against fetch._old_match - the test
    review._redo_check runs after the run), a hard miss or an empty shot at FLOOR. The run's own Claims (safe across lanes), one
    row once per video (the uses table + this run's picks, under a lock). The review's 2nd look judges a pick like any new clip"""

    def __init__(self, cx):
        self.rd = _Round(cx.slug, cx.root, cx=cx)
        self.fresh = False                             # (the rows' embeddings are checked once, at the first shot that asks)
        self.n = 0
        self.open = open_lib()                         # (THE OPEN LIBRARY's switch, read once a run)

    def pick(self, cx, si, shot, say, prev=None, hard=False):
        """-> the shot's sources.json entry from the library, or None (the shot searches as before). hard = after the shot's own
        search (studio.fetch: THE HARD SHOT's _hard_lib - its search, its photo step and every other fallback found nothing - and
        THE OPEN LIBRARY's _lib_after, before the closest clip): the rows as for any shot (the round's filters, the 30-day rule,
        the entity rule, FLOOR, Claims; a soft miss its old clip's bar) plus the fetch's face check (_copy_checks face), the entry
        marked "lib_hard"; its line is the fetch's own. Not hard under THE OPEN LIBRARY (the redo tier, BEFORE the redo's search):
        only a strong, fresh match (strong_bar of its age, as the first fetch's round) - a weaker or older row waits for the redo's
        new search and comes back after it (_lib_after) - one line says so"""
        from studio import fetch as F, gate as G
        rd = self.rd
        if shot.get("kind") not in ("video", "image") or shot.get("url") or shot.get("nofilm_name") or not rd.rows:
            return None
        if not self.fresh:
            with rd.lk:
                if not self.fresh:
                    rd.rows, self.fresh = _current(rd.rows)[0], True
        bar, om = None, None
        if prev and shot.get("miss") == "soft":        # a soft miss: only a row that shows the line better than its old clip
            om = F._old_match(prev, shot, getattr(cx, "lang", None))   # (x F2: both scored for the same words - _Round.score's)
            bar = (lambda r, v: not G.soft_worse(v, om)) if om is not None else (lambda r, v: False)
        gate_ = not hard and self.open                 # (the open library before a redo's search: the round's own gate)
        try:
            got = _best(rd, shot, bar)
        except Exception as ex:                        # noqa: BLE001 - never what stops a shot: it searches as before
            say(f"your library: skipped ({type(ex).__name__}: {str(ex)[:80]})")
            return None
        if gate_ and got:
            fit = [(v, r) for v, r in got if (lambda b: b is not None and v >= b)(strong_bar(rd.age(r)))]
            if not fit:
                v, r = got[0]
                d, b = rd.age(r), strong_bar(rd.age(r))
                say(f"your library #{r['id']} waits (match {v:.3f}, " + (f"last kept {d:.0f} day(s) ago" if d is not None else
                                                                          "its age unknown")
                    + (f" - a strong, fresh match needs {b:.2f}" if b is not None else
                       f" - a row kept {STALE_DAYS}+ days ago never goes before its search")
                    + "): this redo shot is searched fresh first, your library its fallback after the search (the open library)")
            got = sorted(fit, key=lambda x: (-(x[0] - (strong_bar(rd.age(x[1])) - STRONG)), x[1]["id"]))
        for v, r in (got or [])[:12]:
            with rd.lk:                                # (lanes: one row once per video - claimed before its checks)
                if rd.here.get(r["id"], set()) - {shot.get("id")}:
                    continue
                rd.here.setdefault(r["id"], set()).add(shot.get("id"))
            ent = _take(rd, cx.claims, shot, r, v, cx.media, lambda m: say(m.split(": ", 1)[-1]), face=hard)
            if ent is None:
                with rd.lk:
                    rd.here.get(r["id"], set()).discard(shot.get("id"))
                continue
            with contextlib.suppress(Exception):
                add_use(r["id"], cx.slug, rd.chan, rd.niche, int(shot["id"]), None, "picked")
            self.n += 1
            if hard:
                ent["lib_hard"] = True                 # (a stand-in like a photo: fetch._stand_in, --retry-skipped, fetch._weak)
                return ent
            say(f"your library #{r['id']} '{str(r.get('title') or '')[:60]}' (match {v:.3f}"
                + (f", its old clip {om:.3f}" if om is not None else "")
                + (f", last kept {rd.age(r) or 0:.0f} day(s) ago - a strong, fresh match needs {strong_bar(rd.age(r)) or 1:.2f}"
                   if gate_ else "") + ") - no search, no download")
            return ent
        return None

    def age_of(self, item):
        """the days since a review last kept a clip of library row `item` that a search found (_Round.age_id) - the fetch's line"""
        return self.rd.age_id(item)


def tier(cx, hard=False, have=None):
    """the redo tier for a fetch run (studio.fetch._setup) -> a Tier, or None: reuse_ok says no (the release switch, the niche lock,
    smart_reuse, the video's licence mode - one line says why), no library, or a project outside this library's projects/.
    hard=True: THE HARD SHOT's (studio.fetch._hard_tier) - reuse_ok(hard=True), and quiet when it says no (the first fetch's round /
    the redo tier said it already). have = a tier this run made already (the hard shot's): once this gate passes it is the run's
    tier too - one tier a run, never two maps of the rows this video uses"""
    slug = cx.slug
    root = os.path.join("projects", slug)
    if os.path.normcase(os.path.abspath(root)) != os.path.normcase(os.path.abspath(os.path.join(PROJ, slug))):
        return None
    ok, why = reuse_ok(slug, plan=cx.plan, hard=hard)
    if not ok:
        if why and not hard:                           # (made in a lane's thread: _say = netproxy.say's whole line)
            _say(f"[fetch] your library: {why}")
        return None
    if have is not None:
        return have
    if not os.path.isfile(_p("index.db")):
        return None
    t = Tier(cx)
    return t if t.rd.rows else None


class Fill:
    """the library inside review fill / hardmiss (stage 3.5): a target the job's own clips could not place asks it before it keeps
    its old clip or stays a card. ONE per fill run: the round's filters + FLOOR + _copy_checks, one Claims made from the fill's
    sources.json, one use per row per video, the row's source video counting toward fill's SRC_CAP, never the clip of the shot
    before. reuse_ok False (the release switch, the niche lock ...): ok False - pick gives nothing"""

    def __init__(self, slug, root, plan, reg):
        self.slug, self.root, self.reg, self.rd, self.claims = slug, root, reg, None, None
        self.ok, self.why = False, ""
        try:
            if os.path.normcase(os.path.abspath(root)) != os.path.normcase(os.path.abspath(os.path.join(PROJ, slug))):
                return
            self.ok, self.why = reuse_ok(slug, plan=plan)
            if not self.ok or not os.path.isfile(_p("index.db")):
                self.ok = False
                return
            from studio import fetch as F
            self.rd = _Round(slug, root)
            self.rd.plan, self.rd.reg = plan, reg      # (fill's own: the plan / sources.json it is rewriting)
            self.rd.rows = _current(self.rd.rows)[0] if self.rd.rows else []
            self.ok = bool(self.rd.rows)
            self.claims = F.Claims(reg, {str(s.get("id")): s.get("start", 0) for s in plan.get("shots") or []}, root=root)
        except Exception as ex:                        # noqa: BLE001 - never what stops fill: its clips decide as before
            self.ok, self.why = False, f"skipped ({type(ex).__name__}: {str(ex)[:80]})"

    def pick(self, s, dur, before=None, cap=None, prepare=None):
        """shot s (its plan entry; dur = its length on screen) -> (its sources.json entry, the source video's key) or None. before =
        the shot before's entry (never its clip); cap(video key) -> False = that source video is on SRC_CAP shots already"""
        if not self.ok:
            return None
        rd = self.rd
        shot = dict(s, end=float(s.get("start", 0)) + float(dur))
        try:
            got = _best(rd, shot)
        except Exception as ex:                        # noqa: BLE001
            print(f"[fill] your library: skipped for shot {s.get('id')} ({type(ex).__name__}: {str(ex)[:80]})")
            return None
        b = before or {}
        for v, r in got or []:
            key = r.get("src_id") or r.get("url") or f"lib:{r['id']}"
            if cap is not None and not cap(key):
                continue                               # (SRC_CAP: that source video is on screen enough)
            if ((b.get("lib") == r["id"] and b.get("lib_uid") == rd.uid)
                    or (r.get("src_id") and b.get("platform") == r.get("platform") and b.get("id") == r["src_id"])):
                continue                               # (never the clip of the shot before)
            if rd.here.get(r["id"], set()) - {s.get("id")}:
                continue
            ent = _take(rd, self.claims, shot, r, v, os.path.join(self.root, "media"), print, "[fill]", prepare)
            if ent is None:
                continue
            rd.here.setdefault(r["id"], set()).add(s.get("id"))
            with contextlib.suppress(Exception):
                add_use(r["id"], self.slug, rd.chan, rd.niche, int(s["id"]), None, "picked")
            return ent, key
        return None


def _lib_row(e):
    """the library row a sources.json entry came from ("lib"), read-only (never a write, never an index.db made by asking): only
    this library's row (its lib_uid) -> the row (its "about" read as the round reads it), or None when it cannot be read (no
    library, another library's row, a row gone)"""
    try:
        rid = int(e.get("lib"))
    except (TypeError, ValueError):
        return None
    p = _p("index.db")
    if not os.path.isfile(p):
        return None
    try:
        import pathlib
        c = sqlite3.connect(pathlib.Path(os.path.abspath(p)).as_uri() + "?mode=ro", uri=True, timeout=10)
    except sqlite3.Error:
        return None
    try:
        c.row_factory = sqlite3.Row
        u = c.execute("SELECT v FROM meta WHERE k='lib_uid'").fetchone()
        if u is None or str(e.get("lib_uid") or "") != str(u["v"]):
            return None
        r = c.execute("SELECT * FROM items WHERE id=?", (rid,)).fetchone()
        if r is None:
            return None
        r = dict(r)
    except sqlite3.Error:
        return None
    finally:
        c.close()
    for k in ("names", "places", "species", "pics", "refused_for"):
        try:
            r[k] = json.loads(r.get(k) or "[]")
        except ValueError:
            r[k] = []
    if r.get("about") is None:
        r["about"] = _about_lazy(r)
    return r


class PoolLock:
    """the entry / subject lock for review fill's OWN pool - the video's clips it lends to other shots (stage 6, round 2: the 11-16
    verifier found fill lending another entry's boat, for every member - run A's shot 47, a Turmoil line, got shot 12's "Arksen 85
    on technical sea trials", shot 45 (Dirona) the Arksen 85's "Inside the 89ft Yacht"; run B's shot 1 the RAGNAR clip, shots 11 /
    47 the library's Arksen 85 clips of shots 6 / 12). On in a top list only (a video about one subject lends its own clips under
    fill's on-topic title rule, as before: its clips were all searched for that subject). why(lender, target) -> the reason the
    lender's clip may not fill the target, or None - LIVE for every member (never behind the Smart finder's lock), so its rule is
    fill's own SOFT one (_live_why - Rona, 2026-11-17: "1 softer", "not everyone is doing boats"; the library's whole rule cut the
    boat re-test's fill from 45 shots with a donor to 22): refused only a clip that names, or was kept for, a specific thing of
    the line's class that is not the line's own - the entry lock on what the clip SHOWS (shows() with its upload's title, the
    lender's must_show / names / places / words and the lender's entry), the uploader's own thing (the re-test lent shot 17's
    "Arctic Ocean Crossing - 550 miles Offshore | Sailing Florence Ep.215" - the yacht Florence's own vlog - to shot 25, another
    Northabout line), another model, another species; an unknown / generic one of the class, scenery and a place the clip does
    not name pass. A clip the library gave (sources.json "lib"): its library row's own words (where it came from - never the line
    this video put it on). A reading that fails keeps the entries' rule alone (a clip of another entry never - a shot of no entry
    only a clip of no entry)"""

    def __init__(self, slug, root, plan, reg):
        plan = plan or {}
        self.on = bool(plan.get("list"))
        self.reg, self.rows, self.ln, self.cx = reg, {}, {}, None
        if not self.on:
            return
        import copy as _copy
        self.plan = _copy.deepcopy(plan)               # (_cx gives each shot its "end": never fill's own plan, written after)
        self.by = {s.get("id"): s for s in self.plan.get("shots") or [] if isinstance(s, dict)}
        with contextlib.suppress(Exception):           # noqa: BLE001 - (no context: the entries' rule alone)
            self.cx = _cx(root, self.plan, slug)

    def _row(self, lender):
        """the lender's clip as a library row reads: its upload's title / channel and its shot's line as the library keeps a line
        (_shot_meta: fetch's own readings - its must_show, names, places, species, words, entry); a clip the library gave: its
        library row (_lib_row)"""
        s, e = self.by.get(lender) or {}, self.reg.get(str(lender)) or {}
        if e.get("lib"):
            r = _lib_row(e)
            if r is not None:
                return r
        r = _shot_meta(self.cx, s)
        r.update(id=f"pool:{lender}", title=e.get("title"), channel=e.get("channel") or e.get("author"),
                 platform=e.get("platform"), src_id=e.get("id"), url=e.get("url"))
        return r

    def _plain(self, lender, target):
        if not self.plan.get("list"):
            return None
        st = _cx_stale(self.cx) if self.cx is not None else set()
        a, b = (about_of(self.plan, self.by.get(x) or {}, st) for x in (lender, target))
        return None if a == b else (f"another entry's clip: shot {lender}'s is about {a or 'no entry'}, this shot about "
                                    f"{b or 'no entry'}")

    def why(self, lender, target):
        if not self.on:
            return None
        if self.cx is None or target not in self.by:
            return self._plain(lender, target)
        try:
            r = self.rows.get(lender)
            if r is None:
                r = self.rows[lender] = self._row(lender)
            ln = self.ln.get(target)
            if ln is None:
                ln = self.ln[target] = _Line(self.cx, self.by[target])
            return _live_why(self.cx, ln, r, _ev(r), "the clip")   # (fill's soft rule - never the library's _entity_why)
        except Exception:                              # noqa: BLE001 - never what stops fill: the entries' rule alone
            return self._plain(lender, target)


# ---------------------------------------------------------------- the command line
def _size(n):
    return f"{n / 1e9:.2f} GB" if n >= 1e8 else f"{n / 1e6:.1f} MB"


# ---------------------------------------------------------------- stage 4: the disk cap, the cleanup, the page's numbers
def _unlink(path):
    os.remove(path)                                    # (the selftest's open-file stand-in replaces it)


def _lib_bytes(c):
    """the bytes of the library's files that are there now (a file-less row counts none)"""
    n = 0
    for r in c.execute("SELECT file, bytes FROM items WHERE file IS NOT NULL"):
        if os.path.isfile(_p(*str(r["file"]).split("/"))):
            n += r["bytes"] or 0
    return n


def _disk_free(path):
    p = os.path.abspath(path)
    while p and not os.path.exists(p) and os.path.dirname(p) != p:
        p = os.path.dirname(p)
    return shutil.disk_usage(p).free


def cap_bytes(have=None):
    """(the cap in bytes, the library's bytes now): the member's cap_gb or CAP_GB (20 GB), never more than CAP_SHARE (10 %) of
    the free disk + the library's own bytes (Rona's answer 2: "20 GB or 10 % of free disk, whichever is smaller" - counting the
    library's own bytes keeps the cap from shrinking as the library grows; the builder's reading, reversible)"""
    if have is None:
        have = 0
        if os.path.isfile(_p("index.db")):
            with contextlib.closing(_db()) as c:
                have = _lib_bytes(c)
    cg = settings()["cap_gb"]
    gb = CAP_GB if cg is None else cg                  # (0 = the member's "keep no file" - never auto: `or` made it 20 GB)
    try:
        free = _disk_free(LIB)
    except OSError:
        free = 0
    return int(min(gb * 1e9, CAP_SHARE * (free + have))), have


def trim(say=None, cap=None, now=None):
    """the library down to its cap (cap_bytes): files go in this order - retired rows, then the oldest last use, then the oldest
    added - never one picked in the last PICK_HOLD_S (48 h: a fetch or a review may still copy it) nor one Windows holds open
    (skipped). The ROW stays (file NULL, bytes 0: its embedding, entry, credit and window are kept - Rona's "keep file-less
    rows"; the next video that keeps the same moment / picture brings the file back). Under the writer lock one item at a time.
    -> {removed, freed, bytes, cap, skipped}"""
    say = say or _say
    out = {"removed": 0, "freed": 0, "bytes": 0, "cap": 0, "skipped": 0}
    if not os.path.isfile(_p("index.db")):
        return out
    with contextlib.closing(_db()) as c:
        have = _lib_bytes(c)
        now = time.time() if now is None else float(now)
        held = {r["item"] for r in c.execute("SELECT item FROM uses WHERE how='picked' AND at > ?", (now - PICK_HOLD_S,))}
        rows = [dict(r) for r in c.execute("SELECT id, file, bytes, retired, last_used, added FROM items WHERE file IS NOT NULL")]
    cap = cap_bytes(have)[0] if cap is None else int(cap)
    out.update(bytes=have, cap=cap)
    if have <= cap:
        return out
    rows.sort(key=lambda r: (0 if r["retired"] else 1, r["last_used"] or r["added"] or 0, r["added"] or 0, r["id"]))
    for r in rows:
        if have <= cap:
            break
        if r["id"] in held:
            continue
        with _writer(), _conn() as c:
            cur = c.execute("SELECT file, bytes FROM items WHERE id=?", (r["id"],)).fetchone()
            if not cur or not cur["file"]:
                continue
            f = _p(*str(cur["file"]).split("/"))
            there = os.path.isfile(f)
            try:
                if there:
                    _unlink(f)
            except OSError:                            # (Windows holds it open - a player, a copy in flight: skipped)
                out["skipped"] += 1
                continue
            c.execute("UPDATE items SET file=NULL, bytes=0 WHERE id=?", (r["id"],))
        if there:
            have -= cur["bytes"] or 0
            out["freed"] += cur["bytes"] or 0
            out["removed"] += 1
    out["bytes"] = have
    if out["removed"] or out["skipped"]:
        say(f"[library] trimmed to its cap ({_size(cap)}): {out['removed']} file(s) out, {_size(out['freed'])} freed - their rows "
            f"stay (the next video that keeps one brings its file back)"
            + (f"; {out['skipped']} file(s) in use were skipped" if out["skipped"] else ""))
    return out


def summary():
    """the page's numbers (app/smartlib_api.py): the switches, items / clips / pictures / bytes / cap / file-less / retired, the
    settings, every niche's X/10 and the finished videos that name no niche"""
    have = os.path.isfile(_p("index.db"))
    n = clips = pics = size = vids = gone = ret = 0
    if have:
        with contextlib.closing(_db()) as c:
            for r in c.execute("SELECT kind, file, bytes, retired FROM items"):
                n += 1
                clips += r["kind"] == "video"
                pics += r["kind"] == "image"
                ret += bool(r["retired"])
                if r["file"] and os.path.isfile(_p(*str(r["file"]).split("/"))):
                    size += r["bytes"] or 0
                else:
                    gone += 1                          # (no file: counted, never its bytes)
            vids = c.execute("SELECT COUNT(*) FROM projects").fetchone()[0]
    cap = cap_bytes(size)[0]
    seen, none = {}, []
    for s, job, _ in finished_videos():
        k, lab = niche_of(s, job)
        if k:
            seen.setdefault(k, lab)
        else:
            none.append(s)
    if have:
        with contextlib.closing(_db()) as c:
            for r in c.execute("SELECT DISTINCT niche, label FROM projects WHERE niche IS NOT NULL AND niche != ''"):
                seen.setdefault(r["niche"], r["label"] or r["niche"])
    nl = []
    for k, lab in sorted(seen.items(), key=lambda x: str(x[1]).lower()):
        ls = lock_status(niche=k)
        nl.append({"niche": k, "label": lab, "count": ls["count"], "need": ls["need"], "unlocked": ls["unlocked"]})
    return {"unlocked": unlocked(), "growing": growing(), "items": n, "clips": clips, "pictures": pics, "bytes": size, "cap": cap,
            "gone": gone, "retired": ret, "videos": vids, "settings": settings(), "need": need(), "niches": nl, "unnamed": none,
            "community": _community_state(), "open": open_lib()}   # (open: THE OPEN LIBRARY - the page says "from your first
    #                                                                   video", never X/10)


def _community_state():
    """HOME's Smart finder card (review D4 / D13): the community library on (released, not switched off), the member's share
    switch, and whether they made their choice on its one-time notice (Keep sharing / Turn off - their kept clips are sent only after
    "Keep sharing", re-review 4)"""
    try:
        from studio import communitylib as CL
        return {"on": CL.active(), "share": CL.sharing(), "told": CL.told()}
    except Exception:                                  # noqa: BLE001
        return {"on": False, "share": False, "told": False}


def status(slug=None, say=None):
    say = say or _say
    if slug:
        ls = lock_status(slug)
        on_ = "on" if ls["reuse"] else "OFF (python -m studio.smartlib set smart_reuse on)"
        say(f"{slug}: " + (f"niche '{ls['label']}' - " if ls["niche"] else "") + f"{ls['line']} - " + (
            f"Smart finder is {OFF.split(' - ')[0]}: no reuse, and the library does not grow" if killed() else
            (f"the open library (RONA_SMARTLIB_OPEN): reusing your earlier clips is {on_} - a row fills a shot before its search only "
             f"at a strong, fresh match, every other shot "
             + ("goes on to the community library and a fresh search first" if _community_on() else "is searched fresh first")
             + ", your library its fallback after the search" if ls.get("open") else
             "unlocked: reusing your earlier clips is " + on_ if ls["unlocked"] else f"locked until {ls['need']}")
            if unlocked() else COMING.split(" - ")[0])
            + ("" if growing() or killed() else " (the library does not grow yet either)"))
        return ls
    sm = summary()
    st = sm["settings"]
    cg = st["cap_gb"]
    cgb = CAP_GB if cg is None else cg
    say(f"Smart finder library ({os.path.relpath(LIB, ROOT) if LIB.startswith(ROOT) else LIB}, this PC only): {sm['items']} items "
        f"({sm['clips']} clips, {sm['pictures']} pictures"
        + (f"; {sm['gone']} without their file - the next video that keeps one brings its file back" if sm["gone"] else "")
        + (f"; {sm['retired']} retired (refused {RETIRE_AT}x)" if sm["retired"] else "")
        + f"), {_size(sm['bytes'])} of its {_size(sm['cap'])} cap ({'auto: ' if cg is None else ''}"
          f"{cgb:g} GB, never more than {CAP_SHARE:.0%} of the free disk), from {sm['videos']} finished video(s); "
          f"reuse {'on' if st['smart_reuse'] is not False else 'OFF'} "
          + ("from the first video" if sm["open"] else "once a niche is unlocked")
          + f", not within {st['reuse_days']} days per channel")
    if killed():
        say(f"  Smart finder is {OFF.split(' - ')[0]}: no reuse, and the library does not grow")
    elif not sm["unlocked"]:
        say(f"  reusing earlier clips: {COMING.split(' - ')[0]}" + ("" if sm["growing"] else " - the library does not grow yet"))
    elif sm["open"]:
        say(f"  the open library is on (RONA_SMARTLIB_OPEN - on by default; RONA_SMARTLIB_OPEN=0 in .env turns it off on this PC): no "
            f"niche lock; a row fills a shot before "
            f"its search only at a strong, fresh match - a picture-check score of {STRONG:.2f} for a row whose clip a review kept "
            f"today, {strong_bar(AGE_DAYS):.2f} for one kept {AGE_DAYS:.0f} days ago (the soonest a row comes back to the channel "
            f"that kept it: within one channel the bar starts there), {strong_bar(STALE_DAYS - 1):.2f} at {STALE_DAYS - 1} days, "
            f"never for one kept {STALE_DAYS}+ days ago (a reuse the review kept never makes a row fresh again); every other shot "
            + ("goes on to the community library and a fresh search first" if _community_on() else "is searched fresh first")
            + " - your library its fallback after the search (before the closest clip; a stand-in when YouTube cut that search "
              "short), in the redo (a strong, fresh match before its search) and in review fill")
        ow = open_where()
        if ow.startswith("RONA_SMARTLIB_OPEN not set"):         # (every member's PC since the release: no timed-run how-to here)
            say("  its switch: not set - on by default (the line RONA_SMARTLIB_OPEN=0 in .env turns it off on this PC)")
        else:
            say(f"  its switch: {ow} - a studio reads the same only when it runs with that env file (RONA_NETPROXY_ENV) or "
                "was started fresh from this console: python -m app.open --restart and the page's Restart keep the old studio's "
                "environment; the take's fetch log is its proof (the round's last line names the open library)")
    else:                                                      # (the open library turned off on this PC: say where, and the way back)
        ow = open_where()
        back = ("unset it in that console (or set it to 1)" if "console's environment" in ow else
                "make that line RONA_SMARTLIB_OPEN=1 (or remove it)" if ow.startswith("RONA_SMARTLIB_OPEN=") else
                "put the line RONA_SMARTLIB_OPEN=1 in .env")
        say(f"  the open library is off on this PC ({ow}): the niche lock holds - {back} to reuse from the first video")
    for x in sm["niches"]:
        say(f"  {x['label']}: {x['count']} finished video(s) in this niche" if sm["open"] else
            f"  {x['label']}: {min(x['count'], x['need'])}/{x['need']} videos in this niche - "
            + ("unlocked" + ("" if st["smart_reuse"] is not False else " (reuse off)") if x["unlocked"] else "locked"))
    if sm["unnamed"]:
        say(f"  {len(sm['unnamed'])} finished video(s) name no niche (a catalog style, no channel name): they count toward no niche "
            f"- name it: python -m studio.smartlib niche <slug> \"<niche>\" (every one: niche --unnamed \"<niche>\"): "
            + ", ".join(sm["unnamed"][:12]) + (" ..." if len(sm["unnamed"]) > 12 else ""))
    return {k: sm[k] for k in ("items", "clips", "pictures", "bytes", "videos", "gone", "retired", "cap")}


@contextlib.contextmanager
def _worker():
    """ONE background library step at a time (the 11-16 review): `ingest --join` - and `backfill` / `embed` by hand - hold
    library/smart/.worker ({pid, at}) for the backfill, trim and embed pass -> yields None when this process holds it, else the
    live holder's {pid, at}: that step does them (two joins of a batch queue - or the assembly line next to the page - ran two
    backfills side by side, each with SigLIP loaded, through the same videos). A lock whose process is gone, one with our own pid
    (a killed step's, its pid given to us) or one older than WORKER_STALE_S is stale (studio/joblock.py's rule)"""
    from studio.fslock import excl_open, drop_stale
    os.makedirs(LIB, exist_ok=True)
    lp, mine, held = _p(".worker"), False, None
    for _ in range(5):
        try:
            fd = excl_open(lp)
        except FileExistsError:
            info = _j(lp, None)
            try:
                age = time.time() - os.path.getmtime(lp)
            except OSError:
                continue                               # (gone meanwhile: try again at once)
            pid = info.get("pid") if isinstance(info, dict) else None
            if (age > WORKER_STALE_S or (info is None and age > 5)
                    or (isinstance(info, dict) and (str(pid) == str(os.getpid()) or not _alive(pid)))):
                if drop_stale(lp):
                    continue
            held = info if isinstance(info, dict) else {}
            break
        try:
            os.write(fd, json.dumps({"pid": os.getpid(), "at": time.time()}).encode())
        finally:
            os.close(fd)
        mine = True
        break
    try:
        yield None if mine else (held if held is not None else {})
    finally:
        if mine:
            for _ in range(40):                        # (Windows: a waiter reading the pid blocks the delete for a moment)
                try:
                    os.remove(lp)
                    break
                except FileNotFoundError:
                    break
                except OSError:
                    time.sleep(0.025)


def _busy(info):
    at = info.get("at") if isinstance(info, dict) else None
    since = f", started {max(0.0, (time.time() - float(at)) / 60):.0f} min ago" if isinstance(at, (int, float)) else ""
    return (f"[library] the library's background step runs now (pid {(info or {}).get('pid', '?')}{since}): it does this - run it "
            f"again when it has ended")


def _liblog(m):
    """a line into the library's own log (library/smart/ingest.log, this PC only) - never a project folder: a join's backfill
    names the member's OTHER videos, and a bug report carries a project's newest logs (studio/bugreport.py; the 11-16 review).
    Over LOG_MAX its newest half is kept"""
    try:
        os.makedirs(LIB, exist_ok=True)
        p = _p("ingest.log")
        with open(p, "a", encoding="utf-8", errors="replace") as fh:
            fh.write(time.strftime("%Y-%m-%d %H:%M:%S ") + str(m) + "\n")
        if os.path.getsize(p) > LOG_MAX:
            with open(p, "rb") as fh:
                fh.seek(-(LOG_MAX // 2), os.SEEK_END)
                tail = fh.read()
            with open(p, "wb") as fh:
                fh.write(tail[tail.find(b"\n") + 1:])
    except OSError:
        pass


def _join(slug, embed=True):
    """`ingest <slug> --join`, the join's own background process (after_join: its output is projects/<slug>/smartlib.log) - at a
    low CPU priority: this video's kept shots, then - only in the ONE background step that runs at a time (_worker) - the finished
    videos the library has not seen yet (backfill), trim and the rows that wait for their picture check (embed_pass). A join while
    another join's step runs stores its own video only, without the picture check (no 2nd SigLIP next to the first): that step's
    embed pass, or the next one's, embeds it. The backfill's lines name the member's other videos: they go to the library's own
    log (_liblog) and this log gets their count only (the 11-16 review)"""
    with contextlib.suppress(Exception):               # (it yields to the member's next render / fetch)
        from studio import procprio
        procprio.set_low([os.getpid()], True)
    with _worker() as other:
        ingest(slug, embed=embed and other is None)
        if other is not None:
            _say(f"[library] {slug}: its clips are in; another video's background library step runs now (pid "
                 f"{other.get('pid', '?')}) - the other finished videos and the picture check of the rows that wait are its")
            trim()
            _community(slug)
            return 0
        try:
            res = backfill(say=_liblog)
        except Exception as ex:                        # noqa: BLE001 - (its text may name another video: the library's log only)
            _liblog(f"[library] backfill stopped: {type(ex).__name__}: {ex}")
            _say("[library] the backfill of your other finished videos stopped (the library's own ingest.log says why) - the next "
                 "join carries it on")
            res = []
        if res:
            _say(f"[library] backfill: {len(res)} other finished video(s), {sum(r['added'] for r in res)} new item(s) (each "
                 f"one's lines: the library's own ingest.log)")
        with contextlib.suppress(Exception):           # (stage 6: the rows from before the entry lock's column learn their
            about_pass(say=_liblog)                    #  entry / subject - the lazy upgrade, never inside a fetch)
        trim()                                         # (stage 4: a library over its cap gives its oldest files back)
        embed_pass()                                   # (2b.5: the rows that wait for a picture check - never inside a fetch)
        _community(slug)
    return 0


def _community(slug):
    """the community library (studio/communitylib.py - off until the owner's OK): this video's kept clips' index rows into its queue,
    then one send - inside this background step, never what fails it"""
    with contextlib.suppress(Exception):
        from studio import communitylib as CL
        CL.after_ingest(slug, say=_say)
    with contextlib.suppress(Exception):               # (RI3 M2b: the shared scene memory - dark until its unlock; says nothing)
        from studio import shapeshare as SS
        SS.after_join()


def main(a):
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd = a[0]
    if cmd == "status":
        status(a[1] if len(a) > 1 else None)
    elif cmd == "search" and len(a) >= 3:
        op = open_lib()
        print(lock_status(a[1])["line"] + (" (the open library: a row fills a shot before its search only at a strong, fresh match - "
                                           "after it at the floor; search shows the rows either way)" if op else
                                           f" (the round runs from {need()}; search shows the rows either way)"))
        ok_, why_ = reuse_ok(a[1])
        if not ok_:                                    # (stage 6's run 0: a GTA 6 / commentary / French video says so here)
            print("the round would not run for this video: " + (why_ or str(reuse_forbidden(
                _j(os.path.join(PROJ, a[1], "plan.json"), {}) or {}, _job(a[1]), a[1]))))
        for c in candidates(a[1], a[2])[:30]:
            sc = "  -   " if c["score"] is None else f"{c['score']:.3f}"
            print(f"  #{c['id']:<5} {sc}  {str(c['title'] or '')[:60]:60s}  ({c['project']})  "
                  + ("OK" if not c["why"] else c["why"]) + (f"  [a near miss in {c['near']} video(s)]" if c.get("near") else "")
                  + (_open_note(c) if op and not c["why"] else ""))
    elif cmd in ("ingest", "backfill") and (cmd == "backfill" or len(a) >= 2):
        if not growing():                              # (the kill switch, or a future lock of GROW + UNLOCKED - its testers:
            print("[library] not stored - " + (       #  RONA_SMARTLIB_GROW=1)
                f"Smart finder is {OFF.split(' - ')[0]}" if killed() else
                f"your library does not grow yet ({COMING.split(' - ')[0]})"))
            return 0
        if cmd == "ingest" and "--join" in a:          # (the join's own process: its video, then the ONE background step)
            return _join(a[1], embed="--no-embed" not in a)
        if cmd == "ingest":
            ingest(a[1], embed="--no-embed" not in a)
        else:
            with _worker() as other:                   # (by hand: never a 2nd backfill next to a join's background step)
                if other is not None:
                    print(_busy(other))
                    return 1
                backfill(again="--again" in a)
        about_pass()                                   # (stage 6: rows from before the entry lock's column learn their entry)
        trim()                                         # (stage 4: a library over its cap gives its oldest files back)
    elif cmd == "embed":
        with _worker() as other:
            if other is not None:
                print(_busy(other))
                return 1
            print(f"{embed_pass()} row(s) embedded")
    elif cmd == "forget" and len(a) >= 2:
        print("forgotten" if forget(int(a[1])) else f"no row {a[1]}")
    elif cmd == "trim":
        r = trim()
        print(f"your library: {_size(r['bytes'])} of {_size(r['cap'])} - {r['removed']} file(s) out")
    elif cmd == "niche" and len(a) >= 3:
        if a[1] == "--unnamed":
            done = set_niche([s for s, _ in unnamed()], a[2])
        else:
            done = set_niche([a[1]], a[2])
        print(f"niche '{' '.join(a[2].split())[:NICHE_MAX]}' named for {len(done)} video(s)" + (": " + ", ".join(done[:12]) if done else ""))
    elif cmd == "set" and len(a) >= 3:
        try:
            s = set_setting(a[1], a[2])
        except ValueError as e:
            print(f"not set: {e}")
            return 2
        if a[1] == "cap_gb":
            trim()
        if a[1] == "share":                            # (an explicit choice: the community library's consent - re-review 4)
            with contextlib.suppress(Exception):
                from studio import communitylib as CL
                if CL.active():
                    CL.consent(s.get("share") is not False)
        cap_txt = "auto" if s["cap_gb"] is None else f"{s['cap_gb']:g}"   # (0 is a cap of its own, never "auto")
        on = False
        with contextlib.suppress(Exception):
            from studio import communitylib as CL
            on = CL.active()
        share = (f", sharing your kept clips: {'on' if s.get('share') is not False else 'off'}"
                 + ("" if on else " (the community library is not on yet - nothing is shared)"))
        if a[1] == "share_shapes":                     # (RI3 M2b: the shared scene memory's own switch)
            unl = False
            with contextlib.suppress(Exception):
                from studio import shapeshare as SS
                unl = SS.share_unlocked()
            on_ = bool(s.get("share_shapes")) and s.get("share") is not False   # (shapeshare needs both switches)
            print(f"sharing your scene shape counts: {'on' if on_ else 'off'}"
                  + (" (your kept-clips sharing is off - nothing is shared)" if s.get("share_shapes") and not on_ else "")
                  + ("" if unl or not on_ else " (shape sharing is not unlocked yet - nothing is shared)"))
        print(f"smart_reuse {'on' if s['smart_reuse'] is not False else 'off'}, reuse_days {s['reuse_days']}, cap_gb {cap_txt}"
              + (share if on or a[1] == "share" else ""))   # (D round 3, small fix 6: no sharing text while the library is off -
#                                                              unless the member set it themself)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    os.chdir(ROOT)
    from studio import detach as _dt, progress as _pg
    _pg.live_output()                                  # (2b.4: line by line, a non-cp1252 title never raises)
    with _dt.ending("studio.smartlib"):                # (F3: the join's ingest - marked by _spawn - ends right after its work)
        sys.exit(main(sys.argv[1:]))
