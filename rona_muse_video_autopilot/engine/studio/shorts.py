# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""SHORTS engine (Video Reaper "Shorts system"): a topic / script / clip links -> a finished 1080x1920 short that follows the rules
of research/shorts2 (8 reference breakdowns + GUIDE_NOTES.md):
  hook in the first 1-3 s (the most striking MOVING clip in frame 1, 6-10 word claim (12 max), works on mute) · every line shows the literal
  thing named · a "But..." re-hook at 30-55 % · 2.5-3.9 words/s · hard cuts every ~2 s (one long payoff shot) · slow zoom on every shot
  + a harder punch on the impact word · always-on word-synced captions that never span a cut · music ducked under the voice, the
  drop on the payoff · quiet SFX (nothing loud in second 1) · loud master (-14 LUFS) · ends 0.3-0.4 s after the last word -> loops.
LENGTH (Rona 2026-10-21): no fixed length - the target is the median length of the OUTLIER shorts in the member's niche / reference
  channel (`find --slug`, `reverse`, `length`) written to shorts.json "target_s"; `new` / `voice` / `qc` use it (words = target s x the
  voice's words/s). The format fallback (FALLBACK_S, ~25-45 s voiced) only when nothing was measured.
CTA (Rona 2026-10-21): at most ONE call to action, tied to the story, as the last line ("Can you guess which one? Write it in the
  comments") - never a generic like / subscribe. `voice` / `qc` check it (studio.shortslint rules).

Formats ("format" in shorts.json)
  fact        faceless fact / myth / "why X" explainer at the niche's measured length (fallback 30 s): TTS or uploaded VO + literal
              footage per line
  commentary  1-3 viral clips + a VO telling the story, annotated (ring / arrow / label / emoji / freeze / spotlight) on the detail
              (rules: library/shorts_playbook/PLAYBOOK.md "Commentary shorts"; research/shorts_lessons/notes_A-C.md, 12 tutorials)
  textcomm    commentary, text-only variant (no voice): the clip plays with its OWN sound in the bars layout, speaker labels in
              colour + their words in white on the black panel under the clip (timed to the clip's own speech, from its transcript),
              big yellow / white TEXT lines above the clip; shots run one after another by "dur"
  montage     music only: clips + labels + rings / dashed paths; optional 3:4 frame ("layout": "frame34") - `new` warns: the highest
              reused-content risk (use own / licensed / CC footage or switch to commentary)
  -- football / list formats (research/football_shorts/LESSONS.md section 5; `new` prints the recipe + the FOOTAGE RIGHTS reminder) --
  topn        VOICED top-N countdown with a withheld #1 (R1): rankcard on each "Number", the contrast shot first, ONE story-tied CTA
              last ("Can you guess...? Write it in the comments"), "music_stop" on it, loop
  replay      VOICED one-moment replay breakdown (R2): the shortdevices "replay" device (passes + marks) or the shot key "replay"
  -- silent visual formats (research/visual_shorts/LESSONS.md section 4): no voice, shots by "dur", devices by "t", 3:4 frame;
     they NEVER loop: they hold "hold" s (1.1-2.5) after "payoff" (the decisive frame's t) and hard-cut; music swells on the payoff --
  duel        measured X vs Y (meter / versus / vtext, verdict that reverses the expectation)
  twoacts     wrong -> consequence / revenge (tags, red / green tint, "cut_fx": "burn" on the act change, shot "grade": "cold")
  beatcut     one moment many times, cut on the beat ("beats": "auto", shot "beats": n, "snap_beats" 0.12; build prints cuts on beat)
  choice      choice game (choice device, viewer-thought quotes only - never words put in a real person's mouth)
Styles ("style" in shorts.json, on top of the format; shorts.json keys still win):
  curio       commentary "curiosity explainer over borrowed clips" (research/commentary_formats/zver.md - the Zver-style look; that name
              goes in descriptions only, never in the video): ONE wall-to-wall voice (3.2-3.6 w/s, pauses <= 0.15 s) over 6-20 muted
              clips ("layout": "auto": 9:16 fills, 4:5 whole on the blur, landscape in a ~1:1 "box" on its own darker blur), the
              "curio" caption (one yellow Title Case word at y 1200), one constant bed (no ducking, no SFX, no cut fx, no camera moves),
              0-4 hand-drawn devices (scribble / harrow / hlabel / drawline / band / sticker, flash_open), hard cut 0.05-0.15 s after the
              payoff word (no loop, no question). Build / voice warn: subject not named + moving by 5 s, slow lead-in, pauses, devices
              too many / too close, a closing question / CTA, a landscape clip left in the 608 px band. qc accepts a 0.05-0.4 s end.

Project: projects/<slug>/  script.txt · voice.mp3 · words.json · pool/ or clips/ or src/ (sources) · sources.json · shorts.json · out/short.mp4

  python -m studio.shorts new <slug> [--format fact|commentary|textcomm|montage|topn|replay|duel|twoacts|beatcut|choice] [--style curio]
                       [--topic "..."] [--seconds N]   folder + script.txt (the format's beats + the target words) + shorts.json skeleton
                       ("_recipe" + the devices it uses); keeps a target_s that find / reverse / length already wrote
  python -m studio.shorts hook <slug> [--subject "..."] [--apply]   the HOOK from the WHOLE pool: every clip in pool/ src/ clips/ scanned
                       for its most striking MOVING windows (no source cut, not dark), ranked with SigLIP against the subject line 1
                       names -> out/hook_pool.jpg (LOOK) + hook_pool.json; --apply puts the winner on shot 0 (lock)
  python -m studio.shorts commons <slug> --search "<query>" [--video]   |   commons <slug> name="File:<title>" ...
                       Creative Commons / public-domain footage from Wikimedia Commons (NASA, CC drone flights, stadium photos): search
                       with licence + author, then download -> pool/<name>.mp4 (h264) / .jpg + credits.json (the description's credit lines)
  python -m studio.shorts length <slug> [--auto | --find <find.json | slug> | --ref <competitor short | channel | @handle | slug> |
                       --niche <run> | --seconds N]   measure (or set) the target length -> shorts.json target_s + target_from + samples.
                       --auto = the page's seconds "auto": the request's reference / links (studio.scripter.shorts_length), else `find`
                       on its topic. Read back in this order: script "# target:" / target.json (Script Reaper) > shorts.json target_s >
                       the request's length.json > the member's own seconds > the format fallback (PLAYBOOK 3 "Length")
  python -m studio.shorts auto <slug> --topic "..." [--count N] [--query "..."] [--window month|year] [--links u1,u2] [--notes "..."]
                       COMMENTARY FROM A REQUEST, one command: find -> the best raw viral clip per short (different channels) -> new +
                       source + describe each project (<slug>; <slug>_1.._N for several or for a page request, whose job.json options
                       topic / count / links / notes it reads) -> projects/<slug>/auto.json + alternatives, then STOPS for Claude:
                       look at the sheets (reject narrated / AI-made / caption-covered clips), script, voice, shorts.json, make.
                       Raw originals first ("caught on camera / bodycam / dashcam / doorbell / web extra" titles up, skit / story / AI /
                       emoji-heavy titles out); a pick that describe flags NARRATED? / EDITED is replaced by the next candidate (--retries 2);
                       when only weak clips exist it says WEAK POOL and prints `search "<topic> <who filmed it>"` commands (auto.json
                       "weak" + "search_raw"). Writes the niche's measured length into every sub-project - a request made from a
                       saved short style (options.short_style) gets that style's recipe + length instead (app.shorts_req apply-style).
  python -m studio.shorts find "<query>" [n] [--window week|month|year|any] [--deep 12] [--tags a,b] [--out rows.json] [--slug S] [--format F]
                       viral YouTube Shorts for a commentary short (hashtag Shorts feeds of the query words + a plain search: YouTube's
                       search filters no longer return Shorts), ranked by a pick score (views, inside the window, fresh, outlier, 12-75 s,
                       query words in the title, minus compilations / rankings / reactions); flags VIRAL (>= 1M) / FRESH (<= 14 d) /
                       SMALL (<= 300k subs) / OUTLIER (>= 5x subs) / OLD (outside the window) / LIKES-LOW (likes < 1 % of views on a
                       viral hit: proven idea, weak execution -> remake it better); ~2 min. Prints LENGTH = the median length of the
                       outliers it saw (voiced formats skip < 12 s loops) and, with --slug, writes it to that project (shorts.json target_s)
  python -m studio.shorts reverse <slug> <competitor link | file> [--q "..."] [--frames]   a COMPETITOR's commentary short -> the ORIGINAL
                       clip they talked over (keypoint-matched, per frame) + their beat map + LENGTH (their channel's outlier shorts ->
                       target_s) -> reverse.md (studio/shorts_reverse.py); --frames = only ref/lens_1..3.jpg (sharp keyframes) for a
                       Google Lens search by hand (TikTok / Instagram originals); a NOT FOUND run exports them too
  python -m studio.shorts source <slug> [--broll] <url> [<name>=<url> ...]  viral clips from YouTube / Shorts / TikTok / Instagram / X / Reddit
                       (--broll: many b-roll clips at once - download + sheets + source cuts only, no transcript / describe; curio)
                       (yt-dlp, cookies.txt copied to temp, best <= 1080p h264 WITH audio) -> src/<name>.mp4 + sources.json (url, platform,
                       creator, views, date, "credit" line for the description) + src/<name>_sheet_N.jpg (2 fps) + src/<name>.words.json
                       (WhisperX) + motion / loudness / source-cut analysis
  python -m studio.shorts describe <slug> [name]   what happens when (per second: motion, loudness, words, source cuts, climax hint) +
                       the sheets to LOOK at -> Claude writes WHAT HAPPENS / THE SURPRISE, then 5 hook variants, picks one (PLAYBOOK)
                       + CHECK flags: NARRATED? (someone's voice-over), EDITED (compilation), NO SOUND, LOW VIEWS, VERY SHORT
  python -m studio.shorts search "<query>" [n]                           YouTube hits (id, length, channel, title) for studio.rushes
  python -m studio.shorts voice <slug> [--voice en-US-AndrewNeural | clone:<id> | voicebox:<id>] [--rate +6%] [--speed 1.0]
                       script.txt -> voice.mp3 + exact word times (pauses tightened) through studio.voices.shorts_voice: an edge-tts
                       voice (default: the page request's voice, else the language's free voice; --rate), the member's CLONED voice
                       clone:<id> (My voices: the script's own words forced-aligned; no edge-tts rate - its pace is --speed, atempo,
                       pitch kept, default its natural pace; an explicit --rate becomes that speed; slow on a CPU / hot GPU) or a
                       Voicebox profile. An uploaded voice.mp3 is transcribed (page voice "own": the member's uploaded recording
                       options.own_audio is copied in first).
                       Then the checks (experts 4a): first word <= 0.15 s, hook (sentence 1) ends <= 3 s, pace, longest stretch without a
                       turn / question <= 10 s, the main "But" at 25-55 %, reading grade <= 5 + jargon, length vs target_s, the CTA rule
  python -m studio.shorts frame <slug> <src> <t> [fit] [x] [scale] [--pre crop=..] [--y 0.5] [--aspect 1.0]   one output-size frame of a
                       source at t (in the clip box of bars / window, with the shot's / shorts.json "pre" crop) with a 100 px grid: read
                       device x/y off it; fit "box" draws the box outline (cyan)
  (voice: a negative rate works as `--rate -5%`; commentary should land at 2.5-3.5 words/s)
  python -m studio.shorts build <slug>     cut + frame every shot, captions, devices, audio mix -> projects/<slug>/hf_short/
  python -m studio.shorts render <slug> [--workers 2]   HyperFrames render (+ final audio mux) -> out/short.mp4 (env RONA_WORKERS, default 4)
  python -m studio.shorts sheet <slug>     out/sheet.jpg (a frame every 0.5 s) + out/cuts.jpg (the 2 frames each side of every cut) -> LOOK
  python -m studio.shorts qc <slug>        PROBLEMs (fix): codec / size, loudness -14 / TP, black / freeze / stray frames / unplanned cuts,
                       the end (voiced 0.2-0.6 s after the last word; curio 0.05-0.4; silent 1.1-2.5 s after "payoff"), letterbox outside
                       textcomm / bars, a generic / misplaced CTA. WARNs = the experts' 4b checks A-Q: A first word, B hook, C frame 0
                       (dark / flat / still), E pace, F grade + jargon, G turns, H payoff in the last 25 %, J a visual change every 3 s,
                       K safe zone (captions / devices under y 1500 or right of x 940), M second-1 loudness, O credits, P title, + the
                       style's checks. LOOK checklist printed: D thumbnail test (out/thumb_test.jpg), I loop read, O credits, Q promise.
                       -> out/qc.json
  python -m studio.shorts make <slug> [--workers 2]   build + render + sheet + qc
  python -m studio.shorts bed <out.mp3> <seconds> [drop_s] [bpm]        generated music bed (pad, beat enters at the drop)
  build also: the HOOK FRAME - shot 0 (unless "lock") starts on the most striking MOVING moment within -1 / +2.5 s of its "in" (motion +
  centre contrast + colour; prints `hook frame: shot 0 in a -> b`; "hook_pick": false = off) and prints `frame 0: ... -> ok / WEAK`;
  `source audio: dropped` (the clip's own sound only where a shot sets "vol" > 0 - never a faint remnant).
  python -m studio.shorts demo [fact|commentary|comm2|text|iss|topn] [--workers 2]   the test shorts end to end (downloads included)

Footage: `python -m studio.rushes download <slug> <ytid>:<name> ...` (whole films -> pool/), `rushes strips <slug> <name> 1` and LOOK,
then pick exact in-points. Member uploads go in clips/. Viral clips for commentary: `source` (keeps the sound + credits).

shorts.json (Claude writes it; every time can be a number "t" or a spoken word "at": "hole" / "hole#2" (2nd time) / "hole+0.3"):
{"format": "fact", "style": null|"curio", "title": "<= 60 chars, hook noun in the first 40", "target_s": 34, "target_from": "...",
 "caption": "fact"|"karaoke"|"word"|"meaning"|"bounce"|"curio"|<clipstyles id>|null, "caption_opts": {"y": 1010, "size": 88, ...},
   (bounce / karaoke default to y 1340: the Shorts UI covers the bottom ~400 px; "numgroup": true = "20 Billion" in one caption)
 "layout": "track"|"full"|"band"|"blur"|"frame34"|"auto"   (default fit for landscape sources; vertical sources always fill; auto = curio rules)
   track (fact / topn / replay / duel default) = the FOCUS-AWARE COVER crop: 9:16 filled, the crop follows the subject (spectral saliency +
   motion minus the camera's own motion, smoothed, a slow pan <= 10 % of the width per s; "texture" = no single subject -> still crop;
   a subject wider than the crop -> blur band + WARNING; shot "x" = a fixed crop there). build prints `focus-aware crop: 0:track 1:texture`
   and warns when > 15 % of the runtime is a landscape clip in a band / box (experts: bars only in textcomm),
 "bg": {"blur": 28, "brightness": -0.13, "saturation": 0.9}   the blurred copy under contain / blur / band / frame34 / box,
 "fps": 30|60, "end_pad": 0.35 (fact) / 0.3 (commentary) / 0.4 (topn) / 0 (silent), "zoom": [1.0, 1.08] (slow zoom on every shot),
 "still_zoom": [1.0, 1.08] (photos only, when "zoom" is flat), "punch": 1.12, "hook_pick": true,
 "payoff": <t> + "hold": 2.0   (silent formats: the decisive frame; the short ends hold s later, no loop),
 "music_stop": <word or t> (the bed hard-stops there: the guess question), "duck": true (false = a constant bed), "bpm": 96 (gen bed),
 "beats": "auto"|<bpm>, "snap_beats": 0.12   (silent: cuts within 0.12 s of a beat move onto it; shot "beats": n = n beats long;
   device "t": "beat:12"), "flash_open": {"frames": [{"src", "in"}], "each": 0.12} (curio, a shortstyles device),
 "music": "path"|"auto"|"gen"|null, "music_db": -20, "drop": <t or word> (beat drop / music swell = the payoff), "sfx": true,
 "watermark": "member's channel name or null", "fix": {"misheard": "right"}, "length": 25 (montage only),
 "shots": [{"at": "See", "src": "pool/hole_b.mp4", "in": 112.0, "fit": "cover"|"blur"|"band"|"frame34", "x": 0.5, "y": 0.5,
            "zoom": [1.0, 1.08], "focus": [540, 900], "speed": 1.0, "pre": "crop=iw*0.9:ih:0:0,", "vol": 0, "lock": false,
            "aspect": 1.0 (fit "box": the box's w / h; x / y = where the action is), "grade": "crisp"|"cold"|"bw"|"grey",
            "cut_fx": "burn"|"flash" (this cut only), "replay": [{"dur": 3, "speed": 1}, {"dur": 4.5, "speed": 0.5, "pre": "crop=..."}],
            "rewind": true (passes of the SAME window, a rewind blur + whoosh between them; slow passes frame-blended)}],
   (fit "box" = a focus-aware crop of aspect "aspect" centred on the darker blur - curio's ~1:1 box, any format can use it;
   a shot lasts until the next one; cuts snap to the nearest word start; "pre" = ffmpeg filters before framing (crop logos / letterbox);
    "vol" = keep the clip's own sound under the VO; "lock" = never move "in" (no clean-cut move, no hook-frame pick))
 "devices": [{"type": "arrow", "at": "hole", "dur": 1.5, "x": 540, "y": 900, "angle": 90}, ... see studio/shortstyles.py],
   (with "caption": <a reaped CLIP style id>, e.g. an Instagram style ig_*, its own captions_fn draws the captions, its start_js
    layer runs, and its CLIP "devices" are shorts.json device types too: {"type": "hud", "at": "word", "dur": 4, ...its params})
 "emph": ["words", "to", "colour", "money:money"], "color_rule": "sentence"|"sentence_all"|"keyword"|"meaning"|"karaoke"}

Commentary keys (any format can use them; commentary / textcomm switch the useful ones on by default):
 "layout": "bars"   the clip shrunk into a box between black bars (box {"x": 0, "y": 600, "w": 1080, "h": 608}); TEXT lines above,
                    captions / speaker panel below. "window" = a rounded window on black (box {"x": 42, "y": 540, "w": 996, "h": 808, "r": 38}).
                    "box": {...} overrides the box; in a box, landscape sources "cover" it, vertical ones are "contain"ed on a blur
                    (shot "fit": "cover" | "contain" | "blur" to force). Device x / y stay OUTPUT pixels (read them off `frame`).
 "caption": "bounce"  one word at a time, bottom third, bold caps, thick stroke, bounce (commentary default; in bars it sits under the box)
 "opener": true | {"riser": true, "cut": <t or word>, "zoom": 1.12, "flash": true}   riser SFX building into the first hard cut (its peak
                    on the cut), camera-shutter SFX + white flash on that cut, zoom-in on the first clip
 "cut_fx": "push" | "flash" | "mix" | "whoosh" | null, "cut_every": 1   on cuts: whoosh + push-in (new shot settles from 1.1x), or a white
                    flash + whoosh, "mix" alternates push, push, flash (freeze boundaries and the opener cut are skipped)
 "grade": "crisp"   mild contrast + saturation + sharpen on every shot (shot "grade": false to skip one)
 "watermark": "@handle"  small, low opacity ("watermark_opacity" 0.35, "watermark_y"), centred, whole video
 "pre": "crop=1080:1100:0:330,"  default "pre" of every shot (crop off a re-upload's burned title / header); size "box" to the
                    cropped picture (e.g. {"y": 400, "h": 1100}) to show it whole. Wide shots: shot "pre": "crop=iw*0.6:ih*0.6:iw*0.4:ih*0.08,"
                    = a punch-in on the action (device x/y: read them off `frame`, it applies the same crop)
 freeze tip: a freeze "at" a word lands on that word's frame; a remainder under 0.4 s after it is folded into the freeze
 "music": "auto" uses library/music, or a generated bed when that folder is empty (never silent)
 "end_pad": 0.3     hard cut after the last word (commentary 0.3, fact 0.35, topn 0.4, curio 0.1; qc wants 0.2-0.6 s)
 "loop": true       the last 0.3 s fade into the first frame, so the end flows back to the start (no black)
 "sfx_vol": 1.0     scales every SFX (all SFX come from library/sfx/INDEX.json via shortstyles.pick_sfx, quiet, no repeats back to back)
 devices (besides arrow / ring / label / emoji / ... in studio/shortstyles.py):
   {"type": "freeze", "at": "word", "dur": 1.6, "x": 540, "y": 860, "zoom": 1.22, "ring": true | {"r": 120, "x":, "y":},
    "arrow": {"x":, "y":, "angle": 90}, "spotlight": true | {"r": 230}, "flash": true,
    "grade": "grey", "emoji": "<skull emoji>" | {"char", "x", "y", "size"}, "stamp": "x"}   (visual D: the victim frozen grey + verdict emoji / red X)
        freeze frame on the key beat: the footage stops on that frame (camera-shutter + flash), zoom bounce towards x / y, an animated ring
        (click SFX) / arrow / spotlight on the subject; then the clip carries on FROM the frozen frame. Voice formats: the VO keeps
        talking over it (footage after it resumes where it froze); textcomm: the clip's time stops (the freeze adds dur).
   {"type": "spotlight", "at": , "dur": , "x": , "y": , "r": 230, "feather": 150, "opacity": 0.68, "path": [[t, x, y], ...]}
   {"type": "blurbox", "src": "c1", "rects": [[x, y, w, h], ...], "a": 0, "b": 99}   masked blur over a burned-in watermark / caption /
        logo of one source: rects in SOURCE pixels (or 0-1 fractions), active for source seconds a-b; applied when the shots are cut
   {"type": "text", "at": , "top": "BIG YELLOW LINE", "sub": "smaller white line", "pos": "top"|"bottom", "red": ["word"] (or *word*),
    "typewriter": true}   text-commentary lines, typewriter reveal ("typewriter": false = pop in); holds until the next text on the same pos (or "dur" / "until")
   {"type": "reveal", "at": "word", "punch": 1.1}   the reveal: mild punch-in + ding
   {"type": "ring", ..., "wobble": true}   ring with small zoom / tilt keyframes (click SFX)
 devices a shortstyles / shortdevices version replaces when it exists (shorts.FALLBACK_DEVICES): rankcard, pill, strobe
 textcomm only: shots play one after another ({"src": "src/c1.mp4", "in": 12.0, "dur": 3.2}), "vol" 1 by default (the clip's sound),
   "end_on_word": true (hard cut end_pad after the clip's last spoken word),
   "subs": {"y": 1270, "size": 50, "speakers": {"ASTRONAUT": "#4FD8FF"}, "who": [{"src": "c1", "a": 0, "b": 30, "who": "ASTRONAUT"}],
            "default": "MAN", "fix": {"misheard": "right"}, "gap": 0.6, "chars": 70,
            "lines": [{"at": 3.1, "until": 5.0, "who": "GIRL", "text": "..."}]}  (lines = typed by hand instead of the transcript)
   "at" words in textcomm are the words SPOKEN IN THE CLIP (its transcript mapped onto the output timeline).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import argparse, glob, json, math, os, random, re, shutil, subprocess, sys, tempfile
from studio.clipper import P, jl, run, esc, page, tighten, remap
from studio import shortstyles as SS
from studio import progress

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920
SFX = os.path.join(ROOT, "library", "sfx")
MUSIC = os.path.join(ROOT, "library", "music")

DEFAULTS = {
    # end_pad 0.35 / 0.3 (experts 4a: a 1 s tail cost Jenny Hoyos ~5 points of retention); fact loops (VEED / Bitton / Brem)
    "fact": {"caption": "fact", "layout": "track", "zoom": [1.0, 1.08], "punch": 1.12, "music": "auto", "music_db": -20, "fps": 30,
             "end_pad": 0.35, "sfx": True, "color_rule": None, "loop": True},
    "commentary": {"caption": "bounce", "layout": "blur", "zoom": [1.0, 1.06], "punch": 1.14, "music": "auto", "music_db": -21, "fps": 30,
                   "end_pad": 0.3, "sfx": True, "color_rule": None, "opener": True, "cut_fx": "push", "loop": True},
    "textcomm": {"caption": None, "layout": "bars", "zoom": [1.0, 1.04], "punch": 1.1, "music": "gen", "music_db": -25, "fps": 30,
                 "end_pad": 0.3, "sfx": True, "color_rule": None, "opener": True, "cut_fx": "push", "loop": True, "voice": False,
                 "subs": {}, "end_on_word": True},
    "montage": {"caption": None, "layout": "frame34", "zoom": [1.0, 1.05], "punch": 1.1, "music": "auto", "music_db": -6, "fps": 30,
                "end_pad": 0.0, "sfx": False, "color_rule": None, "hold": 1.5},
    # ---- football / list (research/football_shorts/LESSONS.md section 5): VOICED, loop, tight end
    # R1 top-N countdown with a withheld #1: rank cards on "Number", the guess question last, the bed stops on it
    "topn": {"caption": "bounce", "layout": "track", "zoom": [1.0, 1.07], "punch": 1.12, "music": "auto", "music_db": -18, "fps": 30,
             "end_pad": 0.4, "sfx": True, "color_rule": None, "opener": False, "cut_fx": None, "loop": True},
    # R2 one-moment replay breakdown: the same source window 4-6 times ("replay" passes), one new annotation per pass
    "replay": {"caption": "bounce", "layout": "track", "zoom": [1.0, 1.0], "punch": 1.1, "music": "auto", "music_db": -20, "fps": 30,
               "end_pad": 0.35, "sfx": True, "color_rule": None, "opener": False, "cut_fx": None, "loop": True},
    # ---- silent visual formats (research/visual_shorts/LESSONS.md section 4): NO voice, music only, 3:4 frame, shots by "dur",
    # devices by "t"; they never loop - they HOLD 1.1-2.5 s after the payoff ("payoff" = t of the decisive frame) and hard-cut
    "duel": {"caption": None, "layout": "track", "zoom": [1.0, 1.03], "punch": 1.1, "music": "gen", "music_db": -6, "fps": 30,
             "end_pad": 0.0, "sfx": True, "color_rule": None, "loop": False, "hold": 2.2, "bpm": 104},
    "twoacts": {"caption": None, "layout": "frame34", "zoom": [1.0, 1.04], "punch": 1.1, "music": "gen", "music_db": -6, "fps": 30,
                "end_pad": 0.0, "sfx": True, "color_rule": None, "loop": False, "hold": 2.0, "bpm": 120},
    "beatcut": {"caption": None, "layout": "frame34", "zoom": [1.0, 1.0], "punch": 1.1, "music": "gen", "music_db": -6, "fps": 30,
                "end_pad": 0.0, "sfx": True, "color_rule": None, "loop": False, "hold": 1.2, "bpm": 128, "beats": "auto", "snap_beats": 0.12},
    "choice": {"caption": None, "layout": "frame34", "zoom": [1.0, 1.03], "punch": 1.1, "music": "gen", "music_db": -8, "fps": 30,
               "end_pad": 0.0, "sfx": True, "color_rule": None, "loop": False, "hold": 2.4, "bpm": 112},
}
SILENT = {"montage", "duel", "twoacts", "beatcut", "choice"}           # music-only formats: no words, shots by "dur", hold after the payoff
FOOTBALL = {"topn", "replay", "duel", "twoacts", "beatcut", "choice"}  # the formats whose references are football: the rights reminder
# the length used ONLY when nothing was measured in the member's niche (`find` / `reverse` / `length` measure the outliers' lengths)
# (library/shorts_playbook/PLAYBOOK.md 3 "Length": fact 30, story 45, commentary 30, list 35, textcomm / montage ~20, silent loops 8-14;
# choice is a rounds format - the visual references run 42-59 s)
FALLBACK_S = {"fact": 30, "commentary": 30, "textcomm": 20, "montage": 20, "topn": 35, "replay": 45, "duel": 12, "twoacts": 14,
              "beatcut": 14, "choice": 50}
LINT_FMT = {"fact": "fact", "commentary": "commentary", "textcomm": "silent", "montage": "silent", "topn": "list", "replay": "story",
            "duel": "silent", "twoacts": "silent", "beatcut": "silent", "choice": "silent"}   # studio.shortslint's format names
SAFE_CAP_Y = 1340      # captions centre at or above this (experts 4a: the Shorts title / channel / sound row covers ~the bottom 400 px)
SAFE_BOTTOM, SAFE_RIGHT = 1500, 940                                    # qc K: nothing below / right of these but the watermark


# STYLES = a look on top of a format ("style" in shorts.json; any key in shorts.json still wins).
# curio = the "curiosity explainer over borrowed clips" commentary format (research/commentary_formats/zver.md; the Zver-style look -
# that name goes in descriptions only, never in the video): ONE wall-to-wall voice at ~3.3 w/s over 6-20 muted clips, 9:16 clips full
# frame, landscape in a ~1:1 box on its own darker blur, 4:5 posts whole at full width, one yellow Title Case word caption at y ~1200,
# one constant music bed, no SFX / cut effects / camera moves, 0-4 hand-drawn devices, hard cut 0.05-0.15 s after the payoff word.
STYLES = {
    "curio": {"layout": "auto", "fit_rules": {"vertical_max": 0.65, "post_max": 1.2, "box_aspect": 1.0},
              "bg": {"blur": 28, "brightness": -0.28, "saturation": 0.85},
              "zoom": [1.0, 1.0], "still_zoom": [1.0, 1.08], "punch": 1.0, "auto_punch": False,
              "caption": "curio", "opener": False, "cut_fx": None, "sfx": False, "grade": None,
              "music": "auto", "music_db": -14, "duck": False, "watermark_y": 1290, "watermark_opacity": 0.5,
              "end_pad": 0.1, "loop": False, "end_check": [0.05, 0.4], "pace": [3.2, 3.6], "max_pause": 0.15,
              "devices_max": 4, "device_gap": 6.0, "hook_max_s": 5.0, "target_fallback": 40, "wps": 3.4},
}
# until studio/shortstyles.py ships the "curio" caption preset: the "word" preset in Title Case at y 1200, every word yellow
CURIO_CAPTION_FALLBACK = ("word", {"y": 1200, "size": 88, "upper": False, "title": True, "stroke": 8, "anim": "pop", "numgroup": True}, "#FFE14A")
NUM_UNITS = {"thousand", "million", "billion", "trillion", "hundred", "percent", "lb", "lbs", "pounds", "kg", "kilograms", "km", "kilometres",
             "kilometers", "miles", "meters", "metres", "feet", "ft", "years", "hours", "minutes", "seconds", "degrees", "tons", "tonnes",
             "dollars", "euros", "mph", "times", "people"}


def merged_cfg(cfg0):
    """format defaults < the style preset < shorts.json"""
    fmt = (cfg0 or {}).get("format", "fact")
    cfg = dict(DEFAULTS.get(fmt, DEFAULTS["fact"]))
    cfg.update(STYLES.get((cfg0 or {}).get("style") or "", {}))
    cfg.update(cfg0 or {})
    return cfg


def wps_of(fmt, style=None):
    """the voice's words per second for a format (studio.shortslint.WPS: edge-tts at the format's rate; a style may set its own)"""
    if style and STYLES.get(style, {}).get("wps"):
        return STYLES[style]["wps"]
    from studio import shortslint as SL
    return SL.WPS.get(LINT_FMT.get(fmt, "fact"), 3.1)


LAYOUT_BOX = {"bars": {"x": 0, "y": 600, "w": 1080, "h": 608, "r": 0},          # L06: the clip between black bars, text above / below
              "window": {"x": 42, "y": 540, "w": 996, "h": 808, "r": 38}}       # L11: rounded window on black


def layout_box(cfg):
    """the clip box of the bars / window layouts (None = full frame)"""
    if cfg.get("layout") not in LAYOUT_BOX:
        return None
    b = dict(LAYOUT_BOX[cfg["layout"]]); b.update(cfg.get("box") or {})
    for k in ("x", "y", "w", "h"):
        b[k] = int(b[k]) // 2 * 2
    return b


_PROBES = {}


def _probe(kind, p, fn):
    """ffprobe answers memoised per file version (path + size + mtime): a build asked the same 3 sources ~30 times (0.3-0.5 s each
    on a busy PC, measured 2026-10-20)"""
    try:
        st = os.stat(p); key = (kind, os.path.abspath(p), st.st_size, st.st_mtime_ns)
    except OSError:
        return fn()
    if key not in _PROBES:
        _PROBES[key] = fn()
    return _PROBES[key]


def _dur(p):
    def go():
        o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout
        try:
            return float(o.strip())
        except ValueError:
            return 0.0
    return _probe("dur", p, go)


def _wh(p):
    def go():
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", p],
                           capture_output=True, text=True).stdout
        n = [int(x) for x in re.findall(r"\d+", o)[:2]]
        return (n[0], n[1]) if len(n) == 2 else (1920, 1080)
    return _probe("wh", p, go)


def _has_audio(p):
    return _probe("aud", p, lambda: bool(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of",
                                                         "csv=p=0", p], capture_output=True, text=True).stdout.strip()))


def _src(slug, s):
    """shot source: project-relative ("pool/x.mp4", "clips/a.mp4"), a pool film name, repo-relative or absolute"""
    for c in (s, P(slug, s), P(slug, "pool", s + ".mp4"), P(slug, "clips", s), os.path.join(ROOT, s)):
        if c and os.path.isfile(c):
            return os.path.abspath(c)
    sys.exit(f"[shorts] source not found: {s}")


# ================================================================ words + times
def load_words(slug, cfg):
    d = jl(P(slug, "words.json"), {"words": []})
    fx = {k.lower(): v for k, v in (cfg.get("fix") or {}).items()}
    return [dict(w, w=fx.get(w["w"].lower(), w["w"])) for w in d["words"]]


def _tok(w):
    return re.sub(r"[^\w$%'-]", "", w.lower()).strip("'")


def when(spec, words, default=None):
    """a time: number, or a spoken word "hole" / "hole#2" / "hole+0.3" / "hole-0.1" / "hole@end" (when it ends)"""
    if spec is None:
        return default
    if isinstance(spec, (int, float)):
        return float(spec)
    m = re.match(r"^(.+?)(?:#(\d+))?(@end)?([+-][\d.]+)?$", str(spec).strip())
    word, nth, end, off = m.group(1), int(m.group(2) or 1), m.group(3), float(m.group(4) or 0)
    target = [_tok(x) for x in word.split()]
    k = 0
    for i in range(len(words)):
        if [_tok(w["w"]) for w in words[i:i + len(target)]] == target:
            k += 1
            if k == nth:
                return round((words[i + len(target) - 1]["e"] if end else words[i]["s"]) + off, 3)
    raise SystemExit(f"[shorts] word '{spec}' is not in the voice-over (words.json)")


def when_after(spec, words, t0, default=None):
    """like when(), but a plain word ("In", no "#n") resolves to its first occurrence AT / AFTER t0 - an "until" word said earlier
    ("in" of "in Europe") ended a rank card 0.1 s after it began (topn test, 2026-10-21)"""
    if spec is None or isinstance(spec, (int, float)) or "#" in str(spec):
        return when(spec, words, default)
    m = re.match(r"^(.+?)(@end)?([+-][\d.]+)?$", str(spec).strip())
    target = [_tok(x) for x in m.group(1).split()]
    off = float(m.group(3) or 0)
    for i in range(len(words)):
        if words[i]["s"] >= t0 - 0.01 and [_tok(w["w"]) for w in words[i:i + len(target)]] == target:
            return round((words[i + len(target) - 1]["e"] if m.group(2) else words[i]["s"]) + off, 3)
    return when(spec, words, default)


def sentence_spans(words):
    out, a = [], 0
    for i, w in enumerate(words):
        if w["w"][-1:] in ".?!" or i == len(words) - 1:
            out.append((a, i + 1)); a = i + 1
    return out


# ================================================================ footage: cut + frame one shot
def _is_hdr(src):
    tr = _probe("trc", src, lambda: subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
                                                    "-of", "csv=p=0", src], capture_output=True, text=True).stdout.strip().strip(","))
    return tr in ("arib-std-b67", "smpte2084")


def fit_vf(src, fit, x=0.5, y=0.5, w=W, h=H, scale=1.0, aspect=1.0, bg=None, xk=None):
    """ffmpeg filter (input [0:v] -> output) that frames any source for a w x h canvas.
    bg = {"blur", "brightness", "saturation"} of the blurred copy under contain / blur / band / frame34 / box (curio: darker)"""
    sw, sh = _wh(src)
    if fit == "auto":
        fit = "cover"
    if fit == "track" and xk:                               # focus-aware cover: the crop follows the subject (keys from track_x)
        return f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}:(iw-{w})*({_x_expr(xk)}):(ih-{h})*{y},setsar=1"
    if fit in ("cover", "track"):
        return f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}:(iw-{w})*{x}:(ih-{h})*{y},setsar=1"
    b = dict({"blur": 28, "brightness": -0.13, "saturation": 0.9}, **(bg or {}))
    bg = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur={int(b['blur'])}:3,"
          f"eq=brightness={b['brightness']}:saturation={b['saturation']}")
    if fit == "box":                                        # curio: a focus-aware ~1:1 crop (x / y = where the action is), centred
        bh = min(h, int(round(w / max(float(aspect or 1.0), 0.3)))) // 2 * 2
        fg = f"scale={w}:{bh}:force_original_aspect_ratio=increase,crop={w}:{bh}:(iw-{w})*{x}:(ih-{bh})*{y}"
        return f"split[a][b];[a]{bg}[bg];[b]{fg}[fg];[bg][fg]overlay=0:(H-h)/2,setsar=1"
    if fit == "contain":                                    # the whole picture inside w x h, on its own blurred copy
        fg = f"scale={w}:{h}:force_original_aspect_ratio=decrease"
        return f"split[a][b];[a]{bg}[bg];[b]{fg}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1"
    if fit == "band":                                       # RippleEffect: a band of the clip over its own blurred copy (torn edges in HTML)
        bh = int(h * 0.40 * scale) // 2 * 2
        fg = f"scale=-2:{bh},crop='min(iw,{w})':{bh}:(iw-min(iw\\,{w}))*{x}:0"
        return f"split[a][b];[a]{bg}[bg];[b]{fg}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1"
    if fit == "frame34":
        fh = int(w * 4 / 3 * scale) // 2 * 2
        fg = f"scale={w}:{fh}:force_original_aspect_ratio=increase,crop={w}:{fh}:(iw-{w})*{x}:(ih-{fh})*{y}"
        return f"split[a][b];[a]{bg}[bg];[b]{fg}[fg];[bg][fg]overlay=0:(H-h)/2,setsar=1"
    fw = int(w * scale) // 2 * 2                           # blur: full width on its blurred copy
    return f"split[a][b];[a]{bg}[bg];[b]scale={fw}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1"


def _is_still(p):
    return p.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))


GRADES = {"crisp": "eq=contrast=1.07:saturation=1.1:brightness=-0.012,unsharp=5:5:0.65:3:3:0",   # L03 / L07: slightly crisper
          # visual C: the revenge payoff (cold slow-mo on the beaten villain) / the B&W strobe or flashback
          "cold": "eq=saturation=0.25:contrast=1.1:brightness=-0.02,colorbalance=bs=0.14:ms=0.07:hs=0.03",
          "bw": "hue=s=0,eq=contrast=1.12", "grey": "hue=s=0,eq=contrast=0.95:brightness=0.02"}


def blur_pre(blurs, src, a, dur):
    """ffmpeg filters (before framing) that blur the blurbox rects of this source while source time [a, a+dur] overlaps them"""
    out, sw, sh = "", None, None
    base = os.path.splitext(os.path.basename(src))[0]
    for j, bz in enumerate(blurs or []):
        s = str(bz.get("src", "")).replace("\\", "/")
        if s and os.path.splitext(os.path.basename(s))[0] != base:
            continue
        lo, hi = float(bz.get("a", 0)), float(bz.get("b", 1e9))
        if hi < a or lo > a + dur:
            continue
        if sw is None:
            sw, sh = _wh(src)
        for r_i, r in enumerate(bz.get("rects") or []):
            x, y, w, h = (r["x"], r["y"], r["w"], r["h"]) if isinstance(r, dict) else r
            if max(x, y, w, h) <= 1.0:
                x, y, w, h = x * sw, y * sh, w * sw, h * sh
            x, y = int(max(0, x)), int(max(0, y)); w, h = int(min(w, sw - x)) // 2 * 2, int(min(h, sh - y)) // 2 * 2
            if w < 4 or h < 4:
                continue
            st = int(bz.get("strength", 18)); L = f"bz{j}_{r_i}"
            en = "" if (dur == 0 or (lo <= a and hi >= a + dur)) else f":enable='between(t,{max(lo - a, 0):.3f},{hi - a:.3f})'"
            out += (f"split[{L}a][{L}b];[{L}b]crop={w}:{h}:{x}:{y},boxblur={min(st, w // 4, h // 4)}:2[{L}c];"
                    f"[{L}a][{L}c]overlay={x}:{y}{en},")
    return out


def cut_shot(src, a, dur, out, fit="cover", x=0.5, y=0.5, speed=1.0, fps=30, w=W, h=H, pre="", scale=1.0, grade=None, blur="",
             aspect=1.0, bg=None, xk=None):
    need = dur * speed + 0.25
    vf = (blur or "") + (pre or "") + fit_vf(src, fit, x, y, w, h, scale, aspect, bg, xk)
    tm = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"
          if not _is_still(src) and _is_hdr(src) else "")
    # slow passes (replays at 0.35-0.6x) blend neighbouring frames instead of repeating each one 2-3 times (judder)
    slow = f",framerate=fps={fps}" if speed < 0.75 and not _is_still(src) else ""
    post = (f",setpts=PTS/{speed}{slow}" if speed != 1.0 else "") + (f",{GRADES.get(grade, grade)}" if grade else "") + f",fps={fps},format=yuv420p"
    inp = ["-loop", "1", "-t", f"{dur + 0.3:.3f}", "-i", src] if _is_still(src) else ["-ss", f"{max(a, 0):.3f}", "-t", f"{need:.3f}", "-i", src]
    cmd = ["ffmpeg", "-v", "error", "-y", *inp, "-an", "-filter_complex", f"[0:v]{tm}{vf}{post}[o]", "-map", "[o]", "-t", f"{dur + 0.2:.3f}",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-g", str(fps), "-keyint_min", str(fps), "-sc_threshold", "0", "-movflags", "+faststart", out]
    run(cmd)


def dirty_times(path, dur, drift=False):
    """source cuts / black frames (drift=True: slow dissolves - also fires on big camera moves) inside the seen part of a cut clip"""
    from studio.clean_cuts import scores, bad_times, drift_times
    if drift:
        bad = drift_times(path, 0, dur + 0.05)
    else:
        sc = scores(path, 0, dur + 0.05)
        ys = sorted(y for _, _, y in sc)
        if ys and ys[len(ys) // 2] < 30:                  # a dark clip (night, space, black studio): only real cuts count
            sc = [(t, v, 128) for t, v, _ in sc]
        bad = bad_times(sc)
    return sorted(round(t, 2) for t in bad if 0.06 < t < dur - 0.02)


def clean_in(src, a, need, span=10.0):
    """nearest in-point to `a` whose [in, in+need] has no source cut (searches +-span s, like studio.clean_cuts)"""
    from studio.clean_cuts import scores, bad_times, clean_window
    lo = max(0.0, a - span); hi = min(_dur(src), a + need + span)
    bad = sorted(lo + t for t in bad_times(scores(src, lo, hi - lo)))
    return clean_window(bad, a, need + 0.1, lo, hi)


# ================================================================ the hook frame: the most striking MOVING moment of the first clip
def _gray_frames(src, a, dur, fps=10, w=96, h=170, pre=""):
    """small grey + colour frames of src [a, a+dur] (numpy (n, h, w) luma, (n,) colourfulness)"""
    import numpy as np
    vf = f"{pre or ''}fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    if _is_still(src):
        inp = ["-loop", "1", "-t", f"{dur:.3f}", "-i", src]
    else:
        inp = ["-ss", f"{max(a, 0):.3f}", "-t", f"{dur:.3f}", "-i", src]
    raw = subprocess.run(["ffmpeg", "-v", "error", *inp, "-vf", vf + ",format=rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
    if not raw:
        return np.zeros((0, h, w)), np.zeros(0)
    rgb = np.frombuffer(raw, np.uint8)[: len(raw) // (w * h * 3) * w * h * 3].reshape(-1, h, w, 3).astype(float)
    luma = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rg = rgb[..., 0] - rgb[..., 1]; yb = 0.5 * (rgb[..., 0] + rgb[..., 1]) - rgb[..., 2]
    colf = np.sqrt(rg.std(axis=(1, 2)) ** 2 + yb.std(axis=(1, 2)) ** 2) + 0.3 * np.sqrt(rg.mean(axis=(1, 2)) ** 2 + yb.mean(axis=(1, 2)) ** 2)
    return luma, colf


def frame_strength(luma, colf, i, fps=10, win=0.6):
    """how striking frame i is as an opening frame: motion over the next `win` s + centre contrast + colour, minus darkness.
    -> (score, motion, contrast, mean luma)"""
    import numpy as np
    n = len(luma)
    if n == 0:
        return 0.0, 0.0, 0.0, 0.0
    j = min(n - 1, i + max(1, int(win * fps)))
    seg = luma[i:j + 1]
    motion = float(np.abs(np.diff(seg, axis=0)).mean()) if len(seg) > 1 else 0.0
    h, w = luma.shape[1:]
    c = luma[i, int(h * 0.2):int(h * 0.8), int(w * 0.15):int(w * 0.85)]
    contrast = float(c.std()); mean = float(luma[i].mean())
    score = min(motion, 14.0) + 0.06 * contrast + 0.04 * float(colf[i]) - (6.0 if mean < 32 else 0.0) - (4.0 if contrast < 14 else 0.0)
    return round(score, 2), round(motion, 2), round(contrast, 1), round(mean, 1)


def hook_start(src, a, need, back=1.0, fwd=2.5, speed=1.0, pre=""):
    """the in-point near `a` (a-back .. a+fwd) whose first 0.6 s is the most striking MOVING moment (MEMBER_SIM: 3 of 5 shorts
    opened on a weak frame picked by word timing only). -> (new_in, info dict); new_in == a when nothing is clearly better"""
    if _is_still(src):
        return a, None
    sd = _dur(src); lo = max(0.0, a - back); hi = max(lo, min(a + fwd, sd - need * speed - 0.1))
    luma, colf = _gray_frames(src, lo, hi - lo + 0.8, pre=pre)
    if len(luma) < 4:
        return a, None
    fps = 10
    try:                                   # a source cut is a huge "motion" spike: never start the hook on / just before one
        from studio.clean_cuts import scores, bad_times
        cuts_ = [lo + c for c in bad_times(scores(src, lo, hi - lo + need * speed + 0.2))]
    except Exception:
        cuts_ = []
    cand = []
    for i in range(0, int((hi - lo) * fps) + 1):
        if i >= len(luma):
            break
        t = lo + i / fps
        if any(t - 0.05 <= c <= t + min(need * speed, 1.5) for c in cuts_):
            continue
        sc, mo, ct, mn = frame_strength(luma, colf, i, fps)
        cand.append((sc - 0.8 * abs(t - a), t, sc, mo, ct, mn))       # stay close to the planned word / moment
    if not cand:
        return a, None
    base = min(cand, key=lambda c: abs(c[1] - a))
    best = max(cand, key=lambda c: c[0])
    info = {"in_was": round(a, 2), "score_was": base[2], "motion_was": base[3], "contrast_was": base[4]}
    if best[0] > base[0] + 1.0 and best[2] > base[2] * 1.2 and abs(best[1] - a) > 0.15:
        info.update({"in": round(best[1], 2), "score": best[2], "motion": best[3], "contrast": best[4], "moved": True})
        return round(best[1], 2), info
    info.update({"in": round(a, 2), "score": base[2], "motion": base[3], "contrast": base[4], "moved": False})
    return a, info


def frame0_check(path, fps=30, box=None):
    """frame 0 of a cut clip / the render: (weak?, text) - black, a flat title card or a still frame makes people swipe (4b-C).
    box = the clip box of the bars / window layouts (only the picture counts, not the black around it)"""
    pre = f"crop={box['w']}:{box['h']}:{box['x']}:{box['y']}," if box else ""
    luma, colf = _gray_frames(path, 0, 0.6, pre=pre)
    if len(luma) == 0:
        return True, "frame 0 could not be read"
    sc, mo, ct, mn = frame_strength(luma, colf, 0, 10)
    why = [w for w, bad in (("dark / black", mn < 32), ("flat (low contrast: a card or a plain wall?)", ct < 18),
                            ("still (no motion in the first 0.6 s)", mo < 1.2)) if bad]
    return bool(why), f"luma {mn:.0f}, contrast {ct:.0f}, motion {mo:.1f}" + (" -> WEAK: " + ", ".join(why) if why else " -> ok")


# ================================================================ focus-aware COVER crop ("fit": "track"): fill 9:16, follow the subject
TRACK_FORMATS = {"fact", "topn", "replay", "duel"}      # landscape sources default to "track" (experts: fill 9:16, bands look like reposts)


def track_x(src, a, dur, w=W, h=H, pre="", fps=6):
    """where the subject is in a landscape source, over [a, a+dur] (source seconds): saliency = motion (frame difference) + colour /
    contrast distinctness + a weak centre prior; per frame the column centroid + the width holding the central 70 % of the mass.
    -> {"keys": [[t, X], ...] (X = crop offset 0-1 for ffmpeg, smoothed + rate-limited = a slow pan), "spread": median subject width
    (fraction of the source width), "cw": the 9:16 crop's width fraction, "mode": "track" | "texture" | "wide"}"""
    import numpy as np
    sw, sh = _wh(src)
    if pre:
        try:
            probe = subprocess.run(["ffmpeg", "-v", "error", *([] if _is_still(src) else ["-ss", f"{max(a, 0):.3f}"]), "-i", src, "-frames:v", "1",
                                    "-vf", pre.rstrip(",") + ",scale=-2:64", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
            ph = 64; pw = len(probe) // ph if probe else 0
            if pw:
                sw, sh = pw, ph
        except Exception:
            pass
    cw = min(1.0, w / (sw * h / max(sh, 1)))                    # the cover crop's width as a fraction of the (pre-cropped) source
    if cw >= 0.98:
        return {"keys": [[0.0, 0.5]], "spread": 1.0, "cw": cw, "mode": "track"}
    gw = 192; gh = max(8, int(round(gw * sh / sw / 2)) * 2)
    vf = f"{pre or ''}fps={fps},scale={gw}:{gh},format=rgb24"
    inp = ["-loop", "1", "-t", "0.5", "-i", src] if _is_still(src) else ["-ss", f"{max(a, 0):.3f}", "-t", f"{max(dur, 0.3):.3f}", "-i", src]
    raw = subprocess.run(["ffmpeg", "-v", "error", *inp, "-vf", vf, "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(raw) // (gw * gh * 3)
    if n == 0:
        return {"keys": [[0.0, 0.5]], "spread": 1.0, "cw": cw, "mode": "track"}
    fr = np.frombuffer(raw[:n * gw * gh * 3], np.uint8).reshape(n, gh, gw, 3).astype(float)
    xs = (np.arange(gw) + 0.5) / gw
    prior = 1.0 - 0.3 * np.abs(xs - 0.5) * 2                    # a weak centre prior (subjects are usually framed near the middle)
    kw = max(3, gw // 20)
    cent, spread, flat = [], [], []
    for i in range(n):
        f = fr[i]
        col = _spectral_saliency(f)                                            # objects stand out from the picture's texture
        sal = col
        if i > 0:
            mot = np.abs(f - fr[i - 1]).sum(axis=2)
            mot = np.clip(mot - np.median(mot), 0, None)                       # minus the global (camera) motion
            if mot.max() > 8:
                sal = 0.5 * col + 0.5 * mot / mot.max()
        p_ = np.convolve((sal ** 2).sum(axis=0) * prior, np.ones(kw) / kw, mode="same")
        pk = int(np.argmax(p_)); top = p_[pk]
        l_ = pk
        while l_ > 0 and p_[l_ - 1] > 0.5 * top:
            l_ -= 1
        r_ = pk
        while r_ < gw - 1 and p_[r_ + 1] > 0.5 * top:
            r_ += 1
        seg = p_[l_:r_ + 1]
        cent.append(float((xs[l_:r_ + 1] * seg).sum() / (seg.sum() + 1e-9)))
        spread.append(float(xs[r_] - xs[l_] + 1.0 / gw))
        flat.append(float(top / (p_.mean() + 1e-9)))
    cent = np.array(cent)
    if len(cent) >= 5:                                          # median then exponential smoothing (detector jitter)
        cent = np.array([np.median(cent[max(0, i - 2):i + 3]) for i in range(len(cent))])
    sm = [cent[0]]
    for c_ in cent[1:]:
        sm.append(sm[-1] + 0.35 * (c_ - sm[-1]))
    vmax = 0.10 / fps                                           # slow pan: at most 10 % of the source width per second
    lim = [sm[0]]
    for c_ in sm[1:]:
        lim.append(lim[-1] + max(-vmax, min(vmax, c_ - lim[-1])))
    spr = float(np.median(spread)); fl = float(np.median(flat))
    mode = "texture" if fl < 1.45 else ("wide" if spr > cw * 1.4 else "track")
    if mode == "texture":                                       # no single subject (clouds, crowds, grass): hold the mass centre still
        lim = [float(np.mean(lim))] * len(lim)
    X = [min(1.0, max(0.0, (c_ - cw / 2) / max(1e-6, 1 - cw))) for c_ in lim]
    step = max(1, int(round(fps * 0.5)))                        # a key every 0.5 s (+ the last one)
    keys = [[round(i / fps, 2), round(X[i], 3)] for i in range(0, len(X), step)]
    if keys[-1][0] < round((len(X) - 1) / fps, 2):
        keys.append([round((len(X) - 1) / fps, 2), round(X[-1], 3)])
    return {"keys": keys, "spread": round(spr, 3), "cw": round(cw, 3), "mode": mode, "peak": round(fl, 2)}


def _spectral_saliency(rgb):
    """spectral-residual saliency (Hou & Zhang 2007) of an RGB frame (numpy h x w x 3, float) -> h x w map 0-1: what sticks out of the
    picture's own texture (an astronaut against the module, a station against the clouds), not just what is bright or big"""
    import numpy as np
    g = rgb.mean(axis=2)
    h, w = g.shape
    out = np.zeros_like(g)
    for ch in (g, rgb[..., 0] - rgb[..., 1], 0.5 * (rgb[..., 0] + rgb[..., 1]) - rgb[..., 2]):
        F = np.fft.fft2(ch - ch.mean())
        A = np.log(np.abs(F) + 1e-6); Ph = np.angle(F)
        k = np.ones((3, 3)) / 9.0
        Ab = A.copy()                                             # 3x3 box blur of the log spectrum (wrap-around)
        Ab = sum(np.roll(np.roll(A, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.0
        S = np.abs(np.fft.ifft2(np.exp((A - Ab) + 1j * Ph))) ** 2
        out += S / (S.max() + 1e-9)
    for _ in range(3):                                            # a soft blur (the map is speckled)
        out = (out + np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 5.0
    return out / (out.max() + 1e-9)


def _x_expr(keys, speed=1.0):
    """piecewise-linear ffmpeg expression of t for the crop offset (commas escaped for a filtergraph)"""
    if len(keys) == 1 or all(abs(k[1] - keys[0][1]) < 0.004 for k in keys):
        return f"{keys[0][1]:.4f}"
    e = f"{keys[-1][1]:.4f}"
    for (t0, x0), (t1, x1) in reversed(list(zip(keys, keys[1:]))):
        e = f"if(lt(t\\,{t1:.3f})\\,{x0:.4f}+({x1 - x0:.4f})*(t-{t0:.3f})/{max(t1 - t0, 0.01):.3f}\\,{e})"
    return e


# ================================================================ the HOOK from the whole candidate pool (not only shot 0's clip)
def _pool_files(slug):
    out = []
    for d in ("pool", "src", "clips"):
        for f in sorted(glob.glob(P(slug, d, "*"))):
            b = os.path.basename(f).lower()
            if b.startswith("_") or "_sheet" in b or not b.endswith((".mp4", ".mov", ".webm", ".mkv")):
                continue
            out.append(f)
    return out


def hook_pool(slug, subject=None, top=6, apply=False, dur=None):
    """scan EVERY clip of the project (pool/ src/ clips/) for the most striking MOVING moment of the subject the first line names:
    each clip at 5 fps -> candidate starts every 0.5 s scored by frame_strength (motion over the next 0.6 s + contrast + colour, no
    source cut inside the hook window, not dark); the best 8 per clip get a SigLIP relevance score against the subject text (default:
    script.txt sentence 1). score = strength + 1.5 x relevance (both as z-scores) -> out/hook_pool.jpg (the top N to LOOK at) +
    out/hook_pool.json; --apply puts the winner on shot 0 ("src", "in", "lock")"""
    import numpy as np
    cfg = jl(P(slug, "shorts.json"), {}) or {}
    if not subject:
        from studio import shortslint as SL
        sents = SL.sentences(_script_text(slug))
        subject = sents[0] if sents else (cfg.get("topic") or slug)
    words = load_words(slug, cfg)
    if dur is None:
        shots = cfg.get("shots") or []
        try:
            dur = when(shots[1].get("at", shots[1].get("t")), words) if len(shots) > 1 and words else 2.5
        except SystemExit:
            dur = 2.5
    dur = max(1.0, min(float(dur), 4.0))
    files = _pool_files(slug)
    if not files:
        sys.exit(f"[hook] no clips in projects/{slug}/pool, src or clips")
    fps = 5; cands = []
    print(f"[hook] subject: \"{subject}\" - {len(files)} clips, hook window {dur:.1f} s")
    for f in files:
        L = _dur(f)
        luma, colf = _gray_frames(f, 0, L, fps=fps, w=170, h=96)
        n = len(luma)
        if n < fps * 2:
            continue
        d = np.r_[0, np.abs(np.diff(luma, axis=0)).mean(axis=(1, 2))]
        med = float(np.median(d[1:])) if n > 2 else 0.0
        cut = d > max(22.0, 4 * med)                             # source cuts / flashes: never inside the hook window
        per = []
        for i in range(0, n - int(dur * fps), max(1, fps // 2)):
            j = i + int(dur * fps)
            if cut[i + 1:j + 1].any():
                continue
            sc, mo, ct, mn = frame_strength(luma, colf, i, fps)
            if mn < 30:
                continue
            per.append((sc, i / fps, mo, ct))
        per.sort(reverse=True)
        keep = []
        for c_ in per:                                           # the best 8 of this clip, >= 2 s apart
            if all(abs(c_[1] - k[1]) >= 2.0 for k in keep):
                keep.append(c_)
            if len(keep) >= 8:
                break
        cands += [{"src": os.path.relpath(f, P(slug)).replace("\\", "/"), "path": f, "in": round(t, 2), "strength": round(sc, 2),
                   "motion": mo, "contrast": ct} for sc, t, mo, ct in keep]
    if not cands:
        sys.exit("[hook] no usable moving window in the pool")
    from PIL import Image
    from studio import gate as G
    M = G._load()
    imgs = []
    td = tempfile.mkdtemp(prefix="hookpool_")
    for k, c_ in enumerate(cands):
        o = os.path.join(td, f"{k}.jpg")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{c_['in'] + min(0.4, dur / 3):.2f}", "-i", c_["path"], "-frames:v", "1", "-vf", "scale=384:-2", o])
        imgs.append(Image.open(o).convert("RGB") if os.path.exists(o) else Image.new("RGB", (384, 216)))
    if M:
        import torch
        te = G._text_emb(M, [subject])
        sims = []
        for b0 in range(0, len(imgs), 16):
            with torch.no_grad():
                ie = torch.nn.functional.normalize(M["m"].get_image_features(**M["p"](images=imgs[b0:b0 + 16], return_tensors="pt")).float(), dim=-1)
            sims += (ie @ te.T).squeeze(1).tolist()
    else:
        print("[hook] the picture model is not available: strength only (check relevance by eye)")
        sims = [0.0] * len(cands)
    st = np.array([c_["strength"] for c_ in cands]); rl = np.array(sims)
    z = lambda v: (v - v.mean()) / (v.std() + 1e-6)
    tot = z(st) + 2.0 * z(rl) if M else z(st)
    for c_, r_, t_ in zip(cands, rl, tot):
        c_["relevance"] = round(float(r_), 4); c_["score"] = round(float(t_), 2)
    order = sorted(range(len(cands)), key=lambda k: -cands[k]["score"])
    best = [cands[k] for k in order[:top]]
    from PIL import ImageDraw
    tw = 384; th = max(im.height for im in imgs)
    sheet = Image.new("RGB", (tw * min(3, len(best)), ((len(best) + 2) // 3) * (th + 22)), "#111"); dr = ImageDraw.Draw(sheet)
    for i, c_ in enumerate(best):
        x, y = (i % 3) * tw, (i // 3) * (th + 22)
        sheet.paste(imgs[order[i]], (x, y + 22))
        dr.text((x + 4, y + 4), f"#{i + 1} {c_['src']} @ {c_['in']}s  score {c_['score']} (motion {c_['motion']}, rel {c_['relevance']:.3f})", fill="yellow")
    os.makedirs(P(slug, "out"), exist_ok=True)
    sheet.save(P(slug, "out", "hook_pool.jpg"), quality=85)
    json.dump({"subject": subject, "dur": dur, "candidates": [{k: v for k, v in c_.items() if k != "path"} for c_ in sorted(cands, key=lambda c: -c["score"])]},
              open(P(slug, "out", "hook_pool.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    shutil.rmtree(td, ignore_errors=True)
    print(f"{'#':>2} {'score':>6} {'motion':>6} {'rel':>6}  src @ in")
    for i, c_ in enumerate(best):
        print(f"{i + 1:>2} {c_['score']:>6} {c_['motion']:>6} {c_['relevance']:>6.3f}  {c_['src']} @ {c_['in']}")
    print(f"[hook] LOOK at projects/{slug}/out/hook_pool.jpg - the winner must SHOW the subject of line 1 doing something")
    if apply and cfg.get("shots"):
        w_ = best[0]; s0 = cfg["shots"][0]
        s0.update({"src": w_["src"], "in": w_["in"], "lock": True})
        for k_ in ("x", "y", "fit", "aspect", "pre", "speed"):
            s0.pop(k_, None)
        json.dump(cfg, open(P(slug, "shorts.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"[hook] shot 0 <- {w_['src']} @ {w_['in']} (lock; the focus-aware crop frames it)")
    return best


# ================================================================ replay passes + beat grid (football R2 / visual D)
def expand_replays(shots):
    """a shot with "replay": [{"dur", "speed", "pre", "in", "zoom", "x", "y"}, ...] = several passes of the SAME source window (R2),
    each with its own speed / punch-in crop; passes after the first follow on by their "dur" (or their own "at" word).
    "rewind": true on the shot = a rewind whoosh + blur between passes."""
    out = []
    for s in shots:
        if not s.get("replay"):
            out.append(dict(s)); continue
        base = {k: v for k, v in s.items() if k not in ("replay", "rewind")}
        for j, p in enumerate(s["replay"]):
            sub = dict(base)
            if j > 0:
                sub.pop("at", None); sub.pop("t", None)
                if s.get("rewind", True):
                    sub["_rewind"] = True
            sub.update(p); sub["_pass"] = j + 1; sub.setdefault("lock", True)
            out.append(sub)
    return out


def beat_grid(cfg, slug, total, drop):
    """beat times for "beats": "auto" | <bpm>: the generated bed's own grid (its kick enters at the drop) or librosa on the track"""
    b = cfg.get("beats")
    if not b:
        return None, None
    if isinstance(b, (int, float)) and not isinstance(b, bool) and b > 30:
        bpm = float(b)
    elif cfg.get("music") == "gen" or (cfg.get("music") == "auto" and not glob.glob(os.path.join(MUSIC, "*.mp3"))):
        bpm = float(cfg.get("bpm", 96))
    else:
        f = pick_music(dict(cfg), slug, total, drop)
        try:
            import librosa, numpy as np
            y, sr = librosa.load(f, sr=22050, mono=True, duration=total + 5)
            tempo, fr = librosa.beat.beat_track(y=y, sr=sr)
            ts = [round(float(x), 3) for x in librosa.frames_to_time(fr, sr=sr)]
            return ts, float(np.atleast_1d(tempo)[0])
        except Exception as ex:
            print(f"[shorts] beat tracking failed ({str(ex)[:60]}) - no beat snapping"); return None, None
    step = 60.0 / bpm; t0 = (drop or 0.0) % step
    return [round(t0 + k * step, 3) for k in range(int((total + 4) / step) + 2)], bpm


# ================================================================ devices the format recipes use that studio/shortstyles.py may not have yet
def _fb_rankcard(D, t, dur=0.8, n=1, text=None, sub="NUMBER", **_):
    """R1 rank card (fallback until shortstyles ships "rankcard"): full black card, one big numeral, hard cut in / out"""
    i = D.uid("rk")
    D.els.append(f'<div id="{i}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="29" style="inset:0;background:#000;'
                 f'z-index:31;display:flex;flex-direction:column;align-items:center;justify-content:center">'
                 f'<div style="font-family:STxt;font-weight:800;font-size:400px;line-height:1;color:#fff">{esc(str(text or n))}</div>'
                 + (f'<div style="font-family:STxt;font-weight:800;font-size:40px;letter-spacing:.3em;color:rgba(255,255,255,.6);margin-top:18px">'
                    f'{esc(sub)}</div>' if sub else "") + '</div>')
    D.hide_caps(t, t + dur)
    D.sfx(t, "impact", 0.2); D.sfx(t - 0.2, "whoosh", 0.12)
    D._planned = getattr(D, "_planned", set()) | {round(t, 3), round(t + dur, 3)}


def _fb_pill(D, t, dur, text="", y=170, color="#E53935", size=40, **_):
    """R4 chapter pill (fallback): a red label at the top that holds"""
    SS.label(D, t, dur, text=str(text).upper(), pos="top", y=y, anim="wipe", color=color, fg="#fff", size=size)


def _fb_strobe(D, t, dur=0.6, every=2, **_):
    """visual C/D impact flicker (fallback): alternate dark frames; max one per short (photosensitivity)"""
    fps = getattr(D, "fps", 30); k = 0; step = every / fps
    while k * step < dur:
        if k % 2 == 0:
            SS.flash(D, t + k * step, step, 0.55, color="#000")
        k += 1


FALLBACK_DEVICES = {"rankcard": _fb_rankcard, "pill": _fb_pill, "strobe": _fb_strobe}


# ================================================================ audio: voice + music bed + clip sound + sfx -> one loud master
_BED_V = 1                                                     # bump when gen_bed's sound changes (invalidates the cache)


def gen_bed(out, total, drop=None, bpm=96, seed=7):
    """a simple original music bed: warm pad chords; at `drop` a soft kick + bass + hats come in (the payoff lands on the beat).
    Cached in %TEMP%/rona_beds by its parameters: a rebuild re-used to synthesise + encode it again (3.5 s)."""
    import hashlib
    cdir = os.path.join(tempfile.gettempdir(), "rona_beds"); os.makedirs(cdir, exist_ok=True)
    key = hashlib.md5(json.dumps([_BED_V, round(total, 3), None if drop is None else round(drop, 3), bpm, seed]).encode()).hexdigest()[:16]
    cached = os.path.join(cdir, key + ".mp3")
    if os.path.exists(cached) and os.path.getsize(cached) > 1000:
        shutil.copy(cached, out); return out
    _gen_bed(out, total, drop, bpm, seed)
    try:
        shutil.copy(out, cached + ".tmp"); os.replace(cached + ".tmp", cached)
    except OSError:
        pass
    return out


def _gen_bed(out, total, drop=None, bpm=96, seed=7):
    import numpy as np
    sr = 44100; n = int(total * sr) + sr; t = np.arange(n) / sr
    beat = 60.0 / bpm; bar = beat * 4
    roots = [57, 53, 60, 55]                                   # A minor - F - C - G (midi), one chord per bar
    f = lambda m: 440.0 * 2 ** ((m - 69) / 12)
    pad = np.zeros(n)
    for k in range(int(total / bar) + 2):
        a, b = int(k * bar * sr), min(n, int((k + 1) * bar * sr) + int(0.3 * sr))
        if a >= n:
            break
        r = roots[k % 4]; seg = t[a:b] - t[a]
        env = np.minimum(1, seg / 0.6) * np.minimum(1, (seg[::-1]) / 0.5)
        for m, v in ((r, .5), (r + (3 if r in (57,) else 4), .3), (r + 7, .35), (r - 12, .4)):
            ph = 2 * np.pi * f(m) * seg
            pad[a:b] += v * env * (np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph + 0.3))
    pad *= 0.16
    mix = pad.copy()
    if drop is not None and drop < total:
        rng = np.random.default_rng(seed)
        k0 = drop
        kk = 0
        while k0 < total + beat:
            a = int(k0 * sr)
            if a >= n:
                break
            L = min(n - a, int(0.35 * sr)); s = np.arange(L) / sr
            kick = np.sin(2 * np.pi * (48 + 90 * np.exp(-s * 28)) * s) * np.exp(-s * 9)
            mix[a:a + L] += 0.55 * kick
            r = roots[int(k0 / bar) % 4]
            Lb = min(n - a, int(beat * 0.9 * sr)); sb = np.arange(Lb) / sr
            mix[a:a + Lb] += 0.22 * np.sin(2 * np.pi * f(r - 24) * sb) * np.exp(-sb * 2.5)
            h = int((k0 + beat / 2) * sr)
            if h < n:
                Lh = min(n - h, int(0.05 * sr))
                mix[h:h + Lh] += 0.05 * rng.standard_normal(Lh) * np.exp(-np.arange(Lh) / sr * 90)
            k0 += beat; kk += 1
        sw = int(max(drop - 0.5, 0) * sr)                       # a short swell into the drop
        e = int(drop * sr)
        if e > sw:
            mix[sw:e] += 0.06 * np.random.default_rng(seed + 1).standard_normal(e - sw) * np.linspace(0, 1, e - sw) ** 2
    mix = mix[:int(total * sr)]
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.7
    import wave
    tmp = out + ".wav"
    with wave.open(tmp, "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(sr); wv.writeframes((mix * 32767).astype("<i2").tobytes())
    run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "lowpass=f=6000", "-ac", "2", "-b:a", "192k", out]); os.remove(tmp)
    return out


def pick_music(cfg, slug, total, drop):
    m = cfg.get("music")
    if not m:
        return None
    if m == "gen":
        return gen_bed(P(slug, "hf_short", "media", "bed.mp3"), total + 0.5, drop, bpm=float(cfg.get("bpm", 96)))
    if m == "auto":
        fs = sorted(glob.glob(os.path.join(MUSIC, "*.mp3")) + glob.glob(os.path.join(MUSIC, "*.wav")))
        if not fs:                                          # never ship a short without a bed: make an original one
            print("[shorts] library/music is empty -> generated music bed (add .mp3 tracks to library/music to use your own)")
            return gen_bed(P(slug, "hf_short", "media", "bed.mp3"), total + 0.5, drop, bpm=float(cfg.get("bpm", 96)))
        mood = (cfg.get("mood") or "").lower()
        hit = [f for f in fs if mood and mood in os.path.basename(f).lower()]
        return (hit or fs)[sum(map(ord, slug)) % len(hit or fs)]
    return m if os.path.isabs(m) else (P(slug, m) if os.path.exists(P(slug, m)) else os.path.join(ROOT, m))


def mix_audio(slug, out, total, voice, music, music_db, drop, clips, sfx, lufs=-14.0, gain=None, end_fade=0.0, duck_clips=False,
              music_stop=None, duck=True):
    """voice + ducked music (+ swell from the drop) + clip sound + quiet sfx -> loudnorm 2-pass -> out (m4a)
    gain = an ffmpeg volume expression of t for the music (replaces music_db + the drop boost; the Podcast Reaper's bed -> tail swell);
    end_fade = fade the whole mix out over the last end_fade s; duck_clips = no voice: the music ducks under the clips' own sound;
    sfx = [(file, t, vol[, skip_s[, dur_s]])] (skip / dur: play only part of the file, e.g. a riser up to its peak)
    The mix runs the safe way (studio/ffmix.py): on ffmpeg 7+ the graph comes from a file, every sfx is opened inside it and the
    seeked clips (-ss / -t) are decoded first (one -i per sound could freeze near the end; a -t clip input made the output stop at
    the end of the first clip in up to 17 runs of 20 - exit code 0), a mix that stops moving is restarted the other way; ffmpeg 5 / 6
    keep this one command. The ducked bed's compressor gets both inputs padded past the end and is cut after (it stopped at
    whichever input ended first: the bed's last ~0.05 s changed from run to run, on ffmpeg 6.1 too)."""
    from studio import ffmix as FM
    ins, fl, labs = [], [], []
    sounds, spans = [], {}                                   # the sfx inputs (opened inside the graph on the graph-file way)
    nin = lambda: sum(1 for x in ins if x == "-i") - 1
    key = None
    if voice:
        ins += ["-i", voice]
        fl.append(f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_len={int(total * 48000) + 1},atrim=0:{total:.3f},asplit=2[vo][key]"); labs.append("[vo]"); key = "[key]"
    clabs = []
    for j, (src, a, t, d, vol, speed) in enumerate(clips):
        ins += ["-ss", f"{a:.3f}", "-t", f"{d * speed + 0.1:.3f}", "-i", src]; k = nin()
        tempo = f",atempo={max(speed, 0.5)}" if speed != 1.0 else ""
        fl.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo{tempo},atrim=0:{d:.3f},afade=t=in:d=0.03,afade=t=out:st={max(d - 0.05, 0):.3f}:d=0.05,"
                  f"volume={vol},adelay={int(t * 1000)}|{int(t * 1000)}[c{j}]"); clabs.append(f"[c{j}]")
    if duck_clips and not voice and music and clabs:
        fl.append(f"{''.join(clabs)}amix=inputs={len(clabs)}:normalize=0:dropout_transition=0,apad=whole_len={int(total * 48000) + 1},atrim=0:{total:.3f},asplit=2[cmx][ckey]")
        labs.append("[cmx]"); key = "[ckey]"
    else:
        labs += clabs
    if music:
        ins += ["-stream_loop", "-1", "-i", music]; k = nin()
        boost = f",volume='if(gte(t,{drop:.3f}),1.6,1)':eval=frame" if drop is not None else ""
        chain = f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total:.3f}," + (
            f"volume='{gain}':eval=frame" if gain else f"volume={music_db}dB{boost}")
        if key and duck:                                     # both sides padded past the end, cut after the compressor: it stops at
            fl.append(chain + f",{FM.pad_to(total)}[m0]"); fl.append(f"{key}{FM.pad_to(total)}[kp]")   # whichever input ENDS first, and
            fl.append(f"[m0][kp]sidechaincompress=threshold=0.04:ratio=6:attack=25:release=400:makeup=1,atrim=0:{total:.3f}[mu]")   # with
            # two input threads that varied: the bed's last 0.04-0.09 s came out different run to run (ffmpeg 6.1 and 9); now always the
            # full bed. Bounded pads (ffmix.pad_to): an open-ended apad cut by an atrim could freeze ffmpeg 9 after the whole mix
        elif key:                                            # no ducking: the bed stays at one level under the voice
            fl.append(chain + "[mu]"); fl.append(f"{key}anullsink")
        else:
            fl.append(chain + "[mu]")
        mend = min(total, music_stop) if music_stop is not None else total       # music_stop: the bed hard-stops (40 ms fade)
        fd = 0.04 if music_stop is not None and music_stop < total else 0.15
        fl.append(f"[mu]afade=t=out:st={max(mend - fd, 0):.3f}:d={fd}[mus]"); labs.append("[mus]")
    elif voice:
        fl.append("[key]anullsink")
    for j, sx in enumerate(sfx):
        f, t, vol = sx[:3]; skip = sx[3] if len(sx) > 3 else 0; sd = sx[4] if len(sx) > 4 else None
        ins += ["-i", f]; k = nin()
        sounds.append(k); spans[f"s{j}"] = (int(max(t, 0) * 1000) / 1000.0, float(skip or 0), float(sd) if sd else None, f)
        part = ""
        if skip or sd:
            part = f",atrim=start={skip:.3f}" + (f":duration={sd:.3f}" if sd else "") + ",asetpts=PTS-STARTPTS"
            if skip:
                part += ",afade=t=in:d=0.35"
            if sd:
                part += f",afade=t=out:st={max(sd - 0.12, 0):.3f}:d=0.12"
        fl.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo{part},volume={vol},adelay={int(max(t, 0) * 1000)}|{int(max(t, 0) * 1000)}[s{j}]")
        labs.append(f"[s{j}]")
    if not labs:
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", f"{total:.3f}", "-c:a", "aac", out]); return
    fade = f",afade=t=out:st={max(total - end_fade, 0):.3f}:d={end_fade:.3f}" if end_fade else ""
    # the loudness measurement (loudnorm pass 1) runs in the same ffmpeg as the mix: one pass less over the audio
    fl.append(f"{''.join(labs)}amix=inputs={len(labs)}:normalize=0:dropout_transition=0,atrim=0:{total:.3f}{fade},asplit=2[pre][pm]")
    fl.append(f"[pm]aformat=sample_fmts=s16,loudnorm=I={lufs}:TP=-1.5:LRA=11:print_format=json[pmo]")
    pre = out + ".pre.wav"
    try:
        o = FM.mix(["ffmpeg", "-hide_banner", "-nostats", "-y", *ins, "-filter_complex", ";".join(fl), "-map", "[pre]", "-ar", "48000", pre,
                    "-map", "[pmo]", "-f", "null", "-"], sounds, out + ".graph.txt", tag="[shorts]", spans=spans)
    except FM.MixError as e:
        raise FM.failed(e, "sound mix", "[shorts]")        # a CalledProcessError whose message says why (stuck / ffmpeg's error)
    m = json.loads(o[o.rfind("{"):o.rfind("}") + 1])
    ln = (f"loudnorm=I={lufs}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    # limit 0.84 (-1.5 dBFS): 0.89 let the AAC encode overshoot to -0.8 dBTP once (talking-head QA, 2026-10-20); target <= -1 dBTP
    run(["ffmpeg", "-v", "error", "-y", "-i", pre, "-af", ln + ",alimiter=limit=0.84:level=false", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", out])
    os.remove(pre)


# ================================================================ composition
class Builder:
    def __init__(self, slug, cfg, words, total):
        self.slug, self.cfg, self.words, self.total = slug, cfg, words, total
        self.hf = P(slug, "hf_short"); self.mdir = os.path.join(self.hf, "media")
        self.els, self.js, self.n, self.sfx_list, self.caps_off, self.shots = [], [], 0, [], [], []
        self.fps = int(cfg.get("fps", 30))
        self.box = layout_box(cfg)
        self._last_sfx = {}
        self.blurs = []

    def uid(self, p="d"):
        self.n += 1
        return f"{p}{self.n}"

    def media(self, src):
        name = f"x{self.n}_{os.path.basename(src)}".replace(" ", "_"); self.n += 1
        shutil.copy(src, os.path.join(self.mdir, name))
        return "media/" + name

    def sfx(self, t, kind, vol=0.25, skip=0.0, dur=None, first_ok=False, pick_dur=None):
        """a quiet SFX from library/sfx/INDEX.json (shortstyles.pick_sfx; never the same file twice in a row for a kind)"""
        if not self.cfg.get("sfx", True) or os.environ.get("RONA_NO_AUTO_SFX"):   # sound-design agent mode
            return None
        f = SS.pick_sfx(kind, seed=f"{self.slug}{len(self.sfx_list)}", avoid=self._last_sfx.get(kind), dur=pick_dur)
        if not f:
            return None
        self._last_sfx[kind] = f
        if t < 1.0 and not first_ok:                      # guide: a jarring sound in second 1 makes people swipe
            vol *= 0.35
        vol *= SS.sfx_gain(f) * float(self.cfg.get("sfx_vol", 1.0))
        self.sfx_list.append((f, t, round(vol, 3), skip, dur) if (skip or dur) else (f, t, round(vol, 3)))
        return f

    def hide_caps(self, a, b):
        self.caps_off.append((a, b))

    def shot_at(self, t):
        for k, s in enumerate(self.shots):
            if s["t"] - 1e-3 <= t < s["t"] + s["dur"]:
                return k
        return len(self.shots) - 1

    def punch(self, t, scale=1.12, shake=False):
        k = self.shot_at(t); s = self.shots[k]
        self.js.append(f'tl.fromTo("#w{k}i",{{scale:1}},{{scale:{scale},duration:0.12,ease:"power3.out"}},{t:.3f});')
        if shake:
            for j, (dx, dy) in enumerate([(14, -8), (-12, 9), (9, -6), (-5, 4), (0, 0)]):
                self.js.append(f'tl.to("#w{k}i",{{x:{dx},y:{dy},duration:0.04,ease:"none"}},{t + 0.04 * j:.3f});')
        self.js.append(f'tl.set("#w{k}i",{{scale:1,x:0,y:0}},{s["t"] + s["dur"]:.3f});')

    def box_css(self):
        b = self.box
        return (f"left:{b['x']}px;top:{b['y']}px;width:{b['w']}px;height:{b['h']}px;border-radius:{b.get('r', 0)}px" if b else "inset:0")

    def video(self, eid, rel, t, dur, track, box=None, zoom=None, focus=None, extra=""):
        box = box or self.box_css()
        z0, z1 = zoom or self.cfg["zoom"]
        # start rounded DOWN and end UP to the ms: "18.2667" printed as 18.267 started one frame late while the previous shot
        # (ending 18.266) was already gone -> a black frame in the clip box at that cut (seen at a freeze, 2026-10-20)
        a_ = math.floor(t * 1000 + 1e-6) / 1000; dur = math.ceil((t + dur) * 1000 - 1e-6) / 1000 - a_; t = a_
        if focus and self.box:                              # focus is given in output pixels
            focus = (focus[0] - self.box["x"], focus[1] - self.box["y"])
        org = f"{focus[0]}px {focus[1]}px" if focus else "50% 50%"
        self.els.append(f'<div id="{eid}" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" data-track-index="{track}" '
                        f'style="{box};overflow:hidden;background:#000"><div id="{eid}i" style="position:absolute;inset:0;overflow:hidden">'
                        f'<video id="{eid}v" class="clip" data-start="{t:.3f}" data-duration="{dur:.3f}" '
                        f'data-track-index="{track + 1}" muted playsinline src="{rel}" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;'
                        f'object-fit:cover;transform-origin:{org}"></video></div>{extra}</div>')
        if z0 != 1.0 or z1 != 1.0:
            self.js.append(f'tl.fromTo("#{eid}v",{{scale:{z0}}},{{scale:{z1},duration:{dur:.3f},ease:"none"}},{t:.3f});')

    def fit_of(self, s, src):
        sw, sh = _wh(src)
        if s.get("fit"):
            fit = s["fit"]
        elif self.box:                                      # bars / window: landscape covers the box, vertical sits inside it on a blur
            fit = "contain" if (sh > sw) != (self.box["h"] > self.box["w"]) else "cover"
        elif self.cfg.get("layout") == "auto":              # curio: per shot by the source's shape
            fr = dict(STYLES["curio"]["fit_rules"], **(self.cfg.get("fit_rules") or {}))
            a = sw / max(sh, 1)
            fit = "cover" if a <= fr["vertical_max"] else ("contain" if a <= fr["post_max"] else "box")
        elif self.cfg.get("layout", "track") == "track" or (self.cfg.get("format") in TRACK_FORMATS and self.cfg.get("layout") in (None, "full")):
            fit = "cover" if sh > sw else "track"               # landscape -> focus-aware cover (photos too: a static crop on the subject)
        else:
            lay = self.cfg.get("layout", "cover")
            fit = "cover" if _is_still(src) or sh > sw else (lay if lay in ("cover", "blur", "band", "frame34", "contain") else "cover")
        return "cover" if fit == "full" else fit

    def place(self, s, k, out, w=None, h=None):
        """cut a shot spec to media/<out>.mp4 with the clean-cut check; returns the relative path"""
        w = w or (self.box["w"] if self.box else W); h = h or (self.box["h"] if self.box else H)
        src = _src(self.slug, s["src"]); a = float(s.get("in", 0)); spd = float(s.get("speed", 1.0))
        fit = self.fit_of(s, src)
        dst = os.path.join(self.mdir, out + ".mp4")
        grade = None if s.get("grade") is False else (s.get("grade") or self.cfg.get("grade"))
        args = dict(fit=fit, x=s.get("x", 0.5), y=s.get("y", 0.5), speed=spd, fps=self.fps, w=w, h=h, pre=s.get("pre", self.cfg.get("pre", "")), scale=s.get("scale", 1.0),
                    grade=grade, aspect=float(s.get("aspect") or (self.cfg.get("fit_rules") or {}).get("box_aspect") or 1.0), bg=self.cfg.get("bg"))
        if fit == "track":
            tk = track_x(src, a, s["dur"] * spd + 0.1, w, h, args["pre"])
            s["_track"] = tk
            if "x" in s:                                        # the writer's x wins: a static crop there
                args["fit"] = fit = "cover"
            elif tk["mode"] == "wide":                          # the subject is wider than a 9:16 crop: show it whole, say so
                args["fit"] = fit = "blur"
                print(f"[shorts] WARNING shot {k} ({os.path.basename(src)} @ {a:.2f}): the subject spans {tk['spread'] * 100:.0f} % of the "
                      f"picture, the 9:16 crop shows {tk['cw'] * 100:.0f} % -> blur band (looks like a repost: pick a closer shot, or set "
                      f"\"x\" / \"fit\": \"cover\")")
            else:
                args["xk"] = tk["keys"]
                if _is_still(src):                              # a photo: one static crop on the subject (the Ken Burns zoom moves it)
                    args["xk"] = [[0.0, tk["keys"][0][1]]]
        if s.get("_freeze") and not _is_still(src):          # freeze frame: the source frame at "in", held for dur
            png = os.path.join(self.mdir, out + "_frame.png")
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", src, "-frames:v", "1", png])
            fa = dict(args)
            if fa.get("fit") == "track":                        # a still frame: the subject's position at that moment
                fa["fit"], fa["x"] = "cover", (fa.get("xk") or [[0, 0.5]])[0][1]
                fa.pop("xk", None)
            cut_shot(png, 0, s["dur"], dst, blur=blur_pre(self.blurs, src, a, 0), **fa)
            s["_fit"] = fit; s["_src"] = src
            return "media/" + out + ".mp4"
        def cut(a_):
            if a_ != a and args.get("xk"):                      # the clean-cut check moved the in-point: track the new window
                args["xk"] = track_x(src, a_, s["dur"] * spd + 0.1, w, h, args["pre"])["keys"]
            cut_shot(src, a_, s["dur"], dst, blur=blur_pre(self.blurs, src, a_, s["dur"] * spd), **args)
        cut(a)
        if not _is_still(src):
            bad = dirty_times(dst, s["dur"])
            if bad and not s.get("lock"):
                na = clean_in(src, a, s["dur"] * spd)
                if na is not None and abs(na - a) > 0.01:
                    print(f"[shorts] shot {k} ({os.path.basename(src)} @ {a:.2f}): source cut at +{bad[0]}s -> moved to {na:.2f}")
                    s["in"] = a = na; cut(a); bad = dirty_times(dst, s["dur"])
            if bad:
                print(f"[shorts] WARNING shot {k} ({os.path.basename(src)} @ {a:.2f}): visible source cut / black at +{bad} s - pick another in-point")
            elif dirty_times(dst, s["dur"], drift=True):
                print(f"[shorts] check shot {k} ({os.path.basename(src)} @ {a:.2f}) on the sheet: the picture changes a lot (dissolve or fast move?)")
        s["_fit"] = fit; s["_src"] = src
        return "media/" + out + ".mp4"


def torn_edges(hf):
    """white torn-paper strips (generated, our own) for the band layout"""
    from PIL import Image, ImageDraw, ImageFilter
    out = []
    for side in ("top", "bot"):
        im = Image.new("RGBA", (W, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rnd = random.Random(11 if side == "top" else 23)
        pts, x = [], 0
        while x <= W:
            pts.append((x, 26 + rnd.uniform(-14, 14))); x += rnd.uniform(8, 26)
        poly = ([(0, 0)] + pts + [(W, 0)]) if side == "top" else ([(0, 70)] + [(px, 70 - py) for px, py in pts] + [(W, 70)])
        d.polygon(poly, fill=(246, 244, 238, 255))
        sh = im.filter(ImageFilter.GaussianBlur(3))
        f = os.path.join(hf, "media", f"torn_{side}.png"); im.save(f); out.append(f"media/torn_{side}.png")
    return out


def _burn(B, t, dur=0.42):
    """"cut_fx": "burn" - a light-leak / film-burn overlay over the act change (library/fx/burn-*.mp4, screen blend)"""
    fs = sorted(glob.glob(os.path.join(ROOT, "library", "fx", "burn-*.mp4")))
    if not fs:
        SS.flash(B, t, 0.3, 0.8); return
    f = fs[(sum(map(ord, B.slug)) + int(t * 10)) % len(fs)]
    rel = B.media(f); i = B.uid("bn"); a = max(0.0, t - 0.12)
    B.els.append(f'<div id="{i}" class="clip" data-start="{a:.3f}" data-duration="{dur:.3f}" data-track-index="26" style="{B.box_css()};'
                 f'overflow:hidden;z-index:28;mix-blend-mode:screen"><video id="{i}v" class="clip" data-start="{a:.3f}" data-duration="{dur:.3f}" '
                 f'data-track-index="27" muted playsinline src="{rel}" data-volume="0" style="position:absolute;inset:0;width:100%;height:100%;'
                 f'object-fit:cover"></video></div>')
    SS.flash(B, t, 0.12, 0.35)


def _clipstyle_device(cfg, typ):
    """a device of the clip style named in "caption" (a reaped CLIP style - e.g. the Instagram styles ig_*: theme.py CLIP "devices"
    {type: fn(hf, t, dur, **params) -> (els, js)}), adapted to a shorts.json device: {"type": <its name>, "at": .., "dur": .., params}"""
    name = cfg.get("caption")
    if not name or name in SS.CAPTIONS:
        return None
    try:
        from studio import clipstyles
        dev = (clipstyles.get(name).get("devices") or {}).get(typ)
    except Exception:
        return None
    if not dev:
        return None

    def run(B, t, dur, **k):
        els, js = dev(B.hf, t, dur, **k)
        B.els.extend(els); B.js.extend(js)
    return run


def captions(B, words, cfg, cuts):
    """word captions: short chunks split as spoken, never across a cut, one highlight colour rule; -> els, js (+ css)"""
    name = cfg.get("caption")
    if name and not words and name not in SS.CAPTIONS and name != "curio":   # a silent short in a clip style: no captions, but its
        try:                                                 # CSS / fonts / always-on layer still style its devices
            from studio import clipstyles
            st = clipstyles.get(name)
            if st.get("start_js"):
                B.js.append(st["start_js"](B.total))
            return st["css"], st.get("faces", [])
        except KeyError:
            return "", ""
    if not name or not words:
        return "", ""
    if name not in SS.CAPTIONS:                              # a Podcast Reaper clip style (clipstyles id / reaped CLIP)
        from studio import clipstyles
        from studio.clipper import captions as clip_caps
        st = clipstyles.get(name)
        cy = (cfg.get("caption_opts") or {}).get("y", st["caption"].get("y", 1240))
        capfn = st.get("captions_fn") or (lambda w, e, t, y: clip_caps(w, st, e, t, y))   # a reaped CLIP style's own captions
        el, js = capfn(words, cfg.get("emph"), B.total, cy)
        B.els.append(f'<div class="clip" style="inset:0;z-index:30" data-start="0" data-duration="{B.total:.3f}" data-track-index="20">{el}</div>')
        B.js += js; B._clipstyle = st
        if st.get("start_js"):                                   # the style's own always-on layer (grain, HUD frame...)
            B.js.append(st["start_js"](B.total))
        return st["css"], st.get("faces", [])
    allcol = None
    if name not in SS.CAPTIONS and name == "curio":             # the curio preset is not in shortstyles yet: "word" Title Case, all yellow
        name, opts0, allcol = CURIO_CAPTION_FALLBACK
        c = SS.caption_preset(name, dict(opts0, **(cfg.get("caption_opts") or {})))
    else:
        c = SS.caption_preset(name, cfg.get("caption_opts"))
    if B.box and "y" not in (cfg.get("caption_opts") or {}):        # bars / window: captions in the black under the clip
        c["y"] = min(SAFE_CAP_Y + 60, B.box["y"] + B.box["h"] + 150)
    elif "y" not in (cfg.get("caption_opts") or {}) and c.get("y", 0) > SAFE_CAP_Y and not allcol:
        c["y"] = SAFE_CAP_Y                                         # experts 4a: the Shorts title / channel / sound row covers the bottom ~400 px
    B._capbox = [int(c["y"] - c["size"] * 0.6), int(c["y"] + c["size"] * 0.6)]
    rule = cfg.get("color_rule") or c.get("rule")
    sents = sentence_spans(words)
    emph = list(cfg.get("emph") or [])
    if not emph and rule in ("sentence", "keyword"):            # no emph given: numbers + the longest content word of each sentence
        for a, b in sents:
            cand = [w["w"] for w in words[a:b] if _tok(w["w"]) not in SS.STOP and len(_tok(w["w"])) >= 5]
            if cand:
                emph.append(max(cand, key=lambda x: len(_tok(x))))
    cols = SS.color_words(words, sents, c, emph, rule)
    if allcol:
        cols = [allcol] * len(words)
    n, mx = int(c.get("words", 3)), int(c.get("chars", 16))
    groups, cur = [], []
    cut_set = sorted(cuts)
    for i, w in enumerate(words):
        cur.append(i)
        nxt = words[i + 1] if i + 1 < len(words) else None
        txt = " ".join(words[j]["w"] for j in cur)
        flick = (n == 1 and nxt is not None and len(cur) == 1 and nxt["s"] - w["s"] < 0.16 and w["w"][-1:] not in ".?!,;:"
                 and not any(w["s"] < ct <= nxt["s"] + 0.02 for ct in cut_set))    # a 0.05 s "a" / "to" flicker: show it with the next word
        if (c.get("numgroup") and nxt is not None and len(cur) == 1 and re.fullmatch(r"[$]?[\d.,]+%?", w["w"].strip(".,;:!?"))
                and _tok(nxt["w"]) in NUM_UNITS and w["w"][-1:] not in ".?!;:"
                and not any(w["s"] < ct <= nxt["s"] + 0.02 for ct in cut_set)):
            flick = True                                          # "20 Billion", "1,000 lb": a number + its unit = one caption
        brk = not flick and (len(cur) >= n or w["w"][-1:] in ".?!" or (w["w"][-1:] in ",;:" and len(cur) >= 1 and n > 1)
               or nxt is None or (nxt and len(txt) + 1 + len(nxt["w"]) > mx)
               or (nxt and any(w["s"] < ct <= nxt["s"] + 0.02 for ct in cut_set)))
        if brk:
            groups.append(cur); cur = []
    els = []
    for g_i, g in enumerate(groups):
        a = words[g[0]]["s"] - 0.03
        b = (words[groups[g_i + 1][0]]["s"] - 0.03) if g_i + 1 < len(groups) else B.total
        b = min(b, words[g[-1]]["e"] + 0.7, B.total)
        for ct in cut_set:                                        # never shown across a cut; switch on the cut frame
            if words[g[-1]]["s"] + 0.03 < ct < b + 0.06:          # (a cut snapped to this word's own start - a freeze "at" it - is
                b = ct                                           #  its START, not its end: that once hid the word completely)
            if a - 0.06 < ct <= words[g[0]]["s"] + 0.03:
                a = ct
        if b - a < 0.04:
            print(f"[shorts] WARNING caption '{' '.join(words[i]['w'] for i in g)}' at {a:.2f}s is only {b - a:.2f}s on screen")
        spans = ""
        for k, i in enumerate(g):
            t = words[i]["w"]
            t = re.sub(r"[.,;:]+$", "", t)
            if c.get("upper"):
                t = t.upper()
            if c.get("title"):
                t = " ".join(x[:1].upper() + x[1:] for x in t.split(" "))
            col = f' style="color:{cols[i]}"' if cols[i] else ""
            spans += f'<span class="cw w{k}"{col}>{esc(t)}</span> '
        gid = f"cg{g_i}"
        els.append(f'<div class="cg {gid}" style="opacity:0">{spans.strip()}</div>')
        B.js.append(f'tl.set(".{gid}",{{opacity:1}},{a:.3f});tl.set(".{gid}",{{opacity:0}},{b:.3f});')
        anim = c.get("anim")
        if anim == "pop":                                         # curio: pop_from 1.12 / pop_dur 0.08 = a hard settle, no overshoot
            pf, pd = float(c.get("pop_from", 0.86)), float(c.get("pop_dur", 0.1))
            B.js.append(f'tl.fromTo(".{gid}",{{scale:{pf}}},{{scale:1,duration:{pd},ease:"{"power2.out" if pf > 1 else "back.out(2.2)"}"}},{a:.3f});')
        elif anim == "bounce":
            B.js.append(f'tl.fromTo(".{gid}",{{scale:0.55,y:26}},{{scale:1,y:0,duration:0.2,ease:"back.out(3.2)"}},{a:.3f});')
        elif anim == "slide":
            B.js.append(f'tl.fromTo(".{gid}",{{x:-90,scaleX:1.25,filter:"blur(10px)"}},{{x:0,scaleX:1,filter:"blur(0px)",duration:0.12,ease:"power3.out"}},{a:.3f});')
        if rule == "karaoke":
            for k, i in enumerate(g):
                off = (words[g[k + 1]]["s"] if k + 1 < len(g) else b) - 0.02
                B.js.append(f'tl.set(".{gid} .w{k}",{{attr:{{class:"cw w{k} on"}}}},{words[i]["s"]:.3f});tl.set(".{gid} .w{k}",{{attr:{{class:"cw w{k}"}}}},{off:.3f});')
    B.els.append(f'<div id="caps" class="clip" style="inset:0;z-index:30" data-start="0" data-duration="{B.total:.3f}" data-track-index="20">'
                 f'<div class="cap" style="top:{c["y"]}px">{"".join(els)}</div></div>')
    for a, b in B.caps_off:
        B.js.append(f'tl.set("#caps",{{opacity:0}},{a:.3f});tl.set("#caps",{{opacity:1}},{b:.3f});')
    return SS.caption_css(c), [c["face"]]


def clip_words_file(src):
    return os.path.splitext(src)[0] + ".words.json"


def clip_words(slug, shots, fix=None):
    """the words spoken IN the clips (src/<name>.words.json from `source`), mapped onto the output timeline (textcomm)"""
    fx = {k.lower(): v for k, v in (fix or {}).items()}
    out = []
    for s in shots:
        if s.get("_freeze"):
            continue
        src = _src(slug, s["src"]); ws = jl(clip_words_file(src), {}).get("words", [])
        a = float(s.get("in", 0)); spd = float(s.get("speed", 1.0)); d = s["dur"]
        for w in ws:
            if a - 0.05 <= w["s"] < a + d * spd - 0.05 and w["e"] <= a + d * spd + 0.2:
                out.append({"w": fx.get(w["w"].lower(), w["w"]), "s": round(s["t"] + (w["s"] - a) / spd, 3),
                            "e": round(min(s["t"] + (w["e"] - a) / spd, s["t"] + d), 3),
                            "src": os.path.splitext(os.path.basename(src))[0], "st": w["s"]})
    return sorted(out, key=lambda w: w["s"])


def apply_freezes(shots, fzs, seq):
    """split the shot under each freeze: [before] + [the frozen frame for dur] + [the rest, resuming FROM the frozen frame].
    seq (textcomm): the freeze adds time (later shots move by dur); voice formats: the VO keeps its time, the freeze covers it."""
    for fz in sorted(fzs, key=lambda d: d["t"]):
        t, fd = fz["t"], fz["dur"]
        ks = [i for i, s in enumerate(shots) if not s.get("_freeze") and s["t"] - 1e-3 <= t < s["t"] + s["dur"] - 0.05]
        if not ks:
            print(f"[shorts] WARNING freeze at {t:.2f}s is not on a shot"); continue
        k = ks[0]; s = shots[k]; o = max(0.0, round(t - s["t"], 4)); spd = float(s.get("speed", 1.0))
        src_t = round(float(s.get("in", 0)) + o * spd, 3)
        if not seq:
            fd = round(min(fd, s["t"] + s["dur"] - t), 3); fz["dur"] = fd
        rest = round(s["dur"] - o - (0 if seq else fd), 3)
        if not seq and 0 < rest < 0.4:                         # a 0.1-0.4 s flash of footage after the freeze looks like a stray cut:
            fd = round(fd + rest, 3); fz["dur"] = fd; rest = 0.0   # hold the freeze to the shot's end instead
        fs = {k_: s[k_] for k_ in ("src", "fit", "x", "y", "pre", "scale", "grade", "aspect") if k_ in s}
        if fz.get("grade"):                                      # visual D: the victim frozen in grey
            fs["grade"] = fz["grade"]
        fs.update({"in": src_t, "t": s["t"] + o if o > 0.05 else s["t"], "dur": fd + (0 if o > 0.05 else o), "_freeze": True, "_fz": fz,
                   "zoom": [1.0, 1.0], "focus": [fz.get("x", 540), fz.get("y", 900)], "lock": True})
        new = []
        if o > 0.05:
            s1 = dict(s); s1["dur"] = o; s1["lock"] = True; new.append(s1)
        new.append(fs)
        if rest > 0.05:
            s2 = dict(s); s2.update({"t": round(fs["t"] + fs["dur"], 4), "dur": rest, "in": src_t, "lock": True, "_cont": True}); new.append(s2)
        if seq:
            for j in range(k + 1, len(shots)):
                shots[j]["t"] = round(shots[j]["t"] + fd, 4)
        shots = shots[:k] + new + shots[k + 1:]
    return shots


def speaker_lines(words, subs, total):
    """textcomm: the clip's speech as on-screen lines [{a, b, who, words: [[w, t]]}] (who from subs.who source ranges)"""
    lines = []
    if subs.get("lines"):                                     # typed by hand
        for ln in subs["lines"]:
            a = when(ln.get("at", ln.get("t")), words, 0.0); b = when(ln.get("until"), words, None) or a + 2.5
            toks = ln["text"].split(); step = max(0.05, (b - a - 0.3) / max(len(toks), 1))
            lines.append({"a": a - 0.05, "b": b, "who": ln.get("who", subs.get("default")), "words": [[w, a + i * step] for i, w in enumerate(toks)]})
        return lines
    gap, chars = float(subs.get("gap", 0.6)), int(subs.get("chars", 64))

    def who(w):
        for r in subs.get("who") or []:
            if (not r.get("src") or os.path.splitext(os.path.basename(r["src"]))[0] == w["src"]) and r.get("a", 0) <= w["st"] < r.get("b", 1e9):
                return r["who"]
        return subs.get("default")
    cur = []
    for i, w in enumerate(words):
        if cur:
            prev = cur[-1]; txt = " ".join(x["w"] for x in cur)
            if (who(w) != who(prev) or w["s"] - prev["e"] > gap or len(txt) + 1 + len(w["w"]) > chars
                    or (prev["w"][-1:] in ".?!" and len(txt) >= 14)):
                lines.append(cur); cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    out = []
    for i, g in enumerate(lines):
        a = g[0]["s"] - 0.05
        b = min(g[-1]["e"] + 0.45, (lines[i + 1][0]["s"] - 0.07) if i + 1 < len(lines) else total, total)
        out.append({"a": a, "b": b, "who": who(g[0]), "words": [[x["w"], x["s"]] for x in g]})
    return out


def build(slug):
    cfg0 = jl(P(slug, "shorts.json"))
    if not cfg0:
        sys.exit(f"write projects/{slug}/shorts.json first (format: python -m studio.shorts)")
    from studio import gtacue as _GC                 # another creator's GTA gameplay only in a Short that allows it (its pool: an
    _GC.guard(slug)                                  # opt-out after `studio.gta6 pool` wins, 2026-11-12) - never a stop for any other Short
    fmt = cfg0.get("format", "fact")
    cfg = merged_cfg(cfg0)
    seq = fmt == "textcomm" or cfg.get("voice") is False         # no voice-over: shots run one after another, the clip's own sound
    subs = dict(cfg.get("subs") or {}) if (seq or cfg.get("subs")) else None
    words = [] if seq else load_words(slug, cfg)
    voice = P(slug, "voice.mp3") if os.path.exists(P(slug, "voice.mp3")) and words else None
    silent = fmt in SILENT and not words                         # music-only: shots by "dur", devices by "t", hold after the payoff
    shots = expand_replays(cfg["shots"])                         # "replay" passes -> one shot per pass
    if not shots:
        sys.exit(f"projects/{slug}/shorts.json has no shots yet")
    fps = int(cfg.get("fps", 30))
    grid, bpm = None, None
    if silent and cfg.get("beats"):                              # visual D: cuts on the beat
        est = sum(float(x.get("dur", 2.0)) for x in shots) + 10
        grid, bpm = beat_grid(cfg, slug, est, cfg.get("drop") if isinstance(cfg.get("drop"), (int, float)) else None)
        if grid:
            step = 60.0 / bpm
            for x in shots:
                if x.get("beats"):
                    x["dur"] = round(float(x["beats"]) * step, 3)
    if seq:
        run_t = 0.0
        for s in shots:
            s["t"] = round(round(run_t * fps) / fps, 4); s["dur"] = float(s.get("dur", 3.0)); run_t = s["t"] + s["dur"]
            s.setdefault("vol", 1.0)
        total = round(run_t, 3)
    elif words:
        total = round(words[-1]["e"] + float(cfg.get("end_pad", 0.5)), 3)
    else:
        total = float(cfg.get("length") or sum(float(s.get("dur", 2.0)) for s in shots))
    payoff = cfg.get("payoff")
    if silent and isinstance(payoff, (int, float)) and not cfg.get("length"):
        # silent formats never loop: they HOLD 1.1-2.5 s on the payoff (reaction + emoji / verdict) and hard-cut (research/visual_shorts 3)
        total = round(float(payoff) + float(cfg.get("hold", 2.0)), 3)
    progress.set(slug, "build", 5, "cutting shots")
    hf = P(slug, "hf_short"); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    B = Builder(slug, cfg, words, total)
    B.blurs = [d for d in cfg.get("devices", []) if d.get("type") == "blurbox"]
    if not seq:
        # ---- shot times: "t" or "at", snapped to word starts (cut on the word), each lasts until the next
        starts = [w["s"] for w in words]
        run_t = 0.0
        on_beat = 0
        for s in shots:
            if "at" not in s and "t" not in s:                 # montage / a replay pass: one after another by their "dur"
                s["t"] = run_t
            s["t"] = when(s.get("at", s.get("t", 0)), words, 0.0)
            run_t = s["t"] + float(s.get("dur", 2.0))
            if words and cfg.get("snap", True) and s.get("snap", True):
                near = min(starts, key=lambda x: abs(x - s["t"]))
                if abs(near - s["t"]) < 0.3:
                    s["t"] = near - 0.03                      # the cut lands with the word's caption
            elif grid and s["t"] > 0.05:                       # silent + "beats": a cut within snap_beats of a beat moves onto it
                near = min(grid, key=lambda x: abs(x - s["t"]))
                if abs(near - s["t"]) <= float(cfg.get("snap_beats", 0.12)):
                    s["t"] = near; run_t = s["t"] + float(s.get("dur", 2.0))
                on_beat += abs(near - s["t"]) < 0.04
            s["t"] = round(round(s["t"] * fps) / fps, 4)      # on a frame
        if grid:
            print(f"[shorts] beats: {bpm:.0f} bpm, cuts on beat {on_beat}/{max(len(shots) - 1, 0)} (the compilation hits: 53-78 %)")
        if silent:
            shots = [x for x in shots if x["t"] < total - 0.15] or shots[:1]
            if not isinstance(payoff, (int, float)):
                print("[shorts] note: silent format without \"payoff\": <t> - set the decisive frame's time: the short holds "
                      f"{cfg.get('hold', 2.0)} s after it and hard-cuts (no loop)")
        for i in range(1, len(shots)):                        # written order != time order: an "at" word said twice matched the 1st one
            if shots[i]["t"] < shots[i - 1]["t"]:
                print(f"[shorts] WARNING shot {i} (at {shots[i].get('at', shots[i].get('t'))!r}) lands at {shots[i]['t']:.2f}s, BEFORE shot {i - 1} "
                      f"({shots[i - 1]['t']:.2f}s) - a repeated word? use \"word#2\" (the shots get re-ordered by time)")
        shots.sort(key=lambda s: s["t"]); shots[0]["t"] = 0.0
        for i, s in enumerate(shots):
            end = shots[i + 1]["t"] if i + 1 < len(shots) else total
            s["dur"] = round(end - s["t"], 3)
    # ---- the hook frame: start the first clip on its most striking MOVING moment, near the planned in-point (MEMBER_SIM tell #2)
    hook = None
    s0 = shots[0]
    if cfg.get("hook_pick", True) and not s0.get("lock") and not seq and not _is_still(_src(slug, s0["src"])):
        src0 = _src(slug, s0["src"]); a0 = float(s0.get("in", 0))
        na, hook = hook_start(src0, a0, s0["dur"], speed=float(s0.get("speed", 1.0)), pre=s0.get("pre", cfg.get("pre", "")) or "")
        if hook and hook.get("moved"):
            print(f"[shorts] hook frame: shot 0 in {a0:.2f} -> {na:.2f} s (most striking moving start: score {hook['score_was']} -> "
                  f"{hook['score']}, motion {hook['motion_was']} -> {hook['motion']}); \"lock\": true keeps your in-point")
            s0["in"] = na
    # ---- freeze frames (they split the shot under them)
    fzs = [dict(d) for d in cfg.get("devices", []) if d.get("type") == "freeze"]
    if fzs:
        wref = clip_words(slug, shots, (subs or {}).get("fix")) if seq else words
        for fz in fzs:
            fz["t"] = round(round(when(fz.get("at", fz.get("t")), wref, 0.0) * fps) / fps, 4); fz["dur"] = float(fz.get("dur", 1.6))
        shots = apply_freezes(shots, fzs, seq)
        if seq:
            total = round(shots[-1]["t"] + shots[-1]["dur"], 3)
    if seq:
        words = clip_words(slug, shots, (subs or {}).get("fix"))
        if words and cfg.get("end_on_word", True):            # hard cut end_pad after the clip's last spoken word
            end = round(words[-1]["e"] + float(cfg.get("end_pad", 0.4)), 3)
            if end < total - 0.05:
                total = end
                shots = [s for s in shots if s["t"] < total - 0.2]
                shots[-1]["dur"] = round(total - shots[-1]["t"], 3)
        B.words, B.total = words, total
    for i, s in enumerate(shots):
        if s["dur"] < 0.3:
            print(f"[shorts] WARNING shot {i} is only {s['dur']:.2f}s")
    B.shots = shots
    cuts = [s["t"] for s in shots[1:]]
    fx_extra = set()
    pc = progress.Counter(slug, "build", len(shots), "shots cut", 5, 70, every=10)
    torn = None
    # every shot is cut + clean-cut checked at the same time (independent ffmpeg runs; one after another this was ~45 s of a
    # 6-shot build, measured 2026-10-20). RONA_SHOT_JOBS=1 = the old serial order.
    from concurrent.futures import ThreadPoolExecutor
    nj = max(1, min(len(shots), int(os.environ.get("RONA_SHOT_JOBS") or max(1, min(4, (os.cpu_count() or 4) // 3)))))
    import threading
    plock = threading.Lock()
    def _cut(ks):
        r = B.place(ks[1], ks[0], f"s{ks[0]:02d}")
        with plock:
            pc.tick()
        return r
    with ThreadPoolExecutor(nj) as ex:
        rels = list(ex.map(_cut, enumerate(shots)))
    if fmt not in ("textcomm",) and cfg.get("style") != "curio" and not B.box:
        band = [(i_, s_) for i_, s_ in enumerate(shots) if s_.get("_fit") in ("blur", "band", "box", "contain", "frame34")
                and (_wh(s_["_src"])[0] > _wh(s_["_src"])[1])]
        bt = sum(s_["dur"] for _, s_ in band)
        if bt > 0.15 * total and cfg.get("layout") != "frame34":
            print(f"[shorts] WARNING {100 * bt / total:.0f} % of the runtime shows a landscape clip in a band / box on a blur (shots "
                  f"{', '.join(str(i_) for i_, _ in band[:8])}): bars look like a repost - fill 9:16 (leave \"fit\" out = the focus-aware "
                  f"cover crop; experts: bars only in textcomm)")
    tr = [f"{i_}:{s_['_track']['mode']}" for i_, s_ in enumerate(shots) if s_.get("_track")]
    if tr:
        print(f"[shorts] focus-aware crop: {' '.join(tr)} (track = follows the subject, texture = no single subject, wide = band)")
    weak0, f0 = frame0_check(os.path.join(hf, "media", "s00.mp4"), fps)
    print(f"[shorts] frame 0: {f0}" + (" - open on the most striking MOVING clip (it is the thumbnail of the feed)" if weak0 else ""))
    for k, s in enumerate(shots):
        rel = rels[k]
        extra = ""
        if s["_fit"] == "band" and not B.box:
            torn = torn or torn_edges(hf); bh = int(H * 0.40 * s.get("scale", 1.0)) // 2 * 2; top = (H - bh) // 2
            extra = (f'<img src="{torn[0]}" style="position:absolute;left:0;top:{top - 34}px;width:{W}px;height:70px">'
                     f'<img src="{torn[1]}" style="position:absolute;left:0;top:{top + bh - 36}px;width:{W}px;height:70px">')
        zm = s.get("zoom") or (cfg.get("still_zoom") if cfg.get("still_zoom") and _is_still(s["_src"]) else None)
        B.video(f"w{k}", rel, s["t"], s["dur"], 3 if k % 2 == 0 else 5, zoom=zm, focus=s.get("focus"), extra=extra)
    if cfg.get("layout") == "window" and B.box:                 # a thin rim around the rounded window
        b = B.box
        B.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="15" style="left:{b["x"] - 3}px;top:{b["y"] - 3}px;'
                     f'width:{b["w"] + 6}px;height:{b["h"] + 6}px;border-radius:{b.get("r", 0) + 3}px;border:3px solid rgba(255,255,255,.14);z-index:20"></div>')
    # ---- opener: riser into the first hard cut, shutter + flash on it, zoom-in on the first clip (L02 / L04 / L07 / L10)
    op = cfg.get("opener"); oc = None
    if op and shots:
        op = op if isinstance(op, dict) else {}
        if op.get("cut") is not None:
            oc = when(op["cut"], words)
        else:
            c1 = [c for c in cuts if c >= 0.9]
            oc = c1[0] if c1 and c1[0] <= 4.0 else min(2.0, total * 0.3)
        if op.get("riser", True) and cfg.get("sfx", True) and not os.environ.get("RONA_NO_AUTO_SFX"):   # sound-design mode: no riser either
            f = SS.pick_sfx("riser", seed=slug, dur=oc)
            if f:
                pk = SS.sfx_peak(f); start = oc - pk; skip = max(0.0, -start)
                vol = float(op.get("riser_vol", 0.2)) * SS.sfx_gain(f) * float(cfg.get("sfx_vol", 1.0))
                B.sfx_list.append((f, max(0.0, start), round(vol, 3), round(skip, 3), round(pk - skip + 0.25, 3)))
        B.sfx(oc, "shutter", 0.3)
        if op.get("flash", True):
            SS.flash(B, oc - 0.01, 0.22, 0.65); fx_extra.add(round(oc - 0.01, 3))
        z = float(op.get("zoom", 1.12))
        if z != 1.0:
            B.js.append(f'tl.fromTo("#w0i",{{scale:1}},{{scale:{z},duration:{min(0.7, shots[0]["dur"]):.3f},ease:"power2.out"}},0);'
                        f'tl.set("#w0i",{{scale:1}},{shots[0]["dur"]:.3f});')
    # ---- cut effects: whoosh + push-in / flash (L06 / L07 / L08)
    cf = cfg.get("cut_fx"); every = max(1, int(cfg.get("cut_every", 1))); n = 0
    if cf:
        for k in range(1, len(shots)):
            s = shots[k]
            if s.get("_freeze") or s.get("_cont") or (oc is not None and abs(s["t"] - oc) < 0.06):
                continue
            n += 1
            if (n - 1) % every:
                continue
            mode = cf if cf != "mix" else ("flash" if n % 3 == 0 else "push")
            if s.get("cut_fx") is not None:                    # a shot may set its own ("burn" on the act change only)
                mode = s["cut_fx"]
            if mode == "push":
                B.js.append(f'tl.fromTo("#w{k}i",{{scale:1.1}},{{scale:1,duration:0.28,ease:"power3.out"}},{s["t"]:.3f});')
            elif mode == "flash":
                SS.flash(B, s["t"], 0.14, 0.5); fx_extra.add(round(s["t"], 3))
            elif mode == "burn":
                _burn(B, s["t"]); fx_extra.add(round(s["t"] - 0.12, 3))
            if mode:
                B.sfx(s["t"] - 0.08, "whoosh", 0.16)
    for k in range(1, len(shots)):                              # per-shot "cut_fx" when the short has none
        s = shots[k]
        if not cf and s.get("cut_fx") == "burn":
            _burn(B, s["t"]); fx_extra.add(round(s["t"] - 0.12, 3)); B.sfx(s["t"] - 0.08, "whoosh", 0.16)
        elif not cf and s.get("cut_fx") == "flash":
            SS.flash(B, s["t"], 0.14, 0.5); fx_extra.add(round(s["t"], 3)); B.sfx(s["t"] - 0.08, "whoosh", 0.16)
        if s.get("_rewind"):                                    # replay pass restart: a rewind blur + whoosh (R2)
            B.js.append(f'tl.fromTo("#w{k}i",{{scale:1.08,filter:"blur(12px)"}},{{scale:1,filter:"blur(0px)",duration:0.3,ease:"power2.out"}},{s["t"]:.3f});')
            B.sfx(s["t"] - 0.15, "whoosh", 0.18); fx_extra.add(round(s["t"], 3))
    # ---- freeze frames: zoom bounce + shutter + flash, ring / arrow / spotlight on the subject (L01 / L06 / L10)
    for k, s in enumerate(shots):
        if not s.get("_freeze"):
            continue
        fz = s["_fz"]; t, fd = s["t"], s["dur"]; x, y = fz.get("x", 540), fz.get("y", 900); z = float(fz.get("zoom", 1.2))
        B.js.append(f'tl.fromTo("#w{k}v",{{scale:1}},{{scale:{z},duration:0.24,ease:"back.out(2)"}},{t:.3f});'
                    f'tl.to("#w{k}v",{{scale:{z * 1.05:.3f},duration:{max(fd - 0.24, 0.05):.3f},ease:"none"}},{t + 0.24:.3f});')
        if fz.get("flash", True):
            SS.flash(B, t, 0.18, 0.55); fx_extra.add(round(t, 3))
        B.sfx(t, "shutter", 0.3)
        sp = fz.get("spotlight")
        if sp:
            SS.spotlight(B, t + 0.05, fd - 0.05, **{"x": x, "y": y, **(sp if isinstance(sp, dict) else {})})
        rg = fz.get("ring", True)
        if rg and fd > 0.5:
            SS.ring(B, t + 0.2, fd - 0.2, **{"x": x, "y": y, "r": 110, "wobble": True, **(rg if isinstance(rg, dict) else {})})
        if fz.get("arrow") and fd > 0.5:
            SS.arrow(B, t + 0.2, fd - 0.2, **fz["arrow"])
        if fz.get("emoji") and fd > 0.4:                         # visual D: the verdict emoji ON the victim (skull, cold face)
            em = fz["emoji"] if isinstance(fz["emoji"], dict) else {"char": fz["emoji"]}
            SS.emoji(B, t + 0.12, fd - 0.12, **{"x": x, "y": y - 40, "size": 150, **em})
        if fz.get("stamp") and fd > 0.3:                         # visual D: a red X stamped on the beaten one (draws on in 0.15 s)
            i_ = B.uid("st"); r_ = int(fz.get("stamp_r", 120))
            B.els.append(f'<div id="{i_}" class="clip" data-start="{t + 0.1:.3f}" data-duration="{fd - 0.1:.3f}" data-track-index="25" '
                         f'style="left:{x - r_}px;top:{y - r_}px;width:{2 * r_}px;height:{2 * r_}px;z-index:26">'
                         f'<svg width="{2 * r_}" height="{2 * r_}" viewBox="0 0 100 100" style="overflow:visible;filter:drop-shadow(0 4px 6px rgba(0,0,0,.6))">'
                         f'<path d="M15 15 L85 85 M85 15 L15 85" stroke="#E8141B" stroke-width="13" stroke-linecap="round" fill="none" '
                         f'pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg></div>')
            B.js.append(f'tl.fromTo("#{i_} path",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:0.15,ease:"power2.out"}},{t + 0.1:.3f});')
            B.sfx(t + 0.1, "impact", 0.2)
    # ---- curio "flash_open": 2 micro-shots of iconic close-ups before the hero shot (a device of studio/shortstyles.py)
    if cfg.get("flash_open"):
        fo = SS.DEVICES.get("flash_open")
        if fo:
            fo(B, t=0.0, **(cfg["flash_open"] if isinstance(cfg["flash_open"], dict) else {}))
            fx_extra.update({0.0, round(float((cfg["flash_open"] or {}).get("each", 0.12)) * len((cfg["flash_open"] or {}).get("frames") or []), 3)})
        else:
            print("[shorts] flash_open is not built yet in studio/shortstyles.py - skipped")
    # ---- devices
    fallback_used = set()
    for d in cfg.get("devices", []) or []:                    # "until" words resolve AFTER the device's start (shortdevices reads cfg)
        if isinstance(d.get("until"), str) and "#" not in d["until"] and d["until"] != "end" and words:
            try:
                t0_ = when(d.get("at", d.get("t")), words, 0.0) if not str(d.get("at", d.get("t", ""))).startswith("beat:") else 0.0
                u0, u1 = when(d["until"], words), when_after(d["until"], words, t0_)
                if u1 is not None and u0 is not None and u0 < t0_ < u1:
                    print(f"[shorts] {d['type']} at {t0_:.2f}s: until '{d['until']}' -> {u1:.2f}s (the first '{d['until']}' after it; "
                          f"the earlier one at {u0:.2f}s would end it at once)")
                    d["until"] = u1
            except SystemExit:
                pass
    devs = [dict(d) for d in cfg.get("devices", []) if d.get("type") not in ("freeze", "blurbox")]
    for d in devs:
        spec = d.get("at", d.get("t"))
        if isinstance(spec, str) and spec.startswith("beat:") and grid:   # "t": "beat:12" = the 12th beat of the bed
            d["t"] = grid[min(int(spec[5:]), len(grid) - 1)]
        else:
            d["t"] = when(spec, words, 0.0)
    for d in devs:
        if d["type"] == "text" and "dur" not in d:              # holds until the next text on the same line (or "until")
            if d.get("until") is not None:
                d["dur"] = when(d["until"], words) - d["t"]
            else:
                nxt = [e["t"] for e in devs if e["type"] == "text" and e.get("pos", "top") == d.get("pos", "top") and e["t"] > d["t"] + 0.05]
                d["dur"] = (min(nxt) - 0.03 if nxt else total) - d["t"]
        d["dur"] = float(d.get("dur", {"flash": 0.25, "punch": 0.3, "colorwash": 0.5, "reveal": 0.3}.get(d["type"], 1.5)))
        d["dur"] = round(min(d["dur"], total - d["t"]), 3)
        if "path" in d:
            d["path"] = [[when(p[0], words), p[1], p[2]] for p in d["path"]]
        if d["type"] in ("arrow", "ring", "label", "glow", "emoji", "spotlight") and not d.get("cross") and shots:
            k = max(i for i, s in enumerate(shots) if s["t"] <= d["t"] + 1e-3)     # on-subject devices end with their shot
            d["dur"] = round(min(d["dur"], shots[k]["t"] + shots[k]["dur"] - d["t"]), 3)
            if d["dur"] < 0.8:
                print(f"[shorts] WARNING {d['type']} at {d['t']:.2f}s ends with its shot after only {d['dur']:.2f}s: put it on an earlier word"
                      " (or \"cross\": true to let it run over the cut)")
        fn = SS.DEVICES.get(d["type"]) or FALLBACK_DEVICES.get(d["type"]) or _clipstyle_device(cfg, d["type"])
        if not fn:
            print(f"[shorts] device {d['type']} is not built yet - skipped (spec: research/overnight_v3/SHORTS_CORE.md)"); continue
        if d["type"] not in SS.DEVICES and d["type"] in FALLBACK_DEVICES:
            fallback_used.add(d["type"])
        fn(B, **{k: v for k, v in d.items() if k not in ("type", "at", "cross", "until")})
    if cfg.get("auto_punch", True) and words and not seq and not any(d["type"] in ("punch", "reveal") for d in devs):
        late = [w for w in words if w["s"] > total * 0.6 and _tok(w["w"]) in {_tok(e.split(":")[0]) for e in cfg.get("emph") or []}]
        if late:
            SS.punch(B, late[0]["s"], scale=cfg.get("punch", 1.12))
    # ---- text-only commentary: the speakers' own words on the panel under the clip
    if subs is not None and words or (subs and subs.get("lines")):
        lines = speaker_lines(words, subs, total)
        SS.speakers(B, lines, y=subs.get("y"), size=subs.get("size", 50), colors=subs.get("speakers"))
    # ---- captions, watermark
    css, faces = captions(B, words, cfg, cuts)
    wm = cfg.get("watermark")
    if wm:
        wy = cfg.get("watermark_y") or ((B.box["y"] + B.box["h"] - 58) if B.box else 1180)
        op_ = float(cfg.get("watermark_opacity", 0.35))
        B.els.append(f'<div class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="19" style="left:0;right:0;top:{wy}px;'
                     f'text-align:center;z-index:25;font-family:SCard;font-weight:800;font-size:{cfg.get("watermark_size", 32)}px;letter-spacing:.03em;'
                     f'color:rgba(255,255,255,{op_});{"" if str(wm).startswith("@") else "text-transform:uppercase;"}'
                     f'text-shadow:0 2px 6px rgba(0,0,0,{op_})">{esc(wm)}</div>')
    # ---- loop-friendly end: the last 0.3 s fade into the first frame
    if cfg.get("loop") and shots:
        png = os.path.join(hf, "media", "loop0.png")
        run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(hf, "media", "s00.mp4"), "-frames:v", "1", png])
        lt = round(max(total - 0.3, total * 0.92), 3)
        B.els.append(f'<div id="loopf" class="clip" data-start="{lt:.3f}" data-duration="{total - lt:.3f}" data-track-index="16" '
                     f'style="{B.box_css()};overflow:hidden;z-index:20;opacity:0"><img src="media/loop0.png" style="width:100%;height:100%;object-fit:cover"></div>')
        B.js.append(f'tl.fromTo("#loopf",{{opacity:0}},{{opacity:1,duration:{total - lt:.3f},ease:"none"}},{lt:.3f});')
        fx_extra.add(lt)
    # ---- audio master
    progress.set(slug, "build", 80, "mixing audio")
    drop = when(cfg.get("drop"), words) if cfg.get("drop") is not None else None
    if drop is None and silent and isinstance(payoff, (int, float)):
        drop = float(payoff)                                    # silent formats: the music swells on the payoff (+6-10 dB, visual 3)
    music = pick_music(cfg, slug, total, drop)
    mstop = when(cfg.get("music_stop"), words) if cfg.get("music_stop") is not None else None   # R1 / R5: the bed stops on the guess question
    # the clip's own sound only where a shot sets "vol" > 0: every other source track is DROPPED, never turned down (a -40 dB
    # remnant got a claim, experts E9) - the <video> tags are muted and the render muxes only this mix
    clips = [(s["_src"], float(s.get("in", 0)), s["t"], s["dur"], s["vol"], float(s.get("speed", 1.0)))
             for s in shots if (s.get("vol") or 0) > 0 and not s.get("_freeze") and _has_audio(s["_src"])]
    print("[shorts] source audio: " + (f"kept on {len(clips)} shot(s) (\"vol\")" if clips else "dropped (no shot sets \"vol\")"))
    mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, voice, music, cfg.get("music_db", -20), drop, clips, B.sfx_list,
              duck_clips=seq, music_stop=mstop, duck=cfg.get("duck", True))
    B.els.append(f'<audio id="mix" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="40" src="media/mix.m4a" data-volume="1"></audio>')
    st = {"faces": list(faces) + SS.FACES, "css": css}
    page(hf, st, W, H, total, B.els, B.js)
    fx = sorted({round(d["t"], 3) for d in devs if d["type"] in ("flash", "punch", "colorwash", "reveal") or (d["type"] == "label" and d.get("anim", "flash") == "flash")}
                | {round(d["t"] + d["dur"], 3) for d in devs if d["type"] in ("colorwash", "card", "number")} | fx_extra)
    fx = sorted(set(fx) | getattr(B, "_planned", set()) | set(getattr(B, "fx_marks", []) or []))   # cards / passes / tints (shortdevices)
    capbox = None
    if getattr(B, "_capbox", None):
        capbox = B._capbox
    devbox = []                                                 # where each device sits (qc K: the Shorts UI covers the bottom / right)
    for d in devs:
        if "x" in d or "y" in d or d["type"] in ("label", "text"):
            r = float(d.get("r") or (d.get("size", 0) / 2 if isinstance(d.get("size"), (int, float)) and d.get("size", 0) > 5 else 60))
            devbox.append({"type": d["type"], "t": round(d["t"], 2), "dur": d.get("dur"), "x": d.get("x"), "y": d.get("y"), "r": r,
                           "pos": d.get("pos")})
    json.dump({"total": total, "fps": B.fps, "cuts": cuts, "fx": fx, "format": fmt, "silent": silent, "payoff": payoff,
               "hold": cfg.get("hold") if silent else None, "loop": bool(cfg.get("loop")), "hook": hook, "frame0": f0,
               "dev_t": sorted({round(d["t"], 2) for d in devs} | {round(fz["t"], 2) for fz in fzs}), "devices": devbox, "caption_box": capbox,
               "layout": cfg.get("layout"), "music_stop": mstop, "target_s": target_of(slug, cfg)[0],
               "shots": [{k: v for k, v in s.items() if not k.startswith("_")} | ({"freeze": True} if s.get("_freeze") else {})
                         | ({"fit_used": s["_fit"]} if s.get("_fit") else {}) for s in shots],
               "music": music, "drop": drop, "last_word": words[-1]["e"] if words else None},
              open(os.path.join(hf, "short.json"), "w"), indent=1)
    span = (words[-1]["e"] - words[0]["s"]) if words else 0
    wps = len(words) / max(span, 0.1) if words else 0
    print(f"[shorts] {slug}: {total:.1f}s, {len(shots)} shots (avg {total / len(shots):.1f}s), {len(devs) + len(fzs)} devices, "
          + (f"{wps:.2f} words/s" if words and not seq else ("clip speech " + str(len(words)) + " words" if seq else "no voice"))
          + (f", music {os.path.basename(music)}" if music else ", no music") + f", {len(B.sfx_list)} sfx")
    if words and not seq and not 2.5 <= wps <= 3.9:
        print("[shorts] note: the references speak 2.5-3.9 words/s (commentary 2.5-3.5)")
    tg, tsrc, tmeas = target_of(slug, cfg)
    if abs(total - tg) > max(3.0, 0.15 * tg):
        print(f"[shorts] note: {total:.1f} s vs the target {tg:.0f} s ({tsrc}) - change the words / shots, never the voice speed")
    if silent:
        if isinstance(payoff, (int, float)):
            print(f"[shorts] end: holds {total - float(payoff):.1f} s after the payoff at {float(payoff):.1f} s, hard cut, no loop (silent formats: 1.1-2.5 s)")
    if fallback_used:
        print(f"[shorts] fallback look for {', '.join(sorted(fallback_used))} (studio/shortstyles.py does not ship them yet)")
    sw_ = style_checks(slug, cfg, words, shots, devs, hook, f0)
    for st_, k_, m_ in sw_:
        if st_ != "PASS":
            print(f"[shorts] WARNING {k_}: {m_}")
    if sw_:
        mj = jl(os.path.join(hf, "short.json"), {}); mj["style"] = cfg.get("style"); mj["style_warn"] = [m for st_, k_, m in sw_ if st_ != "PASS"]
        json.dump(mj, open(os.path.join(hf, "short.json"), "w"), indent=1)
    progress.set(slug, "build", 100, f"{len(shots)} shots, {total:.1f}s")


def hf_cmd():
    """the HyperFrames CLI: node + the repo's own copy when it is installed (npx spent ~4 s per render resolving the package), else npx"""
    js = os.path.join(ROOT, "node_modules", "hyperframes", "bin", "hyperframes.mjs")
    if os.path.exists(js) and shutil.which("node"):
        return ["node", js]
    return ["npx.cmd" if os.name == "nt" else "npx", "hyperframes"]


def hf_enc_args():
    """final encode on the graphics card's encoder when the card has one (HyperFrames --gpu): measured on an 18.8 s short against a near-lossless
    reference render (2026-10-20): libx264 "standard" 3.6 Mbit/s SSIM 0.9976 / PSNR 51.9 dB, encode 16-28 s; NVENC 9.5 Mbit/s SSIM 0.9984 /
    PSNR 55.3 dB, encode 12-14 s = faster AND closer to the source. AMD / Intel too since 2026-11-11 (HyperFrames tests NVENC / Quick Sync /
    AMF itself, libx264 when none works): its Quick Sync args measured at libx264 "standard"'s SSIM / PSNR on real 1080p b-roll (0.9963 /
    51.9 dB vs 0.9962 / 51.5 dB), the encode ~2x faster on a tenth of the processor time. RONA_NO_NVENC=1 = libx264 as before.
    Since 2026-11-12 an AMD / Intel card only after its soak test (overheat Ship A: enc.render_gpu, as render_parts)."""
    try:
        from studio import enc
        if enc.render_gpu():
            return ["--gpu"]
    except Exception:
        pass
    return []


def render(slug, workers=None):
    hf = P(slug, "hf_short"); meta = jl(os.path.join(hf, "short.json"))
    if not meta:
        sys.exit("build first")
    from studio import gtacue as _GC                 # (the same guard as build: a build made before the opt-out never renders)
    _GC.guard(slug)
    workers = int(workers or os.environ.get("RONA_WORKERS") or 4)
    os.makedirs(P(slug, "out"), exist_ok=True)
    raw = P(slug, "out", "short_raw.mp4"); out = P(slug, "out", "short.mp4")
    progress.set(slug, "render", 5, f"HyperFrames render ({workers} workers)")
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    cmd, gpu = hf_cmd() + ["render", hf, "-o", raw, "-q", "standard", "--sdr", "--workers", str(workers), "-f", str(meta["fps"])], hf_enc_args()
    r = subprocess.run(cmd + gpu, cwd=ROOT, capture_output=True, text=True, errors="replace")
    if not os.path.exists(raw) and gpu:
        from studio.render_parts import card_off
        if card_off(r.stdout + r.stderr):            # the card's encoder failed: the card SWITCHED OFF (overheat Ship A, 2026-11-12 -
            r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, errors="replace")   # was: only this render redone),
                                                     # and the same render on the processor
    if not os.path.exists(raw):
        print(r.stdout[-1500:], r.stderr[-1500:]); sys.exit("[shorts] render FAILED")
    # final mux: the exact loud master (HyperFrames re-mixes audio; keep ours bit-exact), cut to the planned length - an NVENC render
    # gets the bt709 colour tags libx264's carry (render_parts.colour_args: a stream copy, 2026-11-23)
    from studio.render_parts import colour_args, video_stream
    run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-i", os.path.join(hf, "media", "mix.m4a"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "copy", *colour_args([video_stream(raw)]), "-t", f"{meta['total']:.3f}", "-movflags", "+faststart", out])
    os.remove(raw)
    progress.set(slug, "render", 100, f"out/short.mp4 {_dur(out):.1f}s")
    print(out)


# ================================================================ review: sheets + qc
def _frames(path):
    """every frame of the output, small -> temp dir; returns (dir, n)"""
    td = tempfile.mkdtemp(prefix="shsheet_")
    run(["ffmpeg", "-v", "error", "-i", path, "-vf", "scale=216:384", "-q:v", "4", os.path.join(td, "f%05d.jpg")])
    return td, len(os.listdir(td))


def sheet(slug):
    from PIL import Image, ImageDraw
    out = P(slug, "out", "short.mp4"); meta = jl(P(slug, "hf_short", "short.json"))
    if not os.path.exists(out):
        sys.exit("render first")
    fps = meta["fps"]; td, n = _frames(out)
    im = lambda i: Image.open(os.path.join(td, f"f{min(max(i, 0), n - 1) + 1:05d}.jpg"))
    # 1) a frame every 0.5 s
    ts = [round(0.5 * k + 0.25, 2) for k in range(int(meta["total"] / 0.5))]
    cols = 10; rows = math.ceil(len(ts) / cols); S = Image.new("RGB", (cols * 216, rows * 400), "#111"); d = ImageDraw.Draw(S)
    for k, t in enumerate(ts):
        x, y = (k % cols) * 216, (k // cols) * 400
        S.paste(im(int(t * fps)), (x, y + 16)); d.text((x + 3, y + 2), f"{t:.2f}s", fill="yellow")
    S.save(P(slug, "out", "sheet.jpg"), quality=86)
    # 2) cuts: 2 frames before / 2 after every cut (stray frames show as an odd one out)
    cuts = meta["cuts"]
    C = Image.new("RGB", (4 * 216 + 8, max(1, len(cuts)) * 400), "#111"); d = ImageDraw.Draw(C)
    for r, c in enumerate(cuts):
        f0 = int(round(c * fps))
        for j, fi in enumerate((f0 - 2, f0 - 1, f0, f0 + 1)):
            C.paste(im(fi), (j * 216 + (8 if j >= 2 else 0), r * 400 + 16))
        d.text((3, r * 400 + 2), f"cut {r + 1} @ {c:.2f}s (frames {f0 - 2}..{f0 + 1})", fill="yellow")
    C.save(P(slug, "out", "cuts.jpg"), quality=86)
    shutil.rmtree(td, ignore_errors=True)
    print(P(slug, "out", "sheet.jpg")); print(P(slug, "out", "cuts.jpg"))


def frame(slug, src, t, fit="cover", x=0.5, scale=1.0, pre=None, y=0.5, aspect=None):
    """one output-size frame of a source (framed like a shot) with a 100 px grid -> out/frame_<t>.jpg, to read device x/y.
    pre = ffmpeg crop filters before framing (default: the shorts.json "pre", or the "pre" of a shot cut from this source near t)"""
    from PIL import Image, ImageDraw
    os.makedirs(P(slug, "out"), exist_ok=True)
    f = P(slug, "out", f"frame_{os.path.basename(src)}_{t}.jpg")
    cfg = jl(P(slug, "shorts.json"), {}) or {}
    box = layout_box(merged_cfg(cfg))
    s = _src(slug, src)
    if pre is None:
        near = [sh for sh in cfg.get("shots", []) if os.path.basename(str(sh.get("src", ""))) == os.path.basename(src)
                and float(sh.get("in", 0)) - 0.05 <= t <= float(sh.get("in", 0)) + 4]
        pre = (near[0].get("pre") if near and "pre" in near[0] else cfg.get("pre", "")) or ""
    if pre and not pre.endswith(","):
        pre += ","
    if box:                                                # bars / window: the frame inside the clip box, on black
        sw, sh = _wh(s)
        if fit == "cover" and (sh > sw) != (box["h"] > box["w"]):
            fit = "contain"
        run(["ffmpeg", "-v", "error", "-y", *([] if _is_still(s) else ["-ss", str(t)]), "-i", s, "-frames:v", "1", "-filter_complex",
             f"[0:v]{pre}{fit_vf(s, fit, x, w=box['w'], h=box['h'], scale=scale)},format=yuvj420p[o]", "-map", "[o]", f])
        bg = Image.new("RGB", (W, H), "black"); bg.paste(Image.open(f).convert("RGB"), (box["x"], box["y"])); bg.save(f, quality=92)
    else:
        mc = merged_cfg(cfg)
        asp = float(aspect or (mc.get("fit_rules") or {}).get("box_aspect") or 1.0)
        run(["ffmpeg", "-v", "error", "-y", *([] if _is_still(s) else ["-ss", str(t)]), "-i", s, "-frames:v", "1", "-filter_complex",
             f"[0:v]{pre}{fit_vf(s, fit, x, y, scale=scale, aspect=asp, bg=mc.get('bg'))},format=yuvj420p[o]", "-map", "[o]", f])   # JPEG: full range (a still source failed)
    im = Image.open(f).convert("RGB"); d = ImageDraw.Draw(im)
    if fit == "box" and not box:                           # the box outline (devices go inside it or in the blurred margin)
        bh = min(H, int(round(W / max(float(aspect or (merged_cfg(cfg).get("fit_rules") or {}).get("box_aspect") or 1.0), 0.3)))) // 2 * 2
        d.rectangle([0, (H - bh) // 2, W - 1, (H - bh) // 2 + bh], outline=(0, 255, 255), width=4)
    for gx in range(0, W, 100):
        d.line([(gx, 0), (gx, H)], fill=(255, 255, 0) if gx % 500 == 0 else (90, 90, 90), width=1); d.text((gx + 2, 2), str(gx), fill="yellow")
    for gy in range(0, H, 100):
        d.line([(0, gy), (W, gy)], fill=(255, 255, 0) if gy % 500 == 0 else (90, 90, 90), width=1); d.text((2, gy + 2), str(gy), fill="yellow")
    im.save(f, quality=88); print(f)


def _expect_size(slug):
    """the output size this project is made for: "aspect" 16:9 / landscape / wide in facecam.json / shorts.json / clips.json (Head Cast
    long-form renders through this qc) or an explicit width / height in hf_short/short.json -> 1920x1080; else the 1080x1920 short"""
    meta = jl(P(slug, "hf_short", "short.json"), {}) or {}
    if meta.get("width") and meta.get("height"):
        return int(meta["width"]), int(meta["height"])
    for f in ("facecam.json", "shorts.json", "clips.json"):
        a = str((jl(P(slug, f), {}) or {}).get("aspect") or "")
        if a in ("16:9", "landscape", "wide"):
            return 1920, 1080
        if a:
            break
    return W, H


def _qc_scores(slug, out, meta):
    from studio.clean_cuts import scores
    box = layout_box(merged_cfg(dict(jl(P(slug, "shorts.json"), {}) or {}, format=meta.get("format", "fact"))))
    if box:                                                   # bars / window: score the clip box only (the black bars hide the cuts)
        proxy = P(slug, "out", "qc_box.mp4")
        run(["ffmpeg", "-v", "error", "-y", "-i", out, "-an", "-vf", f"crop={box['w']}:{box['h']}:{box['x']}:{box['y']}", "-c:v", "libx264",
             "-preset", "ultrafast", "-crf", "20", proxy])
        sc = scores(proxy); os.remove(proxy)
        return sc
    return scores(out)


TURN1 = {"but", "so", "except", "until", "however", "instead", "yet", "unless", "suddenly"}
TURN2 = {("that's", "when"), ("which", "means"), ("turns", "out"), ("that", "is")}


def _script_text(slug):
    try:
        return _script(slug)
    except OSError:
        return ""


def voice_checks(slug, words=None, cfg=None):
    """the voice-over checks of experts 4a.3 / qc 4b A B E F G + the length target + the CTA rule -> [(status, id, message)].
    WARN = fix before posting if you can; FAIL = a hard rule (generic CTA, CTA not last, recap ending)."""
    from studio import shortslint as SL
    cfg = merged_cfg(cfg if cfg is not None else (jl(P(slug, "shorts.json"), {}) or {}))
    fmt = cfg.get("format", "fact")
    words = words if words is not None else load_words(slug, cfg)
    R = []
    if not words or fmt in SILENT or fmt == "textcomm":
        return R
    first = words[0]["s"]
    R.append(("PASS" if first <= 0.15 else "WARN", "A", f"first word at {first:.2f} s (instant start: <= 0.15 s)"))
    sp = sentence_spans(words)
    he = words[sp[0][1] - 1]["e"]
    R.append(("PASS" if he <= 3.0 else "WARN", "B", f"hook (sentence 1, {sp[0][1] - sp[0][0]} words) ends at {he:.2f} s (<= 3.0 s: ~10 words max)"))
    span = max(words[-1]["e"] - first, 0.1); wps = len(words) / span
    lo, hi = cfg.get("pace") or ((2.5, 3.5) if fmt == "commentary" else (2.5, 3.9))
    R.append(("PASS" if lo <= wps <= hi else "WARN", "E", f"pace {wps:.2f} words/s ({lo}-{hi})"))
    toks = [_tok(w["w"]) for w in words]
    marks = [first]
    for i, t in enumerate(toks):
        if t in TURN1 or (i + 1 < len(toks) and (t, toks[i + 1]) in TURN2):
            marks.append(words[i]["s"])
        elif fmt == "topn" and t == "number" and i + 1 < len(toks):   # a list: every "Number three" is a re-hook
            marks.append(words[i]["s"])
    for a_, b_ in sp:
        if words[b_ - 1]["w"].rstrip().endswith("?"):
            marks.append(words[b_ - 1]["e"])
    marks = sorted(set(marks + [words[-1]["e"]]))
    gap, at = max(((y - x, x) for x, y in zip(marks, marks[1:])), default=(0, 0))
    R.append(("PASS" if gap <= 10 else "WARN", "G", f"longest stretch without a turn / question: {gap:.1f} s from {at:.1f} s (<= 10 s; "
              "turn = but / so / except / until / however / that's when / which means / a question)"))
    total = words[-1]["e"]
    main = [m for m in marks[1:-1] if 0.25 * total <= m <= 0.55 * total and any(_tok(w["w"]) in ("but", "except", "however", "until")
                                                                                 for w in words if abs(w["s"] - m) < 0.01)]
    if fmt != "topn":                                            # a countdown re-hooks on every rank card instead
        R.append(("PASS" if main else "WARN", "G2", "main 'But...' turn at " + (f"{100 * main[0] / total:.0f} %" if main else "-- none at 25-55 % of the runtime")))
    text = _script_text(slug) or " ".join(w["w"] for w in words)
    sents = SL.sentences(text)
    g = SL.fk_grade(sents)
    jar = [(w, SL.JARGON[SL.norm(w)]) for w in dict.fromkeys(SL.words_of(text)) if SL.norm(w) in SL.JARGON]
    R.append(("PASS" if g <= 5 else "WARN", "F", f"reading grade {g} (<= 5)" + ("" if g <= 5 else
              "; long words: " + ", ".join(sorted({w for w in SL.words_of(text) if SL.syllables(w) >= 4}, key=len)[-4:]))))
    if jar:
        R.append(("WARN", "F2", "jargon: " + ", ".join(f"{w} -> {r}" for w, r in jar[:8])))
    tg, tsrc, tmeas = target_of(slug, cfg)
    dur = words[-1]["e"] + float(cfg.get("end_pad", DEFAULTS.get(fmt, {}).get("end_pad", 0.35)))
    if (jl(P(slug, "words.json"), {}) or {}).get("source") == "recording":     # their own recording: it IS the length
        R.append(("PASS", "LEN", f"{dur:.1f} s = the member's own recording: it sets the length (never cut or re-voiced to fit "
                  f"a target)"))
    else:
        ok = abs(dur - tg) <= max(3.0, 0.15 * tg)
        R.append(("PASS" if ok else "WARN", "LEN", f"{dur:.1f} s vs target {tg:.0f} s ({tsrc})" + ("" if ok else
                  f" - aim {round(tg * wps)} words at this voice's {wps:.2f} w/s: cut / add real content, never change the voice speed")))
    try:                       # the playbook's script checklist (studio.shortslint): CTA rule (ONE story-tied CTA, never generic), hook
        lf = "commentary" if cfg.get("style") == "curio" else LINT_FMT.get(fmt, "fact")   # size, payoff after 70 %, turns, rhythm, numbers ...
        if os.path.exists(P(slug, "script.txt")):
            res = SL.run(slug, lf, tg, title=cfg.get("title") or None, topic=cfg.get("topic") or None)
        else:
            res = SL.lint(text, lf, seconds=tg, title=cfg.get("title") or None, topic=cfg.get("topic") or None)
        for c in res["checks"]:
            if c["check"] in ("grade", "jargon", "length"):        # measured above on the real voice (F, F2, LEN)
                continue
            if c["status"] != "PASS" or (c["check"] == "clean end" and "CTA" in c["msg"]):
                R.append((c["status"], f"LINT {c['check']}", c["msg"] + (f"  > {SL.short(c['line'], 80)}" if c.get("line") else "")))
        R.append(("PASS" if not res["fail"] else "FAIL", "LINT", f"shortslint: {res['pass']} PASS, {res['warn']} WARN, {res['fail']} FAIL "
                  f"(`python -m studio.shortslint {slug}` for the full list)"))
    except (Exception, SystemExit) as ex:
        R.append(("WARN", "LINT", f"shortslint failed ({str(ex)[:80]})"))
    return R


LEADIN = re.compile(r"^(what would you do|what if i told you|if i told you|imagine|have you ever|did you know|picture this|let me tell you|"
                    r"so,? |okay|today|here'?s (the|a|why)|ever wondered|you won'?t believe|in this video)", re.I)


def style_checks(slug, cfg, words, shots=None, devs=None, hook=None, f0=None):
    """the curio style's own rules (research/commentary_formats/zver.md 5b gap 8): the subject named AND moving by 5 s, no slow
    lead-in, wall-to-wall voice (no pause over max_pause), 0-4 devices never closer than device_gap, no closing question / CTA,
    no landscape clip left in the 608 px full-width band. -> [(status, id, message)]"""
    from studio import shortslint as SL
    if cfg.get("style") != "curio":
        return []
    R = []
    text = _script_text(slug) or " ".join(w["w"] for w in words or [])
    sents = SL.sentences(text)
    hm = float(cfg.get("hook_max_s", 5.0))
    if words:
        sp = sentence_spans(words)
        he = words[sp[0][1] - 1]["e"]
        R.append(("PASS" if he <= hm else "WARN", "curio hook", f"sentence 1 ends at {he:.1f} s (the thing named + shown moving by {hm:.0f} s; "
                  "winners do it in 3.5-5 s)"))
        gaps = [(round(b["s"] - a["e"], 2), round(a["e"], 2)) for a, b in zip(words, words[1:]) if b["s"] - a["e"] > float(cfg.get("max_pause", 0.15)) + 0.02]
        if gaps:
            g = max(gaps)
            R.append(("WARN", "curio pauses", f"{len(gaps)} pause(s) over {cfg.get('max_pause', 0.15)} s in the voice (longest {g[0]} s at {g[1]} s): "
                      "the voice runs wall-to-wall - `voice` again (it tightens pauses for this style)"))
    if sents:
        if LEADIN.search(sents[0].strip("\"' ")):
            R.append(("WARN", "curio lead-in", f"slow lead-in \"{SL.short(sents[0], 60)}\" - start ON the thing doing the surprising thing "
                      "(the weakest reference opened with \"What would you do if I told you...\", 9 s before the subject)"))
        title = f"{cfg.get('title') or ''} {cfg.get('topic') or ''}"
        tw = [w for w in SL.words_of(title) if SL.norm(w) not in SL.STOP and len(w) > 2]
        hw = [w for w in SL.words_of(sents[0]) if SL.norm(w) not in SL.STOP and len(w) > 2]
        if tw and not any(SL.same_word(a, b) for a in hw for b in tw):
            R.append(("WARN", "curio subject", f"sentence 1 does not name the subject of the title / topic ({', '.join(tw[:4])})"))
        last = sents[-1]
        if last.rstrip().endswith("?") or SL.CTA_WORD.search(last) or SL.STORY_CTA.search(last):
            R.append(("WARN", "curio end", f"the last line is a question / CTA (\"{SL.short(last, 50)}\"): this style ends ON the payoff word "
                      "(the biggest number / twist / consequence), no question, no subscribe"))
    if f0 and "WEAK" in f0:
        R.append(("WARN", "curio frame 0", f"frame 0 {f0.split('-> ')[-1]}: the first shot must be the thing MOVING"))
    elif hook and hook.get("motion") is not None and hook["motion"] < 1.2:
        R.append(("WARN", "curio frame 0", f"the first shot barely moves (motion {hook['motion']}): open on the thing in action"))
    dv = sorted((d for d in devs or [] if d["type"] not in ("blurbox", "punch", "flash")), key=lambda d: d["t"])
    mx = int(cfg.get("devices_max", 4)); gap = float(cfg.get("device_gap", 6.0))
    if len(dv) > mx:
        R.append(("WARN", "curio devices", f"{len(dv)} devices (this style uses 0-{mx}: graphics are rare, the clips carry it)"))
    close = [(a["type"], b["type"], round(a["t"], 1)) for a, b in zip(dv, dv[1:]) if 0.35 < b["t"] - a["t"] < gap]
    if close:
        R.append(("WARN", "curio devices", "devices closer than " + f"{gap:.0f} s: " + ", ".join(f"{x} -> {y} at {t} s" for x, y, t in close[:3])
                  + " (an arrow + a circle together is fine)"))
    for k, sh_ in enumerate(shots or []):
        try:
            sw, shh = _wh(sh_.get("_src") or _src(slug, sh_["src"]))
        except SystemExit:
            continue
        if sw > shh * 1.2 and (sh_.get("_fit") or sh_.get("fit")) == "blur" and float(sh_.get("scale", 1.0)) < 1.3:
            R.append(("WARN", "curio framing", f"shot {k} ({os.path.basename(sh_['src'])}) is a landscape clip in the 608 px band: "
                      "use \"fit\": \"box\" (or leave fit out - the style boxes it)"))
    return R


def print_checks(R, tag="[voice]"):
    for st, k, msg in R:
        if st != "PASS":
            print(f"{tag} {'WARNING' if st == 'WARN' else 'FAIL'} {k}: {msg}")
        else:
            print(f"{tag} ok {k}: {msg}")


def credits_of(slug):
    """credit lines per source file: src/ (sources.json), pool films (films.json), pool images / files (credits.json), a GTA 6
    Short's pool clips (pool/gta6_pool.json, studio.gta6 pool: another creator's clip with ITS "Gameplay: <channel> (YouTube)" line,
    the official trailers' links, the member's own gameplay)"""
    out = {}
    for k, r in (jl(P(slug, "sources.json"), {}) or {}).items():
        if isinstance(r, dict) and r.get("file"):
            out[r["file"]] = r.get("credit") or r.get("url")
    for k, r in (jl(P(slug, "pool", "films.json"), {}) or {}).items():
        out[f"pool/{k}.mp4"] = f"{r.get('title', '')[:50]} - {r.get('channel', '')} - {r.get('url', '')}"
    gp = jl(P(slug, "pool", "gta6_pool.json"), []) or []
    for r in gp if isinstance(gp, list) else []:
        if isinstance(r, dict) and r.get("file"):
            f = str(r["file"]).replace("\\", "/")                # (pools made before 2026-11-12 wrote pool\gta6_1.mp4)
            f = f if f.startswith("pool/") else "pool/" + os.path.basename(f)
            out[f] = (f"{r['credit']} - {r.get('url') or ''}".rstrip(" -") if r.get("credit") else
                      f"Footage: Rockstar Games (official trailer) - {r['url']}" if r.get("url") else "the member's own gameplay (no credit needed)")
    for k, r in (jl(P(slug, "credits.json"), {}) or {}).items():
        out[k] = r if isinstance(r, str) else (r.get("credit") or r.get("url"))
    return out


def _cropdetect(path, t):
    o = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "4", "-vf", "cropdetect=limit=24:round=2:reset=0",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    m = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", o)
    return tuple(int(x) for x in m[-1]) if m else None


def _bars(path, t):
    """uniform black bands at top + bottom (or left + right) of the frame at t -> "top 12 % / bottom 12 %" or None. Unlike cropdetect it
    needs BOTH sides flat black (a letterbox), so dark space / night footage with a lit Earth below is not a bar"""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1", "-vf", "scale=108:192,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    if len(raw) < 108 * 192:
        return None
    g = np.frombuffer(raw[:108 * 192], np.uint8).reshape(192, 108).astype(float)
    flat = lambda a: a.mean() < 10 and a.std() < 4
    def run_(rows):
        n = 0
        for r in rows:
            if not flat(r):
                break
            n += 1
        return n
    top, bot = run_(g), run_(g[::-1])
    left, right = run_(g.T), run_(g.T[::-1])
    if top >= 10 and bot >= 10 and abs(top - bot) <= 0.5 * max(top, bot):
        return f"top {100 * top // 192} % / bottom {100 * bot // 192} %"
    if left >= 6 and right >= 6 and abs(left - right) <= 0.5 * max(left, right):
        return f"left {100 * left // 108} % / right {100 * right // 108} %"
    return None


def thumb_test(slug, out):
    """4b-D: frame 0 + the frame at 1.0 s at phone-feed size (270 px wide), side by side -> out/thumb_test.jpg"""
    from PIL import Image
    fs = []
    for t in (0.0, 1.0):
        f = P(slug, "out", f"_thumb_{t}.jpg")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", out, "-frames:v", "1", "-vf", "scale=270:-2", f]); fs.append(f)
    ims = [Image.open(f).convert("RGB") for f in fs]
    S = Image.new("RGB", (sum(i.width for i in ims) + 20, max(i.height for i in ims)), "#222"); x = 0
    for i in ims:
        S.paste(i, (x, 0)); x += i.width + 20
    S.save(P(slug, "out", "thumb_test.jpg"), quality=90)
    for f in fs:
        os.remove(f)
    return P(slug, "out", "thumb_test.jpg")


def qc(slug):
    """the finished short: format / loudness / cuts / black (PROBLEM = fix it) + the experts' 4b checks A-Q: the measurable ones
    automatic (WARN), the LOOK ones printed as a checklist -> out/qc.json"""
    from studio import shortslint as SL
    out = P(slug, "out", "short.mp4"); meta = jl(P(slug, "hf_short", "short.json"))
    cfg0 = jl(P(slug, "shorts.json"), {}) or {}
    fmt = meta.get("format") or cfg0.get("format", "fact")
    cfg = merged_cfg(dict(cfg0, format=fmt))
    words = load_words(slug, cfg) if fmt not in SILENT and fmt != "textcomm" else []
    silent = bool(meta.get("silent")) or (fmt in SILENT and not words)
    progress.set(slug, "qc", 10, "checking")
    probs, warns, look = [], [], []
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,pix_fmt,width,height,r_frame_rate:format=duration",
                                    "-of", "json", out], capture_output=True, text=True).stdout)
    v = [s for s in pr["streams"] if s.get("width")][0]; dur = float(pr["format"]["duration"])
    print(f"[qc] {v['codec_name']} {v['pix_fmt']} {v['width']}x{v['height']} {v['r_frame_rate']} fps, {dur:.2f}s")
    ew, eh = _expect_size(slug)
    if v["codec_name"] != "h264" or v["pix_fmt"] != "yuv420p" or (v["width"], v["height"]) != (ew, eh):
        probs.append(f"N format is not h264 yuv420p {ew}x{eh}")
    # H: the end. Voiced: 0.2-0.6 s after the last word (Jenny Hoyos: a 1 s tail cost ~5 points). Silent: hold 1.1-2.5 s after the payoff.
    last = meta.get("last_word") if "last_word" in meta else (words[-1]["e"] if words else None)
    if silent:
        po = meta.get("payoff")
        if isinstance(po, (int, float)):
            tail = dur - float(po)
            print(f"[qc] ends {tail:.2f}s after the payoff (silent formats hold 1.1-2.5 s, then a hard cut, no loop)")
            if not 1.1 <= tail <= 2.5:
                probs.append(f"H ends {tail:.2f}s after the payoff (hold 1.1-2.5 s)")
        else:
            warns.append("H no \"payoff\" in shorts.json: the end hold cannot be checked (silent formats hold 1.1-2.5 s after it)")
    elif last:
        tail = dur - last
        e0, e1 = cfg.get("end_check") or (0.2, 0.6)              # curio: a hard cut 0.05-0.4 s after the payoff word
        print(f"[qc] ends {tail:.2f}s after the last word ({e0}-{e1})")
        if not e0 <= tail <= e1:
            probs.append(f"H ends {tail:.2f}s after the last word ({e0}-{e1})")
    from concurrent.futures import ThreadPoolExecutor
    _ex = ThreadPoolExecutor(1); _sc = _ex.submit(_qc_scores, slug, out, meta)
    o = subprocess.run(["ffmpeg", "-hide_banner", "-i", out, "-vf", "blackdetect=d=0.05:pix_th=0.06,freezedetect=n=0.003:d=2.6", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+)", o):
        probs.append(f"black {m.group(1)}-{m.group(2)}s")
    for m in re.finditer(r"freeze_start: ([\d.]+)", o):
        probs.append(f"freeze from {m.group(1)}s")
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", o); TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", o)
    if I:
        print(f"[qc] loudness {I[-1]} LUFS, true peak {TP[-1] if TP else '?'} dBFS (target -14 / <= -1)")
        if abs(float(I[-1]) + 14) > 1.5:
            probs.append(f"N loudness {I[-1]} LUFS")
        if TP and float(TP[-1]) > -1.0:
            probs.append(f"N true peak {TP[-1]} dBTP (> -1)")
        # M: nothing harsh in second 1 (the momentary loudness 0-1 s vs the integrated)
        mom = [(float(t), float(m)) for t, m in re.findall(r"t:\s*([\d.]+)\s+TARGET:\S+\s+LUFS\s+M:\s*(-?[\d.]+)", o)]
        m1 = max((m for t, m in mom if 0.35 <= t <= 1.0), default=None)
        rest = sorted(m for t, m in mom if t > 1.2 and m > -70)
        p90 = rest[int(len(rest) * 0.9)] if rest else None
        if m1 is not None:
            # the voice itself runs ~3-4 LU over the integrated value (the gaps pull it down): compare second 1 with the LOUD moments of
            # the rest of the short - only a hit / riser that makes second 1 the loudest part is the "harsh start" of 4b-M
            print(f"[qc] M first second: max momentary {m1:.1f} LUFS (integrated {float(I[-1]):.1f}, loud moments of the rest "
                  f"{p90 if p90 is None else round(p90, 1)})")
            if p90 is not None and m1 > p90 + 1.5:
                warns.append(f"M second 1 is {m1 - p90:.1f} LU louder than the loud moments of the rest: a riser / hit is too loud at the start")
    sc = _sc.result(); _ex.shutdown()
    for i in range(1, len(sc) - 1):                            # a single black frame in the picture (clip box) between two lit ones
        if sc[i][2] < 20 and sc[i - 1][2] > 35 and sc[i + 1][2] > 35:
            probs.append(f"BLACK FRAME at {sc[i][0]:.3f}s")
    hits = [t for t, s, _ in sc if s > 0.28]
    planned = meta["cuts"]; fps = meta["fps"]
    fxt = meta.get("fx", [])
    hits = [t for t in hits if not any(-0.05 < t - f < 0.2 for f in fxt)]       # flashes / punches / cards are planned jumps
    for t in hits:
        if not any(abs(t - c) < 1.5 / fps for c in planned):
            probs.append(f"unplanned cut / jump at {t:.2f}s")
    for a, b in zip(hits, hits[1:]):
        if b - a < 2.5 / fps:
            probs.append(f"STRAY FRAME(S) {a:.3f}-{b:.3f}s")
    print(f"[qc] {len(hits)} visible cuts ({len(planned)} planned)")
    # C: frame 0
    lay = meta.get("layout") or cfg.get("layout")
    weak, f0 = frame0_check(out, fps, layout_box(cfg))
    print(f"[qc] C frame 0: {f0}")
    if weak:
        warns.append(f"C frame 0 is weak ({f0.split('-> WEAK: ')[-1]}): open on the most striking MOVING frame (the feed shows it as the thumbnail)")
    # L: full frame (no letterbox outside textcomm / bars / window)
    if fmt != "textcomm" and lay not in ("bars", "window", "band"):
        bad = []
        for t in [dur * k / 8 for k in range(1, 8)]:
            b_ = _bars(out, t)
            if b_:
                bad.append(f"{t:.1f}s {b_}")
        if len(bad) >= 3:                                         # bars on 3+ of 7 frames: a letterbox, not one dark (space / night) shot
            probs.append(f"L letterbox / black bars ({', '.join(bad[:3])}): fill the 9:16 frame (cover / blur / box / frame34)")
        elif bad:
            warns.append(f"L black bands on {', '.join(bad)} - a dark shot or a letterboxed clip? LOOK at the sheet")
    if fmt != "textcomm" and cfg.get("style") != "curio" and lay not in ("bars", "window", "frame34"):
        bsh = [s_ for s_ in meta.get("shots") or [] if isinstance(s_, dict) and s_.get("fit_used") in ("blur", "band", "box", "contain")]   # Head Cast writes [a, b, scale] lists
        bdur = sum(float(s_.get("dur") or 0) for s_ in bsh)
        if bdur > 0.15 * dur:
            warns.append(f"L {100 * bdur / dur:.0f} % of the runtime is a clip in a band / box on a blur - fill the 9:16 frame "
                         "(the focus-aware cover crop: leave \"fit\" out); bars only in textcomm")
    # A B E F G + LEN + CTA (the voice-over)
    for st_, k, msg in voice_checks(slug, words, cfg):
        if st_ == "FAIL":
            probs.append(f"{k} {msg}")
        elif st_ == "WARN":
            warns.append(f"{k} {msg}")
    for m_ in meta.get("style_warn") or []:
        warns.append(f"STYLE {m_}")
    # H payoff position (voiced): the payoff word (the drop) in the last 25 %
    drop = meta.get("drop")
    if not silent and words and drop is not None and drop / max(dur, 0.1) < 0.75 and not cfg.get("payoff"):
        warns.append(f"H the drop (payoff) is at {100 * drop / dur:.0f} % - the payoff belongs in the last 25 % (set \"payoff\" if the drop is a re-hook)")
    # J: a visual change at least every 3 s, except one payoff hold
    lim, hold_ok = {"replay": (4.0, 8.0)}.get(fmt, (3.5, 8.0) if silent else (3.0, 6.0))
    ch = sorted({0.0, dur} | {round(c, 2) for c in planned} | {round(f, 2) for f in fxt} | {round(t, 2) for t in meta.get("dev_t") or []})
    gaps = sorted(((b - a, a) for a, b in zip(ch, ch[1:])), reverse=True)
    long_ = [g for g in gaps if g[0] > lim]
    if long_ and (long_[0][0] > hold_ok or len(long_) > 1):
        warns.append("J no visual change for " + ", ".join(f"{g:.1f} s at {a:.1f} s" for g, a in long_[:3]) +
                     f" (a cut / device every {lim:.0f} s; one payoff hold <= {hold_ok:.0f} s is fine)")
    # K: safe zone (the Shorts title / buttons cover the bottom ~400 px and the right ~140 px)
    cb = meta.get("caption_box")
    if cb and cb[1] > SAFE_BOTTOM:
        warns.append(f"K captions reach y {cb[1]} (keep them above {SAFE_BOTTOM}: caption_opts y <= {SAFE_CAP_Y})")
    for d in meta.get("devices") or []:
        x, y, r = d.get("x"), d.get("y"), d.get("r") or 60
        if d["type"] == "label" and d.get("pos") == "bottom" and y is None:
            y = 1560
        if (y is not None and y + r * 0.5 > SAFE_BOTTOM) or (x is not None and x + r * 0.5 > SAFE_RIGHT + 60):
            warns.append(f"K {d['type']} at {d['t']}s (x {x}, y {y}) sits under the Shorts UI (bottom {SAFE_BOTTOM} / right {SAFE_RIGHT})")
    # P: title
    title = (cfg.get("title") or "").strip()
    if title:
        hook = (SL.sentences(_script_text(slug)) or [""])[0] if words else (cfg.get("topic") or "")
        hw = [w for w in SL.words_of(hook) if SL.norm(w) not in SL.STOP]
        ok40 = any(SL.same_word(w, x) for w in SL.words_of(title[:40]) if SL.norm(w) not in SL.STOP for x in hw) or not hw
        if len(title) > 60 or not ok40:
            warns.append(f"P title '{title}' - {len(title)} chars (<= 60)" + ("" if ok40 else "; no hook word in its first 40 characters"))
    else:
        warns.append("P no \"title\" in shorts.json (<= 60 characters, the hook noun inside the first 40)")
    # LOOK checklist (D, I, O, Q)
    tt = thumb_test(slug, out)
    look.append(f"D thumbnail test: LOOK at {os.path.relpath(tt, ROOT)} (frame 0 | 1.0 s at phone size, no sound): subject obvious, centred, "
                "<= 3 objects, makes sense on mute")
    if words:
        sents = SL.sentences(_script_text(slug)) or [" ".join(w["w"] for w in words)]
        lw, fw = " ".join(w["w"] for w in words[-6:]), " ".join(w["w"] for w in words[:6])
        look.append(f"I loop read: \"...{lw} | {fw}...\" reads as one sentence; the last line is no wrap-up (so next time / thanks / follow)")
        if SL.WRAP.search(sents[-1]):
            warns.append(f"I the last line is a wrap-up: {SL.short(sents[-1], 70)}")
        look.append(f"Q promise kept: HOOK \"{SL.short(sents[0], 90)}\" -> END \"{SL.short(sents[-1], 90)}\" - the end delivers exactly what the "
                    "hook promised (no tie, no bait)")
    else:
        look.append("I loop / end: silent formats hard-cut 1.1-2.5 s after the payoff (no seamless loop); the title carries the hook")
        look.append("Q promise kept: the verdict / payoff answers the title's question (no bait)")
    cr = credits_of(slug)
    used = sorted({str(s_.get("src", "")).replace("\\", "/") for s_ in cfg.get("shots") or []})
    miss = [u for u in used if u and u not in cr and not u.startswith("clips/")]
    look.append("O credits (description): every third-party clip credited; no other platform's logo / handle left on screen without that "
                "creator's OK" + "".join(f"\n         {u}: {cr[u]}" for u in used if u in cr) + ("" if any(u in cr for u in used) else " - none recorded"))
    if miss:
        warns.append(f"O no credit recorded for {', '.join(miss[:5])} (sources.json / pool/films.json / credits.json)")
    for p_ in sorted(set(probs)):
        print("[qc] PROBLEM:", p_)
    for w_ in warns:
        print("[qc] WARN:", w_)
    print("[qc] LOOK (Claude, before delivering):")
    for l_ in look:
        print("     -", l_)
    print("[qc] clean" if not probs else f"[qc] {len(set(probs))} problem(s)")
    json.dump({"problems": sorted(set(probs)), "warnings": warns, "look": look, "duration": round(dur, 3), "format": fmt},
              open(P(slug, "out", "qc.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    progress.set(slug, "qc", 100, "clean" if not probs else f"{len(set(probs))} problems")
    return probs


# ================================================================ voice
def _script(slug):
    txt = open(P(slug, "script.txt"), encoding="utf-8").read()
    return " ".join(l.strip() for l in txt.splitlines() if l.strip() and not l.strip().startswith("#"))


LANG_VOICE = {"english": "en-US-AndrewNeural", "french": "fr-FR-HenriNeural", "spanish": "es-ES-AlvaroNeural", "german": "de-DE-ConradNeural",
              "portuguese": "pt-BR-AntonioNeural", "italian": "it-IT-DiegoNeural", "dutch": "nl-NL-MaartenNeural", "arabic": "ar-SA-HamedNeural",
              "hindi": "hi-IN-MadhurNeural", "japanese": "ja-JP-KeitaNeural"}


def _req_voice(slug):
    """the voice the member picked on the Shorts Studio page (options.voice / language of this request or its parent <request>_N):
    "own" (they uploaded their recording), clone:<id> (their cloned voice, My voices), voicebox:<id>, an edge-tts name; "auto" =
    the free edge-tts voice for the request's language. A Script Reaper short (no job.json) carries the voice the member
    picked there in target.json "voice" / "language" (studio.scripter to-video)."""
    o = _voice_opts(slug)
    v = str(o.get("voice") or "auto")
    if v == "own" or v.startswith(("voicebox:", "clone:", "fish:", "ai33:")):          # fish:<id> = Fish Audio (studio/voice_fish.py)
        return v
    if v != "auto" and re.match(r"^[a-z]{2}-[A-Z]{2}-\w+Neural$", v):
        return v
    return LANG_VOICE.get(str(o.get("language") or "English").strip().lower(), "en-US-AndrewNeural")


def _voice_opts(slug):
    """voice + language: the page request's options (job.json), else a Script Reaper short's target.json"""
    o = _req_opts(slug)
    if o:
        return o
    t = jl(P(slug, "target.json"), {}) or {}
    return {k: t[k] for k in ("voice", "language") if t.get(k)}


def _req_own_audio(slug):
    """the recording the member uploaded: on the Shorts Studio page (options.own_audio of this request or its parent), or for a
    Script Reaper short script (target.json "own_audio" of a plain project, studio.scripter to-video), or None"""
    for s in [slug] + ([re.sub(r"_\d+$", "", slug)] if re.search(r"_\d+$", slug) else []):
        j = jl(P(s, "job.json"), {}) or {}
        f = (j.get("options") or {}).get("own_audio") if j.get("kind") == "shorts" else None
        f = f or (jl(P(s, "target.json"), {}) or {}).get("own_audio")
        if f and os.path.exists(P(s, f)):
            return P(s, f)
    return None


def voice(slug, name=None, rate=None, speed=None):
    """script.txt -> voice.mp3 with exact word times, pauses > 0.35 s tightened (compact VO), through studio.voices.shorts_voice
    (ONE path for every voice): an edge-tts name (free voice, WordBoundary times, rate +6% by default), clone:<id> (the member's
    cloned voice, My voices: the script's words forced-aligned; its pace = `speed`, an explicit rate becomes that speed, default
    its own natural pace - the measured words/s is printed) or voicebox:<id>. An uploaded voice.mp3 without script.txt is
    transcribed with WhisperX instead ("own" = the page's uploaded recording is copied in as voice.mp3 first).
    name None = the page request's voice / language (job.json options), else en-US-AndrewNeural."""
    progress.set(slug, "transcribe", 5, "voice-over")
    vo = P(slug, "voice.mp3")
    lang, copied = None, False
    if name is None:
        name = _req_voice(slug)
        lang = _voice_opts(slug).get("language") or None        # the script's language (a cloned voice reads it in that language)
        if name == "own":
            own = _req_own_audio(slug)
            if not os.path.exists(vo) and own:                   # the member's upload (request folder) -> this short's voice.mp3
                run(["ffmpeg", "-v", "error", "-y", "-i", own, "-vn", "-ac", "1", "-ar", "48000", "-b:a", "192k", vo])
                print(f"[shorts] own voice: the member's recording {os.path.relpath(own, ROOT)} -> projects/{slug}/voice.mp3")
                copied = True
            if not os.path.exists(vo):
                sys.exit(f"the member chose 'my own voice': put their recording in projects/{slug}/voice.mp3 (then run voice again "
                         f"without script.txt to transcribe it, or keep script.txt for the spelling) - or pass --voice <edge voice>")
            if os.path.exists(P(slug, "script.txt")):                          # never overwrite THEIR recording with a TTS voice
                os.replace(P(slug, "script.txt"), P(slug, "script_member.txt"))
                print(f"[shorts] own voice: transcribing voice.mp3 (script kept as script_member.txt)")
    if os.path.exists(P(slug, "script.txt")) and not _script(slug).strip():
        sys.exit(f"projects/{slug}/script.txt has only the # template lines: write the script first")
    if not os.path.exists(P(slug, "script.txt")):
        if not os.path.exists(vo):
            sys.exit("no script.txt and no voice.mp3")
        wav = P(slug, "voice16k.wav"); run(["ffmpeg", "-v", "error", "-y", "-i", vo, "-ac", "1", "-ar", "16000", wav])
        cwd = os.getcwd(); os.chdir(ROOT)
        try:
            from studio.transcribe import transcribe
            if os.path.exists(P(slug, "words.json")):
                os.remove(P(slug, "words.json"))
            transcribe(wav, slug)
        finally:
            os.chdir(cwd)
        d = jl(P(slug, "words.json"), {}) or {}
        ws = d.get("words") or []
        d["source"] = "recording"                                # a recording: it sets the length (voice_checks LEN)
        if copied and ws and ws[0]["s"] > 0.15:                  # the page upload: silence before the first word cut to 0.1 s
            lead = round(ws[0]["s"] - 0.1, 3)
            run(["ffmpeg", "-v", "error", "-y", "-i", vo, "-ss", f"{lead:.3f}", "-ac", "1", "-ar", "48000", "-b:a", "192k", P(slug, "voice_trim.mp3")])
            os.replace(P(slug, "voice_trim.mp3"), vo)
            run(["ffmpeg", "-v", "error", "-y", "-i", vo, "-ac", "1", "-ar", "16000", wav])     # "audio" = the trimmed voice too
            ws = [dict(w, s=round(max(0.0, w["s"] - lead), 3), e=round(max(0.02, w["e"] - lead), 3)) for w in ws]
            d.update(words=ws, duration=round(_dur(vo), 3), trimmed_lead=lead)
            print(f"[shorts] own voice: {lead:.2f} s of silence before the first word cut (the hook starts at once)")
        mtxt = ""                                                # the member's script = the captions' spelling (never re-voiced)
        if os.path.exists(P(slug, "script_member.txt")):
            mtxt = " ".join(l.strip() for l in open(P(slug, "script_member.txt"), encoding="utf-8").read().splitlines()
                            if l.strip() and not l.strip().startswith("#"))
        if not mtxt.strip() and name == "own":
            mtxt = str(_req_opts(slug).get("script") or "")
        if ws and mtxt.strip():
            from studio import voices as V
            ws, nfix = V.spell_fix(ws, mtxt)
            d["words"], d["spelling_from"] = ws, "the member's script"
            print(f"[shorts] own voice: captions spelled like the member's script ({nfix} misheard word(s) fixed; every word they "
                  f"said is kept)")
        json.dump(d, open(P(slug, "words.json"), "w", encoding="utf-8"), ensure_ascii=False)
        print_checks(voice_checks(slug))
        print_checks(style_checks(slug, merged_cfg(jl(P(slug, "shorts.json"), {}) or {}), load_words(slug, {})), "[voice]")
        return
    text = _script(slug)
    import hashlib
    from studio import voices as V
    vc = merged_cfg(jl(P(slug, "shorts.json"), {}) or {})
    mp = float(vc.get("max_pause") or 0.35)                       # curio: zero pauses (<= 0.15 s), the voice is wall-to-wall
    edge = bool(V.EDGE_RE.match(name))
    if edge and speed is None:                                    # the edge-tts key as before: an unchanged script keeps its voice
        rate = rate or V.SHORTS_RATE
        vkey = hashlib.md5(json.dumps([text, name, rate]).encode("utf-8")).hexdigest()
    else:
        vkey = hashlib.md5(json.dumps([text, name, rate, speed, mp, lang]).encode("utf-8")).hexdigest()
    old = jl(P(slug, "words.json"), {}) or {}
    if old.get("tts_key") == vkey and os.path.exists(vo) and abs(_dur(vo) - float(old.get("duration") or 0)) < 0.05 and old.get("words"):
        print(f"[shorts] voice.mp3 is already this script + voice ({old.get('engine') or name}) - kept (delete words.json to make it again)")
        progress.set(slug, "transcribe", 100, f"{len(old['words'])} words")
        print_checks(voice_checks(slug))
        return
    if not edge:
        print(f"[shorts] voice: {name} (the member's choice - never swapped; a cloned voice is slow on a CPU / hot GPU)")
    try:
        r = V.shorts_voice(text, name, vo, rate=rate, speed=speed, language=lang, max_pause=mp, log=print,
                           progress=lambda pct, msg: progress.set(slug, "transcribe", max(5, min(99, int(pct or 5))), str(msg)[:80]))
    except V.VoiceError as e:
        sys.exit(f"[shorts] the voice-over failed ({name}): {e}")
    words2 = r["words"]
    from studio import vlang as VL                                # the script's language, as the request gives it (2026-11-16, bug
    lw = VL.code(lang)                                            # mwf3kh6m: a video's language is read from words.json)
    json.dump({"audio": vo, "duration": r["duration"], "words": words2, "engine": r["engine"], "tts_key": vkey, "voice": name,
               "speed": r["speed"], "label": r["label"], **({"language": lw} if lw else {})},
              open(P(slug, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"[shorts] voice.mp3 {_dur(vo):.1f}s, {len(words2)} words, {r['wps']:.2f} words/s ({r['engine']}" +
          ("" if edge else f", speed x{r['speed']:.2f}") + ")")
    for n in r["notes"]:
        print(f"[shorts] voice note: {n}")
    print_checks(voice_checks(slug))
    print_checks(style_checks(slug, merged_cfg(jl(P(slug, "shorts.json"), {}) or {}), words2), "[voice]")
    progress.set(slug, "transcribe", 100, f"{len(words2)} words")


# ================================================================ new / search
SCRIPT_TPL = """# {topic}
# FACT short. {target}. Lines starting with # are not spoken. (library/shorts_playbook/PLAYBOOK.md 3 + 3c)
# Length = the niche's outlier shorts (`find --slug` / `length --auto`), never a fixed sweet spot; 2.5-3.9 words/s.
# 1 HOOK (sentence 1: 6-10 words, 12 max, spoken in <= 3 s, first word at 0.0 s): the subject named + a claim / question. No intro.
# 2 support / myth by 25 % -> 3 "But ..." turn at 25-55 % (+ a small turn or question every 6-10 s; over 30 s a 2nd turn at 60-75 %)
#   -> 4 the answer, one concrete number or name -> 5 PAYOFF after 70 % on the best clip, the last thing said (no recap after it).
# Reading grade <= 5, no jargon. End on the payoff word so it loops (no outro), or ONE story-tied CTA as the very last line
# ("Comment which one you'd pick", "Subscribe if you guessed it") - never a generic like / subscribe. `python -m studio.shortslint <slug>`.
"""
COMM_TPL = """# {topic}
# COMMENTARY short (library/shorts_playbook/PLAYBOOK.md 3b + 3c). {target} (narration words; 2.5-3.5 w/s).
# ONE paragraph, your own words (never the source's narration). First: `describe` the clip -> WHAT HAPPENS + THE SURPRISE -> 5 hooks.
# HOOK (sentence 1: 6-10 words, 12 max, <= 3 s): the situation + the payoff WITHHELD ("wait until you see his face when he opens it").
# Then the story beginning -> middle -> climax (cut straight to the climax), each line saying what is on screen at that moment;
# a "But..." turn at 25-55 %; the payoff after 70 %. End on the payoff, or ONE closing question / story-tied CTA as the last line
# (never like / subscribe). Credit the source in the description (sources.json "credit"). `python -m studio.shortslint <slug>`.
"""
TOPN_TPL = """# {topic}
# TOP-N COUNTDOWN with a withheld #1 (research/football_shorts/LESSONS.md R1). {target}.
# HOOK 0-4 s, ONE sentence: "These four <things> [share one odd trait], and number one [teaser that makes them guess]."
# ITEM x3 (#4, #3, #2): "Number four, <Name>." ALONE as its own sentence (the rank card lands on "Number") + one concrete,
#   checkable fact + one short punch line. #1: described WITHOUT the name (the picture may show it, the voice never names it).
# Last line = the ONE story-tied CTA: "Can you guess which one? Write it in the comments." (the bed stops on it, then it loops).
# No invented facts / quotes about real people; no generic like / subscribe; never a CTA in the hook.
"""
REPLAY_TPL = """# {topic}
# ONE-MOMENT REPLAY BREAKDOWN (research/football_shorts/LESSONS.md R2). {target}.
# HOOK 0-3 s: "When <who> thought <X>, he missed the one detail that cost <the result>." (situation + payoff withheld)
# SETUP: who, where, the score / minute, what everyone expects. DETAIL 1: the first thing to watch ("Look at the wall: three players, one gap.").
# "BUT" turn: what the taker / keeper does differently. PAYOFF: the moment at full speed + the one-line lesson; optional question.
# The SAME 6-12 s source window is replayed 4-6 times ("replay" passes in shorts.json), one new annotation per pass.
"""
CURIO_TPL = """# {topic}
# CURIOSITY EXPLAINER, style curio (research/commentary_formats/zver.md 4b). {target}. ONE paragraph, wall-to-wall voice (3.2-3.6 w/s).
# 1 HOOK (<= 4.5 s, 9-16 words, ONE sentence): the thing named + the curiosity ("Even 97 years later, this experiment is still running.",
#   "This is exactly why you should never X", "Most people think X, but they absolutely don't"). NEVER a preamble ("What would you do if...").
# 2 NAME by 5-10 s: "It's called X" / "It's the <superlative> in the world".  3 SETUP 10-35 %: who / where / when, 1-2 numbers, every clause filmable.
# 4 TURN at 28-50 %: "But ...".  5 MECHANISM 35-85 %: cause -> effect, 2-3 more numbers; optional teaser at 75-85 % ("And then, the shocking part.").
# 6 PAYOFF: the biggest number / twist / consequence - the LAST WORD is the payoff noun, on screen. NO question, NO CTA, no outro.
# 3-6 numbers (write digits: 1,000 lb), >= 1 proper name, sentences 6-18 words. Our own researched words; list the sources for the member.
"""
FOOTAGE_RIGHTS = """FOOTAGE RIGHTS (research/football_shorts/LESSONS.md section 6 - not legal advice): match broadcast footage (leagues, FIFA, UEFA)
  is owned by the league and licensed to broadcasters - commentary over it is NOT automatically fair use and it gets Content ID
  claims / strikes. Use: the member's OWN footage (their matches, training, a tactics board), licensed clips (written licence),
  a creator's WRITTEN permission for a fan clip (credit in the description), Creative Commons / public domain (Wikimedia Commons,
  CC BY YouTube, NASA / US federal; pre-1950s newsreels: check the country), or OUR drawn graphics (pitch diagrams, tables,
  the 3D / stickman engines). Never: another creator's edit, AI deepfake scenes of real players, invented quotes, mirrored /
  sped-up / cropped clips to dodge detection. No recipe here needs broadcast footage."""
MONTAGE_RISK = ("WARNING montage = music over clips with no voice of yours = the HIGHEST reused-content risk (YouTube demonetises "
                "compilations of other people's clips, experts O2 / O8): use the member's OWN / licensed / CC footage, add your own "
                "on-screen story (tags, captions, a verdict), or switch to `--format commentary` (your voice).")
# the format recipes (research/football_shorts/LESSONS.md section 5, research/visual_shorts/LESSONS.md section 4): what `new` writes into
# shorts.json "_recipe" + the devices each one uses (devices not in studio/shortstyles.py yet: shorts.FALLBACK_DEVICES or skipped)
RECIPES = {
    "topn": {"what": "TOP-N countdown with a withheld #1 (football R1: 11.4M / 7.7M / 2.5M)", "voiced": True,
             "devices": ["rankcard", "ring", "harrow", "label", "freeze", "pill"],
             "recipe": ["frame 1 = the CONTRAST shot (the opposite of the trait, or the trait at its most extreme) + ring / arrow on it",
                        "every item: {\"type\": \"rankcard\", \"at\": \"Number\", \"n\": 4, \"dur\": 0.8} then 3-4 shots of it, 2-3 s, the most striking last",
                        "label with the name on its first shot (helps muted viewers); ONE freeze on #2's proof shot",
                        "#1: 3 shots that hint, then 1.5 s of it for the guess; \"music_stop\": \"Can\" (the guess question) - the bed stops there",
                        "music bed -18 dB, a boom + whoosh on each rank card (the rankcard does it), no other SFX"]},
    "replay": {"what": "one moment replayed until it is understood (football R2: 1.34M free kick)", "voiced": True,
               "devices": ["replay", "ring", "arrow", "trajectory", "freeze", "spotlight", "reveal", "tag"],
               "recipe": ["the replay DEVICE (studio/shortdevices.py): {\"type\": \"replay\", \"at\": \"Look\", \"src\": \"src/c1.mp4\", \"in\": 12.0, "
                          "\"len\": 3.0, \"passes\": [{\"speed\": 1}, {\"speed\": 0.5, \"zoom\": 1.6, \"focus\": [x, y], \"marks\": [...]}, {\"speed\": 0.35, "
                          "\"hold\": 1.2}]} - passes + rewinds + a NEW mark per pass over the footage; or the plain shot key \"replay\": "
                          "[{\"dur\", \"speed\", \"pre\"}, ...] when each pass should be its own VO-timed cut",
                          "one NEW annotation per pass, never the same twice in a row: ring (dash) on the keeper -> arrows on the wall -> "
                          "trajectory on the ball path -> freeze + spotlight on the gap -> reveal on the goal",
                          "1-2 face close-ups between passes; the goal at full speed last; layout blur (16:9 over its own blur)"]},
    "duel": {"what": "measured duel X vs Y (visual B: HD16 62M) - SILENT", "voiced": False,
             "devices": ["vtext", "meter", "versus", "tint", "freeze", "ring", "harrow"],
             "recipe": ["t 0: wide action of A + the claim TYPED from frame 0 (text, 3-5 words, 2-tier, *claim* coloured)",
                        "act 1: A's attempt, slow-mo at the peak + meter (line ground -> head, number stepping every 0.25 s) or a speed number",
                        "red flash 0.15 s then white flash 0.15 s = act change; act 2: B's attempt, same meter",
                        "verdict: freeze / still of the decisive frame + the number big in yellow + 'B JUMPS *HIGHER*'; \"payoff\": <t>, "
                        "\"drop\" = the payoff (music swell); it HOLDS 2-2.5 s then hard-cuts (no loop)"]},
    "twoacts": {"what": "two acts: wrong -> consequence / revenge (visual C: 20M / 21M) - SILENT", "voiced": False,
                "devices": ["tag", "vtext", "tint", "ring", "emoji", "flash", "freeze", "strobe"],
                "recipe": ["t 0: two coloured tags (hero green #2BFF5A, villain orange #FF9A1F) or a typed setup caption (3-4 words)",
                           "act 1 (3-6 s): slow-mo on the foul / snub, red colorwash 0.3 s + ring on the victim's face",
                           "act change: \"cut_fx\": \"burn\" on that cut + a typed chapter ('NEXT MATCH', 1-2 s)",
                           "act 2: the same tags, the payoff (green wash / 'SHE DID IT'); revenge = shot \"grade\": \"cold\" slow-mo",
                           "\"payoff\": <t>; hold 1.5-2.5 s, hard end; 3-6 text items of 2-4 words in all"]},
    "beatcut": {"what": "one moment, many times, cut on the beat (visual D: KICKX 21M, SH10Comps 291M) - SILENT", "voiced": False,
                "devices": ["tag", "spotlight", "freeze", "emoji", "vtext"],
                "recipe": ["\"beats\": \"auto\" (the generated bed's grid, or librosa on a track) + shots with \"beats\": 2..4 instead of \"dur\"",
                           "ONE repeated unit 4-8 times (2.5-4 s): tag / spotlight on the hero -> the moment -> freeze grey + verdict emoji ON the victim",
                           "strongest unit first, best last; a beat drop at the second half (\"drop\": <t>); at most ONE subtitle at the end",
                           "the title does the talking ('Perfect Timing'); build prints cuts on beat N/M"]},
    "choice": {"what": "choice game: two cards, the pick flashes green (visual E: CR7JNR 44M / 39M) - SILENT", "voiced": False,
               "devices": ["choice", "vtext", "tint", "emoji", "split"],
               "recipe": ["6-8 rounds of ~7 s: choice cards over the chooser clip (pick_t: chosen card fills green 0.25 s, the other dims)",
                          "reaction shot 1-3 s + ONE quote styled as an obvious viewer thought ('FANS:'), never words put in a real person's mouth",
                          "a 'ROUND 2' / 'NEXT DAY' chapter mid-way; ending: split + a 2-word verdict + emoji, 2-3 s",
                          "no real person's likeness on drawn cards without rights; the stickman engine has a no-footage version"]},
}


def new(slug, fmt="fact", topic="", seconds=None, style=None):
    os.makedirs(P(slug, "clips"), exist_ok=True)
    if seconds:
        set_target(slug, float(seconds), "set by the member (new --seconds)", fmt=fmt)
    sj = jl(P(slug, "shorts.json"), {}) or {}
    style = style or sj.get("style")
    tline = target_line(slug, dict(sj, format=fmt, style=style))
    if not os.path.exists(P(slug, "script.txt")) and fmt not in SILENT and fmt != "textcomm":
        tpl = CURIO_TPL if style == "curio" else {"commentary": COMM_TPL, "topn": TOPN_TPL, "replay": REPLAY_TPL}.get(fmt, SCRIPT_TPL)
        open(P(slug, "script.txt"), "w", encoding="utf-8").write(tpl.format(topic=topic or slug, target=tline[0].upper() + tline[1:]) + "\n")
    if not sj.get("shots"):                                   # a skeleton (keeps a target_s that find / reverse / length wrote)
        sk = {"format": fmt, "topic": topic, **{k: v for k, v in DEFAULTS[fmt].items() if k in ("caption", "layout", "music")},
              "title": "", "watermark": None, "drop": None, "emph": [], "shots": [], "devices": []}
        if fmt == "textcomm":
            sk["subs"] = {"speakers": {}, "who": [], "default": None}
        if fmt in SILENT:
            sk.pop("emph"); sk["payoff"] = None
        if fmt in RECIPES:
            sk["_recipe"] = [RECIPES[fmt]["what"]] + RECIPES[fmt]["recipe"]
        if style:
            sk["style"] = style
            sk.update({k: v for k, v in STYLES.get(style, {}).items() if k in ("caption", "layout", "music")})
        if style == "curio":
            sk["_recipe"] = ["curio: 6-20 clips (`source --broll`), ONE shot per clause (1.2-2.5 s), cut ON the word that names the next thing",
                             "shot 1 = the thing in its most striking MOVING moment; the payoff shot held longest (3-5 s), the last word on it",
                             "9:16 clips fill, landscape -> a ~1:1 box (\"x\" / \"y\" = where the action is; \"aspect\": 1.4 for wide action), "
                             "4:5 posts whole on the darker blur - all automatic",
                             "devices 0-4: scribble (hand-drawn ellipse) / harrow (hand arrow) on the hook detail, hlabel / drawline / band on maps, "
                             "sticker in the blurred margin; never two within 6 s",
                             "music: the member's own licensed bed at a constant level (\"music\": \"library/music/<bed>.mp3\"), no SFX, clips muted",
                             "credit every clip in the description (sources.json); the transformation is OUR narration"]
        for k, v in sj.items():
            if k not in ("shots", "devices", "format") and (v or k not in sk):
                sk[k] = v
        json.dump(sk, open(P(slug, "shorts.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"[shorts] {slug}: {fmt}{' / style ' + style if style else ''} - {tline}")
    if style == "curio":
        print("[shorts] curio = a curiosity explainer over many borrowed clips (the Zver-style format: say that name in descriptions only, "
              "never in the video). The clips are other people's: credit every one, our own researched words, the narration is the "
              "transformation; prefer CC / public-domain / licensed / the member's own clips. `source <slug> --broll c1=<url> c2=<url> ...`")
    if fmt in RECIPES:
        r = RECIPES[fmt]
        eng = {"freeze", "blurbox"}                               # built into the engine (shorts.py), not shortstyles devices
        have = [d for d in r["devices"] if d in SS.DEVICES or d in eng]
        fb = [d for d in r["devices"] if d not in SS.DEVICES and d not in eng and d in FALLBACK_DEVICES]
        miss = [d for d in r["devices"] if d not in SS.DEVICES and d not in eng and d not in FALLBACK_DEVICES]
        print(f"[shorts] recipe: {r['what']}\n" + "".join(f"   - {x}\n" for x in r["recipe"]).rstrip())
        print(f"[shorts] devices: {', '.join(have) or '-'}" + (f"; fallback look until shortstyles ships them: {', '.join(fb)}" if fb else "")
              + (f"; NOT BUILT YET (skipped by build): {', '.join(miss)}" if miss else ""))
    if fmt == "montage":
        print("[shorts] " + MONTAGE_RISK)
    if fmt in FOOTBALL:
        print(FOOTAGE_RIGHTS)
    if fmt in ("commentary", "textcomm"):
        print(f"projects/{slug}/ ready: `source {slug} <url> ...` (the viral clip(s)), `describe {slug}`, write "
              + ("script.txt, `voice`, " if fmt == "commentary" else "") + f"shorts.json, `make {slug}`")
    elif fmt in SILENT:
        print(f"projects/{slug}/ ready: footage (clips/ = the member's own / licensed, `rushes download`, CC), shorts.json shots by \"dur\" + "
              f"devices by \"t\" + \"payoff\": <t>, `make {slug}` (no voice: the story is on-screen text, the title carries the hook)")
    else:
        print(f"projects/{slug}/ ready: write script.txt, then `voice {slug}`, download footage (studio.rushes), write shorts.json, `make {slug}`")


def _ydl_cookies(yt=True):
    """this thread's temp copy of cookies.txt for yt-dlp (it rewrites its cookie file: never hand it the original) - None without
    one. A long session keeps ONE copy until it ends (studio.cookiecopy.mine: one per thread, refreshed from cookies.txt on every
    call, dropped when the thread ends and at exit) - no more one name every tool shared and nobody removed (security report 1,
    M-04). Also the Niche Finder's, the comment miner's, the sound fetch's and Shorts reverse's copy. None too for a YouTube call
    (yt: it goes through netproxy.apply without force_direct) on a download lane with its own login - apply hands yt-dlp THAT
    login, a copy of cookies.txt would wait unused in the temp folder until the thread ends: ask in the SAME lane as the apply()
    that follows (inside its netproxy.light / nichefinder._route block). yt=False: a link apply sends direct (TikTok, X ...)."""
    from studio import cookiecopy, netproxy
    if yt and netproxy.lane_cookies():
        return None
    return cookiecopy.mine(os.path.join(ROOT, "cookies.txt"), "shorts")


_YT_LOCK = os.path.join(ROOT, "research", ".yt.lock")         # the same lock as research/ytlock.py: one YouTube session at a time
_yt_depth = [0]


from studio.ytlock import YtLock as yt_lock                 # noqa: E402  one YouTube session at a time, first come first served
from studio import netproxy                                 # noqa: E402  the member's download proxy (optional, .env RONA_PROXY)
                                                             # (research/.yt.lock + the ticket queue research/.yt.queue)


def _is_yt(url):
    return bool(re.search(r"(youtube\.com|youtu\.be|^ytsearch)", url or ""))


RETRY_GAP_S = 8              # s before _ydl_get's one retry: a new page read + player calls (studio/linkdl.py's RETRY_GAP_S - never
#                              two YouTube page reads back to back)


def _ydl_get(o, url, half, tag, download=True):
    """yt-dlp's extract_info(url) with the options o, for `source` and `reverse` (studio/shorts_reverse.py _ydl) - called INSIDE their
    YouTube lock (+ lane). (bug mwtw83fo) A YouTube link whose player clients (o's extractor_args: mweb / tv_simply / web_embedded /
    web_safari) ALL answered "Requested format is not available" - some PCs, for a public Short - is tried ONCE more with yt-dlp's
    default players (studio/linkdl.py's first try; fetch's lookup, the options studio.ytdeps tests every new yt-dlp with): o without
    extractor_args, every other option the same (the format, the length / sections, the login and proxy netproxy.apply put in,
    download or info only), in the same session, RETRY_GAP_S later, the failed try's files (the glob `half`) removed first. Any other
    error, another site (TikTok, Instagram, X) and the retry's own error: raised as before (never a third try)."""
    import time, yt_dlp
    try:
        with yt_dlp.YoutubeDL(o) as y:
            return y.extract_info(url, download=download)
    except Exception as e:
        if not (o.get("extractor_args") and _is_yt(url) and "requested format is not available" in str(e).lower()):
            raise
    print(f"{tag} no format from YouTube's player clients ('Requested format is not available') - once more with yt-dlp's "
          "default players")
    for f in glob.glob(half):                               # no half file of the failed try left for the retry
        try:
            os.remove(f)
        except OSError:
            pass
    time.sleep(RETRY_GAP_S)
    with yt_dlp.YoutubeDL({k: v for k, v in o.items() if k != "extractor_args"}) as y:
        return y.extract_info(url, download=download)


def search(q, n=12):
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import yt_dlp
    with yt_lock(), yt_dlp.YoutubeDL(netproxy.apply({"quiet": True, "no_warnings": True, "extract_flat": True, "cookiefile": _ydl_cookies()})) as y:
        r = y.extract_info(f"ytsearch{n}:{q}", download=False)
    for e in r.get("entries") or []:
        print(e["id"], f"{int(e.get('duration') or 0):5d}s", (e.get("channel") or "")[:22].ljust(22), "|", (e.get("title") or "")[:80])


# ================================================================ commentary sourcing: find / source / describe
PLATFORMS = {"Youtube": "YouTube", "YoutubeTab": "YouTube", "TikTok": "TikTok", "Instagram": "Instagram", "Twitter": "X", "Reddit": "Reddit",
             "Facebook": "Facebook", "Snapchat": "Snapchat"}
VIRAL_VIEWS, FRESH_DAYS, SMALL_SUBS, OUTLIER_X = 1_000_000, 14, 300_000, 5     # notes_A L03, notes_C L09 / L11, PLAYBOOK section 2


WINDOW_DAYS = {"hour": 1, "today": 1, "week": 7, "month": 31, "year": 366, "any": None}
STOPW = {"the", "a", "an", "of", "and", "or", "in", "on", "at", "to", "for", "with", "my", "your", "his", "her", "is", "are", "vs", "best",
         "moment", "moments", "video", "videos", "short", "shorts", "viral", "clip", "clips", "funny"}


def _fmt_n(v):
    if v is None:
        return "?"
    return f"{v / 1e6:.1f}M" if v >= 1e6 else (f"{v / 1e3:.0f}k" if v >= 1e3 else str(int(v)))


class _Quiet:
    def debug(self, m): pass
    def warning(self, m): pass
    def error(self, m): pass


def find_tags(query):
    """hashtags to read for a query: "basketball fail" -> basketballfail, basketballfails, basketball, fail"""
    ws = [w for w in re.findall(r"[a-z0-9]+", query.lower().replace("#shorts", "")) if w]
    content = [w for w in ws if w not in STOPW]
    core = [w for w in content if w not in HYPE] or content      # "incredible goalkeeper save": nobody tags #incrediblegoalkeepersave
    joined = ["".join(content)] if len(content) > 1 else []
    plural = [joined[0] + "s"] if joined and not joined[0].endswith("s") else []
    pair = ["".join(core[-2:])] if len(core) >= 2 and core != ws else []
    pair += [pair[0] + "s"] if pair and not pair[0].endswith("s") else []
    tags = []
    for t in joined + plural + pair + core:
        if t and t not in tags and len(t) >= 3:
            tags.append(t)
    return tags[:7]


HYPE = {"incredible", "crazy", "insane", "amazing", "epic", "unbelievable", "craziest", "wild", "most", "ever", "best", "greatest", "biggest",
        "top", "new", "latest", "satisfying", "shocking", "rare"}
RAW_BAD_CH = r"fact|stor(y|ies)|news|explain|wisdom|\bai\b|clips? ?hub|edits?\b"   # channel names that re-narrate other people's clips
RAW_BAD = r"#ai\b|\bai generated|\bai video|compilation|ranking|\branks?\b|top \d+|\bpt ?\d|\bpart \d|reaction|reacts|explained|story of|podcast|interview|#edit\b|edit\b.*#|tutorial|how to"


def _cand_score(e, window_days, words):
    """ranking for the automatic pick: viral proof, fresh, outlier, raw-clip length, the query words in the title"""
    v = e.get("view_count") or 0; age = e.get("age"); subs = e.get("subs")
    sc = math.log10(v + 10)
    if window_days and age is not None:
        sc += 1.2 if age <= window_days else -0.8 * min(3, age / max(window_days, 1) / 6)
    if age is not None and age <= FRESH_DAYS:
        sc += 0.6
    if subs and v >= OUTLIER_X * subs:
        sc += 0.5
    d = e.get("duration") or 0
    sc += 0.4 if 12 <= d <= 75 else (-0.6 if d and d < 8 else 0)
    t = (e.get("title") or "").lower()
    sc += 0.35 * sum(1 for w in words if w in t)
    if re.search(RAW_BAD, t):
        sc -= 2.5                                             # already edited / narrated / a talking head: not a raw clip (PLAYBOOK 3b)
    return round(sc, 2)


def find(query, n=40, window="month", min_views=VIRAL_VIEWS, deep=12, tags=None, out=None, quiet=False, slug=None, fmt=None):
    """slug = also write the rows (projects/<slug>/find.json) and the niche's measured length (shorts.json target_s) there"""
    if slug and not out:
        os.makedirs(P(slug), exist_ok=True); out = P(slug, "find.json")
    with yt_lock():                                            # one YouTube session on this PC at a time (research/.yt.lock)
        rows = _find(query, n, window, min_views, deep, tags, out, quiet)
    fmt = fmt or (jl(P(slug, "shorts.json"), {}) or {}).get("format", "fact") if slug else (fmt or "fact")
    L = niche_length(rows, fmt, query)
    if L:
        src = (f"the median length of {L['n']} outlier shorts seen by find '{query}' ({L['min']:.0f}-{L['max']:.0f} s"
               + (f"; {L['skipped']} loops under 12 s left out" if L["skipped"] else "") + ")")
        w = wps_of(fmt)
        print(f"[find] LENGTH: {src} -> target {L['seconds']} s" + ("" if fmt in SILENT else f" = about {round(L['seconds'] * w)} words at {w} w/s"))
        if slug:
            set_target(slug, L["seconds"], src, L["samples"], fmt); print(f"[find] -> projects/{slug}/shorts.json target_s {L['seconds']}")
        else:
            print("[find]   (--slug <project> writes it into the project; `new` / `voice` then use it)")
    else:
        print("[find] LENGTH: no outlier with a known length in these rows - the format fallback applies (or `length <slug> --ref ...`)")
    return rows


def _find(query, n=40, window="month", min_views=VIRAL_VIEWS, deep=12, tags=None, out=None, quiet=False):
    """viral YouTube Shorts candidates for a commentary short. YouTube's search page no longer hands Shorts to yt-dlp (sort-by-views
    + date filters come back empty / off-topic since 2025), so the pool comes from the hashtag Shorts feeds
    (youtube.com/hashtag/<tag>/shorts: the most viewed recent Shorts of that tag) + one plain search; the top `deep` then get
    their date, channel size, title and length (one request each). Sorted by a pick score; out = a JSON file with the rows."""
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import time, datetime, yt_dlp
    ck = _ydl_cookies(); seen = {}
    tags = tags or find_tags(query)
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOPW]
    multi = [t for t in tags if t not in words] if len(words) > 1 else tags     # "sportsfails" first; single words only if that is thin
    wide = [t for t in tags if t not in multi]
    srcs = [(f"#{t}", f"https://www.youtube.com/hashtag/{t}/shorts") for t in multi] + [("search", f"ytsearch{min(n, 30)}:{query} #shorts")]
    srcs += [(f"#{t} (wide)", f"https://www.youtube.com/hashtag/{t}/shorts") for t in wide]
    for k, (lab, url) in enumerate(srcs):
        if lab.endswith("(wide)") and len(seen) >= 25 and max((e.get("view_count") or 0) for e in seen.values()) >= VIRAL_VIEWS:
            continue                                            # enough viral rows already; else the single-word feeds (#goalkeeper) too
        try:
            with yt_dlp.YoutubeDL(netproxy.apply({"quiet": True, "no_warnings": True, "extract_flat": True, "playlistend": n, "cookiefile": ck,
                                   "logger": _Quiet()})) as y:
                r = y.extract_info(url, download=False)
            got = 0
            for e in r.get("entries") or []:
                if e.get("id") and ("/shorts/" in (e.get("url") or "") or (e.get("duration") or 999) <= 75):   # Shorts only
                    if e["id"] not in seen:
                        e["via"] = lab; seen[e["id"]] = e; got += 1
            if not quiet:
                print(f"[find] {lab}: {got} shorts")
        except Exception as ex:
            print(f"[find] {lab}: failed ({str(ex)[:90]})")
        time.sleep(3)                                           # YouTube rate limits: keep requests apart
    rows = sorted(seen.values(), key=lambda e: -(e.get("view_count") or 0))
    today = datetime.date.today(); wd = WINDOW_DAYS.get(window)
    if not quiet and deep:
        print(f"[find] reading date / channel / title of the top {min(deep, len(rows))} (~{min(deep, len(rows)) * 5} s)")
    for e in rows[:deep]:
        try:                                                    # process=False: metadata only (no format / JS solving: 4 s instead of 20 s)
            with yt_dlp.YoutubeDL(netproxy.apply({"quiet": True, "no_warnings": True, "skip_download": True, "cookiefile": ck, "logger": _Quiet(),
                                   "ignore_no_formats_error": True})) as y:
                full = y.extract_info("https://www.youtube.com/shorts/" + e["id"], download=False, process=False)
            for k_ in ("upload_date", "channel", "title", "duration"):
                if full.get(k_):
                    e[k_] = full[k_]
            e["subs"] = full.get("channel_follower_count"); e["view_count"] = full.get("view_count") or e.get("view_count")
            e["handle"] = full.get("uploader_id"); e["likes"] = full.get("like_count")
        except Exception as ex:
            e["err"] = str(ex)[:60]
        time.sleep(1.0)
    for e in rows:
        ud = e.get("upload_date")
        e["age"] = (today - datetime.date(int(ud[:4]), int(ud[4:6]), int(ud[6:]))).days if ud else None
        e["score"] = _cand_score(e, wd, words) if ud else None
        e["url"] = "https://youtube.com/shorts/" + e["id"]
    rows.sort(key=lambda e: (e["score"] is None, -(e["score"] or 0), -(e.get("view_count") or 0)))
    if out:
        keep = ("id", "url", "title", "channel", "handle", "view_count", "subs", "likes", "upload_date", "age", "duration", "score", "via")
        json.dump({"query": query, "window": window, "tags": tags, "rows": [{k: e.get(k) for k in keep} for e in rows]},
                  open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if quiet:
        return rows
    print(f"[find] '{query}' (tags {', '.join('#' + t for t in tags)}) window={window}: {len(rows)} shorts "
          f"(VIRAL >= {_fmt_n(min_views)} views, FRESH <= {FRESH_DAYS} d, SMALL <= {_fmt_n(SMALL_SUBS)} subs, OUTLIER >= {OUTLIER_X}x subs, "
          f"OLD = outside the window, LIKES-LOW = likes < 1 % of views on a viral hit: the idea is proven, the execution weak -> remake it better)")
    print(f"{'score':>5} {'views':>7} {'age':>5} {'subs':>6} {'x subs':>6} {'len':>4}  {'flags':<36} url | channel | title")
    shown = 0
    for e in rows:
        v = e.get("view_count") or 0; age = e.get("age"); subs = e.get("subs")
        if e["score"] is None and (shown >= 25 or v < min_views * 0.3):
            continue
        lk = e.get("likes")
        flags = [f for f, ok in (("VIRAL", v >= min_views), ("FRESH", age is not None and age <= FRESH_DAYS),
                                 ("SMALL", subs is not None and subs <= SMALL_SUBS), ("OUTLIER", bool(subs) and v >= OUTLIER_X * subs),
                                 ("OLD", bool(wd) and age is not None and age > wd),
                                 ("LIKES-LOW", v >= min_views and lk is not None and lk < 0.01 * v)) if ok]
        sc = e["score"] if e["score"] is not None else ""
        agetxt = f"{age}d" if age is not None else "?"
        xs = f"{v / subs:.1f}x" if subs else "?"
        print(f"{sc:>5} {_fmt_n(v):>7} {agetxt:>5} {_fmt_n(subs):>6} {xs:>6} {int(e.get('duration') or 0):>3}s  {' '.join(flags):<36} "
              f"{e['url']} | {(e.get('channel') or '?')[:18]} | {(e.get('title') or '')[:58]}")
        shown += 1
    print("[find] pick: viral proof + a built-in beginning / middle / climax + ONE clear emotion, raw (not already narrated by someone else);\n"
          "       find the ORIGINAL upload (credit in the description / comments, or search the creator) and `source` that link.\n"
          "       Other tags: --tags a,b,c. TikTok / Instagram have no search here: browse explore by category (L10).")
    return rows


# ================================================================ the target length: measured on the niche's outliers (Rona 2026-10-21)
def niche_length(rows, fmt="fact", query=""):
    """the target length from `find` rows = the median length of the OUTLIER shorts seen (VIRAL >= 1M views or OUTLIER >= 5x subs).
    Voiced formats skip loops under 12 s (4-11 s silent visual loops are another format); when 3+ outliers name the query words,
    only those count. -> {"seconds", "n", "min", "max", "skipped", "samples": [[s, views, title], ...]} or None"""
    import statistics
    voiced = fmt not in SILENT and fmt != "textcomm"
    out = [e for e in rows if e.get("duration") and 0 < e["duration"] <= 180
           and ((e.get("view_count") or 0) >= VIRAL_VIEWS or (e.get("subs") and (e.get("view_count") or 0) >= OUTLIER_X * e["subs"]))]
    skipped = [e for e in out if voiced and e["duration"] < 12]
    use = [e for e in out if e not in skipped]
    qw = [w[:5] for w in re.findall(r"[a-z0-9]+", (query or "").lower()) if len(w) > 3 and w not in STOPW and w not in HYPE]
    on = [e for e in use if any(w in (e.get("title") or "").lower() for w in qw)]
    if len(on) >= 3:
        use = on
    if not use:
        return None
    secs = sorted(float(e["duration"]) for e in use)
    use.sort(key=lambda e: -(e.get("view_count") or 0))
    return {"seconds": int(round(statistics.median(secs))), "n": len(use), "min": secs[0], "max": secs[-1], "skipped": len(skipped),
            "samples": [[e["duration"], e.get("view_count"), (e.get("title") or "")[:60]] for e in use[:10]]}


def set_target(slug, seconds, source, samples=None, fmt=None):
    """write the measured target into projects/<slug>/shorts.json ("target_s", "target_from", "target_samples"); `new` keeps them"""
    os.makedirs(P(slug), exist_ok=True)
    sj = jl(P(slug, "shorts.json"), {}) or {}
    sj.update({"target_s": int(round(seconds)), "target_from": source})
    if samples:
        sj["target_samples"] = samples[:10]
    if fmt and not sj.get("format"):
        sj["format"] = fmt
    json.dump(sj, open(P(slug, "shorts.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def _req_slug(slug):
    """the Shorts Studio request a sub-project belongs to (<request>_N -> <request>), or None"""
    for c in [slug] + ([re.sub(r"_\d+$", "", slug)] if re.search(r"_\d+$", slug) else []):
        if (jl(P(c, "job.json"), {}) or {}).get("kind") == "shorts":
            return c
    return None


def target_of(slug, cfg=None):
    """(seconds, where it comes from, measured?) - the same order as studio.shortslint: the Script Reaper's target (script.txt
    "# target:" line / target.json) > shorts.json target_s (find / reverse / length) > the request's measured length.json
    (`app.shorts_req length`) > the member's own number on the page (job.json seconds, not "auto" / the page default)
    > the format fallback (PLAYBOOK 3 "Length": only when nothing was measured)"""
    cfg = cfg if cfg is not None else (jl(P(slug, "shorts.json"), {}) or {})
    fmt = cfg.get("format", "fact")
    sty = STYLES.get(cfg.get("style") or "", {})
    if cfg.get("target_s"):
        return float(cfg["target_s"]), cfg.get("target_from") or "measured", True
    try:
        from studio import shortslint as SL
        if os.path.isdir(P(slug)):
            info = SL.load(slug)
            if info.get("seconds"):
                return float(info["seconds"]), info.get("seconds_from") or "measured", True
    except (Exception, SystemExit):
        pass
    rq = _req_slug(slug)
    if rq:
        lj = jl(P(rq, "length.json"), {}) or {}
        if lj.get("seconds"):
            return float(lj["seconds"]), lj.get("source") or "the request's measured length", True
    fb = float(sty.get("target_fallback") or FALLBACK_S.get(fmt, 30))
    return fb, (f"the {cfg.get('style') or fmt} fallback - NOTHING MEASURED: `python -m studio.shorts length {slug} --auto` "
                f"(or --find / --ref: the niche's outlier lengths)"), False


def length_auto(slug, fmt=None):
    """seconds = "auto" (the Shorts Studio default): measure the niche's length for this project / request - the request's reference
    short or channel (ref_link / links) through studio.scripter.shorts_length, else a `find` on its topic (YouTube lock, ~2 min).
    -> (seconds, source) or None"""
    cfg = jl(P(slug, "shorts.json"), {}) or {}
    fmt = fmt or cfg.get("format") or "fact"
    ro = _req_opts(slug)
    links = ro.get("links") or []
    if isinstance(links, str):
        links = [u for u in re.split(r"[\s,]+", links) if u.startswith("http")]
    ref = ro.get("ref_link") or ro.get("link") or next((u for u in links if "/shorts/" in u or "youtu" in u), None)
    if not ref and os.path.isdir(P(slug, "ref")):
        ref = slug                                                # an uploaded / reversed competitor short in ref/
    if ref:
        try:
            from studio import scripter
            L = scripter.shorts_length({"ref": ref}, LINT_FMT.get(fmt, "fact"))
            if L.get("measured"):
                set_target(slug, L["seconds"], L["source"], [[x["s"], x.get("views"), x["what"][:60]] for x in
                                                             (L.get("single") or []) + (L.get("outliers") or [])], fmt)
                return float(L["seconds"]), L["source"]
            print(f"[length] the reference was not measured ({'; '.join(L.get('notes') or [])[:120]}) - trying the topic")
        except (Exception, SystemExit) as ex:
            print(f"[length] reference not measured ({str(ex)[:80]}) - trying the topic")
    q = ro.get("topic") or ro.get("idea") or cfg.get("topic")
    if not q:
        print("[length] no reference and no topic to measure: the format fallback applies"); return None
    find(str(q)[:80], slug=slug, fmt=fmt)
    sj = jl(P(slug, "shorts.json"), {}) or {}
    return (float(sj["target_s"]), sj.get("target_from")) if sj.get("target_s") else None


def target_line(slug, cfg=None):
    s, src, measured = target_of(slug, cfg)
    c_ = cfg or jl(P(slug, "shorts.json"), {}) or {}
    fmt = c_.get("format", "fact")
    if fmt in SILENT:
        return f"target {s:.0f} s ({src}) - silent format: on-screen text only, hold 1.1-2.5 s after the payoff"
    if c_.get("target_words") and c_.get("target_s") and abs(float(c_["target_s"]) - s) < 0.5:   # a saved short style (app.shorts_req
        return (f"target {s:.0f} s ({src}) = about {c_['target_words']} words at {c_.get('target_wps')} w/s"     # apply-style): ITS pace +
                + (f" ({c_['target_note']})" if c_.get("target_note") else ""))                                   # voice share, one figure
    w = wps_of(fmt, c_.get("style"))
    return f"target {s:.0f} s ({src}) = about {round(s * w)} words at {w} w/s" + ("" if measured else " [fallback]")


def length_cmd(slug, find_src=None, ref=None, niche=None, seconds=None, query=None, auto_=False):
    """`length <slug>`: measure (or set) the target length and write it into shorts.json"""
    cfg = jl(P(slug, "shorts.json"), {}) or {}
    fmt = cfg.get("format", "fact")
    if auto_:
        length_auto(slug, fmt)
    elif seconds:
        set_target(slug, float(seconds), "set by hand / the member", fmt=fmt)
    elif find_src:
        p = find_src if os.path.isfile(find_src) else P(find_src, "find.json")
        fj = jl(p, {}) or {}
        L = niche_length(fj.get("rows") or [], fmt, query or fj.get("query") or "")
        if not L:
            sys.exit(f"[length] no outlier short with a length in {p} (VIRAL >= 1M / OUTLIER >= 5x subs)")
        src = (f"the median length of {L['n']} outlier shorts seen by find '{fj.get('query')}' ({L['min']:.0f}-{L['max']:.0f} s"
               + (f"; {L['skipped']} loops under 12 s left out" if L["skipped"] else "") + ")")
        set_target(slug, L["seconds"], src, L["samples"], fmt)
        for s_, v, t in L["samples"]:
            print(f"   {s_:5.0f} s  {_fmt_n(v):>6} views  {t}")
    elif ref or niche:
        from studio import scripter
        L = scripter.shorts_length({"ref": ref, "niche": niche}, LINT_FMT.get(fmt, "fact"))
        if not L.get("measured"):
            sys.exit(f"[length] nothing measured ({'; '.join(L.get('notes') or []) or L['source']})")
        set_target(slug, L["seconds"], L["source"], [[x["s"], x.get("views"), x["what"][:60]] for x in (L.get("single") or []) + (L.get("outliers") or [])], fmt)
        for n in L.get("notes") or []:
            print("   note:", n)
    print(f"[length] {slug}: {target_line(slug)}")


# ================================================================ Creative Commons / public-domain footage (Wikimedia Commons: NASA, CC BY drone
# flights, stadium photos ...) - the clean route for the football / visual formats (research/football_shorts/LESSONS.md section 6)
_COMMONS_API = "https://commons.wikimedia.org/w/api.php"
_COMMONS_UA = {"User-Agent": "RONA-shorts/1.0 (https://github.com; shorts engine)"}


def commons_search(query, video=False, n=15):
    """Commons files for a query with licence / size / author -> prints the rows (titles to pass to `commons <slug> name="File:..."`)"""
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import requests
    r = requests.get(_COMMONS_API, params={"action": "query", "list": "search", "srsearch": f"{query} filetype:{'video' if video else 'bitmap'}",
                                           "srnamespace": 6, "srlimit": n, "format": "json"}, headers=_COMMONS_UA, timeout=30).json()
    titles = [x["title"] for x in r.get("query", {}).get("search", [])]
    if not titles:
        print(f"[commons] nothing for '{query}'"); return []
    info = requests.get(_COMMONS_API, params={"action": "query", "titles": "|".join(titles), "prop": "imageinfo", "iiprop": "size|extmetadata",
                                              "format": "json"}, headers=_COMMONS_UA, timeout=30).json()
    rows = []
    for pg in info["query"]["pages"].values():
        ii = (pg.get("imageinfo") or [{}])[0]; em = ii.get("extmetadata", {})
        lic = (em.get("LicenseShortName") or {}).get("value", "?"); art = re.sub(r"<[^>]+>", "", (em.get("Artist") or {}).get("value", ""))[:30]
        rows.append((pg["title"], ii.get("width"), ii.get("height"), ii.get("duration"), lic, art))
    for t, w_, h_, d_, lic, art in rows:
        print(f"  {w_}x{h_}" + (f" {d_:.0f}s" if d_ else "") + f" | {lic} | {art} | {t}")
    print("[commons] licences: Public domain / CC0 / CC BY / CC BY-SA are fine with the credit line (`commons` writes it to credits.json); "
          "check the picture is really the uploader's own work (no TV screenshots)")
    return rows


def commons(slug, specs):
    """specs = ["name=File:Title.webm", ...] -> projects/<slug>/pool/<name>.mp4 (h264, no audio) or .jpg + credits.json (title - author -
    licence - page) for the description; qc O reads it"""
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import requests
    want = {}
    for sp in specs:
        k, _, t = sp.partition("=")
        want[k.strip()] = t.strip() if t.strip().startswith("File:") else "File:" + t.strip()
    pool = P(slug, "pool"); os.makedirs(pool, exist_ok=True)
    cp = P(slug, "credits.json"); credits = jl(cp, {}) or {}
    r = requests.get(_COMMONS_API, params={"action": "query", "titles": "|".join(want.values()), "prop": "imageinfo",
                                           "iiprop": "url|size|mediatype|extmetadata", "iiurlwidth": 2400, "format": "json"},
                     headers=_COMMONS_UA, timeout=60).json()
    info = {}
    for pg in r["query"]["pages"].values():
        info[pg["title"]] = (pg.get("imageinfo") or [{}])[0]
    norm = (r["query"].get("normalized") or [])
    for nz in norm:
        if nz["to"] in info:
            info[nz["from"]] = info[nz["to"]]
    tmp = tempfile.mkdtemp(prefix="commons_")
    for name, title in want.items():
        ii = info.get(title)
        if not ii or not ii.get("url"):
            print(f"[commons] {name}: not found ({title})"); continue
        em = ii.get("extmetadata", {})
        lic = (em.get("LicenseShortName") or {}).get("value", "?")
        art = re.sub(r"<[^>]+>", "", (em.get("Artist") or {}).get("value", "")).strip()[:80] or "Wikimedia Commons"
        img = (ii.get("mediatype") or "").upper() in ("BITMAP", "DRAWING")
        url = (ii.get("thumburl") if img and (ii.get("width") or 0) > 2400 else None) or ii["url"]
        out = os.path.join(pool, name + (".jpg" if img else ".mp4"))
        if not os.path.exists(out):
            raw = os.path.join(tmp, name + (os.path.splitext(url.split("?")[0])[1] or ".bin"))
            with requests.get(url, headers=_COMMONS_UA, stream=True, timeout=120) as g:
                g.raise_for_status()
                with open(raw, "wb") as f:
                    for ch in g.iter_content(1 << 20):
                        f.write(ch)
            if img:
                run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-q:v", "2", out])
            else:
                run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-an", "-vf", "scale='if(gt(iw,ih),-2,1080)':'if(gt(iw,ih),1080,-2)',fps=30",
                     "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])
            os.remove(raw)
        credits[f"pool/{os.path.basename(out)}"] = f"{title[5:]} - {art} - {lic} - https://commons.wikimedia.org/wiki/{title.replace(' ', '_')}"
        print(f"[commons] {name} -> pool/{os.path.basename(out)} | {lic} | {art[:40]}")
    shutil.rmtree(tmp, ignore_errors=True)
    json.dump(credits, open(cp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"[commons] credit lines -> projects/{slug}/credits.json (put them in the description)")


def _norm_clip(path, out):
    """-> h264 yuv420p mp4 with AAC audio, short side <= 1080 (TikTok / IG often come as HEVC or VP9)"""
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,pix_fmt,width,height", "-of", "json", path],
                                   capture_output=True, text=True).stdout or "{}")
    v = [s for s in pr.get("streams", []) if s.get("codec_type") == "video"]
    a = [s for s in pr.get("streams", []) if s.get("codec_type") == "audio"]
    if not v:
        sys.exit(f"[source] no video stream in {path}")
    v = v[0]; small = min(v["width"], v["height"]) <= 1080
    if v["codec_name"] == "h264" and v.get("pix_fmt") == "yuv420p" and small and (not a or a[0]["codec_name"] == "aac") and path.endswith(".mp4"):
        if path != out:
            os.replace(path, out)
        return out
    sc = [] if small else ["-vf", "scale='if(gt(iw,ih),-2,1080)':'if(gt(iw,ih),1080,-2)'"]
    tmp = out + ".tmp.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", path, *sc, "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp])
    if path != out and os.path.exists(path):
        os.remove(path)
    os.replace(tmp, out)
    return out


def clip_sheet(path, out_base, fps=2, per=60):
    """2 fps contact sheets with timestamps (60 frames = 30 s per page) -> [jpgs]"""
    from PIL import Image, ImageDraw
    td = tempfile.mkdtemp(prefix="srcsheet_")
    run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={fps},scale=200:-2", "-q:v", "4", os.path.join(td, "f%05d.jpg")])
    fs = sorted(os.listdir(td)); outs = []
    if not fs:
        return outs
    w, h = Image.open(os.path.join(td, fs[0])).size; cols = 10
    for p in range(0, len(fs), per):
        page_ = fs[p:p + per]; rows = math.ceil(len(page_) / cols)
        S = Image.new("RGB", (cols * w, rows * (h + 18)), "#111"); d = ImageDraw.Draw(S)
        for i, f in enumerate(page_):
            x, y = (i % cols) * w, (i // cols) * (h + 18)
            S.paste(Image.open(os.path.join(td, f)), (x, y + 18)); d.text((x + 3, y + 3), f"{(p + i) / fps:.1f}s", fill="yellow")
        o = f"{out_base}_sheet_{p // per + 1}.jpg"; S.save(o, quality=80); outs.append(o)
    shutil.rmtree(td, ignore_errors=True)
    return outs


def clip_analysis(path, step=0.5):
    """per-step motion (mean frame difference), loudness (dB RMS) and the source cuts of a clip"""
    import numpy as np
    dur = _dur(path); n = int(dur / step) + 1
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={1 / step * 2:.3f},scale=64:36,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 36 * 64).astype(float) if raw else np.zeros((1, 36 * 64))
    diff = np.abs(np.diff(fr, axis=0)).mean(axis=1) if len(fr) > 1 else np.zeros(1)
    motion = [round(float(diff[2 * i:2 * i + 2].mean()) if 2 * i < len(diff) else 0.0, 2) for i in range(n)]
    loud = [-60.0] * n
    if _has_audio(path):
        a = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout,
                          "<i2").astype(float) / 32768
        L = int(8000 * step)
        loud = [round(float(20 * np.log10(np.sqrt((a[i * L:(i + 1) * L] ** 2).mean()) + 1e-6)), 1) if i * L < len(a) else -60.0 for i in range(n)]
    try:
        from studio.clean_cuts import scores, bad_times
        cuts = [round(t, 2) for t in bad_times(scores(path))]
    except Exception:
        cuts = []
    return {"step": step, "duration": round(dur, 2), "motion": motion, "loud": loud, "cuts": cuts}


ALIGN_LANGS = {"en", "fr", "de", "es", "it", "ja", "zh", "nl", "uk", "pt", "ar", "cs", "ru", "pl", "hu", "fi", "fa", "el", "tr", "da",
               "he", "vi", "ko", "ur", "te", "hi", "ca", "ml", "no", "nn", "sk", "sl", "hr", "ro", "eu", "gl", "ka", "lv", "tl"}


_WX, _WX_ALIGN = {}, {}


def title_lang(title):
    """'en' when a title is (almost) all Latin letters - the hint that a short clip's voice is English: Whisper's language detection
    on < 30 s with music called an English voice-over Tamil (member sim 2026-10-21: 36 transliterated "words" instead of ~70)"""
    letters = [c for c in (title or "") if c.isalpha()]
    return "en" if len(letters) >= 8 and sum(c.isascii() for c in letters) / len(letters) >= 0.9 else None


def _looped(ws):
    """a hallucination loop: one token is a quarter of a 20+ word transcript"""
    from collections import Counter
    t = [w["w"].strip(".,!?").lower() for w in ws]
    return len(t) >= 20 and Counter(t).most_common(1)[0][1] / len(t) >= 0.25


def _whisper_words(paths, model_name="small", hints=None):
    """WhisperX words for several clips with one model load -> {path: [words]}. A language without an alignment model (or a music-only
    clip that Whisper calls Bengali / Welsh ...) gets segment-level times spread over its words ("aligned": false) instead of failing.
    hints {path: "en"}: when Whisper detects another language, the clip is transcribed again in the hinted one and that wins if it
    finds 20 % more words or the detected transcript loops (title_lang gives the hint)."""
    out = {}
    hints = hints or {}
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    from studio.torchguard import before_torch; before_torch("the transcription")
    import whisperx
    from studio import transcribe as _T
    device, _ct = _T._device()                                   # (the GPU only when it really runs; the type the card supports)
    if (model_name, device) not in _WX:                          # one load per process (auto: several clips / projects)
        try:
            _WX[(model_name, device)] = whisperx.load_model(model_name, device=device, compute_type=_ct)
        except Exception as e:
            if device != "cuda" or not _T._gpu_err(e):
                raise
            _T.gpu_failed(e)
            device, _ct = "cpu", "int8"
            _WX[(model_name, device)] = _WX.get((model_name, device)) or whisperx.load_model(model_name, device=device, compute_type=_ct)
    model = _WX[(model_name, device)]
    for p in paths:
        wav = os.path.splitext(p)[0] + ".16k.wav"
        run(["ffmpeg", "-v", "error", "-y", "-i", p, "-vn", "-ac", "1", "-ar", "16000", wav])
        try:
            a = whisperx.load_audio(wav); res = model.transcribe(a, batch_size=8)
            hl = hints.get(p)
            if hl and res.get("language") != hl:
                alt = model.transcribe(a, batch_size=8, language=hl)
                nw = lambda r: sum(len(sg.get("text", "").split()) for sg in r.get("segments", []))
                toks = [{"w": t} for sg in res.get("segments", []) for t in sg.get("text", "").split()]
                if nw(alt) and (nw(alt) >= 1.2 * nw(res) or _looped(toks)):
                    print(f"[source] {os.path.basename(p)}: Whisper heard '{res.get('language')}' but the title is {hl} - "
                          f"{hl} transcript kept ({nw(alt)} vs {nw(res)} words)")
                    res = alt; res["language"] = hl
            ws = []; aligned = True
            if res.get("segments"):
                try:
                    if res.get("language") not in ALIGN_LANGS:
                        raise ValueError(f"no alignment model for {res.get('language')}")
                    if res["language"] not in _WX_ALIGN:              # (a cut download: deleted + downloaded again once)
                        from studio.transcribe import load_align
                        _WX_ALIGN[res["language"]] = load_align(res["language"], device)
                    am, meta = _WX_ALIGN[res["language"]]
                    al = whisperx.align(res["segments"], am, meta, a, device, return_char_alignments=False)
                    ws = [{"w": w["word"].strip(), "s": float(round(w["start"], 2)), "e": float(round(w["end"], 2))}   # float(): WhisperX gives numpy floats
                          for seg in al["segments"] for w in seg.get("words", []) if "start" in w and "end" in w]
                except Exception as ex:                          # segment times spread over the words
                    aligned = False
                    print(f"[source] {os.path.basename(p)}: {res.get('language')} - word alignment skipped ({str(ex)[:60]}); "
                          "segment times used (music-only clips are often mis-detected: check the sheet)")
                    for seg in res["segments"]:
                        toks = seg.get("text", "").split(); st, en = float(seg["start"]), float(seg["end"])
                        step = (en - st) / max(len(toks), 1)
                        ws += [{"w": t, "s": round(st + i * step, 2), "e": round(st + (i + 1) * step, 2)} for i, t in enumerate(toks)]
            out[p] = {"language": res.get("language"), "words": ws, "aligned": aligned}
        except Exception as ex:
            print(f"[source] transcript failed for {os.path.basename(p)}: {str(ex)[:100]}"); out[p] = {"language": None, "words": []}
        finally:
            if os.path.exists(wav):
                os.remove(wav)
    return out


def _vid_id(u):
    """the same clip whatever the link form (youtu.be / shorts / watch?v=)"""
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", u or "")
    return m.group(1) if m else (u or "").rstrip("/")


def source(slug, specs, transcribe=True, post=True, broll=False):
    """viral clips (any yt-dlp site) -> projects/<slug>/src/<name>.mp4 WITH sound + sources.json (credit) + 2 fps sheets + transcript.
    post=False: download only (returns the names) - `auto` downloads every short's clip first, then runs source_post on all at once."""
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import yt_dlp, time
    d = P(slug, "src"); os.makedirs(d, exist_ok=True)
    reg = jl(P(slug, "sources.json"), {}) or {}
    done = []
    progress.set(slug, "footage", 5, "downloading clips")
    for spec in specs:
        head, _, rest = spec.partition("=")
        if rest and re.fullmatch(r"[\w-]+", head):
            name, url = head, rest
        else:
            nc = len([k for k in reg if re.fullmatch(r"c[0-9]+", k)])
            name, url = f"c{nc + 1}", spec
            while os.path.exists(os.path.join(d, name + ".mp4")) or name in reg:
                name = f"c{int(name[1:]) + 1}"
        if name in reg and _vid_id(reg[name].get("url")) != _vid_id(url):        # c1=<another link>: REPLACE the rejected clip
            print(f"[source] {name}: replacing {reg[name].get('url')} with {url}")
            for f in glob.glob(os.path.join(d, name + ".*")) + glob.glob(os.path.join(d, name + "_*")):
                try:
                    os.remove(f)
                except OSError:
                    pass
            reg.pop(name, None); json.dump(reg, open(P(slug, "sources.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        if os.path.exists(os.path.join(d, name + ".mp4")) and name in reg:
            print(f"[source] {name} already downloaded"); done.append(name); continue
        yt = _is_yt(url)
        ck = _ydl_cookies(yt)                                     # this thread's copy of cookies.txt - none for a YouTube link on a
        #                                                           download lane with its own login (apply below hands yt-dlp that one)
        o = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "cookiefile": ck, "socket_timeout": 60, "retries": 10,
             "fragment_retries": 20, "outtmpl": os.path.join(d, name + ".%(ext)s"), "merge_output_format": "mp4",
             "format": "bv*+ba/b", "format_sort": ["res:1080", "vcodec:h264", "acodec:aac", "ext:mp4"],
             "js_runtimes": {"node": {}}, "remote_components": ["ejs:github"],
             "extractor_args": {"youtube": {"player_client": ["mweb", "tv_simply", "web_embedded", "web_safari"]}}}
        netproxy.apply(o, force_direct=not yt)                    # the member's download proxy: YouTube links only
        try:
            with (yt_lock() if _is_yt(url) else _nolock()):         # one YouTube session: _ydl_get's one retry (bug mwtw83fo) in it
                i = _ydl_get(o, url, os.path.join(d, name + ".*"), f"[source] {name}:")
        except Exception as ex:
            print(f"[source] {name} FAILED: {str(ex)[:160]}")
            for f in glob.glob(os.path.join(d, name + ".*")):    # no half file left for the next try under this name
                try:
                    os.remove(f)
                except OSError:
                    pass
            if any(s in url for s in ("instagram.", "x.com", "twitter.")):
                print("         Instagram / X often need a login: export cookies.txt from a browser logged in to that site (merge into cookies.txt)")
            continue
        got = [f for f in glob.glob(os.path.join(d, name + ".*")) if f.lower().endswith((".mp4", ".webm", ".mkv", ".mov"))]
        if not got:
            print(f"[source] {name}: download produced no video file"); continue
        mp4 = _norm_clip(got[0], os.path.join(d, name + ".mp4"))
        plat = PLATFORMS.get(i.get("extractor_key") or "", i.get("extractor_key") or "web")
        creator = i.get("uploader") or i.get("channel") or i.get("creator") or "unknown"
        handle = i.get("uploader_id") or ""
        if handle and not handle.startswith("@") and plat in ("TikTok", "Instagram", "X"):
            handle = "@" + handle
        page_url = i.get("webpage_url") or url
        sw, sh = _wh(mp4)
        reg[name] = {"file": f"src/{name}.mp4", "url": page_url, "platform": plat, "creator": creator, "handle": handle,
                     "creator_url": i.get("uploader_url") or i.get("channel_url"), "title": i.get("title") or "", "views": i.get("view_count"),
                     "likes": i.get("like_count"), "upload_date": i.get("upload_date"), "duration": round(_dur(mp4), 2), "size": [sw, sh],
                     "audio": _has_audio(mp4),
                     "credit": f"Original clip: {creator}{(' (' + handle + ')') if handle and handle != creator else ''} on {plat} - {page_url}"}
        json.dump(reg, open(P(slug, "sources.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        v = i.get("view_count")
        print(f"[source] {name}: {reg[name]['duration']:.1f}s {sw}x{sh} {plat} {creator} - {_fmt_n(v)} views - {(i.get('title') or '')[:60]}")
        if v is not None and v < VIRAL_VIEWS:
            print(f"         note: {_fmt_n(v)} views - the lessons pick clips with viral proof (>= 1M views on the source platform)")
        if not reg[name]["audio"]:
            print("         note: no audio track")
        done.append(name)
        if spec != specs[-1] and plat != "YouTube":               # YouTube: the lock keeps downloads >= 8 s apart
            time.sleep(2)
    if not post:
        return done
    source_post([(slug, done)], transcribe and not broll)
    if broll:                                                 # many b-roll clips (curio: 6-20 per short): sheets + source cuts only
        reg = jl(P(slug, "sources.json"), {}) or {}
        for nm in done:
            if nm in reg:
                reg[nm]["broll"] = True
        json.dump(reg, open(P(slug, "sources.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"[source] {len(done)} b-roll clip(s): LOOK at src/<name>_sheet_N.jpg, pick in-points (`frame {slug} src/<name>.mp4 <t> box`), "
              "one clip per clause; the clips stay muted, every one keeps its credit line in sources.json")
    else:
        print(f"[source] next: python -m studio.shorts describe {slug}  (then LOOK at the sheets)")
    return done


class _nolock:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


def source_post(jobs, transcribe=True):
    """sheets + motion / loudness / cut analysis + WhisperX for downloaded clips, jobs = [(slug, [names])]. The sheet / analysis
    ffmpeg runs go in parallel threads WHILE WhisperX transcribes on the main thread (one model load for every clip of every project);
    they ran one after another before (measured 2026-10-20)."""
    from concurrent.futures import ThreadPoolExecutor
    regs = {slug: jl(P(slug, "sources.json"), {}) or {} for slug, _ in jobs}
    items = [(slug, n) for slug, names in jobs for n in names]
    for slug, names in jobs:
        progress.set(slug, "footage", 40, "sheets + analysis")

    def sa(it):
        slug, name = it; d = P(slug, "src"); mp4 = os.path.join(d, name + ".mp4")
        anp = os.path.join(d, name + ".analysis.json"); old = regs[slug].get(name, {}).get("sheets") or []
        if (os.path.exists(anp) and os.path.getmtime(anp) >= os.path.getmtime(mp4) and old
                and all(os.path.exists(P(slug, x)) and os.path.getmtime(P(slug, x)) >= os.path.getmtime(mp4) for x in old)):
            return [P(slug, x) for x in old], jl(anp)               # a re-run: this clip's sheets / analysis are already made
        sh = clip_sheet(mp4, os.path.join(d, name))
        an = clip_analysis(mp4); json.dump(an, open(os.path.join(d, name + ".analysis.json"), "w"))
        return sh, an
    ex = ThreadPoolExecutor(max(1, min(4, len(items))))
    futs = {it: ex.submit(sa, it) for it in items}
    if transcribe:
        by_model = {}
        for slug, name in items:
            mp4 = P(slug, "src", name + ".mp4")
            if regs[slug].get(name, {}).get("audio") and not os.path.exists(clip_words_file(mp4)):
                fmt = (jl(P(slug, "shorts.json"), {}) or {}).get("format")
                by_model.setdefault("small" if fmt == "textcomm" else os.environ.get("RONA_CLIP_ASR", "base"), []).append((slug, mp4))
        for model, lst in by_model.items():
            for slug in {sl for sl, _ in lst}:
                progress.set(slug, "transcribe", 10, f"WhisperX on {sum(1 for sl, _ in lst if sl == slug)} clip(s)")
            hints = {P(sl, "src", nm + ".mp4"): title_lang(regs[sl].get(nm, {}).get("title")) for sl, nm in items}
            for p_, r in _whisper_words([m for _, m in lst], model, hints).items():
                json.dump(r, open(clip_words_file(p_), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
                print(f"[source] {os.path.basename(p_)}: {len(r['words'])} words ({r['language']})")
            for slug in {sl for sl, _ in lst}:
                progress.set(slug, "transcribe", 100, "clip transcripts")
    for (slug, name), f in futs.items():
        sh, an = f.result()
        regs[slug][name]["sheets"] = [os.path.relpath(x, P(slug)).replace("\\", "/") for x in sh]
        print(f"[source] {name}: {len(sh)} sheet(s) at 2 fps, {len(an['cuts'])} source cut(s)")
    ex.shutdown()
    for slug, names in jobs:
        json.dump(regs[slug], open(P(slug, "sources.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        progress.set(slug, "footage", 100, f"{len(names)} clip(s)")




def clip_flags(r, an, ws):
    """warnings about a sourced clip that the PLAYBOOK rejects or the edit must handle"""
    fl, d = [], max(an["duration"], 0.1)
    speech = sum(max(0.0, w["e"] - w["s"]) for w in ws)
    if (len(ws) / d >= 1.9 and speech / d >= 0.45) or speech / d >= 0.7:   # 0.7: Tamil / Hindi / German VOs have few long words (1.1 w/s)
        fl.append("NARRATED? (speech over most of the clip: if it is someone's voice-over, not the original sound, pick another clip)")
    if len(an["cuts"]) / d >= 0.45:
        fl.append(f"EDITED ({len(an['cuts'])} cuts in {d:.0f} s: a compilation / re-edit? keep every shot inside one take)")
    if r.get("audio") is False:
        fl.append("NO SOUND")
    if r.get("views") is not None and r["views"] < VIRAL_VIEWS:
        fl.append(f"LOW VIEWS ({_fmt_n(r['views'])})")
    if d < 6:
        fl.append("VERY SHORT")
    return fl


def describe(slug, name=None, quiet=False):
    """what happens when in each sourced clip: motion / loudness / words per second, source cuts, a climax hint + the sheets to LOOK at"""
    reg = jl(P(slug, "sources.json"), {}) or {}
    names = [name] if name else [k for k in reg if os.path.exists(P(slug, "src", k + ".mp4"))]
    if not names:
        sys.exit(f"no sourced clips in projects/{slug}/src (python -m studio.shorts source {slug} <url>)")
    flags_all = []
    for nm in names:
        r = reg.get(nm, {}); mp4 = P(slug, "src", nm + ".mp4")
        anp = P(slug, "src", nm + ".analysis.json")
        an = jl(anp) or clip_analysis(mp4)
        ws = jl(clip_words_file(mp4), {}).get("words", [])
        lines = [f"=== {nm}: {r.get('title', '')[:80]}",
                 f"    {r.get('platform', '?')} | {r.get('creator', '?')} | {_fmt_n(r.get('views'))} views | {r.get('upload_date') or '?'} | "
                 f"{an['duration']:.1f}s {r.get('size', ['?', '?'])[0]}x{r.get('size', ['?', '?'])[1]} | audio {'yes' if r.get('audio', True) else 'NO'}",
                 f"    credit (description): {r.get('credit', '?')}",
                 f"    sheets: {', '.join(r.get('sheets') or [])}  <- LOOK at every frame",
                 f"    source cuts at: {an['cuts'] or 'none (one take)'}"]
        st = an["step"]; mo = an["motion"]; lo = an["loud"]
        mmax = max(mo) or 1
        import statistics
        mz = [(m - statistics.mean(mo)) / (statistics.pstdev(mo) or 1) for m in mo]
        lc = [max(-60.0, l) for l in lo]                         # digital silence (-120 dB) must not swamp the loudness scale
        lz = [(l - statistics.mean(lc)) / (statistics.pstdev(lc) or 1) for l in lc]
        sc = [mz[i] + 0.8 * lz[i] for i in range(len(mo))]
        sm = [sum(sc[max(0, i - 1):i + 2]) / len(sc[max(0, i - 1):i + 2]) for i in range(len(sc))]
        lo_i = int(len(sm) * 0.35)
        # a muted stretch after loud action = a replay / outro, and the last second is often a fade: not the climax
        has_sound = max(lc) > -35
        silent = [has_sound and lc[i] < -50 for i in range(len(lc))]
        cand = [i for i in range(lo_i, max(lo_i, len(sm) - 2)) if not silent[i]] or [i for i in range(len(sm)) if not silent[i]] or list(range(len(sm)))
        climax = max(cand, key=lambda i: sm[i]) * st
        runs, a_ = [], None
        for i, s_ in enumerate(silent + [False]):
            if s_ and a_ is None:
                a_ = i
            elif not s_ and a_ is not None:
                if (i - a_) * st >= 2.0:
                    runs.append((a_ * st, i * st))
                a_ = None
        if runs:
            lines.append("    MUTED: " + ", ".join(f"{a:.1f}-{b:.1f} s" for a, b in runs) + " (no sound after loud action: usually a replay / slow-mo"
                         " or an outro - a replay can serve the freeze / payoff, but the live take carries the climax)")
        lines.append("    t       motion        loud(dB)  words")
        for i in range(len(mo)):
            t = i * st
            said = " ".join(w["w"] for w in ws if t <= w["s"] < t + st)
            mark = (" <- CUT" if any(t <= c < t + st for c in an["cuts"]) else "") + (" <- CLIMAX? (motion + sound peak)" if abs(t - climax) < st / 2 else "")
            lines.append(f"    {t:5.1f}s  {'#' * int(12 * mo[i] / mmax):<12}  {lo[i]:6.1f}    {said}{mark}")
        lines.append(f"    transcript: {' '.join(w['w'] for w in ws) or '(no speech)'}")
        lines.append("    hint: beginning ~0-30 %, middle ~30-70 %, climax ~" + f"{climax:.1f}s - confirm on the sheet (the numbers only point; the frames decide)")
        fl = clip_flags(r, an, ws); flags_all += fl
        lines += ["    CHECK: " + f for f in fl] + ["    also LOOK for: burned-in captions / titles / logos (blurbox, or a \"pre\" crop), AI-made "
                                                    "footage (warped hands, morphing, fake news tickers -> reject: never present it as real)"]
        txt = "\n".join(lines)
        print("\n".join(lines[:5] + lines[-len(fl) - 1:]) if quiet else txt)
        open(P(slug, "src", nm + ".describe.txt"), "w", encoding="utf-8").write(txt + "\n")
    if quiet:
        return flags_all
    print("\nNEXT (Claude, PLAYBOOK 'Commentary shorts'): LOOK at the sheets, then write in plain words for each clip:\n"
          "  WHAT HAPPENS: 0-3 s ..., 3-8 s ..., ...   THE SURPRISE: ...   CLIMAX at ~x s   EMOTION: funny | shocking | cute | inspiring\n"
          "  -> 5 hook variants (situation + payoff withheld, <= 3 s) -> pick one -> one-paragraph script.txt (own words, 2.5-3.5 w/s,\n"
          "     closing question) -> voice -> shorts.json (cut to the climax, freeze + ring on the key beat).")


# ================================================================ auto: a request (topic + how many + notes) -> sourced projects, stops for the script
def _req_opts(slug):
    """the Shorts Studio page request (projects/<slug>/job.json, kind "shorts") if there is one - for a sub-project <request>_N
    the request's own job.json"""
    for s in [slug] + ([re.sub(r"_\d+$", "", slug)] if re.search(r"_\d+$", slug) else []):
        j = jl(P(s, "job.json"), {}) or {}
        if j.get("kind") == "shorts":
            return j.get("options", {}) or {}
    return {}


# raw originals vs re-narrated / skit / AI clips (MEMBER_SIM tell #1: `auto` handed the member someone else's edit)
RAW_GOOD = (r"caught on (camera|video|tape)|body ?cam|dash ?cam|doorbell|cctv|security (cam|camera|footage)|ring camera|trail cam|"
            r"\braw\b|footage|filmed|\bvideo shows|web extra|phone video|live\b|eyewitness|drone (video|footage)")
SKIT = (r"\bskit\b|\bpov\b|\bstory\b|stories|\bpart ?\d|wait (for|till) (it|the end)|#animation|cartoon|\bcomedy\b|#funny|prank|plot twist|"
        r"\bai\b|#ai|\bending\b|emotional|heart ?touching|\bmovie\b|#viral #|you won.?t believe")
WHO_FILMED = [(r"rescu|firefight|fire\b|flood|trapped|stuck|drown", ["firefighters rescue raw video", "rescue bodycam", "news web extra"]),
              (r"dog|cat\b|animal|pet\b|puppy|kitten|wildlife|bear|lion|deer|bird", ["doorbell camera", "security camera", "trail camera", "wildlife ranger filmed"]),
              (r"car\b|road|crash|driver|truck|traffic|highway|motorcycle", ["dashcam", "dash cam raw footage"]),
              (r"police|arrest|chase|crime|robber|thief|steal", ["police bodycam released", "security camera footage"]),
              (r"storm|tornado|hurricane|lightning|weather|volcano|earthquake|wave|tsunami", ["storm chaser footage", "drone footage raw", "news web extra"]),
              (r"football|soccer|goal|basketball|nba|sport|match|stadium|fan", ["fan footage from the stands", "phone video", "training ground"]),
              (r"plane|flight|airport|pilot|rocket|launch|space", ["cockpit camera", "spotter footage", "nasa raw video"])]


def raw_score(e):
    """+ for 'who filmed it' words (bodycam, doorbell, dashcam, raw footage), - for skit / story / AI / reaction signals"""
    t = (e.get("title") or "").lower(); ch = (e.get("channel") or "").lower()
    sc = 1.0 * bool(re.search(RAW_GOOD, t)) - 1.0 * bool(re.search(SKIT, t)) - 0.5 * bool(re.search(r"tv\b|daily|hub|world|facts?|stor", ch))
    sc -= 0.5 * (len(re.findall(r"[\U0001F300-\U0001FAFF]", t)) >= 3)        # emoji-heavy titles are edits, rarely originals
    return sc


def who_filmed(topic):
    """search phrases that find RAW originals for a topic (who filmed it), for `studio.shorts search`"""
    t = (topic or "").lower(); out = []
    for pat, ws in WHO_FILMED:
        if re.search(pat, t):
            out += ws
    return list(dict.fromkeys(out + ["caught on camera raw", "news web extra"]))[:4]


def auto(slug, topic=None, count=None, query=None, window="month", links=None, notes=None, fmt=None, deep=14, retries=2):
    """commentary shorts from a request: find viral clips for the topic (or use the given links), make one project per short
    (<slug> for one short, <slug>_1.._N for several, like the page's requests), source + describe each, write auto.json, then STOP:
    Claude looks at the sheets, writes the script, voice, shorts.json and runs make (the shorts-engine skill: "Make a commentary short")."""
    ro = _req_opts(slug)
    topic = topic or ro.get("topic") or ro.get("idea") or slug.replace("_", " ")
    count = int(count or ro.get("count") or 1)
    rl = ro.get("links") or []
    if isinstance(rl, str):
        rl = [u for u in re.split(r"[\s,]+", rl) if u.startswith("http")]
    links = links or rl
    notes = notes or ro.get("notes") or ro.get("angle") or ""
    sty = ro.get("short_style")                                  # a request made from a saved short style (app/short_saved.py)
    if sty:
        from app import short_saved as SSV
        rec_ = SSV.load(sty, slug)[1]                            # a style deleted after the request was sent: the copy kept with it
        if not rec_:
            sys.exit(f"[auto] {SSV.problem(sty, slug, ro.get('short_style_name'))}")
        eng = rec_.get("engine")
        fmt = fmt or ("textcomm" if eng == "textcomm" else "commentary")
    fmt = fmt or ("textcomm" if str(ro.get("variant", "")).startswith("text") else "commentary")
    subs = [slug] if count == 1 and not ro else [f"{slug}_{i + 1}" for i in range(count)]
    os.makedirs(P(slug), exist_ok=True)
    queue = list(links)                                          # the member's links first, then found clips
    if len(queue) < count:
        fj = jl(P(slug, "find.json"), {}) or {}
        import time as _t
        if (fj.get("query") == (query or topic) and fj.get("window") == window and fj.get("rows")
                and _t.time() - os.path.getmtime(P(slug, "find.json")) < 6 * 3600):      # a re-run: the same search < 6 h ago (~2 min saved)
            print(f"[auto] reusing find.json ({len(fj['rows'])} rows, same query < 6 h old; delete it to search again)")
            rows = fj["rows"]
        else:
            rows = find(query or topic, window=window, deep=deep, out=P(slug, "find.json"), fmt=fmt)
        good = [e for e in rows if e.get("score") is not None and e["url"] not in queue and not re.search(RAW_BAD, (e.get("title") or "").lower())
                and 6 <= (e.get("duration") or 0) <= 120]
        good = [e for e in good if not re.search(RAW_BAD_CH, (e.get("channel") or "").lower())]   # fact / story / AI channels narrate their clips
        tw = [w[:5] for w in re.findall(r"[a-z0-9]+", (query or topic).lower()) if len(w) > 3 and w not in HYPE]
        on = lambda e: any(w in (e.get("title") or "").lower() for w in tw)                        # the topic named in the title (rescue, not just #animal)
        good = [e for e in good if raw_score(e) > -1.0]          # skit / story / AI titles: not a raw original
        weak_pool = sum(1 for e in good if raw_score(e) >= 0 and (e.get("view_count") or 0) >= VIRAL_VIEWS * 0.3) < count
        good.sort(key=lambda e: ((e.get("view_count") or 0) < VIRAL_VIEWS, not on(e), -raw_score(e), -(e["score"] or 0)))   # viral proof, raw first
        first, rest, used_ch = [], [], set()
        for e in good:                                           # one clip per short, different channels first
            (rest if e.get("channel") in used_ch else first).append(e["url"]); used_ch.add(e.get("channel"))
        queue += first + rest
    else:
        weak_pool = False
    sugg = [f'python -m studio.shorts search "{topic} {w}"' for w in who_filmed(f"{topic} {query or ''}")]
    if not queue:
        sys.exit(f"[auto] no usable raw viral clip found for '{query or topic}' - search raw originals by who filmed them:\n   " + "\n   ".join(sugg)
                 + "\n   (or --query with other words, --window year, --links)")
    state = {"topic": topic, "notes": notes, "format": fmt, "shorts": [], "alternatives": []}
    fj = jl(P(slug, "find.json"), {}) or {}
    L = niche_length(fj.get("rows") or [], fmt, query or topic) if fj else None
    import time
    got = []
    for i, sub in enumerate(subs):                               # 1) downloads, one after another (YouTube lock)
        if L and not sty:                                        # the niche's measured length -> every short's word target
            set_target(sub, L["seconds"], f"the median length of {L['n']} outlier shorts seen by find '{query or topic}' "
                                          f"({L['min']:.0f}-{L['max']:.0f} s)", L["samples"], fmt)
        new(sub, fmt, topic)
        if sty:                                                  # the saved recipe + its length (the member's own number wins)
            SSV.apply(sub, sty)
        reg = jl(P(sub, "sources.json"), {}) or {}
        tries = 0
        while "c1" not in reg and queue and tries < 3:           # a failed download moves on to the next candidate by itself
            url = queue.pop(0); tries += 1
            print(f"[auto] short {i + 1}/{len(subs)}: {sub} <- {url}")
            source(sub, [f"c1={url}"], post=False)
            reg = jl(P(sub, "sources.json"), {}) or {}
        if "c1" in reg:
            got.append(sub)
    if got:                                                      # 2) sheets + analysis + transcripts of every short at once
        source_post([(sub, ["c1"]) for sub in got])
    weak = []
    for sub in subs:                                             # 3) describe; a narrated / re-edited clip is replaced by the next raw one
        reg = jl(P(sub, "sources.json"), {}) or {}
        if "c1" not in reg:
            print(f"[auto] {sub}: no clip could be downloaded - give a link: python -m studio.shorts source {sub} c1=<url>")
            state["shorts"].append({"slug": sub, "status": "download failed"}); continue
        flags = describe(sub, quiet=True)
        tried = 0
        while any(f.startswith(("NARRATED", "EDITED")) for f in flags) and queue and tried < retries:
            url = queue.pop(0); tried += 1
            print(f"[auto] {sub}: {reg['c1'].get('url')} looks {' / '.join(f.split(' ')[0] for f in flags if f.startswith(('NARRATED', 'EDITED')))}"
                  f" (someone else's edit) -> trying {url}")
            source(sub, [f"c1={url}"])
            reg = jl(P(sub, "sources.json"), {}) or {}
            if "c1" not in reg:
                continue
            flags = describe(sub, quiet=True)
        bad = [f for f in flags if f.startswith(("NARRATED", "EDITED"))]
        if bad:
            weak.append(sub)
        state["shorts"].append({"slug": sub, "url": reg["c1"].get("url"), "status": "sourced" + (" - WEAK (not a raw original)" if bad else ""),
                                "flags": flags, "sheets": reg["c1"].get("sheets"), "credit": reg["c1"].get("credit"),
                                "target_s": target_of(sub)[0]})
    have = " ".join(st.get("url") or "" for st in state["shorts"])
    alts = state["alternatives"] = [u for u in queue if u.rstrip("/").split("/")[-1] not in have][:6]
    json.dump(state, open(P(slug, "auto.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"\n[auto] {len(state['shorts'])} project(s) sourced for '{topic}'" + (f" (notes: {notes})" if notes else "") + ":")
    for st in state["shorts"]:
        print(f"   {st['slug']}: {st.get('url') or st['status']}  {' '.join(st.get('flags') or [])}")
    if alts:
        print("   alternatives (if a clip is narrated / AI-made / covered in text): " + "  ".join(alts[:4]))
    if weak or weak_pool:
        state["weak"] = True; state["search_raw"] = sugg
        print(f"[auto] WEAK POOL: find's viral shorts for '{query or topic}' are mostly re-narrated / skit / AI / re-edited clips"
              + (f" ({', '.join(weak)} still flagged)" if weak else "") + ". Do NOT build on someone else's edit: search RAW originals by\n"
              "  who filmed them (news 'web extra' uploads are raw; low views are fine - the topic has the viral proof):\n   " + "\n   ".join(sugg)
              + "\n  then `source <slug> c1=<raw url>` (replaces the clip), or ask the member for the original link.")
        json.dump(state, open(P(slug, "auto.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"[auto] length: {target_line(subs[0])}")
    print("NEXT for each project (Claude): LOOK at src/c1_sheet_*.jpg + src/c1.describe.txt -> reject a clip that is already narrated,\n"
          "  AI-generated, or covered by someone else's captions you cannot crop / blur (`source <slug> c1=<alternative>` REPLACES the rejected clip; c2=<url> adds a 2nd one) ->\n"
          "  WHAT HAPPENS / SURPRISE / CLIMAX / EMOTION -> 5 hooks -> script.txt -> voice (2.5-3.5 w/s; `--rate -5%` slows) ->\n"
          "  `frame` for device x/y -> shorts.json -> make --workers 2 -> LOOK at out/sheet.jpg + out/cuts.jpg (PLAYBOOK 3b).")
    return state


def make(slug, workers=None):
    """build + render, then the sheets and qc at the same time (both only read out/short.mp4)"""
    build(slug); render(slug, workers)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(1) as ex:
        f = ex.submit(sheet, slug); probs = qc(slug); f.result()
    return probs


# ================================================================ demo: test shorts end to end on our own topics (data: studio/shorts_demo.py)
def demo(which=None, workers=None):
    from studio import shorts_demo
    for key in ([which] if which else ["fact", "commentary"]):
        d = shorts_demo.DEMOS[key]; slug = d["slug"]
        os.makedirs(P(slug), exist_ok=True)
        need = [f"{vid}:{name}" for vid, name in d.get("films", []) if not os.path.exists(P(slug, "pool", name + ".mp4"))]
        if need:
            from studio import rushes
            rushes.download(slug, need)
        srcs = [f"{name}={url}" for name, url in d.get("sources", []) if not os.path.exists(P(slug, "src", name + ".mp4"))]
        if srcs:
            source(slug, srcs)
        cm = [f"{name}={title}" for name, title in d.get("commons", []) if not glob.glob(P(slug, "pool", name + ".*"))]
        if cm:                                                    # Creative Commons / public-domain files (credits.json)
            commons(slug, cm)
        json.dump(d["shorts"], open(P(slug, "shorts.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)   # voice reads style / target
        if d.get("script"):
            open(P(slug, "script.txt"), "w", encoding="utf-8").write(d["script"])
            if not os.path.exists(P(slug, "words.json")) or jl(P(slug, "words.json"), {}).get("script") != _script(slug):
                voice(slug, d.get("voice", "en-US-AndrewNeural"), d.get("rate", "+6%"))
                w = jl(P(slug, "words.json")); w["script"] = _script(slug); json.dump(w, open(P(slug, "words.json"), "w", encoding="utf-8"), indent=0)
        json.dump(d["shorts"], open(P(slug, "shorts.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        make(slug, workers)


def main(argv=None):
    try:
        sys.stdout.reconfigure(line_buffering=True)            # progress lines show at once also when the output is piped to a log
    except Exception:
        pass
    ap = argparse.ArgumentParser(prog="python -m studio.shorts", description="Shorts engine", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__)
    sp = ap.add_subparsers(dest="cmd")
    a = sp.add_parser("new"); a.add_argument("slug"); a.add_argument("--format", default="fact", choices=list(DEFAULTS)); a.add_argument("--topic", default="")
    a.add_argument("--style", default=None, choices=list(STYLES)); a.add_argument("--seconds", type=float, default=None,
                                                                              help="the member's own target length (else find / reverse / length measure it)")
    a = sp.add_parser("search"); a.add_argument("query"); a.add_argument("n", nargs="?", type=int, default=12)
    a = sp.add_parser("find"); a.add_argument("query"); a.add_argument("n", nargs="?", type=int, default=40)
    a.add_argument("--window", default="month", choices=["hour", "today", "week", "month", "year", "any"])
    a.add_argument("--min-views", type=int, default=VIRAL_VIEWS); a.add_argument("--deep", type=int, default=12)
    a.add_argument("--tags", default=None, help="comma-separated hashtags to read (default: from the query)")
    a.add_argument("--out", default=None, help="save the rows as JSON")
    a.add_argument("--slug", default=None, help="write the rows + the niche's measured length (shorts.json target_s) into this project")
    a.add_argument("--format", default=None, choices=list(DEFAULTS), help="the format the length is for (voiced formats skip < 12 s loops)")
    a = sp.add_parser("hook"); a.add_argument("slug"); a.add_argument("--subject", default=None); a.add_argument("--top", type=int, default=6)
    a.add_argument("--apply", action="store_true"); a.add_argument("--dur", type=float, default=None)
    a = sp.add_parser("commons"); a.add_argument("slug"); a.add_argument("specs", nargs="*", help='name="File:Title.jpg" ...')
    a.add_argument("--search", default=None); a.add_argument("--video", action="store_true")
    a = sp.add_parser("length"); a.add_argument("slug"); a.add_argument("--find", default=None, help="a find.json (or a project slug with one)")
    a.add_argument("--ref", default=None, help="a competitor short / channel link / @handle / a project with ref/")
    a.add_argument("--niche", default=None, help="a Niche Finder run"); a.add_argument("--seconds", type=float, default=None)
    a.add_argument("--query", default=None)
    a.add_argument("--auto", action="store_true", help="seconds = auto: measure from the request's reference / links, else find on its topic")
    a = sp.add_parser("source"); a.add_argument("slug"); a.add_argument("urls", nargs="+"); a.add_argument("--no-transcript", action="store_true")
    a.add_argument("--broll", action="store_true", help="many b-roll clips at once: download + sheets + source cuts only (no transcript / describe)")
    a = sp.add_parser("describe"); a.add_argument("slug"); a.add_argument("name", nargs="?")
    a = sp.add_parser("reverse"); a.add_argument("slug"); a.add_argument("url"); a.add_argument("--deep", type=int, default=6)
    a.add_argument("--q", action="append", default=None)
    a.add_argument("--frames", action="store_true", help="only export 3 sharp keyframes ref/lens_N.jpg for a Google Lens search by hand")
    a = sp.add_parser("auto"); a.add_argument("slug"); a.add_argument("--topic", default=None); a.add_argument("--count", type=int, default=None)
    a.add_argument("--query", default=None); a.add_argument("--window", default="month", choices=["week", "month", "year", "any"])
    a.add_argument("--links", default=None); a.add_argument("--notes", default=None); a.add_argument("--format", default=None, choices=["commentary", "textcomm"])
    a.add_argument("--retries", type=int, default=2, help="per short: replace a NARRATED / EDITED pick by the next raw candidate (downloads)")
    a = sp.add_parser("voice"); a.add_argument("slug"); a.add_argument("--voice", default=None, help="default: the page request's voice / language, else en-US-AndrewNeural")
    a.add_argument("--rate", default=None, help="edge-tts rate (default +6%%); on a cloned voice it becomes --speed")
    a.add_argument("--speed", type=float, default=None, help="clone:<id> / voicebox:<id> pace (atempo, pitch kept; default 1.0 = its own)")
    a = sp.add_parser("frame"); a.add_argument("slug"); a.add_argument("src"); a.add_argument("t", type=float); a.add_argument("fit", nargs="?", default="cover")
    a.add_argument("x", nargs="?", type=float, default=0.5); a.add_argument("scale", nargs="?", type=float, default=1.0)
    a.add_argument("--pre", default=None, help="crop filters before framing (default: from shorts.json)")
    a.add_argument("--y", type=float, default=0.5); a.add_argument("--aspect", type=float, default=None, help="fit box: the box aspect (1.0 = square)")
    for c in ("build", "sheet", "qc"):
        a = sp.add_parser(c); a.add_argument("slug")
    for c in ("render", "make"):
        a = sp.add_parser(c); a.add_argument("slug"); a.add_argument("--workers", type=int, default=None)
    a = sp.add_parser("bed"); a.add_argument("out"); a.add_argument("seconds", type=float); a.add_argument("drop", nargs="?", type=float)
    a.add_argument("bpm", nargs="?", type=float, default=96)
    a = sp.add_parser("demo"); a.add_argument("which", nargs="?", choices=["fact", "commentary", "comm2", "text", "iss", "topn"]); a.add_argument("--workers", type=int, default=None)
    argv = list(sys.argv[1:] if argv is None else argv)
    for i in range(len(argv) - 1):                          # "--rate -5%": argparse reads -5% as an option -> --rate=-5%
        if argv[i] == "--rate" and argv[i + 1].startswith("-"):
            argv[i:i + 2] = [f"--rate={argv[i + 1]}", ""]
    o = ap.parse_args([x for x in argv if x != ""])
    if o.cmd == "new":
        new(o.slug, o.format, o.topic, o.seconds, o.style)
    elif o.cmd == "search":
        search(o.query, o.n)
    elif o.cmd == "find":
        find(o.query, o.n, o.window, o.min_views, o.deep, [t.strip().lstrip('#') for t in o.tags.split(',')] if o.tags else None, o.out,
             slug=o.slug, fmt=o.format)
    elif o.cmd == "hook":
        hook_pool(o.slug, o.subject, o.top, o.apply, o.dur)
    elif o.cmd == "commons":
        commons_search(o.search, o.video) if o.search else commons(o.slug, o.specs)
    elif o.cmd == "length":
        length_cmd(o.slug, o.find, o.ref, o.niche, o.seconds, o.query, o.auto)
    elif o.cmd == "source":
        source(o.slug, o.urls, not o.no_transcript, broll=o.broll)
    elif o.cmd == "describe":
        describe(o.slug, o.name)
    elif o.cmd == "reverse":                                   # a competitor's commentary short -> their original clip + story beats
        if not os.path.exists(P(o.slug, "shorts.json")):
            new(o.slug, "commentary")
        from studio.shorts_reverse import reverse
        reverse(o.slug, o.url, o.deep, o.q, frames_only=o.frames)
    elif o.cmd == "auto":
        auto(o.slug, o.topic, o.count, o.query, o.window, [u for u in re.split(r"[\s,]+", o.links or "") if u], o.notes, o.format, retries=o.retries)
    elif o.cmd == "voice":
        voice(o.slug, o.voice, o.rate, o.speed)
    elif o.cmd == "frame":
        frame(o.slug, o.src, o.t, o.fit, o.x, o.scale, o.pre, o.y, o.aspect)
    elif o.cmd in ("build", "sheet", "qc"):
        globals()[o.cmd](o.slug)
    elif o.cmd in ("render", "make"):
        globals()[o.cmd](o.slug, o.workers)
    elif o.cmd == "bed":
        print(gen_bed(o.out, o.seconds, o.drop, o.bpm))
    elif o.cmd == "demo":
        demo(o.which, o.workers)
    else:
        ap.print_help()


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main()
