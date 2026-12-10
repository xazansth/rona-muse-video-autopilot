# Changes to the vendored Rona engine

The engine is Rona Studio at the commit in `RONA_COMMIT`, unchanged except for these fixes. Each is also a bug in Rona
Studio itself; send it upstream, then drop it here when a new Rona commit is vendored.

- `studio/motion_auto.py` `article_page`: `hl` keys made ints. A plan is JSON, so the highlight map arrives as
  `{"0": "yellow"}`, and `k + 1` on a text key raised `TypeError: can only concatenate str (not "int") to str`. Found in
  the third Muse test (V0003, Archive Desk): the plan merge dropped all 17 `article_page` templates.
