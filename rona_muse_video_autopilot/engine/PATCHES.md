# Changes to the vendored Rona engine

The engine is Rona Studio at the commit in `RONA_COMMIT`, unchanged except for these fixes. Each is also a bug in Rona
Studio itself; send it upstream, then drop it here when a new Rona commit is vendored.

- `studio/motion_auto.py` `article_page`: `hl` keys made ints. A plan is JSON, so the highlight map arrives as
  `{"0": "yellow"}`, and `k + 1` on a text key raised `TypeError: can only concatenate str (not "int") to str`. Found in
  the third Muse test (V0003, Archive Desk): the plan merge dropped all 17 `article_page` templates.
- `studio/motion_discovery.py` `karaoke`: the statement is the spoken words, drawn at y 930 where the subtitles sit, and both
  showed on top of each other (fourth Muse test, V0004, 0:30 and 3:03). It now asks for no subtitles while it is on screen
  (`ctx.caps_off`, which `hf_build._caps_off` already reads for the GTA reply's comment).
- `studio/aibroll.py` `VIA`: `muse` added ("AI image (Muse, Muse image), made by the channel"). Muse makes the AI B-roll
  pictures with its own image tool (`rona_engine.py aibroll pick` / `add`), not on Arena, and the credit must say where.
- `studio/motion_consumer.py` `point_label`, `motion_hookdoc.py` `hd_label` / `hd_pill`, `motion_insolite.py` `fact_box`,
  `motion_comiclore.py` `cl_caption`: when drawn at y >= 840 (their defaults) they add their span to `ctx.caps_off`, as
  Discovery's `karaoke` patch, so the subtitles never sit under them (found in V0004: captions over a bottom label).
- `studio/motion_auto.py` `article_page`: paragraphs under 320 characters in all are set at 58 px, centred on the page (class
  `abig`). Found in V0005 at 2:54: one quoted sentence drew 29 px text in the top-left of an empty white page.
- `library/style_pack/dispatch/theme.py` `_chars` and `dp_wire`: the letters are inline-blocks, so a line could break between
  any two of them; they are now grouped per word, as `collage_paper` / `red_protocol` already do. The wire's first line (210 px
  Anton, made for a one-word "FLASH") is sized to two lines of the strip for a long headline. Found in the live install's
  V0001: "HOWARD CAR / TER AT THE D / OORWAY", "TWELVE STEP / S", and the second line ran off the strip.
  The same per-word grouping in `footy_narrative/theme.py` `_chars` and `studio/motion.py` `chars` (long chapter titles).
- `studio/fetch.py` `yt_candidates`: a hit whose title, channel or uploader says it was made by AI (`AI_MADE`, `made_by_ai`)
  is refused, and on CC search a channel with "docu" in its name. Found in V0001: three shots of an AI-drawn Howard Carter
  from the channel "Redrawn AI" (the title said nothing), and in V0002 a cartoon from another documentary channel ("HGDocu").
- `studio/subjectpool.py` `years` / `era` (new `_all_years`, `_spelt_years`) and `plan_gemini.py` `anchor_archive`: years said
  in words count ("nineteen thirty-two" -> 1932, "two thousand and five" -> 2005). The voice-over scripts spell every year for
  the voice, so `era()` found no years and planned both live-install videos (1917-1923, 1932-1935) as modern topics: no
  archive mode, so garden block walls, a house gutter and a sandstone close-up filled 1932 lines.
