# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Clip styles for the PODCAST REAPER (studio/clipper.py): how captions, the hook headline, punch-ins and the frame look
on 9:16 shorts and on the 16:9 podcast intro.  Members' reaped clipper styles live in user_styles/<id>/theme.py as CLIP = {...}
(same keys) and are listed next to these.

Keys
  name, tagline, niche
  layout     "full"   - the speaker fills the 9:16 frame (face-tracked crop; two people side by side -> split top / bottom)
             "square" - a square face-tracked crop in the middle, blurred copy behind, headline above, captions below
  caption    {"mode": "group" | "word" | "line", "words": 3, "upper": True, "y": 1240}
             group = 2-4 words at a time, the spoken word lights up; word = one big word at a time; line = up to ~7 words, karaoke
  hook       "always" | "intro" (first 3.5 s) | "none"  - the headline at the top
  punch      True: the frame punches in (1.0 -> 1.12) on emphasis words and on every jump cut
  progress   True: a thin progress bar at the bottom
  flash      True: white flash between intro bites
             "window" - a 16:9-ish crop in a rounded frame on pure black (news look); "window": {"x", "y", "w", "h", "r"} px
  caption    + "anim": "pop" (default, groups pop in) | "none" (quiet: words just appear, no word pop)
  hook_anim  "drop" (default: slides in) | "none" (static from frame 1)
  hook_anchor "window": the headline sits right above the window (bottom = 1920 - window y + hook_gap 20)
  sfx        {"start": "whoosh"|None, "broll": "whoosh"|None} (missing = whoosh at 0 s and on every b-roll, as before)
  music      {"bed_db": -24, "tail_db": -10, "fade_out": 1.2, "bpm": 92}: a bed under every short (library/music, else a generated
             bed), ducked under the voice, swelling to tail_db over the payoff tail / head; clips.json "music": null turns it off
  end        "fade": fade to black (+ audio fade) over the last 0.8 s
  css        CSS for .cap .cg .cw .cw.on .cw.em .hook (b = bold, em = accent) .prog .bgblur .endc (9:16 canvas 1080x1920)
  css_wide   CSS overrides for the 16:9 intro (1920x1080)
  faces      [(family, file in library/fonts, weight), ...]
  captions_fn (words, emph, total, y) -> (html, js)   own caption layer (its root must carry class "cap")
  devices    {fx type: fn(hf, t, dur, **params) -> (els, js)};  device_ctx True: params also get _ctx {words, sfx, emph}
  hook_dur   the "intro" title is gone after this many s (default 3.6; LESSONS: <= 3 s);  hook_anim "snap" = on frame 1, pops out
  end_pad    the clip ends this many s after the last word (the button + 0.3-0.6 s; never into the next word); a short's "loop": true wins
  keep_pauses True: reaction pauses stay (a gap > 1 s before what / sorry / whoa / laughs / a <= 5-word last line; max 6 s)
  punch_end  one slow push-in (1.0 -> value) over the button line;  react_punch: push-in on every react fx (1.15)
  sfx.split  sound on a split screen (None = silent);  seam_cap_top: caption top during a split (on the 960 px seam);  subline_dy:
             the explainer line's offset under the captions;  checks {"broll_pct": [lo, hi], "face_end": s, "open_broll": True}: build
             prints [lessons] warnings (b-roll share, b-roll over the button)
