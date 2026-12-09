# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""STREAM CLIPS engine for the Podcast Reaper "Stream" sub-tab (build spec: research/stream_clips/LESSONS.md, 13 viral stream shorts).
studio/clipper.py routes every short whose clip style has "layout": "stream" (studio/clipstyles.py STREAM: stream_crew, stream_sitcom,
stream_ladder, stream_talk + variants "stream_crew:onetake" ...) to build_stream() below; every other style keeps clipper's own path
unchanged (old clips.json files build exactly as before). The references are other creators' clips: never their footage, audio, caption
text, logos, @handles, channel or streamer names - every look here is rebuilt with our own fonts, colours, sounds and code.

Commands (all through studio.clipper):
  python -m studio.clipper streamhooks <slug> [--window a-b] [--top 20] [--tagger]   stream MOMENT PICKING (LESSONS 3): loudness spikes,
        crowd / laugh bursts, the held breath before a payoff, chat rate + emotes + "clip it", turns, numbers, repeats, faces / motion,
        alerts / sponsor reads / BRB / music-only stretches excluded or scored down -> cut-in / cut-out / type / style per candidate
        + projects/<slug>/moments.json. Works on audio alone. It scans podcast.* as soon as it exists (FILE seconds = what words.json /
        faces.json / clips.json segments use; chat.json is shifted by window.json vod_a); stream_audio.* (an audio-first download, VOD
        seconds) only while there is no video yet - then it prints the `app.podcast fetch <slug> --window a-b` to run. moments.json keeps
        both clocks: t / in / out (the scanned file) + vod_t / vod_in / vod_out. Single moments are held to 10-20 s; FACE = a new big face
        away from a camera cut, MOTION only on a single-camera stream (> 3 cuts / min = multi-camera: off); story chains share >= 2 words.
        a-b = seconds or h:mm:ss, in the scanned file's own time.
  python -m studio.clipper ingest <slug> --stream      stream transcription: Demucs two-stem vocals -> WhisperX SMALL with VAD 0.25 / 0.15
        (crowd / store audio: the base model on the full mix hallucinates). Free RAM >= 3 GB is checked first; Demucs runs in 10-minute
        parts (~1.5 GB, not 6-7 GB per hour). Writes vocals.wav (+ vocals.json: which podcast.* it belongs to and whether Demucs made it -
        a new window / compile separates again) used by the voice-energy gap detection + words.json ("model": "small-vocals"). No Demucs
        installed: a plain-words message and the full mix stands in (python -m studio.voices setup installs it); the next ingest --stream
        with Demucs separates it then (and transcribes again), and makes the strip_mix.wav "remove the music" needs when it is missing.
  python -m studio.clipper chat <slug> <file>          import a chat log (YouTube live_chat.json(l), Twitch rechat / TwitchDownloader json,
        a "[h:mm:ss] name: message" text or CSV) -> projects/<slug>/chat.json (VOD seconds); used by streamhooks + the chat fx
  python -m studio.clipper compile <slug> <file>:<a>-<b> [<file>:<a>-<b> ...]   SCORE LADDER sources: the chosen window of each stream
        (smallest number first) concatenated frame-exact into projects/<slug>/podcast.mp4 (one size / fps) + chapters.json (each window's
        file + offsets). The member's own main stream is moved ONCE to stream_main.<ext> ("podcast.mp4:a-b" in a later compile = that
        file; never overwritten); the old analysis moves aside (*.before_compile, then *.prev); then ingest --stream / faces as usual
  transcript flags a 1-3-word phrase said >= 4 times back to back, or >= 6 times within 10 s, as "UNRELIABLE (hallucination?)"
        (WhisperX on crowd audio: "free pants" x8, "get him" x60); a list ("thank you to A, thank you to B") or a count is not flagged.