- `studio/hf_build.py` `_cap_word_cards` (called in `build()` right after the shot ends are set, in memory only): a plain
  statement / stat card, or a typed-date template (`*_date`), on a line longer than plan `card_max` (4.7 s; 0 = off) stays
  3.5 s (a date 3.0 s, counted from the date it lands on when it sits over footage); the rest of its line becomes a footage
  shot with no footage (id 100000 + the card's id), which `_no_empty_cards` fills with the picture next to it - a date over
  footage of its own keeps showing that footage. List cards keep their whole line (they build item by item). Found in the
  second account's V0001: "ROBBED TWICE THEN FORGOTTEN" and "NO CURSE INSCRIPTION" 8 s each and the opening date 5 s.
- `studio/sounddesign.py` `_pick_music` (2026-12-14): skips the last 5 beds (`library/music_web/recent.json`, `_used_bed`),
  draws among the close matches, keeps horror / creepy pieces off moods that do not ask for them (`_horror`, `_no_horror`).
- `studio/gtaui/endscreen.py` `ENDSCREEN_ON = False` (2026-12-14, the user's call: no end screen on any video - a template
  across channels). Also `_vary_line` / `EN_LINES` (2026-12-14): an English video's "WATCH THIS NEXT" becomes one of 8
  lines, seeded by the outro clip and start (the same at every rebuild).
- `studio/fetch.py` `BRANDED` / `branded()` (2026-12-14): bodycam, police activity, dashcam, visualizer, lyrics, reaction,
  meme, prank hits are left out of the YouTube candidates.
- `studio/render_parts.py` `_enc_args` (2026-12-14): RONA_RENDER_FPS / RONA_RENDER_CRF -> HyperFrames `--fps` / `--crf`
  (unset: as before). `studio/renderdoctor.py` `fix(rounds=None)`: RONA_DOCTOR_ROUNDS (default 2).
- `studio/styles.py` planner notes (2026-12-14): built-in templates the planners were never offered - Documentary name_lower,
  top_tag, year_scrub, cash_bar, article_card (and "a graphic every 20-40 s, varied"); Discovery bar_chart; Consumer
  news_title, product_card; Car Investigation cutout_title. Each built and rendered in a test page and passes check_template.
  Not offered: templates that take other shots' pictures ("media:<id>": twin_panel, split_grid, versus, grid_board) -
  check_template drops those in automatic plans by design.
- `studio/motion_discovery.py` `bar_chart` (2026-12-14): a space between number and a word unit ("33 KNOTS").
- `studio/fetch.py` `_net_ok` (2026-12-14): with an HTTPS proxy in the environment (Muse), a HEAD request through it instead of
  a bare socket to port 443 (the bare socket raised Muse's "HTTPS/TLS connection to www.youtube.com" approval card). No proxy
  in the environment: the bare socket, as before.
- `studio/plan_gemini.py` `caption_default` (2026-12-16): the request's `options.caption_mode` "kinetic" (the Muse sheet's
  Captions) sets `caption_look` "pop" (bold word-by-word subtitles) instead of the minimal line.
- `studio/fetch.py` `openverse_image` (2026-12-16): env RONA_OV_SOURCES limits Openverse to those providers (Muse:
  flickr,wikimedia - hosts already approved; w.org / sketchfab.com / museumsvictoria.com.au cards timed out).
- `studio/hf_build.py` (2026-12-16): `CAP_LIFT` (bottom-left straps above a drawn subtitle line); `NAMING_OVS` left out on a
  shot that holds another shot's picture; `still_n` / `still_cuts` (a still over STILL_HOLD s cut into punched-in details,
  in `motion_js` and after a calm still move, whose own move then covers the first piece only).
- `studio/motion_documentary.py` (2026-12-16): `stat_type` and `map_circle` fit their letter typing inside the shot.
- `studio/fetch.py` `wrong_era` (2026-12-16): a past-era search's YouTube hit titled modern / re-enactment / game is dropped.
- `studio/styles.py`, `studio/plan_gemini.py` planner notes (2026-12-16): name straps, lower thirds and fact boxes only on a
  picture of what they name; fact boxes quote a said fact, never a mood line.
- `studio/fetch.py` `photo_names` / `names_photo` (2026-12-16): `openverse_image` and `wiki_image` take only a photo that names
  the particular thing its search names. `library/maps/geo/countries50m.geojson` + `admin1_50m.geojson` added (from Rona
  Studio: subjectpool.gazetteer and geomap read them; without them the gazetteer knew 4 names).
- `studio/fetch.py` `_SHOT_FLAGS` (2026-12-20): Chrome's background traffic switched off for the page screenshots
  (--disable-background-networking, --disable-component-update, --disable-sync, ...): a google.com card timed out in studio.fetch.
- `studio/motion_flighttest.py` `ft_range` (new `nice_step`, `tick_label`) and `motion_documentary.py` `year_scrub`: the axis
  drew one tick per unit and the scrub one label per year. V0008's permafrost range (0-50,000 years) made 50,001 ticks: a
  7.6 MB page that timed out the HyperFrames load twice (part 15). Ticks now use a 1/2/5 x 10^n step, at most 10 intervals;
  the scrub labels every k years (at most about 40 labels, start and end years always there; negative-year classes made valid).
- `studio/fetch.py` `--retry-missing` (new `_retry_pass`, `_retried`, `_retry_pass_end`): a pass id is kept in
  `projects/<slug>/.retry_pass` until the pass ends, and each 'nothing found' it searched to its end carries that id. Muse's
  runtime kills a long fetch every 1-2 hours, and every restart of the pass searched all 'nothing found' shots again from the
  top (V0009: killed at 114/261 and 227/261). A restart now goes on with the shots this pass has not searched yet; a marker
  older than 24 h starts a new pass.
- (skill script, not the engine) `scripts/screen_check.py`: each shot's verdict is saved in `review/screen_cache.json` (by
  its file's size and time and the line's allowances), the label text features are worked out once a run instead of once a
  shot, and `--budget` (480 s from `rona_engine.py screen`) stops looking, saves, and answers `"done": false` - the next call
  goes on from there. `--drop` after hardmiss / cards looks only at shots whose picture changed. V0004-V0008: `screen
  --hardmiss` and `--drop` ran past Muse's 600-1800 s command limit and were skipped, so flagged clips stayed in.
- `studio/plan_gemini.py` (new `max_shot`; `shot_len`, `limits` and the long-shot split read it) and `studio/hf_build.py`
  (`STILL_HOLD` 4.5, `STILL_SEG` 3.0; a clip under a style's own camera is cut too): `RONA_MAX_SHOT` caps every style's shot
  at that many seconds and `RONA_HOOK_SHOT` the first minute's (the skill sets 4 and 3). The owner: "clips 2-4 s max; 6 s or
  more on one picture bores the viewer". Tested on a 48 s plan: 9 shots of up to 7.6 s became 24 of 1.5-2.2 s.
