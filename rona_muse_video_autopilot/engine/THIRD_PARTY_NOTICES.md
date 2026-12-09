# Third-party notices

Rona Studio is open source (MIT, see LICENSE). A few of its parts come from, or were rewritten from, third-party projects; those
parts keep their own licences. Each one is listed here with its licence text, or with the notice file next to it that carries it.
A rendered video needs no credit for MIT code.

## echris6/gta-components (MIT)

- Source: https://github.com/echris6/gta-components, studied at commit 81181fd (81181fda29c98b53a0d14659d8d1dafd62d84060,
  2026-11-21), read through the GitHub API only - never cloned, downloaded or run (not its setup.sh, its pages, its scripts or
  `npx hyperframes`).
- Where it lives here: `studio/motion_gtaui.py` (the home module: the shared sheet, the auto-import, the demo) and `studio/gtaui/`
  (the kit + one file per template). The docstring of each ported template, each ported Shorts device and the module itself starts
  with the line "Ported from gta-components <path> (https://github.com/echris6/gta-components, commit 81181fd, MIT, Copyright (c)
  2026 Chris (everestchris) - full notice in THIRD_PARTY_NOTICES.md). Changes: <one line>."
- What we ported (each template <- its source path, e.g. `gta_ui_objective <- shorts/45-objective-line/index.html +
  components/48-mission-hud/`; the list grows as each template ships):
  - `gta_ui_objective` <- shorts/45-objective-line/index.html + components/48-mission-hud/ (+ the Shorts device `objective`)
  - `gta_ui_result` <- components/49-status-banner/long-form/index.html + components/49-status-banner/shorts/index.html +
    shorts/10-mission-passed/index.html + shorts/09-wasted-stamp/index.html (+ the Shorts device `result`)
  - `gta_ui_endscreen` <- components/02-end-screen/shorts/index.html (its variant B; 16:9 only - a Short has no end screen)
  - `gta_ui_tier` <- shorts/23-tier-list/index.html (+ the Shorts device `tier`)
  - `gta_ui_reply` <- shorts/41-comment-reply/index.html (+ the Shorts device `reply`)
  - `gta_ui_dive` <- components/56-earth-zoom/ (its README.md, DECISIONS.md and long-form/index.html; none of its NASA textures -
    our own levels from NASA Blue Marble and NASA GIBS Landsat WELD, public domain)
- What we changed: Python parameters instead of their CONFIG / data-composition-variables; our own copies of the fonts (Barlow
  Condensed and Archivo Expanded from Google Fonts upstream, library/fonts - not their shared/fonts) and the host style's accent
  instead of their colours; each step on its spoken word instead of fixed steps; 2D / CSS / SVG instead of Three.js; the shot's own
  footage under every device; every tween rewritten as a literal call on our page's clock.
- What we kept: many of the source's CSS values and GSAP eases and timings. `gta_ui_tier` keeps the tier list's tween timings and
  eases one for one (shorts/23-tier-list/index.html: the scrim, the kicker, the title and the board coming in, each tile's drop,
  the selected bar's jump, the payoff) and its board CSS; `gta_ui_objective`, `gta_ui_result`, `gta_ui_reply` and
  `gta_ui_endscreen` keep many of their sources' CSS values and tweens.
- What we did NOT take: the sample footage; every `media/` file (GTA V stills, character cut-outs, meme prints, avatar.jpg, and the
  Three.js scenes, glyph files and helper scripts kept there); `shared/kit/motion/motion.js` and its `shared/kit-shorts` copy with
  their README and token values (transitions.dev free-tier terms, "do not redistribute"); their look kit (`shared/kit/look`:
  look.js, look.css, grain.png); `showcase/`; their font copies (`shared/fonts` - ours come from Google Fonts upstream with their
  OFL.txt).
- GitHub shows this repository's licence as NOASSERTION ("Other"): its LICENSE is the MIT text plus a last sentence saying the fonts
  in shared/fonts are SIL OFL 1.1, so GitHub's licence detector does not see plain MIT. The code is MIT; we take no file of their
  shared/fonts (the families we use come from Google Fonts upstream, with their OFL.txt - library/fonts/LICENSES.md).
- Their LICENSE, verbatim (read at that commit):

```
MIT License

Copyright (c) 2026 Chris (everestchris)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

The fonts in shared/fonts are distributed under the SIL Open Font License 1.1
and keep their own copyright notices.
```

## Other third-party parts (each notice lives next to what it covers)

- `studio/talkfx/LICENSES-third-party.md` - Vibha-Ramprakash/claude-video-effects (MIT), ported as the studio/talkfx package; its
  models and fonts.
- `studio/stickman/LICENSES-third-party.md` - kaomei/stickman-video-director (MIT), ideas adapted for the stickman engine.
- `library/fonts/LICENSES.md` - the fonts and their licences (SIL Open Font License 1.1, Apache License 2.0) and the maps' data;
  full texts `library/fonts/OFL-*.txt`, `library/fonts/LICENSE-Apache-2.0.txt`.
- `library/talkfx/models/NOTICE.md` - the talkfx models (MIT, Apache License 2.0).
- `library/3d/CREDITS` - the 3D assets and what the 3D styles use (each one's licence listed there).
- `library/sfx/CREDITS-cc0.md`, `library/sfx/LICENSE-kenney.txt` - the sound effects.
- `app/static/clipstyles/CREDITS.txt`, `app/static/headcast/CREDITS.txt` - the footage of those page previews.