STYLE KEYS (a clipstyles dict with "layout": "stream"; every key optional, defaults in brackets):
  canvas [1080, 1920]   output size: [1080, 1440] = 3:4 (sitcom / ladder / talk - 7 of 13 references are 3:4 uploads)
  fps 30                60 = 60 fps pieces + HyperFrames --fps 60 (~2x render time); a source under ~47 fps stays at 30 (no duplicates)
  frame_rules {"single": "close", "wide": "window", "open_ok": [...]}   the frame of a piece when the short gives no "frames": a single
                        face -> "single", a group / two-shot / wide table -> "wide"; open_ok = frames a clip may OPEN on without the warning
  window {"y": None, "h": 1030, "blur": 30, "dim": -0.05}   the near-square WINDOW ON ITS OWN BLUR: a sharp crop scaled to canvas-width
                        x h at y (None = centred: 445 on 1920), over the same piece enlarged + boxblur, no border / radius / shadow
  track False           True = a moving face-tracked close crop (handheld IRL): faces.json centres smoothed, 8 % dead zone, max pan 0.6
                        crop widths / s, restarts at every source cut (pieces are split there); lead room + name banners as in clipper
  caption {...}         mode group | word, words N, upper, y (centre line px), anim "pop3" (pop [from, peak, settle_s]: 95 -> 110 -> 100 %)
                        | "build" (words appear one by one and stay; word_in s) | "squash" (scaleY .4 -> 1 in 0.08 s) | "pop" | "none";
                        build True = word-by-word with any anim; hold_last (s a caption stays after its last word, never into the next
                        one; default 1.2); em_digits (False = digits are not key words); speaker_colors [A first ...] = every word in its
                        speaker's colour (cast); rule "keyword" (ONE key word per caption: an emph word, else a figure, else the longest
                        word, in the next palette colour) | "cycle" (word i = palette[i % n]) | "rotate" (caption g = palette[g % n]) |
                        "meaning" (red = no / problem, green = money / yes / win, yellow = the question / key verb; emph "word:red" tags);
                        palette; glow (key words glow in their own colour); y_mode "center" | "chest" (the speaker's face bottom + 0.6 face
                        heights, 45-70 % of the canvas); avoid_faces (a caption band over a face moves to the larger free side)
  labels {...}          the STAGE-DIRECTION look: font (face family), size, typed_cps (0 = hard replace with the caption pop, 18 = typed),
                        color "actor" (cast colour of "who") | "mood" | "rotate" | hex, stars (wrap in *...*), pos "caption" | "top",
                        top_y (y of pos "top"; default 21 % of the canvas), verdict_color (the end card; default yellow, wholesome green)
  jump_punch 1.09       a jump cut INSIDE one camera shot (a pause removed, same frame) alternates the scale 1.0 / value (never on a
                        frame change, never every piece like the old "punch")
  auto_push {"min": 4, "to": 1.08}   a slow push-in on every piece longer than min s (sitcom)
  open_zoom {"to": 1.27, "dur": 1.0}  a push-in over the first dur s that stays (the one-take variant)
  cut_flash {"every": 3, "color": "#FFF4E8"}   a white flash on every Nth cut (the flash-talk variant)
  sound "raw"           no music, no SFX on cuts: the stream's own audio, mastered to "loudness" (default -16 when the key is missing;
                        crew -13); clip.json "sound": "raw" = the sound agent is SKIPPED for this clip (the sound-design skill's exception)
  sound_note "..."      a line for the sound agent's brief (clip.json "sound_note"): sitcom "ONE bed -8 dB under the voice ..."
  sound_bed {"db": -8, "stop_before_payoff": 1.5, "mood": "..."}   the bed level UNDER THE VOICE for sounddesign brief / auto (clip.json;
                        the house -20..-25 dB does not apply) + the drop-out before the short's payoff; every sfx of a stream clip (payoff
                        boom, glitch / burn sounds) is mixed into the clip's own master (mix.m4a), never laid over it
  payoff "none" | "boom" | "drop"   boom = one sub-bass impact 0.3 s after the short's "payoff" time, nothing else; drop = a quiet
                        generated bed from frame 0 whose bass drop lands on the payoff (the only crew case with music)
  censor {"text": True, "audio": "none" | "mute" | "beep"}   text: swears spelled F**K / SH*T in captions (+ the short's "censor" words);
                        audio mute = silence over the word +-0.03 s, beep = a 1 kHz tone at -12 dBFS. The member's rules win ("no
                        swearing" / "mute swears" -> mute, "beep swears" -> beep)
  gap 0.6, gap_energy False   pauses longer than gap are cut; gap_energy True = a pause is cut only where the VOICE energy (vocals.wav
                        when ingest --stream made it, else the mix) stays under its 30th percentile: words WhisperX missed are never cut
  end "fade" | "loop" | "verdict" | "hold", end_hold s   hold = the last frame frozen for end_hold s (end_grade "dark" = desaturated
                        dark grade + blur-in on it, end_emoji slams on it, hard end); verdict = hold + the short's "verdict" typed on it
                        (our own punch line) + ONE emoji slam + a vignette + a fade to black over the last 0.8 s
  checks {"length": [9, 20], "window_max": 30, "dips_max": 2, "labels": [4, 6], "broll_pct": [lo, hi]}   the [lessons] line
  density_merge 2.0     graphic fx closer than this count as ONE device for the density guard (the ladder's dip + ellipse + burn turn)
  variants {"id": {"name", "desc", "set": {...}}}   clipstyles.get("stream_crew:onetake") merges "set" (a short's "variant" too)

SHORT KEYS (clips.json short; all optional):
  "frames": [[a, b, kind], [a, b, kind, {opts}], ...]   source seconds; kind close | window | full | fit | stack | cam | game. opts:
        "box" [x, y, w, h] (source px: the region to show - cam = the facecam box, game = the game area), "x" (0-1 crop centre),
        "zoom" (1.0-1.4 tighter crop), "care": false (no name-banner blur: wall lettering / signs set it off), "lead": false (no lead
        room), "blur": regions blurred in the source (a name tag, a badge, a screen with private info): [x, y, w, h] still, or
        {"w", "h", "keys": [[src_s, cx, cy], ...]} following a moving chest / object; stack: "top" / "bottom" boxes, "ratio" (top
        share, 0.5), "divider" {"h": 8, "color": "#FFFFFF"} (both halves from the SAME source time). An "x" given by hand (0 included) = no lead room, no banner blur, no tracking. Missing = the style's
        frame_rules (the build prints every piece's frame): a piece where faces.json sees NO face over 4.5 % of the width is "wide"
        (a stage / hall / crowd shot never becomes a close crop of empty screen).
  "speakers": [[a, b, "B"], ...]   who speaks (source s); everything else is "A" (the streamer, always first / white in crew)
  "lines": [{"a", "b", "text": "WAIT, HOW MUCH?", "who": "B"}]   hand-timed caption lines REPLACING the WhisperX words in [a, b],
        spread over the voice-energy blobs there (crowd audio: WhisperX misses lines and invents others). They also count as speech for
        the pause cutting.
  "labels": [{"a", "b", "text": "LAUGHS", "who": "B", "pos": "top", "mood": "shock", "color": "#hex"}]   stage directions in the
        caption layer: they REPLACE the speech captions while they show; never counted as graphics by the density guard. Their span
        counts as SPEECH for the pause cutting: a label after the last word (the roar), before the first one (a typed premise) or over
        a pause keeps that moment in the clip (a segment end / start no longer snaps past it). [lessons] warns when a label stays
        < 0.6 s after its last typed letter.
  "verdict": {"text": "...", "emoji": "😂", "color": "#FF3355"}   the sitcom end card (end "verdict"); ladder: {"emoji": "💀"} on the hold
  "censor": ["word", ...], "payoff": src_s (the punchline / success: the boom lands 0.3 s after it, the drop ON it; "payoff_type": "boom" |
        "drop" overrides the style / variant), "variant": "onetake", "gap", "keep_pauses", "loop", "end_pad", "fix", "music": "gen" (+
        "music_opts" {"bed_db", "stops": [[src_s, secs]]}), "head" / "tail" (outside footage, as clipper), "end_emoji"
  file-level "strip_music": true (or the request's strip_music): the clip sound comes from strip_mix.wav (Demucs vocals + the rest at
        -13 dB, made by ingest --stream) - songs the stream played drop, and so does the room sound (best effort, the page says so)
  file-level "cast": {"A": {"label": "YOU", "color": "#FFFFFF"}, "B": {...}}   (app.podcast show prints the member's cast)

FX TYPES (source seconds a / b like every fx; "a": "end" = on the end hold; "b": "end" = through the end hold):
  zoom      {"a", "b", "to": 2.2, "ramp": 0.57, "x", "y", "ease": "power2.out", "out": 0.2}   ramps #stage (the footage + "on_stage"
            fx: counter, scribble, badge ...) onto x / y (output px; omitted = the biggest face at a); back at b (eased over "out").
            Camera motion, not a graphic, for the density guard.
  dip       {"a", "color": "#fff", "in": 0.25, "out": 0.15}   a fade to the colour and out, centred on a (crew: max 2, before a refusal)
  glitch_bw {"a", "bars": 5, "frames": 3, "bw": 0.35}   white streak bars for 3 frames, then B&W for bw s (+ glitch SFX)
  grade     {"a", "b", "mode": "bw" | "sepia" | "dark"}   a CSS grade on the footage; broll fx take "grade" too (bw / sepia)
  sfx       {"a", "kind": "impact" | "file": "impact-low-boom.wav", "vol": 0.4}   one sound at a moment
  burn      {"a", "src": "library/fx/burn-03.mp4", "dur": 0.4}   a light-leak burn (screen blend) between chapters (+ swoosh)
  counter   {"a", "b", "keys": [[src_s, value], ...], "freeze": [[a, b]], "pos": "tr", "label": "LIVE", "step": 0.25, "fmt": "comma" | "k"}
            our own live badge (dot + accent word + number pill; never a platform's UI). Steps between keys (a reading), jumps on a
            chapter cut, holds inside freeze windows. THE MEMBER'S REAL NUMBERS ONLY - the build prints the keys.
  chat      {"a", "b", "from": src_s, "n": 8, "anon": true}   our own chat column over the dimmed footage from projects/<slug>/chat.json
            (messages around "from"); usernames become "viewer 1..n" unless the request allows names; links, e-mails, phone numbers,
            @handles and slurs are dropped
  + broll / react / split / photo_top / subline (clipper engine fx; react / split / photo_top only on a 9:16 canvas) and every
    studio/shortstyles + shortdevices device (emoji "in": "slam", tint, tag, badge, scribble, harrow, label, vtext ...): on a 3:4 canvas
    they sit inside the 1080x1440 picture. Device paths: "src_times": true = "path" / "spath" / "keys" times are SOURCE seconds.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, math, os, random, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import clipper as C                                     # noqa: E402
from studio.clipper import P, jl, run, esc                          # noqa: E402

# ================================================================ small helpers
STREAM_CSS = (
    ".scap{position:absolute;inset:0}.scap .cg{position:absolute;left:0;right:0;top:0;transform:translateY(-50%)}"
    ".scap .cgi{transform-origin:50% 55%}.scap .lc{opacity:0}"
    ".sdip{position:absolute;inset:0;opacity:0;z-index:29;pointer-events:none}"
    ".sglb{position:absolute;inset:0;z-index:29;mix-blend-mode:screen;opacity:0;pointer-events:none}.sglb i{position:absolute;left:0;right:0;background:#fff}"
    ".sburn{position:absolute;inset:0;z-index:28;mix-blend-mode:screen;pointer-events:none}"
    ".sburn video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}"
    ".sctr{position:absolute;display:flex;gap:10px;align-items:center;z-index:24;transform-origin:100% 0}"
    ".sctr .lv{display:flex;align-items:center;gap:10px;padding:11px 18px 10px;border-radius:999px;background:var(--ca,#FF2E4D);color:#fff;"
    "font-family:'SCnt';font-size:28px;line-height:1;letter-spacing:.08em;box-shadow:0 6px 18px rgba(0,0,0,.35)}"
    ".sctr .dot{width:13px;height:13px;border-radius:50%;background:#fff}"
    ".sctr .num{padding:11px 20px 10px;border-radius:999px;background:rgba(10,10,16,.84);color:#fff;font-family:'SCnt';font-size:32px;line-height:1;"
    "font-variant-numeric:tabular-nums;box-shadow:0 6px 18px rgba(0,0,0,.35)}"
    ".schd{position:absolute;inset:0;background:rgba(0,0,0,.42)}"
    ".schat{position:absolute;width:660px;display:flex;flex-direction:column;gap:12px}"
    ".schat .m{opacity:0;padding:14px 20px;border-radius:18px;background:rgba(14,14,22,.86);color:#fff;font-family:'SCnt';font-size:34px;line-height:1.2;"
    "box-shadow:0 8px 22px rgba(0,0,0,.4)}.schat .m b{margin-right:12px}"
    ".svign{position:absolute;inset:0;z-index:26;pointer-events:none;opacity:0;"
    "background:radial-gradient(ellipse at 50% 46%,rgba(0,0,0,0) 42%,rgba(0,0,0,.78) 100%)}")
ENGINE_FACES = [("SCnt", "Montserrat-ExtraBold.ttf", "800")]
MOODS = {"shock": "#FF3355", "danger": "#FF3355", "angry": "#FF3355", "red": "#FF3355", "success": "#3CF07A", "wholesome": "#3CF07A",
         "money": "#3CF07A", "green": "#3CF07A", "time": "#FFE14A", "neutral": "#FFE14A", "surprise": "#FFE14A", "yellow": "#FFE14A",
         "chaos": "#FF4FD8", "pink": "#FF4FD8", "skip": "#FF9A1F", "orange": "#FF9A1F", "cyan": "#33E6F2", "white": "#FFFFFF"}
NO_GFX = {"zoom", "grade", "sfx", "counter"}                    # camera motion / colour / sound / the live badge: not graphics (density)


def _even(v):
    return int(round(v / 2) * 2)


def canvas(st):
    cv = st.get("canvas") or [1080, 1920]
    return int(cv[0]), int(cv[1])


def fps_of(st, info):
    want = int(st.get("fps", 30) or 30)
    sf = float((info or {}).get("fps") or 30)
    if want > 30 and sf < 47:
        print(f"[stream] the source runs at {sf:.0f} fps: pieces stay at 30 fps (60 fps would only duplicate frames)")
        return 30
    return want


def enc(fps):
    a = list(C.ENC_ARGS); a[a.index("-r") + 1] = str(int(fps))
    return a


def hms(s):
    """'1:02:03' / '62:03' / '3723' / 3723 -> seconds"""
    if s is None or s == "":
        return None
    if isinstance(s, (int, float)):
        return float(s)
    p = [float(x) for x in str(s).strip().split(":")]
    v = 0.0
    for x in p:
        v = v * 60 + x
    return v


def fmt_t(s):
    s = max(0.0, float(s)); h = int(s // 3600); m = int(s % 3600 // 60)
    return f"{h}:{m:02d}:{s % 60:04.1f}" if h else f"{m}:{s % 60:04.1f}"


def free_ram_gb():
    try:
        if os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS(); m.dwLength = ctypes.sizeof(MS); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullAvailPhys / 1e9
        try:
            import psutil
            return psutil.virtual_memory().available / 1e9
        except ImportError:
            pass
        if os.path.exists("/proc/meminfo"):
            for ln in open("/proc/meminfo"):
                if ln.startswith("MemAvailable"):
                    return int(ln.split()[1]) / 1e6
        if sys.platform == "darwin":                      # macOS has no SC_AVPHYS_PAGES: vm_stat free + inactive + speculative pages
            out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
            ps = int((re.search(r"page size of (\d+)", out) or [0, 4096])[1])
            pages = sum(int(m) for k, m in re.findall(r"Pages (free|inactive|speculative):\s+(\d+)", out))
            if pages:
                return pages * ps / 1e9
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 1e9
    except Exception:
        return 99.0


def merge(base, over):
    """a style variant's "set" over the style: nested dicts (caption, labels, window, checks) merge one level deep"""
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = dict(out[k], **v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


# ================================================================ audio: loudness frames, voice blobs, voice energy
def audio_db(path, a=None, b=None, sr=8000, hop=0.1, chunk_s=60.0):
    """RMS in hop-s frames (dB re full scale) of a file's audio (8 kHz mono, streamed: a 6 h VOD never sits in RAM) -> numpy array"""
    import numpy as np
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{a:.3f}"] if a else []) + (["-t", f"{b - (a or 0):.3f}"] if b else []) + \
          ["-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    hn = int(sr * hop); out = []; rest = b""
    while True:
        buf = p.stdout.read(int(sr * chunk_s) * 2)
        if not buf:
            break
        buf = rest + buf; n = len(buf) // 2 // hn * hn
        x = np.frombuffer(buf[:n * 2], "<i2").astype(np.float32) / 32768.0; rest = buf[n * 2:]
        if n:
            out.append(10 * np.log10(np.mean(x.reshape(-1, hn) ** 2, axis=1) + 1e-10))
    p.wait()
    return np.concatenate(out) if out else np.zeros(0)


def win_db(db, k=5):
    """the RMS of k consecutive frames (0.5 s at 100 ms), centred, in dB"""
    import numpy as np
    if len(db) == 0:
        return db
    pw = 10 ** (db / 10)
    ker = np.ones(k) / k
    return 10 * np.log10(np.convolve(pw, ker, "same") + 1e-10)


def _voice_file(slug):
    v = P(slug, "vocals.wav")
    return v if os.path.exists(v) else C.source(slug)


def voice_blobs(slug, a, b, hop=0.05):
    """speech blobs in source [a, b]: runs where the voice energy is over its own floor (+6 dB over the 20th percentile), gaps < 0.15 s
    merged, >= 0.1 s long -> [(s, e)] (source s)"""
    import numpy as np
    db = audio_db(_voice_file(slug), a, b, hop=hop)
    if len(db) < 3:
        return [(a, b)]
    thr = max(np.percentile(db, 20) + 6, np.max(db) - 30)
    on = db > thr; runs, s0 = [], None
    for i, v in enumerate(list(on) + [False]):
        if v and s0 is None:
            s0 = i
        elif not v and s0 is not None:
            runs.append([s0, i]); s0 = None
    merged = []
    for r in runs:
        if merged and (r[0] - merged[-1][1]) * hop < 0.15:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    out = [(a + x * hop, a + y * hop) for x, y in merged if (y - x) * hop >= 0.1]
    return out or [(a, b)]


def spread(tokens, blobs):
    """hand-written caption tokens laid over the speech blobs, each token's share = its letters + 1 -> [(s, e)]"""
    total = sum(e - s for s, e in blobs) or 1e-3
    wts = [len(t) + 1 for t in tokens]; W = float(sum(wts)) or 1.0
    out, acc = [], 0.0

    def at(x):                                               # a position along the concatenated blobs -> source time
        for s, e in blobs:
            if x <= e - s + 1e-9:
                return s + x
            x -= e - s
        return blobs[-1][1]
    for w in wts:
        x0 = acc / W * total; acc += w; x1 = acc / W * total
        out.append((round(at(x0), 3), round(max(at(x1) - 0.02, at(x0) + 0.05), 3)))
    return out


# ================================================================ words: lines, speakers, censor
SWEAR_MASK = {"motherfucker": "motherf**ker", "bullshit": "bullsh*t", "asshole": "a**hole", "fuck": "f**k", "shit": "sh*t", "bitch": "b*tch",
              "dick": "d*ck", "pussy": "p**sy", "cunt": "c**t", "whore": "wh*re", "slut": "sl*t", "nigga": "n***a", "nigger": "n****r",
              "faggot": "f****t", "retard": "r****d", "fck": "f*k"}


def _mask_case(orig, mask):
    return "".join(m.upper() if o.isupper() else m for o, m in zip(orig, mask)) + mask[len(orig):]


SWEAR_OK = {"dickens", "dickensian", "dickinson", "dickson", "dickie", "dicky", "pussycat", "pussycats", "pussywillow", "shitake", "shiitake",
            "retardant", "retardants", "retardation", "scunthorpe"}     # names / words that only CONTAIN a swear
SWEAR_SUFFIX = r"(?:s|es|ed|er|ers|ing|ings|in|in'|y|ty|ie|ies|head|heads|face|hole|holes|ass|ery)?"
SWEAR_PREFIX = r"(?:mother|bull|horse|dip|chicken|dumb|jack|holy|ape|bat|batshit|dog)?"


def censor_word(w, extra=()):
    """'fucking' -> 'f**king', 'Shit!' -> 'Sh*t!'; extra = the short's own words (first + last letter kept). -> (text, masked?)
    WHOLE words only (a swear root + a common suffix / prefix: fucking, bullshit, motherfucker): Dickens, Scunthorpe, shiitake, pussycat
    or a fire retardant are never masked (nor muted / beeped)"""
    lw = w.lower()
    core = re.sub(r"[^\w']", "", lw)
    for root in sorted(SWEAR_MASK, key=len, reverse=True):
        m = re.search(r"(?<![a-z])" + SWEAR_PREFIX + "(" + re.escape(root) + ")" + SWEAR_SUFFIX + r"(?![a-z])", lw)
        if m and core.strip("'") not in SWEAR_OK:
            i = m.start(1)
            return w[:i] + _mask_case(w[i:i + len(root)], SWEAR_MASK[root]) + w[i + len(root):], True
    core = re.sub(r"[^\w']", "", lw)
    if core and core in extra and len(core) > 2:
        m = re.search(re.escape(core), lw)
        if m:
            i, j = m.span()
            return w[:i] + w[i] + "*" * (j - i - 2) + w[j - 1] + w[j:], True
    return w, False


def stream_words(slug, c, st):
    """the short's source words: clipper's fixed words, the "lines" swapped in, "who" set from "speakers", swears masked (text)"""
    W = C.fixed_words(slug, c)
    W = [dict(w) for w in W]
    lines = c.get("lines") or []
    if lines:
        W = [w for w in W if not any(float(l["a"]) - 0.02 <= w["s"] <= float(l["b"]) for l in lines)]
        for l in lines:
            toks = str(l.get("text", "")).split()
            if not toks:
                continue
            for t, (s, e) in zip(toks, spread(toks, voice_blobs(slug, float(l["a"]), float(l["b"])))):
                W.append({"w": t, "s": s, "e": e, "who": l.get("who"), "line": True})
        W.sort(key=lambda w: w["s"])
    spk = [(float(a), float(b), str(who)) for a, b, who in (c.get("speakers") or [])]
    for w in W:
        if not w.get("who"):
            w["who"] = next((who for a, b, who in spk if a - 0.05 <= (w["s"] + w["e"]) / 2 <= b + 0.05), "A")
    cz = st.get("censor") or {}
    extra = {re.sub(r"[^\w']", "", x.lower()) for x in c.get("censor") or []}
    _, text_on = rules_censor_text(_rules_txt(slug), cz.get("audio", "none"), bool(cz.get("text", False)))    # the member's rules win
    if text_on or extra:
        for w in W:
            t, m = censor_word(w["w"], extra)
            if m:
                w["w"] = t; w["masked"] = True
    return W


def cast_of(cj, c, st, words):
    """{who: {"label", "color"}}: clips.json "cast" first, then the style's speaker_colors in order of first appearance (A = the first
    colour: white for crew); speakers that only appear in labels get a colour too"""
    cast = {k: dict(v) for k, v in ((cj or {}).get("cast") or {}).items()}
    pal = list((st.get("caption") or {}).get("speaker_colors") or [])
    order = []
    for who in ["A"] + [w.get("who") for w in words] + [l.get("who") for l in c.get("labels") or []] + [s[2] for s in c.get("speakers") or []]:
        if who and who not in order:
            order.append(who)
    avail = [x for x in pal if x not in {v.get("color") for v in cast.values()}]
    for i, who in enumerate(order):
        cast.setdefault(who, {"label": who})
        if cast[who].get("color") or not pal:
            continue
        if who == "A" and pal[0] in avail:
            col = pal[0]
        else:
            col = next((x for x in avail if x != pal[0]), None) or pal[(i % (len(pal) - 1) + 1) if len(pal) > 1 else 0]
        if col in avail:
            avail.remove(col)
        cast[who]["color"] = col
    return cast


# ================================================================ pieces: pause cutting on word gaps AND voice energy
def stream_tighten(words, a, b, gap=0.6, pad=0.12, holds=None, end_pad=None, loop=False, energy=None):
    """clipper.tighten for stream audio: a pause between words longer than gap is cut, EXCEPT where the voice energy (energy = (t0, hop,
    dB array) over [a, b]) rises over its 30th percentile + 6 dB for > 0.25 s inside it (a line WhisperX missed under crowd noise):
    then only the quiet runs >= gap inside the pause are cut"""
    import numpy as np
    ws = [w for w in words if w["s"] >= a - 0.05 and w["e"] <= b + 0.05]
    if not ws:
        return [(a, b)]
    held = lambda p, n: any(h0 - 0.3 <= p and n <= h1 + 0.3 for h0, h1 in holds or [])
    cuts = []
    if energy is not None:
        t0, hop, db = energy
        thr = float(np.percentile(db, 30)) + 6 if len(db) else 0
    prev = ws[0]["e"]
    for w in ws[1:]:
        g = w["s"] - prev
        if g > gap and not held(prev, w["s"]):
            lo, hi = prev + pad, w["s"] - pad
            if energy is None or not len(energy[2]):
                cuts.append((lo, hi))
            else:
                i0, i1 = max(0, int((lo - t0) / hop)), min(len(db), int((hi - t0) / hop) + 1)
                seg = db[i0:i1]
                loud = float(np.sum(seg > thr)) * hop
                if loud <= 0.25:
                    cuts.append((lo, hi))
                else:                                      # speech the ASR missed: cut only the quiet runs inside
                    run_s = None
                    for j, v in enumerate(list(seg <= thr) + [False]):
                        if v and run_s is None:
                            run_s = j
                        elif not v and run_s is not None:
                            if (j - run_s) * hop >= gap:
                                cuts.append((t0 + (i0 + run_s) * hop + 0.05, t0 + (i0 + j) * hop - 0.05))
                            run_s = None
        elif g > gap and held(prev, w["s"]) and g > C.HOLD_MAX:
            cuts.append((prev + 3.0, w["s"] - 2.5))
        prev = max(prev, w["e"])
    s0 = max(a, ws[0]["s"] - pad)
    if loop:
        end = prev + 0.04
    elif end_pad is not None:
        nxt = next((w["s"] for w in words if w["s"] > prev + 0.01), prev + 9)
        end = max(prev + 0.1, min(prev + float(end_pad), nxt - 0.04))
    else:
        end = min(b, prev + pad + 0.1)
    out, cur = [], s0
    for lo, hi in sorted(cuts):
        if hi - lo < 0.15 or hi <= cur:
            continue
        out.append((cur, lo)); cur = hi
    out.append((cur, end))
    return [(round(x, 3), round(y, 3)) for x, y in out if y - x > 0.25]


def stream_pieces(slug, W, c, fc, st):
    """the kept source pieces of a stream short (gap = the short's "gap" / the style's "gap" / 0.6; voice-energy pauses when gap_energy)"""
    holds = [tuple(h) for h in (c.get("hold") or [])]
    kp = c.get("keep_pauses", st.get("keep_pauses", False))
    if isinstance(kp, list):
        holds += [tuple(h) for h in kp]
    gap = float(c.get("gap", st.get("gap", 0.6)))
    use_en = c.get("gap_energy", st.get("gap_energy", False))
    # a stage direction is a moment the clip SHOWS (the laugh, the roar, the silent head-shake, the typed premise before anyone speaks):
    # its span counts as speech for the pause cutting, so a label after the last word / before the first one / over a pause keeps it
    marks = [{"w": "", "s": float(l["a"]), "e": float(l["b"]), "label": True} for l in c.get("labels") or []
             if not l.get("verdict") and l.get("a") is not None and l.get("b") is not None and float(l["b"]) > float(l["a"])]
    cuts = _merge_cuts(fc.get("cuts") or [])
    out = []
    for i, (a, b) in enumerate(c["segments"]):
        last = i == len(c["segments"]) - 1
        hs = holds + (C.auto_holds(W, a, b) if kp is True else [])
        ep = c.get("end_pad", st.get("end_pad")) if last else None
        en = None
        if use_en:
            try:
                en = (a, 0.1, audio_db(_voice_file(slug), a, b, hop=0.1))
            except Exception as e:
                print(f"[stream] voice energy unavailable ({str(e)[:60]}): word gaps only")
        mk = [dict(m, s=max(m["s"], a), e=min(m["e"], b)) for m in marks if m["e"] > a + 0.05 and m["s"] < b - 0.05]
        Wm = sorted(W + mk, key=lambda w: w["s"]) if mk else W
        for x, y in stream_tighten(Wm, a, b, gap=gap, holds=hs, end_pad=ep, loop=bool(last and c.get("loop")), energy=en):
            for p, q in C.split_cuts(cuts, x, y):
                if q - p < 0.3 and any(p - 0.02 <= ct <= p + 0.02 for ct in cuts) and any(q - 0.02 <= ct <= q + 0.02 for ct in cuts):
                    print(f"[stream]   {p:.2f}-{q:.2f} dropped: a {q - p:.2f} s sliver between two camera cuts (a dissolve / flash)")
                    continue
                out.append((p, q))
    return out


def _merge_cuts(cuts, within=0.3):
    """scene cuts detected close together (a dissolve / flash makes 115.77, 115.78, 115.92) -> the first and the last of each cluster only,
    so split_cuts never makes 0.01-0.14 s pieces between them (the sliver is then dropped by stream_pieces)"""
    out, grp = [], []
    for t in sorted(float(x) for x in cuts):
        if grp and t - grp[-1] > within:
            out += [grp[0]] + ([grp[-1]] if grp[-1] - grp[0] > 0.02 else []); grp = []
        grp.append(t)
    if grp:
        out += [grp[0]] + ([grp[-1]] if grp[-1] - grp[0] > 0.02 else [])
    return out


# ================================================================ frames: close / window / full / fit / stack / cam / game
def _faces_in(fc, a, b, W):
    return [[f for f in fs if f[2] > W * 0.03] for t, fs in fc.get("samples", []) if a - 0.25 <= t <= b + 0.25]


def _group_span(fc, a, b, W):
    """median (left, right, top, bottom, cx, cy) of all faces in [a, b] (source px) or None"""
    ss = [fs for fs in _faces_in(fc, a, b, W) if fs]
    if not ss:
        return None
    med = lambda v: sorted(v)[len(v) // 2]
    L = med([min(f[0] for f in fs) for fs in ss]); R = med([max(f[0] + f[2] for f in fs) for fs in ss])
    T = med([min(f[1] for f in fs) for fs in ss]); B = med([max(f[1] + f[3] for f in fs) for fs in ss])
    return L, R, T, B, (L + R) / 2, (T + B) / 2


def frame_entry(c, a, b):
    m = (a + b) / 2
    for e in c.get("frames") or []:
        if float(e[0]) - 0.05 <= m <= float(e[1]) + 0.05:
            return str(e[2]), (e[3] if len(e) > 3 and isinstance(e[3], dict) else {})
    return None, {}


def decide_frame(slug, c, st, fc, info, a, b, src):
    """-> (kind, opts, auto?) for one piece: the short's "frames" entry, else the style's frame_rules on clipper.framing()"""
    k, o = frame_entry(c, a, b)
    if k:
        return k, o, False
    rules = st.get("frame_rules") or {"single": "close", "wide": "window"}
    W = info["w"]
    ss = [s[1] for s in fc.get("samples", []) if a - 0.25 <= s[0] <= b + 0.25]
    if ss and not any(f[2] > W * 0.045 for fs in ss for f in fs):
        # faces.json saw this piece but no face is big enough to crop on: a stage-wide / hall-wide / crowd shot (or an empty room).
        # clipper.framing() calls that "single" (a crop on the frame centre = a close-up of empty screen or crowd): it is WIDE here
        return rules.get("wide", "window"), {}, True
    fr = C.framing(fc, info, a, b, "full")
    kind = rules.get("single", "close") if fr["type"] == "single" else rules.get("wide", "window")
    return kind, {}, True


def _crop_wh(W, H, aspect):
    """the biggest crop of a W x H source with aspect w/h"""
    cw, ch = H * aspect, H
    if cw > W:
        cw, ch = W, W / aspect
    return cw, ch


def _track_keys(fc, a, b, W, cw, cx0, lead):
    """a moving crop: faces.json face centres in [a, b] nearest the tracked face, smoothed, 8 % dead zone, max pan 0.6 crop widths / s
    -> [(t_rel, crop_x0)] or None when the face hardly moves"""
    pts, cur = [], cx0
    for t, fs in fc.get("samples", []):
        if not (a - 0.3 <= t <= b + 0.3):
            continue
        cands = [f for f in fs if f[2] > W * 0.045]
        if not cands:
            continue
        f = min(cands, key=lambda f: abs(f[0] + f[2] / 2 - cur))
        x = f[0] + f[2] / 2
        if abs(x - cur) > cw * 0.6:                       # another person: not the one we follow
            continue
        cur = x; pts.append((max(0.0, t - a), x))
    if len(pts) < 2:
        return None
    sm = [pts[0]] + [(pts[i][0], (pts[i - 1][1] + pts[i][1] + pts[i + 1][1]) / 3) for i in range(1, len(pts) - 1)] + [pts[-1]]
    dz, vmax = 0.04 * cw, 0.6 * cw
    pos = cx0; keys = [(0.0, pos)]; tp = 0.0
    for t, x in sm:
        want = pos if abs(x - pos) <= dz else x - math.copysign(dz, x - pos)
        dt = max(t - tp, 1e-3)
        step = max(-vmax * dt, min(vmax * dt, want - pos))
        pos += step; tp = t; keys.append((round(t, 2), pos))
    if max(k[1] for k in keys) - min(k[1] for k in keys) < cw * 0.02:
        return None
    keys.append((round(b - a + 0.5, 2), keys[-1][1]))
    out = []
    for t, x in keys:
        x0 = min(max(x + lead - cw / 2, 0), W - cw)
        if not out or t > out[-1][0] + 1e-3:
            out.append((t, x0))
    simp = [out[0]]                                       # drop keys on a straight line (a still face = no key every 0.5 s)
    for i in range(1, len(out) - 1):
        (t0, x0), (t1, x1), (t2, x2) = simp[-1], out[i], out[i + 1]
        if abs(x0 + (x2 - x0) * (t1 - t0) / max(t2 - t0, 1e-6) - x1) > 1.0:
            simp.append(out[i])
    simp.append(out[-1])
    return simp


def _x_expr(keys):
    """piecewise-linear crop x expression of t (ffmpeg, single-quoted)"""
    e = f"{keys[-1][1]:.1f}"
    for (t0, x0), (t1, x1) in reversed(list(zip(keys, keys[1:]))):
        e = f"if(lt(t,{t1:.2f}),{x0:.1f}+({x1 - x0:.1f})*(t-{t0:.2f})/{max(t1 - t0, 0.01):.2f},{e})"
    return e


def _hand_blur(opts, a, W, H):
    """frames opt "blur": regions to blur in SOURCE px (a name tag, a badge, a screen with private info) - [x, y, w, h] (still) or
    {"w", "h", "keys": [[src_s, cx, cy], ...]} (a moving region: its centre follows the keys, linear in between) -> (graph, label)"""
    g, lab = "", "[0:v]"
    for j, r in enumerate(opts.get("blur") or []):
        if isinstance(r, dict):
            w, h = _even(r["w"]), _even(r["h"])
            ks = sorted((float(k[0]) - a, float(k[1]), float(k[2])) for k in r.get("keys") or [])
            if not ks:
                continue
            cl = lambda v, hi: min(max(v, 0), hi)
            xs = [(t, cl(x - w / 2, W - w)) for t, x, _ in ks]; ys = [(t, cl(y - h / 2, H - h)) for t, _, y in ks]
            if len(ks) == 1:
                xe, ye = f"{xs[0][1]:.0f}", f"{ys[0][1]:.0f}"
            else:
                xe, ye = f"'{_x_expr([(max(t, 0), v) for t, v in xs])}'", f"'{_x_expr([(max(t, 0), v) for t, v in ys])}'"
        else:
            x, y, w, h = [float(v) for v in r[:4]]
            w, h = _even(w), _even(h); xe, ye = f"{_even(min(max(x, 0), W - w))}", f"{_even(min(max(y, 0), H - h))}"
        rr = max(1, min(22, min(w, h) // 4 - 1))
        g += (f"{lab}split=2[hb{j}a][hb{j}b];[hb{j}b]crop={w}:{h}:{xe}:{ye},boxblur={rr}:3[hb{j}c];"
              f"[hb{j}a][hb{j}c]overlay=x={xe}:y={ye}[hb{j}];")
        lab = f"[hb{j}]"
    return g, lab


def _with_blur(vf, opts, a, W, H):
    """the piece's filtergraph with the hand-given blur regions applied to the source first"""
    g, lab = _hand_blur(opts, a, W, H)
    if not g:
        return vf
    n = vf.count("[0:v]")
    if n == 0:                                            # a plain chain: it reads the blurred label
        return g + lab + vf
    if n > 1:                                             # a graph that reads the source several times (stack): split the blurred one
        outs = [f"[hbs{i}]" for i in range(n)]
        g += f"{lab}split={n}{''.join(outs)};"
        for o in outs:
            vf = vf.replace("[0:v]", o, 1)
        return g + vf
    return g + vf.replace("[0:v]", lab, 1)


def stream_vf(slug, kind, opts, st, info, fc, a, b, src, CW, CH, fps, is_first=False):
    """-> (filtergraph, frame dict) for one piece (+ the frames entry's "blur" regions). Frame dict: kind + "map" [x0, y0, sx, sy, oy]
    = output = (src - (x0, y0)) * (sx, sy) + (0, oy) (captions find faces with it) + notes for the build print"""
    vf, fr, notes = _stream_vf(slug, kind, opts, st, info, fc, a, b, src, CW, CH, fps, is_first)
    if opts.get("blur"):
        vf = _with_blur(vf, opts, a, info["w"], info["h"])
        notes.append(f"{len(opts['blur'])} region(s) blurred by hand")
    return vf, fr, notes


def _stream_vf(slug, kind, opts, st, info, fc, a, b, src, CW, CH, fps, is_first=False):
    W, H = info["w"], info["h"]
    ws = st.get("window") or {}
    blur = int(ws.get("blur", 30)); dim = float(ws.get("dim", -0.05))
    span = _group_span(fc, a, b, W)
    fr = {"kind": kind, "a": round(a, 3), "b": round(b, 3)}
    notes = []
    bg = (f"[0:v]split=2[f][g];[f]scale={CW}:{CH}:force_original_aspect_ratio=increase,crop={CW}:{CH},boxblur={blur}:3,"
          f"eq=brightness={dim:.3f}[bg];")

    def box_crop(box, aspect, zoom=1.0):
        bx, by, bw, bh = box
        cw, ch = max(bw, bh * aspect), max(bh, bw / aspect)
        cw, ch = cw / max(zoom, 1e-3), ch / max(zoom, 1e-3)
        if cw > W:
            cw, ch = W, W / aspect
        if ch > H:
            ch, cw = H, H * aspect
        x0 = min(max(bx + bw / 2 - cw / 2, 0), W - cw); y0 = min(max(by + bh / 2 - ch / 2, 0), H - ch)
        return cw, ch, x0, y0

    if kind in ("window", "full") and span and opts.get("box") is None:
        need = span[1] - span[0]
        aspect = CW / (int(ws.get("h", round(CH * 1030 / 1920))) if kind == "window" else CH)
        cw, _ = _crop_wh(W, H, aspect)
        if need > cw * 0.98:
            notes.append(f"{kind} too narrow for the faces ({need:.0f} px > {cw:.0f}) -> " + ("window" if kind == "full" else "fit"))
            kind = "window" if kind == "full" else "fit"
            if kind == "window":
                aspect = CW / int(ws.get("h", round(CH * 1030 / 1920)))
                cw, _ = _crop_wh(W, H, aspect)
                if need > cw * 0.98:
                    kind = "fit"
            fr["kind"] = kind
    if kind == "window":
        wh = _even(int(ws.get("h", round(CH * 1030 / 1920)))); wy = int(ws.get("y") if ws.get("y") is not None else (CH - wh) // 2)
        aspect = CW / wh
        if opts.get("box"):
            cw, ch, x0, y0 = box_crop(opts["box"], aspect, float(opts.get("zoom", 1.0)))
        else:
            cw, ch = _crop_wh(W, H, aspect); z = float(opts.get("zoom", 1.0)); cw, ch = cw / z, ch / z
            cx = (opts["x"] * W) if opts.get("x") is not None else (span[4] if span else W / 2)
            cy = span[5] if span else H / 2
            x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch * 0.45, 0), H - ch)
        fr.update(map=[x0, y0, CW / cw, wh / ch, wy], window=[0, wy, CW, wh])
        return (bg + f"[g]crop={_even(cw)}:{_even(ch)}:{_even(x0)}:{_even(y0)},scale={CW}:{wh}:flags=lanczos[fg];[bg][fg]overlay=0:{wy},setsar=1"), fr, notes
    if kind == "fit":
        sh = _even(H * CW / W); oy = (CH - sh) // 2
        fr.update(map=[0, 0, CW / W, CW / W, oy], window=[0, oy, CW, sh])
        return bg + f"[g]scale={CW}:{sh}:flags=lanczos[fg];[bg][fg]overlay=0:{oy},setsar=1", fr, notes
    if kind == "stack":
        ratio = float(opts.get("ratio", 0.5)); th = _even(CH * ratio); bh = CH - th
        dv = opts.get("divider") or {"h": 8, "color": "#FFFFFF"}
        parts = []
        for lab, bx, hh in (("t", opts.get("top"), th), ("b", opts.get("bottom"), bh)):
            box = bx or ([0, 0, W, H] if lab == "b" else (C.main_box(fc, a, b, W) or [W / 4, 0, W / 2, H]))
            cw, ch, x0, y0 = box_crop(box, CW / hh)
            parts.append(f"[0:v]crop={_even(cw)}:{_even(ch)}:{_even(x0)}:{_even(y0)},scale={CW}:{hh}:flags=lanczos,setsar=1[{lab}]")
        g = ";".join(parts) + ";[t][b]vstack=inputs=2"
        if dv and int(dv.get("h", 0)):
            col = str(dv.get("color", "#FFFFFF")).replace("#", "0x")
            g += f"[stk];[stk]drawbox=x=0:y={th - int(dv['h']) // 2}:w={CW}:h={int(dv['h'])}:color={col}@1:t=fill"
        fr.update(map=None, divider=th)
        return g + ",setsar=1", fr, notes
    # close / full / cam / game: a crop of the canvas aspect
    aspect = CW / CH
    if opts.get("box"):
        cw, ch, x0, y0 = box_crop(opts["box"], aspect, float(opts.get("zoom", 1.0)))
        fr.update(map=[x0, y0, CW / cw, CH / ch, 0])
        return f"crop={_even(cw)}:{_even(ch)}:{_even(x0)}:{_even(y0)},scale={CW}:{CH}:flags=lanczos,setsar=1", fr, notes
    cw, ch = _crop_wh(W, H, aspect); z = float(opts.get("zoom", 1.0)); cw, ch = cw / z, ch / z
    if kind in ("full", "game"):
        cx = (opts["x"] * W) if opts.get("x") is not None else (span[4] if (span and kind == "full") else W / 2)
        cy = span[5] if span else H / 2
        x0 = min(max(cx - cw / 2, 0), W - cw); y0 = min(max(cy - ch * 0.42, 0), H - ch)
        fr.update(map=[x0, y0, CW / cw, CH / ch, 0])
        return f"crop={_even(cw)}:{_even(ch)}:{_even(x0)}:{_even(y0)},scale={CW}:{CH}:flags=lanczos,setsar=1", fr, notes
    # close (and cam without a box): the speaker
    single = C.framing(fc, info, a, b, "full")["type"] == "single"
    box = C.main_box(fc, a, b, W)
    if not single:
        sp = C.speaker_face(src, info, fc, a, b)
        if sp:
            box = sp[0]; notes.append(f"speaker x {sp[0][0] + sp[0][2] / 2:.0f} (confidence {sp[1]}x)")
    hand_x = opts.get("x") is not None                   # "x" given by hand (0 = the left edge is a real value): no lead room / tracking
    if hand_x:
        cx = float(opts["x"]) * W
    elif box:
        cx = box[0] + box[2] / 2
    else:
        cx = W / 2
    lead = 0.0; look = 0
    if box and box[2] > W * 0.08 and cw < W - 2 and not hand_x and opts.get("lead", True):
        sbox, look = C.shot_look(src, info, fc, a, b)
        if look:
            lead = C.lead_cx(box, look, cw) - (box[0] + box[2] / 2)
            notes.append(f"looks {'right' if look > 0 else 'left'} -> lead room")
    frc = {"type": "single", "cx": cx + lead, "cy": H / 2}
    if cw < W - 2 and not hand_x and opts.get("care", True):
        frc = C.crop_care(src, info, fc, a, b, frc, "window", aspect)       # name banners: fit or blur (never sliced)
        if frc.get("blur"):
            notes.append("name banner blurred (a false blur on wall lettering / signs: give the frame {\"care\": false} or an \"x\")")
    if ch < H - 2:
        fy = (box[1] + box[3] / 2) if box else H / 2
        y0 = min(max(fy - ch * 0.36, 0), H - ch)
    else:
        y0 = 0
    x0 = min(max(frc["cx"] - cw / 2, 0), W - cw)
    keys = None
    if st.get("track") and box and cw < W - 2 and not hand_x:
        keys = _track_keys(fc, a, b, W, cw, box[0] + box[2] / 2, frc["cx"] - (box[0] + box[2] / 2))
        if keys:
            notes.append(f"tracked crop ({len(keys)} keys, pan {max(k[1] for k in keys) - min(k[1] for k in keys):.0f} px)")
    xe = f"'{_x_expr(keys)}'" if keys else f"{_even(x0)}"
    fr.update(map=[(sorted(k[1] for k in keys)[len(keys) // 2] if keys else x0), y0, CW / cw, CH / ch, 0], look=look, tracked=bool(keys))
    vf = f"crop={_even(cw)}:{_even(ch)}:{xe}:{_even(y0)},scale={CW}:{CH}:flags=lanczos,setsar=1"
    pre = C._blur_pre(frc) if frc.get("blur") else ""
    return (pre + vf if pre else vf), fr, notes


def cut_stream(slug, c, st, pieces, out, CW, CH, fps, head=None, tail=None, hold=0.0):
    """every piece in its stream frame (+ head / tail outside footage, + the end hold still) joined -> out (video + audio). -> frames"""
    src = C.source(slug); info = jl(P(slug, "info.json")); fc = jl(P(slug, "faces.json"), {"cuts": [], "samples": []})
    wd = os.path.join(os.path.dirname(out), "work_" + os.path.splitext(os.path.basename(out))[0]); shutil.rmtree(wd, ignore_errors=True); os.makedirs(wd)
    frames, vfiles, afiles = [], [], []
    ext = lambda items, tag: [(C.media_path(slug, it["src"]), float(it.get("start", 0)), float(it["dur"]), it, os.path.join(wd, f"{tag}{j:02d}.mp4"))
                              for j, it in enumerate(items or [])]
    hx, tx = ext(head, "h"), ext(tail, "t")
    # frame-exact joins: every part gets round(B1 * fps) - round(B0 * fps) frames of the planned timeline (captions / fx / words use the
    # exact sums) and exactly its length of PCM sound - the old per-piece "-t (b - a) -r fps" encode added 1-2 frames a piece (0.3-0.5 s
    # of drift by the end of a clip) and AAC padding moved the sound
    N = C.frame_counts([d for _, _, d, _, _ in hx] + [b - a for a, b in pieces] + [d for _, _, d, _, _ in tx] + ([hold] if hold else []), fps)
    k = [0]
    has_a = C._has_a(src)

    def put_ext(s, st0, d, it, f):
        C.cut_external(s, st0, d, "full", f, None, it.get("fit") or "blur", it.get("x", 0.5), it.get("y", 0.5), it.get("vol", 0), size=(CW, CH), fps=fps)
        vfiles.append(f[:-4] + "_v.mp4"); afiles.append(f[:-4] + "_a.wav"); C.exact_file(f, d, N[k[0]], fps, vfiles[-1], afiles[-1]); k[0] += 1
    for s, st0, d, it, f in hx:
        put_ext(s, st0, d, it, f)
    open_ok = set((st.get("frame_rules") or {}).get("open_ok") or [])
    for i, (a, b) in enumerate(pieces):
        kind, opts, auto = decide_frame(slug, c, st, fc, info, a, b, src)
        vf, fr, notes = stream_vf(slug, kind, opts, st, info, fc, a, b, src, CW, CH, fps, is_first=(i == 0))
        print(f"[stream]   piece {i} {a:7.2f}-{b:7.2f} ({b - a:4.1f}s): {fr['kind']}{' (rule)' if auto else ' (frames)'}"
              + (f" - {'; '.join(notes)}" if notes else ""))
        if i == 0 and fr["kind"] in ("fit",) and "fit" not in open_ok:
            print(f"[stream] WARNING: the clip OPENS on a letterboxed full frame ({a:.1f}-{b:.1f}) - frame 0 must show the actor or the "
                  f"product: move the start, give it a close / window frame, or a broll fx on the first 1-2 s")
        elif i == 0 and fr["kind"] == "window" and "window" not in open_ok:
            print(f"[stream] note: the clip opens on the window ({a:.1f}-{b:.1f}) - fine when the action itself is the hook")
        frames.append(fr)
        f = os.path.join(wd, f"p{i:03d}")
        C.video_part(src, a, b - a, vf, N[k[0]], fps, f + ".mp4"); C.audio_part(src if has_a else None, a, b - a, f + ".wav")
        vfiles.append(f + ".mp4"); afiles.append(f + ".wav"); k[0] += 1
    for s, st0, d, it, f in tx:
        put_ext(s, st0, d, it, f)
    if hold and vfiles:                                  # the end hold: the last frame frozen (verdict card / ladder stamp)
        png = os.path.join(wd, "last.png"); hf_ = os.path.join(wd, "zhold.mp4")
        run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.2", "-i", vfiles[-1], "-update", "1", png])     # the LAST frame (every frame overwrites it)
        run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", png, "-vf", f"scale={CW}:{CH},fps={fps},format=yuv420p", "-frames:v", str(N[k[0]])]
            + C.VENC + [hf_])
        vfiles.append(hf_); afiles.append(os.path.join(wd, "zhold.wav")); C.audio_part(None, 0, hold, afiles[-1])
        frames.append({"kind": "hold", "dur": hold})
    C.join_exact(vfiles, afiles, out, wd)
    return frames


# ================================================================ output-time helpers
def remap(words, pieces, h0=0.0):
    """source words -> output words, every key kept (who / masked / line). A word is placed ONCE: a word that starts in the last 20 ms
    before a cut used to be captioned in both pieces ("I FEEL FEEL LIKE")"""
    out, o, used = [], 0.0, set()
    for a, b in pieces:
        for i, w in enumerate(words):
            if i not in used and a - 0.02 <= w["s"] < b:
                used.add(i)
                out.append(dict(w, s=round(max(w["s"] - a, 0.0) + o + h0, 3), e=round(min(w["e"], b) - a + o + h0, 3)))
        o += b - a
    return out, o


class FaceMap:
    """face boxes on the OUTPUT canvas at an output time (faces.json sample nearest the source time, mapped through that piece's crop)"""
    def __init__(self, fc, pieces, frames, h0):
        self.fc, self.pieces, self.frames, self.h0 = fc, pieces, frames, h0
        self.T = [s[0] for s in fc.get("samples", [])]

    def src_t(self, t):
        o = self.h0
        for k, (a, b) in enumerate(self.pieces):
            if o - 1e-6 <= t <= o + (b - a) + 1e-6:
                return k, a + (t - o)
            o += b - a
        return None, None

    def boxes(self, t):
        import bisect
        k, s = self.src_t(t)
        if k is None or not self.T or k >= len(self.frames) or not self.frames[k].get("map"):
            return []
        i = bisect.bisect_left(self.T, s)
        i = min(range(max(0, i - 1), min(len(self.T), i + 1)), key=lambda j: abs(self.T[j] - s))
        if abs(self.T[i] - s) > 0.8:
            return []
        x0, y0, sx, sy, oy = self.frames[k]["map"]
        return [[(f[0] - x0) * sx, (f[1] - y0) * sy + oy, f[2] * sx, f[3] * sy] for f in self.fc["samples"][i][1]]


# ================================================================ captions + stage-direction labels
KEY_SKIP = set(C.COMMON) | set("gonna wanna gotta yeah yo bro bruh nah like just".split())
MEAN_RED = set("no not never nope don't can't won't stop wrong bad worst problem lose lost hate fail failed broke dead die kill scared".split())
MEAN_GREEN = set("yes yeah money cash dollar dollars rich win won best love free paid profit million thousand".split())
MEAN_YEL = set("what why how who where when really wait look".split())


def _norm(t):
    return re.sub(r"[^\w$%'-]", "", t.lower()).strip("'")


def _groups(words, mode, n):
    out, cur = [], []
    for w in words:
        if cur and (w.get("who") != cur[-1].get("who") or w["s"] - cur[-1]["e"] > 0.9):
            out.append(cur); cur = []
        cur.append(w)
        end = w["w"][-1:] in ".?!,;:"                     # any punctuation ends the caption, a comma too: never "SO AM / I EXCITED?"
        if mode == "word" or len(cur) >= n or end:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def _labels_out(c, pieces, h0, talk_end, total):
    """the short's labels in output time (a / b snap to the kept edges); verdict = the end card"""
    out = []
    for k, l in enumerate(c.get("labels") or []):
        if l.get("verdict"):
            continue
        oa, ob = C.to_out(pieces, float(l["a"]), "next"), C.to_out(pieces, float(l["b"]), "prev")
        if oa is None or ob is None or ob - oa < 0.15:
            print(f"[stream] label {k} '{l.get('text')}' is outside the clip, skipped"); continue
        out.append(dict(l, oa=round(oa + h0, 3), ob=round(ob + h0, 3)))
    v = dict(c.get("verdict") or {})
    for l in c.get("labels") or []:
        if l.get("verdict"):
            v = dict(l, **v)
    if v.get("text") or v.get("emoji"):
        out.append(dict(v, verdict=True, oa=round(talk_end + 0.12, 3), ob=round(total, 3)))
    return out


def _cap_lines(text, size, width):
    return max(1, math.ceil(len(text) * size * 0.58 / max(width, 1)))


def stream_captions(words, st, c, total, labels, fmap, CW, CH, cast, cap_end=None):
    """-> (html, js, stats). Groups never mix speakers; a label replaces the speech captions under it; positions per caption"""
    cap = st["caption"]; mode = cap.get("mode", "group"); n = int(cap.get("words", 2)); up = cap.get("upper", True)
    anim = cap.get("anim", "pop3"); build = bool(cap.get("build")) or anim == "build"; word_in = float(cap.get("word_in", 0.08))
    pop = cap.get("pop") or [0.95, 1.10, 0.10]; hold = float(cap.get("hold_last", 1.2))
    rule = cap.get("rule"); pal = cap.get("palette") or ["#FFE14A"]; emd = cap.get("em_digits", True)
    spk = bool(cap.get("speaker_colors")); y0 = int(cap.get("y", CH // 2)); ymode = cap.get("y_mode", "center")
    size = int(cap.get("size", 0) or 0) or (104 if CH >= 1900 else 66)
    width = CW - 2 * int(cap.get("side", 60))
    emset = {}
    for e in c.get("emph") or []:
        if ":" in e:
            ww, col = e.rsplit(":", 1)
            for t in ww.split():
                emset[_norm(t)] = MOODS.get(col.lower(), col)
        else:
            for t in e.split():
                emset[_norm(t)] = None
    L = st.get("labels") or {}
    lab_y_top = int(L.get("top_y", round(CH * 0.21)))
    els, js, stats = [], [], {"groups": 0, "label_s": 0.0, "labels": 0, "colours": set()}
    spans = [(l["oa"], l["ob"]) for l in labels if not l.get("verdict")]

    def place(t, nlines, sz):
        """caption centre y at output time t: the style's y, or the chest of the speaker, moved off any face"""
        y = y0
        fb = fmap.boxes(t) if fmap else []
        if ymode == "chest" and fb:
            f = max(fb, key=lambda b: b[2])
            y = min(max(f[1] + f[3] + 0.6 * f[3], CH * 0.45), CH * 0.70)
        if cap.get("avoid_faces") and fb:
            hh = nlines * sz * 1.15
            for _ in range(2):
                hit = [b for b in fb if not (y + hh / 2 < b[1] or y - hh / 2 > b[1] + b[3])]
                if not hit:
                    break
                top = min(b[1] for b in hit); bot = max(b[1] + b[3] for b in hit)
                up_room, dn_room = top, CH - bot
                y = (top - hh / 2 - 24) if up_room > dn_room else (bot + hh / 2 + 24)
            y = min(max(y, CH * 0.08 + hh / 2), CH * 0.92 - hh / 2)
        return int(y)

    gs = _groups(words, mode, n)
    keep = []
    for g in gs:
        a = g[0]["s"] - 0.04
        if any(la - 0.05 <= a < lb for la, lb in spans):
            continue                                      # a stage direction shows here: it replaces the speech
        keep.append(g)
    ci = 0
    for g_i, g in enumerate(keep):
        a = g[0]["s"] - 0.04
        nxt = keep[g_i + 1][0]["s"] - 0.04 if g_i + 1 < len(keep) else total
        b = min(nxt, g[-1]["e"] + hold, total, cap_end if cap_end else total)
        nl = next((la for la, lb in spans if a < la < b), None)
        if nl is not None:
            b = nl - 0.02
        if b - a < 0.08:
            continue
        gid = f"sg{g_i}"; stats["groups"] += 1
        # the key word of the caption (keyword rule): an emph word, else a figure, else the longest content word
        keyi = None
        if rule == "keyword":
            cand = [k for k, w in enumerate(g) if _norm(w["w"]) in emset]
            if not cand and emd:
                cand = [k for k, w in enumerate(g) if re.search(r"\d", w["w"])]
            if not cand and len(g) >= 2:
                cont = [(len(_norm(w["w"])), k) for k, w in enumerate(g) if _norm(w["w"]) not in KEY_SKIP and len(_norm(w["w"])) >= 4]
                cand = [max(cont)[1]] if cont else []
            keyi = set(cand[:1])
        gcol = pal[ci % len(pal)]
        ws, txt = "", ""
        for k, w in enumerate(g):
            t = w["w"].strip()
            t = t.upper() if up else t
            if mode in ("group", "word"):
                t = re.sub(r"[.,;:]+$", "", t)
            txt += t + " "
            col, cls = None, "cw"
            tok = _norm(w["w"])
            if spk:
                col = (cast.get(w.get("who") or "A") or {}).get("color")
            elif rule == "keyword" and k in (keyi or ()):
                col = emset.get(tok) or gcol; cls += " em k"
            elif rule == "cycle":
                col = pal[(ci + k) % len(pal)]; cls += " k"
            elif rule == "rotate":
                col = gcol; cls += " k"
            elif rule == "meaning":
                col = emset.get(tok) or (MOODS["red"] if tok in MEAN_RED else MOODS["green"] if (tok in MEAN_GREEN or tok.startswith("$"))
                                         else MOODS["yellow"] if (tok in MEAN_YEL or w["w"].endswith("?")) else None)
                if col:
                    cls += " em k"
            elif tok in emset or (emd and re.search(r"\d", w["w"])):
                cls += " em"
            if col:
                stats["colours"].add(col)
            sty = (f"--k:{col};" + ("" if "k" in cls.split() else f"color:{col};") if col else "") + ("opacity:0;" if build else "")
            ws += f'<span class="{cls} w{k}" style="{sty}">{esc(t)}</span> '
        ci += 1 if (rule != "cycle") else len(g)
        nlines = _cap_lines(txt.strip(), size, width)
        y = place(a + 0.05, nlines, size)
        els.append(f'<div class="cg {gid}" style="top:{y}px;opacity:0"><div class="cgi">{ws.strip()}</div></div>')
        js.append(f'tl.set(".{gid}",{{opacity:1}},{a:.3f});tl.set(".{gid}",{{opacity:0}},{b:.3f});')
        if anim == "pop3":
            js.append(f'tl.fromTo(".{gid} .cgi",{{scale:{pop[0]}}},{{scale:{pop[1]},duration:{pop[2] / 2:.3f},ease:"power2.out"}},{a:.3f});'
                      f'tl.fromTo(".{gid} .cgi",{{scale:{pop[1]}}},{{scale:1,duration:{pop[2] / 2:.3f},ease:"power2.in"}},{a + pop[2] / 2:.3f});')
        elif anim == "squash":
            js.append(f'tl.fromTo(".{gid} .cgi",{{scaleY:0.4}},{{scaleY:1,duration:0.08,ease:"power2.out"}},{a:.3f});')
        elif anim == "pop":
            js.append(f'tl.fromTo(".{gid} .cgi",{{scale:.78}},{{scale:1,duration:0.13,ease:"back.out(2.4)"}},{a:.3f});')
        if build:
            for k, w in enumerate(g):
                ts = max(a, w["s"] - 0.03)
                js.append(f'tl.fromTo(".{gid} .w{k}",{{opacity:0}},{{opacity:1,duration:{word_in:.3f},ease:"none"}},{ts:.3f});')
    # ---- labels (stage directions) + the verdict
    lab_html = []
    for j, l in enumerate(labels):
        txt = str(l.get("text") or "").strip()
        if not txt:
            continue
        txt = txt.upper() if L.get("upper", True) else txt
        if L.get("stars", True) and not txt.startswith("*"):
            txt = f"*{txt}*"
        mode_c = L.get("color", "actor")
        col = l.get("color") or (MOODS.get(str(l.get("mood", "")).lower()) if l.get("mood") else None)
        if not col and l.get("verdict"):                 # the end card: the verdict's own colour / mood, else the style's (wholesome = green),
            col = L.get("verdict_color") or MOODS["yellow"]    # else yellow - red on a darkened end frame was hard to read
        if not col:
            if mode_c == "actor":
                col = (cast.get(l.get("who") or "A") or {}).get("color") or "#FFFFFF"
            elif mode_c == "rotate":
                col = pal[(ci + j) % len(pal)]
            elif mode_c == "mood":
                col = MOODS["yellow"]
            else:
                col = mode_c if str(mode_c).startswith("#") else "#FFFFFF"
        a, b = l["oa"], l["ob"]
        lsz = int(L.get("size", size))
        if l.get("verdict"):
            fb = fmap.boxes(a - 0.2) if fmap else []           # the frozen frame = the last talk frame
            if l.get("y"):
                y = int(l["y"])
            elif fb:
                f = max(fb, key=lambda q: q[2]); nl = _cap_lines(txt, lsz, width)
                y = int(min(max(f[1] + f[3] + 0.35 * f[3] + nl * lsz * 0.6, CH * 0.45), CH * 0.72))
            else:
                y = int(CH * 0.62)
        elif (l.get("pos") or L.get("pos")) == "top":
            y = lab_y_top
        else:
            y = place(a + 0.05, _cap_lines(txt, lsz, width), lsz)
        lid = f"sl{j}"
        cps = float(L.get("typed_cps", 0) or 0)
        inner = "".join(f'<span class="lc">{esc(ch)}</span>' for ch in txt) if cps > 0 else esc(txt)
        stats["labels"] += 0 if l.get("verdict") else 1
        stats["label_s"] += 0 if l.get("verdict") else (b - a)
        lab_html.append(f'<div class="cg lab{" verd" if l.get("verdict") else ""} {lid}" style="top:{y}px;opacity:0;--k:{col}"><div class="cgi">{inner}</div></div>')
        js.append(f'tl.set(".{lid}",{{opacity:1}},{a:.3f});tl.set(".{lid}",{{opacity:0}},{b:.3f});')
        if cps > 0:
            for q in range(len(txt)):
                js.append(f'tl.set(".{lid} .lc:nth-child({q + 1})",{{opacity:1}},{a + q / cps:.3f});')
        elif anim in ("pop3", "pop"):
            js.append(f'tl.fromTo(".{lid} .cgi",{{scale:{pop[0]}}},{{scale:{pop[1]},duration:{pop[2] / 2:.3f},ease:"power2.out"}},{a:.3f});'
                      f'tl.fromTo(".{lid} .cgi",{{scale:{pop[1]}}},{{scale:1,duration:{pop[2] / 2:.3f},ease:"power2.in"}},{a + pop[2] / 2:.3f});')
        elif anim == "squash":
            js.append(f'tl.fromTo(".{lid} .cgi",{{scaleY:0.4}},{{scaleY:1,duration:0.08}},{a:.3f});')
        l["_typed_end"] = a + (len(txt) / cps if cps > 0 else 0.1); l["_y"] = y; l["_col"] = col
    html = f'<div class="cap scap">{"".join(els)}{"".join(lab_html)}</div>'
    return html, js, stats


# ================================================================ fx
def _zoom_origin(fx, fmap, oa, CW, CH):
    if fx.get("x") is not None and fx.get("y") is not None:
        return float(fx["x"]), float(fx["y"])
    fb = fmap.boxes(oa + 0.02) if fmap else []
    if fb:
        f = max(fb, key=lambda b: b[2])
        return f[0] + f[2] / 2, f[1] + f[3] / 2
    return CW / 2, CH / 2


def _counter_js(cid, keys, freeze, step, fmt, t0, dur):
    """a time-driven reading: the value between keys stepped every `step` s, holding inside freeze windows (exact on any frame seek)"""
    K = json.dumps([[round(t, 3), float(v)] for t, v in keys]); F = json.dumps([[round(a, 3), round(b, 3)] for a, b in freeze])
    f = ('function(v){v=Math.round(v);if(v>=1e6)return (v/1e6).toFixed(v>=1e7?0:1).replace(/\\.0$/,"")+"M";if(v>=1e4)return '
         '(v/1e3).toFixed(v>=1e5?0:1).replace(/\\.0$/,"")+"K";return String(v).replace(/\\B(?=(\\d{3})+(?!\\d))/g,",");}') if fmt == "k" \
        else 'function(v){return String(Math.round(v)).replace(/\\B(?=(\\d{3})+(?!\\d))/g,",");}'
    return (f'(function(){{var K={K},F={F},el=document.querySelector("#{cid} .num"),fm={f};'
            f'var val=function(t){{for(var i=0;i<F.length;i++){{if(t>=F[i][0]&&t<F[i][1]){{t=F[i][0];break;}}}}'
            f'if(t<=K[0][0])return K[0][1];for(var j=1;j<K.length;j++){{if(t<K[j][0]){{var a=K[j-1],b=K[j],'
            f'tq=a[0]+Math.floor((t-a[0])/{step})*{step},u=(tq-a[0])/Math.max(b[0]-a[0],1e-6);return a[1]+(b[1]-a[1])*u;}}}}return K[K.length-1][1];}};'
            f'var o={{p:0}};tl.to(o,{{p:1,duration:{max(dur, 0.05):.3f},ease:"none",onUpdate:function(){{el.textContent=fm(val({t0:.3f}+o.p*{max(dur, 0.05):.3f}));}}}},{t0:.3f});'
            f'}})();')


CHAT_DROP = re.compile(r"https?://|www\.|\.com\b|\.gg\b|@\w|[\w.+-]+@[\w-]+\.\w+|\b\d[\d ()-]{6,}\d\b", re.I)
CHAT_SLURS = re.compile(r"\b(n[i1]gg|f[a@]gg?ot|r[e3]tard|k[i1]ke|sp[i1]c|ch[i1]nk|tr[a@]nny)\w*", re.I)
CHAT_COLORS = ["#FFE14A", "#33E6F2", "#3CF07A", "#FF4FD8", "#FF9A1F", "#B794FF"]


def load_chat(slug):
    """projects/<slug>/chat.json -> [{"t": source s, "name", "msg"}] (VOD seconds shifted by the downloaded window's start)"""
    d = jl(P(slug, "chat.json"))
    if not d:
        return []
    off = float(((jl(P(slug, "window.json"), {}) or {}).get("vod_a")) or 0)
    return [dict(m, t=float(m["t"]) - off) for m in d.get("messages", []) if m.get("msg")]


def chat_pick(msgs, frm, n, anon=True):
    """messages around a source time, our filter: no links / e-mails / phone numbers / @handles / slurs; names anonymised"""
    pool = [m for m in msgs if frm - 10 <= m["t"] <= frm + 10 and not CHAT_DROP.search(m["msg"]) and not CHAT_SLURS.search(m["msg"])
            and 0 < len(m["msg"]) <= 90]
    pool = sorted(pool, key=lambda m: abs(m["t"] - frm))[:n]
    pool.sort(key=lambda m: m["t"])
    names = {}
    out = []
    for m in pool:
        nm = m.get("name") or "viewer"
        if anon:
            nm = names.setdefault(nm, f"viewer {len(names) + 1}")
        msg = " ".join(censor_word(t)[0] for t in m["msg"].split())      # swears spelled F**K like the captions
        out.append({"t": m["t"], "name": nm[:18] if anon else censor_word(nm[:18])[0], "msg": msg})
    return out


# ================================================================ sound: censor + loudness
def censor_audio(mp3, spans, mode):
    """mute: silence over each span; beep: + a 1 kHz tone at -12 dBFS there (spans = output seconds)"""
    if not spans or mode not in ("mute", "beep"):
        return
    en = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in spans)
    tmp = mp3[:-4] + ".cz.mp3"
    if mode == "mute":
        run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", f"volume=enable='{en}':volume=0", "-ar", "48000", "-b:a", "192k", tmp])
    else:
        run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-filter_complex",
             f"[0:a]volume=enable='{en}':volume=0[m];aevalsrc='0.25*sin(2*PI*1000*t)*gt({en},0)':s=48000:c=stereo[bp];"
             f"[m][bp]amix=inputs=2:normalize=0:duration=first[o]", "-map", "[o]", "-ar", "48000", "-b:a", "192k", tmp])
    os.replace(tmp, mp3)


def loudnorm2(mp3, I=-16.0, tp=-1.0):
    """two-pass loudnorm (measure, then apply the measured values, linear): a short clip lands within ~0.3 LU of the target
    (one pass left a 22 s stream clip 0.8 LU low)"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", mp3, "-af", f"loudnorm=I={I:g}:TP={tp:g}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace").stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r, re.S)
    tmp = mp3[:-4] + ".ln.mp3"
    if m:
        d = json.loads(m.group(0))
        af = (f"loudnorm=I={I:g}:TP={tp:g}:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:"
              f"measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
    else:
        af = f"loudnorm=I={I:g}:TP={tp:g}:LRA=11"
    run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", af, "-ar", "48000", "-b:a", "192k", tmp])
    os.replace(tmp, mp3)


def _rules_txt(slug):
    try:
        from studio import density as DG
        return DG._rules_text(P(slug)).lower()
    except Exception:
        return ""


def rules_censor(slug, st):
    """the member's rules about swearing win over the style default"""
    return rules_censor_text(_rules_txt(slug), (st.get("censor") or {}).get("audio", "none"))[0]


SW = r"(?:swear\w*|curs\w*|profan\w*|bad words?|cuss\w*)"
NEG = r"(?:don'?t|do not|never|no need to|without|not|no)"


def rules_censor_text(txt, mode="none", text_on=True):
    """the member's words about swearing -> (audio mode, text censor on?). Negation first: "keep my swearing, no beep", "don't censor
    swears", "without censoring swears" = leave them (audio none, text as said); "beep swears" -> beep; "no swearing" / "mute swears" ->
    mute (+ text masked)"""
    t = (txt or "").lower()
    BEEP = r"(?:beep\w*|bleep\w*)"
    uncensored = re.search(r"\b" + NEG + r"\b.{0,15}\bcensor\w*\b.{0,25}\b" + SW, t) or re.search(r"\b" + SW + r".{0,25}\b" + NEG + r"\b.{0,12}\bcensor\w*", t) \
        or re.search(r"\b" + SW + r".{0,25}\b(?:uncensored|(?:is|are) fine|as (?:they are|said|is|it is))\b", t) or re.search(r"\b(?:no|without|don'?t)\s+censor\w*\b", t)
    if uncensored:                                    # "don't censor my swears": audio as said, text as said
        return "none", bool(re.search(r"\b(?:asterisks?|stars)\b", t))
    keep = re.search(r"\bkeep\b.{0,20}\b" + SW, t) or \
        re.search(r"\b" + NEG + r"\b.{0,15}\b(?:" + BEEP + r"|mut(?:e|ing))\b.{0,25}\b" + SW, t) or \
        re.search(r"\b" + SW + r".{0,25}\b" + NEG + r"\b.{0,12}\b(?:" + BEEP + r"|mut(?:e|ed|ing))\b", t) or \
        re.search(r"\b(?:no|without|don'?t)\s+" + BEEP + r"\b", t)
    if keep:                                          # "keep my swearing, no beep": the sound as said, captions as the style spells them
        return "none", text_on
    if re.search(r"\b" + BEEP + r"\b.{0,20}\b" + SW + r"|\b" + SW + r".{0,20}\b" + BEEP, t):
        return "beep", True
    if re.search(r"\b(?:no|mute|without)\b.{0,12}\b" + SW, t) or re.search(r"\bmute\b.{0,20}\b" + SW, t):
        return "mute", True
    return mode, text_on


# ================================================================ the stream build
def build_stream(slug, c, st, cj=None):
    """one stream short -> projects/<slug>/hf_<id>/ (index.html + clip.json). Same project layout and render as clipper's shorts."""
    cj = cj or {}
    if c.get("variant") and st.get("variants", {}).get(c["variant"]):
        st = merge(st, st["variants"][c["variant"]].get("set"))
        print(f"[stream] {c['id']}: variant {c['variant']}")
    CW, CH = canvas(st)
    info = jl(P(slug, "info.json")); fc = jl(P(slug, "faces.json"), {"cuts": [], "samples": []})
    fps = fps_of(st, info)
    W = stream_words(slug, c, st)
    pieces = stream_pieces(slug, W, c, fc, st)
    head, tail = c.get("head") or [], c.get("tail") or []
    h0 = round(sum(float(x["dur"]) for x in head), 3); t1 = round(sum(float(x["dur"]) for x in tail), 3)
    end = c.get("end", st.get("end"))
    if c.get("loop"):
        end = "loop"
    hold = float(c.get("end_hold", st.get("end_hold", 0.0))) if end in ("hold", "verdict") else 0.0
    hf = P(slug, "hf_" + c["id"]); shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    base = os.path.join(hf, "media", "base.mp4")
    frames = cut_stream(slug, c, st, pieces, base, CW, CH, fps, head=head, tail=tail, hold=hold)
    words, talk = remap(W, pieces, h0)
    talk_end = round(h0 + talk, 3)
    total = round(h0 + talk + t1 + hold, 3)
    fmap = FaceMap(fc, pieces, [f for f in frames if f.get("kind") != "hold"], h0)
    cast = cast_of(cj, c, st, words)
    labels = _labels_out(c, pieces, h0, talk_end + t1, total)
    els, js = [], []
    stage_extra = []
    # ---- audio: raw stream sound (crew), a generated bed (payoff "drop" / "music"), or the clip audio as clipper
    payoff = c.get("payoff_type") or st.get("payoff", "none")
    pay_t = C.to_out(pieces, float(c["payoff"]), "next") if c.get("payoff") is not None else None
    if pay_t is not None:
        pay_t += h0
    msel = c.get("music") if "music" in c else (st.get("music") if isinstance(st.get("music"), str) else None)
    if payoff == "drop" and pay_t is not None and not msel:
        msel = "gen"
    if st.get("sound") == "raw" and payoff != "drop" and "music" not in c:
        msel = None
    mopts = dict(C.MUSIC_DEFAULT); mopts.update(st.get("music") if isinstance(st.get("music"), dict) else {}); mopts.update(c.get("music_opts") or {})
    if payoff == "drop" and "bed_db" not in (c.get("music_opts") or {}):
        mopts["bed_db"] = -18
    mixing = bool(msel)
    sfx_mix = []                                         # every sound is mixed INTO the clip's audio (mastered with it: a payoff boom over a
    snd = lambda t, kind, vol: C.sfx(hf, els, t, kind, vol, mix=sfx_mix)    # -13 LUFS raw master used to clip as a separate <audio>)
    auto_ok = not os.environ.get("RONA_NO_AUTO_SFX") and st.get("sound") != "raw"
    from studio.sounddesign import sfx_on                 # the member chose "Without sound effects": no sound at all (auto ones, the
    isfx = sfx_on(slug)                                   # clip's "sfx" fx, the payoff boom); old / With requests build as before
    if not isfx:
        snd = lambda *a, **k: None
        print(f"[stream] {c['id']}: Without sound effects - no whoosh / boom / sfx in this clip")

    def snd_file(t, name, vol):
        if not isfx:
            return
        f = name if os.path.isabs(name) else os.path.join(C.SFX, os.path.basename(name))
        if not os.path.exists(f):
            print(f"[stream] sfx file not found: {name}"); return
        if sfx_mix is not None:
            sfx_mix.append((f, max(t, 0), vol)); return
        os.makedirs(os.path.join(hf, "sfx"), exist_ok=True); shutil.copy(f, os.path.join(hf, "sfx", os.path.basename(f)))
        k = len([e for e in els if e and e.startswith("<audio")]) + 1
        els.append(f'<audio id="ssx{k}" class="clip" data-start="{max(t, 0):.3f}" data-duration="{max(0.2, min(2.5, total - t)):.3f}" data-track-index="{40 + k % 10}" '
                   f'src="sfx/{os.path.basename(f)}" data-volume="{vol}"></audio>')
    n_auto = [0]                                         # the engine's OWN automatic sounds (not the clip's "sfx" fx / files, not the payoff

    def snd_auto(t, kind, vol):                          # boom): mixed into mix.m4a, no tag shows them - clip.json "auto_sfx" counts them for
        k0 = len(sfx_mix)                                # the sound pass's guard (studio/sounddesign.engine_sfx)
        snd(t, kind, vol)
        n_auto[0] += len(sfx_mix) - k0
    # ---- footage on the stage (the zoom target)
    vw = (f'<div class="clip vid" id="vw" data-start="0" data-duration="{total}" data-track-index="3"><video id="v" class="clip" data-start="0" '
          f'data-duration="{total}" data-track-index="4" muted playsinline src="media/base.mp4" data-volume="0"></video></div>')
    stage_i = len(els); els.append(None)
    # ---- captions + labels
    capel, capjs, cstats = ("", [], {"groups": 0, "labels": 0, "label_s": 0.0, "colours": set()})
    if not (st.get("caption") or {}).get("off"):
        capel, capjs, cstats = stream_captions(words, st, c, total, labels, fmap, CW, CH, cast, cap_end=(talk_end + t1) if hold else None)
    els.append(f'<div class="clip" style="inset:0;z-index:20" data-start="0" data-duration="{total}" data-track-index="10">{capel}</div>')
    js += capjs
    # ---- camera: jump punches, slow pushes (on #vw), the opening push / zoom fx (on #stage)
    o, prev, sc = h0, None, 1.0
    jp = float(c.get("jump_punch", st.get("jump_punch", 0)) or 0)
    ap = c.get("auto_push", st.get("auto_push"))
    jumps = 0
    cf = c.get("cut_flash", st.get("cut_flash"))
    for i, (a, b) in enumerate(pieces):
        fr = frames[i]
        if jp and prev is not None:
            pa, pb, pk = prev
            same = C.shot_of(fc, pb - 0.05, info.get("duration", 1e9)) == C.shot_of(fc, a + 0.05, info.get("duration", 1e9)) and pk == fr["kind"]
            sc = (jp if sc == 1.0 else 1.0) if same else 1.0
            jumps += bool(same)
        if cf and i and i % max(1, int(cf.get("every", 3))) == 0:          # the flash-talk variant: a white flash on every Nth cut
            fid = f"cf{i}"; s0 = max(0.0, o - 0.04)
            els.append(f'<div class="clip sdip" id="{fid}" style="background:{cf.get("color", "#FFF4E8")}" data-start="{s0:.3f}" data-duration="0.22" '
                       f'data-track-index="{800 + i}"></div>')
            js.append(f'tl.fromTo("#{fid}",{{opacity:0}},{{opacity:.92,duration:0.04}},{s0:.3f});tl.fromTo("#{fid}",{{opacity:.92}},{{opacity:0,duration:0.16,'
                      f'ease:"power2.out"}},{o:.3f});tl.set("#{fid}",{{opacity:0}},{o + 0.17:.3f});')
            if auto_ok:
                snd_auto(s0, "whoosh", 0.14)
        d = b - a
        if jp or ap:                                       # every piece starts at its own scale (a push never leaks into the next piece)
            js.append(f'tl.set("#vw",{{scale:{sc}}},{o:.3f});')
        if ap and d >= float(ap.get("min", 4)):
            js.append(f'tl.fromTo("#vw",{{scale:{sc}}},{{scale:{sc * float(ap.get("to", 1.08)):.4f},duration:{d:.3f},ease:"sine.inOut",immediateRender:false}},{o:.3f});')
        prev = (a, b, fr["kind"]); o += d
    if jp or ap:
        js.append(f'tl.set("#vw",{{scale:1}},{talk_end:.3f});')
    base_sc = 1.0
    oz = c.get("open_zoom", st.get("open_zoom"))
    if oz:
        base_sc = float(oz.get("to", 1.27))
        js.append(f'tl.fromTo("#stage",{{scale:1,transformOrigin:"50% 50%"}},{{scale:{base_sc},duration:{float(oz.get("dur", 1.0)):.3f},'
                  f'ease:"power2.inOut"}},{h0:.3f});')
    # ---- fx
    dev = C._Dev(hf, els, js, snd_auto if not os.environ.get("RONA_NO_AUTO_SFX") else (lambda *a, **k: None))   # devices' pops: automatic
    dev.total, dev.words, dev.slug = total, words, slug
    if CH != 1920:
        dev.box = {"x": 0, "y": 0, "w": CW, "h": CH, "r": 0}
    trimmed = _density(slug, c, st, pieces, h0, talk_end, total, cj)
    fx_marks, fx_spans, n_dip, gl, fx_ev = [], [], 0, 0, []
    ectx = {"pieces": pieces, "info": info, "fc": fc, "src": C.source(slug), "base": base, "cap_y": (st.get("caption") or {}).get("y", 960),
            "splits": [], "fonts": set(), "snd": snd, "react_used": [], "h0": h0}
    for k, fx in enumerate(c.get("fx", [])):
        if k in trimmed:
            continue
        t = fx["type"]
        if fx.get("a") == "end":
            oa = talk_end + t1 + float(fx.get("delay", 0.1)); ob = total
        else:
            to_end = fx.get("b") == "end"                  # "b": "end" = through the end hold (the ladder counter under the stamp)
            oa, ob = C.to_out(pieces, float(fx["a"]), "next"), (None if to_end else C.to_out(pieces, float(fx.get("b", fx["a"])), "prev"))
            if oa is None:
                print(f"[stream] {c['id']}: fx {k} ({t}) is outside the clip, skipped"); continue
            if to_end:
                ob = total - h0
            ob = oa + 0.4 if ob is None or ob < oa else ob
            if t not in ("dip", "glitch_bw", "sfx", "burn") and ob - oa < 0.3:
                print(f"[stream] {c['id']}: fx {k} ({t}) is too short after the cuts, skipped"); continue
            oa, ob = oa + h0, ob + h0
        fx_ev.append({"type": t, "a": round(oa, 3), "b": round(ob, 3)})      # exact output times (sounddesign brief / auto)
        n0 = len(els)
        if t == "zoom":
            to = float(fx.get("to", 1.3)); ramp = float(fx.get("ramp", 0.55)); outd = fx.get("out")
            x, y = _zoom_origin(fx, fmap, oa, CW, CH)
            if base_sc != 1.0:
                x, y = CW / 2, CH / 2
            ease = fx.get("ease", "power2.out")
            js.append(f'tl.fromTo("#stage",{{scale:{base_sc},transformOrigin:"{x:.0f}px {y:.0f}px"}},{{scale:{to},transformOrigin:"{x:.0f}px {y:.0f}px",'
                      f'duration:{ramp:.3f},ease:"{ease}",immediateRender:false}},{oa:.3f});')
            if outd:
                js.append(f'tl.fromTo("#stage",{{scale:{to}}},{{scale:{base_sc},duration:{float(outd):.3f},ease:"power2.inOut",immediateRender:false}},'
                          f'{max(oa + ramp, ob - float(outd)):.3f});')
            else:
                js.append(f'tl.set("#stage",{{scale:{base_sc}}},{ob:.3f});')
            fx_marks.append({"t": round(min(oa + ramp, ob), 2), "label": f"zoom x{to}"}); fx_spans.append((oa, ob, "zoom"))
        elif t == "dip":
            fi, fo = float(fx.get("in", 0.25)), float(fx.get("out", 0.15)); col = fx.get("color", "#fff"); s0 = max(0.0, oa - fi)
            els.append(f'<div class="clip sdip" id="dp{k}" style="background:{col}" data-start="{s0:.3f}" data-duration="{fi + fo:.3f}" data-track-index="{300 + k}"></div>')
            js.append(f'tl.fromTo("#dp{k}",{{opacity:0}},{{opacity:1,duration:{fi:.3f},ease:"power1.in"}},{s0:.3f});'
                      f'tl.fromTo("#dp{k}",{{opacity:1}},{{opacity:0,duration:{fo:.3f},ease:"power1.out"}},{oa:.3f});tl.set("#dp{k}",{{opacity:0}},{oa + fo:.3f});')
            n_dip += 1; fx_marks.append({"t": round(oa, 2), "label": "dip"}); fx_spans.append((s0, oa + fo, "dip"))
            if fx.get("sfx") and auto_ok:
                snd_auto(s0, fx["sfx"], 0.18)
        elif t == "glitch_bw":
            nb, nf, bw = int(fx.get("bars", 5)), int(fx.get("frames", 3)), float(fx.get("bw", 0.35))
            rnd = random.Random(f"{slug}{c['id']}{k}"); fd = 1.0 / fps
            for q in range(nf):
                bars = "".join(f'<i style="top:{rnd.randint(0, CH - 40)}px;height:{rnd.randint(6, 40)}px;opacity:{rnd.uniform(.55, 1):.2f}"></i>' for _ in range(nb))
                els.append(f'<div class="clip sglb" id="gl{k}_{q}" data-start="{oa + q * fd:.3f}" data-duration="{fd:.3f}" data-track-index="{400 + 4 * k + q}">{bars}</div>')
                js.append(f'tl.set("#gl{k}_{q}",{{opacity:1}},{oa + q * fd:.3f});tl.set("#gl{k}_{q}",{{opacity:0}},{oa + (q + 1) * fd:.3f});')
            js.append(f'tl.set("#vw",{{filter:"grayscale(1) contrast(1.1)"}},{oa + nf * fd:.3f});tl.set("#vw",{{filter:"none"}},{oa + nf * fd + bw:.3f});')
            gl += 1; fx_marks.append({"t": round(oa + nf * fd + bw / 2, 2), "label": "glitch_bw"}); fx_spans.append((oa, oa + nf * fd + bw, "glitch_bw"))
            if auto_ok or fx.get("sfx"):
                (snd if fx.get("sfx") else snd_auto)(oa - 0.02, fx.get("sfx") or "glitch", 0.2)
        elif t == "grade":
            mode = fx.get("mode", "bw")
            flt = {"bw": "grayscale(1) contrast(1.08)", "sepia": "sepia(.85) saturate(.9) contrast(1.05)",
                   "dark": "grayscale(.8) brightness(.55) contrast(1.2)"}.get(mode, mode)
            js.append(f'tl.set("#v",{{filter:"{flt}"}},{oa:.3f});tl.set("#v",{{filter:"none"}},{ob:.3f});')
            fx_marks.append({"t": round((oa + ob) / 2, 2), "label": f"grade {mode}"}); fx_spans.append((oa, ob, "grade"))
        elif t == "sfx":
            if fx.get("file"):
                snd_file(oa, fx["file"], float(fx.get("vol", 0.4)))
            else:
                snd(oa, fx.get("kind", "impact"), float(fx.get("vol", 0.4)))
            fx_marks.append({"t": round(oa, 2), "label": "sfx " + str(fx.get("file") or fx.get("kind"))})
        elif t == "burn":
            fs = sorted(glob.glob(os.path.join(ROOT, "library", "fx", "burn-*.mp4")))
            bsrc = C.media_path(slug, fx["src"]) if fx.get("src") else (fs[k % len(fs)] if fs else None)
            if not bsrc or not os.path.exists(bsrc):
                print(f"[stream] burn: no file ({fx.get('src')})"); continue
            d = float(fx.get("dur", 0.4)); dst = os.path.join(hf, "media", f"burn{k}.mp4")
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{float(fx.get('start', 0)):.3f}", "-i", bsrc, "-t", f"{d + 0.1:.3f}", "-an", "-vf",
                 f"scale={CW}:{CH}:force_original_aspect_ratio=increase,crop={CW}:{CH},fps={fps},format=yuv420p", "-c:v", "libx264", "-crf", "20", dst])
            s0 = max(0.0, oa - d / 2)
            els.append(f'<div class="clip sburn" id="bnw{k}" data-start="{s0:.3f}" data-duration="{d:.3f}" data-track-index="{500 + k}"><video id="bn{k}" class="clip" '
                       f'data-start="{s0:.3f}" data-duration="{d:.3f}" data-track-index="{550 + k}" muted playsinline src="media/burn{k}.mp4" data-volume="0"></video></div>')
            fx_marks.append({"t": round(oa, 2), "label": "burn"}); fx_spans.append((s0, s0 + d, "burn"))
            if auto_ok or fx.get("sfx"):
                (snd if fx.get("sfx") else snd_auto)(s0, fx.get("sfx") or "swoosh", 0.16)
        elif t == "counter":
            keys = []
            for kt, kv in fx.get("keys") or []:
                ot = C.to_out(pieces, float(kt), "next")
                if ot is not None:
                    keys.append((ot + h0, float(kv)))
            if not keys:
                print(f"[stream] counter: no key inside the clip - give \"keys\": [[src_s, value], ...] (the member's real numbers)"); continue
            keys.sort()
            fr_ = []
            for fa, fb in fx.get("freeze") or []:
                xa, xb = C.to_out(pieces, float(fa), "next"), C.to_out(pieces, float(fb), "prev")
                if xa is not None and xb is not None:
                    fr_.append((xa + h0, xb + h0))
            pos = fx.get("pos", "tr"); m = 44
            px = {"tr": f"right:{m}px", "tl": f"left:{m}px"}.get(pos, f"right:{m}px")
            py = f"top:{int(fx.get('y', m + (40 if CH < 1900 else 150)))}px"
            cid = f"ct{k}"
            el = (f'<div class="clip sctr" id="{cid}" style="{px};{py};--ca:{fx.get("accent", "#FF2E4D")}" data-start="{oa:.3f}" data-duration="{ob - oa:.3f}" '
                  f'data-track-index="{600 + k}"><span class="lv"><i class="dot"></i>{esc(str(fx.get("label", "LIVE")).upper())}</span><span class="num">{keys[0][1]:,.0f}</span></div>')
            (stage_extra if fx.get("on_stage", True) else els).append(el)
            js.append(f'tl.fromTo("#{cid}",{{opacity:0,y:-10}},{{opacity:1,y:0,duration:0.25,ease:"power2.out"}},{oa:.3f});')
            js.append(f'tl.fromTo("#{cid} .dot",{{opacity:1}},{{opacity:.25,duration:0.5,ease:"sine.inOut",yoyo:true,repeat:{max(1, int((ob - oa) / 0.5))}}},{oa:.3f});')
            js.append(_counter_js(cid, keys, fr_, float(fx.get("step", 0.25)), fx.get("fmt", "comma"), oa, ob - oa))
            print(f"[stream] {c['id']}: counter keys (output s -> value): " + ", ".join(f"{a:.2f}->{v:,.0f}" for a, v in keys)
                  + "  <- CHECK these are the member's real numbers")
            fx_marks.append({"t": round(min(ob - 0.2, oa + 1.0), 2), "label": "counter"}); fx_spans.append((oa, ob, "counter"))
        elif t == "chat":
            msgs = load_chat(slug)
            jo = (jl(P(slug, "job.json"), {}) or {}).get("options")
            allowed = bool(jo.get("chat_names")) if isinstance(jo, dict) else bool(cj.get("chat_names", False))   # the MEMBER's choice
            if not allowed and fx.get("anon") is False:
                print(f"[stream] chat fx {k}: usernames stay anonymous - the member did not tick \"Show chat usernames\"")
            pick = chat_pick(msgs, float(fx.get("from", fx["a"])), int(fx.get("n", 8)), anon=(not allowed) or bool(fx.get("anon", False)))
            if not pick:
                print(f"[stream] chat fx {k}: no usable chat messages around {fx.get('from', fx['a'])} s (projects/{slug}/chat.json: "
                      f"python -m studio.clipper chat {slug} <file>)"); continue
            d = ob - oa; cid = f"ch{k}"
            rows = "".join(f'<div class="m" id="{cid}m{j}"><b style="color:{CHAT_COLORS[j % len(CHAT_COLORS)]}">{esc(m["name"])}</b>{esc(m["msg"])}</div>'
                           for j, m in enumerate(pick))
            els.append(f'<div class="clip" id="{cid}" style="inset:0;z-index:23" data-start="{oa:.3f}" data-duration="{d:.3f}" data-track-index="{700 + k}">'
                       f'<div class="schd"></div><div class="schat" style="left:{(CW - 660) // 2}px;top:{int(CH * 0.24)}px">{rows}</div></div>')
            js.append(f'tl.set("#vw",{{filter:"blur(7px) brightness(.8)"}},{oa:.3f});tl.set("#vw",{{filter:"none"}},{ob:.3f});')
            span = max(0.3, d * 0.75)
            for j in range(len(pick)):
                tj = oa + 0.15 + span * j / max(len(pick), 1)
                js.append(f'tl.fromTo("#{cid}m{j}",{{opacity:0,y:16}},{{opacity:1,y:0,duration:0.16,ease:"power2.out"}},{tj:.3f});')
            fx_marks.append({"t": round(oa + d * 0.8, 2), "label": f"chat x{len(pick)}"}); fx_spans.append((oa, ob, "chat"))
        elif t in C.ENGINE_FX:
            if CH != 1920 and t != "subline":
                print(f"[stream] {t} fx works on the 9:16 canvas only (this style is {CW}x{CH}) - skipped"); continue
            lab = C.engine_fx(slug, c, st, fx, k, oa, ob, hf, els, js, ectx)
            if lab:
                fx_marks.append({"t": round((oa + ob) / 2, 2), "label": lab}); fx_spans.append((oa, ob, t))
        elif t == "broll":
            fx_spans.append((oa, ob, "broll"))
            bsrc = C.media_path(slug, fx["src"]); dst = os.path.join(hf, "media", f"br{k}.mp4")
            fxx, fxy = float(fx.get("x", 0.5)), float(fx.get("y", 0.5))
            gr = {"bw": ",hue=s=0", "sepia": ",colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131"}.get(fx.get("grade"), "")
            vf = f"scale={CW}:{CH}:force_original_aspect_ratio=increase,crop={CW}:{CH}:(iw-{CW})*{fxx}:(ih-{CH})*{fxy},setsar=1{gr}"
            if bsrc.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", bsrc, "-t", f"{ob - oa + 0.2:.2f}", "-vf", vf + f",zoompan=z='min(zoom+0.0012,1.15)':d=1:"
                     f"x='(iw-iw/zoom)*{fxx}':y='(ih-ih/zoom)*{fxy}':s={CW}x{CH}:fps={fps}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(fps), dst])
            else:
                run(["ffmpeg", "-v", "error", "-y", "-ss", f"{fx.get('start', 0)}", "-i", bsrc, "-t", f"{ob - oa + 0.2:.2f}", "-an", "-vf",
                     vf + ",tpad=stop_mode=clone:stop_duration=3", "-t", f"{ob - oa + 0.2:.2f}", "-r", str(fps), "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", dst])
                js.append(f'tl.fromTo("#br{k}",{{scale:1}},{{scale:1.06,duration:{ob - oa:.3f},ease:"none"}},{oa:.3f});')
            els.append(f'<div class="clip vid" style="z-index:8" id="brw{k}" data-start="{oa:.3f}" data-duration="{ob - oa:.3f}" data-track-index="6"><video id="br{k}" class="clip" '
                       f'data-start="{oa:.3f}" data-duration="{ob - oa:.3f}" data-track-index="7" muted playsinline src="media/br{k}.mp4" data-volume="0"></video></div>')
            if auto_ok:
                snd_auto(oa - 0.1, C._sfx_kind(st, "broll", None), 0.22)
            fx_marks.append({"t": round((oa + ob) / 2, 2), "label": fx.get("term") or os.path.basename(bsrc)[:24], "score": fx.get("score")})
        else:
            from studio import shortstyles as SS
            fn = SS.DEVICES.get(t)
            if not fn or t in ("split", "card", "number"):
                print(f"[stream] unknown fx type {t}"); continue
            prm = C._abs({x: y for x, y in fx.items() if x not in ("type", "a", "b", "auto", "term", "score", "fit", "src_times", "on_stage", "delay")})
            if fx.get("src_times"):                       # device paths / keys given in SOURCE seconds
                for key in ("path", "spath", "keys"):
                    if isinstance(prm.get(key), list):
                        mp = []
                        for p_ in prm[key]:
                            ot = C.to_out(pieces, float(p_[0]), "next")
                            if ot is not None:
                                mp.append([round(ot + h0, 3)] + list(p_[1:]))
                        prm[key] = mp
            if t == "badge" and CH != 1920 and prm.get("y") is None and prm.get("pos", "bottom") in ("bottom", "bl", "br"):
                prm["y"] = CH - 90 - int(prm.get("size", 130)) // 2
            if t == "emoji" and prm.get("y") is None and CH != 1920:
                prm["y"] = int(CH * 0.45)
            fn(dev, oa, ob - oa, **prm)
            fx_marks.append({"t": round((oa + ob) / 2, 2), "label": t}); fx_spans.append((oa, ob, t))
        if fx.get("on_stage") and t not in ("counter",) and len(els) > n0:
            new = els[n0:]
            stage_extra.extend(e for e in new if e and not e.startswith("<audio"))
            els[n0:] = [e for e in new if e and e.startswith("<audio")]
    for a, b in dev.caps_off:
        js.append(f'tl.set(".cap",{{opacity:0}},{a:.3f});tl.set(".cap",{{opacity:1}},{b:.3f});')
    # ---- the end: loop / fade / hold / verdict
    if end == "loop" and words:
        l3 = " ".join(w["w"] for w in words[-4:]); f3 = " ".join(w["w"] for w in words[:4])
        print(f"[stream] {c['id']}: loop  ...{l3} | {f3}...  (the last frame must lead back into frame 0)")
    fade = 0.0
    if hold:
        js.append(f'tl.fromTo("#vw",{{filter:"blur(8px)"}},{{filter:"blur(0px)",duration:0.25,ease:"power2.out",immediateRender:false}},{talk_end + t1:.3f});'
                  f'tl.set("#vw",{{filter:"none"}},{talk_end + t1 + 0.26:.3f});')
        if st.get("end_grade") or end == "hold":
            flt = {"dark": "grayscale(.8) brightness(.55) contrast(1.2)"}.get(st.get("end_grade", "dark"), "grayscale(.8) brightness(.55) contrast(1.2)")
            js.append(f'tl.set("#v",{{filter:"{flt}"}},{talk_end + t1:.3f});')
        if end == "verdict":
            els.append(f'<div class="clip svign" id="svg" data-start="{talk_end + t1:.3f}" data-duration="{hold:.3f}" data-track-index="58"></div>')
            js.append(f'tl.fromTo("#svg",{{opacity:0}},{{opacity:1,duration:0.4,ease:"power1.out"}},{talk_end + t1:.3f});')
        vd = next((l for l in labels if l.get("verdict")), None)
        emo = (vd or {}).get("emoji") or (c.get("end_emoji") or st.get("end_emoji"))
        if emo:
            from studio import shortstyles as SS
            te = min(((vd or {}).get("_typed_end") or (talk_end + t1)) + 0.12, total - 0.9)
            sz = int(c.get("end_emoji_size", 400 if end == "hold" else 130))
            ey = int(min(((vd or {}).get("_y") or CH * 0.4) + (sz * 0.9 + 40 if vd and vd.get("text") else 0), CH - sz * 0.6)) if vd else int(CH * 0.46)
            SS.DEVICES["emoji"](dev, te, max(0.4, total - te), char=emo, x=CW // 2, y=ey, size=sz, **{"in": "slam"})
            fx_ev.append({"type": "emoji_slam", "a": round(te, 3), "b": round(total, 3)})
            fx_marks.append({"t": round(min(total - 0.1, te + 0.5), 2), "label": "end " + ("verdict" if end == "verdict" else "stamp")})
        elif end == "verdict":
            print(f"[stream] WARNING {c['id']}: end \"verdict\" without a verdict - give the short \"verdict\": {{\"text\": \"...\", \"emoji\": \"😂\"}}")
    if end in ("fade", "verdict"):
        fd = min(0.8, total / 4); fade = float(mopts.get("fade_out", 1.0)) if end == "fade" else fd
        els.append(f'<div class="clip" id="endfade" style="inset:0;background:#000;opacity:0;z-index:60" data-start="{total - fd:.3f}" data-duration="{fd:.3f}" data-track-index="50"></div>')
        js.append(f'tl.fromTo("#endfade",{{opacity:0}},{{opacity:1,duration:{fd:.3f},ease:"none"}},{total - fd:.3f});')
    # ---- payoff boom (crew): one sub-bass impact 0.3 s after the payoff, nothing else
    if payoff == "boom":
        if pay_t is None:
            print(f"[stream] WARNING {c['id']}: payoff \"boom\" needs the short's \"payoff\": <source s of the punchline>")
        else:
            snd_file(pay_t + 0.3, c.get("boom_file", st.get("boom_file", "impact-muaaz-cavernous-low-end-boom.wav")), float(st.get("boom_vol", 0.5)))
            fx_marks.append({"t": round(pay_t + 0.5, 2), "label": "payoff boom"})
    # ---- the stage wrapper (footage + on-stage fx) and the audio
    els[stage_i] = (f'<div id="stage" class="clip" data-start="0" data-duration="{total}" data-track-index="2" '
                    f'style="position:absolute;inset:0;overflow:hidden">{vw}{"".join(stage_extra)}</div>')
    if strip_wanted(slug) and strip_audio(slug, pieces, h0, t1, hold, base[:-4] + ".mp3"):
        print(f"[stream] {c['id']}: the stream's music lowered (Demucs stems) - the room sound drops with it")
    masked = [(w["s"] - 0.03, w["e"] + 0.03) for w in words if w.get("masked")]
    amode = rules_censor(slug, st)
    if masked and amode in ("mute", "beep"):
        censor_audio(base[:-4] + ".mp3", masked, amode)
        print(f"[stream] {c['id']}: {len(masked)} swear(s) {'muted' if amode == 'mute' else 'beeped'} in the audio")
    loud = float(st.get("loudness", -16))
    if mixing:
        from studio.shorts import mix_audio
        drop = pay_t if payoff == "drop" else (talk_end if tail else None)
        mus = C._music_file(slug, msel, hf, total, drop, c.get("mood", cj.get("mood")), mopts["bpm"])
        B = 10 ** (mopts["bed_db"] / 20)
        gain = f"{B:.5f}"
        stops = []
        for sa, sd in mopts.get("stops") or []:
            ot = C.to_out(pieces, float(sa), "next")
            if ot is not None:
                stops.append((ot + h0, float(sd)))
        if stops:
            gain += "*" + "*".join(f"(1-between(t,{a:.3f},{a + d:.3f}))" for a, d in stops)
        mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, base[:-4] + ".mp3", mus, 0, None, [], sfx_mix, lufs=loud if "loudness" in st else -14.0,
                  gain=gain, end_fade=fade)
        els.append(f'<audio id="vo" class="clip" data-start="0" data-duration="{total}" data-track-index="30" src="media/mix.m4a" data-volume="1"></audio>')
    elif sfx_mix:                                        # no music, but sounds (payoff boom, glitch / burn sfx): voice + sfx, one master
        from studio.shorts import mix_audio
        mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, base[:-4] + ".mp3", None, 0, None, [], sfx_mix, lufs=loud, end_fade=fade)
        els.append(f'<audio id="vo" class="clip" data-start="0" data-duration="{total}" data-track-index="30" src="media/mix.m4a" data-volume="1"></audio>')
    else:
        loudnorm2(base[:-4] + ".mp3", loud)
        if fade:
            tmp = base[:-4] + ".fade.mp3"
            run(["ffmpeg", "-v", "error", "-y", "-i", base[:-4] + ".mp3", "-af", f"afade=t=out:st={max(total - fade, 0):.3f}:d={fade:.3f}", "-b:a", "192k", tmp])
            os.replace(tmp, base[:-4] + ".mp3")
        els.append(f'<audio id="vo" class="clip" data-start="0" data-duration="{total}" data-track-index="30" src="media/base.mp3" data-volume="1"></audio>')
    # ---- the [lessons] line + clip.json + the page
    les = stream_lessons(c, st, words, total, talk_end, fx_spans, pieces, frames, cstats, n_dip, labels, end, hold, cast)
    json.dump({"pieces": pieces, "frames": frames, "words": words, "total": total, "head": h0, "talk_end": talk_end, "mixed": mixing,
               "fx": fx_marks, "style": st.get("id"), "lessons": les, "loop": end == "loop", "canvas": [CW, CH], "fps": fps,
               "sound": st.get("sound"), "loudness": loud, "auto_sfx": n_auto[0],
               "sound_note": st.get("sound_note"), "sound_bed": st.get("sound_bed"), "payoff_t": round(pay_t, 3) if pay_t is not None else None,
               "engine": "stream", "fx_events": fx_ev,
               "cast": cast, "labels": [{k: v for k, v in l.items() if not k.startswith("_")} for l in labels],
               "end": end, "end_hold": hold, "variant": c.get("variant")},
              open(os.path.join(hf, "clip.json"), "w", encoding="utf-8"), ensure_ascii=False)
    sty = dict(st)
    faces = list(sty.get("faces", [])) + ENGINE_FACES
    if dev.n:
        from studio import shortstyles as SS
        faces += [f for f in SS.FACES if f not in faces]
    if ectx["fonts"]:
        faces.append(("CSub", "Montserrat-ExtraBold.ttf", "800"))
    sty.update(faces=faces, css=C.ENGINE_CSS + STREAM_CSS + st.get("css", ""))
    C.page(hf, sty, CW, CH, total, [e for e in els if e], js, fps=fps if fps != 30 else None)
    kinds = {}
    for f in frames:
        kinds[f["kind"]] = kinds.get(f["kind"], 0) + 1
    print(f"[stream] {c['id']}: {len(pieces)} pieces, {total:.1f}s ({CW}x{CH}, {fps} fps), frames {kinds}, {jumps} jump punches, "
          f"{cstats['groups']} captions + {cstats['labels']} labels, sound {'raw' if (st.get('sound') == 'raw' and not mixing) else ('mix' if mixing else 'clip')}"
          f" {loud:g} LUFS" + (f", variant {c['variant']}" if c.get("variant") else ""))


def _density(slug, c, st, pieces, h0, talk_end, total, cj):
    """the density guard on the graphic fx only: zoom / grade / sfx / counter are camera motion, colour, sound or the live badge;
    labels are the caption layer (never fx)"""
    from studio import density as DG
    strict = C.STRICT or os.environ.get("RONA_DENSITY_STRICT") == "1"
    L = DG.limits(P(slug), cj or {}, c, strict=strict)
    beats = []
    for k, fx in enumerate(c.get("fx", [])):
        if fx["type"] in NO_GFX or fx["type"] == "subline":
            continue
        if fx["type"] == "talkfx":                        # never rendered by the stream styles (engine_fx says so): not a graphic here
            continue
        if fx.get("a") == "end":
            continue                                      # the end card is the verdict, not an accent
        oa = C.to_out(pieces, float(fx["a"]), "next")
        ob = (total - h0) if fx.get("b") == "end" else C.to_out(pieces, float(fx.get("b", fx["a"])), "prev")
        if oa is None:
            continue
        if ob is None or ob - oa < 0.3:
            ob = oa + max(0.3, float(fx.get("in", 0.25)) + float(fx.get("out", 0.15)) if fx["type"] == "dip" else 0.4)
        foot = fx["type"] in ("react", "split", "photo_top")
        full = foot or fx["type"] in ("broll", "chat")
        beats.append(dict(fx, k=k, t=round(oa + h0, 3), e=round(ob + h0, 3), full=full, **({"kind": "broll"} if foot else {})))
    mg = float(st.get("density_merge", 0) or 0)
    if mg and beats:                                      # one device made of parts (the ladder's dip + ellipse + burn chapter turn)
        beats.sort(key=lambda b: b["t"]); merged = [dict(beats[0], ks=[beats[0]["k"]])]
        for b in beats[1:]:
            m = merged[-1]
            if b["t"] - m["e"] < mg and not b.get("full") and not m.get("full") and max(m["e"], b["e"]) - m["t"] <= 3.0:
                m["e"] = max(m["e"], b["e"]); m["ks"].append(b["k"]); m["type"] = m["type"].split("+")[0] + "+"
            else:
                merged.append(dict(b, ks=[b["k"]]))
        beats = merged
    os.makedirs(P(slug, "out"), exist_ok=True)
    _, removed, _, _ = DG.guard(c["id"], beats, total, L, out=P(slug, "out", f"density_{c['id']}.json"))
    return {k for b in removed for k in b.get("ks", [b["k"]])}


def stream_lessons(c, st, words, total, talk_end, fx_spans, pieces, frames, cstats, n_dip, labels, end, hold, cast):
    """research/stream_clips/LESSONS.md section 6 acceptance numbers -> printed + saved in clip.json"""
    ck = st.get("checks") or {}
    out = []
    lo, hi = ck.get("length", [18, 60])
    out.append(f"length {total:.1f}s ({'OK' if lo <= total <= hi else f'outside {lo}-{hi} s'})")
    first = words[0]["s"] if words else 0
    lim = ck.get("first_caption", 0.15)
    out.append(f"first word at {first:.2f}s" + ("" if first <= lim else f" - cut in ON the trigger (<= {lim} s)"))
    last = words[-1]["e"] if words else talk_end
    tail = talk_end - last
    if end == "loop":
        out.append(f"loop end {tail:.2f}s after the last word")
    elif hold:
        out.append(f"end hold {hold:.1f}s ({end})")
    else:
        ok = tail <= 0.35 or 0.55 <= tail <= 2.0
        out.append(f"end {tail:.2f}s after the last word" + ("" if ok else " - 0.1-0.3 s after the last line, or hold the reaction face 0.6-1.9 s"))
    kinds = [f for f in frames if f.get("kind") != "hold"]
    dur = lambda kind: sum(min(f["b"], 1e9) - f["a"] for f in kinds if f.get("kind") == kind)
    talk = max(talk_end, 0.1)
    if any(f.get("kind") == "window" for f in kinds):
        wp = 100 * dur("window") / talk
        mx = ck.get("window_max")
        out.append(f"window {wp:.0f}%" + (f" - WARNING over {mx} % (the window is for group moments / attempts / the answer)" if mx and wp > mx else ""))
    if n_dip:
        mx = ck.get("dips_max")
        out.append(f"{n_dip} dips" + (f" - WARNING max {mx}, only right before a refusal / reaction" if mx and n_dip > mx else ""))
    if cstats.get("labels"):
        out.append(f"{cstats['labels']} labels ({100 * cstats['label_s'] / talk:.0f}% of the talk)")
    short = []
    for l in labels:                                      # a typed label needs its typing time + ~0.6 s to be READ before it goes
        if l.get("verdict") or not l.get("text"):
            continue
        rest = l["ob"] - (l.get("_typed_end") or l["oa"])
        if rest < 0.6 or l["ob"] - l["oa"] < 0.5:
            short.append(f"'{str(l['text'])[:18]}' {l['ob'] - l['oa']:.2f}s on screen, {max(rest, 0):.2f}s after typing")
    if short:
        out.append("WARNING labels too short to read (give them >= 0.6 s after the last letter: a later \"b\", or fewer letters): "
                   + "; ".join(short[:3]))
    lr = ck.get("labels")
    if lr and not (lr[0] <= cstats.get("labels", 0) <= lr[1]):
        out.append(f"WARNING {cstats.get('labels', 0)} stage directions (this style: {lr[0]}-{lr[1]})")
    if (st.get("caption") or {}).get("speaker_colors"):
        used = {w.get("who") or "A" for w in words} | {l.get("who") for l in labels if l.get("who")}
        out.append("voices " + ", ".join(f"{k}={v.get('color')}" for k, v in sorted(cast.items()) if k in used))
    if end == "verdict" and not any(l.get("verdict") for l in labels):
        out.append("WARNING no verdict card")
    gaps = []
    for i in range(1, len(words)):
        g = words[i]["s"] - words[i - 1]["e"]
        if g > 1.5 and not any(l["oa"] <= words[i - 1]["e"] + 0.3 and l["ob"] >= words[i]["s"] - 0.3 for l in labels if not l.get("verdict")):
            gaps.append(round(words[i - 1]["e"], 1))
    if ck.get("cover_silence") and gaps:
        out.append(f"WARNING silences > 1.5 s with no stage direction at {gaps[:4]}")
    br = sum(min(b, total) - max(a, 0) for a, b, k in fx_spans if k == "broll")
    if br or ck.get("broll_pct"):
        out.append(f"b-roll {100 * br / max(total, 1):.0f}%")
        rng = ck.get("broll_pct")
        if rng and not (rng[0] <= 100 * br / max(total, 1) <= rng[1]):
            out.append(f"WARNING b-roll outside {rng[0]}-{rng[1]} % (every claim needs its literal insert)")
    shots = len(pieces) + sum(1 for x in fx_spans if x[2] in ("broll", "react", "split", "chat")) * 2
    out.append(f"visual change every {total / max(shots, 1):.1f}s")
    print(f"[lessons] {c['id']}: " + " | ".join(out))
    return out


# ================================================================ STREAM MOMENT PICKING (LESSONS section 3)
STREAM_TURN = re.compile(r"\b(wait|nah|no way|bro|yo|what|stop|oh my god|omg|bruh|hold on|are you serious|let's go|no no)\b", re.I)
ALERT_RX = re.compile(r"\b(donat\w*|subscrib\w*|gift\w*|bits|tier \d|sub goal|resub\w*|follow(?:ed|ing)? the channel|thanks? (?:you )?for the "
                      r"(?:sub|follow|bits|dono|donation|raid|prime)|raid\w*|sponsor\w*|use (?:my )?code|promo code|link in (?:the )?(?:bio|description)|"
                      r"prime gaming|hype train)\b", re.I)
CALL_RX = re.compile(r"\bclip (?:it|that|this)\b|\bclipped\b|\bsomebody clip\b", re.I)
EMOTE_RX = re.compile(r"(\bLUL\w*|KEKW|OMEGALUL|LMAO+|\bLOL+\b|\bW\b|\bL\b|\?\?+|💀|😂|🤣|😭|PogU?|monkaS|Kappa|\bCLIP IT\b|HAHA\w*|xD)", re.I)
NUMWORD = re.compile(r"\d|\b(hundred|thousand|million|billion|percent|dollars?|bucks|grand)\b", re.I)


STREAM_TURN2 = re.compile(r"\b(wait|nah|no way|bro|yo|stop|oh my god|omg|bruh|hold on|are you serious|let's go|no no|no|nope|never|wrong|"
                          r"actually|seriously|impossible|insane|crazy|no chance|what the|what(?=\s*[?!]))\b", re.I)    # "what?!", not every "what"
SHOW_IDIOM = re.compile(r"\b(?:big|other|a|first|upper|second|helping)\s+hands?\b|\bhands? (?:it|down|over)\b|\bon hand\b", re.I)
_MEDIA = (".m4a", ".mp3", ".wav", ".opus", ".webm", ".mp4", ".mkv", ".mov", ".m4v", ".aac", ".ogg")


def _src_for_scan(slug):
    """the file streamhooks scans + its timeline: podcast.* (the video, FILE seconds - the time words.json / faces.json / the clips
    use; chat.json is shifted by window.json vod_a) as soon as it exists; stream_audio.* (the sound-only download, VOD seconds) only
    while there is no video yet. -> (path, "file" | "vod")"""
    vid = [f for f in glob.glob(P(slug, "podcast.*")) if f.lower().endswith(_MEDIA)]
    if vid:
        return sorted(vid)[0], "file"
    fs = [f for f in glob.glob(P(slug, "stream_audio.*")) if f.lower().endswith(_MEDIA)]
    if fs:
        return sorted(fs)[0], "vod"
    sys.exit(f"no stream_audio.* or podcast.* in projects/{slug}")


def spikes(db, k=5, med_s=60.0, hop=0.1, thr=5.0):
    """loudness SPIKES: windows where the 0.5 s RMS is >= the local (sliding 60 s) median + thr dB -> ([(peak_i, over_db, median_db)],
    0.5 s RMS, local median). A file shorter than the median window uses its own median (a 15 s clip = the clip's median)."""
    import numpy as np
    r5 = win_db(db, k)
    size = int(med_s / hop) | 1
    if len(db) <= size:
        med = np.full(len(db), float(np.median(db)) if len(db) else 0.0)
    else:
        from scipy.ndimage import median_filter
        med = median_filter(db, size=size, mode="nearest")
    if len(db):                                           # a floor: on digital silence (a broadcast between lines, the end of a file) the
        med = np.maximum(med, max(-60.0, float(np.median(db)) - 12.0))   # local median sat at -90 dB and any sound scored +20..+71 dB
    over = r5 - med
    on = over >= thr
    out, i, n = [], 0, len(db)
    while i < n:
        if on[i]:
            j = i
            while j + 1 < n and (on[j + 1] or (j + 2 < n and on[j + 2])):
                j += 1
            p = i + int(np.argmax(over[i:j + 1]))
            out.append((p, float(over[p]), float(med[p])))
            i = j + 1
        else:
            i += 1
    return out, r5, med


def _laugh_like(path, t0, t1):
    """laughter rhythm: 3-7 Hz amplitude modulation of the 20 ms envelope in [t0, t1] (pitched bursts every ~0.15-0.3 s) -> 0-1"""
    import numpy as np
    db = audio_db(path, max(0.0, t0), t1, hop=0.02)
    if len(db) < 40:
        return 0.0
    e = 10 ** (db / 20); e = e - e.mean()
    sp = np.abs(np.fft.rfft(e * np.hanning(len(e)))) ** 2
    fr = np.fft.rfftfreq(len(e), 0.02)
    band = sp[(fr >= 3) & (fr <= 7)].sum(); tot = sp[(fr >= 0.5) & (fr <= 20)].sum() + 1e-12
    return float(band / tot)


def loud_run(r5, med, p, hop=0.1, over=5.0, gap=2):
    """the loud stretch AROUND a peak: frames >= median + over dB, gaps <= gap frames bridged -> (t0, t1) in file seconds"""
    n = len(r5); i0 = i1 = p
    k = 0
    while i0 > 0 and k <= gap:
        i0 -= 1; k = 0 if r5[i0] >= med[i0] + over else k + 1
    i0 += k
    k = 0
    while i1 < n - 1 and k <= gap:
        i1 += 1; k = 0 if r5[i1] >= med[i1] + over else k + 1
    i1 -= k
    return i0 * hop, (i1 + 1) * hop


def room_reacts(path, tp, loud_s, words=None, span=None):
    """the room reacting after a peak WITHOUT an audio tagger: a loud stretch (>= 0.8 s) that is NOT speech. With words: < 40 % of it is
    covered by transcribed words (a laugh / roar has none, or a hallucinated loop). Without: a continuous roar (the 20 ms envelope barely
    dips: p90 - p10 < 12 dB) or laugh-like bursts (3-7 Hz rhythm >= 0.45 with deep dips). -> reason or None"""
    import numpy as np
    if loud_s < 0.8:
        return None
    a, b = span or (tp, tp + min(4.0, loud_s))
    if words is not None:
        cov = sum(max(0.0, min(w["e"], b) - max(w["s"], a)) for w in words)
        return f"loud {loud_s:.1f}s, only {100 * cov / max(b - a, 0.1):.0f}% words" if cov / max(b - a, 0.1) < 0.4 else None
    db = audio_db(path, max(0.0, a), b, hop=0.02)
    if len(db) < 30:
        return None
    depth = float(np.percentile(db, 90) - np.percentile(db, 10))
    if depth < 12:
        return f"continuous roar {loud_s:.1f}s (dips {depth:.0f} dB)"
    lr = _laugh_like(path, a, max(b, a + 2.0))
    return f"laugh-like bursts ({lr:.2f})" if lr >= 0.45 else None


def _tagger():
    """the AudioSet tagger (AST) if it is ALREADY on this PC (never downloaded here: check its licence on its model page first)"""
    try:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        from studio.torchguard import before_torch; before_torch("the sound tagger")
        from transformers import pipeline
        return pipeline("audio-classification", model="MIT/ast-finetuned-audioset-10-10-0.4593", device=-1, model_kwargs={"local_files_only": True})
    except Exception as e:
        print(f"[streamhooks] AudioSet tagger not on this PC ({str(e)[:70]}) - laughter / crowd from the loudness shape instead")
        return None


def _tag_window(tg, path, t0, t1):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t0, 0):.3f}", "-t", f"{t1 - t0:.3f}", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, "<i2").astype(np.float32) / 32768.0
    if len(x) < 8000:
        return {}
    res = tg({"raw": x, "sampling_rate": 16000}, top_k=15)
    return {r["label"].lower(): r["score"] for r in res}


def streamhooks(slug, window=None, top=20, tagger=False):
    """stream moment candidates scored by LESSONS 3c (printed + projects/<slug>/moments.json)"""
    import numpy as np
    path, tl = _src_for_scan(slug)
    vod_a = float(((jl(P(slug, "window.json"), {}) or {}).get("vod_a")) or 0) if tl == "file" else 0.0
    jw = (((jl(P(slug, "job.json"), {}) or {}).get("options")) or {}).get("window")
    if jw and tl == "file" and not os.path.exists(P(slug, "window.json")) and not window:
        print(f"[streamhooks] WARNING: the member asked for only {fmt_t(jw[0])}-{fmt_t(jw[1])} of this stream, but podcast.* is still the whole "
              f"recording: run python -m app.podcast fetch {slug} --window {fmt_t(jw[0])}-{fmt_t(jw[1])} first (it cuts that part out)")
    a0, b0 = (hms(window[0]), hms(window[1])) if window else (None, None)
    print(f"[streamhooks] scanning {os.path.basename(path)}" + (f" {fmt_t(a0)}-{fmt_t(b0)}" if window else " (whole file)")
          + (" - times are VOD seconds (sound only, no video yet)" if tl == "vod" else
             f" - times are seconds of podcast.mp4 (= VOD second {fmt_t(vod_a)} + t: the window you downloaded)" if vod_a else "") + " ...", flush=True)
    db = audio_db(path, a0, b0)
    off = a0 or 0.0; hop = 0.1
    if len(db) < 30:
        sys.exit("[streamhooks] not enough audio")
    sp, r5, med = spikes(db)
    W = jl(P(slug, "words.json"), {}) or {}
    W = C.fixed_words(slug) if (W.get("words") and tl == "file") else []      # words / faces / chat all on the scanned file's timeline
    starts = [w["s"] for w in W]
    fc = (jl(P(slug, "faces.json"), {}) or {}) if tl == "file" else {}
    FW = float(((jl(P(slug, "info.json"), {}) or {}).get("w")) or 1920)
    span_s = len(db) * hop
    ncut = len([x for x in fc.get("cuts", []) if off <= x <= off + span_s])
    multicam = ncut / max(span_s / 60.0, 0.5) > 3.0           # > 3 camera cuts / min: an edited / multi-camera stream - a cut is not motion
    if fc.get("samples") and multicam:
        print(f"[streamhooks] {ncut} camera cuts in {span_s / 60:.0f} min: a multi-camera stream - MOTION is off, FACE only away from cuts")
    chat = load_chat(slug)
    crate = None
    if chat:
        ts = np.array(sorted(m["t"] for m in chat))
        dur = max(ts[-1] - ts[0], 60.0)
        crate = len(ts) / dur * 17.0                      # median-ish messages per 17 s window (the mean as a robust-enough baseline)
        hist = np.histogram(ts, bins=max(1, int(dur / 17)))[0]
        crate = float(np.median(hist)) if len(hist) > 5 else crate
    tg = _tagger() if tagger else None
    import bisect

    def words_in(t0, t1):
        i, j = bisect.bisect_left(starts, t0), bisect.bisect_right(starts, t1)
        return W[i:j]
    S = C._sents_full(W) if W else []
    loops = unreliable(W) if W else []                    # hallucinated loops (crowd audio) are not speech
    sstarts = [s["s"] for s in S]
    end_s = off + len(db) * hop

    def hold_len(ci, co, first):
        """a single moment runs 10-20 s (Crew Colors 9-20 s): reach back to an earlier sentence start (the trigger's setup), else 10 s
        before the cut-out; at the start of the file, forward to a sentence end instead"""
        if co - ci >= 10.0:
            return ci, co, first
        lo = max(off, co - 18.0)
        back = [x["s"] - 0.1 for x in S if lo <= x["s"] - 0.1 <= co - 10.0] if W else []
        if back:
            ci = max(back); first = next((x["txt"] for x in S if abs(x["s"] - 0.1 - ci) < 1e-6), first)
        elif co - 10.0 >= off:
            ci = co - 10.0
        else:                                             # the file starts here: the moment runs on instead
            ci = max(off, ci)
            fwd = [w["e"] + 0.25 for w in W if ci + 10.0 <= w["e"] + 0.25 <= ci + 16.0 and w["w"][-1:] in ".?!"] if W else []
            co = min(fwd) if fwd else min(end_s, ci + 10.0)
        return ci, co, first
    cands = []
    for p, over, m in sorted(sp, key=lambda x: -x[1])[:max(40, top * 2)]:
        tp = off + p * hop
        sc, why = 0, []
        if over >= 8:
            sc += 2; why.append(f"LOUD +{over:.1f} dB")
        elif over >= 5:
            sc += 1; why.append(f"loud +{over:.1f} dB")
        # after the peak: a sustained loud stretch / laughter rhythm = the room reacting (crowd / laugh)
        i1 = min(len(db), p + 40)
        loud_after = float(np.sum(r5[p:i1] >= med[p:i1] + 6)) * hop
        crowd = None
        if tg is not None:
            tags = _tag_window(tg, path, tp - 0.5, tp + 3.5)
            lf = max([v for k_, v in tags.items() if any(x in k_ for x in ("laugh", "giggle", "chuckle"))] or [0])
            cf = max([v for k_, v in tags.items() if any(x in k_ for x in ("cheer", "crowd", "applause", "scream", "shout", "yell"))] or [0])
            if lf >= 0.3 or cf >= 0.3:
                crowd = f"tagger laugh {lf:.2f} / crowd {cf:.2f}"
        else:
            la, lb = loud_run(r5, med, p)
            la, lb = off + la, off + lb
            crowd = room_reacts(path, tp, lb - la, [w for w in words_in(la - 0.1, lb) if not any(a_ - 0.3 <= w["s"] <= b_ + 0.3 for _g, a_, b_, _n in loops)]
                                if W else None, span=(la, lb))
        if crowd:
            sc += 2; why.append("CROWD " + crowd)
        # the held breath: >= 0.4 s at <= median - 8 dB in the 3 s before the peak
        i0 = max(0, p - 30)
        q = (db[i0:p] <= med[i0:p] - 8)
        runmax, cur = 0, 0
        for v in q:
            cur = cur + 1 if v else 0; runmax = max(runmax, cur)
        if runmax * hop >= 0.4:
            sc += 1; why.append(f"BREATH {runmax * hop:.1f}s quiet before")
        # chat
        if chat and crate:
            n = sum(1 for mm in chat if tp + 3 <= mm["t"] <= tp + 20)
            if n >= 3 * max(crate, 1):
                sc += 2; why.append(f"CHAT x{n / max(crate, 1):.1f}")
                em = [mm for mm in chat if tp + 3 <= mm["t"] <= tp + 20 and EMOTE_RX.search(mm["msg"])]
                if len(em) >= 0.3 * n:
                    sc += 1; why.append(f"EMOTE {100 * len(em) / n:.0f}%")
            if any(CALL_RX.search(mm["msg"]) for mm in chat if tp <= mm["t"] <= tp + 30):
                sc += 2; why.append("CALL clip it (chat)")
        # words
        cut_in, cut_out, first = tp - 4.0, tp + 1.2, ""
        if not W:                                          # no words: the moment's first spike up to 12 s before, 4 s of lead-in
            fs = min([off + q * hop for q, _o, _m in sp if tp - 12.0 <= off + q * hop <= tp] or [tp])
            cut_in = fs - 4.0
            drop_i = next((j for j in range(p + 2, min(len(db) - 5, p + 40)) if np.all(r5[j:j + 5] < med[j:j + 5] + 2)), min(len(db) - 1, p + 19))
            cut_out = min(off + drop_i * hop + 0.3, tp + 1.9)
            cut_in, cut_out, first = hold_len(cut_in, cut_out, first)
        ws = words_in(tp - 8, tp + 6) if W else []
        if W:
            near = " ".join(w["w"] for w in words_in(tp - 3, tp + 3))
            tw = sorted({x.lower() for x in STREAM_TURN2.findall(near)})     # stream turn words only (the podcast TURN list matched "don't", "most")
            if tw or re.search(r"\?\s+(no|nope|nah)\b", near, re.I):
                sc += 1; why.append("TURN: " + (", ".join(tw[:3]) or "question -> no"))
            # the moment starts at its FIRST spike (the trigger shout / the offer) up to 12 s before the payoff peak; cut in on the
            # trigger line <= 6 s before that first spike (a 10-20 s single moment: trigger + turn early, payoff late)
            fs = min([off + q * hop for q, _o, _m in sp if tp - 12.0 <= off + q * hop <= tp] or [tp])
            k0 = bisect.bisect_left(sstarts, fs - 6.0)
            trig = next((s for s in S[k0:] if s["s"] <= fs - 0.6), None)
            if trig:
                cut_in = max(trig["s"] - 0.1, fs - 6.0); first = trig["txt"]
            elif ws:
                cut_in = max(ws[0]["s"] - 0.1, fs - 6.0); first = " ".join(w["w"] for w in ws[:10])
            lw = [w for w in words_in(tp - 0.2, tp + 3.0)]
            drop_i = next((j for j in range(p + 2, min(len(db) - 5, p + 40)) if np.all(r5[j:j + 5] < med[j:j + 5] + 2)), min(len(db) - 1, p + 19))
            e_drop = off + drop_i * hop
            last_e = max([w["e"] for w in lw if w["e"] <= e_drop + 0.3] or [tp])
            cut_out = min(e_drop + 0.3, max(last_e + 0.25, tp + 0.6), tp + 1.9 if not lw else last_e + 0.3)
            cut_out = max(cut_out, tp + 0.3)
            setup = fs - cut_in                            # the trigger -> first spike distance (before the length is held to 10 s)
            cut_in, cut_out, first = hold_len(cut_in, cut_out, first)
            if NUMWORD.search(" ".join(w["w"] for w in words_in(cut_in, cut_in + 3))):
                sc += 1; why.append("NUMBER in 3 s")
            toks = [C._norm(w["w"]).lower() for w in words_in(tp - 20, tp)]
            grams = {}
            for nn in (1, 2, 3):
                for j in range(len(toks) - nn + 1):
                    g = " ".join(toks[j:j + nn])
                    if nn == 1 and (g in C.COMMON or len(g) < 3):
                        continue
                    grams[g] = grams.get(g, 0) + 1
            rep = [g for g, v in grams.items() if v >= 3]
            if rep:
                sc += 1; why.append(f"REPEAT '{max(rep, key=lambda g: (len(g.split()), grams[g]))}'")
            show = sorted({C._norm(w["w"]).lower() for w in words_in(tp - 5, tp + 5)} & C.SHOWABLE)
            if show and SHOW_IDIOM.search(" ".join(w["w"] for w in words_in(tp - 5, tp + 5))):
                show = [x for x in show if x not in ("hand", "hands")]           # "give a big hand", "on the other hand"
            if show:
                sc += 1; why.append("SHOWABLE (said): " + ", ".join(show[:3]))
            if first and C.CONTEXT_OPEN.match(first.lower()):
                sc -= 2; why.append("CONTEXT '" + " ".join(first.split()[:3]) + "'")
            if setup > 5.0:
                sc -= 2; why.append(f"SETUP {setup:.1f}s before the first spike")
            around = " ".join(w["w"] for w in words_in(tp - 15, tp + 10))
            if ALERT_RX.search(around):
                sc -= 3; why.append("ALERT / sponsor: " + ALERT_RX.search(around).group(0))
            if CALL_RX.search(" ".join(w["w"] for w in words_in(tp, tp + 30))):
                sc += 2; why.append("CALL clip it (streamer)")
            if not words_in(tp - 6, tp + 6):
                st_ = float(np.std(db[max(0, p - 60):p + 60]))
                if st_ < 3.0:
                    sc -= 1; why.append("BED (no speech, steady sound)")
        # faces / motion near the peak: a NEW big face (the reactor walks in / turns to camera) on the same shot; a whip / jump on a
        # single-camera stream (scene cuts on a multi-camera stream are just the director switching cameras)
        if fc.get("samples"):
            cut_near = any(tp - 2 <= x <= tp + 2 for x in fc.get("cuts", []))
            nb = lambda lo, hi: [len([f for f in fs if f[2] > FW * 0.045]) for t, fs in fc["samples"] if lo <= t < hi]
            bef, aft = nb(tp - 2.5, tp), nb(tp, tp + 2.5)
            if bef and aft and not cut_near and sorted(aft)[len(aft) // 2] > sorted(bef)[len(bef) // 2]:
                sc += 1; why.append(f"FACE a new face ({sorted(bef)[len(bef) // 2]} -> {sorted(aft)[len(aft) // 2]})")
            if cut_near and not multicam:
                sc += 1; why.append("MOTION (whip / jump)")
        L_ = cut_out - cut_in
        kind = "single moment" if L_ <= 20 else "story beat"
        cands.append({"t": round(tp, 2), "score": sc, "why": why, "in": round(max(cut_in, off), 2), "out": round(cut_out, 2), "len": round(L_, 1),
                      "kind": kind, "first": first[:140], "over_db": round(over, 1)})
    # FLAT talk check: a long talk window whose loudest moment is < +3 dB over its median (the weakest reference)
    cands.sort(key=lambda x: (-x["score"], -x["over_db"]))
    picked = []
    for cd in cands:
        ov = lambda x: max(0.0, min(cd["out"], x["out"]) - max(cd["in"], x["in"])) / max(0.1, min(cd["len"], x["len"]))
        if any(abs(cd["t"] - x["t"]) < 8 or ov(x) > 0.6 for x in picked):     # the same moment found twice (two spikes, one clip)
            continue
        picked.append(cd)
        if len(picked) >= top:
            break
    # story chains (stream_sitcom): a payoff (the best candidate) + 2-4 earlier beats scoring >= 3 within 10 min before it, >= 20 s apart,
    # sharing a content word (people / an object / the premise); one chain per payoff, the best 3 by total score
    chains = []
    if W:
        good = sorted([x for x in cands if x["score"] >= 3], key=lambda x: x["t"])
        cw_ = lambda x: {C._norm(w["w"]).lower() for w in words_in(x["t"] - 10, x["t"] + 5) if len(C._norm(w["w"])) >= 4} - C.COMMON
        for pay in sorted(good, key=lambda x: -x["score"])[:10]:
            wp = cw_(pay); grp = [pay]
            for y in sorted([g for g in good if pay["t"] - 600 <= g["t"] < pay["t"] - 20], key=lambda g: -g["score"]):
                if len(cw_(y) & wp) >= 2 and all(abs(y["t"] - g["t"]) >= 20 for g in grp):     # 2+ shared words: one premise, not one word
                    grp.append(y)
                if len(grp) >= 5:
                    break
            if len(grp) >= 3:
                grp.sort(key=lambda g: g["t"])
                if not any({g["t"] for g in grp} <= {g["t"] for g in ch} for ch in chains):
                    chains.append(grp)
        chains = sorted(chains, key=lambda ch: -sum(g["score"] for g in ch))[:3]
    clip_worthy = 5 if chat else 4
    print(f"\n[streamhooks] {len(sp)} loudness spikes, top {len(picked)} candidates (clip-worthy >= {clip_worthy}"
          f"{' with a chat log' if chat else ' without a chat log'}; words {'yes' if W else 'NO - run ingest on the window for turn / number / alert signals'};"
          f" faces {'yes' if fc.get('samples') else 'no'}):")
    for cd in picked:
        style = "stream_crew" if cd["len"] <= 20 else "stream_sitcom (as one beat of a story)"
        print(f"\n[{cd['score']:+d}] peak {fmt_t(cd['t'])} ({cd['t']:.1f}s)  cut-in {cd['in']:.2f}  cut-out {cd['out']:.2f}  ({cd['len']:.0f} s {cd['kind']}) -> {style}")
        if cd["first"]:
            print(f"   trigger: {cd['first']}")
        print(f"   why:     {'; '.join(cd['why']) or '-'}")
    if chains:
        print("\nstory chains (stream_sitcom: setup -> escalation -> turn -> payoff -> reaction; payoff in the last 25-40 %):")
        for ch in chains[:5]:
            print("   " + " -> ".join(f"{fmt_t(g['t'])} ({g['score']:+d})" for g in ch))
    flat = float(np.max(r5) - np.median(db)) if len(db) else 0
    if flat < 3:
        print(f"\n[streamhooks] FLAT: the loudest moment is only +{flat:.1f} dB over the median - a flat monologue (the weakest reference): "
              f"stream_talk only with a visual answer (b-roll proof / a payoff montage)")
    for cd in picked:                                     # both clocks: t / in / out = seconds of the scanned file, vod_* = the VOD
        cd.update(vod_t=round(cd["t"] + vod_a, 2), vod_in=round(cd["in"] + vod_a, 2), vod_out=round(cd["out"] + vod_a, 2))
    json.dump({"source": os.path.basename(path), "timeline": "vod" if tl == "vod" else "file", "vod_a": vod_a,
               "note": ("t / in / out = VOD seconds (the sound-only scan): download the video window around them with "
                        "`python -m app.podcast fetch <slug> --window a-b`, then run streamhooks again (clips.json segments = podcast.mp4 seconds)")
               if tl == "vod" else "t / in / out = podcast.mp4 seconds (clips.json segments use them as they are); vod_* = the same moment in the VOD",
               "window": [a0, b0] if window else None, "candidates": picked, "chains": [[g["t"] for g in ch] for ch in chains],
               "chat": bool(chat), "words": bool(W)}, open(P(slug, "moments.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if tl == "vod" and picked:
        best = picked[0]; near = [c_ for c_ in picked if abs(c_["t"] - best["t"]) <= 600]     # the best moment + its neighbours (10 min)
        lo_, hi_ = min(c_["in"] for c_ in near) - 30, max(c_["out"] for c_ in near) + 30
        print(f"\n[streamhooks] these are VOD times from the sound only. Next: python -m app.podcast fetch {slug} --window "
              f"{fmt_t(max(lo_, 0))}-{fmt_t(hi_)}  (the best moment + the {len(near) - 1} others within 10 min; a moment elsewhere = another "
              f"request / window), then ingest --stream + faces + streamhooks again on the video")
    print(f"\n[streamhooks] wrote projects/{slug}/moments.json - CONFIRM every pick in `transcript` (crowd audio: on a frame sheet or by "
          f"re-listening, never from the words alone). Hard filters: no donation / TTS / sponsor reads, no BRB, no joke about a child or a "
          f"bystander, only people who agreed to be filmed.")
    return picked


# ================================================================ hallucination guard (transcript)
def unreliable(words, win=10.0, n=4, n_spread=6):
    """1-3-word phrases WhisperX looped on crowd audio -> [(phrase, t0, t1, count)]: said >= n times back to back ("get him get him get
    him get him") or >= n_spread times within win s with other words between ("free pants" x8). A list ("thank you to A, thank you to
    B ...") or a count ("on three: one, two, three") is real speech: other words between and fewer than n_spread repeats"""
    toks = [(C._norm(w["w"]).lower(), w["s"]) for w in words if C._norm(w["w"])]
    out = []
    for k in (1, 2, 3):
        grams = [(" ".join(t for t, _ in toks[i:i + k]), toks[i][1], i) for i in range(len(toks) - k + 1)]
        by = {}
        for g, t, i in grams:
            if k == 1 and (g in C.COMMON or len(g) < 3):
                continue
            by.setdefault(g, []).append((t, i))
        for g, occ in by.items():
            i = 0
            run_ = 1
            for j in range(len(occ)):
                while occ[j][0] - occ[i][0] > win:
                    i += 1
                run_ = run_ + 1 if j and occ[j][1] - occ[j - 1][1] == k and occ[j][0] - occ[j - 1][0] <= 2.5 else 1   # back to back
                cnt = j - i + 1
                if run_ >= n or cnt >= n_spread:
                    out.append((g, occ[j - run_ + 1][0] if run_ >= n else occ[i][0], occ[j][0], max(run_, cnt) if run_ >= n else cnt))
    best = {}
    for g, a, b, cnt in out:
        key = (g, round(a / 10))
        if key not in best or cnt > best[key][3]:
            best[key] = (g, a, b, cnt)
    keep = []
    for r in sorted(best.values(), key=lambda x: (-x[3], -len(x[0].split()), x[1])):    # the loop's unit: most repeats, then the longer phrase
        if any(abs(r[1] - k[1]) < win and set(r[0].split()) & set(k[0].split()) for k in keep):
            continue
        keep.append(r)
    keep.sort(key=lambda x: x[1])
    return keep


# ================================================================ chat import
def import_chat(slug, path):
    """a chat log -> projects/<slug>/chat.json {"messages": [{"t", "name", "msg"}]} (VOD seconds)"""
    txt = open(path, encoding="utf-8", errors="replace").read()
    msgs = []
    try:
        d = json.loads(txt)
    except ValueError:
        d = None
    if isinstance(d, dict) and isinstance(d.get("comments"), list):           # Twitch rechat / TwitchDownloader
        for cm in d["comments"]:
            t = cm.get("content_offset_seconds")
            body = (cm.get("message") or {}).get("body") or "".join(f.get("text", "") for f in (cm.get("message") or {}).get("fragments", []))
            name = (cm.get("commenter") or {}).get("display_name") or (cm.get("commenter") or {}).get("name")
            if t is not None and body:
                msgs.append({"t": float(t), "name": name or "viewer", "msg": body})
    elif txt.lstrip().startswith("{"):                                         # YouTube live_chat.json: one JSON object per line
        for ln in txt.splitlines():
            try:
                o = json.loads(ln)
            except ValueError:
                continue
            act = (o.get("replayChatItemAction") or {})
            off = act.get("videoOffsetTimeMsec")
            for a in act.get("actions", []):
                it = ((a.get("addChatItemAction") or {}).get("item") or {}).get("liveChatTextMessageRenderer")
                if not it or off is None:
                    continue
                body = "".join(r.get("text", "") or ((r.get("emoji") or {}).get("shortcuts") or [""])[0] for r in (it.get("message") or {}).get("runs", []))
                msgs.append({"t": int(off) / 1000.0, "name": ((it.get("authorName") or {}).get("simpleText") or "viewer"), "msg": body})
    else:                                                                     # "[1:02:03] name: message" / "1:02:03,name,message"
        for ln in txt.splitlines():
            m = re.match(r"^\s*\[?(\d{1,2}(?::\d{2}){1,2}(?:\.\d+)?)\]?\s*[,;\t ]\s*([^:,;\t]{1,40})\s*[:,;\t]\s*(.+)$", ln)
            if m:
                msgs.append({"t": hms(m.group(1)), "name": m.group(2).strip(), "msg": m.group(3).strip()})
    if not msgs:
        sys.exit(f"[chat] no messages read from {path} (YouTube live_chat.json, Twitch rechat json, or '[h:mm:ss] name: message' lines)")
    msgs.sort(key=lambda m: m["t"])
    json.dump({"source": os.path.basename(path), "messages": msgs}, open(P(slug, "chat.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"[chat] {len(msgs)} messages {fmt_t(msgs[0]['t'])}-{fmt_t(msgs[-1]['t'])} -> projects/{slug}/chat.json "
          f"(usernames stay on this PC; clips show 'viewer N' unless the member allows names)")


# ================================================================ several streams in one clip (Score Ladder v1)
ANALYSIS = ("words.json", "words.base.json", "faces.json", "info.json", "vocals.wav", "vocals.json", "audio16k.wav", "moments.json",
            "strip_mix.wav")                              # everything made FROM podcast.* (a new podcast.* = a new analysis)


def set_aside(slug, tag=".prev", extra=()):
    """the analysis of the old podcast.* -> <file><tag> (an older <file><tag> is replaced); -> the names moved"""
    moved = []
    for f in tuple(ANALYSIS) + tuple(extra):
        x = P(slug, f)
        if os.path.exists(x):
            os.replace(x, x + tag); moved.append(f)
    return moved


def compile_windows(slug, specs):
    """<file>:<a>-<b> windows (smallest number first) -> projects/<slug>/podcast.mp4 + chapters.json. The member's original main stream
    is moved ONCE to stream_main.<ext> (never overwritten again; "podcast.mp4:a-b" in a later compile means that file), frames and
    sound are cut frame-exact (chapter starts in chapters.json = the real offsets), and every analysis of the old podcast.* is moved
    aside (words / faces / info / vocals / strip_mix / moments / window)"""
    os.makedirs(P(slug), exist_ok=True)
    main = [f for f in glob.glob(P(slug, "stream_main.*")) if not f.endswith(".json")]
    have_chapters = os.path.exists(P(slug, "chapters.json"))
    cur = [f for f in glob.glob(P(slug, "podcast.*")) if f.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))]
    if cur and not main and not have_chapters:            # the first compile: keep the member's own stream, once
        dst = P(slug, "stream_main" + os.path.splitext(cur[0])[1].lower())
        os.replace(cur[0], dst); main = [dst]
        print(f"[compile] your main stream is kept as projects/{slug}/{os.path.basename(dst)} (podcast.* becomes the compiled ladder)")
    elif cur and not have_chapters and main:
        sys.exit(f"[compile] projects/{slug} has both a podcast.* that is not a compile and {os.path.basename(main[0])} - move one of them "
                 f"away by hand first (nothing was changed)")
    wins = []
    for s_ in specs:
        m = re.match(r"^(.+?\.\w{2,5}):([\d:.]+)-([\d:.]+)$", s_)
        if not m:
            sys.exit(f"[compile] '{s_}' - write <file>:<from>-<to> (seconds or h:mm:ss)")
        f = m.group(1)
        if main and re.match(r"^podcast\.\w+$", os.path.basename(f)) and not os.path.isabs(f):
            f = os.path.basename(main[0])                 # "podcast.mp4:a-b" = the member's main stream, never the last compile
        f = f if os.path.isabs(f) else (P(slug, f) if os.path.exists(P(slug, f)) else os.path.join(ROOT, f))
        if not os.path.exists(f):
            sys.exit(f"[compile] no such file {m.group(1)}")
        a, b = hms(m.group(2)), hms(m.group(3))
        if not (b > a >= 0):
            sys.exit(f"[compile] '{s_}': the end must come after the start")
        wins.append((f, a, b))
    if not wins:
        sys.exit("[compile] give 3-5 windows: <file>:<from>-<to> ...")
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", wins[0][0]],
                                   capture_output=True, text=True).stdout)["streams"][0]
    Wd, Hd = _even(pr["width"]), _even(pr["height"])
    from fractions import Fraction
    rate = lambda f: float(Fraction(json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                                                               "-of", "json", f], capture_output=True, text=True).stdout)["streams"][0]["r_frame_rate"]))
    fps = 60 if all(rate(f) >= 47 for f, _, _ in wins) else 30
    wd = P(slug, "compile_work"); shutil.rmtree(wd, ignore_errors=True); os.makedirs(wd)
    N = C.frame_counts([b - a for _, a, b in wins], fps)
    vfiles, afiles, chap, at = [], [], [], 0.0
    for i, (f, a, b) in enumerate(wins):
        o = os.path.join(wd, f"w{i}")
        C.video_part(f, a, b - a, f"scale={Wd}:{Hd}:force_original_aspect_ratio=decrease,pad={Wd}:{Hd}:(ow-iw)/2:(oh-ih)/2,setsar=1", N[i], fps, o + ".mp4")
        C.audio_part(f if C._has_a(f) else None, a, b - a, o + ".wav")
        vfiles.append(o + ".mp4"); afiles.append(o + ".wav")
        chap.append({"chapter": i + 1, "src": os.path.relpath(f, ROOT).replace(os.sep, "/"), "a": a, "b": b, "at": round(at, 3), "dur": round(b - a, 3)})
        at += b - a
    out = P(slug, "compiled_new.mp4")                     # outside compile_work (join_exact removes its work folder)
    C.join_exact(vfiles, afiles, out, wd)
    if os.path.exists(out[:-4] + ".mp3"):
        os.remove(out[:-4] + ".mp3")
    moved = set_aside(slug, ".before_compile" if not have_chapters else ".prev", extra=("window.json",))
    for old in [f for f in glob.glob(P(slug, "podcast.*")) if f.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))]:
        os.remove(old)                                    # only an earlier COMPILE is here now (the original is stream_main.*)
    os.replace(out, P(slug, "podcast.mp4"))
    json.dump({"chapters": chap, "main": os.path.basename(main[0]) if main else None}, open(P(slug, "chapters.json"), "w", encoding="utf-8"), indent=1)
    shutil.rmtree(wd, ignore_errors=True)
    print(f"[compile] {len(wins)} windows ({at:.0f} s, {Wd}x{Hd} {fps} fps) -> projects/{slug}/podcast.mp4 + chapters.json; chapter starts: "
          + ", ".join(f"{c_['at']:.1f}s" for c_ in chap) + (f"; old analysis moved aside: {', '.join(moved)}" if moved else "")
          + f"\n          next: python -m studio.clipper ingest {slug} --stream + faces {slug}")


# ================================================================ stream transcription (Demucs vocals + WhisperX small)
def strip_wanted(slug):
    """the member ticked "Remove the music my stream played" (job.json options.strip_music) or clips.json says "strip_music": true"""
    o = ((jl(P(slug, "job.json"), {}) or {}).get("options") or {})
    return bool(o.get("strip_music") or (jl(P(slug, "clips.json"), {}) or {}).get("strip_music"))


def strip_audio(slug, pieces, h0, t1, hold, mp3):
    """the clip's sound rebuilt from strip_mix.wav (Demucs vocals + the rest lowered) over the same pieces; head / tail / hold silent.
    Best effort: songs the stream played drop ~13 dB, and so does the room / crowd sound."""
    mix = P(slug, "strip_mix.wav")
    if not os.path.exists(mix):
        print("[stream] strip music asked, but no strip_mix.wav yet: run python -m studio.clipper ingest <slug> --stream (it makes it)"); return False
    parts, fl = [], []
    if h0:
        fl.append(f"aevalsrc=0:s=48000:c=stereo:d={h0:.3f}[h]"); parts.append("[h]")
    for i, (a, b) in enumerate(pieces):
        fl.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS[p{i}]"); parts.append(f"[p{i}]")
    if t1 + hold > 0:
        fl.append(f"aevalsrc=0:s=48000:c=stereo:d={t1 + hold:.3f}[t]"); parts.append("[t]")
    fl.append(f"{''.join(parts)}concat=n={len(parts)}:v=0:a=1[o]")
    run(["ffmpeg", "-v", "error", "-y", "-i", mix, "-filter_complex", ";".join(fl), "-map", "[o]", "-ar", "48000", "-b:a", "192k", mp3])
    return True


def _wav_dur(f):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
    except (OSError, ValueError):
        return 0.0


DEMUCS_CHUNK = 600.0                                      # s: Demucs keeps the input + 4 stems in RAM (~6-7 GB per hour of audio in one
DEMUCS_PAD = 2.0                                          # pass): 10 min chunks (+2 s of context each side) stay ~1.5 GB


def _demucs(slug, src, dur, voc):
    """vocals.wav (16 kHz mono, the voice-energy gaps + WhisperX) and, when the member asked to remove the stream's music, strip_mix.wav
    (vocals + the rest at -13 dB) from podcast.* - Demucs htdemucs two-stem in 10-minute chunks (one model load). No Demucs on this PC:
    a plain-words message, then the full mix stands in for the voice (crowd audio transcribes worse - say so). -> True = Demucs
    separated it, False = the full mix stood in (ingest_stream stamps it in vocals.json: an ingest once Demucs is here separates again)"""
    import importlib.util
    if importlib.util.find_spec("demucs") is None:
        print("[stream] WARNING: Demucs (the voice separator) is not installed in this Python, so the crowd / music is NOT removed before "
              "transcribing (WhisperX hears the full mix: more missed and invented words - check them in `transcript`).\n"
              f"         Install it once: python -m studio.voices setup   (or: \"{sys.executable}\" -m pip install demucs) then run ingest --stream again.")
        run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000", voc])
        if strip_wanted(slug):
            print("[stream] WARNING: \"remove the music my stream played\" needs Demucs too - the clips keep the stream's own sound for now")
        return False
    ram = free_ram_gb()
    if ram < 3:
        sys.exit(f"[stream] only {ram:.1f} GB RAM free - Demucs needs >= 3 GB: close other renders / jobs and run it again")
    od = P(slug, "demucs_work"); shutil.rmtree(od, ignore_errors=True); os.makedirs(od)
    n = max(1, int(math.ceil(dur / DEMUCS_CHUNK - 1e-6)))
    chunks = []
    for i in range(n):
        s0 = max(0.0, i * DEMUCS_CHUNK - DEMUCS_PAD); e0 = min(dur, (i + 1) * DEMUCS_CHUNK + DEMUCS_PAD)
        f = os.path.join(od, f"c{i:03d}.wav")
        run(["ffmpeg", "-v", "error", "-y", *(["-ss", f"{s0:.3f}"] if s0 > 0 else []), "-t", f"{e0 - s0:.3f}", "-i", src, "-vn", "-ac", "2", "-ar", "44100", f])
        chunks.append((f, i * DEMUCS_CHUNK - s0, min(DEMUCS_CHUNK, dur - i * DEMUCS_CHUNK)))
    print(f"[stream] Demucs two-stem (vocals) on {n} part(s) of <= 10 min - on a CPU about 1-2x the length (+ ~1 min of model loading)", flush=True)
    from studio.torchguard import before_torch; before_torch("the vocal separation")
    import torch
    from studio.transcribe import _cuda_ok                 # (a CUDA build with no code for the card is "available" but fails: a kernel test)
    dev = "cuda" if _cuda_ok() else "cpu"
    env = dict(os.environ)
    try:
        if os.path.exists(os.path.join(torch.hub.get_dir(), "checkpoints", "955717e8-8726e21a.th")):
            env["HF_HUB_OFFLINE"] = "1"                    # the htdemucs model is on this PC: no network checks (they retried 5x on SSL)
    except Exception:
        pass
    code = "import sys\ntry:\n import truststore; truststore.inject_into_ssl()\nexcept Exception: pass\nfrom demucs.separate import main\nmain()"
    subprocess.run([sys.executable, "-c", code, "--two-stems", "vocals", "-n", "htdemucs", "-d", dev, "-j", "1", "-o", od] + [c[0] for c in chunks],
                   check=True, env=env)
    from studio import ffmix as FM                        # the joins below run watched (studio/ffmix.py)
    stems = {}
    for stem in ("vocals", "no_vocals"):
        parts = [os.path.join(od, "htdemucs", os.path.splitext(os.path.basename(f))[0], stem + ".wav") for f, _, _ in chunks]
        if not all(os.path.exists(x) for x in parts):
            if stem == "vocals":
                sys.exit("[stream] Demucs wrote no vocals.wav")
            continue
        ins, fl = [], []
        for j, (x, (_, off, core)) in enumerate(zip(parts, chunks)):
            ins += ["-i", x]; fl.append(f"[{j}:a]atrim=start={off:.3f}:duration={core:.3f},asetpts=PTS-STARTPTS[a{j}]")
        fl.append("".join(f"[a{j}]" for j in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[o]")
        stems[stem] = os.path.join(od, stem + "_all.wav")
        FM.watched(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fl), "-map", "[o]", stems[stem]],   # one -i per
                   tag="[stream]", n=len(parts))          # 10-min part (a 2-h stream: 12): watched - a join that stops moving runs again
    run(["ffmpeg", "-v", "error", "-y", "-i", stems["vocals"], "-ac", "1", "-ar", "16000", voc])
    if strip_wanted(slug) and stems.get("no_vocals"):     # "remove the music my stream played": vocals + the rest at -13 dB
        FM.watched(["ffmpeg", "-v", "error", "-y", "-i", stems["vocals"], "-i", stems["no_vocals"], "-filter_complex",
                    "[1:a]volume=0.22[r];[0:a][r]amix=inputs=2:normalize=0[o]", "-map", "[o]", "-ar", "48000", "-ac", "2", P(slug, "strip_mix.wav")],
                   tag="[stream]")                        # 2 inputs, nothing to open inside a graph: watched (a run that stops moving runs again)
        print("[stream] strip_mix.wav written (vocals + the rest lowered): stream clips use it instead of the stream's own sound")
    shutil.rmtree(od, ignore_errors=True)
    return True


def _demucs_installed_at():
    """when Demucs came into this Python: its installer's own record (the dist-info's INSTALLER / RECORD), else the package file -
    0.0 = unknown"""
    try:
        from importlib import metadata
        fs = [str(p.locate()) for p in (metadata.distribution("demucs").files or []) if p.name in ("INSTALLER", "RECORD")]
        fs = [f for f in fs if os.path.exists(f)]
        if fs:
            return max(os.path.getmtime(f) for f in fs)
        import importlib.util
        return os.path.getmtime(importlib.util.find_spec("demucs").origin)
    except Exception:                                     # noqa: BLE001 - (not installed / an odd install: never a reason to stop)
        return 0.0


def _stem_reuse(slug, voc, stamp, old, dur):
    """does the vocals.wav on disk serve again? -> (reuse, why it is made again, its transcript is made again too). It must belong to
    THIS podcast.* (a compile / new window makes a new one) and - once Demucs is on this PC - be no full-mix stand-in ("demucs": false
    in vocals.json; a stamp from before that mark: a vocals.wav older than the Demucs install) and come with the strip_mix.wav that
    "remove the music" needs (bug mwp1diep: the stand-in's stamp matched, so after Demucs was installed the separation never ran and
    strip_mix.wav was never made). A new voice stem (a stand-in replaced, another podcast.*) is transcribed again on it."""
    if not os.path.exists(voc):
        return False, "", False
    old = old or {}
    if not (old.get("src", stamp["src"]) == stamp["src"] and old.get("size", stamp["size"]) == stamp["size"]
            and abs(_wav_dur(voc) - dur) < 1.5):
        return False, "vocals.wav belongs to an older podcast.* (another window / compile) - separating again", True
    import importlib.util
    if importlib.util.find_spec("demucs") is None:
        return True, "", False
    if old.get("demucs") is False:
        return False, "Demucs is installed now: separating the voice from the crowd / music again (the full mix stood in for it)", True
    if "demucs" not in old and os.path.getmtime(voc) < _demucs_installed_at():
        return False, "Demucs was installed after this vocals.wav was made (the full mix stood in for the voice): separating it now", True
    if strip_wanted(slug) and not os.path.exists(P(slug, "strip_mix.wav")):
        return False, "\"remove the music my stream played\" is on and there is no strip_mix.wav yet: separating again to make it", False
    return True, "", False


def ingest_stream(slug):
    src = C.source(slug)
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                                    "-of", "json", src], capture_output=True, text=True).stdout)
    s0 = pr["streams"][0]; num, den = s0["r_frame_rate"].split("/")
    info = {"w": s0["width"], "h": s0["height"], "fps": float(num) / float(den), "duration": float(pr["format"]["duration"])}
    json.dump(info, open(P(slug, "info.json"), "w"))
    print(f"[stream] {info['w']}x{info['h']} {info['fps']:.2f} fps, {info['duration'] / 60:.1f} min")
    if info["duration"] > 3 * 3600:
        sys.exit("[stream] longer than 3 h: download only the window you clip (python -m app.podcast fetch <slug> --window a-b) or cut it first")
    voc = P(slug, "vocals.wav")
    stamp = {"src": os.path.basename(src), "size": os.path.getsize(src), "duration": round(info["duration"], 2)}
    old = jl(P(slug, "vocals.json"), None)
    reuse, why, redo = _stem_reuse(slug, voc, stamp, old, info["duration"])
    if not reuse:
        if os.path.exists(voc):
            print("[stream] " + why)
            for f in ("vocals.wav", "strip_mix.wav"):
                if os.path.exists(P(slug, f)):
                    os.replace(P(slug, f), P(slug, f + ".prev"))
        if redo and (jl(P(slug, "words.json"), {}) or {}).get("model") == "small-vocals":
            os.replace(P(slug, "words.json"), P(slug, "words.json.prev"))   # (heard on the old stem: transcribed again on the new one)
        stamp["demucs"] = bool(_demucs(slug, src, info["duration"], voc))   # (False = the full mix stood in: separated again with Demucs)
        json.dump(stamp, open(P(slug, "vocals.json"), "w"))
    if os.path.exists(P(slug, "words.json")):
        d = jl(P(slug, "words.json"))
        if d.get("model") == "small-vocals":
            print("[stream] words.json is already the stream transcript"); return
        os.replace(P(slug, "words.json"), P(slug, "words.base.json"))
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import truststore; truststore.inject_into_ssl()
    from studio.torchguard import before_torch; before_torch("the transcription")
    import whisperx
    from studio import transcribe as _T
    dev, ct = _T._device()                                # (the GPU only when it really runs; the type the card supports)

    def _load(dev, ct):
        try:
            return whisperx.load_model("small", device=dev, compute_type=ct, local_files_only=True, vad_options={"vad_onset": 0.25, "vad_offset": 0.15})
        except Exception:
            os.environ.pop("HF_HUB_OFFLINE", None)
            return whisperx.load_model("small", device=dev, compute_type=ct, vad_options={"vad_onset": 0.25, "vad_offset": 0.15})
    try:
        m = _load(dev, ct)
    except Exception as e:
        if dev != "cuda" or not _T._gpu_err(e):
            raise
        _T.gpu_failed(e)
        dev, ct = "cpu", "int8"
        m = _load(dev, ct)
    a = whisperx.load_audio(voc)
    r = m.transcribe(a, batch_size=8)
    try:
        am, meta = whisperx.load_align_model(language_code=r["language"], device=dev)
    except Exception:                                     # no cached align model for this language (outside en/fr/de/es/it): online once
        os.environ.pop("HF_HUB_OFFLINE", None)            # (a cut download: deleted + downloaded again once)
        from studio.transcribe import load_align
        am, meta = load_align(r["language"], dev)
    al = whisperx.align(r["segments"], am, meta, a, dev, return_char_alignments=False)
    ws = [{"w": w["word"].strip(), "s": float(round(w["start"], 2)), "e": float(round(w["end"], 2))} for s in al["segments"] for w in s.get("words", []) if "start" in w and "end" in w]
    json.dump({"audio": voc, "duration": ws[-1]["e"] if ws else 0.0, "words": ws, "model": "small-vocals", "language": r.get("language")},
              open(P(slug, "words.json"), "w", encoding="utf-8"), ensure_ascii=False)
    bad = unreliable(ws)
    print(f"[stream] {len(ws)} words (WhisperX small on the vocal stem)" + (f"; {len(bad)} UNRELIABLE repeated phrases - check them in `transcript`, "
                                                                          f"write the real lines as \"lines\"" if bad else ""))
