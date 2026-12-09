# Third-party credits for studio/stickman

## kaomei/stickman-video-director (MIT)

Source: https://github.com/kaomei/stickman-video-director (studied read-only at commit 70199c8, 2026-10-20; nothing from it is run,
installed or shipped). The Historical Cartoon style concept and its Roman pack are credited there to Lawal Ridwan (@leksautomate, PR #41).

What we adapted (ideas only, re-expressed in our own words and rebuilt as code that draws every pixel itself):
- the five visual styles and seven themes, used as reference for our stickman engine themes (`studio/stickman/themes.py`:
  history, classic, classic_dark, cozy, prehistoric, journey, tech) and the drawing modules `vd_figure.js`, `vd_sets.js`, `vd_props.js`;
- the "era pack" idea (one frozen drawing grammar, a swappable wardrobe / set / prop / palette pack per era);
- the director's method (setup gate, script pace, 5-stage story arc, 3 timed beats per 10 s, at least 4 devices per row,
  continuity across cuts, cast cards, prop ownership, no text inside the picture, voice / music / SFX planning) summarised in the
  `studio/stickman/__init__.py` docstring ("STORYBOARD METHOD").

Not used: their prompts (no prompt text copied), their sample films / GIFs / preview images (reference only, never shipped, never
traced), their names, mascot designs or channel marks. Our tech and journey themes use our own mascot colours.

The licence notice of that project, kept with the adapted material as the MIT licence requires:

```
MIT License

Copyright (c) 2026 Stickman Video Director contributors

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
```

## Fonts used by the themes

All from Google Fonts under the SIL Open Font License 1.1 (free for commercial use and embedding), files in `library/fonts`
(see `library/fonts/LICENSES.md`): Anton, Lilita One, Cinzel, Cormorant (stand-in for Shippori Mincho B1 until that file is added),
Nunito, Kalam, Caveat, Permanent Marker, Inter, Inter Tight, Barlow Condensed, Plus Jakarta Sans, Montserrat, Merriweather.
