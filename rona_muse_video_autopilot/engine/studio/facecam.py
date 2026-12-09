# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""FACECAM EDITOR: a member's raw talking-head recording (+ optional script) -> a finished 1080x1920 short in the Clipper 1 style
(studio/clipper1.py: graphics act out every line ~65-75 % of the runtime, the speaker in 0.5-2 s face beats, two-tier captions with one
glowing accent word - optionally BEHIND the speaker -, one accent colour, soft transitions, music bed + SFX, -14 LUFS).

Project: projects/<slug>/  raw.<ext> (the recording) · script.txt (optional) · info.json · words_src.json (WhisperX, source times) ·
         faces.json · facecam.json (Claude writes it) · face.mp4 + voice.wav (the cut, 9:16) · cut.json · words.json (output times) ·
         matte/ (person masks, cached) · hf_short/ (composition) · out/short.mp4 + sheet.jpg + cuts.jpg + beats.jpg

  python -m studio.facecam new <slug> <video> [--theme neon] [--script file.txt]   folder + raw.<ext> + facecam.json skeleton
  python -m studio.facecam ingest <slug>       probe, transcribe (WhisperX words -> words_src.json), faces every 0.5 s (reframe)
  python -m studio.facecam source <slug> [a] [b]   the raw transcript with SOURCE times (pick "keep" ranges / retakes from it)
  python -m studio.facecam cut <slug>          jump cuts: silences > gap, ums / uhs, retakes (repeated starts) and "drop" ranges removed,
                                               reframed to 9:16 on the face -> face.mp4 + voice.wav + words.json (output times)
  python -m studio.facecam transcript <slug>   the CUT transcript: phrases with OUTPUT times (write the beats from it)
  python -m studio.facecam matte <slug>        person masks for the face beats -> captions behind the speaker (build runs it by itself)
  python -m studio.facecam nouns <slug>        names / things / places / numbers in the cut transcript (output times) -> broll.todo.json
  python -m studio.facecam broll <slug> [--insert] [--from nasa,wiki,openverse]   fetch a literal photo / clip per todo item into
                                               broll/, SigLIP gate score, out/broll.jpg (LOOK) ; --insert = "broll" beats where no device is
  python -m studio.facecam build <slug> [--strict]   devices + face beats + captions + transitions + music/SFX mix -> hf_short/
                                               (density guard, studio/density.py: WARNINGs when graphics > 25 %, full-screen devices
                                               < 7 s apart, graphics back to back, face + b-roll < 70 %; --strict trims decorative ones)
  python -m studio.facecam density <slug> [--strict]   the density guard alone (facecam.json "density": {...}, rules.txt)
  python -m studio.facecam render <slug> [--workers N]   (env RONA_WORKERS, default 4) HyperFrames render + loud master mux -> out/short.mp4
  python -m studio.facecam sheet <slug>        out/sheet.jpg (every 0.5 s) + cuts.jpg + beats.jpg (one labelled frame per beat) -> LOOK
  python -m studio.facecam qc <slug>           stray frames, black / freeze, -14 LUFS, end after the last word, codec
  python -m studio.facecam make <slug> [--strict]   build + render + sheet + qc

facecam.json (Claude writes it after `cut` + `transcript`; every time = output seconds or a spoken word "money" / "money#2" /
"money+0.2" / "money@end" / "money@>12.5" = the first time after 12.5 s):
{
  "theme": "neon",                 clipper1 theme: sage blue cyan neon mint orange electric lime violet
  "keep": [[12.0, 58.5]],          SOURCE ranges to use (default: everything); "drop": [[20.1, 23.4]] source ranges to remove (retakes)
  "gap": 0.4, "ums": true, "retakes": true,     jump-cut rules (silence longer than gap s is cut; fillers; repeated starts)
  "frame": {"zoom": 1.0, "cx": null, "eye": 0.3},   reframe: zoom in on the face, manual centre x (source px), eye line (0-1 of height)
  "punch": 1.12,                   jump cuts alternate 1.0 / punch (max ~1.15)
  "behind": true,                  captions behind the speaker (person matte, rembg u2net_human_seg)
  "caption": {"y": 1090, "words": 4, "behind_y": 330, "head_every": 2, "max_cover": 0.42},   chest height 950-1200, never over
                                   the face; with "behind": a face beat whose chest is covered by the body puts its captions behind the
                                   top of the head (every head_every-th beat; the accent word stays >= 78 % visible), else in front
  "emph": ["money", "free"],       words that become the glowing accent word
  "fix": {"misheard": "right"},    transcript fixes (also from script.txt by hand)
  "music": "gen" | "auto" | "path.mp3" | null, "music_db": -20, "bpm": 112,
  "end_pad": 0.55,
  "voice_fx": true | "off" | "<ffmpeg -af chain>",   voice chain on the cut voice before the mix (HPF 80, measured denoise, gentle gate,
                                   warmth / presence EQ, 2:1 comp at -21 dB, de-esser, limiter; prints before / after stats; voice_fx.json)
  "beats": [                       the graphic beats (everything else is a face beat)
    {"type": "type_stage", "at": "nobody", "until": "online@end", "in": "glitch", "out": "card"},
    {"type": "glass_counter", "at": "made", "dur": 1.6, "from": 0, "to": 18450, "prefix": "$", "label": "Revenue", "rain": true},
    {"type": "ui_pop", "kind": "button", "text": "Join", "over": true, "at": "join"},          over = on the face, chest-down
    {"type": "emoji", "char": "🔥", "at": "fire", "x": 820, "y": 700} ...   (studio/shortstyles devices work too, on the face)
    {"type": "broll", "at": "station", "dur": 1.8, "src": "broll/iss.mp4", "in": 12.3, "motion": "push", "over": false}
                                   b-roll cut-away (any style): src image or video (project-relative), in = video start (moved to the
                                   nearest window without a source cut), motion push|pull|pan_l|pan_r|drift (always moving: images Ken
                                   Burns 1.0->1.12, video push 1.0->1.06), fit cover|blur (landscape on its blurred copy), frame card
                                   (in a card on the style's stage), over lower|upper|pip (a window over the face), label; captions keep
                                   running over it; default transitions = clean cut + whoosh
    {"type": "talkfx", "fx": "backdrop-word", "at": "freedom", "dur": 2.4, "text": "FREEDOM"}   a talking-head effect pre-rendered on
                                   the speaker's own footage (studio/talkfx; `python -m studio.talkfx list`); shown in the face layer,
                                   captions in front during it, trimmed to the face (b-roll / full-screen devices cover it)
  ]
}
  beat keys: type (a studio/clipper1 device or broll), at, until | dur (default 1.5), in / out (transition: push blob glitch diag blur flash card
  cut; default = auto from the style's AUTO_IN / AUTO_OUT / AUTO_X: glitch / blur / card in and out of the face, push / blob / diag between
  graphics; a beat starting before 0.25 s gets no lead-in), + the device params (studio/clipper1 docstring).
  Mix: face beats (the biggest share) + b-roll cut-aways on the concrete nouns (~25-35 %, always moving, literal) + style graphics on
  numbers / actions / UI (~20-30 %); face beats 0.5-2 s, never the same device twice in a row.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import argparse, glob, json, math, os, re, shutil, subprocess, sys
from studio.clipper import P, jl, run, esc, page, remap
from studio import clipper1 as C1
from studio import clipper1 as C1B                 # the base module (C1 is swapped for the chosen style by use_style)
from studio import progress

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
SFX = os.path.join(ROOT, "library", "sfx")
BAND = (180, 1420)                 # the matte covers this band (y, height): chest captions 950-1200 + "behind the head" captions


def raw(slug):
    fs = [f for f in glob.glob(P(slug, "raw.*")) if f.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))]
    if not fs:
        sys.exit(f"no raw.<mp4|mov|...> in projects/{slug} (python -m studio.facecam new {slug} <video>)")
    return fs[0]


def dims(cfg):
    """output size: "aspect": "16:9" -> 1920x1080 (long-form, Head Cast styles), else 1080x1920 (shorts, the default)"""
    return (1920, 1080) if str((cfg or {}).get("aspect", "9:16")) in ("16:9", "landscape", "wide") else (W, H)


def cfg_of(slug):
    c = jl(P(slug, "facecam.json"))
    if c is None:
        sys.exit(f"no projects/{slug}/facecam.json")
    return c


def _dur(p):
    o = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout
    return float(o.strip() or 0)


# ================================================================ voice chain (the raw facecam voice -> a produced voice)
# Gavin Herman's order (research/edit_tutorials/TECHNIQUES.md item 1): HPF 80 -> denoise -> gentle gate -> warmth / presence EQ ->
# 2:1 compressor at ~-21 dB -> de-esser -> limiter. A level stage first puts the speech at ~-20 LUFS so the -21 dB threshold sits at
# the voice's quiet level whatever the recording gain; denoise uses the measured noise floor; the gate only lowers the room 9 dB.
VOICE_FX = ("highpass=f=80:p=2,lowpass=f=14000,afftdn=nr={nr}:nf={nf}:tn=1,agate=threshold={gate}:ratio=2:range=0.35:attack=5:release=160:knee=4,"
            "equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=320:t=q:w=1.4:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2,"
            "acompressor=threshold=-21dB:ratio=2:attack=5:release=60:knee=3:makeup=1.6,deesser={ds}:m=0.5,alimiter=limit=0.89:level=false")


