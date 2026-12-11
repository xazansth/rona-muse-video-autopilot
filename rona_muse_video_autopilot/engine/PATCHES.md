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