Built-in: pop, karaoke, podpro, newsframe, visualpod, reactcut, and ALL 16 Clipper styles (CLIPPERS below, loaded lazily): clipper1
(studio/clipper1.py: two-tier captions + all Clipper 1 devices) and clipper2 ... clipper16 (the facecam clipper modules through
kit_style(): their captions + every device as a clips.json fx type, ALWAYS the plain full frame - never their portfolio framing).
available() lists them all WITHOUT building them (metadata only, "group": builtin | clipper | user) + the member's finished reaped
clipper styles (user_styles/<id>/theme.py CLIP, request "format": "short", "user": True).
  visualpod  LESSONS 4b (#1 viral format): b-roll first, Anton condensed italic 1-2 word caps 100 px, yellow keyword, 3-colour stacked
             title 0-2.5 s (*x* blue, **x** red), no progress bar / sfx on cuts / outro, bed -24 dB, end button + 0.4 s or loop
  reactcut   LESSONS 4c (#2): speaker-follow, react fx after the strong lines (+ push-in), held reaction pauses, Montserrat Black 1-3 word
             caps with ONE red keyword, title 0-2.8 s under the captions, no music, push-in on the button
STREAM STYLES (group "stream", the Podcast Reaper "Stream" sub-tab; research/stream_clips/LESSONS.md section 2; "layout": "stream" = built
by studio/streamclips.py - every stream key is documented in its docstring). Style names describe the LOOK only - never a creator's name.
  stream_crew    Crew Colors (10-20 s IRL / crew moment): raw stream sound, one caption colour per voice (the streamer white), *LABELS*
                 for laughs and silent actions, close crop <-> near-square window on its own blur, pop 95 -> 110 -> 100 %, -13 LUFS
                 variants: onetake (one take in a 4:5 window on its blur, x1.27 push-in, the boom), blurfill (square window for attempts),
                 boom (one sub-bass hit 0.3 s after the punchline), drop (a quiet bed whose drop lands on the success)
  stream_sitcom  Neon Sitcom (45-60 s story, 3:4, 60 fps): word-by-word glowing captions at the chest (one neon key word), typed
                 *stage directions* (4-6, every silence > 1.5 s covered), washes / glitch_bw on the turns, slow pushes, verdict card +
                 ONE emoji + fade; the sound agent adds ONE loud bed (sound_note). variant wholesome (soft bed 7 dB under)
  stream_ladder  Score Ladder (40-50 s, 3:4, 60 fps): the same bit across 3-5 of the member's streams, smallest number first (clipper
                 compile); our own live counter badge (the member's REAL numbers), a receipt zoom per chapter, rotating neon captions,
                 dark stamp + emoji slam on a 1.3 s hold, hard end
  stream_talk    Neon Talk (25-35 s, 3:4): one glowing word at a time in a new neon colour, squash-in, tight face, jump-cut reframes
                 1.0 / 1.2, literal b-roll for every claim (grade bw / sepia), loop end. variants meaning (colour = meaning), flash (a
                 white flash every 3rd jump cut + meaning colours)
  get("stream_crew:onetake") = the style with that variant merged; a short's "variant": "onetake" does the same.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()

POP = {
    "name": "Bold Pop", "niche": "Podcast clips · business / motivation",
    "tagline": "Big uppercase words, 3 at a time, the spoken word turns yellow and pops; key words in green; punch-in zooms.",
    "layout": "full", "caption": {"mode": "group", "words": 3, "upper": True, "y": 1230}, "hook": "intro", "punch": True, "progress": False, "flash": True,
    "faces": [("CBlack", "Montserrat-Black.ttf", "900"), ("CXB", "Montserrat-ExtraBold.ttf", "800")],
    "css": """
.cap{position:absolute;left:60px;right:60px;text-align:center}
.cg{position:absolute;left:0;right:0;top:0;font-family:'CBlack';font-size:96px;line-height:1.05;color:#fff;letter-spacing:-.01em;
  -webkit-text-stroke:14px #000;paint-order:stroke fill;text-shadow:0 10px 24px rgba(0,0,0,.55)}
.cw{display:inline-block;margin:0 .12em;transform-origin:50% 60%}
.cw.on{color:#FFE600}.cw.em{color:#3BFF5E}
.hook{position:absolute;left:70px;right:70px;top:300px;text-align:center}
.hook span{display:inline;padding:10px 22px;line-height:1.55;background:#fff;color:#000;font-family:'CBlack';font-size:64px;border-radius:14px;
  box-decoration-break:clone;-webkit-box-decoration-break:clone}
.prog{position:absolute;left:0;bottom:0;height:14px;width:1080px;background:#FFE600;transform-origin:0 50%}
.endc{position:absolute;inset:0;background:#0b0b0d;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.endc b{font-family:'CBlack';font-size:120px;color:#FFE600;line-height:1}.endc span{margin-top:24px;font-family:'CXB';font-size:44px;color:#fff;letter-spacing:.06em}
""",
    "css_wide": """
.cap{left:160px;right:160px}.cg{font-size:84px;-webkit-text-stroke:12px #000}
.hook{top:70px}.hook span{font-size:56px}
.endc b{font-size:150px}.endc span{font-size:46px}
""",
}

KARAOKE = {
    "name": "Clean Karaoke", "niche": "Podcast clips · interviews / education",
    "tagline": "Short sentence captions in clean bold type; a rounded violet box slides under each spoken word; headline in a black bar.",
    "layout": "full", "caption": {"mode": "line", "words": 6, "upper": False, "y": 1300}, "hook": "always", "punch": False, "progress": True, "flash": False,
    "faces": [("CInter", "Inter.ttf", "100 900"), ("CXB", "Montserrat-ExtraBold.ttf", "800")],
    "css": """
.cap{position:absolute;left:80px;right:80px;text-align:center}
.cg{position:absolute;left:0;right:0;top:0;font-family:'CInter';font-weight:800;font-size:66px;line-height:1.28;color:#fff;text-shadow:0 4px 18px rgba(0,0,0,.7)}
.cw{display:inline-block;margin:0 .08em;padding:0 .14em;border-radius:14px;transition:none}
.cw.on{background:#7B5CFF;color:#fff;text-shadow:none}.cw.em{color:#FFD84D}.cw.on.em{color:#fff}
.hook{position:absolute;left:0;right:0;top:250px;text-align:center}
.hook span{display:inline-block;max-width:940px;padding:18px 30px;background:#000;color:#fff;font-family:'CXB';font-size:54px;line-height:1.18;border-radius:6px}
.prog{position:absolute;left:0;bottom:0;height:10px;width:1080px;background:#7B5CFF;transform-origin:0 50%}
.endc{position:absolute;inset:0;background:linear-gradient(160deg,#16122b,#07060d);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.endc b{font-family:'CXB';font-size:96px;color:#fff;line-height:1.05}.endc span{margin-top:26px;padding:10px 26px;background:#7B5CFF;font-family:'CInter';font-weight:700;font-size:40px;color:#fff;border-radius:12px}
""",
    "css_wide": """
.cap{left:220px;right:220px}.cg{font-size:58px}
.hook{top:60px}.hook span{font-size:46px;max-width:1500px}
""",
}

PODPRO = {
    "name": "Podcast Pro", "niche": "Podcast clips · any niche",
    "tagline": "Square speaker frame on a blurred backdrop, a big condensed headline on top, bold captions with a yellow highlight below.",
    "layout": "square", "caption": {"mode": "group", "words": 4, "upper": True, "y": 1560}, "hook": "always", "punch": True, "progress": True, "flash": True,
    "faces": [("CAnton", "Anton-Regular.ttf", "400"), ("CXB", "Montserrat-ExtraBold.ttf", "800")],
    "css": """
.bgblur{position:absolute;inset:-80px;filter:blur(40px) brightness(.45) saturate(1.2)}
.sq{position:absolute;left:0;top:420px;width:1080px;height:1080px;overflow:hidden;box-shadow:0 30px 80px rgba(0,0,0,.6)}
.cap{position:absolute;left:60px;right:60px;text-align:center}
.cg{position:absolute;left:0;right:0;top:0;font-family:'CXB';font-size:70px;line-height:1.12;color:#fff;-webkit-text-stroke:10px #000;paint-order:stroke fill}
.cw{display:inline-block;margin:0 .1em;padding:0 .1em}
.cw.on{color:#000;background:#FFD400;-webkit-text-stroke:0;border-radius:8px}.cw.em{color:#FFD400}.cw.on.em{color:#000}
.hook{position:absolute;left:60px;right:60px;top:110px;height:280px;display:flex;align-items:center;justify-content:center;text-align:center}
.hook span{font-family:'CAnton';font-size:92px;line-height:1.02;color:#fff;text-transform:uppercase;text-shadow:0 6px 24px rgba(0,0,0,.6)}
.hook span em{font-style:normal;color:#FFD400}
.prog{position:absolute;left:0;top:1504px;height:8px;width:1080px;background:#FFD400;transform-origin:0 50%}
.endc{position:absolute;inset:0;background:#0d0d0f;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.endc b{font-family:'CAnton';font-size:140px;color:#fff;line-height:1;text-transform:uppercase}.endc span{margin-top:24px;font-family:'CXB';font-size:42px;color:#FFD400;letter-spacing:.08em}
""",
    "css_wide": """
.cap{left:200px;right:200px}.cg{font-size:66px}
.hook{top:30px;height:200px}.hook span{font-size:80px}
""",
}

NEWSFRAME = {   # research/shorts2/1A7B1cBh730 (news-pegged podcast clip: promise -> doubt -> payoff footage)
    "name": "News Frame", "niche": "Podcast clips · founders / tech / news-pegged moments",
    "tagline": "16:9 clip in a rounded window on black, a quiet two-line news headline above, small white captions, literal cutaways, payoff tail with music.",
    "layout": "window", "window": {"x": 42, "y": 549, "w": 996, "h": 808, "r": 36},
    "caption": {"mode": "group", "words": 2, "upper": False, "y": 1060, "anim": "none"},
    "hook": "always", "hook_anim": "none", "hook_anchor": "window",
    "punch": False, "progress": False, "flash": False,
    "sfx": {"start": None, "broll": None},
    "music": {"bed_db": -24, "tail_db": -6, "fade_out": 1.2}, "end": "fade",
    "faces": [("CInter", "Inter.ttf", "100 900")],
    "css": """
.cap{position:absolute;left:80px;right:80px;text-align:center}
.cg{position:absolute;left:0;right:0;top:0;font-family:'CInter';font-weight:500;font-size:42px;line-height:1.2;color:#fff;
  text-shadow:0 2px 6px rgba(0,0,0,.95),0 0 16px rgba(0,0,0,.7),0 0 3px rgba(0,0,0,.9)}
.cw{display:inline-block;margin:0 .1em}
.hook{position:absolute;left:100px;right:60px;bottom:1391px;text-align:left}
.hook span{font-family:'CInter';font-weight:400;font-size:54px;line-height:1.33;color:#fff;letter-spacing:-.005em}
.hook b{font-weight:700}.hook em{font-style:normal;font-weight:700;color:#2ECC71}
.endc{position:absolute;inset:0;background:#000;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.endc b{font-family:'CInter';font-weight:700;font-size:96px;color:#fff;line-height:1.05}.endc span{margin-top:22px;font-family:'CInter';font-weight:400;font-size:40px;color:#2ECC71}
""",
    "css_wide": """
.cap{left:300px;right:300px}.cg{font-size:46px}
.hook{left:120px;right:120px;top:60px;bottom:auto}.hook span{font-size:56px}
""",
}

# research/clips_viral/LESSONS.md 4b: the #1 format of 17 viral podcast shorts (median 27M views) - b-roll first, the face for opinions
VISUALPOD = {
    "name": "Visual Podcast", "niche": "Podcast clips · stories / explainers / anything you can show",
    "tagline": "B-roll first: the exact thing named on screen every 1-3 s, the face only for opinions and reactions; 1-2 word condensed italic captions, one yellow keyword.",
    "layout": "full", "caption": {"mode": "group", "words": 2, "upper": True, "y": 1050, "anim": "pop"},
    "hook": "intro", "hook_dur": 2.5, "hook_anim": "snap", "punch": False, "progress": False, "flash": False,
    "sfx": {"start": None, "broll": None, "split": "whoosh"},
    "music": {"bed_db": -24, "tail_db": -12, "fade_out": 0.6, "bpm": 92}, "end_pad": 0.4,
    "checks": {"broll_pct": [15, 70], "face_end": 1.2, "open_broll": True},
    "seam_cap_top": 900, "subline_dy": 128,
    "faces": [("VAnton", "Anton-Regular.ttf", "400"), ("CSub", "Montserrat-ExtraBold.ttf", "800")],
    "css": """
.cap{position:absolute;left:50px;right:50px;text-align:center}
.cg{position:absolute;left:0;right:0;top:0;font-family:'VAnton';font-size:100px;line-height:1.02;color:#fff;letter-spacing:.01em;
  -webkit-text-stroke:11px #000;paint-order:stroke fill;text-shadow:0 6px 0 rgba(0,0,0,.5),0 10px 26px rgba(0,0,0,.6)}
.cw{display:inline-block;margin:0 .09em;transform:skewX(-9deg)}
.cw.em{color:#FFE14D}
.hook{position:absolute;left:50px;right:50px;top:1290px;text-align:center;transform-origin:50% 40%}
.hook span{display:inline-block;font-family:'VAnton';font-size:124px;line-height:1.0;color:#fff;text-transform:uppercase;transform:skewX(-9deg);
  -webkit-text-stroke:12px #000;paint-order:stroke fill;text-shadow:0 8px 0 rgba(0,0,0,.45),0 12px 30px rgba(0,0,0,.6)}
.hook em{font-style:normal;color:#3FA9FF}.hook b{font-weight:400;color:#FF2B2B}
.subl{font-size:48px;color:#FFE14D;left:70px;right:70px}
.endc{position:absolute;inset:0;background:#0b0b0d;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.endc b{font-family:'VAnton';font-size:150px;color:#fff;line-height:1;text-transform:uppercase}.endc span{margin-top:24px;font-family:'CSub';font-size:42px;color:#FFE14D;letter-spacing:.06em}
""",
    "css_wide": """
.cap{left:200px;right:200px}.cg{font-size:86px}
.hook{top:70px}.hook span{font-size:96px}
""",
}

# LESSONS 4c: the #2 format (median 20M) - speaker-follow hard cuts, listener reaction shots, bold 1-3 word captions with a red keyword
REACTCUT = {
    "name": "React Cut", "niche": "Podcast clips · debates / hot takes / funny exchanges",
    "tagline": "Hard cuts to whoever talks, the listener's reaction after the strong lines, held pauses, bold 1-3 word captions with one red keyword.",
    "layout": "full", "caption": {"mode": "group", "words": 3, "upper": True, "y": 1090, "anim": "pop"},
    "hook": "intro", "hook_dur": 2.8, "hook_anim": "snap", "punch": False, "progress": False, "flash": False,
    "sfx": {"start": None, "broll": None, "split": None},
    "music": None, "end_pad": 0.45, "keep_pauses": True, "punch_end": 1.12, "react_punch": 1.15,
    "checks": {"face_end": 0}, "seam_cap_top": 905, "subline_dy": 118,
    "faces": [("RBlack", "Montserrat-Black.ttf", "900"), ("CSub", "Montserrat-ExtraBold.ttf", "800")],
    "css": """
.cap{position:absolute;left:60px;right:60px;text-align:center}
.cg{position:absolute;left:0;right:0;top:0;font-family:'RBlack';font-size:80px;line-height:1.06;color:#fff;letter-spacing:-.005em;
  -webkit-text-stroke:12px #000;paint-order:stroke fill;text-shadow:0 8px 22px rgba(0,0,0,.6)}
.cw{display:inline-block;margin:0 .1em}
.cw.em{color:#FF3B30}
.hook{position:absolute;left:60px;right:60px;top:1300px;text-align:center;transform-origin:50% 40%}
.hook span{display:inline-block;font-family:'RBlack';font-size:86px;line-height:1.04;color:#fff;text-transform:uppercase;
  -webkit-text-stroke:12px #000;paint-order:stroke fill;text-shadow:0 10px 26px rgba(0,0,0,.65)}
.hook em{font-style:normal;color:#FF3B30}.hook b{font-weight:900;color:#FFE14D}
.subl{font-size:48px;color:#FFE14D;left:70px;right:70px}
.endc{position:absolute;inset:0;background:#0b0b0d;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.endc b{font-family:'RBlack';font-size:120px;color:#fff;line-height:1}.endc span{margin-top:24px;font-family:'CSub';font-size:42px;color:#FF3B30;letter-spacing:.06em}
""",
    "css_wide": """
.cap{left:200px;right:200px}.cg{font-size:74px}
.hook{top:70px}.hook span{font-size:72px}
""",
}

STYLES = {"pop": POP, "karaoke": KARAOKE, "podpro": PODPRO, "newsframe": NEWSFRAME, "visualpod": VISUALPOD, "reactcut": REACTCUT}

# ================================================================ STREAM STYLES (research/stream_clips/LESSONS.md section 2)
# Rebuilt from 13 viral stream shorts with our own fonts, colours and sounds. "layout": "stream" -> studio/streamclips.build_stream.
# Fonts: library/fonts (Anton cap height 0.859 em -> 104 px = 89 px caps; Poppins 0.709 em -> 66 px = 47 px; Archivo Black 0.688 em).
STREAM_CREW = {
    "name": "Crew Colors", "niche": "Stream clips · IRL / crew moments (10-20 s)", "length": "10-20 s", "aspect": "9:16",
    "tagline": "One moment, raw stream sound. Every voice has its own caption colour, *LABELS* for laughs and silent actions, "
               "group shots in a window on their own blur.",
    "when": "One IRL / crew moment: an offer and a refusal, a test and a verdict, 3 attempts at a challenge, a price discovery, a "
            "language mix-up. 2-5 voices, the joke works on mute.",
    "layout": "stream", "canvas": [1080, 1920],
    "frame_rules": {"single": "close", "wide": "window", "open_ok": ["window"]},
    "window": {"y": None, "h": 1030, "blur": 30, "dim": -0.05},
    "track": True,
    "caption": {"mode": "group", "words": 2, "upper": True, "y": 960, "size": 104, "side": 40, "anim": "pop3", "pop": [0.95, 1.10, 0.10],
                "speaker_colors": ["#FFFFFF", "#FFF200", "#4FF0F0", "#3CF07A", "#FF4FD8"], "hold_last": 1.9, "em_digits": False},
    "labels": {"size": 104, "typed_cps": 0, "color": "actor", "stars": True, "pos": "caption", "top_y": 400},
    "hook": "none", "punch": False, "jump_punch": 1.09, "progress": False, "flash": False,
    "sfx": {"start": None, "broll": None, "split": None},
    "music": None, "sound": "raw", "loudness": -13, "payoff": "none",
    "censor": {"text": True, "audio": "none"},
    "end_pad": 0.2, "keep_pauses": True, "gap": 0.5, "gap_energy": True,
    "checks": {"length": [9, 20], "face_end": 0, "window_max": 30, "dips_max": 2, "first_caption": 0.1},
    "faces": [("SCrew", "Anton-Regular.ttf", "400")],
    "css": """
.cap{position:absolute;left:40px;right:40px;top:0;bottom:0;text-align:center}
.scap .cgi{font-family:'SCrew';font-size:104px;line-height:1;color:#fff;letter-spacing:.01em;-webkit-text-stroke:12px #000;paint-order:stroke fill;
  text-shadow:0 6px 18px rgba(0,0,0,.55)}
.scap .cw{display:inline-block;margin:0 .08em}
.scap .lab .cgi{color:var(--k)}
""",
    "variants": {
        "onetake": {"name": "One take", "desc": "One continuous take in a 4:5 window on its own blur, pushed in x1.27 over the first second, "
                                                "no jump cuts (the silent beat stays), one sub-bass boom on the punchline (set the short's \"payoff\").",
                    "set": {"frame_rules": {"single": "window", "wide": "window", "open_ok": ["window"]}, "window": {"h": 1350},
                            "open_zoom": {"to": 1.27, "dur": 1.0}, "gap": 30.0, "gap_energy": False, "jump_punch": 0, "track": False, "payoff": "boom",
                            "checks": {"window_max": 101}}},
        "blurfill": {"name": "Square attempts", "desc": "Attempts and group moments in a square window on its own blur, reactions in a "
                                                        "full close-up; labels above the head during an attempt (label \"pos\": \"top\").",
                     "set": {"window": {"h": 1080}}},
        "boom": {"name": "Payoff boom", "desc": "One sub-bass impact 0.3 s after the punchline (the short's \"payoff\" time), nothing else.",
                 "set": {"payoff": "boom"}},
        "drop": {"name": "Bass drop", "desc": "A quiet generated bed from frame 0 whose bass drop lands on the success (the short's \"payoff\").",
                 "set": {"payoff": "drop"}},
    },
}

STREAM_SITCOM = {
    "name": "Neon Sitcom", "niche": "Stream clips · IRL / home-stream stories with chapters (45-60 s)", "length": "45-60 s", "aspect": "3:4",
    "tagline": "The stream turned into a sitcom: glowing word-by-word captions, typed *stage directions*, colour flashes on every turn, "
               "a verdict card at the end.",
    "when": "A 45-60 s arc from one stream session (setup -> escalation -> turn -> payoff -> reaction -> verdict): a prank, a guest "
            "walking in, a secret plan with chat, a date, calm vs panic. Needs 3-5 strong beats within ~10 minutes.",
    "layout": "stream", "canvas": [1080, 1440], "fps": 60,
    "frame_rules": {"single": "close", "wide": "full", "open_ok": ["full", "window"]},
    "window": {"h": 1020, "blur": 30, "dim": -0.08},
    "track": True,
    "caption": {"mode": "group", "words": 4, "upper": True, "y": 720, "size": 66, "side": 70, "y_mode": "chest", "avoid_faces": True,
                "anim": "none", "build": True, "word_in": 0.08, "rule": "keyword",
                "palette": ["#FFE14A", "#3CF07A", "#FF3355", "#33E6F2", "#E040FB", "#FF9A1F"], "glow": True, "em_digits": True},
    "labels": {"size": 64, "typed_cps": 18, "color": "mood", "stars": True, "pos": "caption", "top_y": 170, "verdict_color": "#FFE14A"},
    "hook": "none", "punch": False, "progress": False, "flash": False, "auto_push": {"min": 4.0, "to": 1.08},
    "sfx": {"start": None, "broll": None, "split": None},
    "music": None,
    "sound_note": "Neon Sitcom: ONE bed (hype, ~83-108 bpm, bass-heavy), start it -8 dB under the voice and tune by ear (references "
                  "0-2 dB under); a drop-out of 0.7-3 s right before the payoff line; risers into reveals (max 1 per 20 s); a low boom on "
                  "every colour wash, a glitch crackle on glitch_bw, an impact on the emoji slam; one SFX family, no meme voices.",
    "sound_bed": {"db": -8, "stop_before_payoff": 1.5, "mood": "hype bass driving"},   # sounddesign brief / auto: the bed level under the voice
    "end": "verdict", "end_hold": 2.5,
    "keep_pauses": True, "gap": 1.5, "gap_energy": True,
    "censor": {"text": True, "audio": "none"},
    "checks": {"length": [40, 62], "face_end": 0, "labels": [4, 6], "cover_silence": True},
    "faces": [("SSit", "Poppins-ExtraBold.ttf", "800"), ("SSitI", "Poppins-ExtraBoldItalic.ttf", "800")],
    "css": """
.cap{position:absolute;left:70px;right:70px;top:0;bottom:0;text-align:center}
.scap .cgi{font-family:'SSit';font-size:66px;line-height:1.12;color:#fff;letter-spacing:.04em;text-shadow:0 3px 6px rgba(0,0,0,.85),0 0 2px rgba(0,0,0,.9)}
.scap .cw{display:inline-block;margin:0 .1em}
.scap .cw.k{color:var(--k);text-shadow:0 0 12px var(--k),0 0 28px color-mix(in srgb,var(--k) 55%,transparent),0 3px 6px rgba(0,0,0,.85)}
.scap .lab .cgi{font-family:'SSitI';font-size:64px;color:var(--k);text-shadow:0 0 14px var(--k),0 0 30px color-mix(in srgb,var(--k) 55%,transparent),0 3px 6px rgba(0,0,0,.9)}
.scap .verd .cgi{font-size:78px;line-height:1.1;text-shadow:0 0 4px rgba(0,0,0,.95),0 4px 18px rgba(0,0,0,.9),0 0 14px var(--k),
  0 0 30px color-mix(in srgb,var(--k) 55%,transparent)}
""",
    "variants": {
        "wholesome": {"name": "Wholesome", "desc": "A soft melodic bed about 7 dB under the voice (the wholesome reference); green washes.",
                      "set": {"sound_note": "Neon Sitcom (wholesome): ONE soft melodic bed ~7 dB under the voice, no hype drums; a short drop-out "
                                            "before the payoff; soft booms on the washes; one SFX family.",
                              "sound_bed": {"db": -7, "stop_before_payoff": 1.2, "mood": "soft melodic warm"},
                              "labels": {"verdict_color": "#3CF07A"}}},
    },
}

STREAM_LADDER = {
    "name": "Score Ladder", "niche": "Stream recap · the same bit across several of your streams, smallest number to biggest (40-50 s)",
    "length": "40-50 s", "aspect": "3:4", "needs": "3-5 streams with the same bit (smallest number first), or tell Claude the numbers",
    "tagline": "A live counter climbs from chapter to chapter; each chapter ends on a zoom to the number with a one-word rating; it opens "
               "on the flop and ends on the record.",
    "when": "The SAME bit across 3-5 of the member's streams (a greeting, a challenge, a stunt), ordered by a real number that rises: "
            "viewers, crowd size, donations, attempts. Opens on the flop.",
    "layout": "stream", "canvas": [1080, 1440], "fps": 60,
    "frame_rules": {"single": "close", "wide": "full", "open_ok": ["full", "window"]}, "track": True,
    "window": {"h": 1020, "blur": 30, "dim": -0.08},
    "caption": {"mode": "group", "words": 3, "upper": True, "y": 720, "size": 80, "side": 60, "anim": "none", "build": True, "word_in": 0.06,
                "rule": "rotate", "palette": ["#FFE14A", "#FF3FD8", "#FF3355", "#9BFF3C", "#33E6F2"], "glow": True},
    "labels": {"size": 80, "typed_cps": 0, "color": "rotate", "stars": True, "pos": "caption", "top_y": 300},
    "hook": "none", "punch": False, "progress": False, "music": None,
    "sound_note": "Score Ladder: a phonk-style bass bed (an 808 sub around 42 Hz; library or generated, never a copyrighted track) ~-6 dB "
                  "under the voice; bass hardest on the flop and the crowd reveals; the beat cuts out under the payoff (the call and the "
                  "crowd's answer) and drops back on the ending stamp; glitch on dips, impact on zoom landings, swoosh on burns, boom on the stamp.",
    "sound_bed": {"db": -6, "stop_before_payoff": 2.0, "mood": "dark bass driving"},
    "end": "hold", "end_hold": 1.3, "end_grade": "dark", "end_emoji": "💀", "density_merge": 2.0,
    "keep_pauses": True, "gap": 0.6, "gap_energy": True,
    "censor": {"text": True, "audio": "none"},
    "checks": {"length": [38, 52]},
    "faces": [("SLad", "Montserrat-ExtraBold.ttf", "800")],
    "css": """
.cap{position:absolute;left:60px;right:60px;top:0;bottom:0;text-align:center}
.scap .cgi{font-family:'SLad';font-size:80px;line-height:1.08;color:#fff;letter-spacing:.03em;-webkit-text-stroke:5px rgba(0,0,0,.85);paint-order:stroke fill;
  text-shadow:0 4px 10px rgba(0,0,0,.8)}
.scap .cw{display:inline-block;margin:0 .1em}
.scap .cw.k{color:var(--k);text-shadow:0 0 14px var(--k),0 0 30px color-mix(in srgb,var(--k) 50%,transparent),0 4px 10px rgba(0,0,0,.8)}
.scap .lab .cgi{color:var(--k);text-shadow:0 0 14px var(--k),0 4px 10px rgba(0,0,0,.8)}
""",
    "variants": {},
}

STREAM_TALK = {
    "name": "Neon Talk", "niche": "Stream clips · just-chatting takes, debates, Q&A answers (25-35 s)", "length": "25-35 s", "aspect": "3:4",
    "tagline": "One glowing word at a time on the face, each word a new neon colour; every claim answered with footage; the music drops "
               "before the outrage line.",
    "when": "A just-chatting take, a debate between streamers or a Q&A answer - ONLY when the moment has a visual answer (b-roll that "
            "proves each claim, or a payoff montage). A flat monologue is the weakest reference.",
    "layout": "stream", "canvas": [1080, 1440],
    "frame_rules": {"single": "close", "wide": "close"}, "track": True,
    "caption": {"mode": "word", "words": 1, "upper": True, "y": 720, "size": 72, "side": 60, "anim": "squash", "hold_last": 0.6,
                "rule": "cycle", "palette": ["#F7A440", "#33E6F2", "#3CF07A", "#E040FB", "#FF3355", "#FFFFFF"], "glow": True},
    "labels": {"size": 72, "typed_cps": 0, "color": "#FFFFFF", "stars": True, "pos": "top", "top_y": 260},
    "hook": "none", "punch": False, "jump_punch": 1.2, "progress": False,
    "sfx": {"start": None, "broll": None, "split": None},
    "music": None, "loop": True, "end": "loop", "gap": 0.5,
    "sound_note": "Neon Talk: a low bed 15-18 dB under the voice, cut out 1 s before the outrage line, slamming back for a 2-4 s wordless "
                  "payoff montage cut on the beat (with a riser into it); a boom or slam on speaker changes, sparingly.",
    "sound_bed": {"db": -16, "stop_before_payoff": 1.0, "mood": "low tense pulse"},
    "censor": {"text": True, "audio": "none"},
    "checks": {"length": [22, 36], "broll_pct": [20, 45]},
    "faces": [("STalk", "ArchivoBlack-Regular.ttf", "400")],
    "css": """
.cap{position:absolute;left:60px;right:60px;top:0;bottom:0;text-align:center}
.scap .cgi{font-family:'STalk';font-size:72px;line-height:1.05;color:#fff;letter-spacing:.01em;text-shadow:0 3px 3px rgba(0,0,0,.8)}
.scap .cw{display:inline-block;margin:0 .08em}
.scap .cw.k{color:var(--k);text-shadow:0 0 12px var(--k),0 0 26px color-mix(in srgb,var(--k) 50%,transparent),0 3px 3px rgba(0,0,0,.8)}
.scap .lab .cgi{color:var(--k)}
""",
    "variants": {
        "meaning": {"name": "Meaning colours", "desc": "Colour = meaning: red = the problem / no, green = money / yes, yellow = the question.",
                    "set": {"caption": {"rule": "meaning"}}},
        "flash": {"name": "Flash talk", "desc": "A white flash on every 3rd jump cut + meaning colours (a Q&A answer; needs a number or a "
                                                "visual payoff - a flat monologue stays weak).",
                  "set": {"caption": {"rule": "meaning"}, "cut_flash": {"every": 3, "color": "#FFF4E8"}}},
    },
}

STREAM = {"stream_crew": STREAM_CREW, "stream_sitcom": STREAM_SITCOM, "stream_ladder": STREAM_LADDER, "stream_talk": STREAM_TALK}


def _clipper1():
    """Clipper 1 (studio/clipper1.py): two-tier captions with one glowing accent word + every Clipper 1 device as an fx type
    (clips.json fx {"type": "glass_counter", "a": .., "b": .., "to": 18450, "prefix": "$", "theme": "neon"} ...; "theme" per fx)"""
    from studio import clipper1
    return dict(clipper1.clip_style("neon"), end_pad=0.4)     # the button + 0.4 s, like every other clip style


# podcast guests wear white shirts / striped ties: the white lead line of the two-tier captions vanished on them -> a dark outline
PODCAST_CAP_CSS = {
    "clipper4": ".c4cap .c1l{-webkit-text-stroke:9px rgba(0,0,0,.92);paint-order:stroke fill;text-shadow:0 4px 16px rgba(0,0,0,.9)}"
                ".c4cap .c1b{filter:drop-shadow(0 0 2px #000) drop-shadow(0 0 3px #000) drop-shadow(0 0 16px var(--acg)) drop-shadow(0 4px 10px rgba(0,0,0,.8))}",
    "clipper6": ".c6lead{-webkit-text-stroke:7px rgba(0,0,0,.9);paint-order:stroke fill;text-shadow:0 3px 12px rgba(0,0,0,.9)}"
                ".c6glow{-webkit-text-stroke:6px rgba(10,12,40,.92);paint-order:stroke fill}",
    # white lead words on white shirts (2, 13, 15) and clipper12's big / companion words: a dark outline
    "clipper2": ".c2cap .c1l{-webkit-text-stroke:6px rgba(0,0,0,.88);paint-order:stroke fill;text-shadow:0 3px 14px rgba(0,0,0,.9)}",
    "clipper12": ".c12cap .c12b{-webkit-text-stroke:9px rgba(0,0,0,.9);paint-order:stroke fill}"
                 ".c12cap .c12s{-webkit-text-stroke:6px rgba(0,0,0,.9);paint-order:stroke fill;text-shadow:0 3px 14px rgba(0,0,0,.9)}",
    "clipper13": ".c13cap .c13l{-webkit-text-stroke:6px rgba(0,0,0,.9);paint-order:stroke fill}",
    "clipper15": ".c1cap .c15l{-webkit-text-stroke:6px rgba(0,0,0,.85);paint-order:stroke fill;text-shadow:0 3px 16px rgba(0,0,0,.85)}",
    # clipper11: its lilac theme draws DARK navy words (made for its light stage) - they vanished on a dark suit. On podcast footage it
    # uses its own "night" theme (CLIPPERS pod_theme: white words, violet accent - the module's "white on dark" rule) + a dark outline
    "clipper11": ".c11cap .c11w{-webkit-text-stroke:7px rgba(8,4,20,.9);paint-order:stroke fill;text-shadow:0 3px 14px rgba(0,0,0,.85)}",
}


def kit_style(modname, th, meta, cap_y=1330, music=None):
    """a facecam clipper style module (studio/clipperN.py with Kit / theme / captions_html / call / DEVICES / OVER_ONLY / CSS / FACES) as a
    Podcast Reaper clip style: its captions + every device as a clips.json fx type. ALWAYS the plain full frame (the speaker fills the
    screen): the Kit has no facecam.json "show" here, so the reference's portfolio framing (raw / edited cards, labels, handle) never draws.
    Devices that hide the captions themselves (K.hide_caps) do it on the podcast page too. cap_y 1330 (chest): podcast close-ups frame
    the head bigger than a facecam recording - at 1080 the captions sat on the chin."""
    import importlib
    M = importlib.import_module("studio." + modname)
    T = M.theme(th)
    M.Kit(None, th)                         # sets the module CSS for the plain full-frame layout
    css = M.CSS + "#root{--grade:%s}#v{filter:var(--grade)}" % T.get("grade", "none") + PODCAST_CAP_CSS.get(modname, "")

    from studio import clipper1 as C1
    n = 5 if modname == "clipper6" else 4

    def breaks_for(words, emph):
        """two-tier captions show the accent word UNDER the lead line: end every group ON its accent word so the lines still read in
        spoken order (it read "IT JUST WORK / WON'T" before)"""
        br = set()
        for _ in range(6):
            add = set()
            for g in C1.caption_groups(words, emph, sorted(br), n):
                ai = C1.pick_accent([C1.clean(words[i]["w"]) for i in g], emph)
                if ai is not None and ai < len(g) - 1:
                    add.add(round(words[g[ai] + 1]["s"], 3))
            if not add - br:
                break
            br |= add
        return sorted(br)

    def caps(words, emph, total, y):
        K = M.Kit(None, th, words)
        html = M.captions_html(K, words, emph, y=y, total=total, breaks=breaks_for(words, emph))
        return html, K.js

    def dev(name):
        def f(hf, t, dur, **prm):
            ctx = prm.pop("_ctx", {}) or {}
            K = M.Kit(hf, prm.pop("theme", None) or th, ctx.get("words"), sfx=ctx.get("sfx"), face="media/base.mp4", emph=ctx.get("emph"))
            K._track = 200 + int(t * 10)
            M.call(K, name, t, dur, dict(prm, **({"head": prm.get("head", False)} if not ctx.get("words") else {})))
            js = list(K.js) + [f'tl.set(".cap",{{opacity:0}},{a:.3f});tl.set(".cap",{{opacity:1}},{b:.3f});' for a, b in K.caps_off]
            return K.els, js
        return f
    return dict(meta, layout="full", caption={"mode": "group", "words": 4, "y": cap_y}, hook="none", punch=True, progress=False, flash=False,
                end_pad=0.4,                        # the button + 0.4 s (LESSONS: never 0.06 s after the last word - it clipped "brain.")
                music=music or {"bed_db": -22, "tail_db": -10, "fade_out": 1.0, "bpm": 104}, faces=M.FACES, css=css, captions_fn=caps,
                devices={k: dev(k) for k in M.DEVICES}, device_ctx=True,
                hide_captions_on=[k for k in M.DEVICES if k not in M.OVER_ONLY] + ["cards"])


# ALL 16 Clipper styles (studio/clipperN.py, docstring line 1 names each one) as podcast clip styles + the Head Cast Studio "Clipper
# styles" group (studio.facecam.styles() reads this table). theme = the look's default theme of the module; cap_y = the caption line on
# a podcast close-up (chest; styles designed with low captions keep them low); niche + tagline in plain words for the page.
CLIPPERS = {
    "clipper1": {"name": "Clipper 1", "theme": "neon",
                 "niche": "Talking-head shorts · business / coaching / tech / money",
                 "tagline": "Graphics act out every line (counters, buttons, typing bars, lists), two-tier captions with one glowing italic word, one accent colour."},
    "clipper2": {"name": "Clipper 2 · Clean Card", "theme": "frost",
                 "niche": "Podcast clips · product / design / calm premium talks",
                 "tagline": "Calm keynote look: teal-graded speaker, small clean words with the key word in a dark pill, giant words sliding across, soft blur whips."},
    "clipper3": {"name": "Clipper 3 · Showcase Ember", "theme": "ember",
                 "niche": "Podcast clips · creators / lifestyle / motivation",
                 "tagline": "Warm orange grade, small lowercase words + one big art-deco orange word, orange pills stacking on the words, warm title cards."},
    "clipper4": {"name": "Clipper 4 · Showcase Noir", "theme": "gold",
                 "niche": "Podcast clips · business / creators / bold takes",
                 "tagline": "Warm-graded speaker full frame, heavy uppercase captions with one yellow glowing word, glowing pills, arc stages, white flashes."},
    "clipper5": {"name": "Clipper 5 · Red Room", "theme": "red",
                 "niche": "Podcast clips · design / education / bold opinions",
                 "tagline": "Dark cinematic grade with a glowing red floor, stacked white phrases at the chest, red glass pills, quick cut-aways into a red-lit room."},
    "clipper6": {"name": "Clipper 6 · Glass Deck", "theme": "indigo",
                 "niche": "Podcast clips · tech / science / premium brands",
                 "tagline": "Small precise frosted-glass chips and counters on the speaker's chest, one glowing indigo caps word, lilac UI cut-aways."},
    "clipper7": {"name": "Clipper 7 · Sky Launch", "theme": "sky", "cap_y": 1380,
                 "niche": "Podcast clips · apps / startups / tech launches",
                 "tagline": "Bright and airy: sky-blue stages with clouds and sparkles, round bold words building one by one in a white pill, tidy app UI."},
    "clipper8": {"name": "Clipper 8 · Pastel Air", "theme": "sky",
                 "niche": "Podcast clips · SaaS / AI tools / wellness",
                 "tagline": "Soft pastel stages, light blue words typed into a frosted pill, glossy 3D tiles and floating glass cards, white bloom transitions."},
    "clipper9": {"name": "Clipper 9 · Ember Glass", "theme": "ember",
                 "niche": "Podcast clips · agencies / filmmakers / business",
                 "tagline": "Warm cinematic grade, the whole phrase on a frosted orange glass plaque, amber glow, orange light-flare wipes, dark glass dashboards."},
    "clipper10": {"name": "Clipper 10 · Morph Island", "theme": "tomato",
                  "niche": "Podcast clips · e-commerce / apps / how-it-works",
                  "tagline": "A black island pill on the chest that morphs from step to step (search, product, message, done) on one flat brand-colour stage."},
    "clipper11": {"name": "Clipper 11 · Lilac Pitch", "theme": "lilac", "pod_theme": "night", "cap_y": 1680,
                  "niche": "Podcast clips · agencies / designers / services",
                  "tagline": "Soft violet UI look: lowercase words blurring in one by one, glossy app cards panning by, violet ribbons, light rays behind pills."},
    "clipper12": {"name": "Clipper 12 · Amber Studio", "theme": "amber",
                  "niche": "Podcast clips · creators / editors / services",
                  "tagline": "Warm grade, ONE big amber word with a small companion word, a twinkling sparkle, iris and amber-sweep transitions."},
    "clipper13": {"name": "Clipper 13 · Gold Report", "theme": "gold",
                  "niche": "Podcast clips · money / real estate / investing",
                  "tagline": "Heavy caps with a gold-gradient punch line (red for bad news), glass labels and flags on the chest, map and document cut-aways."},
    "clipper14": {"name": "Clipper 14 · Mascot Pop", "theme": "lime", "cap_y": 1700,
                  "niche": "Podcast clips · learning / apps / light topics",
                  "tagline": "Bright and playful: our own lime mascot pops in from the side, words in a white chip with the key word in a lime pill."},
    "clipper15": {"name": "Clipper 15 · Midnight Pitch", "theme": "navy",
                  "niche": "Podcast clips · offers / coaching / creator business",
                  "tagline": "Navy stages with a blue glow, serif-italic + bold words mixed, big count-up numbers and pills on the face, zoom-blur cuts."},
    "clipper16": {"name": "Clipper 16 · UI Kit", "theme": "aurora", "cap_y": 1530,
                  "niche": "Podcast clips · product / tech / AI tools",
                  "tagline": "Clean product UI: white chips and a mesh-gradient accent built piece by piece, captions in a white chip with a gradient pill."},
}


def _kit(sid):
    """clipper2 ... clipper16 as podcast clip styles (kit_style: plain full frame, the module's captions + devices, its default theme;
    "pod_theme" = the theme used on podcast footage when the default one is made for a light stage)"""
    c = CLIPPERS[sid]
    return kit_style(sid, c.get("pod_theme") or c["theme"], {"name": c["name"], "niche": c["niche"], "tagline": c["tagline"]},
                     cap_y=c.get("cap_y", 1330))


def _clipper4():
    """Clipper 4 = Showcase Noir (studio/clipper4.py): warm-graded speaker full frame, heavy uppercase captions with one yellow glowing
    word; fx = glow_pills / arc_stage / social_row / post_tiles + the clipper1 / clipper3 devices"""
    return _kit("clipper4")


def _clipper6():
    """Clipper 6 = Glass Deck (studio/clipper6.py): small precise frosted-glass UI on the speaker's chest, white lead line + one glowing
    indigo caps word; fx = glass_chips / tick_count / tag_word / glass_stat / photo_flip / views_pill / clock_card / select_text"""
    return _kit("clipper6")


LAZY = {"clipper1": _clipper1, "clipper4": _clipper4, "clipper6": _clipper6}
LAZY.update({k: (lambda k=k: _kit(k)) for k in CLIPPERS if k not in LAZY})
LAZY = {k: LAZY[k] for k in CLIPPERS}                    # clipper1 ... clipper16 in order


def _meta(sid):
    """a lazy clipper style's page entry without building it (importing 16 modules + their Kits only to list names was slow)"""
    c = CLIPPERS[sid]
    return {"id": sid, "name": c["name"], "niche": c["niche"], "tagline": c["tagline"], "group": "clipper",
            "number": int(sid[7:]), "theme": c["theme"], "aspects": ["9:16"]}


def get(sid):
    if ":" in sid:                                         # "stream_crew:onetake" = a stream style with one of its variants merged
        base, var = sid.split(":", 1)
        st = get(base)
        v = (st.get("variants") or {}).get(var)
        if not v:
            raise KeyError(f"unknown variant {var} of {base} (variants: {', '.join(st.get('variants') or {}) or 'none'})")
        from studio.streamclips import merge
        return dict(merge(st, v.get("set")), id=base, variant=var)
    if sid in STYLES:
        return dict(STYLES[sid], id=sid)
    if sid in STREAM:
        return dict(STREAM[sid], id=sid)
    if sid in LAZY:
        return dict(LAZY[sid](), id=sid)
    try:                                   # a reaped clipper style: user_styles/<id>/theme.py with CLIP = {...}
        from studio import user_styles as U
        mod = U._load(sid)
        if mod is not None and hasattr(mod, "CLIP"):
            return dict(mod.CLIP, id=sid, user=True)
    except Exception as e:
        print("[clipstyles]", e)
    raise KeyError(f"unknown clip style {sid}")


def available():
    """every clip style the page lists: built-in (group "builtin"), the 16 Clipper styles (group "clipper", metadata only - get() builds
    one when a request uses it), then the member's finished reaped clipper styles (group "user", "user": True)"""
    out = [dict(v, id=k, group="builtin") for k, v in STYLES.items()] + [_meta(k) for k in CLIPPERS]
    out += [dict(v, id=k, group="stream", variants=[{"id": vk, "name": vv.get("name", vk), "desc": vv.get("desc", "")}
                                                     for vk, vv in (v.get("variants") or {}).items()]) for k, v in STREAM.items()]
    try:
        from studio import user_styles as U
        for r in U.requests():
            if r.get("id") in STREAM or r.get("id") in STYLES:     # an old member style named like a built-in (made before ids were
                continue                                         # reserved): get() resolves to the built-in - never list it twice
            if r.get("status") == "ready" and r.get("format") == "short" and not r.get("headcast") and not r.get("hidden"):
                try:
                    out.append(dict(get(r["id"]), group="user"))
                except KeyError:
                    pass
    except Exception as e:
        print("[clipstyles]", e)
    return out