def voice_stats(path):
    """loudness / noise floor / consistency of a voice file: LUFS, LRA, true peak, floor_dB (quietest 10 % of 50 ms windows),
    speech_dB, snr, lvl_std (spread of the speech level, dB) and spectrum shares (sub80 / mud 200-500 / presence 2-5 k / sibilance 5-9 k)"""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32); sr = 48000; n = int(sr * .05)
    if len(x) < n * 4:
        return {}
    fr = x[: len(x) // n * n].reshape(-1, n)
    rms = 20 * np.log10(np.sqrt((fr.astype(np.float64) ** 2).mean(1)) + 1e-9); q = np.sort(rms)
    floor = float(q[: max(1, len(q) // 10)].mean()); speech = float(q[len(q) // 2:].mean())
    seg = x[: sr * 40]; spec = np.abs(np.fft.rfft(seg)) ** 2; f = np.fft.rfftfreq(len(seg), 1 / sr)
    band = lambda a, b: round(float(10 * np.log10(spec[(f >= a) & (f < b)].sum() / spec.sum() + 1e-12)), 1)
    o = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    g = lambda pat: float((re.findall(pat, o) or ["nan"])[-1])
    loud = rms[rms > speech - 12]
    return {"LUFS": g(r"I:\s+(-?[\d.]+) LUFS"), "LRA": g(r"LRA:\s+(-?[\d.]+) LU"), "TP": g(r"Peak:\s+(-?[\d.]+) dBFS"),
            "floor_dB": round(floor, 1), "speech_dB": round(speech, 1), "snr": round(speech - floor, 1), "lvl_std": round(float(loud.std()), 2),
            "sub80": band(0, 80), "mud": band(200, 500), "presence": band(2000, 5000), "sibilance": band(5000, 9000)}


def voice_fx(slug, cfg=None):
    """facecam.json "voice_fx": true (default) | "off" | "<an ffmpeg -af chain>" -> the voice file to mix (voice_fx.wav, cached on the
    cut's voice.wav + the chain). Prints before / after stats once per new file (cut.json "voice_fx" keeps them)."""
    cfg = cfg if cfg is not None else cfg_of(slug)
    src = P(slug, "voice.wav"); mode = cfg.get("voice_fx", True)
    if mode in (False, "off", "none", None) or os.environ.get("RONA_NO_VOICE_FX") == "1" or not os.path.exists(src):
        return src
    out = P(slug, "voice_fx.wav"); meta_p = P(slug, "voice_fx.json")
    before = voice_stats(src)
    if not before:
        return src
    gain = max(-12.0, min(18.0, -20.0 - before["LUFS"]))                 # speech at ~-20 LUFS before the chain
    fl = before["floor_dB"] + gain                                         # the room after the level stage
    if isinstance(mode, str):
        chain = mode
    else:
        nf = int(max(-70, min(-28, fl + 2)))                               # denoise at the measured floor (a clean recording: barely touched)
        nr = 6 if fl < -60 else (9 if fl < -48 else 12)
        gate = round(10 ** ((max(fl + 8, -52)) / 20), 4)                   # just above the room, never into the quiet words
        ds = "i=0.45:f=0.65" if before["sibilance"] > -14 else "i=0.35:f=0.5"                  # a hissy voice (sibilance share > -14 dB) gets a firmer de-esser
        chain = VOICE_FX.format(nf=nf, nr=nr, gate=gate, ds=ds)
    chain = f"volume={gain:.2f}dB," + chain
    key = {"src": [os.path.getsize(src), os.path.getmtime(src)], "chain": chain}
    old = jl(meta_p, {}) or {}
    if not (os.path.exists(out) and old.get("key") == key):
        run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", chain, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", out])
        after = voice_stats(out)
        json.dump({"key": key, "before": before, "after": after}, open(meta_p, "w"), indent=1)
        sh = lambda s: (f"{s['LUFS']:.1f} LUFS, LRA {s['LRA']:.1f}, floor {s['floor_dB']:.0f} dB, SNR {s['snr']:.0f} dB, level spread {s['lvl_std']:.1f} dB, "
                        f"sub-80 {s['sub80']:.0f} / mud {s['mud']:.0f} / presence {s['presence']:.0f} / sibilance {s['sibilance']:.0f} dB")
        print(f"[voice] chain on: before {sh(before)}\n[voice]          after  {sh(after)}  (\"voice_fx\": \"off\" in facecam.json switches it off)")
    return out


# ================================================================ new / ingest
# facecam.json defaults per Clipper style (each module's docstring): most are made with the captions IN FRONT of the speaker ("behind":
# false - "behind": true runs a person matte at build, ~10 min per 180 frames on a CPU) and some with their own caption line / group size.
# Clipper 1 keeps its captions behind the speaker. Anything not listed: the Clipper 1 defaults below.
CLIP_DEFAULTS = {f"clipper{i}": {"behind": False} for i in range(2, 17)}
CLIP_DEFAULTS["clipper2"].update(caption={"y": 1180, "words": 3})
CLIP_DEFAULTS["clipper7"].update(caption={"y": 1380, "words": 4})
CLIP_DEFAULTS["clipper14"].update(caption={"y": 1560, "words": 3})
CLIP_DEFAULTS["clipper16"].update(caption={"y": 1530, "words": 3})


def _style_problem(style):
    """why --style cannot be used (None = fine): a member's style whose theme.py fails to load says so instead of 'unknown style'"""
    from studio import headcast_styles as HS
    if not style or HS.is_headcast(style) or clipper_style(style):
        return None
    err = HS.user_style_error(style)
    if err:
        return f"your style {style} failed to load: {err} - fix user_styles/{style}/theme.py (python -m app.reaper check {style})"
    return f"unknown style {style} (python -m studio.headcast_styles: creator presets, your trained styles, clipper1 ... clipper16)"


def new(slug, video, th="neon", script=None, style=None, aspect=None):
    from studio import headcast_styles as HS
    clip = clipper_style(style)                # the style is checked BEFORE anything is copied (a refused style left a 14 MB raw.mp4 behind)
    bad = _style_problem(style)
    if bad:
        sys.exit(bad)
    if clip and aspect == "16:9":
        sys.exit(f"{style} is a Clipper style: 9:16 shorts only (leave --aspect out, or pick a creator preset for a 16:9 video)")
    if not os.path.exists(video):
        sys.exit(f"no such video: {video}")
    os.makedirs(P(slug), exist_ok=True)
    ext = os.path.splitext(video)[1].lower() or ".mp4"
    dst = P(slug, "raw" + ext)
    if os.path.abspath(video) != os.path.abspath(dst):
        shutil.copy(video, dst)
    if script and os.path.exists(script):
        shutil.copy(script, P(slug, "script.txt"))
    if not os.path.exists(P(slug, "facecam.json")) and HS.is_headcast(style):
        p = HS.preset(style)                   # a member's trained style: facecam.json keeps ITS id (p["id"] is the base preset)
        json.dump({"style": p.get("style_id") or p["id"], "aspect": aspect or p.get("aspect", "16:9"), "keep": None, "drop": [], "gap": p.get("gap", 0.35), "ums": True, "retakes": True,
                   "frame": {"zoom": 1.0}, "emph": [], "fix": {}, "music": None if (p.get("music") or {}).get("off") else "gen", "beats": []},
                  open(P(slug, "facecam.json"), "w", encoding="utf-8"), indent=1)
    if not os.path.exists(P(slug, "facecam.json")):
        if clip:                               # clipper2 ... clipper16: their own themes ("neon" is a clipper1 theme)
            th = th if th in clip.THEMES else _clip_theme(style, clip)
        cfg = dict({"style": style} if clip else {}, theme=th, keep=None, drop=[], gap=0.4, ums=True, retakes=True, frame={"zoom": 1.0}, punch=1.12,
                   behind=True, caption={"y": 1090, "words": 4}, emph=[], fix={}, music="gen", music_db=-20, beats=[])
        cfg.update(CLIP_DEFAULTS.get(style) or {})            # the module's own documented look (captions in front, its caption line)
        json.dump(cfg, open(P(slug, "facecam.json"), "w", encoding="utf-8"), indent=1)
    print(f"projects/{slug}/ ready -> python -m studio.facecam ingest {slug}")


def ingest(slug):
    src = raw(slug)
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                                    "-of", "json", src], capture_output=True, text=True).stdout)
    s = pr["streams"][0]; num, den = s["r_frame_rate"].split("/")
    info = {"w": s["width"], "h": s["height"], "fps": float(num) / float(den), "duration": float(pr["format"]["duration"])}
    json.dump(info, open(P(slug, "info.json"), "w"))
    print(f"[facecam] {info['w']}x{info['h']} {info['fps']:.2f} fps, {info['duration']:.1f}s")
    if not os.path.exists(P(slug, "words_src.json")):
        progress.set(slug, "transcribe", 5, "WhisperX")
        if os.path.exists(P(slug, "words.json")):
            os.remove(P(slug, "words.json"))
        wav = P(slug, "audio16k.wav")
        run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-ar", "16000", wav])
        cwd = os.getcwd(); os.chdir(ROOT)
        try:
            from studio.transcribe import transcribe
            transcribe(wav, slug)
        finally:
            os.chdir(cwd)
        os.replace(P(slug, "words.json"), P(slug, "words_src.json"))
    w = jl(P(slug, "words_src.json"))["words"]
    print(f"[facecam] {len(w)} words")
    if not os.path.exists(P(slug, "faces.json")):
        from studio import clipper
        clipper.faces(slug, 0.5, src=src)
    progress.set(slug, "transcribe", 100, f"{len(w)} words")


def src_words(slug, cfg=None):
    cfg = cfg if cfg is not None else (jl(P(slug, "facecam.json"), {}) or {})
    fx = {k.lower(): v for k, v in (cfg.get("fix") or {}).items()}
    return [dict(w, w=fx.get(w["w"].lower(), w["w"])) for w in jl(P(slug, "words_src.json"))["words"]]


def source_transcript(slug, a=0.0, b=None):
    from studio.clipper import sentences
    for k, s in enumerate(sentences(src_words(slug))):
        if s[0]["s"] < a or (b is not None and s[0]["s"] > b):
            continue
        print(f"#{k:03d} [{s[0]['s']:7.2f}-{s[-1]['e']:7.2f}] {' '.join(x['w'] for x in s)}")


# ================================================================ cut: jump cuts + reframe
def _retakes(words):
    """indices of words that belong to a retake: the same 3 words said again within 12 words after a pause (the first take is dropped)"""
    t = [C1.tok(w["w"]) for w in words]; drop = set()
    for i in range(len(words) - 3):
        if i in drop:
            continue
        for j in range(i + 3, min(len(words) - 2, i + 14)):
            if t[i:i + 3] == t[j:j + 3] and all(t[i:i + 3]) and words[j]["s"] - words[j - 1]["e"] > 0.25:
                drop.update(range(i, j)); break
    return drop


def plan_cut(slug, cfg):
    W_ = src_words(slug, cfg); info = jl(P(slug, "info.json"))
    keep = cfg.get("keep") or [[0, info["duration"] + 0.5]]     # + 0.5: WhisperX may stamp the last word past the container end
    dropr = cfg.get("drop") or []
    inside = lambda w, rs: any(a - 0.02 <= w["s"] and w["e"] <= b + 0.02 for a, b in rs)
    dropped = set()
    for i, w in enumerate(W_):
        if not inside(w, keep) or inside(w, dropr):
            dropped.add(i)
        elif cfg.get("ums", True) and C1.tok(w["w"]) in C1.FILLERS:
            dropped.add(i)
    n_um = sum(1 for i, w in enumerate(W_) if C1.tok(w["w"]) in C1.FILLERS and inside(w, keep))
    n_re = 0
    if cfg.get("retakes", True):
        cand = [i for i in range(len(W_)) if i not in dropped]
        sub = [W_[i] for i in cand]
        rt = {cand[k] for k in _retakes(sub)}
        n_re = len(rt); dropped |= rt
    gap = float(cfg.get("gap", 0.4))
    pieces, cur = [], []
    for i, w in enumerate(W_):
        if i in dropped:
            if cur:
                pieces.append(cur); cur = []
            continue
        if cur and w["s"] - W_[cur[-1]]["e"] > gap:
            pieces.append(cur); cur = []
        cur.append(i)
    if cur:
        pieces.append(cur)
    out = []; mute_from = None; hold = 0.0
    scuts = sorted((jl(P(slug, "faces.json"), {}) or {}).get("cuts") or [])    # source scene cuts
    for k, pc in enumerate(pieces):
        f, l = pc[0], pc[-1]
        prev_end = W_[f - 1]["e"] if f > 0 else 0.0
        nxt_start = W_[l + 1]["s"] if l + 1 < len(W_) else info["duration"]
        a = max(W_[f]["s"] - 0.09, prev_end + 0.01 if (f - 1) in dropped or W_[f]["s"] - prev_end < 0.2 else prev_end, 0.0)
        tail = 0.7 if k == len(pieces) - 1 else 0.11
        b = min(W_[l]["e"] + tail, nxt_start - 0.02 if l + 1 < len(W_) else info["duration"] - 0.05)
        hard = info["duration"] - 0.02                       # never ask ffmpeg for frames past the end (video / audio drift)
        nc = [c for c in scuts if c > W_[l]["e"] - 0.02]      # ... nor past the next source shot change (a fade to black, another shot)
        if nc:
            hard = min(hard, max(nc[0] - 0.04, W_[l]["e"] + 0.02))
        sc_a = [c for c in scuts if a < c < W_[f]["s"]]
        if sc_a:
            a = sc_a[-1] + 0.04
        if k == len(pieces) - 1 and b - W_[l]["e"] < 0.45 and l + 1 < len(W_):
            # the kept range ends right before more speech: keep 0.55 s of picture (the short / video must not end on the last
            # syllable) and fade the sound out after the last word
            b = min(W_[l]["e"] + 0.55, info["duration"] - 0.05); mute_from = round(W_[l]["e"] + 0.04, 3)
        b = min(max(b, W_[l]["e"]), hard)
        nf = max(round((b - a) * FPS), 4); avail = math.ceil((hard + 0.02 - a) * FPS - 1e-3)   # output frames that start before the end
        if a + nf / FPS < W_[l]["e"] and nf + 1 <= avail:                                # rounding must not clip the last word
            nf += 1
        nf = min(nf, max(avail, 4))
        if k == len(pieces) - 1 and nf >= avail - 1 and a + nf / FPS < W_[l]["e"] + 0.4:
            # the recording / shot stops on the last syllable: hold the last frame (cut pads video + audio) so the end is not clipped
            want = math.ceil((W_[l]["e"] + 0.45 - a) * FPS); hold = round((want - nf) / FPS, 3); nf = want; mute_from = None
        d = nf / FPS
        out.append([round(a, 3), round(a + d, 3), pc])
    merged, hard = [], set()
    for a, b, pc in out:                                  # contiguous pieces (no audible gap) -> one piece, no visible cut
        if merged and a - merged[-1][1] < 0.04:
            merged[-1][1] = round(merged[-1][0] + round((b - merged[-1][0]) * FPS) / FPS, 3); merged[-1][2] += pc
        else:
            merged.append([a, b, list(pc)])
    split = []                                            # a camera / angle change inside a piece: new piece there (own reframe x),
    for k, (a, b, pc) in enumerate(merged):               # same timeline, no time removed
        end = b - (hold if k == len(merged) - 1 else 0)
        inner = [a + round((c - a) * FPS) / FPS for c in scuts if a + 0.3 < c < end - 0.3]
        pts = [a] + inner + [b]
        for x, y in zip(pts, pts[1:]):
            split.append([round(x, 3), round(y, 3), [i for i in pc if x - 0.05 <= W_[i]["s"] < y] if len(pts) > 2 else pc])
    merged = split
    kept = [W_[i] for i in range(len(W_)) if i not in dropped]
    return merged, kept, {"fillers": n_um, "retake_words": n_re, "dropped_words": len(dropped), "mute_from": mute_from, "hold": hold}


