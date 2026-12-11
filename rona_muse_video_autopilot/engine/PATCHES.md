# Changes to the vendored Rona engine

The engine is Rona Studio at the commit in `RONA_COMMIT`, unchanged except for these fixes. Each is also a bug in Rona
Studio itself; send it upstream, then drop it here when a new Rona commit is vendored.

- `studio/motion_auto.py` `article_page`: `hl` keys made ints. A plan is JSON, so the highlight map arrives as
  `{"0": "yellow"}`, and `k + 1` on a text key raised `TypeError: can only concatenate str (not "int") to str`. Found in
  the third Muse test (V0003, Archive Desk): the plan merge dropped all 17 `article_page` templates.
- `studio/motion_discovery.py` `karaoke`: the statement is the spoken words, drawn at y 930 where the subtitles sit, and both
  showed on top of each other (fourth Muse test, V0004, 0:30 and 3:03). It now asks for no subtitles while it is on screen
  (`ctx.caps_off`, which `hf_build._caps_off` already reads for the GTA reply's comment).
- `studio/aibroll.py` `VIA`: `ai33` added ("AI image (AI33, AI33 image), made by the channel"). Muse makes the AI B-roll
  pictures through AI33's image API (`rona_engine.py aibroll`), not on Arena, and the credit must say where.
