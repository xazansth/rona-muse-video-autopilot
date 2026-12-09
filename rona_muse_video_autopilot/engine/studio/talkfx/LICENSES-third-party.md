# Third-party credits for studio/talkfx

## Vibha-Ramprakash/claude-video-effects (MIT)

Source: https://github.com/Vibha-Ramprakash/claude-video-effects (studied at commit d675cff, 2026-10-24). Its `scripts/fx.py`
(42 talking-head effects + the looks glitter-spotlight, cover-star editorial and liquid-glass-graph bento) was read in full; for
the look comparisons it was run only in an isolated scratch venv on a copy of our own NASA test clip (never installed as a skill,
its `setup.sh` / `words.py` never run, nothing of it shipped as-is).

What we ported (re-written as the `studio/talkfx` package, every effect a function on our per-frame contract):
- the drawing kit of fx.py (text / shape / card / glass helpers, the soft-matte `behind` and face-`guard` compositing, the camera
  moves, the colour grades) -> `studio/talkfx/core.py`;
- the face smoothing (forward + backward exponential pass) and the matte refinement (guided filter, contrast curve, frame blend)
  -> `studio/talkfx/track.py`;
- the effects themselves, batch by batch, in `studio/talkfx/fx_core.py` and `fx_a.py` .. `fx_d.py` (each file says what it ported).

What we changed: fonts come from our `library/fonts`; sizes follow a design width so every effect also works in 16:9; the theme
accent replaces the platform / brand colours; emoji are Twemoji PNGs; effects that show reels, numbers, names or handles take the
member's OWN images / numbers / words and refuse without them (fx.py filled in re-graded frames of the speaker's own clip as other
"reels" and invented counts); default copy that named the author, Anthropic's Claude or other creators' videos is gone; Instagram /
Apple look-alikes became generic UI (comment sheet, Follow button, toggles, progress dialog) with no platform name or logo; the
speaker is tracked as one face across the clip (fx.py picked the biggest face per frame); the locked-on tag sits outside the face
guard (fx.py's guard hid it on close-ups).

What we did NOT port: `swipe` (a before / after slider = the raw-vs-edited portfolio framing we never use), `reel-frame` (the clip
shown as a posted reel with platform UI and invented counts), the private `studio_timeline` look (loaded by fx.py from an optional
`fx_private.py` that is not part of the repository), `words.py` (we have WhisperX words), `setup.sh`, SKILL.md and the author's
preview image.

The licence notice of that project, kept with the ported material as the MIT licence requires:

```
MIT License

Copyright (c) 2026 Vibha Ramprakash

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

## Models (library/talkfx/models, licences in library/talkfx/models/NOTICE.md)

- `yunet.onnx` - YuNet face detector (face_detection_yunet_2023mar, OpenCV Zoo), MIT. Read by OpenCV's `FaceDetectorYN`.
- `selfie_segmenter.tflite` - MediaPipe Selfie Segmenter (Google), Apache License 2.0. Read by OpenCV's TFLite importer (no
  mediapipe package) for person mattes of frames the shared rembg cache does not have.

## Fonts (library/fonts, see library/fonts/LICENSES.md)

The same families fx.py uses, all free to embed: Archivo Black, Instrument Serif, Inter, Anton, Montserrat, Space Mono, Playfair
Display (SIL Open Font License 1.1) and Permanent Marker (Apache License 2.0). New file for talkfx: `PlayfairDisplay-VF.ttf` (the
upright variable font, from the same project; OFL text in `library/fonts/OFL-PlayfairDisplay.txt`).

## Emoji

Twemoji (CC BY 4.0, https://github.com/jdecked/twemoji), downloaded on first use into library/emoji - the same source and credit as
studio/shortstyles.py.