def crop_box(slug, cfg, pieces):
    """9:16 crop size + eye line from the face boxes; x follows the face per piece (linear pan start -> end, the speaker drifts)"""
    info = jl(P(slug, "info.json")); fc = jl(P(slug, "faces.json"), {"samples": []}); Wsrc, Hsrc = info["w"], info["h"]
    big = lambda fs: max(fs, key=lambda f: f[2] * f[3])
    smp = [(s[0], big(s[1])) for s in fc["samples"] if s[1] and big(s[1])[2] > Wsrc * 0.03]
    ss = [f for t, f in smp if any(a - .3 <= t <= b + .3 for a, b, _ in pieces)]
    med = lambda v, d: sorted(v)[len(v) // 2] if v else d
    fr = cfg.get("frame") or {}
    cx = fr.get("cx") or med([f[0] + f[2] / 2 for f in ss], Wsrc / 2)
    cy = fr.get("cy") or med([f[1] + f[3] * 0.42 for f in ss], Hsrc * 0.35)       # eye line ~42 % down the face box
    z = float(fr.get("zoom", 1.0))
    ow, oh = dims(cfg)
    cw = min(Wsrc, Hsrc * ow / oh); ch = cw * oh / ow
    cw, ch = cw / z, ch / z
    ev = lambda v: int(round(v / 2) * 2)
    y0 = min(max(cy - float(fr.get("eye", 0.3 if oh > ow else 0.36)) * ch, 0), Hsrc - ch)
    clampx = lambda c: min(max(c - cw / 2, 0), Wsrc - cw)
    xs = []
    for a, b, _ in pieces:
        if fr.get("cx") or not fr.get("track", True):
            xs.append((clampx(cx), clampx(cx))); continue
        near = lambda t0, t1: [f[0] + f[2] / 2 for t, f in smp if t0 <= t <= t1]
        c0 = med(near(a + .02, a + .8), None) or med(near(a - .3, a + .7), None)      # inside the piece first (a scene cut at a / b)
        c1 = med(near(b - .8, b - .02), None) or med(near(b - .7, b + .3), None)
        c0 = c0 if c0 is not None else (c1 if c1 is not None else cx); c1 = c1 if c1 is not None else c0
        xs.append((clampx(c0), clampx(c1)))
    return ev(cw), ev(ch), xs, ev(y0)


def cut(slug):
    cfg = cfg_of(slug); src = raw(slug)
    pieces, kept, stats = plan_cut(slug, cfg)
    if not pieces:
        sys.exit("[facecam] nothing to keep - check keep / drop")
    cw, ch, xs, y0 = crop_box(slug, cfg, pieces)
    ow, oh = dims(cfg)
    info = jl(P(slug, "info.json"))
    pad = ow > oh and info["h"] > info["w"]                # a phone (portrait) recording -> 16:9: the speaker on a blurred copy of itself
    wd = P(slug, "cutwork"); shutil.rmtree(wd, ignore_errors=True); os.makedirs(wd)
    progress.set(slug, "cut", 5, f"{len(pieces)} pieces")
    vl, al = [], []
    from studio import enc as ENC  # noqa: F401  (kept CPU here: exact frame counts)
    for k, (a, b, _) in enumerate(pieces):
        nfr = int(round((b - a) * FPS)); d = nfr / FPS
        xa, xb = xs[k]
        xe = f"{xa:.1f}" if abs(xb - xa) < 4 else f"'{xa:.1f}+({xb - xa:.1f})*min(t/{d:.3f},1)'"
        v = os.path.join(wd, f"v{k:03d}.mp4"); au = os.path.join(wd, f"a{k:03d}.wav")
        vf = (f"fps={FPS},split[a][b];[a]scale={ow}:{oh}:force_original_aspect_ratio=increase,crop={ow}:{oh},boxblur=30:3,eq=brightness=-0.1[bg];"
              f"[b]scale=-2:{oh}:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:0,setsar=1,tpad=stop_mode=clone:stop_duration=0.8,format=yuv420p") if pad else              f"fps={FPS},crop={cw}:{ch}:{xe}:{y0},scale={ow}:{oh}:flags=lanczos,unsharp=5:5:0.6,setsar=1,tpad=stop_mode=clone:stop_duration=0.8,format=yuv420p"
        lim = ["-t", f"{d - stats['hold']:.3f}"] if stats.get("hold") and k == len(pieces) - 1 else []   # held last frame
        cont_in = k > 0 and abs(pieces[k - 1][1] - a) < 0.002      # split at a camera change: the sound runs on, no fade dip
        cont_out = k + 1 < len(pieces) and abs(pieces[k + 1][0] - b) < 0.002
        fin = "" if cont_in else "afade=t=in:d=0.012,"
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", *lim, "-i", src, "-t", f"{d + 0.2:.3f}", "-an", "-filter_complex" if pad else "-vf", vf, "-frames:v", str(nfr),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-g", str(FPS), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", v])
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", *lim, "-i", src, "-t", f"{d:.4f}", "-vn", "-ac", "2", "-ar", "48000",
             "-af", "apad," + (f"{fin}afade=t=out:st={stats['mute_from'] - a:.4f}:d=0.12" if stats.get("mute_from") and a < stats["mute_from"] < a + d
                     else f"{fin}afade=t=out:st={max(d - 0.015, 0):.4f}:d=0.015" if not cont_out else (fin.rstrip(",") or "anull")),
             "-c:a", "pcm_s16le", au])
        vl.append(v); al.append(au)
        progress.set(slug, "cut", 5 + int(85 * (k + 1) / len(pieces)), f"piece {k + 1}/{len(pieces)}")
    for lst, out, extra in ((vl, P(slug, "face.mp4"), ["-c", "copy"]), (al, P(slug, "voice.wav"), ["-c", "copy"])):
        f = os.path.join(wd, "list.txt")
        open(f, "w").write("".join(f"file '{os.path.abspath(x).replace(os.sep, '/')}'\n" for x in lst))
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f, *extra, out])
    prs = [(a, b) for a, b, _ in pieces]
    words, total = remap(kept, prs)
    joins, o = [], 0.0
    for a, b in prs[:-1]:
        o += round((b - a) * FPS) / FPS; joins.append(round(o, 3))
    json.dump({"words": words, "duration": total, "source": "cut of words_src.json"}, open(P(slug, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    span = sum(b - a for a, b in prs)
    json.dump({"pieces": prs, "joins": joins, "total": round(span, 3), "crop": [cw, ch, y0], "x": xs, **stats}, open(P(slug, "cut.json"), "w"), indent=1)
    shutil.rmtree(wd, ignore_errors=True)
    ks = (cfg.get("keep") or [[0, jl(P(slug, "info.json"))["duration"]]])
    raw_len = sum(b - a for a, b in ks)
    n_cam = sum(1 for (x, y), (x2, y2) in zip(prs, prs[1:]) if abs(y - x2) < 0.002)
    print(f"[facecam] cut: {raw_len:.1f}s kept range -> {span:.1f}s ({len(prs)} pieces, {len(joins) - n_cam} jump cuts + {n_cam} source camera changes, {stats['fillers']} fillers, "
          f"{stats['retake_words']} retake words removed); crop {cw}x{ch} (face-tracked x) -> {ow}x{oh}")
    if ch < 900 and oh > ow:
        print(f"[facecam] note: the face crop is only {cw}x{ch} source px (upscaled {H / ch:.1f}x) - a 1080p+ recording looks sharper")
    progress.set(slug, "cut", 100, f"{span:.1f}s, {len(joins)} jump cuts")


def transcript(slug):
    words = jl(P(slug, "words.json"))["words"]; cj = jl(P(slug, "cut.json"), {})
    gs = C1.caption_groups(words, breaks=cj.get("joins", []), n=7)
    for g in gs:
        print(f"[{words[g[0]]['s']:6.2f}-{words[g[-1]]['e']:6.2f}] " + " ".join(f"{words[i]['w']}" for i in g))
    print(f"total talk {words[-1]['e']:.2f}s; jump cuts at {', '.join(str(j) for j in cj.get('joins', []))}")


# ================================================================ person matte (captions behind the speaker)
_SESS = [None]
_MDIR = {}


def face_hash(path):
    """short content hash of a face video (size + first / last 4 MB): the same cut in another project shares its masks"""
    import hashlib
    sz = os.path.getsize(path); h = hashlib.sha1(str(sz).encode())
    with open(path, "rb") as f:
        h.update(f.read(4 << 20))
        if sz > 8 << 20:
            f.seek(-(4 << 20), 2); h.update(f.read())
    return h.hexdigest()[:16]


def matte_dir(slug):
    """person-mask cache for this project's face.mp4: projects/.matte_cache/<face hash>/ (shared by every project with the same cut)"""
    face = P(slug, "face.mp4")
    key = (slug, os.path.getmtime(face), os.path.getsize(face))
    if key not in _MDIR:
        _MDIR[key] = os.path.join(ROOT, "projects", ".matte_cache", face_hash(face))
        os.makedirs(_MDIR[key], exist_ok=True)
    return _MDIR[key]


def _mask_file(slug, f):
    """cached mask of output frame f (old per-project matte/ folders are copied into the shared cache on first use)"""
    mf = os.path.join(matte_dir(slug), f"m{f:05d}.png")
    if not os.path.exists(mf):
        old = P(slug, "matte", f"m{f:05d}.png")
        if os.path.exists(old):
            shutil.copy(old, mf)
    return mf


def _session():
    if _SESS[0] is None:
        try:
            import truststore; truststore.inject_into_ssl()
        except ImportError:
            pass
        from rembg import new_session
        try:
            _SESS[0] = new_session("u2net_human_seg")
        except Exception as e:
            print("[facecam] u2net_human_seg unavailable (", str(e)[:80], ") -> u2netp")
            _SESS[0] = new_session("u2netp")
    return _SESS[0]


def matte(slug, ranges):
    """person masks for output frames in ranges [(a, b)] (cached in projects/.matte_cache/<face hash>/), -> media webms (VP9 alpha) of the caption band"""
    import numpy as np
    from PIL import Image
    from rembg import remove
    face = P(slug, "face.mp4"); outs = []
    by, bh = BAND
    done = 0; todo = sum(int(round((b - a) * FPS)) for a, b in ranges)
    for k, (a, b) in enumerate(ranges):
        f0 = int(round(a * FPS)); n = max(1, int(round((b - a) * FPS)))
        out = P(slug, "hf_short", "media", f"matte_{f0:05d}_{n}.webm")
        outs.append((a, n / FPS, out))
        rd = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{f0 / FPS:.4f}", "-i", face, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                              stdout=subprocess.PIPE)
        wr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{bh}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", "-b:v", "0", "-crf", "28", "-deadline", "realtime",
                               "-cpu-used", "8", "-row-mt", "1", out], stdin=subprocess.PIPE)
        for j in range(n):
            buf = rd.stdout.read(W * H * 3)
            if len(buf) < W * H * 3:
                break
            fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            mf = _mask_file(slug, f0 + j)
            if os.path.exists(mf):
                m = Image.open(mf)
            else:
                m = remove(Image.fromarray(fr).resize((540, 960)), session=_session(), only_mask=True).convert("L")
                m.save(mf)
            m = np.asarray(m.resize((W, H), Image.BILINEAR), dtype=np.float32)
            al = np.clip((m - 50) * 1.5, 0, 255).astype(np.uint8)[by:by + bh]
            rgba = np.dstack([fr[by:by + bh], al])
            wr.stdin.write(rgba.tobytes())
            done += 1
            if done % 30 == 0:
                progress.set(slug, "build", 10 + int(40 * done / max(todo, 1)), f"person matte {done}/{todo} frames")
        rd.stdout.close(); rd.wait(); wr.stdin.close(); wr.wait()
    return outs


def coverage(slug, a, b, box):
    """share of a caption box (x0, y0, x1, y1 in output px) covered by the speaker between a and b (cached masks); None = no mask"""
    import numpy as np
    from PIL import Image
    x0, y0, x1, y1 = [int(v / 2) for v in box]; vals = []
    for t in (a + 0.08, (a + b) / 2, b - 0.08):
        f = _mask_file(slug, int(round(t * FPS)))
        if os.path.exists(f):
            m = np.asarray(Image.open(f))[max(y0, 0):max(y1, 1), max(x0, 0):max(x1, 1)]
            if m.size:
                vals.append(float((m > 128).mean()))
    return max(vals) if vals else None


# ================================================================ build
AUTO_IN = ["glitch", "blur", "blob", "glitch", "push"]      # face -> graphic
AUTO_OUT = ["card", "glitch", "blur", "push", "card", "blur"]  # graphic -> face
AUTO_X = ["push", "blob", "diag", "push", "blur"]          # graphic -> graphic


def resolve_beats(K, cfg, total):
    beats = []
    for k, b in enumerate(cfg.get("beats", [])):
        b = dict(b)
        t = K.when(b.get("at", b.get("t")), None)
        if t is None:
            print(f"[facecam] beat {k} ({b['type']}): no time - skipped"); continue
        t = max(0.0, t - 0.04)
        if b.get("until") is not None:
            e = K.when(b["until"], t + 1.5)
            if "@end" not in str(b["until"]) and not isinstance(b["until"], (int, float)):
                e -= 0.04                                  # until "word" = up to that word's start
        else:
            e = t + float(b.get("dur", 1.5))
        t = round(t * FPS) / FPS; e = round(min(e, total) * FPS) / FPS
        b["t"], b["e"], b["k"] = t, e, k
        if b["type"] == "broll":
            b["full"] = not b.get("over")
        else:
            b["full"] = C1.is_fullscreen(b["type"], b) if b["type"] in C1.DEVICES else False
        beats.append(b)
    beats.sort(key=lambda b: b["t"])
    full = [b for b in beats if b["full"]]
    for x, y in zip(full, full[1:]):
        if y["t"] < x["e"]:
            if y["t"] - x["t"] < 0.4:
                print(f"[facecam] WARNING beats {x['k']} and {y['k']} start together - {y['type']} moved")
            x["e"] = y["t"]
        elif y["t"] - x["e"] < 0.35:                      # a face flash shorter than 0.35 s reads as a glitch: join the beats
            x["e"] = y["t"]
    for b in beats:
        if b["e"] - b["t"] < 0.3:
            print(f"[facecam] WARNING beat {b['k']} ({b['type']}) is only {b['e'] - b['t']:.2f}s")
    return beats


STRICT = False                     # --strict: the density guard trims the lowest-value graphics


def density_guard(slug, cfg, beats, total, strict=None):
    """studio/density.py on the resolved beats (output times): prints graphics / b-roll / face %, WARNINGs on the offending beats;
    --strict (or facecam.json "density": {"strict": true}) drops the decorative ones (numbers + the hook stay). Report: out/density.json"""
    from studio import density as DG
    if strict is None:                             # `python -m studio.facecam` runs as __main__: the flag travels in the env
        strict = STRICT or os.environ.get("RONA_DENSITY_STRICT") == "1"
    L = DG.limits(P(slug), cfg, strict=strict)
    os.makedirs(P(slug, "out"), exist_ok=True)
    kept, removed, _, _ = DG.guard(slug, beats, total, L, out=P(slug, "out", "density.json"))
    return kept


def merge_ranges(rs, gap=0.02):
    """[(a, b)] -> sorted, overlapping / touching ranges merged (captions-off ranges: one off/on pair per stretch, no flicker)"""
    out = []
    for a, b in sorted((float(a), float(b)) for a, b in rs if b > a):
        if out and a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [tuple(x) for x in out]


def _src_path(slug, src):
    if not src:
        return None
    if os.path.isabs(src):
        return src
    return P(slug, src) if os.path.exists(P(slug, src)) else os.path.join(ROOT, src)


def _broll(K, slug, b, d, cy):
    """a "broll" beat in the current style: the style module's own broll() if it has one, else clipper1's (framed by the theme)"""
    fn = getattr(C1, "broll", None) or C1B.broll
    start = b["in"] if isinstance(b.get("in"), (int, float)) else float(b.get("start", 0) or 0)
    prm = {k: v for k, v in b.items() if k not in ("type", "at", "until", "dur", "in", "out", "t", "e", "k", "full", "rid", "src", "start", "auto",
                                                   "term", "score")}
    return fn(K, b["t"], d, src=_src_path(slug, b.get("src")), start=start, cap_y=cy, **prm)


# ================================================================ b-roll sourcing: nouns -> broll.todo.json -> broll (fetch + gate + sheet + insert)
VERBISH = set("been being have having had get getting got go going went take taking took make making made want wanted say said think thought "
              "guess know knew feel felt look looking see saw come came give gave put let tell told try tried work worked dive diving do doing "
              "done start started keep kept wanna gotta lot lots kind sort thing things stuff time times way ways pretty cool fun best better "
              "really actually basically literally obviously probably definitely last first next other another every something anything "
              "before after left right part again still even though".split())
TODO_HELP = ("Edit me, then: python -m studio.facecam broll <slug> [--insert]. Per item: skip false = fetch a picture for it (literal only: the "
             "exact thing named, never mood filler - leave a line to a device when nothing real exists); queries = specific searches (best "
             "first); kind photo | video; from [wiki, openverse, nasa, youtube] (nasa = NASA public-domain images / video); src = your own file "
             "(project-relative) + in = video start s; yt = a YouTube id of a real film of the subject (studio.rushes download) + in; dur 1.3-2.6 s; "
             "at = the spoken word (word#2 / word@>12.5 for a later time); motion push|pull|pan_l|pan_r|drift; fit cover|blur; over lower|upper|pip; "
             "force true = insert even when the gate scores it a likely miss.")


def nouns(slug):
    """names / things / places / numbers in the CUT transcript (output times) -> projects/<slug>/broll.todo.json (Claude edits it)"""
    from studio.clipper import COMMON, NUMWORDS, _norm
    cfg = cfg_of(slug); use_style(cfg)
    fx = {k.lower(): v for k, v in (cfg.get("fix") or {}).items()}
    words = [dict(w, w=fx.get(w["w"].lower(), w["w"])) for w in jl(P(slug, "words.json"))["words"]]
    stop = COMMON | C1B.STOP | VERBISH | C1B.FILLERS
    lower = {_norm(w["w"]) for w in words if _norm(w["w"])[:1].islower()}
    emph = {C1B.tok(e) for e in cfg.get("emph") or []}
    K = C1B.Kit(None, cfg.get("theme"), words)
    total = words[-1]["e"] + 0.5
    beats = resolve_beats(K, dict(cfg, beats=[b for b in cfg.get("beats", []) if not (b.get("auto") and b.get("type") == "broll")]), total)

    def spec(i):                                           # "word" or "word#N" for the i-th word
        tk = C1B.tok(words[i]["w"]); n = sum(1 for w in words[:i] if C1B.tok(w["w"]) == tk) + 1
        return _norm(words[i]["w"]) + (f"#{n}" if n > 1 else "")
    isname = lambda t: (t[:1].isupper() and t.lower() not in stop and t not in lower) or (len(t) >= 2 and t.isupper() and t.lower() not in stop)
    content = lambda t: t and t.lower() not in stop and len(t) >= 4 and not t.lower().endswith("ly") and not re.search(r"\d", t)
    brk = lambda w: w["w"][-1:] in ".?!,;:"
    midcap = {_norm(w["w"]) for k, w in enumerate(words) if k and words[k - 1]["w"][-1:] not in ".?!" and _norm(w["w"])[:1].isupper()}
    found, i = [], 0
    while i < len(words):
        t = _norm(words[i]["w"]); j = i + 1
        if not t:
            i += 1; continue
        first = i == 0 or words[i - 1]["w"][-1:] in ".?!"   # "Hello ..." / "Got ..." at a sentence start is not a name
        if isname(t) and not (first and not t.isupper() and t not in midcap):
            while j < len(words) and not brk(words[j - 1]) and (isname(_norm(words[j]["w"])) or content(_norm(words[j]["w"]))):
                j += 1
            kind = "name"
        elif re.search(r"\d", t) or t.lower() in NUMWORDS - {"one", "two"}:
            while j < len(words) and not brk(words[j - 1]) and (re.search(r"\d", words[j]["w"]) or _norm(words[j]["w"]).lower() in NUMWORDS):
                j += 1
            if j < len(words) and content(_norm(words[j]["w"])) and not brk(words[j - 1]):
                j += 1
            kind = "number"
        elif content(t):
            while j < len(words) and not brk(words[j - 1]) and content(_norm(words[j]["w"])):
                j += 1
            kind = "emph" if any(C1B.tok(words[k]["w"]) in emph for k in range(i, j)) else "noun?"
        else:
            i += 1; continue
        term = " ".join(_norm(w["w"]) for w in words[i:j])
        found.append((term, i, words[i]["s"], words[j - 1]["e"], kind)); i = j
    old = {(it["term"].lower(), it.get("at")): it for it in (jl(P(slug, "broll.todo.json"), {}) or {}).get("items", [])}
    items = []
    for term, i, a, e, kind in found:
        sp = spec(i)
        dev = [f'{b["type"]}{"" if b["full"] else " (over)"}' for b in beats if b["t"] < e + 0.3 and a < b["e"]]
        it = old.get((term.lower(), sp)) or {"term": term, "at": sp, "dur": round(min(2.6, max(1.4, e - a + 0.9)), 1), "kind": "photo",
                                             "queries": [term], "skip": kind != "name"}
        it.update({"t": round(a, 2), "guess": kind, "devices_here": dev})
        items.append(it)
        print(f"  {a:6.2f}s  [{kind:6s}] {term:28s} at {sp:14s}{'  skip' if it.get('skip') else '  FETCH'}{'   (device: ' + ', '.join(dev) + ')' if dev else ''}")
    json.dump({"_help": TODO_HELP, "items": items}, open(P(slug, "broll.todo.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"[facecam] {len(items)} candidates -> {P(slug, 'broll.todo.json')}: set skip false on the CONCRETE ones (names, things, places), write "
          f"specific queries, then python -m studio.facecam broll {slug} [--insert]")


NASA_API = "https://images-api.nasa.gov"


def _nasa_search(q, media):
    import requests
    from studio import gate as G
    try:
        import truststore; truststore.inject_into_ssl()          # Windows: the system certificate store (else SSL error on nasa.gov)
    except ImportError:
        pass
    try:
        r = requests.get(NASA_API + "/search", params={"q": q, "media_type": media}, timeout=30, headers={"User-Agent": "Rona/1.0"})
        items = r.json()["collection"]["items"]
    except Exception as e:
        print("    nasa search failed:", str(e)[:80]); return []
    qw = [w for w in re.split(r"\W+", q.lower()) if len(w) > 2]
    out = []
    for it in items[:40]:
        dd = (it.get("data") or [{}])[0]
        text = f"{dd.get('title', '')} {str(dd.get('description', ''))[:600]} {' '.join(dd.get('keywords') or [])}".lower()
        if qw and sum(w in text for w in qw) < min(2, len(qw)):
            continue
        if G.title_reason(dd.get("title"), q):
            continue
        out.append((dd, it.get("href")))
    return out


def _nasa_files(href):
    import requests
    try:
        return [u.replace("http://", "https://") for u in requests.get(href, timeout=30).json()]
    except Exception:
        return []


def _nasa_meta(dd):
    return {"title": dd.get("title"), "url": f"https://images.nasa.gov/details/{dd.get('nasa_id')}", "license": "Public domain (NASA)",
            "author": f"NASA {dd.get('center') or ''}".strip()}


def _nasa_image(q, dest):
    import requests
    from PIL import Image
    for dd, href in _nasa_search(q, "image")[:6]:
        fs = _nasa_files(href)
        url = next((u for suf in ("~large.jpg", "~orig.jpg", "~medium.jpg") for u in fs if u.lower().endswith(suf)), None)
        if not url:
            continue
        try:
            rr = requests.get(url, timeout=60, headers={"User-Agent": "Rona/1.0"})
            open(dest + ".dl", "wb").write(rr.content)
            with Image.open(dest + ".dl") as im:
                if im.width < 1000:
                    continue
                im = im.convert("RGB"); im.thumbnail((2400, 2400)); im.save(dest, "JPEG", quality=92)
            return _nasa_meta(dd)
        except Exception as e:
            print("    nasa image failed:", str(e)[:80])
        finally:
            if os.path.exists(dest + ".dl"):
                os.remove(dest + ".dl")
    return None


def _nasa_video(q, dest, need):
    from studio import fetch as F, gate as G
    for dd, href in _nasa_search(q, "video")[:6]:
        fs = _nasa_files(href)
        url = next((u for suf in ("~large.mp4", "~medium.mp4", "~orig.mp4") for u in fs if u.lower().endswith(suf)), None)
        if not url:
            continue
        d = _dur(url)
        if d < need + 1.5:
            continue
        for frac in (0.3, 0.55, 0.15, 0.75):
            st = d * frac; have = min(need + 4, d - st - 0.1)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{st:.2f}", "-i", url, "-t", f"{have:.2f}", "-an", "-vf", "scale=-2:'min(1080,ih)'",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", dest], capture_output=True)
            if not os.path.exists(dest):
                continue
            off = F.clean_offset(dest, need, have)
            why = ("talking head" if F.has_talking_head(dest) else None) or (None if off is not None else "no clean window") or G.file_reason(dest)
            if why:
                print(f"    nasa '{dd.get('title', '')[:50]}' @{st:.0f}s: {why}"); os.remove(dest); continue
            return dict(_nasa_meta(dd), source_start=round(st, 2), **{"in": off})
    return None


def _norm_photo(dest):
    from PIL import Image
    with Image.open(dest) as im:
        im = im.convert("RGB"); im.thumbnail((2400, 2400)); im.save(dest + ".tmp.jpg", "JPEG", quality=92)
    os.replace(dest + ".tmp.jpg", dest)


def _fetch_item(slug, it, d, credits, order=None, any_license=False):
    """the file for one todo item: its own src / a YouTube film (rushes) / a search in `from` order -> project-relative path or None"""
    import time
    from studio import fetch as F, clipper as CL
    if it.get("src"):
        return it["src"]
    term_s = re.sub(r"\W+", "_", it["term"].lower()).strip("_")[:30] or "item"
    if it.get("yt"):
        name = "br_" + term_s
        if not os.path.exists(P(slug, "pool", name + ".mp4")):
            from studio import rushes
            rushes.download(slug, [f"{it['yt']}:{name}"], height=720)
        return f"pool/{name}.mp4" if os.path.exists(P(slug, "pool", name + ".mp4")) else None
    video = it.get("kind") == "video"
    rel = f"broll/{term_s}.{'mp4' if video else 'jpg'}"; path = P(slug, rel)
    if os.path.exists(path):
        return rel
    need = float(it.get("dur", 1.8)) + 0.4
    srcs = it.get("from") or order or (["youtube"] if video else ["wiki", "openverse"])
    for q in it.get("queries") or [it["term"]]:
        for s_ in srcs:
            print(f"[broll] '{it['term']}': {s_} '{q}'")
            meta = None
            try:
                if video and s_ == "nasa":
                    meta = _nasa_video(q, path, need)
                elif video and s_ == "youtube":
                    meta = CL._fetch_video(q, path, need, cc=not any_license)
                elif not video and s_ == "nasa":
                    meta = _nasa_image(q, path)
                elif not video and s_ in ("wiki", "openverse"):
                    meta = (F.wiki_image if s_ == "wiki" else F.openverse_image)(q, path)
                    if meta:
                        _norm_photo(path)
            except Exception as e:
                print("    failed:", str(e)[:100]); meta = None
                if os.path.exists(path):
                    os.remove(path)
            if meta:
                if "in" in meta:
                    it["in"] = meta.pop("in")
                credits[os.path.basename(path)] = dict(meta, query=q, term=it["term"])
                return rel
            time.sleep(1.5)
    print(f"[broll]   nothing found for '{it['term']}' - better queries, another 'from', your own 'src' - or leave the line to a device")
    return None


def _score_window(path, texts, start, dur):
    """SigLIP gate on the frames that will be SEEN (a video: inside [start, start + dur])"""
    from studio import gate as G
    if not path.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
        return G.score(path, texts)
    import tempfile
    tmp = os.path.join(tempfile.gettempdir(), f"brwin_{os.getpid()}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.2f}", "-i", path, "-t", f"{max(dur, 0.6):.2f}", "-an", "-vf", "scale=448:-2",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", tmp], capture_output=True)
    try:
        return G.score(tmp if os.path.exists(tmp) else path, texts)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def broll_cmd(slug, insert=False, order=None):
    """fetch a literal picture / clip for every todo item that is not skipped, gate-score it, out/broll.jpg (LOOK), --insert = broll beats"""
    from studio import gate as G
    from PIL import Image, ImageDraw
    cfg = cfg_of(slug)
    todo = jl(P(slug, "broll.todo.json")) or sys.exit(f"run python -m studio.facecam nouns {slug} first")
    d = P(slug, "broll"); os.makedirs(d, exist_ok=True)
    credits = jl(os.path.join(d, "credits.json"), {}) or {}
    tiles = []
    for it in todo["items"]:
        if it.get("skip"):
            continue
        rel = _fetch_item(slug, it, d, credits, order, cfg.get("any_license"))
        if not rel or not os.path.exists(_src_path(slug, rel)):
            it.pop("file", None); continue
        path = _src_path(slug, rel); it["file"] = rel
        video = path.lower().endswith((".mp4", ".mov", ".webm", ".mkv"))
        dur = float(it.get("dur", 1.8))
        if video:
            st, note = C1B.broll_window(path, float(it.get("in", 0) or 0), dur + 0.25)
            if note:
                print(f"[broll]   {it['term']}: {note}")
            it["in"] = st
        it["score"] = _score_window(path, [it["term"]] + (it.get("queries") or [])[:1], float(it.get("in", 0) or 0), dur)
        tiles.append(it)
        print(f"[broll]   {it['term']}: {rel} gate {it['score']}" + ("  <- LIKELY MISS" if it["score"] is not None and it["score"] < G.MIN_MATCH else ""))
    json.dump(todo, open(P(slug, "broll.todo.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(credits, open(os.path.join(d, "credits.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if tiles:                                              # review sheet: 3 frames per clip (start / middle / end of the window) or the photo
        tw, thh = 300, 300; cols = 3
        S = Image.new("RGB", (cols * tw, len(tiles) * (thh + 44)), "#111"); dr = ImageDraw.Draw(S)
        for n, it in enumerate(tiles):
            path = _src_path(slug, it["file"]); y = n * (thh + 44)
            if path.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
                st = float(it.get("in", 0) or 0); dur = float(it.get("dur", 1.8))
                ims = []
                for f in (0.05, 0.5, 0.95):
                    tmp = os.path.join(d, "_s.jpg")
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{st + dur * f:.2f}", "-i", path, "-frames:v", "1", "-vf", "scale=600:-2", tmp])
                    ims.append(Image.open(tmp).convert("RGB") if os.path.exists(tmp) else None)
                if os.path.exists(os.path.join(d, "_s.jpg")):
                    os.remove(os.path.join(d, "_s.jpg"))
            else:
                ims = [Image.open(path).convert("RGB")]
            for k, im in enumerate(ims):
                if im is None:
                    continue
                im.thumbnail((tw - 6, thh)); S.paste(im, (k * tw + 3, y + 40))
            sc = it.get("score")
            dr.text((4, y + 4), f"{it.get('t', 0):.2f}s  {it['term']}  ({it.get('at')})  {os.path.basename(it['file'])}"[:90], fill="yellow")
            dr.text((4, y + 22), f"gate {sc}" if sc is not None else "gate n/a", fill="lime" if (sc or 0) >= G.MIN_MATCH else "red")
        os.makedirs(P(slug, "out"), exist_ok=True); S.save(P(slug, "out", "broll.jpg"), quality=86)
        print(f"[facecam] LOOK at {P(slug, 'out', 'broll.jpg')} ({len(tiles)} items): each must show EXACTLY the thing named (the gate is a hint); "
              f"wrong -> delete the file in broll/ and change queries / from, or skip it")
    if insert:
        insert_broll(slug, todo)


def insert_broll(slug, todo=None):
    """write "broll" beats (auto: true - re-runs replace them) at the todo words that have a file, where no device beat is"""
    from studio import gate as G
    cfg = cfg_of(slug); use_style(cfg)
    todo = todo or jl(P(slug, "broll.todo.json"))
    fx = {k.lower(): v for k, v in (cfg.get("fix") or {}).items()}
    words = [dict(w, w=fx.get(w["w"].lower(), w["w"])) for w in jl(P(slug, "words.json"))["words"]]
    K = C1B.Kit(None, cfg.get("theme"), words); total = words[-1]["e"] + float(cfg.get("end_pad", 0.55))
    keep = [b for b in cfg.get("beats", []) if not (b.get("auto") and b.get("type") == "broll")]
    taken = [(b["t"], b["e"]) for b in resolve_beats(K, dict(cfg, beats=keep), total)]
    motions = ["push", "pan_l", "drift", "pull", "pan_r"]; added = []
    for it in todo["items"]:
        if it.get("skip") or not it.get("file"):
            continue
        if it.get("score") is not None and it["score"] < G.MIN_MATCH and not it.get("force"):
            print(f"[broll] {it['term']}: gate {it['score']} = likely miss - not inserted (\"force\": true after you LOOKED at it)"); continue
        t = K.when(it["at"]); dur = float(it.get("dur", 1.8))
        if t is None:
            continue
        if any(a < t + dur - 0.05 and t - 0.05 < e for a, e in taken):
            print(f"[broll] {it['term']} at {t:.2f}s: a device beat is there - left to the device"); continue
        b = {"type": "broll", "at": it["at"], "dur": dur, "src": it["file"], "auto": True, "term": it["term"],
             "motion": it.get("motion") or motions[len(added) % len(motions)]}
        if it["file"].lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
            b["in"] = float(it.get("in", 0) or 0)
        for k in ("fit", "over", "label", "frame", "x", "y"):
            if k in it:
                b[k] = it[k]
        taken.append((t, t + dur)); added.append(b)
    cfg["beats"] = keep + added
    json.dump(cfg, open(P(slug, "facecam.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"[facecam] {len(added)} broll beats inserted ({', '.join(b['term'] for b in added)}) -> python -m studio.facecam build {slug}")


def use_style(cfg):
    """facecam.json "style": "clipper1" (default) | "clipper2" ... - a module studio/<style>.py with clipper1's API
    (Kit, THEMES, DEVICES, TRANSITIONS, captions, devices); new styles `from studio.clipper1 import *` and override what differs."""
    global C1
    import importlib
    from studio import headcast_styles as HS
    st = cfg.get("style") or "clipper1"
    if not HS.is_headcast(st) and not clipper_style(st):    # a member's style that stopped loading: say why, not "No module named studio.<id>"
        sys.exit(_style_problem(st) or f"unknown style {st}")
    C1 = importlib.import_module("studio." + ("clipper1" if HS.is_headcast(st) else st))     # Head Cast presets: studio/headcast.py builds
    return C1


def clipper_style(style):
    """facecam.json "style" clipper1 ... clipper16 -> the module (studio/clipperN.py with clipper1's API), else None"""
    if not re.fullmatch(r"clipper\d{1,2}", str(style or "")) or not os.path.exists(os.path.join(ROOT, "studio", f"{style}.py")):
        return None
    import importlib
    return importlib.import_module("studio." + style)


def _clip_theme(style, mod):
    """the look's default theme (studio/clipstyles.py CLIPPERS), else the module's first theme"""
    try:
        from studio.clipstyles import CLIPPERS
        th = (CLIPPERS.get(style) or {}).get("theme")
        if th in mod.THEMES:
            return th
    except Exception:
        pass
    return next(iter(mod.THEMES))


def _static(rel):
    """a page URL for app/static/<rel> when the file exists, else None"""
    return "/static/" + rel if os.path.exists(os.path.join(ROOT, "app", "static", *rel.split("/"))) else None


GROUPS = [{"id": "user", "name": "Your styles"}, {"id": "clipper", "name": "Clipper styles - pro short-form looks"},
          {"id": "creator", "name": "Creator-inspired looks"}]


def styles():
    """the styles of the app's Head Cast Studio tab, in page order: the member's trained styles (group "user", YOUR STYLE badge), the 16
    Clipper styles (group "clipper", 9:16 only) and the creator-inspired presets (group "creator", "<Name>-style").
    [{id, name, tagline, engine (= facecam.json "style" / --style), group, aspects (what it can make: ["9:16"] = Shorts only),
      best (the aspect it was made for), preview, poster (page URLs or None), user}]"""
    from studio import headcast_styles as HS
    out = []
    try:
        from studio import user_styles as U
        for p in HS.user_presets():
            sid = p["style_id"]
            have = lambda f: os.path.exists(U.path(sid, f))
            out.append({"id": sid, "name": p.get("name") or sid, "tagline": p.get("tagline") or "", "engine": sid, "group": "user",
                        "aspects": ["16:9", "9:16"], "best": p.get("aspect") or "16:9", "base": p.get("base"), "user": True,
                        "preview": f"/user_styles/{sid}/preview.mp4" if have("preview.mp4") else None,
                        "poster": f"/user_styles/{sid}/poster.jpg" if have("poster.jpg") else None})
    except Exception as e:                                  # a broken member style never hides the built-in list
        print(f"[facecam] your styles: {e}", file=sys.stderr)
    try:
        from studio.clipstyles import CLIPPERS
    except Exception:
        CLIPPERS = {"clipper1": {"name": "Clipper 1", "tagline": "Our pro short-form look: graphics act out every line, glowing accent word, captions behind you."}}
    for k, c in CLIPPERS.items():
        if not os.path.exists(os.path.join(ROOT, "studio", f"{k}.py")):
            continue
        out.append({"id": k, "name": c["name"], "tagline": c["tagline"], "engine": k, "group": "clipper", "aspects": ["9:16"], "best": "9:16",
                    "user": False, "preview": _static(f"clipstyles/{k}.mp4"), "poster": _static(f"clipstyles/{k}.jpg")})
    for k in HS.PRESETS:
        p = HS.preset(k)
        out.append({"id": k, "name": p["ref"].split(" (")[0] + "-style", "tagline": p.get("tagline", p["name"]), "engine": k, "group": "creator",
                    "aspects": ["16:9", "9:16"], "best": p.get("aspect", "16:9"), "user": False,
                    "preview": _static(f"headcast/{k}.mp4"), "poster": _static(f"headcast/{k}.jpg")})
    return out


def headcast(slug):
    """the Head Cast engine when facecam.json "style" is a creator preset (studio/headcast_styles.py), else None"""
    from studio import headcast_styles as HS
    if HS.is_headcast((jl(P(slug, "facecam.json"), {}) or {}).get("style")):
        from studio import headcast
        return headcast
    return None


def build(slug):
    if headcast(slug):
        return headcast(slug).build(slug)
    cfg = cfg_of(slug); cj = jl(P(slug, "cut.json"))
    use_style(cfg)
    if not cj:
        sys.exit("run `cut` first")
    fx = {k.lower(): v for k, v in (cfg.get("fix") or {}).items()}
    words = [dict(w, w=fx.get(w["w"].lower(), w["w"])) for w in jl(P(slug, "words.json"))["words"]]
    face_len = _dur(P(slug, "face.mp4"))
    total = round(min(face_len - 0.04, words[-1]["e"] + float(cfg.get("end_pad", 0.55))) * FPS) / FPS
    hf = P(slug, "hf_short")
    keep_matte = {os.path.basename(f) for f in glob.glob(os.path.join(hf, "media", "matte_*.webm"))}
    tmpm = P(slug, "_matte_keep"); os.makedirs(tmpm, exist_ok=True)
    for f in keep_matte:
        shutil.move(os.path.join(hf, "media", f), os.path.join(tmpm, f))
    shutil.rmtree(hf, ignore_errors=True); os.makedirs(os.path.join(hf, "media"))
    for f in os.listdir(tmpm):
        shutil.move(os.path.join(tmpm, f), os.path.join(hf, "media", f))
    shutil.rmtree(tmpm, ignore_errors=True)
    progress.set(slug, "build", 5, "composition")
    shutil.copy(P(slug, "face.mp4"), os.path.join(hf, "media", "face.mp4"))
    sfx_list = []

    last_sfx = {}

    def snd(t, kind, vol):
        """library/sfx/INDEX.json categories (C1B.pick_sfx): never the same file twice in a row, "pop" -> C1B.POP_FALLBACK (silent)"""
        if os.environ.get("RONA_NO_AUTO_SFX"):           # sound-design agent mode
            return
        if t > total - 0.05:
            return
        if any(abs(t - x[1]) < 0.09 and x[3] == kind for x in sfx_list):
            return
        f = C1B.pick_sfx(kind, len(sfx_list) * 7 + int(t * 10), last_sfx.get(kind))
        if not f:
            return
        last_sfx[kind] = f
        if t < 1.0:
            vol *= 0.5
        sfx_list.append((f, max(t, 0), round(vol, 3), kind))
    K = C1.Kit(hf, cfg.get("theme", "neon"), words, sfx=snd, face="media/face.mp4", emph=cfg.get("emph"))
    th = K.th
    beats = density_guard(slug, cfg, resolve_beats(K, cfg, total), total)
    full = [b for b in beats if b["full"]]
    # ---- face segments (everything that is not a full-screen graphic)
    segs, t0 = [], 0.0
    for b in full:
        if b["t"] - t0 > 0.02:
            segs.append((t0, b["t"]))
        t0 = max(t0, b["e"])
    if total - t0 > 0.02:
        segs.append((t0, total))
    # ---- talkfx (studio/talkfx): effects pre-rendered on the speaker's own footage, shown inside #facew above #fz; no caption
    # matte inside their windows (the matte would show the un-effected speaker on top) and captions there sit in front
    tfx = None
    if any(b["type"] == "talkfx" for b in beats):
        from studio.talkfx import engine as TFXE
        progress.set(slug, "build", 8, "talking-head effects")
        tfx = TFXE.facecam(slug, cfg, K, beats, total, segs, words, [j for j in cj.get("joins", []) if j < total],
                           float(cfg.get("punch", 1.12)), P(slug, "face.mp4"), hf, style_mod=C1)
    els = K.els
    els.append(f'<div class="clip c1" data-start="0" data-duration="{total:.3f}" data-track-index="1" style="z-index:1;{C1.tvars(th)}">'
               f'<div class="c1bg"></div><div class="c1scan"></div><div class="c1vig"></div></div>')
    els.append(f'<div id="facew" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="2" style="inset:0;z-index:2;overflow:hidden;'
               f'transform-origin:50% 48%"><div id="fz" style="position:absolute;inset:0;transform-origin:50% 36%"><video id="facev" class="clip" data-start="0" '
               f'data-duration="{total:.3f}" data-track-index="3" muted playsinline src="media/face.mp4" data-volume="0" style="position:absolute;inset:0;'
               f'width:100%;height:100%;object-fit:cover"></video></div>{tfx["html"] if tfx else ""}</div>')
    # ---- person matte (captions behind the speaker) + captions, each group placed where it stays readable
    cap = cfg.get("caption") or {}
    bounds = sorted({round(b["t"], 3) for b in full} | {round(b["e"], 3) for b in full})
    behind = cfg.get("behind", True)
    cy, hy = cap.get("y", 1090), cap.get("behind_y", 330)
    pz = float(cfg.get("punch", 1.12))
    place = None
    if behind and segs:
        progress.set(slug, "build", 10, "person matte")
        mts = matte(slug, TFXE.minus(segs, tfx["wins"]) if tfx else segs)
        live = {os.path.basename(f) for _, _, f in mts}
        for f in glob.glob(os.path.join(hf, "media", "matte_*.webm")):
            if os.path.basename(f) not in live:
                os.remove(f)
        vids = "".join(f'<video class="clip" data-start="{a:.3f}" data-duration="{d:.3f}" data-track-index="{60 + k}" muted playsinline '
                       f'src="media/{os.path.basename(f)}" data-volume="0" style="position:absolute;left:0;top:{BAND[0]}px;width:{W}px;height:{BAND[1]}px"></video>'
                       for k, (a, d, f) in enumerate(mts))
        els.append(f'<div id="mattew" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="11" style="inset:0;z-index:6;overflow:hidden;'
                   f'transform-origin:50% 48%"><div id="mz" style="position:absolute;inset:0;transform-origin:50% 36%">{vids}</div></div>')
        lim = float(cap.get("max_cover", 0.42)); stat = {"chest": 0, "head": 0, "front": 0}

        seg_pick = {}

        def place(g_i, a, b, g):
            """chest (behind mic / hands) if the body leaves it readable, else behind the top of the head, else in front at the chest;
            one choice per face beat so the captions do not jump around"""
            if tfx and TFXE.inside(a, tfx["wins"]):           # a talkfx window: no matte there - captions in front
                return cy, "front"
            sk = next((k for k, (s0, s1) in enumerate(segs) if s0 - .05 <= a < s1), None)
            if sk is None:
                return cy, "front"
            if sk in seg_pick:
                return seg_pick[sk]
            w, hu, hd = C1.caption_box(words, g, cfg.get("emph"))
            s0, s1 = segs[sk]

            def cov(box):                                  # worst case over the punch-in scales (origin 50% 36%)
                vals = []
                for sc in (1.0, pz):
                    x0, y0, x1, y1 = box
                    bb = (540 + (x0 - 540) / sc, 691 + (y0 - 691) / sc, 540 + (x1 - 540) / sc, 691 + (y1 - 691) / sc)
                    c = coverage(slug, s0, s1, bb)
                    if c is None:
                        return None
                    vals.append(c)
                return max(vals)
            pick = (cy, "front"); name_ = "front"
            c = cov((540 - w / 2, cy - hu, 540 + w / 2, cy + hd))
            if c is not None and c <= lim:
                pick = (cy, "back"); name_ = "chest"
            elif cap.get("head", True) and sk % int(cap.get("head_every", 2)) == 0:   # mixed with chest captions like the reference
                for y in range(int(hy), 150, -30):         # behind the top of the head: the accent word must stay readable
                    ca = cov((540 - w / 2, y, 540 + w / 2, y + hd)); cl = cov((540 - w / 2, y - hu, 540 + w / 2, y))
                    if ca is not None and ca <= 0.22 and cl <= 0.3:
                        pick = (y, "back"); name_ = "head"; break
            stat[name_] += 1; seg_pick[sk] = pick
            return pick
    caps = C1.captions_html(K, words, cfg.get("emph"), y=cy, breaks=sorted(set(bounds) | (tfx["edges"] if tfx else set())), total=total, n=cap.get("words", 4), place=place)
    if isinstance(caps, str):
        caps = {"front": caps}
    for layer, z, tr in (("back", 5, 10), ("front", 7, 12)):
        els.append(f'<div id="caps{"f" if layer == "front" else ""}" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="{tr}" '
                   f'style="inset:0;z-index:{z}">{caps.get(layer, "")}</div>')
    if place:
        print(f"[facecam] captions per face beat: {stat['chest']} behind the mic / body at the chest, {stat['head']} behind the head (top), {stat['front']} in front at the chest")
    FW = "#facew,#mattew" if behind else "#facew"
    FZ = "#fz,#mz" if behind else "#fz"
    # ---- jump-cut punch-ins (alternate 1.0 / punch at every join)
    joins = [j for j in cj.get("joins", []) if j < total]
    K.js.append(f'tl.set("{FZ}",{{scale:1}},0);')
    for n_, j in enumerate(joins):
        K.js.append(f'tl.set("{FZ}",{{scale:{pz if n_ % 2 == 0 else 1.0}}},{j:.3f});')
    # ---- devices
    used, trans_used = [], []
    progress.set(slug, "build", 55, "devices")
    from studio import shortstyles as SS
    for b in beats:
        d = b["e"] - b["t"]
        if b["type"] == "broll":
            b["rid"] = _broll(K, slug, b, d, cy)
            if not b["rid"]:
                continue
        elif b["type"] == "talkfx":                       # rendered with the face layer above (studio/talkfx)
            if not b.get("_tfx_ok"):
                continue
        elif b["type"] in C1.DEVICES:
            b["rid"] = C1.call(K, b["type"], b["t"], d, b)
        elif b["type"] in SS.DEVICES and b["type"] not in ("split", "card", "number"):
            SS.DEVICES[b["type"]](K, b["t"], d, **{k: v for k, v in b.items() if k not in ("type", "at", "until", "dur", "in", "out", "t", "e", "k", "full")})
            K.mark(b["t"])
        else:
            print(f"[facecam] unknown beat type {b['type']}"); continue
        used.append(b["type"])
    # ---- captions off during full-screen beats and over-the-face UI
    for b in full:
        if b["type"] != "broll":                           # captions keep running over b-roll cut-aways
            K.caps_off.append((b["t"], b["e"]))
    if tfx:                                                # effects whose caption policy is "off" + their moments for the sound agent
        K.caps_off += tfx["caps_off"]; K.marks += tfx["marks"]
    # ---- transitions (a style module may bring its own AUTO_IN / AUTO_OUT / AUTO_X lists and "card" transition)
    A_IN, A_OUT, A_X = (getattr(C1, n, None) or d for n, d in (("AUTO_IN", AUTO_IN), ("AUTO_OUT", AUTO_OUT), ("AUTO_X", AUTO_X)))
    tin = lambda b: b.get("in") if isinstance(b.get("in"), str) else None     # broll "in" = a number (video start), not a transition
    ni = no = nx = 0
    full = [b for b in full if b.get("rid") is not None or b["type"] != "broll"]
    for k, b in enumerate(full):
        prev = full[k - 1] if k and abs(full[k - 1]["e"] - b["t"]) < 0.02 else None
        sel_in = f'#{b["rid"]}' if b.get("rid") else None
        br = b["type"] == "broll" or (prev is not None and prev["type"] == "broll")
        if prev is None:                                   # face -> graphic
            if tin(b):
                kind = tin(b)
            elif b["type"] == "broll" or b["t"] < 0.25:     # b-roll: a clean cut (+ its whoosh); a beat at the very start: no lead-in
                kind = "cut"
            else:
                kind = A_IN[ni % len(A_IN)]; ni += 1
            _trans(K, kind, b["t"], FW, sel_in, into_face=False, total=total)
        else:
            kind = tin(b) or prev.get("out") or ("cut" if br else A_X[nx % len(A_X)])
            if not tin(b) and not prev.get("out") and not br:
                nx += 1
            if kind == "card" and "card" not in C1.TRANSITIONS:
                kind = "push"
            _trans(K, kind, b["t"], f'#{prev["rid"]}' if prev.get("rid") else None, sel_in, into_face=False, total=total)
        trans_used.append(kind)
        nxt = full[k + 1] if k + 1 < len(full) and abs(full[k + 1]["t"] - b["e"]) < 0.02 else None
        if nxt is None and b["e"] < total - 0.05:          # graphic -> face
            if b.get("out"):
                kind = b["out"]
            elif b["type"] == "broll":
                kind = "cut"
            else:
                kind = A_OUT[no % len(A_OUT)]; no += 1
            _trans(K, kind, b["e"], sel_in, FW, into_face=True, total=total)
            trans_used.append(kind)
    for a, b in merge_ranges(K.caps_off):                  # merged: no flicker when an over-face device starts as a full beat ends
        K.js.append(f'tl.set("#caps,#capsf",{{opacity:0}},{max(a, 0):.3f});tl.set("#caps,#capsf",{{opacity:1}},{b:.3f});')
    # ---- audio: voice + music bed + sfx -> -14 LUFS master
    progress.set(slug, "build", 85, "audio mix")
    from studio import shorts
    m = cfg.get("music", "gen")
    music = None
    if m == "gen":
        music = shorts.gen_bed(os.path.join(hf, "media", "bed.mp3"), total + 0.5, 0.0, bpm=cfg.get("bpm", 112))
    elif m == "auto":
        fs = sorted(glob.glob(os.path.join(shorts.MUSIC, "*.mp3")) + glob.glob(os.path.join(shorts.MUSIC, "*.wav")))
        music = fs[sum(map(ord, slug)) % len(fs)] if fs else shorts.gen_bed(os.path.join(hf, "media", "bed.mp3"), total + 0.5, 0.0, bpm=cfg.get("bpm", 112))
    elif m:
        music = m if os.path.isabs(m) else (P(slug, m) if os.path.exists(P(slug, m)) else os.path.join(ROOT, m))
    shorts.mix_audio(slug, os.path.join(hf, "media", "mix.m4a"), total, voice_fx(slug, cfg), music, cfg.get("music_db", -20), None, [],
                     [x[:3] for x in sfx_list])
    els.append(f'<audio id="mix" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="40" src="media/mix.m4a" data-volume="1"></audio>')
    css = (TFXE.face_css(C1.CSS) if tfx else C1.CSS) + "#facew{will-change:transform}"   # talkfx clips keep the style's #facev look
    page(hf, {"faces": C1.FACES + [f for f in SS.FACES if f not in C1.FACES], "css": css}, W, H, total, els, K.js)
    # ---- report + meta for render / sheet / qc (studio.shorts)
    gfx = sum(b["e"] - b["t"] for b in full)
    brl = sum(b["e"] - b["t"] for b in full if b["type"] == "broll")
    beats = [b for b in beats if b["type"] != "talkfx" or b.get("_tfx_ok")]   # a skipped talking-head effect is not in the video:
    over = sum(b["e"] - b["t"] for b in beats if not b["full"])                # not in short.json (sound brief, sheet, Premiere V2)
    vis_joins = [j for j in joins if any(a + 0.02 < j < e - 0.02 for a, e in segs)]
    cuts = sorted(set(vis_joins) | set(bounds) - {0.0, total})
    marks = sorted(set(K.marks) | {round(b["t"], 3) for b in beats} | {round(b["e"], 3) for b in beats})
    json.dump({"total": total, "fps": FPS, "cuts": cuts, "fx": marks, "beats": [{"type": b["type"], "t": b["t"], "e": b["e"], "full": b["full"], **({"label": b.get("term") or os.path.basename(str(b.get("src")))} if b["type"] == "broll" else {}),
                                                                                               **({"label": str(b.get("fx")), **(b.get("_tfx_brief") or {})} if b["type"] == "talkfx" else {})} for b in beats],
               "segments": segs, "music": music}, open(os.path.join(hf, "short.json"), "w"), indent=1)
    face_beats = [e - a for a, e in segs]
    print(f"[facecam] {slug}: {total:.1f}s, {len(beats)} beats ({len(set(used))} different devices: {', '.join(sorted(set(used)))}), "
          f"b-roll {100 * brl / total:.0f}% + graphics {100 * (gfx - brl) / total:.0f}% full-screen + {100 * over / total:.0f}% on the face, face {100 * (total - gfx) / total:.0f}% "
          f"in {len(segs)} beats ({min(face_beats or [0]):.1f}-{max(face_beats or [0]):.1f}s), transitions {', '.join(sorted(set(trans_used)))}, "
          f"{len(vis_joins)} visible jump cuts, {len(sfx_list)} sfx")
    if brl / total < 0.15:
        print("[facecam] note: barely any b-roll - aim at ~25-35 % b-roll cut-aways on the concrete nouns (python -m studio.facecam nouns / broll)")
    if (gfx - brl) / total > 0.4:
        print("[facecam] note: graphics over 40 % - the mix is face (biggest share) + b-roll 25-35 % + style graphics 20-30 %")
    if (total - gfx) / total < 0.3:
        print("[facecam] note: the face is under 30 % of the runtime - give lines back to the speaker")
    for a, e in segs:
        if e - a > 3.5:
            print(f"[facecam] note: face beat {a:.1f}-{e:.1f}s is {e - a:.1f}s long (reference: 0.5-2 s) - add a beat or an over-the-face device")
    for x, y in zip(used, used[1:]):
        if x == y and x != "broll":
            print(f"[facecam] note: {x} twice in a row")
    progress.set(slug, "build", 100, f"{len(beats)} beats")


def _trans(K, kind, T, out_sel, in_sel, into_face, total):
    if kind in ("cut", None):
        return
    th = K.th
    if kind == "card" and "card" in C1.TRANSITIONS:          # the style's own speaker-card transition
        C1.TRANSITIONS["card"](K, T, out_sel=out_sel, in_sel=in_sel, into_face=into_face, total=total)
        return
    if kind == "card":
        if into_face:                                       # the speaker arrives in a rounded glowing card, then punches to full screen
            sh = f"0 0 0 6px {th['ac']}, 0 0 90px {C1._rgba(th['ac'], .75)}"
            C1.ft(K, in_sel, T, {"scale": .62, "borderRadius": 90, "boxShadow": sh, "filter": "blur(10px)"},
                  {"scale": .66, "filter": "blur(0px)", "duration": .16, "ease": "power2.out", "immediateRender": False})
            C1.to(K, in_sel, T + .3, {"scale": 1, "borderRadius": 0, "boxShadow": "0 0 0 0px rgba(0,0,0,0), 0 0 0px rgba(0,0,0,0)", "duration": .26, "ease": "expo.in"})
            K.caps_off.append((T, T + .5))
            K.sfx(T, "pop", .18); K.sfx(T + .3, "whoosh", .2); K.mark(T); K.mark(T + .3); K.mark(T + .56)
        else:                                               # the speaker shrinks into a card, then the graphic cuts in
            C1.to(K, out_sel, T - .3, {"scale": .64, "borderRadius": 90, "boxShadow": f"0 0 0 6px {th['ac']}, 0 0 90px {C1._rgba(th['ac'], .75)}",
                                       "duration": .26, "ease": "power3.out"})
            C1.st(K, out_sel, T, {"scale": 1, "borderRadius": 0, "boxShadow": "none"})
            K.caps_off.append((max(T - .3, 0), T)); K.sfx(T - .3, "whoosh", .18); K.mark(max(T - .3, 0))
        return
    fn = C1.TRANSITIONS.get(kind)
    if not fn:
        print(f"[facecam] unknown transition {kind}"); return
    fn(K, T, out_sel=out_sel, in_sel=in_sel)
    if into_face and kind in ("push", "blur") and out_sel is None:
        pass


# ================================================================ review
def sheet(slug):
    if headcast(slug):
        return headcast(slug).sheet(slug)
    from studio import shorts
    shorts.sheet(slug)
    from PIL import Image, ImageDraw
    meta = jl(P(slug, "hf_short", "short.json")); out = P(slug, "out", "short.mp4")
    tiles = []
    for b in meta.get("beats", []):
        for f in (0.35, 0.8):
            tt = b["t"] + (b["e"] - b["t"]) * f
            tmp = P(slug, "out", "_b.png")
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{tt:.3f}", "-i", out, "-frames:v", "1", "-vf", "scale=270:480", tmp])
            tiles.append((Image.open(tmp).convert("RGB"), f"{tt:.2f}s {b['type']} {b.get('label', '')}".strip()))
    if not tiles:
        return
    cols = 8; S = Image.new("RGB", (cols * 270, math.ceil(len(tiles) / cols) * 504), "#111"); d = ImageDraw.Draw(S)
    for k, (im, lab) in enumerate(tiles):
        x, y = (k % cols) * 270, (k // cols) * 504
        S.paste(im, (x, y + 24)); d.text((x + 4, y + 4), lab[:40], fill="yellow")
    S.save(P(slug, "out", "beats.jpg"), quality=86); os.remove(P(slug, "out", "_b.png"))
    print(P(slug, "out", "beats.jpg"))


def render(slug, workers=None):
    from studio import shorts
    shorts.render(slug, int(workers or os.environ.get("RONA_WORKERS") or 4))
    finish(slug)


def finish(slug):
    """film finish after the render (hf_short/short.json "finish", written by the Head Cast build per style): motion blur ONLY in the zoom
    windows (tmix 1-2-1 = a ~180 deg shutter; never across a cut), edge-only chromatic aberration on the full-screen transitions
    (rgbashift through a radial mask: the centre / text stays clean), a light vignette, then luma grain (noise, temporal, no colour
    noise) over everything. One re-encode (NVENC when available), audio copied bit-exact. RONA_NO_FINISH=1 skips it."""
    meta = jl(P(slug, "hf_short", "short.json"), {}) or {}; fin = meta.get("finish") or {}
    out = P(slug, "out", "short.mp4")
    if os.environ.get("RONA_NO_FINISH") == "1" or not os.path.exists(out) or not any(fin.get(k) for k in ("grain", "vig", "mblur", "ca")):
        return
    import time
    from studio import enc as ENC
    t_0 = time.time(); W_, H_ = meta.get("w", W), meta.get("h", H); fps = meta.get("fps", FPS)
    en = lambda ws: "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in ws)
    ins = ["-i", out]; fl = []; cur = "[0:v]"; n = 0
    if fin.get("mblur"):
        fl.append(f"{cur}split[mb0][mb1];[mb1]tmix=frames=3:weights='1 2 1'[mb2];[mb0][mb2]overlay=enable='{en(fin['mblur'])}'[v{n}]"); cur = f"[v{n}]"; n += 1
    if fin.get("ca"):
        from PIL import Image
        import numpy as np
        yy, xx = np.mgrid[0:H_ // 4, 0:W_ // 4]
        r = np.sqrt(((xx - W_ / 8) / (W_ / 8)) ** 2 + ((yy - H_ / 8) / (H_ / 8)) ** 2)
        mp = P(slug, "out", "_camask.png")
        Image.fromarray((np.clip((r - .55) / .45, 0, 1) * 255).astype(np.uint8)).resize((W_, H_), Image.BILINEAR).save(mp)
        ins += ["-loop", "1", "-framerate", str(fps), "-t", f"{_dur(out) + .2:.2f}", "-i", mp]
        fl.append(f"{cur}split[c0][c1];[c1]rgbashift=rh=-5:bh=5:rv=-1:bv=1:edge=smear[c2];[1:v]format=gray[cm];[c2][cm]alphamerge[c3];"
                  f"[c0][c3]overlay=enable='{en(fin['ca'])}'[v{n}]"); cur = f"[v{n}]"; n += 1
    if fin.get("vig"):
        fl.append(f"{cur}vignette=angle={float(fin['vig']):.3f}[v{n}]"); cur = f"[v{n}]"; n += 1
    if fin.get("grain"):
        fl.append(f"{cur}noise=c0s={int(fin['grain'])}:c0f=t+u[v{n}]"); cur = f"[v{n}]"; n += 1
    fl.append(f"{cur}format=yuv420p[vout]")
    tmp = out[:-4] + "_fin.mp4"
    d0 = _dur(out)
    ENC.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fl), "-map", "[vout]", "-map", "0:a", "-t", f"{d0:.3f}", *ENC.v(), "-pix_fmt", "yuv420p",
             "-r", str(fps), "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "copy", "-movflags", "+faststart", tmp])
    if os.path.exists(P(slug, "out", "_camask.png")):
        os.remove(P(slug, "out", "_camask.png"))
    if abs(_dur(tmp) - _dur(out)) > 0.06:
        print(f"[finish] duration changed ({_dur(out):.2f} -> {_dur(tmp):.2f}s) - finish skipped"); os.remove(tmp); return
    os.replace(tmp, out)
    print(f"[finish] grain {fin.get('grain', 0)}, vignette {fin.get('vig', 0)}, motion blur in {len(fin.get('mblur') or [])} zoom windows, "
          f"edge CA on {len(fin.get('ca') or [])} transitions ({time.time() - t_0:.0f}s)")


def qc(slug):
    if headcast(slug):
        return headcast(slug).qc(slug)
    from studio import shorts
    return shorts.qc(slug)


def density(slug):
    """the density guard alone (no build): measure + WARNINGs (+ what --strict would remove)"""
    cfg = cfg_of(slug)
    if headcast(slug):
        from studio import headcast as HC
        Bd = HC.B(slug, hf=False)
        bs = resolve_beats(Bd.K, cfg, Bd.total)
        for b in bs:
            b["full"] = HC.is_full(b)
        return density_guard(slug, cfg, bs, Bd.total)
    use_style(cfg)
    fx = {k.lower(): v for k, v in (cfg.get("fix") or {}).items()}
    words = [dict(w, w=fx.get(w["w"].lower(), w["w"])) for w in jl(P(slug, "words.json"))["words"]]
    total = round(min(_dur(P(slug, "face.mp4")) - 0.04, words[-1]["e"] + float(cfg.get("end_pad", 0.55))) * FPS) / FPS
    K = C1.Kit(None, cfg.get("theme", "neon"), words, emph=cfg.get("emph"))
    return density_guard(slug, cfg, resolve_beats(K, cfg, total), total)


def make(slug, workers=None):
    build(slug); render(slug, workers); sheet(slug); return qc(slug)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m studio.facecam", description="Facecam editor (Clipper 1)", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog=__doc__)
    sp = ap.add_subparsers(dest="cmd")
    a = sp.add_parser("new"); a.add_argument("slug"); a.add_argument("video"); a.add_argument("--theme", default="neon"); a.add_argument("--script")
    a.add_argument("--style", help="clipper1 (default) ... clipper16 (9:16 only), a Head Cast preset (python -m studio.headcast_styles) or the member's trained style id")
    a.add_argument("--aspect", choices=["16:9", "9:16"], help="Head Cast output (default 16:9 long-form; 9:16 = short)")
    a = sp.add_parser("auto"); a.add_argument("slug"); a.add_argument("--keep-manual", action="store_true")
    a = sp.add_parser("ref"); a.add_argument("slug"); a.add_argument("ref", help="a reference video file or a YouTube link")
    a = sp.add_parser("source"); a.add_argument("slug"); a.add_argument("a", nargs="?", type=float, default=0.0); a.add_argument("b", nargs="?", type=float)
    for c in ("ingest", "cut", "transcript", "build", "sheet", "qc", "matte", "nouns"):
        a = sp.add_parser(c); a.add_argument("slug")
    for c in ("render", "make"):
        a = sp.add_parser(c); a.add_argument("slug"); a.add_argument("--workers", type=int, help="render workers (default env RONA_WORKERS or 4)")
    for c in ("build", "make", "density"):
        a = sp._name_parser_map.get(c) or sp.add_parser(c)
        if c == "density":
            a.add_argument("slug")
        a.add_argument("--strict", action="store_true", help="density guard: trim the lowest-value graphics (keeps numbers + the hook)")
    a = sp.add_parser("broll"); a.add_argument("slug"); a.add_argument("--insert", action="store_true", help="write broll beats into facecam.json")
    a.add_argument("--from", dest="order", help="source order, e.g. nasa,wiki,openverse (videos: nasa,youtube)")
    o = ap.parse_args(argv)
    global STRICT
    STRICT = bool(getattr(o, "strict", False))
    if STRICT:
        os.environ["RONA_DENSITY_STRICT"] = "1"
    if o.cmd == "new":
        new(o.slug, o.video, o.theme, o.script, o.style, o.aspect)
    elif o.cmd == "auto":
        from studio import headcast
        headcast.auto(o.slug)
    elif o.cmd == "density":
        density(o.slug)
    elif o.cmd == "ref":
        from studio import headcast
        headcast.ref(o.slug, o.ref)
    elif o.cmd == "source":
        source_transcript(o.slug, o.a, o.b)
    elif o.cmd in ("render", "make"):
        globals()[o.cmd](o.slug, o.workers)
    elif o.cmd == "broll":
        broll_cmd(o.slug, o.insert, o.order.split(",") if o.order else None)
    elif o.cmd == "matte":
        meta = jl(P(o.slug, "hf_short", "short.json")) or sys.exit("build first")
        print(matte(o.slug, [tuple(s) for s in meta["segments"]]))
    elif o.cmd:
        globals()[o.cmd](o.slug)
    else:
        ap.print_help()


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main()
