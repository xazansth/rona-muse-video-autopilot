# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""MY VOICES - voice cloning inside the voice tool: a member uploads (or records) THEIR OWN voice once, confirms the consent,
and the voice is saved on this PC. From then on it is in the voice pickers (Style catalog script tab, Script Reaper) as
"clone:<id>" and speaks any script again and again - no new upload, no re-encoding. Shorts Studio offers it too: the shorts
engines speak through shorts_voice() (below), which reads clone:<id> / voicebox:<id> / edge-tts names the same way.

  python -m studio.voices setup [--multilingual] [--cpu]   ONCE per PC: .venv_voice + Chatterbox (MIT) + model + speed test
  python -m studio.voices add <file> --name "Ivan" (--own | --permission-from "Speaker Name") [--language en] [--source recording]
  python -m studio.voices add <YouTube link> --name "Ivan" (--own | --permission-from "Speaker Name") [--from m:ss] [--dry-run]
                                               ONE of the member's OWN videos: 60 s of its audio only (see CONSENT + YOUTUBE)
  python -m studio.voices list
  python -m studio.voices say <id|name> "text" [-o out.wav|.mp3] [--file script.txt] [--speed 1.0] [--language fr]
  python -m studio.voices voiceover <slug>      a page request (projects/<slug>/script.txt + options.voice) -> voice.mp3 + words.json
  python -m studio.voices shortvoice <clone:id | voicebox:id | edge name> "text" | --file script.txt -o voice.mp3 [--speed 1.0]
                       [--rate +6%] [--language en] [--max-pause 0.35]   the SHORTS voice-over (shorts_voice: studio.shorts voice,
                                               studio.threed): mp3 + <out>.words.json, pauses tightened, measured words/s
  python -m studio.voices delete <id>
  python -m studio.voices doctor               engine / Voicebox / Fish Audio / voices / disk / engine lock, and how fast this PC speaks
FISH AUDIO (optional, ONLINE, studio/voice_fish.py): FISH_API_KEY in .env -> "fish:<model id>" = a voice of the member's OWN
Fish account (never Fish's public library) or one of My voices uploaded by an explicit opt-in (python -m studio.voice_fish
upload <id> --agree, page: "Also use Fish Audio"). synth / speak / shorts_voice route it to Fish: the parts are made in
parallel, then the same join, forced-aligned word times, loudness and "AI voice" tag as below.

CONSENT (hard rule): only the member's OWN voice or a voice they have WRITTEN permission to use. `add` refuses without one
of the two consent choices ("This is my own voice" / "I have written permission from <speaker> to clone their voice") and
stores the exact sentence, which one, the speaker, who confirmed it (ALWAYS the licensed member: name + licence id) and when
(UTC) in user_voices/<id>/meta.json. LINKS are accepted ONLY for a YouTube video of the member's OWN voice (or of a person who
gave them written permission) - the same consent sentence, checked BEFORE any YouTube call, and the link, video id, title,
channel, channel id, @handle, upload date and the downloaded window are recorded in meta.json "source" (+ "source_link" in the
consent record). Other sites (TikTok, Instagram, X, Facebook, websites), channel / @handle / playlist links and other
people's videos (creators, celebrities, podcast guests, competitors - also any video the tool has recorded as a Video Reaper
/ competitor / Script Reaper reference, a rushes film or a downloaded clip) are never cloned. LOCAL files (also page uploads,
which lose their folder): never one from the folders where the tool keeps other people's media (projects/*/pool|src|ref|
clips|cutaways|broll|out, podcast episodes, user_styles/, library/, research/, user_voices/.incoming/ = this tool's own
YouTube downloads: add those by their link), never a byte-for-byte copy of a file in those folders, never a file whose
metadata says it was downloaded from YouTube / TikTok / ... or that ffprobe cannot read, and never a copy or a re-encode of a
YouTube check file (every .incoming file is tagged "youtube.com/watch?v=<id>" and its sha256 + an audio fingerprint stay in
.incoming/.issued.json after the file expires). There are no celebrity / creator presets.
Claude in the console never passes --own / --permission-from on its own: the member confirms the sentence in chat first.
YOUTUBE (own video): is_youtube_link (watch / youtu.be / shorts / embed / live, www. m. music., extra params fine) -> consent
-> youtube_info (ONE call under studio.ytlock, cached in user_voices/.incoming/<id>.info.json; live / unfinished premieres and
videos under 20 s refused) -> AUDIO ONLY, ONE 60 s window (bestaudio, yt-dlp download_ranges; Rona: "30 s or 60 s is
enough"): --from m:ss -> from there, else from ~20 % of the video (past the intro / ad read); only when it has no clean 10 s
of one speaker, ONE more window from ~55 % (--from = that part only). The 2-minute cap counts what YouTube really SENT (the
stream copy starts at the seek point before the window: ~2-10 s more), so the 2nd window is shortened to fit. The video
details and window 1 come in ONE hold of the YouTube lock. -> .incoming/<id>_<a>-<b>_raw.wav (one file per window, the 3
last used kept per video, sha256-checked before reuse: a repeat makes no YouTube call) -> Demucs vocals (faceless narration
has a music bed) -> the sample pipeline below. cookies.txt only as a temp copy, socket timeout, one yt-dlp session, no
retries on a block ("YouTube is blocking this PC: wait ~1 h"); one YouTube voice job per PC (.incoming/.job.lock).
--dry-run: everything up to the chosen sample (no engine, nothing saved, consent not needed): video, windows, the sample in
VIDEO seconds, speech, music, second speaker, verdict + advice, .incoming/<id>_sample.wav to listen to (kept 1 day, deleted
when the voice is saved; windows 7 days).
Every generated file carries the metadata comment + title "AI voice: <voice name>" (Voicebox and free voices too) on top of
Chatterbox's inaudible PerTh watermark (never stripped).

ADD = clean the sample (ffmpeg mono 24 kHz + high-pass; WhisperX word times via studio.transcribe; pauses > 0.35 s shortened;
the best 10-30 s window of continuous speech) -> checks: < 6 s of speech, music / loud background (Demucs vocals vs the rest),
a second speaker (pitch clusters + the engine's speaker embeddings) -> loudnorm -> user_voices/<id>/prompt.wav + its
transcript + its median pitch -> engine caches: Chatterbox conditionals (conds_turbo.pt / conds_mtl.pt, encoded ONCE), the
test sentence (made while the model is still loaded, so "Hear it" is instant) and, when the Voicebox app runs and can
clone, a Voicebox profile with 1-3 samples (its id is stored, created once; deleted again with the voice - when Voicebox is
closed the deletion waits in user_voices/.pending_deletes.json and the profile is hidden from every picker).
SYNTH(text, voice_id, out_path, speed=1.0) -> wav / mp3: Voicebox profile when Voicebox runs and supports cloning, else the
local engine in .venv_voice, else a clear "run setup" message. English numbers are spelled out first ("120" -> "one hundred
twenty"), so the voice and the word aligner both read words. Scripts are cut into whole-sentence chunks of ~90-220
characters (a short sentence never stands alone: lonely lines were read ~30 % faster), every chunk uses the voice's own
seed (temperature 0.65: steady pitch) and is checked: words (WhisperX, WER > 0.25 - the transcript spelled the way the voice
was given the script first, so "$8.8 million" / "25%" / "1.5" are no errors - or a code heard as another one: "D-D-D" for
"D-D-G"), length, pitch (> 2.5 semitones from the sample's median) -> re-made with a new seed. WORD TIMES come from forced alignment of the SCRIPT's words (wav2vec2)
against each chunk - the transcript is only used for the checks (its times broke after numbers) - with a guard (last word
ends > 0.4 s before the audio, or 3+ words under 80 ms in a row -> re-aligned sentence by sentence). The pause at EVERY
sentence end (inside chunks too) is set to the plan: 0.22 s clause / 0.5 s sentence / 0.9 s paragraph, measured word end ->
next word start; a chunk still read > 20 % faster than its neighbours is slowed (atempo, pitch kept). Then chunks are
loudness-matched and stitched, -16 LUFS (limiter + linear loudnorm), the speed (atempo, pitch kept) and the tag. Returns
{"audio", "duration", "words" (the script's own words, as written, with times), "asr_words", "wer", "engine", ...}.

ENGINE: Chatterbox by Resemble AI (PyPI chatterbox-tts 0.1.7; code MIT, weights MIT from huggingface.co/ResembleAI, revisions
pinned) - Turbo 350M for English, Multilingual 500M for ar da de el es fi fr he hi it ja ko ms nl no pl pt ru sv sw tr zh
(`setup --multilingual`). It lives in its OWN venv (.venv_voice: torch 2.6 / numpy<2 / transformers 5.2 would break the
editor's .venv CUDA PyTorch + WhisperX) and runs as a WARM worker (`python -m studio.voice_worker serve`): the model loads
once per job and stays loaded ~2 min for the next request (re-dos, "Hear it"), then the GPU is freed. One engine per PC:
user_voices/.engine.lock (msvcrt / fcntl, freed by the OS if a process dies) - a console job and a page job never load two
models on one GPU; the second one says "waiting for the other voice job". On a GPU under 6 GB the word checks, the aligner
and the sample checks run on the CPU (the voice model alone needs ~3.3 GB while it speaks; with WhisperX next to it a 4 GB
card spilled into shared memory and crawled). Research: research/voices/ENGINES.md.
Speed (honest; RTF = seconds of computing per second of voice): an NVIDIA GPU running at full clock is expected near RTF
0.3-1 (vendor class figures, not measured here). MEASURED on Rona's RTX 3050 4 GB laptop on 2026-10-21 while it was
thermal-throttling (GPU clock stuck at 210 of 2100 MHz, 85-92 C) with all 12 CPU threads busy: RTF ~7.5-9 + ~130 s to load
the model; a 15 s script took 4.7 min, 60 s 9.2 min, 3 min 21 min; CPU only on that busy PC: RTF 15. On an idle modern
8-core CPU expect roughly 2-5 min per minute of English voice (estimate), 2x that for the multilingual model, much slower on
a busy PC; Apple Silicon (MPS) is unmeasured; Intel Macs are not supported (use Voicebox or the free voices). The setup
measures this PC and every voice-over updates the estimate (engine.json "recent_gen" + "recent_load"); `doctor` and the page
show it. Library: user_voices/ (git-ignored, per PC): <id>/meta.json, sample_original.<ext>, prompt.wav, pieces/, conds_*.pt,
preview_*.wav."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import atexit, contextlib, datetime as _dt, difflib, glob, hashlib, json, math, os, platform, queue, re, shutil, subprocess, sys, \
    tempfile, threading, time, uuid, warnings
# pyannote (imported by WhisperX) warns at import that torchcodec cannot decode files: harmless here - WhisperX hands it the
# audio already decoded (ffmpeg), so only that one warning is hidden
warnings.filterwarnings("ignore", message=r"\s*torchcodec is not installed correctly", category=UserWarning)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "user_voices")
VENV = os.path.join(ROOT, ".venv_voice")
REQ = os.path.join(ROOT, "tools", "voice_requirements.txt")
ENGINE_JSON = os.path.join(LIB, "engine.json")
PENDING = os.path.join(LIB, ".pending_deletes.json")
CHATTERBOX = "chatterbox-tts==0.1.7"
CONSENT_TEXT = "This is my voice, or I have the speaker's permission"          # the page's heading (+ old records)
CONSENT_OWN = "This is my own voice"
CONSENT_PERMISSION = "I have written permission from {speaker} to clone their voice"
SR = 24000                                   # Chatterbox's output / prompt rate
TEMP = 0.65                                  # sampling temperature: lower = steadier pitch from chunk to chunk (0.8 swung 4 semitones)
PAUSE = {"clause": 0.22, "sentence": 0.5, "paragraph": 0.9}     # word end -> next word start, everywhere (inside chunks too)
PITCH_QC_ST = 2.5                            # a chunk whose median pitch is further than this from the sample's is re-made
PITCH_SPLIT_ST = 4.0                         # two pitch groups this far apart in a sample = two different people
WARM_S = float(os.environ.get("RONA_VOICE_WARM_S", "120"))      # the warm worker frees the GPU after this many idle seconds
ENGINES = {   # official Resemble AI repos on Hugging Face, MIT weights, revisions pinned (only the files the 0.1.7 code loads)
    "turbo": {"repo": "ResembleAI/chatterbox-turbo", "revision": "749d1c1a46eb10492095d68fbcf55691ccf137cd",
              "files": ["ve.safetensors", "t3_turbo_v1.safetensors", "s3gen_meanflow.safetensors", "conds.pt", "*.json", "merges.txt"],
              "gb": 3.0, "name": "Chatterbox-Turbo (English)", "langs": ["en"]},
    "mtl": {"repo": "ResembleAI/chatterbox", "revision": "5bb1f6ee58e50c3b8d408bc82a6d3740c2db6e18",
            "files": ["ve.pt", "t3_mtl23ls_v2.safetensors", "s3gen.pt", "grapheme_mtl_merged_expanded_v1.json", "conds.pt", "Cangjie5_TC.json"],
            "gb": 3.2, "name": "Chatterbox Multilingual (22 more languages)",
            "langs": ["ar", "da", "de", "el", "en", "es", "fi", "fr", "he", "hi", "it", "ja", "ko", "ms", "nl", "no", "pl", "pt", "ru", "sv", "sw", "tr", "zh"]},
}
TORCH = {     # PyTorch build per PC: pip pins WITH the local version (==2.6.0 alone matched +cpu and +cu126: no swap happened)
    "mac": {"pk": ["torch==2.6.0", "torchaudio==2.6.0"], "idx": None, "wheel_gb": 0.1, "inst_gb": 0.4},
    "cu128": {"pk": ["torch==2.7.1+cu128", "torchaudio==2.7.1+cu128"], "idx": "https://download.pytorch.org/whl/cu128", "wheel_gb": 3.2, "inst_gb": 5.5},
    "cu126": {"pk": ["torch==2.6.0+cu126", "torchaudio==2.6.0+cu126"], "idx": "https://download.pytorch.org/whl/cu126", "wheel_gb": 2.5, "inst_gb": 4.5},
    "cpu": {"pk": ["torch==2.6.0+cpu", "torchaudio==2.6.0+cpu"], "idx": "https://download.pytorch.org/whl/cpu", "wheel_gb": 0.25, "inst_gb": 0.9},
}
LIBS_GB = {"download": 0.5, "installed": 1.0}
EDITOR_PKGS = {"soundfile": "soundfile", "librosa": "librosa", "demucs": "demucs", "edge_tts": "edge-tts"}   # module -> pip name
LANGS = {"en": "English", "fr": "French", "es": "Spanish", "de": "German", "pt": "Portuguese", "it": "Italian", "nl": "Dutch",
         "ar": "Arabic", "hi": "Hindi", "ja": "Japanese", "ko": "Korean", "zh": "Chinese", "ru": "Russian", "pl": "Polish",
         "tr": "Turkish", "sv": "Swedish", "da": "Danish", "no": "Norwegian", "fi": "Finnish", "el": "Greek", "he": "Hebrew",
         "ms": "Malay", "sw": "Swahili"}
QWEN_LANGS = {"zh", "en", "ja", "ko", "de", "fr", "ru", "pt", "es", "it"}      # Voicebox's Qwen3-TTS (Apache-2.0) languages
EDGE_RE = re.compile(r"^[a-z]{2,3}-[A-Z]{2,4}-\w+Neural$")
_LOCK = threading.RLock()


class VoiceError(Exception):
    """a problem the member can fix (shown as-is on the page / in the console)"""


# ------------------------------------------------------------------ small helpers
def _j(p, d=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def _jdefault(o):
    """numpy scalars / arrays in a record (np.bool_ crashed add(): "Object of type bool is not JSON serializable")"""
    try:
        import numpy as np
        if isinstance(o, np.generic):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
    except ImportError:
        pass
    raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")


def _w(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=_jdefault)
    for _ in range(20):
        try:
            os.replace(tmp, p); return
        except PermissionError:                       # Windows: a reader holds the file for a moment
            time.sleep(0.05)
    os.replace(tmp, p)


def _now():
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _say(cb, pct, msg):
    if cb:
        try:
            cb(pct, msg)
        except Exception:
            pass


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _memo(kind, key, fn):
    """fn() cached by the exact content it measured (user_voices/.cache/<kind>_<key>.json); None is never cached"""
    p = os.path.join(LIB, ".cache", f"{kind}_{key[:40]}.json")
    d = _j(p)
    if isinstance(d, dict) and "v" in d:
        return d["v"]
    v = fn()
    if v is not None:
        try:
            _w(p, {"v": v, "at": _now()})
        except Exception:
            pass
    return v


def _ff(args, what="ffmpeg"):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-y"] + args, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode:
        raise VoiceError(f"{what} failed: {(p.stderr or '').strip()[-300:]}")
    return p


def _dur(p):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                    capture_output=True, text=True).stdout.strip())
    except Exception:
        return 0.0


HOLE_MIN, HOLE_KEEP = 1.5, 0.5      # s: a silence this long INSIDE a long voice-over is a voice glitch, cut down to HOLE_KEEP


def close_holes(audio, words, asr=None, min_s=HOLE_MIN, keep=HOLE_KEEP, log=print):
    """the cloned voice sometimes leaves a long silence in the middle of a sentence (Chatterbox: Nordhavn 16 s; the battleship test
    of 2026-10-31 10 s inside "the ... old locks", its words.json stretching "the" across it). Every silence over min_s s that is
    not at the very start / end is cut down to `keep` s; the word (and asr) times move with it. Rewrites `audio` in place (same
    format, tags kept) -> (words, asr, [(a, b) cut, old times]); nothing to cut -> the inputs unchanged."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", audio, "-af", f"silencedetect=noise=-45dB:d={min_s}", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", p.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", p.stderr)]
    total = _dur(audio)
    cuts = [(round(s + keep / 2, 3), round(e - keep / 2, 3)) for s, e in zip(st, en)
            if s > 0.3 and e < total - 0.3 and e - s - keep > 0.2]       # leading / trailing silence is not a hole
    if not cuts:
        return words, asr, []

    def f(t):                                             # old time -> new time (a time inside a cut lands on its start)
        if t is None:
            return t
        sh = 0.0
        for a, b in cuts:
            if t >= b:
                sh += b - a
            elif t > a:
                return round(a - sh, 3)
            else:
                break
        return round(t - sh, 3)
    segs, prev = [], 0.0
    for a, b in cuts:
        segs.append((prev, a)); prev = b
    segs.append((prev, None))
    fl = "".join(f"[0:a]atrim=start={a}" + (f":end={b}" if b is not None else "") + f",asetpts=N/SR/TB[s{i}];" for i, (a, b) in enumerate(segs))
    fl += "".join(f"[s{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1[o]"
    ext = os.path.splitext(audio)[1].lower()
    enc = {".mp3": ["-c:a", "libmp3lame", "-q:a", "2"], ".m4a": ["-c:a", "aac", "-b:a", "192k"]}.get(ext, ["-c:a", "pcm_s16le"])
    tmp = audio + ".holes" + ext
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", audio, "-filter_complex", fl, "-map", "[o]",
                    "-map_metadata", "0", *enc, tmp], check=True)
    # (bug, 2026-11-12: a member's tool folder under OneDrive: a cloned-voice Script Reaper voice-over writes voice.part.mp3 here,
    # and OneDrive opens the just-closed .holes file to upload it - this rename raised PermissionError [WinError 32] in the PC's
    # language, past every VoiceError handler.) sync_retry: the same os.replace, retried ~2.5 s, then a VoiceError naming OneDrive
    sync_retry(os.replace, tmp, audio)
    for a, b in cuts:
        log(f"[voices] closed a {b - a + keep:.1f} s silence at {a - keep / 2:.1f} s (a voice glitch, not a pause) - {keep} s of it kept")
    def mv(ws):                                           # a word timed inside the hole was misaligned (the hole is silent):
        out, last = [], 0.0                               # it lands at the join, in order, 20 ms long
        for w in ws or []:
            s, e = f(w.get("s")), f(w.get("e"))
            if s is not None and e is not None:
                s = max(s, last); e = max(e, round(s + 0.02, 3)); last = e
            out.append({**w, "s": s, "e": e})
        return out if ws else ws
    return mv(words), mv(asr), cuts


def _read(p):
    import numpy as np, soundfile as sf
    y, sr = sf.read(p, dtype="float32", always_2d=True)
    return np.ascontiguousarray(y.mean(1)), sr


def _write(p, y, sr, meta=None):
    """16-bit wav; meta = {"title": ..., "comment": ...} written as the file's INFO tags (ffprobe reads them back)"""
    import soundfile as sf
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    if not meta:
        sf.write(p, y, sr, subtype="PCM_16")
        return
    with sf.SoundFile(p, "w", samplerate=sr, channels=1 if y.ndim == 1 else y.shape[1], subtype="PCM_16") as f:
        for k, v in meta.items():
            setattr(f, k, str(v))
        f.write(y)


def lang_code(x):
    s = str(x or "en").strip()
    k = s.lower().replace("_", "-").split("-")[0]
    if k in LANGS:
        return k
    for c, n in LANGS.items():
        if n.lower() == s.lower():
            return c
    raise VoiceError(f"language '{s}' is not supported for cloned voices ({', '.join(LANGS.values())})")


def engine_for(lang):
    return "turbo" if lang == "en" else "mtl"


def venv_python():
    return os.path.join(VENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(VENV, "bin", "python")


def _dir_bytes(p):
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs if not os.path.islink(os.path.join(r, f)))


_GPU = {}


def _nvidia():
    """{name, vram_gb, cap} of the first NVIDIA card, or None (asked once per process)"""
    if "v" not in _GPU:
        _GPU["v"] = _nvidia_q()
    return _GPU["v"]


def _nvidia_q():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--query-gpu=name,memory.total,compute_cap", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=15).stdout.strip().splitlines()[0]
        name, mem, cap = [x.strip() for x in out.split(",")]
        return {"name": name, "vram_gb": round(float(mem) / 1024, 1), "cap": float(cap)}
    except Exception:
        return None


def _env():
    e = dict(os.environ, PYTHONPATH=ROOT, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    e.pop("PYTHONHOME", None)
    return e


def _nowin():
    return {"creationflags": 0x08000000} if os.name == "nt" else {}          # no console window for helper processes


def _k32():
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    return k


def _pid_alive(pid):
    """is this process still running? (Windows: OpenProcess + exit code - os.kill(pid, 0) would KILL it there)"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        k = _k32()
        h = k.OpenProcess(0x1000, False, pid)                      # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ctypes.get_last_error() == 5                   # access denied: it exists (another user's process)
        try:
            code = wintypes.DWORD()
            return bool(k.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def _proc_cmd(pid):
    """the executable (Windows) / command line (Mac, Linux) of a process, '' when unknown - tells a reused PID from ours"""
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            k = _k32()
            h = k.OpenProcess(0x1000, False, int(pid))
            if not h:
                return ""
            try:
                buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
                return buf.value if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""
            finally:
                k.CloseHandle(h)
        if os.path.exists(f"/proc/{int(pid)}/cmdline"):
            return open(f"/proc/{int(pid)}/cmdline", "rb").read().replace(b"\0", b" ").decode("utf-8", "replace")
        return subprocess.run(["ps", "-p", str(int(pid)), "-o", "command="], capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception:
        return ""


# ------------------------------------------------------------------ download / disk sizes (ONE figure everywhere)
def flavour(cpu=False):
    """(PyTorch build, NVIDIA card or None) for this PC"""
    if sys.platform == "darwin":
        return "mac", None
    gpu = None if cpu else _nvidia()
    if gpu and gpu["cap"] >= 12.0:                         # RTX 50 (Blackwell): torch 2.6 has no sm_120 kernels
        return "cu128", gpu
    return ("cu126", gpu) if gpu else ("cpu", None)


def sizes(multilingual=False, cpu=False):
    """what the setup downloads on THIS PC (GB) and what it needs on each disk"""
    fl, gpu = flavour(cpu)
    t = TORCH[fl]
    models = ["turbo"] + (["mtl"] if multilingual else [])
    m_gb = sum(ENGINES[m]["gb"] for m in models)
    return {"flavour": fl, "gpu": gpu, "models": models, "torch_gb": t["wheel_gb"], "libs_gb": LIBS_GB["download"],
            "models_gb": m_gb, "download_gb": round(t["wheel_gb"] + LIBS_GB["download"] + m_gb, 1),
            "venv_gb": t["inst_gb"] + LIBS_GB["installed"], "temp_gb": t["wheel_gb"] * 2.2 + 0.5}


def download_gb(multilingual=False):
    try:
        return sizes(multilingual)["download_gb"]
    except Exception:
        return 6.0


def _setup_msg():
    return (f"Voice cloning is not set up on this PC yet. Run once: python -m studio.voices setup (downloads the free Chatterbox "
            f"voice engine, about {download_gb()} GB on this PC) - or press 'Set up voice cloning' on the page")


def _hf_cache():
    try:
        from huggingface_hub import constants
        return constants.HF_HUB_CACHE
    except Exception:
        home = os.environ.get("HF_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "huggingface")
        return os.environ.get("HF_HUB_CACHE") or os.path.join(home, "hub")


def _existing(p):
    p = os.path.abspath(p)
    while not os.path.exists(p) and os.path.dirname(p) != p:
        p = os.path.dirname(p)
    return p


def disk_needs(sz):
    """free space per disk: the engine folder (repo drive), the model (Hugging Face cache drive) and pip's temporary files
    (temp drive) - they can be three different drives"""
    need = {}
    for path, gb, what in ((VENV, sz["venv_gb"], "engine folder"), (_hf_cache(), sz["models_gb"] * 1.05, "voice model"),
                           (tempfile.gettempdir(), sz["temp_gb"], "temporary download files")):
        ex = _existing(path)
        dev = os.path.splitdrive(ex)[0].upper() if os.name == "nt" else os.stat(ex).st_dev
        e = need.setdefault(dev, {"need_gb": 0.5, "path": ex, "for": []})
        e["need_gb"] += gb; e["for"].append(what)
    for e in need.values():
        e["free_gb"] = shutil.disk_usage(e["path"]).free / 2 ** 30
    return list(need.values())


# ------------------------------------------------------------------ one engine per PC: the lock + the warm worker
class _EngineLock:
    """PC-wide: one voice engine (one model on the GPU) at a time. user_voices/.engine.lock is locked with msvcrt / fcntl -
    the OS frees it when the process ends, so it can never stay stuck. A waiting process writes .engine.want: an IDLE warm
    worker in another process then lets go at once (a running job finishes first)."""
    PATH = os.path.join(LIB, ".engine.lock")
    WANT = os.path.join(LIB, ".engine.want")
    OWNER = os.path.join(LIB, ".engine.owner.json")

    def __init__(self):
        self.fh, self.since, self._t = None, 0.0, threading.Lock()

    def _try(self):
        os.makedirs(LIB, exist_ok=True)
        fh = open(self.PATH, "a+b")
        try:
            if os.name == "nt":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        self.fh, self.since = fh, time.time()
        return True

    def held(self):
        return self.fh is not None

    def acquire(self, what, wait=None):
        with self._t:
            if self.fh:
                return
            said, asked = 0.0, 0.0
            while not self._try():
                now = time.time()
                if now - asked > 4:                       # keep asking an idle holder to let go
                    asked = now
                    try:
                        _w(self.WANT, {"pid": os.getpid(), "t": now, "what": what})
                    except Exception:
                        pass
                if now - said > (20 if said else 0):      # say it once, then every 20 s
                    said = now
                    o = _j(self.OWNER, {}) or {}
                    _say(wait, None, f"Waiting for the other voice job on this PC to finish ({o.get('what') or 'another voice job'}) "
                                     "- one voice engine at a time, so the graphics card never runs out of memory")
                time.sleep(0.5)
            self.note(what)

    def note(self, what):
        try:
            _w(self.OWNER, {"pid": os.getpid(), "what": what, "since": _now()})
        except Exception:
            pass

    def release(self):
        with self._t:
            if not self.fh:
                return
            try:
                if os.name == "nt":
                    import msvcrt
                    self.fh.seek(0)
                    msvcrt.locking(self.fh.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
            self.fh.close()
            self.fh = None

    def wanted(self):
        d = _j(self.WANT, {}) or {}
        return d.get("pid") != os.getpid() and float(d.get("t") or 0) > self.since

    def status(self):
        """who holds it (for doctor), or None"""
        if self.fh:
            return {"pid": os.getpid(), "what": (_j(self.OWNER, {}) or {}).get("what"), "this_process": True}
        if self._try():
            self.release()
            return None
        return dict(_j(self.OWNER, {}) or {}, this_process=False)


_ENGINE = _EngineLock()


class _Warm:
    """the warm worker (studio.voice_worker serve in .venv_voice): the model loads once, then serves every request of this
    process (chunks, QC re-dos, the test sentence, "Hear it") until it is idle for WARM_S seconds or another process asks
    for the engine. Requests run one at a time; short ones (previews) go before the next chunk of a long voice-over."""

    def __init__(self):
        self.p, self.q, self.tail = None, None, []
        self.rlock = threading.Lock()
        self.busy, self.last, self.short_waiting = None, 0.0, 0
        self.reaper, self.hold = None, 0

    @contextlib.contextmanager
    def holding(self):
        """a whole job (all parts + their checks + re-dos): the worker is never handed to another process in between
        (that cost a model reload mid voice-over); test sentences of this process still go between two parts"""
        with _LOCK:
            self.hold += 1
        try:
            yield
        finally:
            with _LOCK:
                self.hold -= 1
            self.last = time.time()

    def alive(self):
        return self.p is not None and self.p.poll() is None

    def _start(self, what, wait):
        py = venv_python()
        if not os.path.exists(py):
            raise VoiceError(_setup_msg())
        t0 = time.time()
        _ENGINE.acquire(what, wait)
        waited = time.time() - t0
        try:
            self.p = subprocess.Popen([py, "-m", "studio.voice_worker", "serve"], cwd=ROOT, env=_env(), stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                      errors="replace", bufsize=1, **_nowin())
        except Exception:
            _ENGINE.release()
            raise
        self.q, self.tail = queue.Queue(), []
        threading.Thread(target=self._read, args=(self.p, self.q), daemon=True).start()
        if self.reaper is None:
            self.reaper = threading.Thread(target=self._reap, daemon=True)
            self.reaper.start()
        return waited

    @staticmethod
    def _read(p, q):
        try:
            for line in p.stdout:
                q.put(line.rstrip("\n"))
        except Exception:
            pass
        q.put(None)

    def request(self, cmd, job, on=None, log=None, what="a voice job", wait=None, short=False):
        """one job -> the list of "@@" results (raises VoiceError when the engine fails)"""
        if short:
            self.short_waiting += 1
        else:
            t_yield = time.time()
            while self.short_waiting and time.time() - t_yield < 180:   # a test sentence waiting: it goes first
                time.sleep(0.2)
        said, t_req = 0.0, time.time()
        try:
            while not self.rlock.acquire(timeout=1.0):
                if time.time() - said > (20 if said else 0):
                    said = time.time()
                    _say(wait, None, f"Waiting for {self.busy or 'the voice job in progress'} to finish")
        finally:
            if short:
                self.short_waiting -= 1
        try:
            self.busy = what
            waited = time.time() - t_req                  # behind another request of this process
            if not self.alive():
                self._close()
                waited += self._start(what, wait)         # + behind another process (the PC-wide engine lock)
            _ENGINE.note(what)
            rid = uuid.uuid4().hex[:10]
            try:
                self.p.stdin.write(json.dumps({"rid": rid, "cmd": cmd, "job": job}) + "\n")
                self.p.stdin.flush()
            except OSError as e:
                self._close()
                raise VoiceError(f"the voice engine stopped ({e}) - try again")
            res = [{"event": "waited", "s": round(waited, 1)}]     # the speed estimate leaves waiting out
            while True:
                try:
                    line = self.q.get(timeout=5)
                except queue.Empty:
                    if not self.alive() and self.q.empty():
                        line = None
                    else:
                        continue
                if line is None:
                    code = self.p.poll() if self.p else None
                    self._close()
                    raise VoiceError(f"the voice engine stopped (exit {code}): " + " | ".join(self.tail[-4:])[-600:])
                if line.startswith("@@ "):
                    try:
                        d = json.loads(line[3:])
                    except ValueError:
                        continue
                    if d.get("rid") == rid and d.get("end"):
                        if d.get("error"):
                            self._close()
                            raise VoiceError(f"the voice engine failed ({d['error']}): " + " | ".join(self.tail[-4:])[-600:])
                        return res
                    res.append(d)
                    if on:
                        on(d)
                elif line.strip() and "it/s]" not in line and "s/it]" not in line:   # keep tqdm bars out of error messages
                    self.tail = (self.tail + [line])[-30:]
                    if log:
                        log(line)
        finally:
            self.busy, self.last = None, time.time()
            self.rlock.release()

    def _reap(self):
        while True:
            time.sleep(1.0)
            try:
                if self.p is None or self.busy is not None or (self.hold and self.alive()):
                    continue
                if not self.alive() or time.time() - self.last > WARM_S or _ENGINE.wanted():
                    if self.rlock.acquire(blocking=False):
                        try:
                            if self.busy is None:
                                self._close()
                        finally:
                            self.rlock.release()
            except Exception:
                pass

    def _close(self):
        p, self.p = self.p, None
        if p is not None:
            try:
                if p.poll() is None:
                    p.stdin.write('{"cmd": "quit"}\n')
                    p.stdin.flush()
            except Exception:
                pass
            try:
                p.wait(timeout=10)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
        _ENGINE.release()

    def stop(self):
        """free the GPU now (after a voice-over the editor's next steps may need it)"""
        if self.p is None:
            return
        with self.rlock:
            self._close()


_WARM = _Warm()
atexit.register(lambda: _WARM._close() if _WARM.p is not None else None)


def release_engine():
    """the voice-over is done: stop the warm worker so the graphics card is free for the editor's next steps"""
    try:
        _WARM.stop()
    except Exception:
        pass


# ------------------------------------------------------------------ the engine (separate venv, subprocess)
def engine_state():
    """what this PC can do: {ready, device, rtf, models: {turbo: bool, mtl: bool}, ...}"""
    e = _j(ENGINE_JSON, {}) or {}
    ok = bool(e.get("ready")) and os.path.exists(venv_python())
    return {"ready": ok, "installed": os.path.exists(venv_python()), "device": e.get("device"), "gpu": e.get("gpu"),
            "rtf": (e.get("probe") or {}).get("rtf"), "models": {m: ok and m in (e.get("models") or {}) for m in ENGINES},
            "setup_s": e.get("setup_s"), "torch": e.get("torch"), "when": e.get("when"), "setup_running": setup_running()}


def worker(cmd, arg=None, on=None, log=None, timeout=None):
    """ONE-SHOT studio.voice_worker inside .venv_voice (probe / download: no model on the GPU); returns the "@@" results"""
    py = venv_python()
    if not os.path.exists(py):
        raise VoiceError(_setup_msg())
    args = [py, "-m", "studio.voice_worker", cmd] + ([arg] if arg else [])
    p = subprocess.Popen(args, cwd=ROOT, env=_env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace", bufsize=1, **_nowin())
    res, tail, t0 = [], [], time.time()
    for line in p.stdout:
        line = line.rstrip("\n")
        if line.startswith("@@ "):
            try:
                d = json.loads(line[3:])
            except ValueError:
                continue
            res.append(d)
            if on:
                on(d)
        elif line.strip() and "it/s]" not in line and "s/it]" not in line:     # keep tqdm progress bars out of error messages
            tail = (tail + [line])[-30:]
            if log:
                log(line)
        if timeout and time.time() - t0 > timeout:
            p.kill()
            raise VoiceError(f"the voice engine took longer than {timeout} s")
    p.wait()
    err = next((d["error"] for d in res if "error" in d), None)
    if p.returncode or err:
        raise VoiceError(f"the voice engine failed ({err or 'exit ' + str(p.returncode)}): " + " | ".join(tail[-4:])[-600:])
    return res


SETUP_PID = os.path.join(LIB, "setup.pid.json")


def setup_running():
    """a setup started from the page (or the console) is still running: its PID is alive, it is a Python process and it
    started less than 8 hours ago (setup deletes its pid file when it ends; a reused PID never counts as a setup)"""
    d = _j(SETUP_PID, {}) or {}
    if not d.get("pid") or not _pid_alive(d["pid"]):
        return False
    try:
        started = _dt.datetime.strptime(d.get("started") or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)
        if (_dt.datetime.now(_dt.timezone.utc) - started).total_seconds() > 8 * 3600:
            return False
    except ValueError:
        pass
    cmd = _proc_cmd(d["pid"]).lower()
    return not cmd or "python" in cmd or "studio.voices" in cmd


def start_setup(multilingual=False):
    """the page's "Set up voice cloning" button: the same explicit setup, in the background, logged to user_voices/setup.log"""
    if setup_running():
        return False
    os.makedirs(LIB, exist_ok=True)
    token = uuid.uuid4().hex
    lf = open(os.path.join(LIB, "setup.log"), "w", encoding="utf-8")
    kw = {"creationflags": 0x08000000} if os.name == "nt" else {"start_new_session": True}     # no console window
    p = subprocess.Popen([sys.executable, "-m", "studio.voices", "setup"] + (["--multilingual"] if multilingual else []), cwd=ROOT,
                         env=dict(_env(), RONA_VOICE_SETUP_TOKEN=token), stdout=lf, stderr=subprocess.STDOUT, **kw)
    _w(SETUP_PID, {"pid": p.pid, "token": token, "started": _now(), "multilingual": multilingual})
    return True


def editor_missing():
    """helper packages the voice tool needs in the EDITOR's Python (sample checks, free voices) that are not installed"""
    import importlib.util
    return [pip for mod, pip in EDITOR_PKGS.items() if importlib.util.find_spec(mod) is None]


def _need_editor(*mods):
    import importlib.util
    miss = [EDITOR_PKGS.get(m, m) for m in mods if importlib.util.find_spec(m) is None]
    if miss:
        raise VoiceError(f"The editor's Python is missing {', '.join(miss)}. Run once: python -m studio.voices setup (it adds them "
                         f"without touching PyTorch) - or: \"{sys.executable}\" -m pip install {' '.join(miss)}")


def _editor_install(log):
    """add soundfile / librosa / demucs / edge-tts to the editor's .venv when missing - with EVERY installed package pinned
    (constraints), so nothing the editor already has (its CUDA PyTorch, numpy, WhisperX) can change"""
    miss = editor_missing()
    if not miss:
        log("[voices] 0/5 editor helpers (soundfile, librosa, demucs, edge-tts) already installed")
        return
    import importlib.metadata as md
    pins = sorted({f"{d.metadata['Name']}=={d.version}" for d in md.distributions() if d.metadata and d.metadata.get("Name")})
    os.makedirs(LIB, exist_ok=True)                    # (called on its own - Demucs alone - on a PC with no user_voices/ yet: bug mwp1diep)
    cons = os.path.join(LIB, ".editor_constraints.txt")
    with open(cons, "w", encoding="utf-8") as f:
        f.write("\n".join(pins) + "\n")
    log(f"[voices] 0/5 adding {', '.join(miss)} to the editor's Python (every package it already has stays exactly as it is)")
    p = subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "-q", "-c", cons] + miss, cwd=ROOT, env=_env())
    left = editor_missing()
    if p.returncode or left:
        raise VoiceError(f"could not add {', '.join(left or miss)} to the editor's Python (exit {p.returncode}) - run: "
                         f"\"{sys.executable}\" -m pip install {' '.join(left or miss)}")


def setup(multilingual=False, cpu=False, log=print):
    """create .venv_voice, install Chatterbox (MIT) + the right PyTorch, download the model(s), time a test line"""
    if sys.platform == "darwin" and platform.machine().lower() not in ("arm64", "aarch64"):
        raise VoiceError("Intel Macs cannot run the cloning engine (PyTorch has no new builds for them). Use the Voicebox app "
                         "(https://github.com/jamiepine/voicebox) or the free neural voices instead.")
    token = os.environ.get("RONA_VOICE_SETUP_TOKEN") or uuid.uuid4().hex
    cur = _j(SETUP_PID, {}) or {}
    if cur.get("token") != token and setup_running():
        raise VoiceError(f"voice cloning setup is already running on this PC (started {cur.get('started')}) - wait for it")
    os.makedirs(LIB, exist_ok=True)
    _w(SETUP_PID, {"pid": os.getpid(), "token": token, "started": cur.get("started") if cur.get("token") == token else _now(),
                   "multilingual": multilingual})
    try:
        return _setup(multilingual, cpu, log)
    finally:
        if (_j(SETUP_PID, {}) or {}).get("token") == token:          # never leave a pid file behind (a reused PID looked "running")
            try:
                os.remove(SETUP_PID)
            except OSError:
                pass
        release_engine()


def _setup(multilingual, cpu, log):
    t0 = time.time()
    base = getattr(sys, "_base_executable", None) or sys.executable
    ver = subprocess.run([base, "-c", "import sys;print('%d.%d' % sys.version_info[:2])"], capture_output=True, text=True).stdout.strip()
    if ver not in ("3.10", "3.11", "3.12"):         # numpy<2 (the engine's pin) has no Python 3.13 wheels
        raise VoiceError(f"the voice engine needs Python 3.10-3.12 (found {ver} at {base}); setup.ps1 / setup.sh install 3.12")
    sz = sizes(multilingual, cpu)
    fl, gpu, T = sz["flavour"], sz["gpu"], TORCH[sz["flavour"]]
    log(f"[voices] setup: Chatterbox (Resemble AI, MIT code + MIT weights) into {VENV}")
    log(f"[voices] PyTorch build: {fl}" + (f" for {gpu['name']} ({gpu['vram_gb']} GB)" if gpu else "") +
        f"; models: {', '.join(ENGINES[m]['name'] for m in sz['models'])}")
    log(f"[voices] DOWNLOAD about {sz['download_gb']:.1f} GB once (PyTorch {sz['torch_gb']:.1f} GB + libraries {sz['libs_gb']:.1f} GB + "
        f"model {sz['models_gb']:.1f} GB): ~{sz['download_gb'] * 1024 / 6 / 60:.0f} min at 50 Mbit/s, "
        f"~{sz['download_gb'] * 1024 / 1.2 / 60:.0f} min at 10 Mbit/s.")
    for d in disk_needs(sz):
        where = os.path.splitdrive(d["path"])[0] or d["path"]
        log(f"[voices] disk {where}: needs ~{d['need_gb']:.1f} GB for the {' + '.join(d['for'])}, free {d['free_gb']:.0f} GB")
        if d["free_gb"] < d["need_gb"]:
            raise VoiceError(f"not enough free disk space on {where} ({' + '.join(d['for'])}): about {d['need_gb']:.0f} GB "
                             f"needed, {d['free_gb']:.0f} GB free")
    if not gpu and sys.platform != "darwin":
        log("[voices] no NVIDIA card: the voice runs on the CPU - expect roughly 2-5 minutes of computing per minute of English "
            "voice on an idle modern 8-core PC (about 2x that for other languages), much slower on older or busy PCs. "
            "Measured at the end of setup.")

    def run(args, what):
        log(f"[voices] {what}")
        p = subprocess.run(args, cwd=ROOT, env=_env())
        if p.returncode:
            raise VoiceError(f"setup step failed: {what} (exit {p.returncode}) - run setup again; it continues where it stopped")

    os.makedirs(LIB, exist_ok=True)
    _editor_install(log)
    if not os.path.exists(venv_python()):
        run([base, "-m", "venv", VENV], f"1/5 creating {os.path.basename(VENV)} (Python {ver}, separate from the editor's .venv)")
    py = venv_python()
    run([py, "-m", "pip", "install", "--disable-pip-version-check", "-q", "--upgrade", "pip"], "1/5 updating pip")
    tv = lambda: subprocess.run([py, "-c", "import torch,torchaudio;print(torch.__version__, torchaudio.__version__)"],
                                capture_output=True, text=True, env=_env()).stdout.split()
    have, want = tv(), T["pk"][0].split("==")[1]
    if not have or have[0] != want:                     # exact build incl. +cpu / +cu126 / +cu128 (a CPU build is swapped too)
        run([py, "-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir", *T["pk"]] + (["--index-url", T["idx"]] if T["idx"] else []),
            f"2/5 PyTorch {want} ({fl}) - the biggest download" + (f" (replacing {have[0]})" if have else ""))
        have = tv()
    else:
        log(f"[voices] 2/5 PyTorch {have[0]} already installed")
    if len(have) < 2:
        raise VoiceError("PyTorch did not install in .venv_voice - run setup again")
    if have[0] != want:
        log(f"[voices] WARNING: PyTorch is {have[0]}, wanted {want} - run setup again")
    cons = os.path.join(VENV, "constraints.txt")
    open(cons, "w").write(f"torch=={have[0]}\ntorchaudio=={have[1]}\n")           # the libraries never swap the torch build
    run([py, "-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir", "-r", REQ, "-c", cons], "3/5 engine libraries (tools/voice_requirements.txt)")
    run([py, "-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir", "--no-deps", CHATTERBOX], f"3/5 {CHATTERBOX} (MIT)")
    probe = worker("probe")[-1]["probe"]
    if probe.get("chatterbox_error"):
        raise VoiceError(f"the engine does not import: {probe['chatterbox_error']}")
    if fl.startswith("cu") and not probe.get("cuda"):
        log("[voices] WARNING: PyTorch does not see the NVIDIA card (old driver? update it from nvidia.com) - the voice will run on the CPU")
    log(f"[voices] engine OK: chatterbox {probe.get('chatterbox')}, torch {probe['torch']}, device {probe['device']}")
    eng = _j(ENGINE_JSON, {}) or {}
    eng.update(engine="chatterbox", package=CHATTERBOX, venv=os.path.basename(VENV), flavour=fl, torch=probe["torch"],
               device=probe["device"], gpu=probe.get("gpu"), vram_gb=probe.get("vram_gb"), ready=False)
    eng.setdefault("models", {})
    for m in sz["models"]:
        spec, tdl = dict(ENGINES[m]), time.time()
        sp = os.path.join(LIB, f".spec_{m}.json"); _w(sp, spec)
        log(f"[voices] 4/5 downloading {spec['name']} from huggingface.co/{spec['repo']} (~{spec['gb']} GB, once)")
        d = worker("download", sp)[-1]
        eng["models"][m] = {"repo": spec["repo"], "revision": spec["revision"], "bytes": d["bytes"], "path": d["path"],
                            "download_s": round(time.time() - tdl, 1)}
        _w(ENGINE_JSON, eng)
    log("[voices] 5/5 timing a test line with the engine's built-in voice")
    eng["probe"] = probe_speed(log=log)
    eng.update(setup_s=round(time.time() - t0, 1), venv_bytes=_dir_bytes(VENV), ready=True, when=_now())
    _w(ENGINE_JSON, eng)
    mb = sum(v.get("bytes", 0) for v in eng["models"].values())
    log(f"[voices] READY in {eng['setup_s'] / 60:.1f} min - engine folder {eng['venv_bytes'] / 2 ** 30:.1f} GB + model "
        f"{mb / 2 ** 30:.1f} GB; speed on this PC: {eng['probe']['rtf']:.2f} s of computing per s of voice "
        f"({eng['probe']['device']}) + {eng['probe'].get('load_s') or 0:.0f} s to load the model = about "
        f"{minutes_for(1000):.0f} min for a 1,000-word English script")
    return eng


def probe_speed(engine="turbo", log=print):
    text = ("This is a short test of the voice engine on this computer. It measures how long one line takes, "
            "so the page can tell you how many minutes a full script needs.")
    out = tempfile.mkdtemp(prefix="vprobe_", dir=LIB)
    job = {"engine": engine, "spec": ENGINES[engine], "conds": "builtin", "out_dir": out, "language": "en", "temperature": TEMP,
           "chunks": [{"i": 0, "text": "Warming up the engine.", "seed": 1}, {"i": 1, "text": text, "seed": 2}]}
    try:
        res = _WARM.request("synth", job, what="the setup speed test")
    finally:
        shutil.rmtree(out, ignore_errors=True)
    last = [d for d in res if "chunk" in d][-1]
    rtf = last["took"] / max(0.1, last["audio_s"])
    d = {"engine": engine, "device": last["device"], "rtf": round(rtf, 3), "audio_s": last["audio_s"], "took_s": last["took"],
         "load_s": next((x["load_s"] for x in res if x.get("event") == "loaded"), None)}
    log(f"[voices] test line: {last['audio_s']:.1f} s of voice in {last['took']:.1f} s on {last['device']} (RTF {rtf:.2f}), "
        f"model load {d['load_s'] or 0:.0f} s")
    return d


def _record_speed(gen_rtf=None, load_s=None, eng=None):
    """every finished voice-over updates this PC's speed estimate: generation (+ checks) per second of voice, and model load.
    (2026-11-27, video-time item 3) the Multilingual model's runs (eng "mtl": every non-English script) go to their own list,
    recent_gen_ml - in one list with Turbo's, a French member's estimate counted the model's 2.2x slowdown twice"""
    try:
        with _LOCK:
            e = _j(ENGINE_JSON, {}) or {}
            if gen_rtf:
                key = "recent_gen_ml" if eng == "mtl" else "recent_gen"
                e[key] = ((e.get(key) or []) + [round(gen_rtf, 3)])[-10:]
            if load_s:
                e["recent_load"] = ((e.get("recent_load") or []) + [round(load_s, 1)])[-10:]
            _w(ENGINE_JSON, e)
    except Exception:
        pass


def _median(xs):
    xs = sorted(x for x in xs if x is not None)
    return xs[len(xs) // 2] if xs else None


def _recent_median(xs, half=4.0):
    """the weighted median of a run list (oldest first): each run weighs half as much as the run `half` places newer - an old
    slow run (another engine, a busy PC) no longer holds the estimate up, and one or two slow NEWEST runs (a voice-over made
    while a render ran) do not take it over (2026-11-27, video-time item 3: the main PC's [13.012, 2.277, 7.086, 2.182] read
    7.086 - 2 h 56 quoted for 47.5 min; now 2.277). With 2 runs the newer one decides."""
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    w = [0.5 ** ((len(xs) - 1 - i) / half) for i in range(len(xs))]
    acc, mid = 0.0, sum(w) / 2
    for x, wi in sorted(zip(xs, w)):
        acc += wi
        if acc >= mid:
            return x
    return max(xs)


def minutes_for(words, lang="en"):
    """honest estimate of the computing time for a script on THIS PC (minutes): measured generation speed (incl. the word
    checks and re-done parts) x the voice length + the MEASURED model load time (the old fixed 0.4 min was ~2 min short).
    (2026-11-27, video-time item 3) the newest voice-overs weigh most (_recent_median); a non-English script is timed with the
    Multilingual model's own runs (recent_gen_ml), or the English speed x 2.2 while there are none; "English" = "en"."""
    e = _j(ENGINE_JSON, {}) or {}
    p = e.get("probe") or {}
    try:
        code = lang_code(lang)
    except VoiceError:                                         # (a language the cloned voices do not speak: Multilingual)
        code = str(lang or "en").lower()
    rtf = _recent_median(e.get("recent_gen") or []) or p.get("rtf") or 3.0
    if engine_for(code) != "turbo":                            # the multilingual model is about half Turbo's speed
        rtf = _recent_median(e.get("recent_gen_ml") or []) or rtf * 2.2
    load_s = _recent_median(e.get("recent_load") or []) or p.get("load_s") or 60.0
    secs = words / 2.7                                         # ~2.7 spoken words per second (measured with the pauses)
    return round((secs * rtf + load_s) / 60, 1)


# ------------------------------------------------------------------ Voicebox (optional external app, THIS PC only)
_VB_DEFAULT = "http://127.0.0.1:17493"


def _vb_url():
    """VOICEBOX_URL is honoured only when it points at this computer: voice samples, transcripts and the consent record
    (the member's name) must never be uploaded to another machine"""
    u = (os.environ.get("VOICEBOX_URL") or "").strip().rstrip("/")
    if not u:
        return _VB_DEFAULT
    from urllib.parse import urlparse
    try:
        h = (urlparse(u).hostname or "").lower()
    except ValueError:
        h = ""
    if h in ("127.0.0.1", "localhost", "::1"):
        return u
    print(f"[voices] WARNING: VOICEBOX_URL={u} is not this computer - ignored (voice samples never leave this PC); "
          f"using {_VB_DEFAULT}", file=sys.stderr, flush=True)
    return _VB_DEFAULT


VB = _vb_url()


def _rq():
    import requests
    try:
        import truststore; truststore.inject_into_ssl()
    except Exception:
        pass
    return requests


_VB_CACHE = {"t": 0.0, "v": None}
_VB_FLUSH = threading.Lock()


def vb_status(fresh=False):
    """None when the Voicebox app is not running, else {"clone": bool, "generate": bool, "openai": bool} (cached 20 s:
    a closed localhost port takes ~2 s to refuse on Windows). When it runs, profiles of deleted voices are deleted now."""
    if not fresh and time.time() - _VB_CACHE["t"] < 20:
        return _VB_CACHE["v"]
    import socket
    from urllib.parse import urlparse
    u = urlparse(VB)
    try:                                              # a running Voicebox answers on loopback in milliseconds
        socket.create_connection((u.hostname or "127.0.0.1", u.port or 80), timeout=0.5).close()
    except OSError:
        _VB_CACHE.update(t=time.time(), v=None)
        return None
    R = _rq()
    try:
        r = R.get(VB + "/openapi.json", timeout=3)
        paths = set((r.json() or {}).get("paths", {}))
        has = lambda pre: any(p.startswith(pre) for p in paths)
        v = {"clone": "/profiles" in paths and any(p.startswith("/profiles/") and p.endswith("/samples") for p in paths),
             "generate": "/generate" in paths and has("/audio/"), "openai": "/v1/audio/speech" in paths}
    except Exception:
        v = None
    _VB_CACHE.update(t=time.time(), v=v)
    if v is not None and os.path.exists(PENDING):
        _vb_flush_pending()
    return v


def _pending():
    return (_j(PENDING, {}) or {}).get("profiles") or []


def _pending_add(pid, name):
    with _LOCK:
        p = [x for x in _pending() if x.get("id") != pid] + [{"id": pid, "name": name, "since": _now()}]
        _w(PENDING, {"profiles": p})


def _vb_flush_pending():
    """delete the Voicebox profiles of voices the member deleted while Voicebox was closed"""
    if not _VB_FLUSH.acquire(blocking=False):
        return
    try:
        keep = []
        for x in _pending():
            try:
                r = _rq().delete(f"{VB}/profiles/{x['id']}", timeout=20)
                if r.status_code < 300 or r.status_code == 404:
                    continue
            except Exception:
                pass
            keep.append(x)
        with _LOCK:
            if keep:
                _w(PENDING, {"profiles": keep})
            else:
                try:
                    os.remove(PENDING)
                except OSError:
                    pass
    finally:
        _VB_FLUSH.release()


def vb_hidden_ids():
    """Voicebox profile ids that pickers must NOT list under "Voicebox": the profiles of My voices (listed once, under My
    voices, so their output is always tagged) and the ones still waiting to be deleted"""
    ids = {str(x.get("id")) for x in _pending()}
    for v in list_voices():
        pid = ((v.get("engines") or {}).get("voicebox") or {}).get("profile_id")
        if pid:
            ids.add(str(pid))
    return ids


def voice_for_profile(pid):
    """the saved voice whose Voicebox profile this is, or None"""
    for v in list_voices():
        if str(((v.get("engines") or {}).get("voicebox") or {}).get("profile_id") or "") == str(pid):
            return v
    return None


def _vb_profile_ok(pid):
    try:
        return _rq().get(f"{VB}/profiles/{pid}", timeout=5).status_code == 200
    except Exception:
        return False


def _consent_line(c):
    c = c or {}
    who = (c.get("by") or {}).get("name") or "the member"
    return f"'{c.get('text') or CONSENT_TEXT}' - confirmed by {who} on {c.get('at')}"


def vb_ensure_profile(v, log=print):
    """the Voicebox profile of this voice (created ONCE, its id stored in meta.json)"""
    R = _rq()
    vb = (v.get("engines") or {}).get("voicebox") or {}
    if vb.get("profile_id") and _vb_profile_ok(vb["profile_id"]):
        return vb["profile_id"]
    lang = v["language"]
    eng = "qwen" if lang in QWEN_LANGS else "chatterbox"
    desc = f"Cloned with consent ({_consent_line(v.get('consent'))}). AI voice."[:500]
    name, body = v["name"][:90], None
    for k in range(1, 6):
        r = R.post(f"{VB}/profiles", json={"name": name if k == 1 else f"{name} {k}", "language": lang, "voice_type": "cloned",
                                          "default_engine": eng, "description": desc}, timeout=20)
        if r.status_code == 400 and "exist" in r.text.lower():
            continue
        r.raise_for_status(); body = r.json(); break
    if not body:
        raise VoiceError("Voicebox refused to create the voice profile (name taken)")
    pid = body["id"]
    vdir = os.path.join(LIB, v["id"])
    for pc in v.get("pieces") or [{"file": "prompt.wav", "text": v["reference_text"]}]:
        with open(os.path.join(vdir, pc["file"]), "rb") as f:
            r = R.post(f"{VB}/profiles/{pid}/samples", files={"file": (os.path.basename(pc["file"]), f, "audio/wav")},
                       data={"reference_text": pc["text"][:1000]}, timeout=120)
        if r.status_code >= 400:
            raise VoiceError(f"Voicebox refused a sample: {r.text[:200]}")
    v.setdefault("engines", {})["voicebox"] = {"profile_id": pid, "engine": eng, "created": _now()}
    _w(os.path.join(vdir, "meta.json"), v)
    log(f"[voices] Voicebox profile {pid} created for {v['name']} ({eng})")
    return pid


def vb_generate(pid, text, lang, out_wav, engine=None, progress=None):
    """speak text with a Voicebox profile -> out_wav (POST /generate -> poll /history -> GET /audio; works on v0.5.0 and main)"""
    R = _rq()
    gpu = _nvidia()
    engine = engine or ("qwen" if lang in QWEN_LANGS else "chatterbox")
    body = {"profile_id": pid, "text": text[:50000], "language": lang, "engine": engine}
    if engine == "qwen":
        body["model_size"] = "1.7B" if gpu and gpu["vram_gb"] >= 8 else "0.6B"
    r = R.post(f"{VB}/generate", json=body, timeout=60)
    if r.status_code >= 400:
        raise VoiceError(f"Voicebox /generate: {r.status_code} {r.text[:200]}")
    gid, t0 = r.json()["id"], time.time()
    while True:
        h = R.get(f"{VB}/history/{gid}", timeout=20)
        st = (h.json() if h.ok else {}).get("status") if h.status_code != 404 else None
        if st == "completed" or (st is None and R.get(f"{VB}/audio/{gid}", timeout=20).ok):
            break
        if st == "failed":
            raise VoiceError(f"Voicebox generation failed: {(h.json() or {}).get('error', '')[:200]}")
        _say(progress, min(80, 5 + int((time.time() - t0) / 3)), f"Voicebox is speaking ({st or 'working'})")
        if time.time() - t0 > 4 * 3600:
            raise VoiceError("Voicebox took more than 4 hours")
        time.sleep(2)
    a = R.get(f"{VB}/audio/{gid}", timeout=120)
    a.raise_for_status()
    open(out_wav, "wb").write(a.content)
    return f"Voicebox {engine}"


def finish_audio(src, dst, label):
    """any generated voice-over (Voicebox's own profiles, free voices) -> -16 LUFS + the "AI voice: ..." metadata tag"""
    ext = os.path.splitext(dst)[1].lower()
    enc = {".mp3": ["-c:a", "libmp3lame", "-q:a", "2"], ".m4a": ["-c:a", "aac", "-b:a", "192k"]}.get(ext, ["-c:a", "pcm_s16le"])
    tmp = dst + ".tag" + ext if os.path.abspath(src) == os.path.abspath(dst) else dst
    _loudnorm(src, tmp, i_lufs=-16.0, tp=-2.0 if ext in (".mp3", ".m4a") else -1.5, extra=["-ar", "48000", "-ac", "1"] + enc, meta={"comment": label, "title": label})
    if tmp != dst:
        os.replace(tmp, dst)
    return dst


SYNC_TRIES, SYNC_WAIT = 6, 0.5               # sync_retry: 6 tries, 0.5 s apart (~2.5 s)


def sync_retry(op, *paths, fatal=True):
    """op(*paths) - os.replace / os.remove of a voice file written a moment ago - retried while Windows says another program has
    it open (bug, 2026-11-12: a member's Script Reaper voice-over in a tool folder under OneDrive: PermissionError [WinError 32] on
    voice.part.mp3 - OneDrive opens every new file to upload it as soon as it is closed, and the rename / delete right after hit
    that lock; it lets go within a second or two). Still held after ~2.5 s: a VoiceError that names OneDrive and the fix
    (fatal=False: the same words printed and the file left where it is - a temp file never fails a finished voice-over).
    Only Windows' sharing / access locks are waited on (WinError 32; 5 = OneDrive holding the DESTINATION, the old voice.mp3 still
    uploading on a re-voice): any other error - a POSIX EACCES (no OneDrive lock there), another WinError, a missing file - and
    every first-try success is exactly os.replace / os.remove as before."""
    for k in range(SYNC_TRIES):
        try:
            return op(*paths)
        except PermissionError as e:
            w = getattr(e, "winerror", None)
            if w not in (32, 5):                     # not a Windows lock: raised at once, as before (never a 2.5 s wait + OneDrive)
                raise
            if k < SYNC_TRIES - 1:
                time.sleep(SYNC_WAIT)
                continue
            # the error's number, never its text: Windows words it in the PC's language (Arabic on a cp1252 log would not print).
            # Every file named (src -> dst): a rename's held file can be either one
            names = " -> ".join(os.path.basename(p) for p in paths)
            held = ("stayed locked by another program" if w == 32
                    else "could not be replaced - held by another program (or read-only)")   # 5: OneDrive / a player / read-only
            msg = (f"{names} {held} for a few seconds (WinError {w}) -"
                   " usually OneDrive syncing the tool folder. Fix: pause OneDrive (its cloud icon > Pause syncing) while the tool"
                   " works, or keep the tool in a folder outside OneDrive (e.g. C:\\Rona)")
            if fatal:
                raise VoiceError(msg) from e
            print(f"[voice] {msg}", flush=True)


# ------------------------------------------------------------------ the voice library
_ACTIVE = {}                                 # voice id -> number of jobs speaking with it in this process


def _vdir(vid):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", str(vid or "")):
        raise VoiceError(f"unknown voice '{vid}'")
    return os.path.join(LIB, vid)


def _purge_deleting():
    for d in glob.glob(os.path.join(LIB, ".deleting-*")):
        shutil.rmtree(d, ignore_errors=True)


def list_voices():
    out = []
    if os.path.isdir(LIB):
        for d in os.listdir(LIB):
            if d.startswith("."):
                if d.startswith(".deleting-"):
                    shutil.rmtree(os.path.join(LIB, d), ignore_errors=True)       # leftovers of a delete: gone now
                continue
            m = _j(os.path.join(LIB, d, "meta.json"))
            if m and m.get("id") == d:
                out.append(m)
    return sorted(out, key=lambda m: m.get("created", ""), reverse=True)


def get(ref):
    """a voice by id, "clone:<id>" or (case-insensitive) name"""
    ref = str(ref or "").strip()
    ref = ref[6:] if ref.startswith("clone:") else ref
    m = _j(os.path.join(LIB, ref, "meta.json")) if re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", ref) else None
    if m:
        return m
    for v in list_voices():
        if v["name"].lower() == ref.lower():
            return v
    raise VoiceError(f"no saved voice called '{ref}' on this PC (python -m studio.voices list)")


def public(v):
    """what the page shows (no file paths, no hashes)"""
    e = v.get("engines") or {}
    c = v.get("consent") or {}
    return {"id": v["id"], "value": "clone:" + v["id"], "name": v["name"], "language": v["language"],
            "language_name": LANGS.get(v["language"], v["language"]), "created": v.get("created"),
            "consent_at": c.get("at"), "consent_by": (c.get("by") or {}).get("name"), "consent_text": c.get("text") or CONSENT_TEXT,
            "consent_kind": c.get("kind") or "legacy", "speaker": c.get("speaker"),
            "seconds": (v.get("prompt") or {}).get("seconds"), "source": c.get("source"),
            "voicebox": bool(e.get("voicebox")), "local": any(k.startswith("chatterbox") for k in e), "uses": v.get("uses", 0),
            "fish": ("fish:" + str(e["fish"]["model_id"])) if (e.get("fish") or {}).get("model_id") else None,
            "fish_at": (c.get("fish") or {}).get("at") if (e.get("fish") or {}).get("model_id") else None}


@contextlib.contextmanager
def _busy(vid):
    """marks a voice as speaking (this process + a .busy file other processes see): delete() refuses meanwhile"""
    f = os.path.join(LIB, vid, f".busy-{os.getpid()}-{threading.get_ident()}.json")
    with _LOCK:
        _ACTIVE[vid] = _ACTIVE.get(vid, 0) + 1
    try:
        _w(f, {"pid": os.getpid(), "since": _now()})
    except Exception:
        pass
    try:
        yield
    finally:
        with _LOCK:
            _ACTIVE[vid] = max(0, _ACTIVE.get(vid, 1) - 1)
        try:
            os.remove(f)
        except OSError:
            pass


def _speaking(vid):
    if _ACTIVE.get(vid):
        return True
    for f in glob.glob(os.path.join(LIB, vid, ".busy-*.json")):
        d = _j(f, {}) or {}
        if d.get("pid") and d.get("pid") != os.getpid() and _pid_alive(d["pid"]):
            return True
        try:
            os.remove(f)                                  # a crashed job's marker
        except OSError:
            pass
    return False


def delete(vid):
    """delete a saved voice: refused while it speaks; the folder is moved away first (fails while a file is open, so nothing
    is half-deleted), then removed and CHECKED; its Voicebox profile goes too - now, or (Voicebox closed) the next time
    Voicebox runs (hidden from every picker until then). -> {"id", "voicebox_pending": bool}"""
    v = get(vid)
    d = _vdir(v["id"])
    if _speaking(v["id"]):
        raise VoiceError(f"'{v['name']}' is speaking right now (a voice-over or a test sentence). Wait until it is done, then delete it again.")
    gone = os.path.join(LIB, f".deleting-{v['id']}-{uuid.uuid4().hex[:6]}")
    for k in range(12):
        try:
            os.replace(d, gone)
            break
        except OSError:
            time.sleep(0.25)
    else:
        raise VoiceError(f"Some files of '{v['name']}' are still open (a player on the page, or a voice-over that is running). "
                         "Close the player / wait for the voice-over, then delete it again.")
    for k in range(12):
        shutil.rmtree(gone, ignore_errors=True)
        if not os.path.exists(gone):
            break
        time.sleep(0.25)
    pid = ((v.get("engines") or {}).get("voicebox") or {}).get("profile_id")
    pending = False
    if pid:
        ok = False
        if vb_status(fresh=True):
            try:
                r = _rq().delete(f"{VB}/profiles/{pid}", timeout=20)
                ok = r.status_code < 300 or r.status_code == 404
            except Exception:
                ok = False
        if not ok:
            _pending_add(pid, v["name"])
            pending = True
    fmid = ((v.get("engines") or {}).get("fish") or {}).get("model_id")
    fish_pending = False
    if fmid:                                              # its Fish Audio copy goes too (now, or the next time Fish answers)
        from studio import voice_fish as FISH
        if FISH.enabled():
            fish_pending = not FISH.delete_model(fmid, v["name"])
        else:
            FISH._pending_add(fmid, v["name"]); fish_pending = True
    if os.path.exists(gone):
        raise VoiceError(f"'{v['name']}' is removed from the list, but a few of its files are still open; they are deleted "
                         "automatically the next time the voice list loads.")
    return {"id": v["id"], "voicebox_pending": pending, "fish_pending": fish_pending}


def _member():
    try:
        import rona_license
        p = rona_license.check()
        return {"name": p.get("name") or "", "licence_id": p.get("id") or ""}
    except Exception:
        return {"name": os.environ.get("USERNAME") or os.environ.get("USER") or "", "licence_id": ""}


def _slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:24].strip("-") or "voice"


# ------------------------------------------------------------------ sample analysis
def _phrases(words, max_len=12.0):
    """words -> phrases: [start, end, [words]] split at pauses > 0.3 s (or before 12 s), cut points in the middle of gaps"""
    ph = []
    for w in words:
        if ph and w["s"] - ph[-1][1] <= 0.3 and w["e"] - ph[-1][0] <= max_len:
            ph[-1][1] = max(ph[-1][1], w["e"]); ph[-1][2].append(w)
        else:
            ph.append([w["s"], w["e"], [w]])
    return ph


def _window(ph, max_s=30.0, gap_cap=0.35):
    """the best run of phrases: most speech once pauses are shortened to <= 0.35 s, at most 30 s (prefers 12-25 s of talk)"""
    best = None
    for i in range(len(ph)):
        L, sp = 0.0, 0.0
        for j in range(i, len(ph)):
            add = (ph[j][1] - ph[j][0]) + (min(gap_cap, ph[j][0] - ph[j - 1][1]) if j > i else 0) + 0.25
            if L + add > max_s:
                break
            L += add; sp += ph[j][1] - ph[j][0]
            n_words = sum(len(p[2]) for p in ph[i:j + 1])
            score = min(sp, 25.0) + 0.02 * n_words
            if not best or score > best[0] + 1e-6:
                best = (score, i, j, L, sp)
    return best


def _cut(y, sr, ph, i, j, gap_cap=0.35):
    """the audio of phrases i..j with every pause shortened to <= gap_cap (original room tone kept, 8 ms crossfades)"""
    import numpy as np
    segs = []
    for k in range(i, j + 1):
        s, e = ph[k][0], ph[k][1]
        gl = (s - ph[k - 1][1]) if k > 0 else 1.0
        gr = (ph[k + 1][0] - e) if k + 1 < len(ph) else 1.0
        a = s - min(0.12, gl / 2) if k == i else s - (gl / 2 if gl <= gap_cap else gap_cap / 2)
        b = e + min(0.18, gr / 2) if k == j else e + (gr / 2 if gr <= gap_cap else gap_cap / 2)
        segs.append((y[max(0, int(round(a * sr))):min(len(y), int(round(b * sr)))], k > i and gl > gap_cap))
    fade = int(0.008 * sr)
    out = segs[0][0].copy()
    for sgm, jump in segs[1:]:
        if jump and len(out) > fade and len(sgm) > fade:      # a shortened pause: crossfade the two room tones
            r = np.linspace(0, 1, fade, dtype=np.float32)
            out[-fade:] = out[-fade:] * (1 - r) + sgm[:fade] * r
            out = np.concatenate([out, sgm[fade:]])
        else:
            out = np.concatenate([out, sgm])
    return out


def _music_db(y, sr):
    """accompaniment vs voice in dB (Demucs htdemucs, already used by studio.soundreap): > -16 = music / loud background"""
    from studio.torchguard import before_torch; before_torch("the music check")
    import numpy as np, torch
    try:
        import truststore; truststore.inject_into_ssl()
    except Exception:
        pass
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    import librosa
    m = get_model("htdemucs"); m.eval()
    x = librosa.resample(y, orig_sr=sr, target_sr=m.samplerate)
    t = torch.tensor(np.stack([x, x]))[None]
    ref = t.mean(1)
    mu, sd = ref.mean(), ref.std() + 1e-8
    from studio.transcribe import _cuda_ok
    dev = "cuda" if not _qc_cpu() and _cuda_ok() else "cpu"      # small GPU: keep it free for the voice engine (asked first:
    #                                                                  the kernel test would open a CUDA context on it)
    with torch.no_grad():
        o = apply_model(m, (t - mu) / sd, device=dev, split=True, overlap=0.1, progress=False)[0] * sd + mu
    vi = m.sources.index("vocals")
    voc = o[vi].pow(2).mean().item()
    rest = sum(o[k] for k in range(len(m.sources)) if k != vi).pow(2).mean().item()
    del m
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return round(10 * np.log10((rest + 1e-12) / (voc + 1e-12)), 1)


def _f0s(y, sr):
    """voiced pitch values (Hz) of a stretch of speech: YIN on the louder frames only"""
    import numpy as np, librosa
    if len(y) < 4096:
        return np.zeros(0, dtype=np.float32)
    f0 = librosa.yin(y, fmin=60, fmax=400, sr=sr, frame_length=2048)
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0][:len(f0)]
    f0 = f0[:len(rms)][rms > rms.max() * 0.25]
    return f0[(f0 > 62) & (f0 < 395)]


def _f0_median(y, sr):
    import numpy as np
    f = _f0s(y, sr)
    return round(float(np.median(f)), 1) if len(f) >= 8 else None


def _pitch_split(y, sr, ph):
    """two clearly different voices (e.g. a man and a woman)? phrase pitch medians split into 2 groups >= PITCH_SPLIT_ST
    semitones apart with a clear gap (>= 2.5 semitones) between them"""
    import numpy as np
    meds = []
    for s, e, _ in ph:
        if e - s < 0.8:
            continue
        f0 = _f0s(y[int(s * sr):int(e * sr)], sr)
        if len(f0) >= 8:
            meds.append((float(12 * np.log2(np.median(f0) / 55.0)), e - s))
    if len(meds) < 4:
        return {"split": False, "semitones": 0.0}
    meds.sort()
    tot = sum(d for _, d in meds)
    best = (0.0, None)
    acc = 0.0
    for k in range(len(meds) - 1):
        acc += meds[k][1]
        if 0.15 * tot <= acc <= 0.85 * tot:
            lo = float(np.average([m for m, _ in meds[:k + 1]], weights=[d for _, d in meds[:k + 1]]))
            hi = float(np.average([m for m, _ in meds[k + 1:]], weights=[d for _, d in meds[k + 1:]]))
            gap = meds[k + 1][0] - meds[k][0]
            if gap >= 2.5 and hi - lo > best[0]:
                best = (hi - lo, k)
    return {"split": bool(best[0] >= PITCH_SPLIT_ST), "semitones": round(float(best[0]), 1)}


def _speaker_check(emb, ref_idx):
    """embeddings of ~3 s windows (engine's voice encoder) -> second speaker? (cosine to the prompt + a 2-group split)"""
    import numpy as np
    E = np.array(emb, dtype=np.float32)
    E /= np.linalg.norm(E, axis=1, keepdims=True) + 1e-9
    ref = E[ref_idx].mean(0); ref /= np.linalg.norm(ref) + 1e-9
    sims = E @ ref
    # 2-means seeded with the two most different windows
    S = E @ E.T
    a, b = np.unravel_index(np.argmin(S), S.shape)
    ca, cb = E[a].copy(), E[b].copy()
    for _ in range(10):
        lab = (E @ cb > E @ ca).astype(int)
        if lab.min() == lab.max():
            break
        ca = E[lab == 0].mean(0); cb = E[lab == 1].mean(0)
        ca /= np.linalg.norm(ca) + 1e-9; cb /= np.linalg.norm(cb) + 1e-9
    small = min((lab == 0).sum(), (lab == 1).sum()) if lab.min() != lab.max() else 0
    return {"min_sim": round(float(sims.min()), 3), "median_sim": round(float(np.median(sims)), 3),
            "low": int((sims < 0.72).sum()), "n": int(len(sims)), "centroids": round(float(ca @ cb), 3), "small_group": int(small)}


_FOREIGN_DIR = re.compile(r"^(projects/[^/]+/(pool|src|ref|refs|clips|cutaways|broll|rushes|out|cat)(/|$)|projects/[^/]+/podcast\.[^/]+$|"
                          r"user_styles(/|$)|library(/|$)|research(/|$))", re.I)
_WEB_TAG = re.compile(r"(?<![\w-])(?:www\.|m\.)?(youtube\.com|youtu\.be|tiktok\.com|instagram\.com|twitter\.com|x\.com|facebook\.com|"
                      r"fb\.watch|vimeo\.com|twitch\.tv|soundcloud\.com|dailymotion\.com|reddit\.com)\b", re.I)


INCOMING = os.path.join(LIB, ".incoming")    # downloads of the voice tool (never accepted back as a local file: _foreign_media)
ISSUED = os.path.join(INCOMING, ".issued.json")   # sha256 (+ fingerprint) of EVERY file written from a YouTube video, kept forever
FP_DIR = os.path.join(INCOMING, ".fp")
FP_MATCH = 0.6                # best correlation of a 4 s chunk. Measured 2026-10-21: mp3 / opus / aac copies, -10 dB, +13 ms, a 12 s
                              # cut, the raw mix 0.90-1.00; 6 other voice-overs, the same voice saying other words 0.21-0.29.
                              # Not caught: a copy sped up / pitched (3 % faster: 0.30-0.41) - the consent sentence still holds.


def _yt_meta(yid, what):
    """the tags every file made from a YouTube video carries: _WEB_TAG refuses it as a 'recording' even after a rename"""
    return {"title": f"youtube.com/watch?v={yid} ({what})",
            "comment": f"downloaded from youtube.com/watch?v={yid} by My voices ({what}) - not a recording: add the video by its link"}


def _fprint(y, sr):
    """an audio fingerprint that survives re-encoding (mp3 / aac / opus), loudness and EQ changes: the frame-to-frame change of 16
    log-mel bands (100-4000 Hz) every 20 ms, everything 60 dB under the loudest frame flattened (silence = no change)"""
    import numpy as np, librosa
    y = np.asarray(y, dtype=np.float32)
    if sr != 16000:
        y = librosa.resample(y, orig_sr=sr, target_sr=16000)
    if len(y) < 16000:
        return np.zeros((16, 0), dtype=np.float32)
    M = librosa.feature.melspectrogram(y=y, sr=16000, n_fft=1024, hop_length=320, n_mels=16, fmin=100, fmax=4000)
    L = np.log10(M + 1e-10)
    L = np.maximum(L, L.max() - 6.0)
    return np.diff(L, axis=1).astype(np.float32)


def _fp_score(U, S, win=200):
    """the best normalised correlation of any 4 s chunk of S (with speech in it) found anywhere in U (0..1)"""
    import numpy as np
    N, M = U.shape[1], S.shape[1]
    if N < win or M < win:
        return 0.0
    nfft = 1 << int(math.ceil(math.log2(N + win)))
    FU = np.fft.rfft(U.astype(np.float64), nfft, axis=1)
    c = np.concatenate([[0.0], np.cumsum((U.astype(np.float64) ** 2).sum(0))])
    local = c[win:] - c[:-win]                             # energy of U over win frames at every lag
    best = 0.0
    for k in range(0, M - win + 1, win):
        C = S[:, k:k + win].astype(np.float64)
        cn2 = float((C ** 2).sum())
        if cn2 < 4.0:                                      # (almost) silent chunk: says nothing
            continue
        x = np.fft.irfft((FU * np.conj(np.fft.rfft(C, nfft, axis=1))).sum(0), nfft)[:N - win + 1]
        ok = local > 0.05 * cn2                            # a near-silent stretch of U would divide by ~0
        if ok.any():
            best = max(best, float((x[ok] / np.sqrt(cn2 * local[ok])).max()))
    return best


def _issued():
    d = _j(ISSUED, {}) or {}
    d.setdefault("files", {}); d.setdefault("seen", {})
    return d


def _issue(path, yid, what, fp=False):
    """record a file this tool wrote from a YouTube video: its sha256 (an exact copy is refused as a 'recording', also after the
    file expired) + for the voice itself (separated vocals, the check's sample) an audio fingerprint (re-encodes too)"""
    sha = _sha(path)
    e = {"id": yid, "what": what, "file": os.path.basename(path), "bytes": os.path.getsize(path), "at": _now()}
    if fp:
        try:
            import numpy as np
            y, sr = _read(path)
            os.makedirs(FP_DIR, exist_ok=True)
            np.save(os.path.join(FP_DIR, sha[:24] + ".npy"), _fprint(y, sr).astype(np.float16))
            e["fp"] = sha[:24]
        except Exception as ex:                            # the sha256 still holds
            e["fp_error"] = str(ex)[:120]
    with _LOCK:
        d = _issued()
        d["files"][sha] = dict(d["files"].get(sha) or {}, **e)
        st = os.stat(path)
        d["seen"][os.path.basename(path)] = [st.st_size, round(st.st_mtime, 3), sha]
        _w(ISSUED, d)
    return sha


def _issued_sweep():
    """register every wav in .incoming the registry does not know yet (files of older builds, a crash between write and
    register) - by name + size + time, so a sweep hashes only what is new"""
    try:
        names = [n for n in os.listdir(INCOMING) if n.lower().endswith(".wav")]
    except OSError:
        return
    d = _issued()
    for n in names:
        p = os.path.join(INCOMING, n)
        try:
            st = os.stat(p)
        except OSError:
            continue
        s = d["seen"].get(n)
        if s and s[0] == st.st_size and abs(s[1] - st.st_mtime) < 0.01 and s[2] in d["files"]:
            continue
        m = re.match(r"([A-Za-z0-9_-]{11})_", n)
        _issue(p, m.group(1) if m else "?", "a YouTube check file", fp=bool(re.search(r"_(vocals|sample)(_\d)?\.wav$", n)))


def _issued_hit(p):
    """the registry entry when p is byte-for-byte a file this tool wrote from a YouTube video, else None"""
    _issued_sweep()
    return _issued()["files"].get(_sha(p))


def _issued_audio_hit(wav):
    """the registry entry whose voice is IN this audio (a re-encoded / cut / louder copy of a check sample or of separated
    vocals), else None. wav = the clean mono file of the sample being added (first 5 min)"""
    import numpy as np
    files = [e for e in _issued()["files"].values() if e.get("fp")]
    if not files:
        return None
    y, sr = _read(wav)
    U = _fprint(y, sr)
    for e in sorted(files, key=lambda e: e.get("at") or "", reverse=True)[:300]:
        try:
            S = np.load(os.path.join(FP_DIR, e["fp"] + ".npy")).astype(np.float32)
        except Exception:
            continue
        if _fp_score(U, S) >= FP_MATCH:
            return e
    return None


def _foreign_roots():
    """the folders where the tool keeps OTHER people's media (the same list as _FOREIGN_DIR) + its own YouTube downloads"""
    out = []
    pj = os.path.join(ROOT, "projects")
    try:
        for p in os.scandir(pj):
            if not p.is_dir():
                continue
            for e in os.scandir(p.path):
                if e.is_dir() and re.fullmatch(r"pool|src|ref|refs|clips|cutaways|broll|rushes|out|cat", e.name, re.I):
                    out.append(e.path)
                elif e.is_file() and e.name.lower().startswith("podcast."):
                    out.append(e.path)
    except OSError:
        pass
    return out + [os.path.join(ROOT, d) for d in ("user_styles", "library", "research")] + [INCOMING]


def _same_bytes_foreign(p):
    """a page upload is saved under .uploads/ with a new name, so the folder rule cannot see where it came from: a file in one
    of those folders with the SAME size and sha256 -> its path (relative), else None. Only same-size files are hashed."""
    size = os.path.getsize(p)
    me = os.path.normcase(os.path.realpath(p))
    want = None

    def walk(d):
        try:
            it = list(os.scandir(d))
        except OSError:
            return
        for e in it:
            try:
                if e.is_dir(follow_symlinks=False):
                    yield from walk(e.path)
                elif e.is_file() and e.stat().st_size == size:
                    yield e.path
            except OSError:
                continue
    for r in _foreign_roots():
        cands = [r] if os.path.isfile(r) and os.path.getsize(r) == size else ([] if os.path.isfile(r) else walk(r))
        for f in cands:
            if os.path.normcase(os.path.realpath(f)) == me:
                continue
            want = want or _sha(p)
            try:
                if _sha(f) == want:
                    return os.path.relpath(f, ROOT).replace("\\", "/")
            except OSError:
                continue
    return None


def _foreign_media(p):
    """why this file is not the member's own recording, or None: it lies where the tool keeps OTHER people's media (downloads,
    competitor references, podcast episodes with guests, b-roll, styles, libraries), it is a byte-for-byte copy of such a file
    or of one of this tool's YouTube downloads, its metadata names a video site / says AI voice, or ffprobe cannot read it
    (fail closed: a file whose details cannot be checked is never treated as clean). Re-encoded copies of a YouTube check
    file are caught later, on the decoded audio (_issued_audio_hit)."""
    try:
        rel = os.path.relpath(os.path.realpath(p), os.path.realpath(ROOT)).replace("\\", "/")
    except ValueError:
        rel = ".."                                        # another drive: not inside the tool
    if not rel.startswith("..") and re.match(r"user_voices/\.incoming(/|$)", rel, re.I):
        return ("it is one of this tool's YouTube downloads (user_voices/.incoming/) - add the video by its LINK instead, so the "
                "link and the channel are recorded with your consent")
    if not rel.startswith("..") and _FOREIGN_DIR.search(rel):
        return (f"it comes from {rel.rsplit('/', 1)[0]}/, where the tool keeps downloaded videos, competitor references, "
                "podcast episodes or other people's media")
    hit = _issued_hit(p)
    if hit:
        return (f"it is a copy of this tool's own download of a YouTube video (youtube.com/watch?v={hit.get('id')}, "
                f"{hit.get('what')}) - add the video by its LINK instead, so the link and the channel are recorded with your consent")
    same = _same_bytes_foreign(p)
    if same:
        return (f"it is the same file as {same}, where the tool keeps downloaded videos, competitor references, podcast "
                "episodes or other people's media")
    try:
        pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags:stream_tags", "-of", "json", p],
                            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        if pr.returncode:
            raise ValueError((pr.stderr or "").strip()[-160:] or f"exit code {pr.returncode}")
        d = json.loads(pr.stdout or "")
        if not isinstance(d, dict):
            raise ValueError("no details")
    except Exception as e:
        why = re.sub(r"\s+", " ", str(e).replace(str(p), "the file").replace(os.path.abspath(p), "the file")).strip()[:160]
        return (f"its details cannot be read, so it cannot be checked ({why or type(e).__name__}) - upload a normal "
                "audio file of your own recording (wav, mp3, m4a) or record yourself on the page")
    tags = dict((d.get("format") or {}).get("tags") or {})
    for s in d.get("streams") or []:
        tags.update(s.get("tags") or {})
    for k, val in tags.items():
        m = _WEB_TAG.search(str(val))
        if m:
            return f"its metadata ({k}) says it was downloaded from {m.group(1)}"
        if k.lower() in ("comment", "title") and str(val).strip().lower().startswith("ai voice:"):
            return "it is already an AI voice (its metadata says so) - clone a real recording of the person"
    return None


def _consent(consent, speaker):
    """('own' | 'permission', the exact sentence, the speaker) or a VoiceError"""
    k = str(consent if consent is not None else "").strip()
    speaker = re.sub(r"\s+", " ", str(speaker or "")).strip()[:80]
    kl = k.lower()
    if kl in ("own", CONSENT_OWN.lower()):
        return "own", CONSENT_OWN, None
    if kl in ("permission",) or kl.startswith("i have written permission"):
        if len(re.sub(r"[^\w]", "", speaker)) < 2:
            raise VoiceError("Write the name of the person who gave you WRITTEN permission to clone their voice.")
        return "permission", CONSENT_PERMISSION.format(speaker=speaker), speaker
    raise VoiceError(f"Confirm the consent first: \"{CONSENT_OWN}\" or \"{CONSENT_PERMISSION.format(speaker='<their name>')}\". "
                     "Only your own voice, or a voice you have written permission to use, can be cloned.")


LINK_REFUSED = ("Upload or record a file of your own voice. Links (TikTok, Instagram, X, Facebook, websites) are not accepted: "
                "cloning other people's videos is not allowed. The only link accepted is ONE of your own YouTube videos.")


def add(sample_path, name, consent, language="en", speaker=None, source="upload", progress=None, log=print, start=None,
        dry_run=False):
    """clone a voice from a sample of the member's OWN voice (consent="own") or of a person who gave them WRITTEN permission
    (consent="permission", speaker="<their name>") -> meta dict. sample_path = a local file, or the link of ONE of the member's
    own YouTube videos (consent checked FIRST, then 60 s of audio from `start` (seconds) or ~20 % of the video, see YOUTUBE in
    the module docstring). dry_run=True (YouTube links): everything up to the chosen sample, no engine, nothing saved, consent
    not needed -> the check's dict (video, windows, sample in video seconds, speech_s, music_db, second_speaker, verdict,
    problem, advice) + user_voices/.incoming/<id>_sample.wav"""
    if dry_run:                                            # no voice engine: nothing to hold
        return _add(sample_path, name, consent, language, speaker, source, progress, log, start, True)
    with _WARM.holding():                                  # learning the voice + its test sentence: one model load
        return _add(sample_path, name, consent, language, speaker, source, progress, log, start, False)


def _add(sample_path, name, consent, language, speaker, source, progress, log, start=None, dry_run=False):
    if dry_run and (consent is None or str(consent).strip() == ""):
        kind, ctext = None, None                           # a check saves nothing: the consent is asked before saving
    else:
        kind, ctext, speaker = _consent(consent, speaker)  # FIRST, before any link is even read (exactly as for files)
    sp = str(sample_path or "").strip()
    yid = is_youtube_link(sp)                              # channel / @handle / playlist links: VoiceError
    if yid:
        return _add_youtube(yid, name, kind, ctext, speaker, language, progress, log, start, dry_run)
    if re.match(r"^([a-z][a-z0-9+.-]*://|www\.)", sp, re.I) or re.search(r"(youtube\.com|youtu\.be|tiktok\.com|instagram\.com)/", sp, re.I) \
            or (not os.path.exists(sp) and (_WEB_TAG.search(sp) or re.match(r"^[\w-]+(\.[\w-]+)*\.[a-z]{2,}/", sp, re.I))):
        raise VoiceError(LINK_REFUSED)                     # other sites, also without https:// (facebook.com/..., x.com/...)
    if dry_run:
        raise VoiceError("--dry-run checks a YouTube link of one of your own videos; for a file, add it (the same checks run first)")
    if start is not None:
        raise VoiceError("--from is for a YouTube link (where your voice starts in the video); a file is analysed whole")
    if not os.path.isfile(sp):
        raise VoiceError(f"file not found: {sp}")
    why = _foreign_media(sp)
    if why:
        raise VoiceError(f"This file cannot be cloned: {why}. Only your own recording (or one of a person who gave you written "
                         "permission) - record yourself on the page, or upload your original recording.")
    name, lang, st, vb, eng = _add_ready(name, language)
    vid = f"{_slug(name)}-{uuid.uuid4().hex[:6]}"
    tmp = os.path.join(LIB, f".adding-{vid}")
    os.makedirs(tmp, exist_ok=True)
    try:
        ext = (os.path.splitext(sp)[1].lower() or ".audio")[:8]
        orig = os.path.join(tmp, "sample_original" + ext)
        shutil.copyfile(sp, orig)
        src_s = _dur(orig)
        _say(progress, 5, "Cleaning the recording")
        full = os.path.join(tmp, "full.wav")             # mono 24 kHz, rumble removed, first 5 min analysed
        _ff(["-i", orig, "-t", "300", "-vn", "-ac", "1", "-ar", str(SR), "-af", "highpass=f=70", "-c:a", "pcm_s16le", full], "reading the audio")
        hit = _issued_audio_hit(full)                    # a re-encoded / cut copy of a YouTube check file is not a recording
        if hit:
            raise VoiceError(f"This file cannot be cloned: its sound is this tool's own download of a YouTube video "
                             f"(youtube.com/watch?v={hit.get('id')}, {hit.get('what')}), re-saved as a file. Add the video by its "
                             "LINK instead, so the link and the channel are recorded with your consent - or record yourself.")
        A = _analyse(full, lang, progress)
        if A["problem"]:
            raise VoiceError(_upload_problem(A))
        return _finish(tmp, vid, name, lang, eng, st, vb, full, A, kind, ctext, speaker,
                       source if source in ("upload", "recording") else "upload",
                       {"file": os.path.basename(orig), "sha256": _sha(orig), "seconds": round(src_s, 1)}, progress, log)
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def _add_ready(name, language, dry_run=False):
    """the checks before any work: tools, name, language, an engine to learn the voice -> (name, lang, engine state, Voicebox, eng)"""
    _need_editor("soundfile", "librosa", "demucs")
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:60]
    if dry_run:                                            # a check: no name / engine needed (nothing is saved)
        return name or "My voice", lang_code(language), None, None, engine_for(lang_code(language))
    if not name:
        raise VoiceError("Give the voice a name (e.g. 'My voice')")
    if any(v["name"].lower() == name.lower() for v in list_voices()):
        raise VoiceError(f"You already have a voice called '{name}' - pick another name or delete the old one")
    lang = lang_code(language)
    vb = vb_status()
    st = engine_state()
    if not st["ready"] and not (vb and vb["clone"]):
        raise VoiceError(_setup_msg() + " (or open the Voicebox app, which can clone too)")
    return name, lang, st, vb, engine_for(lang)


def _analyse(full, lang, progress, need=6.0, report=False, pct=(15, 35, 45)):
    """the sample checks on a clean mono 24 kHz wav: speech (WhisperX words -> phrases), the best 10-30 s window of continuous
    speech, music / loud background (Demucs), a second speaker (pitch groups) -> dict y, sr, ph, words, speech, i, j, L, sp_s,
    prompt, ref_text, music, pitch, detected + "problem" = (code, value) of the FIRST failed check or None. Codes: short (< 3 s
    of audio), speech (< 6 s of speech), stretch (longest run < need s), music (> -16 dB), voices (two pitch groups).
    report=True keeps measuring after a problem (the YouTube check shows every number)."""
    y, sr = _read(full)
    A = {"y": y, "sr": sr, "problem": None, "speech": 0.0, "sp_s": 0.0, "L": 0.0, "music": None, "pitch": None, "detected": None,
         "prompt": None, "ref_text": "", "ph": [], "words": []}

    def stop(code, val):                                   # True = stop measuring here
        if A["problem"] is None:
            A["problem"] = (code, val)
        return not report
    if len(y) < sr * 3:
        stop("short", len(y) / sr)
        return A
    _say(progress, pct[0], "Finding your speech (transcribing)")
    words = [w for w in _asr(full, lang) if w["e"] > w["s"]]         # (CPU on a small GPU: the engine needs it next; hash-cached)
    A["detected"] = _memo("lang", _sha(full), lambda: _detect_lang(full))      # a save after its check: no model load again
    ph = _phrases(words)
    A.update(words=words, ph=ph, speech=sum(e - s for s, e, _ in ph))
    if A["speech"] < 6.0 and stop("speech", A["speech"]):
        return A
    best = _window(ph) if ph else None
    if not best:
        stop("speech", A["speech"])
        return A
    _, i, j, L, sp_s = best
    A.update(i=i, j=j, L=L, sp_s=sp_s)
    if sp_s < need and stop("stretch", sp_s):
        return A
    A["prompt"] = _cut(y, sr, ph, i, j)
    A["ref_text"] = " ".join(w["w"] for k in range(i, j + 1) for w in ph[k][2]).strip()
    _say(progress, pct[1], "Checking for music and background noise")
    pk = hashlib.sha256(A["prompt"].tobytes() + str(sr).encode()).hexdigest()
    A["music"] = _memo("music", pk, lambda: _music_db(A["prompt"], sr))       # Demucs shifts at random: the save sees the check's value
    if A["music"] > -16.0 and stop("music", A["music"]):
        return A
    _say(progress, pct[2], "Checking that only one person speaks")
    A["pitch"] = _pitch_split(y, sr, ph)
    if A["pitch"]["split"]:
        stop("voices", A["pitch"]["semitones"])
    return A


def _upload_problem(A):
    """an uploaded / recorded sample's failed check in plain words (the messages members already know)"""
    code, val = A["problem"]
    if code == "short":
        return "The recording is too short: record at least 10 seconds of you talking (6 s minimum)"
    if code == "speech":
        return (f"Only {val:.1f} s of clear speech found. Record at least 10 seconds of you talking "
                "(6 s minimum, 15-30 s is best), in a quiet room, without music.")
    if code == "stretch":
        return f"The longest stretch of continuous talking is only {val:.1f} s. Record 10-30 s in one go."
    if code == "music":
        return (f"Music or a loud background was found under the voice ({val:+.0f} dB). Upload a clean recording "
                "of only your voice (no music, no TV, no other people) - the clone would copy the background.")
    return (f"Two different voices were found in the recording (their pitch differs by {val} "
            "semitones). Upload a recording where only you speak.")


def _finish(tmp, vid, name, lang, eng, st, vb, full, A, kind, ctext, speaker, consent_src, source_meta, progress, log,
            consent_extra=None):
    """a checked sample (A from _analyse, its clean wav `full` in the working folder tmp) -> prompt.wav + pieces + meta.json
    (consent record) -> the engine encodes the voice once + the speaker check -> user_voices/<vid>/ -> test sentence, Voicebox"""
    if kind not in ("own", "permission") or not ctext:      # never saved without one of the two consent sentences
        _consent(None, None)
    y, sr, ph, i, j, L, sp_s = A["y"], A["sr"], A["ph"], A["i"], A["j"], A["L"], A["sp_s"]
    prompt, ref_text, speech, music, pitch, detected = A["prompt"], A["ref_text"], A["speech"], A["music"], A["pitch"], A["detected"]
    import numpy as np
    peak = float(np.percentile(np.abs(prompt), 99.9))
    _write(os.path.join(tmp, "prompt_raw.wav"), prompt, sr)
    pr = os.path.join(tmp, "prompt.wav")              # -20 LUFS, -2 dBTP, linear (no pumping)
    _loudnorm(os.path.join(tmp, "prompt_raw.wav"), pr, i_lufs=-20, tp=-2.0, extra=["-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le"])
    os.remove(os.path.join(tmp, "prompt_raw.wav"))
    f0_ref = _f0_median(_read(pr)[0], SR)            # the voice's own median pitch: every chunk is checked against it
    pieces = [{"file": "prompt.wav", "text": ref_text, "seconds": round(len(prompt) / sr, 1)}]   # (L = _window's estimate: +0.25 s a phrase)
    used = set(range(i, j + 1))                       # Voicebox likes 3-5 samples: up to 2 more 10-30 s windows
    os.makedirs(os.path.join(tmp, "pieces"), exist_ok=True)
    for n in range(2):
        rest = [k for k in range(len(ph)) if k not in used]
        if not rest:
            break
        runs, cur = [], [rest[0]]
        for k in rest[1:]:
            if k == cur[-1] + 1:
                cur.append(k)
            else:
                runs.append(cur); cur = [k]
        runs.append(cur)
        cand = None
        for r in runs:
            b2 = _window([ph[k] for k in r])
            if b2 and b2[4] >= 10.0 and (not cand or b2[0] > cand[0][0]):
                cand = (b2, r)
        if not cand:
            break
        (_, a2, z2, L2, _), r = cand
        ks = r[a2:z2 + 1]
        used.update(ks)
        seg = _cut(y, sr, ph, ks[0], ks[-1])
        raw = os.path.join(tmp, "pieces", f"raw_{n}.wav"); _write(raw, seg, sr)
        pf = os.path.join("pieces", f"piece_{n + 2}.wav")
        _loudnorm(raw, os.path.join(tmp, pf), i_lufs=-20, tp=-2.0, extra=["-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le"])
        os.remove(raw)
        pieces.append({"file": pf.replace("\\", "/"), "text": " ".join(w["w"] for k in ks for w in ph[k][2]), "seconds": round(len(seg) / sr, 1)})
    member = _member()                                # ALWAYS the licensed member who confirmed it (never a typed name)
    meta = {"id": vid, "name": name, "language": lang, "created": _now(), "label": f"AI voice: {name}",
            "consent": {"text": ctext, "kind": kind, "speaker": speaker if kind == "permission" else (member["name"] or "the member"),
                        "ticked": True, "by": member, "at": _now(),
                        "source": consent_src, **(consent_extra or {})},
            "source": source_meta,
            "prompt": {"file": "prompt.wav", "seconds": round(_dur(pr), 1), "speech_s": round(sp_s, 1), "from_s": round(ph[i][0], 2),
                       "to_s": round(ph[j][1], 2)},
            "reference_text": ref_text, "pieces": pieces,
            "checks": {"speech_s": round(speech, 1), "music_db": music, "pitch": pitch, "detected_language": detected,
                       "clipping": bool(peak > 0.99), "f0_median": f0_ref},
            "engines": {}, "uses": 0}
    meta["checks"].update(A.get("checks_extra") or {})
    if detected and detected != lang:
        meta["checks"]["language_note"] = f"the recording sounds like '{detected}', the voice is set to '{lang}'"
    _w(os.path.join(tmp, "meta.json"), meta)
    prep = eng if st["models"].get(eng) else ("turbo" if st["models"].get("turbo") else None)
    if st["ready"] and prep:                           # local engine: encode the voice ONCE + the speaker embedding check
        _say(progress, 55, "Learning your voice (one time)")
        _free_main_gpu()
        win = []
        for s, e, _ in ph:                             # ~3 s windows over all the speech for the speaker check
            if win and s - win[-1][1] < 0.5 and e - win[-1][0] <= 3.5:
                win[-1][1] = e
            else:
                win.append([s, e])
        win = [w for w in win if w[1] - w[0] >= 1.2][:120]
        res = _prepare(meta, prep, tmp, check={"wav": full, "windows": win}, wait=lambda p, m: _say(progress, 55, m))
        if res.get("speaker") and len(res["speaker"]) >= 3:
            emb = res["speaker"]
            ref_idx = [k for k, w in enumerate(res["windows"]) if w[0] >= ph[i][0] - 0.06 and w[1] <= ph[j][1] + 0.06] or list(range(len(emb)))
            sc = _speaker_check(emb, ref_idx)
            meta["checks"]["speaker"] = sc
            # calibrated 2026-10-21: one voice 0.92, two different men 0.64 (2-group split); a man + a woman: pitch check too
            if (sc["centroids"] < 0.75 and sc["small_group"] >= max(2, 0.15 * sc["n"])) or sc["low"] >= max(2, int(0.15 * sc["n"])):
                raise VoiceError("A second person seems to speak in this recording. Upload a recording where only you speak "
                                 "(the clone would mix the voices).")
    _w(os.path.join(tmp, "meta.json"), meta)
    os.remove(full)
    final = os.path.join(LIB, vid)
    os.replace(tmp, final)
    local_route = not (vb and vb["clone"] and vb["generate"])
    if st["ready"] and prep == eng and local_route:      # the test sentence NOW, while the model is still loaded
        _say(progress, 80, "Making a test sentence in your voice (so 'Hear it' is instant)")
        try:
            preview(vid)
        except Exception as e:
            log(f"[voices] test sentence not made yet ({e}) - 'Hear it' makes it")
    if vb and vb["clone"]:                             # Voicebox profile, created ONCE (needs the final folder)
        _say(progress, 90, "Creating the voice in Voicebox (one time)")
        try:
            vb_ensure_profile(_j(os.path.join(final, "meta.json")) or meta, log=log)
        except Exception as e:
            log(f"[voices] Voicebox profile not created ({e}); the local engine will be used")
    _say(progress, 100, "Saved")
    return _j(os.path.join(final, "meta.json"))


# ------------------------------------------------------------------ YouTube: ONE of the member's OWN videos (consent first)
YT_WIN = 60.0                # s of audio per window - Rona 2026-10-21: "the voice clone should only be 30 SEC SAMPLE OR 60 SEC ITS ENOUGH"
YT_MAX_S = 120.0              # never more than 2 windows = 2 min of one video per add / check
YT_NEED = 10.0                # a clean stretch of this many seconds of ONE speaker
YT_MIN_VIDEO = 20.0
YT_INFO_DAYS = 7              # .incoming/<id>.info.json is reused this long (a live / premiere is always read again)
YT_ONE = ("Send the link of ONE of your videos (youtube.com/watch?v=... or youtu.be/...): channel, @handle and playlist links "
          "are not accepted.")
_YT_ID = re.compile(r"[A-Za-z0-9_-]{11}")
_YT_URL = re.compile(r"^(?:https?://)?(?:(?:www|m|music)\.)?(youtube\.com|youtu\.be|youtube-nocookie\.com)(?=[/?#]|$)(.*)$", re.I | re.S)
_YT_BLOCK_MORE = r"rate[- ]?limited|try again later|captcha challenge"
_YT_DEAD = (r"members[- ]only|join this channel|private video|video is private|video unavailable|no longer available|"
            r"has been removed|been terminated|confirm your age|age[- ]restricted|inappropriate for some users|"
            r"live event will begin|premieres in")
_YT_S = {"y": None, "info": None, "id": None, "lk": None, "calls": 0, "lane": None, "ck": None}   # ONE yt-dlp session per add
#                     (player code read once); lane = the download lane it was built on (a block is that lane's); ck = its cookies.txt copy


def is_youtube_link(s):
    """the video id of a YouTube VIDEO link (youtube.com/watch?v=, youtu.be/<id>, /shorts/<id>, /embed/, /live/; www. m. music.
    variants; extra params ?si= &t= &list= &feature= are fine) or None when it is not a YouTube link at all. A YouTube link that
    is not ONE video (a channel, an @handle, a playlist only, a search, the home page) -> VoiceError("Send the link of ONE...")"""
    s = str(s or "").strip().strip("<>\"' ")
    if re.fullmatch(r"@[\w.\-]{2,40}/?", s):              # a bare @handle
        raise VoiceError(YT_ONE)
    m = _YT_URL.match(s)
    if not m:
        return None
    from urllib.parse import urlsplit, parse_qs
    host, rest = m.group(1).lower(), m.group(2) or ""
    u = urlsplit("https://h" + (rest if rest[:1] in ("/", "?", "#") else "/" + rest))
    segs = [x for x in u.path.split("/") if x]
    q = parse_qs(u.query)
    cand = None
    if host == "youtu.be":
        cand = segs[0] if segs else None
    elif segs and segs[0].lower() == "watch":
        cand = (q.get("v") or [None])[0]
    elif len(segs) >= 2 and segs[0].lower() in ("shorts", "embed", "live", "v", "e"):
        cand = segs[1]
    elif not segs and q.get("v"):
        cand = q["v"][0]
    if cand and _YT_ID.fullmatch(cand):
        return cand
    raise VoiceError(YT_ONE)


def parse_time(s):
    """'2:10' / '1:02:10' / '130' / '130s' -> seconds (float); anything else -> VoiceError"""
    t = str(s if s is not None else "").strip()
    m = re.fullmatch(r"(?:(\d{1,2}):)?(\d{1,3}):([0-5]?\d(?:\.\d+)?)|(\d{1,5}(?:\.\d+)?)\s*s?", t)
    if not m:
        raise VoiceError(f"'{t}' is not a time: write where your voice starts as m:ss, for example --from 2:10 (on the page: Start at 2:10)")
    if m.group(4) is not None:
        return float(m.group(4))
    return int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def _mmss(x, dec=False):
    if x is None:
        return "?"
    x = max(0.0, float(x))
    h, r = divmod(x, 3600)
    mi, se = divmod(r, 60)
    ss = f"{se:04.1f}" if dec else f"{int(se):02d}"
    return f"{int(h)}:{int(mi):02d}:{ss}" if h >= 1 else f"{int(mi)}:{ss}"


@contextlib.contextmanager
def _yt_beat(lk, every=30):
    """touch the shared YouTube lock every 30 s while we hold it (an ffmpeg section reports progress only when it ends)"""
    stop = threading.Event()

    def run():
        while not stop.wait(every):
            try:
                lk.touch()
            except Exception:
                pass
    threading.Thread(target=run, daemon=True).start()
    try:
        yield
    finally:
        stop.set()


def _yt_session():
    """ONE yt-dlp session (truststore before it, cookies as a temp copy, socket timeout, few retries). yt-dlp rewrites its cookie
    file: the session gets a copy of cookies.txt of its own (studio.cookiecopy), dropped by _yt_close once the session is closed
    (security report 1, M-04) - none on a download lane with its own login (netproxy.apply hands yt-dlp THAT login), asked on
    the lane the session is built on"""
    if _YT_S["y"] is None:
        try:
            import truststore; truststore.inject_into_ssl()
        except Exception:
            pass
        try:
            import yt_dlp
        except ImportError:
            raise VoiceError("yt-dlp is missing in the editor's .venv - run the setup (pip install -r requirements.txt)")
        o = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "socket_timeout": 30, "retries": 2,
             "fragment_retries": 2, "extractor_retries": 1, "format": "bestaudio/best", "overwrites": True,
             "outtmpl": {"default": os.path.join(INCOMING, "%(id)s_dl.%(ext)s")},
             "js_runtimes": {"node": {}}, "remote_components": ["ejs:github"],
             "extractor_args": {"youtube": {"player_client": ["mweb", "tv_simply", "web_embedded", "web_safari"]}},
             "progress_hooks": [lambda d: _YT_S["lk"] is not None and _YT_S["lk"].touch()]}
        from studio import cookiecopy, netproxy
        cookiecopy.drop(_YT_S.get("ck"))                            # (a session that never opened: its copy goes first)
        _YT_S["ck"] = None
        try:
            from studio import nichefinder as NF
            route, via = NF._route("a voice download"), NF._via
        except Exception:                                           # noqa: BLE001 - (no Niche Finder: the first proxy, as before)
            import contextlib
            route, via = contextlib.nullcontext(), (lambda: None)
        with route:                                                 # the member's download proxy (optional) - around a first proxy
            if not netproxy.lane_cookies():                         # (asked on the lane: one with its own login gets THAT login
                ck = _YT_S["ck"] = cookiecopy.copy(os.path.join(ROOT, "cookies.txt"), "voices")   # from apply - no copy of
                if ck:                                              # cookies.txt made for nothing: security report 1, M-04)
                    o["cookiefile"] = ck
            netproxy.apply(o)                                       # lane that rests after a YouTube bot check (GitHub issue #14)
            _YT_S["lane"] = via()                                   # (the session keeps that lane's proxy: a block is that lane's)
        _YT_S["y"] = yt_dlp.YoutubeDL(o).__enter__()
    return _YT_S["y"]


def _yt_close():
    y, ck = _YT_S["y"], _YT_S.get("ck")
    _YT_S.update(y=None, info=None, id=None, lk=None, lane=None, ck=None)
    if y is not None:
        try:
            y.__exit__(None, None, None)
        except Exception:
            pass
    from studio import cookiecopy
    cookiecopy.drop(ck)                                             # AFTER the session is closed: its cookie jar went into the copy


def _yt_block_check():
    """a block another tool on this PC met in the last hour: not one request into it"""
    try:
        from studio import nichefinder as NF
    except Exception:
        return
    try:                                                    # (a session built already: the lane it rides - GitHub issue #14)
        NF._check_block(lane=_YT_S.get("lane") if _YT_S.get("y") is not None else NF.VIA)
    except NF.YtBlocked as e:
        if getattr(e, "lane", None):                        # only the download proxy lane this session rides rests
            raise VoiceError(f"{e} Nothing was sent.")
        raise VoiceError(f"YouTube is blocking this PC: wait ~1 h, then try again - nothing was sent ({e})")


def _yt_error(e):
    """a yt-dlp failure -> VoiceError in plain words; a block is written for every YouTube tool on this PC (never retried)"""
    msg = re.sub(r"\x1b\[[0-9;]*m", "", str(e))
    try:
        from studio import nichefinder as NF
        rx = NF.BLOCK_RX
    except Exception:
        NF, rx = None, r"not a bot|HTTP Error 429|Too Many Requests"
    if re.search(rx, msg, re.I) or re.search(_YT_BLOCK_MORE, msg, re.I):
        e2 = None
        if NF is not None:
            try:                                            # the lane the session was built on (none: the home internet)
                e2 = NF._blocked(msg.split("\n")[0], lane=_YT_S.get("lane"))
            except Exception:
                pass
        if getattr(e2, "lane", None):                       # through a download proxy: only that lane rests (GitHub issue #14)
            return VoiceError(f"{e2} Nothing was retried - try again now.")
        return VoiceError("YouTube is blocking this PC: wait ~1 h, then try again (stopped at the first refusal, nothing was retried).")
    if re.search(_YT_DEAD, msg, re.I):
        return VoiceError("This video cannot be downloaded (private, members-only, removed, age-restricted or a live / premiere "
                          "that has not started). Use a public video of your own channel, or upload a recording of your voice.")
    if re.search(r"Requested format is not available|HTTP Error 403", msg, re.I):
        return VoiceError("YouTube refused the download (" + ("HTTP 403" if "403" in msg else "no audio format") + "): usually a stale "
                          "cookies.txt - export a fresh one (Chrome, logged in to YouTube, 'Get cookies.txt LOCALLY') into the tool's "
                          "folder, or wait ~1 h. Nothing was retried.")
    return VoiceError(f"The YouTube download failed: {msg.strip()[:220]}")


_YT_DL = "a voice download from a YouTube link"     # YtLock(what=): the Autopilot tracker never reads YouTube during it (studio/aptrack.py)


def _yt_extract(yid):
    """the video's watch page + formats: ONE YouTube call under the shared fair lock (studio.ytlock), kept for the download"""
    if _YT_S["info"] is not None and _YT_S["id"] == yid:
        return _YT_S["info"]
    _yt_block_check()
    from studio.ytlock import YtLock
    with YtLock(what=_YT_DL) as lk, _yt_beat(lk):
        _yt_block_check()                                  # another job may have been blocked while we waited in the queue
        y = _yt_session()
        _YT_S["calls"] += 1
        try:
            info = y.extract_info(f"https://www.youtube.com/watch?v={yid}", download=False) or {}
        except Exception as e:
            raise _yt_error(e)
    _YT_S.update(info=info, id=yid)
    return info


def _yt_view(info, yid):
    ls = info.get("live_status") or ("is_live" if info.get("is_live") else None)
    handle = str(info.get("uploader_id") or "")
    if not handle.startswith("@"):
        m = re.search(r"/(@[\w.\-]+)", str(info.get("uploader_url") or info.get("channel_url") or ""))
        handle = m.group(1) if m else ""
    ud = str(info.get("upload_date") or "")
    return {"id": yid, "url": f"https://www.youtube.com/watch?v={yid}", "title": info.get("title") or "",
            "channel": info.get("channel") or info.get("uploader") or "", "channel_id": info.get("channel_id") or "",
            "handle": handle, "channel_url": info.get("channel_url") or info.get("uploader_url") or "",
            "duration": float(info["duration"]) if info.get("duration") else None,
            "upload_date": f"{ud[:4]}-{ud[4:6]}-{ud[6:8]}" if re.fullmatch(r"\d{8}", ud) else ud,
            "live": bool(ls in ("is_live", "is_upcoming", "post_live") or info.get("is_live")), "live_status": ls,
            "availability": info.get("availability"), "cached_at": time.time()}


def youtube_info(url, fresh=False):
    """{id, url, title, channel, channel_id, handle, duration, upload_date, live, ...} of ONE YouTube video: one YouTube call
    under the shared lock, cached in user_voices/.incoming/<id>.info.json ("cached": True = no call made)"""
    yid = is_youtube_link(url)
    if not yid:
        raise VoiceError(LINK_REFUSED)
    d = None if fresh else _yt_info_cache(yid)
    if d:
        return dict(d, cached=True)
    d = _yt_view(_yt_extract(yid), yid)
    _w(os.path.join(INCOMING, f"{yid}.info.json"), d)
    return dict(d, cached=False)


def _yt_info_cache(yid):
    """the cached details of a video (no YouTube call) or None: a live / premiere and anything older than YT_INFO_DAYS is read again"""
    d = _j(os.path.join(INCOMING, f"{yid}.info.json"))
    if isinstance(d, dict) and d.get("id") == yid and not d.get("live") and time.time() - (d.get("cached_at") or 0) < YT_INFO_DAYS * 86400:
        return d
    return None


def _known_foreign_link(yid):
    """this tool's own records say the video is SOMEONE ELSE's (a Video Reaper reference or reaped channel pick, a competitor /
    reference link of a request, a Script Reaper reference / competitor link, a rushes film or a downloaded clip or b-roll of a
    project) -> (what, file) or None. Rushes films named "raw" are skipped: that is how the facecam editor downloads the
    member's OWN video (studio.rushes download <slug> <id>:raw)."""
    for pat, what in (("user_styles/*/request.json", "a Video Reaper reference (another creator's style)"),
                      ("user_styles/*/channel.json", "a video of a channel whose style was reaped"),
                      ("library/style_pack/*/request.json", "the reference of a built-in style"),
                      ("projects/*/job.json", "a competitor / reference link of a request"),
                      ("projects/*/sources.json", "a downloaded clip / b-roll of a project"),
                      ("projects/*/pool/films.json", "a film downloaded as b-roll / rushes for a project"),
                      ("script_lab/requests/*.json", "a Script Reaper reference / competitor link")):
        for f in glob.glob(os.path.join(ROOT, *pat.split("/"))):
            try:
                if os.path.getsize(f) > (8 << 20):
                    continue
                with open(f, encoding="utf-8", errors="replace") as fh:
                    txt = fh.read()
                if yid not in txt:
                    continue
                if f.endswith("films.json"):
                    try:
                        films = json.loads(txt)
                    except ValueError:
                        films = None
                    if isinstance(films, dict) and not any(yid in json.dumps(e) for k, e in films.items() if k != "raw"):
                        continue                           # only as the member's own facecam "raw"
                return what, os.path.relpath(f, ROOT).replace("\\", "/")
            except OSError:
                continue
    return None


def _yt_windows(dur, start=None):
    """(first window, the ONE fallback or None) in video seconds, each <= 60 s: --from -> start..start+60 and no fallback (the
    member chose the part); else 60 s from ~20 % of the video (past the intro / ad read), then 60 s from ~55 %"""
    d = float(dur)
    if start is not None:
        a = max(0.0, float(start))
        if d - a < YT_NEED:
            raise VoiceError(f"The start time {_mmss(a)} is too late: the video is {_mmss(d)} long - start at least {YT_NEED:.0f} s "
                             "before its end.")
        return (a, min(d, a + YT_WIN)), None
    if d <= YT_WIN:
        return (0.0, d), None
    a1 = min(0.20 * d, d - YT_WIN)
    a2 = min(0.55 * d, d - YT_WIN)
    if a2 < a1 + YT_WIN:                                   # a short video: the fallback starts where the first window ends
        a2 = a1 + YT_WIN
    b2 = min(d, a2 + YT_WIN)
    return (a1, a1 + YT_WIN), ((a2, b2) if b2 - a2 >= YT_NEED else None)


YT_KEEP = 3                   # windows kept per video in .incoming (the least recently used ones go; their sha256 stays registered)
YT_TTL = {"sample": 86400, "window": 7 * 86400}    # the check's sample lives 1 day, a downloaded window (+ its voice) 7 days


def _yt_key(a, b):
    return f"{float(a):.1f}-{float(b):.1f}"


def _yt_mpath(yid):
    return os.path.join(INCOMING, f"{yid}_raw.json")


def _yt_manifest(yid):
    """{"w": {"<a>-<b>": {file, asked, real, fetched_s, bytes, sha256, used, vocals: {file, sha256, raw_sha, mix_db}}}} - ONE
    entry per downloaded window (not per slot: a --from check no longer overwrites the default window). A manifest of the
    first build (one file per slot) is migrated once: its files are renamed to the per-window names."""
    p = _yt_mpath(yid)
    m = _j(p, {}) or {}
    if isinstance(m.get("w"), dict):
        return m
    if m:
        _issued_sweep()                                    # the old files are registered before anything is renamed / deleted
    new = {"w": {}}
    for slot in ("1", "2"):
        e, vo = m.get(slot) or {}, m.get("v" + slot) or {}
        src = os.path.join(INCOMING, os.path.basename(str(e.get("file") or "")))
        if not (e.get("exact") and e.get("asked") and e.get("real") and os.path.isfile(src) and os.path.getsize(src) == e.get("bytes")):
            continue
        st = os.stat(src)
        k = _yt_key(*e["asked"])
        dst = os.path.join(INCOMING, f"{yid}_{k}_raw.wav")
        os.replace(src, dst)
        ent = {"file": os.path.basename(dst), "asked": e["asked"], "real": e["real"], "fetched_s": e.get("fetched_s"),
               "bytes": st.st_size, "sha256": _sha(dst), "at": e.get("at"), "used": time.time()}
        vsrc = os.path.join(INCOMING, os.path.basename(str(vo.get("file") or "")))
        if vo and os.path.isfile(vsrc) and vo.get("raw_bytes") == st.st_size and abs((vo.get("raw_mtime") or 0) - st.st_mtime) < 1:
            vdst = os.path.join(INCOMING, f"{yid}_{k}_vocals.wav")
            os.replace(vsrc, vdst)
            ent["vocals"] = {"file": os.path.basename(vdst), "sha256": _sha(vdst), "raw_sha": ent["sha256"],
                             "mix_db": vo.get("mix_db"), "at": vo.get("at")}
        new["w"][k] = ent
    for n in glob.glob(os.path.join(INCOMING, f"{glob.escape(yid)}_raw*.wav")) + glob.glob(os.path.join(INCOMING, f"{glob.escape(yid)}_vocals*.wav")):
        try:
            os.remove(n)                                   # stale files of the old naming (already in the registry)
        except OSError:
            pass
    if m or new["w"]:
        _w(p, new)
    return new


def _yt_prune(yid, man):
    """keep the YT_KEEP most recently used windows of a video; delete the files of the others (the registry keeps their sha256)"""
    ws = sorted(man["w"].items(), key=lambda kv: kv[1].get("used") or 0, reverse=True)
    for k, e in ws[YT_KEEP:]:
        for f in (e.get("file"), (e.get("vocals") or {}).get("file")):
            if f:
                try:
                    os.remove(os.path.join(INCOMING, os.path.basename(f)))
                except OSError:
                    pass
        man["w"].pop(k, None)


def _incoming_expire():
    """the check samples older than 1 day, downloaded windows (+ their voice) older than 7 days and leftover check folders go;
    everything is in the registry first, so a copy made before still counts as this tool's download"""
    _issued_sweep()
    now = time.time()
    try:
        names = os.listdir(INCOMING)
    except OSError:
        return
    for n in names:
        p = os.path.join(INCOMING, n)
        try:
            age = now - os.path.getmtime(p)
            if os.path.isdir(p):
                if n.startswith(".check-") and age > 86400:
                    shutil.rmtree(p, ignore_errors=True)
            elif n.endswith("_sample.wav") and age > YT_TTL["sample"]:
                os.remove(p)
            elif n.endswith((".wav", ".part", ".webm", ".m4a", ".opus")) and age > YT_TTL["window"]:
                os.remove(p)
        except OSError:
            continue


@contextlib.contextmanager
def _yt_job():
    """PC-wide: ONE YouTube voice check / save at a time (the console and the page share it; the OS frees the lock when a
    process dies) - the analysis is heavy and one heavy job runs at a time on a member's PC"""
    os.makedirs(INCOMING, exist_ok=True)
    fh = open(os.path.join(INCOMING, ".job.lock"), "a+b")
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        raise VoiceError("Another voice check or save from YouTube is running on this PC - wait for it to finish (one at a time).")
    try:
        yield
    finally:
        try:
            if os.name == "nt":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        fh.close()


def _yt_cached(yid, a, b):
    """the window a-b is on this PC, unchanged (size + sha256 as recorded) -> its manifest entry, else None"""
    e = _yt_manifest(yid)["w"].get(_yt_key(a, b)) or {}
    raw = os.path.join(INCOMING, os.path.basename(str(e.get("file") or "-")))
    try:
        if e.get("sha256") and os.path.getsize(raw) == e.get("bytes") and _sha(raw) == e["sha256"]:
            return e
    except OSError:
        pass
    return None


def _yt_window(yid, a, b):
    """the window a-b of the video, AUDIO ONLY (bestaudio, yt-dlp download_ranges) -> .incoming/<id>_<a>-<b>_raw.wav (44.1 kHz
    stereo, tagged) + its real span in video seconds + the seconds YouTube really sent + cached?. A window already here (sha256
    as recorded) makes no YouTube call."""
    k = _yt_key(a, b)
    raw = os.path.join(INCOMING, f"{yid}_{k}_raw.wav")
    e = _yt_cached(yid, a, b)
    if e:
        man = _yt_manifest(yid)
        man["w"][k]["used"] = time.time()
        _w(_yt_mpath(yid), man)
        return raw, tuple(e["real"]), float(e.get("fetched_s") or (e["real"][1] - e["real"][0])), True
    if shutil.disk_usage(LIB).free < 2 ** 30:
        raise VoiceError("Less than 1 GB free on this disk - free some space first")
    _yt_block_check()
    from studio.ytlock import YtLock
    from yt_dlp.utils import download_range_func
    base = os.path.join(INCOMING, f"{yid}_dl_{k}")
    for f in glob.glob(glob.escape(base) + ".*"):
        try:
            os.remove(f)
        except OSError:
            pass
    with YtLock(what=_YT_DL) as lk, _yt_beat(lk):          # re-entrant: _add_youtube holds it already for the 1st window
        _yt_block_check()
        info = _yt_extract(yid)                            # this run's watch page, or ONE call (same hold of the lock)
        y = _yt_session()
        _YT_S["lk"] = lk
        y.params["outtmpl"]["default"] = base + ".%(ext)s"
        y.params["download_ranges"] = download_range_func(None, [(a, b)])
        y.params["force_keyframes_at_cuts"] = False
        from studio import ytrange                         # ffmpeg asks in 10 MB pieces (YouTube paces one open request)
        ytrange.section_opts(y.params)
        _YT_S["calls"] += 1
        try:
            y.process_ie_result(dict(info), download=True)
        except Exception as ex:
            raise _yt_error(ex)
        finally:
            y.params.pop("download_ranges", None); y.params.pop("external_downloader_args", None)
            _YT_S["lk"] = None
    got = [f for f in glob.glob(glob.escape(base) + ".*") if not f.endswith((".part", ".ytdl", ".json"))]
    if not got:
        raise VoiceError(f"YouTube sent no audio for {_mmss(a)}-{_mmss(b)} of the video - try another part of the video: "
                         "--from m:ss (on the page: the Start at box)")
    fetched = _dur(got[0])
    real = _yt_exact(got[0], raw, a, b, yid)
    for f in got:
        try:
            os.remove(f)
        except OSError:
            pass
    sha = _issue(raw, yid, "a downloaded window")
    man = _yt_manifest(yid)
    man["w"][k] = {"file": os.path.basename(raw), "asked": [round(a, 2), round(b, 2)], "real": list(real),
                   "fetched_s": round(fetched, 2), "bytes": os.path.getsize(raw), "sha256": sha, "exact": True, "at": _now(),
                   "used": time.time()}
    _yt_prune(yid, man)
    _w(_yt_mpath(yid), man)
    return raw, real, fetched, False


def _yt_exact(src, dst, a, b, yid):
    """the asked window EXACTLY -> dst (44.1 kHz stereo wav, tagged youtube.com/watch?v=<id>) + its span in video seconds.
    yt-dlp's ffmpeg section is stream-copied (no re-encode): it starts at the seek point BEFORE `a` and ends exactly at `b`
    (measured 2026-10-21 on a chirp with this ffmpeg: asked 307.4-367.4, the copy kept 305.06-367.44; YouTube's webm gave
    67-70 s for 60 asked), so the pre-roll is cut here while decoding (decode-accurate, the original is never re-encoded)"""
    got, want = _dur(src), b - a
    pre = got - want
    if pre > 0.05:
        args, real = ["-ss", f"{pre:.3f}", "-i", src, "-t", f"{want:.3f}"], (a, b)
    else:                                                  # no pre-roll (a = 0) or the video ended first
        args, real = ["-i", src], (a, a + got)
    md = []
    for k, v in _yt_meta(yid, "a downloaded window").items():
        md += ["-metadata", f"{k}={v}"]
    _ff(args + ["-vn", "-map_metadata", "-1"] + md + ["-ac", "2", "-ar", "44100", "-c:a", "pcm_s16le", dst + ".part.wav"],
        "reading the downloaded audio")
    os.replace(dst + ".part.wav", dst)
    return round(real[0], 2), round(real[1], 2)


def _separate(src, dst, meta=None):
    """Demucs (htdemucs) vocals of a downloaded window (faceless narration has a music bed) -> dst (44.1 kHz mono) + the music
    bed of the original mix in dB (everything but the voice vs the voice)"""
    from studio.torchguard import before_torch; before_torch("the vocal separation")
    import numpy as np, torch, soundfile as sf
    try:
        import truststore; truststore.inject_into_ssl()
    except Exception:
        pass
    from demucs.pretrained import get_model
    from demucs.apply import apply_model
    m = get_model("htdemucs"); m.eval()
    x, sr = sf.read(src, dtype="float32", always_2d=True)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    x = np.ascontiguousarray(x[:, :2].T)
    if sr != m.samplerate:
        import librosa
        x = librosa.resample(x, orig_sr=sr, target_sr=m.samplerate)
    t = torch.tensor(x)[None]
    ref = t.mean(1)
    mu, sd = ref.mean(), ref.std() + 1e-8
    from studio.transcribe import _cuda_ok
    dev = "cuda" if not _qc_cpu() and _cuda_ok() else "cpu"      # small GPU: keep it free for the voice engine (asked first:
    #                                                                  the kernel test would open a CUDA context on it)
    with torch.no_grad():
        o = apply_model(m, (t - mu) / sd, device=dev, split=True, overlap=0.25, progress=False)[0] * sd + mu
    vi = m.sources.index("vocals")
    voc = o[vi]
    rest = sum(o[k] for k in range(len(m.sources)) if k != vi)
    db = round(10 * math.log10((rest.pow(2).mean().item() + 1e-12) / (voc.pow(2).mean().item() + 1e-12)), 1)
    v = np.clip(voc.mean(0).cpu().numpy().astype(np.float32), -1.0, 1.0)
    _write(dst + ".part.wav", v, m.samplerate, meta=meta)
    os.replace(dst + ".part.wav", dst)
    del m, o
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return db


def _yt_vocals(yid, a, b):
    """the separated voice of window a-b: .incoming/<id>_<a>-<b>_vocals.wav (tagged, registered with its fingerprint), cached
    with its raw file - the sha256 of both is checked before it is reused (a swapped file is separated again)"""
    k = _yt_key(a, b)
    e = _yt_manifest(yid)["w"].get(k) or {}
    vo = e.get("vocals") or {}
    raw = os.path.join(INCOMING, os.path.basename(str(e.get("file") or "-")))
    voc = os.path.join(INCOMING, f"{yid}_{k}_vocals.wav")
    try:
        if vo.get("sha256") and vo.get("raw_sha") == e.get("sha256") and _sha(voc) == vo["sha256"]:
            return voc, vo.get("mix_db"), True
    except OSError:
        pass
    db = _separate(raw, voc, meta=_yt_meta(yid, "the separated voice of a downloaded window"))
    sha = _issue(voc, yid, "the separated voice of a downloaded window", fp=True)
    man = _yt_manifest(yid)
    if k in man["w"]:
        man["w"][k]["vocals"] = {"file": os.path.basename(voc), "sha256": sha, "raw_sha": man["w"][k].get("sha256"), "mix_db": db,
                                 "at": _now()}
        _w(_yt_mpath(yid), man)
    return voc, db, False


def _yt_problem(A, tried):
    """(problem, advice) for the best window that still failed"""
    code, val = A["problem"]
    where = " and ".join(f"{_mmss(t['window'][0])}-{_mmss(t['window'][1])}" for t in tried)
    ex = "--from 2:10 (on the page: Start at 2:10)"
    if code == "short":
        return (f"There is almost no sound in {where} of the video.", f"Pick a part where only you speak: {ex}.")
    if code in ("speech", "stretch"):
        return (f"No clean {YT_NEED:.0f} s of one speaker in {where} of the video (the longest stretch of continuous talking is "
                f"{A.get('sp_s') or 0:.1f} s).", f"Pick a part where only you speak: {ex}.")
    if code == "music":
        return (f"Too much music under the voice in {where}, even after separating the voice from the music ({val:+.0f} dB; "
                "-16 dB or less is needed).", f"Pick a part where only you speak, without music: {ex} - or upload a clean "
                                                "recording of your voice.")
    return (f"Two different voices in {where} of the video (their pitch differs by {val} semitones).",
            f"Pick a part where only you speak: {ex}.")


def _add_youtube(yid, name, kind, ctext, speaker, language, progress, log, start, dry_run):
    """ONE of the member's own YouTube videos (consent already checked by _add) -> the check (dry_run) or the saved voice"""
    url = f"https://www.youtube.com/watch?v={yid}"
    name, lang, st, vb, eng = _add_ready(name, language, dry_run)
    hit = _known_foreign_link(yid)
    if hit:
        raise VoiceError(f"This video is recorded in this tool as {hit[0]} ({hit[1]}): it is someone else's video and is never "
                         "cloned. Only your own videos - if it really is yours, upload or record your voice instead.")
    os.makedirs(INCOMING, exist_ok=True)
    with _yt_job():                                        # one YouTube voice job per PC (console + page)
        _incoming_expire()
        return _add_youtube_run(yid, url, name, lang, st, vb, eng, kind, ctext, speaker, progress, log, start, dry_run)


def _add_youtube_run(yid, url, name, lang, st, vb, eng, kind, ctext, speaker, progress, log, start, dry_run):
    from studio.ytlock import YtLock
    calls0 = _YT_S["calls"]
    vid = f"{_slug(name)}-{uuid.uuid4().hex[:6]}"
    tmp = os.path.join(INCOMING, f".check-{yid}-{uuid.uuid4().hex[:6]}") if dry_run else os.path.join(LIB, f".adding-{vid}")
    # progress per window: download, separation, words, music, second speaker (a check ends at 100, a save goes on at 55)
    P = {1: (5, 12, 25, 50, 72), 2: (76, 80, 84, 89, 93)} if dry_run else {1: (3, 7, 14, 30, 40), 2: (42, 44, 46, 50, 53)}
    try:
        ic = _yt_info_cache(yid)                           # the video details + window 1 in ONE hold of the YouTube lock
        try:
            w1c = _yt_windows(ic["duration"], start)[0] if ic and (ic.get("duration") or 0) >= YT_MIN_VIDEO else None
        except VoiceError:
            w1c = None
        hold = not (ic and w1c and _yt_cached(yid, *w1c))
        with (YtLock(what=_YT_DL) if hold else contextlib.nullcontext()) as lk0, (_yt_beat(lk0) if hold else contextlib.nullcontext()):
            _say(progress, 2, "Reading the video's title and channel")
            info = youtube_info(url)
            if info.get("live"):
                raise VoiceError("This is a live stream or a premiere that has not finished - send the link once it is a finished "
                                 "video, or upload a recording of your voice.")
            if not info.get("duration"):
                raise VoiceError("YouTube does not say how long this video is (a live stream?) - send the link of a finished video")
            if info["duration"] < YT_MIN_VIDEO:
                raise VoiceError(f"The video is only {info['duration']:.0f} s long: a voice clone needs a video with at least "
                                 f"{YT_MIN_VIDEO:.0f} s of you talking - or upload a recording of your voice.")
            w1, w2 = _yt_windows(info["duration"], start)
            who = f"\"{info['title']}\" by {info['channel'] or '?'}" + (f" ({info['handle']})" if info.get("handle") else "")
            log(f"Video: {who} - " + (f"you confirmed: {ctext}." if ctext else
                                      "check only: nothing is saved, the consent sentence is asked before saving."))
            _say(progress, P[1][0], f"Getting the audio of {_mmss(w1[0])}-{_mmss(w1[1])} (audio only, {w1[1] - w1[0]:.0f} s; a part "
                                    "already here is not downloaded again)")
            first = _yt_window(yid, *w1)
        os.makedirs(tmp, exist_ok=True)
        tried, got_s, fetched_s, used_s, pre = [], 0.0, 0.0, 0.0, 0.0
        for slot, w in ((1, w1), (2, w2)):
            if w is None or (tried and not tried[-1]["problem"]):
                break
            p = P[slot]
            a, b = w
            if slot == 1:
                raw, real, fetched, cached = first
            else:                                          # the 2-min cap counts what YouTube SENT (+ this window's pre-roll)
                room = YT_MAX_S - used_s - max(5.0, pre)
                if room < 2 * YT_NEED:
                    log(f"[voices] no room for a 2nd window inside the {YT_MAX_S:.0f} s cap ({used_s:.0f} s of audio used)")
                    break
                b = min(b, math.floor((a + room) * 10 + 1e-6) / 10)     # rounded DOWN: never over the cap
                log(f"[voices] {_mmss(tried[0]['window'][0])}-{_mmss(tried[0]['window'][1])}: {_yt_problem(tried[0], tried[:1])[0]} "
                    f"- trying {_mmss(a)}-{_mmss(b)} once")
                _say(progress, p[0], f"Getting the audio of {_mmss(a)}-{_mmss(b)} (audio only, {b - a:.0f} s)")
                raw, real, fetched, cached = _yt_window(yid, a, b)
            used_s += fetched
            pre = max(pre, fetched - (real[1] - real[0]))
            if not cached:
                got_s += real[1] - real[0]
                fetched_s += fetched
            _say(progress, p[1], "Separating your voice from the music")
            voc, mix_db, _vc = _yt_vocals(yid, a, b)
            full = os.path.join(tmp, f"full_{slot}.wav")
            _ff(["-i", voc, "-vn", "-ac", "1", "-ar", str(SR), "-af", "highpass=f=70", "-c:a", "pcm_s16le", full], "reading the audio")
            A = _analyse(full, lang, progress, need=YT_NEED, report=True, pct=p[2:])
            A.update(slot=slot, window=[real[0], real[1]], raw=raw, full=full, mix_db=mix_db, cached=cached, fetched=fetched)
            tried.append(A)
            if not A["problem"]:
                break
        good = [t for t in tried if not t["problem"]]
        A = good[0] if good else max(tried, key=lambda t: (t.get("prompt") is not None, t.get("sp_s") or 0))
        wa = A["window"][0]
        sample = ([round(wa + A["ph"][A["i"]][0], 1), round(wa + A["ph"][A["j"]][1], 1)]
                  if A.get("prompt") is not None else None)
        problem, advice = _yt_problem(A, tried) if A["problem"] else (None, None)
        if dry_run:
            out = os.path.join(INCOMING, f"{yid}_sample.wav")
            if A.get("prompt") is not None:                # exactly what would become prompt.wav (-20 LUFS), tagged + registered
                _say(progress, 96, "Writing the sample to listen to")
                rp = os.path.join(tmp, "prompt_raw.wav")
                _write(rp, A["prompt"], A["sr"])
                _loudnorm(rp, out + ".part.wav", i_lufs=-20, tp=-2.0, extra=["-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le"],
                          meta=_yt_meta(yid, "the voice check's sample"))
                os.replace(out + ".part.wav", out)
                _issue(out, yid, "the voice check's sample", fp=True)
            elif os.path.exists(out):
                os.remove(out)                             # never an old sample next to a new verdict
            pitch = A.get("pitch")
            ok = not A["problem"]
            fl = f" --from {_mmss(start, dec=bool(float(start) % 1))}" if start is not None else ""
            fl += f" --language {lang}" if lang != "en" else ""
            _say(progress, 100, "Checked")
            return {"dry_run": True, "video": {k: info.get(k) for k in ("id", "url", "title", "channel", "channel_id", "handle",
                                                                         "duration", "upload_date", "live")},
                    "windows": [t["window"] for t in tried], "windows_cached": [bool(t["cached"]) for t in tried],
                    "downloaded_s": round(got_s, 1), "fetched_s": round(fetched_s, 1), "audio_used_s": round(used_s, 1),
                    "cap_s": YT_MAX_S, "chosen_window": A["window"], "sample": sample,
                    "sample_s": round(len(A["prompt"]) / A["sr"], 1) if sample else None, "speech_s": round(A.get("sp_s") or 0, 1),
                    "window_speech_s": round(A.get("speech") or 0, 1), "music_db": A.get("music"), "music_db_mix": A.get("mix_db"),
                    "second_speaker": (bool(pitch["split"]) if pitch else None), "pitch": pitch,
                    "detected_language": A.get("detected"), "language": lang, "reference_text": A.get("ref_text") or "",
                    "ok": ok, "verdict": "OK" if ok else "problem", "problem": problem,
                    "advice": advice or (f"Listen to the sample. If it is only you, save the voice: confirm \"{CONSENT_OWN}\" (or the "
                                         f"written-permission sentence) and add the same link{' with' + fl if fl else ''} without "
                                         "--dry-run (the page: Save my voice)."),
                    "sample_file": out if sample else None, "youtube_calls": _YT_S["calls"] - calls0}
        if A["problem"]:
            raise VoiceError(f"{problem} {advice}")
        full = os.path.join(tmp, "full.wav")
        os.replace(A["full"], full)
        for t in tried:
            if t is not A and os.path.exists(t["full"]):
                os.remove(t["full"])
        orig = os.path.join(tmp, "sample_original.wav")      # the downloaded window itself (before the separation; tagged)
        shutil.copyfile(A["raw"], orig)
        src = {"kind": "youtube", "url": url, "id": yid, "title": info.get("title"), "channel": info.get("channel"),
               "channel_id": info.get("channel_id"), "handle": info.get("handle"), "upload_date": info.get("upload_date"),
               "window": A["window"], "sample": sample, "file": "sample_original.wav", "sha256": _sha(orig),
               "seconds": round(_dur(orig), 1), "separated": "demucs htdemucs (vocals)"}
        A["checks_extra"] = {"music_db_mix": A.get("mix_db"), "voice_separated": True}
        m = _finish(tmp, vid, name, lang, eng, st, vb, full, A, kind, ctext, speaker, "youtube", src, progress, log,
                    consent_extra={"source_link": url})
        try:
            os.remove(os.path.join(INCOMING, f"{yid}_sample.wav"))     # the check's sample is not needed any more
        except OSError:
            pass
        return m
    except Exception:
        if not dry_run:
            shutil.rmtree(tmp, ignore_errors=True)
        raise
    finally:
        _yt_close()
        if dry_run:
            shutil.rmtree(tmp, ignore_errors=True)


def _print_check(r):
    """the dry run's answer in the console"""
    v = r.get("video") or {}
    print("[voices] CHECK ONLY (--dry-run): no voice engine ran, no voice was saved")
    print(f"  video      : \"{v.get('title')}\" by {v.get('channel')}" + (f" ({v.get('handle')})" if v.get("handle") else "")
          + f" - {_mmss(v.get('duration'))} long, uploaded {v.get('upload_date') or '?'} - {v.get('url')}")
    ws = ", ".join(f"{_mmss(a)}-{_mmss(b)}" + (" (already here)" if c else "") for (a, b), c in zip(r["windows"], r["windows_cached"]))
    sent = r.get("fetched_s", 0)
    print(f"  downloaded : {ws} - audio only; this run " + (f"{r['downloaded_s']:.0f} s kept, {sent:.0f} s sent by YouTube (it starts "
          "at the seek point before the window)" if sent else "nothing downloaded") + f"; {r.get('audio_used_s', 0):.0f} of max "
          f"{r.get('cap_s', YT_MAX_S):.0f} s of audio for this check; YouTube calls this run: {r['youtube_calls']}")
    if r.get("sample"):
        a, b = r["sample"]
        cw = r.get("chosen_window") or [0, 0]
        print(f"  sample     : {_mmss(a, True)}-{_mmss(b, True)} of the video ({r['sample_s']} s long with pauses shortened, "
              f"{r['speech_s']} s of speech; {r['window_speech_s']} s of speech in that {cw[1] - cw[0]:.0f} s window)")
    else:
        print(f"  sample     : none ({r['window_speech_s']} s of speech found)")
    mu = r.get("music_db")
    print(f"  music      : " + (f"{mu:+.1f} dB under the voice after separation" if mu is not None else "not measured")
          + (f" (the video's own mix: {r['music_db_mix']:+.1f} dB music bed)" if r.get("music_db_mix") is not None else ""))
    pt = r.get("pitch") or {}
    sv = r.get("second_speaker")
    print(f"  2nd speaker: " + ("not measured" if sv is None else ("YES" if sv else "no")) + (f" (pitch groups {pt.get('semitones')} semitones apart)" if pt else ""))
    print(f"  language   : {r.get('detected_language') or '?'} heard, voice set to {r.get('language')}")
    print(f"  verdict    : {r['verdict']}" + (f" - {r['problem']}" if r.get("problem") else ""))
    print(f"  advice     : {r['advice']}")
    if r.get("sample_file"):
        print(f"  listen     : {os.path.relpath(r['sample_file'], ROOT)}")
    if r.get("reference_text"):
        print(f"  its words  : \"{r['reference_text'][:200]}\"")


def _ln_measure(src, af, i_lufs, tp, lra):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", src, "-af", f"{af}loudnorm=I={i_lufs}:TP={tp}:LRA={lra}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr or "")
    if p.returncode or not m:
        return None
    try:
        k = json.loads(m.group(0))
        return k if math.isfinite(float(k["input_i"])) and math.isfinite(float(k["input_tp"])) else None
    except (ValueError, KeyError):
        return None


def _loudnorm(src, dst, i_lufs=-16.0, tp=-1.5, lra=11, pre=None, extra=None, meta=None):
    """LINEAR loudnorm (no pumping) that really reaches the target: when the gain would push the peaks over the true-peak
    cap (loudnorm alone then stops short: -16.5 LUFS), a lookahead limiter (delay compensated) takes those few peaks down
    first; measure -> (limit -> measure) -> apply exactly; + optional filters before it + metadata"""
    af = (pre + ",") if pre else ""
    k = _ln_measure(src, af, i_lufs, tp, lra)
    if k and float(k["input_tp"]) + i_lufs - float(k["input_i"]) > tp - 0.05:
        margin, opts = 1.0, [":latency=1", ""]                             # older ffmpeg: no latency option (3 ms delay)
        for _ in range(4):                                                 # the ceiling goes down until linear mode fits
            k2 = None
            gain = i_lufs - float(k["input_i"])
            lim = min(1.0, max(0.0625, 10 ** ((tp - margin - gain) / 20)))
            for opt in list(opts):
                af2 = f"{af}alimiter=limit={lim:.5f}:attack=3:release=60:level=0{opt},"
                k2 = _ln_measure(src, af2, i_lufs, tp, lra)
                if k2:
                    opts = [opt]
                    break
            if not k2:
                break
            over = float(k2["input_tp"]) + i_lufs - float(k2["input_i"]) - (tp - 0.05)
            if over <= 0:
                af, k = af2, k2
                break
            margin += over + 0.2
    if k:
        f = (f"{af}loudnorm=I={i_lufs}:TP={tp}:LRA={lra}:measured_I={k['input_i']}:measured_TP={k['input_tp']}:"
             f"measured_LRA={k['input_lra']}:measured_thresh={k['input_thresh']}:offset={k['target_offset']}:linear=true")
    else:
        f = f"{af}loudnorm=I={i_lufs}:TP={tp}:LRA={lra}"
    md = []
    for key, val in (meta or {}).items():
        md += ["-metadata", f"{key}={val}"]
    _ff(["-i", src, "-af", f] + (extra or []) + md + [dst], "loudness")


def _prepare(v, eng, vdir=None, check=None, wait=None):
    """encode the voice for one engine ONCE -> <voice>/conds_<eng>.pt (+ speaker embeddings when check is given)"""
    vdir = vdir or os.path.join(LIB, v["id"])
    st = engine_state()
    if not st["ready"]:
        raise VoiceError(_setup_msg())
    if not st["models"].get(eng):
        raise VoiceError(f"This voice speaks {LANGS.get(v['language'], v['language'])}: the multilingual model is not downloaded yet. "
                         f"Run once: python -m studio.voices setup --multilingual (about {ENGINES['mtl']['gb']} GB more)")
    out = os.path.join(vdir, f"conds_{eng}.pt")
    job = {"engine": eng, "spec": ENGINES[eng], "prompt": os.path.join(vdir, "prompt.wav"), "conds_out": out}
    if check:
        job["check"] = check
    res = _WARM.request("prepare", job, what=f"learning the voice '{v['name']}'", wait=wait)[-1]["prepared"]
    if res.get("load_s"):
        _record_speed(load_s=res["load_s"])
    v.setdefault("engines", {})[f"chatterbox-{eng}"] = {"conds": os.path.basename(out), "created": _now(), "device": res.get("device"),
                                                       "revision": ENGINES[eng]["revision"]}
    _w(os.path.join(vdir, "meta.json"), v)
    if check:
        res["windows"] = [[w["s"], w["e"]] for w in res.get("speaker") or []]
        res["speaker"] = [w["emb"] for w in res.get("speaker") or []]
    return res


# ------------------------------------------------------------------ text -> what the engine reads -> chunks
_ABBR = re.compile(r"(?:\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc|No|Inc|Ltd|Co|approx|Mt|Ft|Gen|Col|Lt|Sgt)|\b[A-Z])\.$")


def clean_text(text, lang="en"):
    t = str(text or "").replace("\r\n", "\n")
    t = "\n".join(l for l in t.split("\n") if not l.strip().startswith("#"))       # script.txt comment lines are not spoken
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"\[[^\]\n]{0,60}\]", "", t)                                    # [stage directions] are not spoken
    t = re.sub(r"[*_`~|<>{}\[\]]+", "", t)
    t = re.sub(r"[\U0001F000-\U0001FAFF☀-➿️]", "", t)               # emojis
    if lang == "en":
        t = t.replace("&", " and ").replace("%", " percent")
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def _sentences(line):
    out, start = [], 0
    for m in re.finditer(r"[.!?…。！？]+[\"'”’)\]]*(?=\s|$)", line):
        if _ABBR.search(line[:m.start() + 1]) and not line[m.start():m.end()].startswith(("!", "?")):
            continue
        s = line[start:m.end()].strip()
        if s:
            out.append(s)
        start = m.end()
    if line[start:].strip():
        out.append(line[start:].strip())
    return out


_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
_ORD = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth", "nine": "ninth", "twelve": "twelfth"}
_SCALE = {"thousand", "million", "billion", "trillion"}
_CUR = {"$": ("dollar", "dollars"), "£": ("pound", "pounds"), "€": ("euro", "euros"), "¥": ("yen", "yen")}
_UNIT = {"km": "kilometres", "kg": "kilograms", "cm": "centimetres", "mm": "millimetres", "m": "metres", "mph": "miles per hour",
         "kph": "kilometres per hour", "kmh": "kilometres per hour", "ft": "feet", "lb": "pounds", "lbs": "pounds", "x": "times",
         "k": "thousand", "mb": "megabytes", "gb": "gigabytes", "tb": "terabytes", "ghz": "gigahertz", "mhz": "megahertz", "kw": "kilowatts",
         "mw": "megawatts", "gw": "gigawatts", "hp": "horsepower", "bn": "billion"}


def _num(n, year=True):
    """English words for an integer; years 1100-2099 the spoken way (1953 -> nineteen fifty three) unless year=False"""
    if n < 0:
        return ["minus"] + _num(-n, year)
    if n < 20:
        return [_ONES[n]]
    if n < 100:
        return [_TENS[n // 10]] + ([_ONES[n % 10]] if n % 10 else [])
    if year and 1100 <= n <= 2099 and not 2000 <= n <= 2009:
        if n % 100 == 0:
            return _num(n // 100) + ["hundred"] if n < 2000 else ["two", "thousand"]
        return _num(n // 100) + (["oh"] if n % 100 < 10 else []) + _num(n % 100)
    if n < 1000:
        return [_ONES[n // 100], "hundred"] + (_num(n % 100) if n % 100 else [])
    for div, w in ((10 ** 12, "trillion"), (10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= div:
            return _num(n // div, False) + [w] + (_num(n % div, False) if n % div else [])
    return [str(n)]


def _say_num(n):
    return _num(n)


def _ordinal(ws):
    w = ws[-1]
    return ws[:-1] + [_ORD.get(w) or (w[:-1] + "ieth" if w.endswith("y") else w + "th")]


def _plural(ws):
    w = ws[-1]
    return ws[:-1] + [w[:-1] + "ies" if w.endswith("y") else (w + "es" if w.endswith(("x", "s")) else w + "s")]


def _numstr(s, year=True):
    """'1,200' / '3.5' / '0.25' / '1953' -> words (None if it is not a plain number)"""
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", s):              # 1,200 is a quantity, never a year
        s, year = s.replace(",", ""), False
    if "," in s:
        return None
    m = re.fullmatch(r"(\d+)(?:\.(\d+))?", s)
    if not m:
        return None
    a, b = m.groups()
    if len(a) > 1 and a.startswith("0") and not b:                 # 007, 0800: digit by digit
        return [_ONES[int(c)] for c in a]
    if len(a) > 13:
        return [_ONES[int(c)] for c in a]
    ws = _num(int(a), year=year and not b)
    if b:
        ws += ["point"] + [_ONES[int(c)] for c in b]
    return ws


def _say_core(core, nxt):
    """the words for one token that contains digits, plus words that belong after the NEXT token (a currency after its
    scale word: "$5 million" -> five million dollars); (None, None) when it is not a number we can read"""
    m = re.fullmatch(r"([$£€¥])(\d[\d,]*(?:\.\d+)?)([kKmM]|[bB][nN]?)?", core)
    if m:                                                          # $5 / $1.50 / $2.5bn / $10m
        cur, num, suf = m.groups()
        one, many = _CUR[cur]
        if suf:
            scale = {"k": "thousand", "m": "million", "b": "billion", "bn": "billion"}[suf.lower()]
            return (_numstr(num, False) or [num]) + [scale, many], None
        if re.fullmatch(r"\d[\d,]*\.\d\d", num) and not num.endswith(".00"):
            whole, cents = num.split(".")
            w = _numstr(whole, False) or [whole]
            return w + [one if whole == "1" else many] + _num(int(cents)), None
        w = _numstr(num, False) or [num]
        if nxt.lower().strip(".,;:!?") in _SCALE:
            return w, many                                         # "dollars" goes after "million"
        return w + [one if num == "1" else many], None
    m = re.fullmatch(r"(\d{1,3}(?:,\d{3})+|\d+)(st|nd|rd|th)", core, re.I)
    if m:
        return _ordinal(_num(int(m.group(1).replace(",", "")), year=False)), None
    m = re.fullmatch(r"(\d+)'?s", core)
    if m:                                                          # 1990s / 80s / the 1900s
        return _plural(_num(int(m.group(1)))), None
    w = _numstr(core)
    if w:
        return w, None
    m = re.fullmatch(r"(\d[\d,]*(?:\.\d+)?)([a-zA-Z]+)", core)
    if m and (m.group(2) in ("M", "B") or m.group(2).lower() in _UNIT):     # 2km / 5kg / 10x / 3.5GHz / 5M (million)
        w = _numstr(m.group(1), False)
        if w:
            u = {"M": "million", "B": "billion"}.get(m.group(2)) or _UNIT[m.group(2).lower()]
            return w + u.split(), None
    m = re.fullmatch(r"(\d[\d,.]*)\s*[-–—](\d[\d,.]*)", core)
    if m:                                                          # 1939-1945 / 5-10
        a, b = _numstr(m.group(1)), _numstr(m.group(2))
        if a and b:
            return a + ["to"] + b, None
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", core)
    if m:                                                          # 9:30 / 10:05
        h, mi = int(m.group(1)), int(m.group(2))
        return _num(h) + ([] if mi == 0 else (["oh"] + _num(mi) if mi < 10 else _num(mi))), None
    m = re.fullmatch(r"#(\d+)", core)
    if m:
        return ["number"] + _num(int(m.group(1)), False), None
    parts = re.findall(r"\d+|[^\d]+", core)                        # F-35 / COVID-19 / 3D / A380 / 5G
    out = []
    for p in parts:
        if p.isdigit():
            out += _num(int(p), year=len(p) == 4) if not (len(p) > 1 and p.startswith("0")) else [_ONES[int(c)] for c in p]
        else:
            q = re.sub(r"[-–—/_.]+", " ", p).strip()
            if q:
                out += q.split()
    return (out or None), None


def _say_token(tok, nxt):
    """one whitespace token -> (what the voice reads, words to add after the next token)"""
    if not re.search(r"\d", tok):
        return tok, None
    m = re.fullmatch(r"([\"'“‘(\[]*)(.*?)([\"'”’)\].,!?;:…]*)", tok)
    pre, core, post = m.groups() if m else ("", tok, "")
    words, carry = _say_core(core, nxt)
    if not words:
        return tok, None
    return pre + " ".join(words) + post, carry


def _aw(tok):
    """the aligner's words for one whitespace token: lower-case letters (+ inner apostrophes), digit runs on their own"""
    t = str(tok).lower().replace("’", "'").replace("‘", "'")
    return re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)*|\d+", t)


def _aw_text(text):
    return [w for t in str(text).split() for w in _aw(t)]


def speakable(text, lang="en"):
    """(the text the engine reads, the script's own tokens [{"w": as written, "n": how many aligner words it became}]).
    English: numbers are spelled out ("120" -> "one hundred twenty", "$5 million" -> "five million dollars", "1990s" ->
    "nineteen nineties"), so the voice reads them the same way every time and the word aligner sees words, not digits
    (digits made every word after them in a chunk get squashed in time). Other languages: unchanged."""
    lines, toks = [], []
    for line in str(text).split("\n"):
        ws, res, carry = line.split(), [], None
        for k, t in enumerate(ws):
            sp, nxt_carry = _say_token(t, ws[k + 1] if k + 1 < len(ws) else "") if lang == "en" else (t, None)
            if carry:                                    # "$5 million": dollars after the scale word (before its punctuation)
                mm = re.fullmatch(r"(.*?)([\"'”’)\].,!?;:…]*)", sp)
                sp = f"{mm.group(1)} {carry}{mm.group(2)}"
            carry = nxt_carry
            res.append(sp)
            n = len(_aw_text(sp))
            if re.search(r"\w", t):
                toks.append({"w": t, "n": n})
            elif n and toks:
                toks[-1]["n"] += n
        if carry and res:
            res[-1] += " " + carry
            if toks:
                toks[-1]["n"] += len(_aw(carry))
        lines.append(" ".join(res))
    return "\n".join(lines), toks


def _chunk_cost(L, n, max_chars):
    c = 1.0
    if L < 90:                       # a short chunk is read ~30 % faster than its neighbours: avoid it
        c += 3.0 + (90 - L) / 30.0
    if L > max_chars:
        c += (L - max_chars) / 25.0
    if n > 3:
        c += 0.6 * (n - 3)
    return c


def make_chunks(text, max_chars=220):
    """whole sentences -> chunks of ~90-220 characters (at most 286): no 1-sentence orphans - a short sentence is joined to
    its neighbours (even across a paragraph break), because the engine reads a lonely short line much faster. Each chunk:
    {"i", "text", "pause" (seconds after it), "breaks": [[last word index of a sentence inside it, its pause]], "groups":
    [[first, end) word index of each sentence], "n_words"} - word indices count the aligner's words (_aw_text)."""
    paras = []
    for para in re.split(r"\n\s*\n", text.strip()):
        items = []
        lines = [l.strip() for l in para.split("\n") if l.strip()]
        for line in lines:
            if not re.search(r"[.!?,;:…。！？\"'”’)]$", line):
                line += "."                                  # a script line is a sentence (shorts: one sentence per line)
            for s in _sentences(line):
                if len(s) <= max_chars * 1.3:
                    items.append([s, "sentence"]); continue
                parts, cur = [], ""
                for c in re.split(r"(?<=[,;:])\s+", s):        # a very long sentence: split at commas / semicolons
                    if cur and len(cur) + len(c) + 1 > max_chars:
                        parts.append(cur); cur = c
                    else:
                        cur = (cur + " " + c).strip()
                if cur:
                    parts.append(cur)
                final = []
                for pz in parts:                               # still too long (no commas): split at word boundaries
                    while len(pz) > max_chars * 1.3:
                        cut = pz.rfind(" ", 0, max_chars)
                        cut = cut if cut > 40 else max_chars
                        final.append(pz[:cut].strip()); pz = pz[cut:].strip()
                    final.append(pz)
                for k, pz in enumerate(final):
                    items.append([pz, "sentence" if k == len(final) - 1 else "clause"])
        if items:
            items[-1][1] = "paragraph"
            paras.append(items)
    glen = lambda g: sum(len(t) for t, _ in g) + max(0, len(g) - 1)
    lim = max_chars * 1.3
    groups = []
    for items in paras:                                    # 1) per paragraph: the cheapest split (dynamic programming)
        n = len(items)
        best, back = [0.0] + [float("inf")] * n, [0] * (n + 1)
        for j in range(1, n + 1):
            for i in range(j - 1, -1, -1):
                L, cnt = glen(items[i:j]), j - i
                if cnt > 1 and (L > lim or cnt > 5):
                    break
                c = best[i] + _chunk_cost(L, cnt, max_chars)
                if c < best[j]:
                    best[j], back[j] = c, i
        cut, j = [], n
        while j > 0:
            cut.append(items[back[j]:j]); j = back[j]
        groups += list(reversed(cut))
    out, wait = [], None                                   # 2) what is still short joins the chunk before (or after) it
    for g in groups:
        if wait is not None:
            if glen(wait + g) <= lim:
                g, wait = wait + g, None
            else:
                out.append(wait); wait = None
        if glen(g) < 90:
            if out and glen(out[-1] + g) <= lim:
                out[-1] = out[-1] + g
                continue
            wait = g
            continue
        out.append(g)
    if wait is not None:
        if out and glen(out[-1] + wait) <= lim:
            out[-1] = out[-1] + wait
        else:
            out.append(wait)
    chunks = []
    for k, g in enumerate(out):
        breaks, grp, n = [], [], 0
        for t, kind in g:
            c = len(_aw_text(t))
            if not c:
                continue
            grp.append([n, n + c]); n += c
            breaks.append([n - 1, PAUSE[kind]])
        chunks.append({"i": k, "text": " ".join(t for t, _ in g), "pause": PAUSE[g[-1][1]], "breaks": breaks[:-1],
                       "groups": grp, "n_words": n})
    if chunks:
        chunks[-1]["pause"] = 0.0
    return chunks


# ------------------------------------------------------------------ word alignment + WER
def _nt(w):
    return re.sub(r"[^\w']+", "", str(w).lower().replace("’", "'")).strip("'")


def _wer_tokens(toks):
    out, run = [], []                                    # run = single capital letters in a row ("D D G" = the code DDG)

    def flush():
        if len(run) > 1:
            out.append("".join(run))
        else:
            out.extend(run)
        run.clear()
    for t in toks:
        if re.fullmatch(r"[A-Z]\.?[,;:!?]?", str(t).strip()):
            run.append(str(t).strip()[0].lower())
            continue
        flush()
        x = _nt(t)
        comma = bool(re.search(r"\d,\d", str(t)))                # 1,200 (a quantity) - not the comma after "1953,"
        m = re.fullmatch(r"(\d{1,6})(st|nd|rd|th|s|km|kg|m)?", x.replace(",", ""))
        if m and m.group(2) not in ("st", "nd", "rd", "th"):                   # 1953 -> nineteen fifty three, 2km -> two km
            out += _num(int(m.group(1)), year=not comma) + ([{"km": "kilometres", "kg": "kilograms", "m": "metres"}.get(m.group(2), m.group(2))] if m.group(2) else [])
        elif m:
            out += _ordinal(_num(int(m.group(1)), year=False))
        elif x:
            out.append(_US_UK.get(x, x))
    flush()
    return out


def _heard(hyp, lang="en"):
    """the transcript's words spelled the way the voice was given the script (speakable: "$8.8 million" -> eight point eight
    million dollars, "25%" -> twenty five percent, "1.5" -> one point five), so a number's written form is never a word error
    (test 3: number formats pushed the voice check to WER 11 % and hid the two real errors). Other languages: as they are."""
    if lang != "en":
        return [str(w) for w in hyp]
    t = " ".join(str(w) for w in hyp).replace("&", " and ").replace("%", " percent")
    return speakable(t, lang)[0].split()


_CODE = re.compile(r"[A-Z](?:[-.]?[A-Z]){1,4}\.?")          # DDG, D-D-G, U.S.S. - a code said letter by letter


def _code_miss(text, hyp, lang="en"):
    """a code the script spells out (DDG, D-D-G) heard as ANOTHER code of the same length -> "heard DDD for DDG" (else ""): one
    wrong letter in a long part stays far under the WER limit, so the voice check let "D-D-D" for "D-D-G" through (test 3)"""
    want = [_nt(t) for t in str(text).split() if _CODE.fullmatch(t.strip(".,;:!?\"'()”“’"))]
    if not want:
        return ""
    got = _wer_tokens(_heard(hyp, lang))
    for w in want:
        if w in got:
            continue
        near = [g for g in got if len(g) == len(w) and g.isalpha() and sum(a == b for a, b in zip(g, w)) == len(w) - 1]
        if near:
            return f"heard {near[0].upper()} for {w.upper()}"
    return ""


_US_UK = {"kilometers": "kilometres", "kilometer": "kilometre", "meters": "metres", "meter": "metre", "centimeters": "centimetres",
          "centimeter": "centimetre", "millimeters": "millimetres", "millimeter": "millimetre", "harbor": "harbour", "color": "colour",
          "colors": "colours", "favorite": "favourite", "center": "centre", "theater": "theatre", "gray": "grey", "okay": "ok"}


def wer(ref, hyp, lang="en"):
    """word error rate, numbers compared as spoken words (the transcript writes 1953 / 2km / $8.8M for "nineteen fifty three"):
    ref = the words the voice was given (speakable), hyp = the transcript's words"""
    a = _wer_tokens(ref)
    b = _wer_tokens(_heard(hyp, lang))
    if not a:
        return 0.0 if not b else 1.0
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, y in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y))
        prev = cur
    return prev[-1] / len(a)


def align(text, asr):
    """FALLBACK only (no aligner for the language): the script's own words with the times of the transcribed words"""
    toks = [t for t in text.split() if _nt(t)]
    if not toks:
        return []
    if not asr:
        return [{"w": t, "s": 0.0, "e": 0.0} for t in toks]
    a, b = [_nt(t) for t in toks], [_nt(w["w"]) for w in asr]
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    tm = [None] * len(toks)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                tm[i1 + k] = (asr[j1 + k]["s"], asr[j1 + k]["e"])
        elif tag == "replace":
            s, e, n = asr[j1]["s"], asr[j2 - 1]["e"], i2 - i1
            for k in range(n):
                tm[i1 + k] = (s + (e - s) * k / n, s + (e - s) * (k + 1) / n)
    for k in range(len(tm)):                                  # words the transcript missed: squeezed between neighbours
        if tm[k] is None:
            p = next((tm[x][1] for x in range(k - 1, -1, -1) if tm[x]), 0.0)
            q = next((tm[x][0] for x in range(k + 1, len(tm)) if tm[x]), p + 0.3)
            tm[k] = (p, max(p + 0.05, min(q, p + 0.3)))
    return [{"w": t, "s": round(s, 3), "e": round(max(e, s + 0.02), 3)} for t, (s, e) in zip(toks, tm)]


def spell_fix(asr, text):
    """the member's OWN recording (transcribed) + their script = the transcript's words and times, spelled like the script:
    matching words and 1:1 mishearings ("raised" -> "raced", "50" -> "fifty") take the script's spelling + punctuation;
    every word they really said stays (ad-libs kept, script lines they skipped never appear). -> (words, n_changed)"""
    toks = [t for t in str(text or "").split() if _nt(t)]
    if not toks or not asr:
        return list(asr or []), 0
    a, b = [_nt(t) for t in toks], [_nt(w["w"]) for w in asr]
    out, n = [dict(w) for w in asr], 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1 and i2 - i1 <= 3):
            for k in range(j2 - j1):
                if out[j1 + k]["w"] != toks[i1 + k]:
                    n += tag == "replace"
                    out[j1 + k]["w"] = toks[i1 + k]
    return out, n


def _fill(times):
    """None start / end values -> taken from the neighbours"""
    n = len(times)
    s = [t[0] for t in times]; e = [t[1] for t in times]
    for k in range(n):
        if s[k] is None:
            s[k] = next((e[x] for x in range(k - 1, -1, -1) if e[x] is not None), None)
        if e[k] is None:
            e[k] = next((s[x] for x in range(k + 1, n) if s[x] is not None), None)
    for k in range(n):
        if s[k] is None:
            s[k] = e[k] if e[k] is not None else 0.0
        if e[k] is None:
            e[k] = s[k] + 0.05
    return [(round(float(a), 3), round(float(max(b, a + 0.02)), 3)) for a, b in zip(s, e)]


def _force(path, words, lang, spans=None):
    """FORCED ALIGNMENT of known words (the script's, numbers already spelled out) in an audio file with WhisperX's wav2vec2
    aligner -> [(s, e)] per word, or None. spans = [[first word, end word, t0, t1], ...] aligns each group inside its own window."""
    if not words:
        return []
    if lang in ("ja", "zh"):                              # no spaces between words: the word mapping does not hold
        return None
    try:
        from studio.torchguard import before_torch; before_torch("the word check")
        import whisperx
        from studio import transcribe as T
        am, meta, device = _qc_align(lang)
        audio = whisperx.load_audio(path)
        dur = len(audio) / 16000.0
        segs = spans or [[0, len(words), 0.0, dur]]
        tr = [{"text": " ".join(words[a:b]), "start": round(max(0.0, s), 3), "end": round(min(dur, e), 3)}
              for a, b, s, e in segs if b > a]
        with T._LOCK:
            res = whisperx.align(tr, am, meta, audio, device, return_char_alignments=False)
    except Exception:
        return None
    out = []
    for seg in res.get("segments") or []:
        for w in seg.get("words") or []:
            s, e = w.get("start"), w.get("end")
            out.append((None if s is None or s != s else float(s), None if e is None or e != e else float(e)))
    if len(out) != len(words):
        return None
    return _fill(out)


def _timing_bad(times, dur):
    """why these word times look wrong, or None: the last word ends > 0.4 s before the audio does, or 3+ words in a row
    last under 80 ms (the signs of the old squash after numbers)"""
    if not times:
        return "none"
    if dur - times[-1][1] > 0.4:
        return "end"
    run = 0
    for s, e in times:
        run = run + 1 if e - s < 0.08 else 0
        if run >= 3:
            return "squash"
    return None


def _tscore(times, dur):
    if not times:
        return 99.0
    sq = sum(1 for s, e in times if e - s < 0.08)
    return max(0.0, dur - times[-1][1] - 0.25) * 4 + sq * 0.5


def _quiet_runs(y, sr, min_s=0.12):
    """[(start, end)] of the quiet stretches (10 ms frames ~30 dB under the loud speech) of at least min_s"""
    import numpy as np
    fr = max(1, int(0.01 * sr)); n = len(y) // fr
    if n < 3:
        return []
    rms = np.sqrt((y[:n * fr].reshape(n, fr) ** 2).mean(1) + 1e-12)
    thr = max(1e-4, float(np.percentile(np.abs(y), 99.5)) * 0.03)
    out, cur = [], None
    for k, q in enumerate(list(rms < thr) + [False]):
        if q and cur is None:
            cur = k
        elif not q and cur is not None:
            if (k - cur) * 0.01 >= min_s and cur > 0 and k < n:            # leading / trailing silence is not a sentence gap
                out.append((cur * 0.01, k * 0.01))
            cur = None
    return out


def _realign(path, words, groups, lang, dur):
    """re-align a chunk sentence by sentence: the sentence gaps are its longest quiet stretches (never the transcript's
    times - those are what broke after numbers); each sentence is then aligned inside its own window"""
    if len(groups) < 2:
        return None
    y, sr = _read(path)
    runs = _quiet_runs(y, sr)
    if len(runs) < len(groups) - 1:
        return None
    pick = sorted(sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:len(groups) - 1])
    bounds = [0.0] + [(a + b) / 2 for a, b in pick] + [dur]
    letters = [max(1, sum(len(w) for w in words[g0:g1])) for g0, g1 in groups]
    for k, L in enumerate(letters):                        # each window must roughly fit its sentence's length
        exp = dur * L / sum(letters)
        if not exp / 2.5 <= bounds[k + 1] - bounds[k] <= exp * 2.5:
            return None
    return _force(path, words, lang, [[g0, g1, max(0.0, bounds[k] - 0.05), min(dur, bounds[k + 1] + 0.05)]
                                      for k, (g0, g1) in enumerate(groups)])


def _long_align(path, words, lang):
    """word times for a LONG file (Voicebox makes the whole script at once): WhisperX's speech segments (voice-activity
    windows, <= 30 s) give the windows, the script's words are matched to them by TEXT (never by the transcript's word
    times) and forced-aligned inside them -> ([(s, e)] or None, the transcript's text for the word check)"""
    try:
        from studio.torchguard import before_torch; before_torch("the word check")
        import whisperx
        from studio import transcribe as T
        audio = whisperx.load_audio(path)
        m, _ = _qc_asr()
        with T._LOCK:
            res = m.transcribe(audio, batch_size=16, language=lang)
        segs = [s for s in res.get("segments") or [] if s.get("end", 0) > s.get("start", 0)]
    except Exception:
        return None, ""
    hyp = " ".join(s.get("text", "") for s in segs)
    if not segs or not words:
        return None, hyp
    bt, bs = [], []
    for k, s in enumerate(segs):
        for t in _wer_tokens(s.get("text", "").split()):
            bt.append(t); bs.append(k)
    norm = lambda x: _US_UK.get(x, x)
    sm = difflib.SequenceMatcher(a=[norm(_nt(w)) for w in words], b=bt, autojunk=False)
    seg_of = [None] * len(words)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                seg_of[i1 + k] = bs[j1 + k]
    known = [k for k, s in enumerate(seg_of) if s is not None]
    if not known:
        return None, hyp
    for k in range(len(words)):                            # unmatched words: split between the segments around them
        if seg_of[k] is None:
            p = max((x for x in known if x < k), default=None)
            q = min((x for x in known if x > k), default=None)
            seg_of[k] = seg_of[q] if p is None else seg_of[p] if q is None else (seg_of[p] if k - p <= q - k else seg_of[q])
    spans, a = [], 0
    for k in range(1, len(words) + 1):
        if k == len(words) or seg_of[k] != seg_of[a]:
            s = segs[seg_of[a]]
            spans.append([a, k, s["start"] - 0.15, s["end"] + 0.25])
            a = k
    return _force(path, words, lang, spans), hyp


# ------------------------------------------------------------------ the word checks: off a small graphics card
_QCM, _QCD = {}, {}


def _qc_cpu():
    """True when the word checks + the aligner must stay OFF the graphics card: the voice engine runs on an NVIDIA GPU with
    less than 6 GB. Measured 2026-10-21 on a 4 GB RTX 3050: the warm Chatterbox worker holds ~3.3 GB while it speaks and
    WhisperX ~0.9 GB; together they spilled into shared memory and a one-line test sentence ran for 20+ minutes.
    env RONA_VOICE_QC_DEVICE=cpu | gpu | auto (default)"""
    if "v" not in _QCD:
        want = (os.environ.get("RONA_VOICE_QC_DEVICE") or "auto").strip().lower()
        g = _nvidia()
        _QCD["v"] = want == "cpu" or (want != "gpu" and bool(g and g["vram_gb"] < 6 and (_j(ENGINE_JSON, {}) or {}).get("device") == "cuda"))
    return _QCD["v"]


def _free_main_gpu():
    """small GPU: this process's WhisperX models leave the graphics card before the voice engine loads (studio.transcribe
    loads them again by itself the next time it needs them)"""
    if not _qc_cpu() or "torch" not in sys.modules:
        return
    try:
        from studio import transcribe as T
        with T._LOCK:
            for d in (T._WX, T._AL):
                for k in [k for k in d if "cuda" in str(k)]:
                    d.pop(k, None)
        import gc, torch
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass


def _qc_asr():
    """the WhisperX model for the word checks: studio.transcribe's, or its own CPU copy on a small GPU"""
    from studio import transcribe as T
    if not _qc_cpu():
        return T.model(), T._device()[0]
    from studio.torchguard import before_torch; before_torch("the word check")
    import whisperx
    with T._LOCK:
        if "asr" not in _QCM:
            try:
                _QCM["asr"] = whisperx.load_model(T.MODEL, device="cpu", compute_type="int8", local_files_only=True)
            except Exception:
                _QCM["asr"] = whisperx.load_model(T.MODEL, device="cpu", compute_type="int8")
    return _QCM["asr"], "cpu"


def _qc_align(lang):
    """(align model, metadata, device) for the forced alignment: studio.transcribe's, or a CPU copy on a small GPU"""
    from studio import transcribe as T
    if not _qc_cpu():
        am, meta = T.align_model(lang)
        return am, meta, T._device()[0]
    from studio.torchguard import before_torch; before_torch("the word check")
    import whisperx
    with T._LOCK:
        if ("al", lang) not in _QCM:
            m = None
            if T._align_cached(lang):
                try:
                    m = whisperx.load_align_model(language_code=lang, device="cpu", model_cache_only=True)
                except Exception:
                    m = None
            _QCM[("al", lang)] = m or whisperx.load_align_model(language_code=lang, device="cpu")
    am, meta = _QCM[("al", lang)]
    return am, meta, "cpu"


# ------------------------------------------------------------------ synth
def _asr(path, lang, quick=False):
    """the words heard in a file: WhisperX, hash-cached, forced to the given language (short parts can be mis-detected);
    on a small GPU it runs on the CPU (see _qc_cpu). quick=True (the per-part word CHECK): on the CPU the wav2vec2 word
    times are skipped (segment times only) - the check needs the words and where speech ends, the forced alignment gives
    the real word times. A sample being added always gets real word times (its phrases are cut on them)."""
    from studio import transcribe as T
    cpu = _qc_cpu()
    if lang == "en" and not cpu:                           # told the language too (left to guess, WhisperX heard a short part
        return T.words(path, language=lang)["words"]       # full of Ugandan names as Swahili and the voice-over stopped, mw6iix8c)
    key = f"voices_{T.audio_hash(path)}_{T.MODEL}_{lang}_{('cpuq' if quick else 'cpu') if cpu else 'v1'}"
    cf = os.path.join(T._CDIR, key + ".json")
    d = _j(cf)
    if d:
        return d["words"]
    from studio.torchguard import before_torch; before_torch("the word check")
    import whisperx
    m, device = _qc_asr()
    a = whisperx.load_audio(path)
    with T._LOCK:
        res = m.transcribe(a, batch_size=16, language=lang)
        if not (cpu and quick):                            # quick CPU check: the words + where speech ends (segment times)
            try:
                am, meta, device = _qc_align(lang)
                res = whisperx.align(res["segments"], am, meta, a, device, return_char_alignments=False)
            except Exception:                              # no alignment model for this language: segment times only
                pass
    ws = [{"w": str(w["word"]).strip(), "s": float(round(w["start"], 2)), "e": float(round(w["end"], 2))}   # float(): numpy out of WhisperX (as transcribe.words)
          for seg in res["segments"] for w in seg.get("words", []) if "start" in w and "end" in w]
    if not ws:                                             # segment-level fallback: spread each segment over its words
        for seg in res["segments"]:
            toks = seg.get("text", "").split()
            for k, t in enumerate(toks):
                s = seg["start"] + (seg["end"] - seg["start"]) * k / max(1, len(toks))
                ws.append({"w": t, "s": float(round(s, 2)), "e": float(round(s + (seg["end"] - seg["start"]) / max(1, len(toks)), 2))})
    try:
        _w(cf, {"duration": ws[-1]["e"] if ws else 0.0, "words": ws, "language": lang})
    except Exception:
        pass
    return ws


def _detect_lang(path):
    """the language WhisperX hears in a sample (first 30 s), or None"""
    try:
        from studio.torchguard import before_torch; before_torch("the language check")
        import whisperx
        from studio import transcribe as T
        m, _ = _qc_asr()
        with T._LOCK:
            return m.detect_language(whisperx.load_audio(path)[:16000 * 30])
    except Exception:
        return None


def _trim(y, sr, top_db=40.0, lead=0.04, tail=0.09):
    import numpy as np
    fr = int(0.02 * sr); n = len(y) // fr
    if n < 3:
        return y, 0
    rms = np.sqrt((y[:n * fr].reshape(n, fr) ** 2).mean(1) + 1e-12)
    thr = np.percentile(rms, 95) * 10 ** (-top_db / 20)
    idx = np.where(rms > thr)[0]
    if not len(idx):
        return y, 0
    a = max(0, idx[0] * fr - int(lead * sr)); b = min(len(y), (idx[-1] + 1) * fr + int(tail * sr))
    seg = y[a:b].copy()
    fi, fo = min(len(seg), int(0.005 * sr)), min(len(seg), int(0.02 * sr))
    seg[:fi] *= np.linspace(0, 1, fi, dtype=np.float32); seg[len(seg) - fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    return seg, a


def _active_rms(y, sr):
    import numpy as np
    fr = int(0.02 * sr); n = len(y) // fr
    if n < 1:
        return 1e-4
    rms = np.sqrt((y[:n * fr].reshape(n, fr) ** 2).mean(1) + 1e-12)
    act = rms[rms > rms.max() * 0.1]
    return float(np.sqrt((act ** 2).mean())) if len(act) else 1e-4


def _voice_seed(v):
    """ONE seed per voice for every chunk (a new seed per chunk reset the pitch each time)"""
    return int(hashlib.sha1(v["id"].encode("utf-8")).hexdigest()[:6], 16) % 9000 + 100


def _ref_f0(v):
    """the sample's median pitch (stored at add time; older voices: measured once from prompt.wav and stored)"""
    f = (v.get("checks") or {}).get("f0_median")
    if f:
        return float(f)
    try:
        f = _f0_median(_read(os.path.join(LIB, v["id"], "prompt.wav"))[0], SR)
        if f:
            m = _j(os.path.join(LIB, v["id"], "meta.json"), {}) or {}
            m.setdefault("checks", {})["f0_median"] = f
            _w(os.path.join(LIB, v["id"], "meta.json"), m)
        return f
    except Exception:
        return None


def _retime(y, sr, times, breaks):
    """inside a chunk: the pause at every sentence / paragraph end (end of its last word -> start of the next word) becomes
    its planned length; only the QUIET part of the gap is replaced (5 ms fades), never a word or its decay"""
    import numpy as np
    if not times or not breaks:
        return y, times
    fr = max(1, int(0.01 * sr))
    peak = float(np.percentile(np.abs(y), 99.5)) if len(y) else 0.0
    thr = max(1e-4, peak * 0.03)                              # ~ -30 dB under the loud speech
    edits = []
    for wi, pause in breaks:
        if wi + 1 >= len(times):
            continue
        e, s2 = times[wi][1], times[wi + 1][0]
        a, b = int(e * sr), int(s2 * sr)
        if b - a < int(0.03 * sr):
            continue
        n = (b - a) // fr
        rms = np.sqrt((y[a:a + n * fr].reshape(n, fr) ** 2).mean(1) + 1e-12)
        best, cur = (0, 0), None
        for k, q in enumerate(rms < thr):
            if q:
                cur = k if cur is None else cur
                if k + 1 - cur > best[1] - best[0]:
                    best = (cur, k + 1)
            else:
                cur = None
        if best[1] - best[0] < 3:                             # under 30 ms of real quiet: leave it
            continue
        qa, qb = a + best[0] * fr, a + best[1] * fr
        keep = (qa - a + b - qb) / sr
        edits.append((qa, qb, max(0.02, pause - keep), wi))
    if not edits:
        return y, times
    fade = max(1, int(0.005 * sr))
    parts, pos, shifts = [], 0, []
    for qa, qb, ins, wi in edits:
        seg = y[pos:qa].copy()
        if pos and len(seg) > fade:
            seg[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
        if len(seg) > fade:
            seg[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
        parts += [seg, np.zeros(int(round(ins * sr)), dtype=np.float32)]
        shifts.append((wi, int(round(ins * sr)) / sr - (qb - qa) / sr))
        pos = qb
    seg = y[pos:].copy()
    if len(seg) > fade:
        seg[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
    parts.append(seg)
    out, new, d = np.concatenate(parts).astype(np.float32), [], 0.0
    si = 0
    for k, (s, e) in enumerate(times):
        while si < len(shifts) and shifts[si][0] < k:
            d += shifts[si][1]; si += 1
        new.append((round(s + d, 3), round(e + d, 3)))
    return out, new


def _atempo(y, sr, f, tmpd, tag):
    """slow a chunk down by f (< 1), pitch kept"""
    a, b = os.path.join(tmpd, f"at_{tag}_in.wav"), os.path.join(tmpd, f"at_{tag}_out.wav")
    _write(a, y, sr)
    _ff(["-i", a, "-af", f"atempo={f:.4f}", "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", b], "tempo")
    return _read(b)[0]


def _gen(v, eng, conds, c, lang, tmpd, seed, what, wait=None, short=False, on=None):
    """one chunk in the warm worker -> (wav path, load_s of this request, device, seconds spent waiting for the engine)"""
    cross = eng == "mtl" and lang != v["language"]
    job = {"engine": eng, "spec": ENGINES[eng], "conds": conds, "out_dir": tmpd, "language": lang,
           "cfg_weight": 0.0 if cross else 0.5, "exaggeration": 0.5, "temperature": TEMP,
           "chunks": [{"i": c["i"], "text": c["text"], "seed": seed}]}
    res = _WARM.request("synth", job, on=on, what=what, wait=wait, short=short)
    f = next((d["file"] for d in res if "chunk" in d), None)
    if not f:
        raise VoiceError(f"the voice engine returned no audio for part {c['i'] + 1}")
    load_s = next((d.get("load_s") or 0.0 for d in res if d.get("event") == "loaded"), 0.0)
    dev = next((d.get("device") for d in res if d.get("finished")), None)
    waited = sum(d.get("s") or 0.0 for d in res if d.get("event") == "waited")
    return f, load_s, dev, waited


def _check(f, c, lang, qc, ref_f0, tmpd, attempt):
    """trim a generated chunk and check it: words (WER), length (no babble after the text), pitch vs the sample"""
    import numpy as np
    y, sr = _read(f)
    seg, _ = _trim(y, sr)
    tf = os.path.join(tmpd, f"t_{c['i']}_{attempt}.wav"); _write(tf, seg, sr)
    ws = _asr(tf, lang, quick=True) if qc else []
    e = wer(c["text"].split(), [w["w"] for w in ws], lang) if qc else 0.0
    code = _code_miss(c["text"], [w["w"] for w in ws], lang) if qc and lang == "en" else ""
    dur_ok = len(seg) / sr < 1.5 + len(c["text"]) / 9.0
    f0 = _f0_median(seg, sr) if qc and ref_f0 else None
    dev = abs(12 * math.log2(f0 / ref_f0)) if f0 and ref_f0 else 0.0
    flags = [x for x, bad in (("words", e > 0.25 or bool(code)), ("length", not dur_ok), ("pitch", dev > PITCH_QC_ST)) if bad]
    return {"file": tf, "wer": e, "asr": ws, "dur_ok": dur_ok, "f0": f0, "pitch_dev": round(dev, 2), "flags": flags, "code": code,
            "key": (len(flags), 0 if dur_ok else 1, round(e, 3), dev)}


def _speech_rate(words, times, breaks):
    """letters per second of speaking (the planned pauses inside the chunk left out)"""
    if not times:
        return None
    letters = sum(len(w) for w in words)
    span = times[-1][1] - times[0][0]
    for wi, _ in breaks:
        if wi + 1 < len(times):
            span -= max(0.0, times[wi + 1][0] - times[wi][1])
    return letters / span if span > 0.5 else None


def _synth(text, voice_id, out_path, speed=1.0, language=None, engine="auto", progress=None, qc=True, log=print, timing=True,
           wait=None, short=False):
    """speak text with a saved voice -> out_path (.wav / .mp3) + the word times. Engine: Voicebox profile when Voicebox runs
    and can clone, else the local engine (.venv_voice), else a "run setup" message."""
    import numpy as np
    t0 = time.time()
    v = get(voice_id)
    lang = lang_code(language or v["language"])
    say_text = clean_text(text, lang)
    if not re.search(r"\w", say_text):
        raise VoiceError("there is nothing to say (the script is empty)")
    spoken, toks = speakable(say_text, lang)
    speed = max(0.7, min(1.4, float(speed or 1.0)))
    vb = vb_status() if engine in ("auto", "voicebox") else None
    st = engine_state()
    route = "voicebox" if vb and vb["clone"] and vb["generate"] and engine != "local" else ("local" if engine != "voicebox" else None)
    if route is None:
        raise VoiceError("Voicebox is not running (open the Voicebox app) - or use the local engine")
    if route == "local" and not st["ready"]:
        raise VoiceError(_setup_msg() + " - or open the Voicebox app")
    out_path = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmpd = tempfile.mkdtemp(prefix=".synth_", dir=os.path.join(LIB, v["id"]))
    wait = wait or (lambda pct, msg: _say(progress, 2, msg))
    retries, notes, load_s, waited, chunks, asr, e_all = 0, [], 0.0, 0.0, None, [], None
    try:
        if route == "voicebox":
            pid = vb_ensure_profile(v, log=log)
            raw = os.path.join(tmpd, "voicebox.wav")
            eng_label = vb_generate(pid, spoken, lang, raw, progress=progress)
            stitched, flat = raw, None
        else:
            eng = engine_for(lang)
            if not st["models"].get(eng):
                raise VoiceError("This script is not in English: the multilingual model is not downloaded yet. Run once: "
                                 f"python -m studio.voices setup --multilingual (about {ENGINES['mtl']['gb']} GB more)")
            _need_editor("soundfile", "librosa")
            chunks = make_chunks(spoken)
            vdir = os.path.join(LIB, v["id"])
            conds = os.path.join(vdir, f"conds_{eng}.pt")
            _free_main_gpu()                               # small GPU: only the voice model on it while it speaks
            if not os.path.exists(conds):
                _say(progress, 2, "Learning your voice for this language (one time)")
                _prepare(v, eng, wait=wait)
            seed0, ref_f0 = _voice_seed(v), (_ref_f0(v) if qc else None)
            n = len(chunks)
            _say(progress, 2, f"Loading the voice engine ({n} part{'s' if n > 1 else ''})")
            best, dev = {}, "?"
            p_gen = 70 if qc else 86
            todo = list(chunks)
            for attempt in range(3):                       # QC: every chunk is checked, the bad ones are re-made (new seed)
                for k, c in enumerate(todo):
                    what = (f"the test sentence of '{v['name']}'" if short else
                            f"the voice-over in '{v['name']}' (part {c['i'] + 1}/{n})")
                    f, ls, d, wt = _gen(v, eng, conds, c, lang, tmpd, seed0 + 1000 * attempt, what, wait=wait, short=short)
                    load_s += ls or 0.0; waited += wt; dev = d or dev
                    tk = _check(f, c, lang, qc, ref_f0, tmpd, attempt)
                    if c["i"] not in best or tk["key"] < best[c["i"]]["key"]:
                        best[c["i"]] = tk
                    if attempt == 0:
                        _say(progress, 3 + (p_gen - 3) * (k + 1) / n, f"Speaking {k + 1}/{n} ({dev})")
                bad = [c for c in todo if qc and best[c["i"]]["flags"] and len(c["text"].split()) >= 3]
                if not bad or attempt == 2:
                    break
                retries += len(bad)
                why = sorted({x for c in bad for x in best[c["i"]]["flags"]})
                _say(progress, 72 + attempt * 6, f"Re-doing {len(bad)} part(s) ({', '.join(why)} not right)")
                todo = bad
            for c in chunks:
                if best[c["i"]]["flags"]:
                    notes.append(f"part {c['i'] + 1}: still {', '.join(best[c['i']]['flags'])} after 3 tries"
                                 + (f" ({best[c['i']]['code']})" if best[c["i"]].get("code") else ""))
            eng_label = f"Chatterbox {'Turbo' if eng == 'turbo' else 'Multilingual'} ({dev})"
            _say(progress, 86, "Word times (aligning the script's words)" if timing else "Joining the parts")
            ys, tms, offs = [], [], 0
            for c in chunks:                               # word times: FORCED alignment of the script's words per chunk
                tk = best[c["i"]]
                y, sr = _read(tk["file"])
                words_c = _aw_text(c["text"])
                tm = None
                if timing:
                    tm = _force(tk["file"], words_c, lang)
                    why = _timing_bad(tm, len(y) / sr)
                    if why == "end" and tk["asr"] and tk["asr"][-1]["e"] <= tm[-1][1] + 0.3:
                        cut = int(min(len(y), (tm[-1][1] + 0.15) * sr))          # sound after the last word: not speech, cut it
                        y = y[:cut].copy()
                        fo = min(len(y), int(0.02 * sr))
                        y[len(y) - fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
                        why = _timing_bad(tm, len(y) / sr)
                    if why:                                # re-align sentence by sentence (windows from the sentence gaps)
                        alt = _realign(tk["file"], words_c, c["groups"], lang, len(y) / sr)
                        if alt and _tscore(alt, len(y) / sr) < _tscore(tm, len(y) / sr):
                            tm = alt
                        if _timing_bad(tm, len(y) / sr):
                            notes.append(f"part {c['i'] + 1}: word times uncertain ({_timing_bad(tm, len(y) / sr)})")
                    if tm is None:                         # no aligner for this language: the transcript's times
                        tm = [(w["s"], w["e"]) for w in align(" ".join(words_c), tk["asr"])] if tk["asr"] else None
                        if tm is not None and len(tm) != len(words_c):
                            tm = None
                    if tm:
                        y, tm = _retime(y, sr, tm, c["breaks"])
                ys.append(y); tms.append(tm)
                asr += [{"w": w["w"], "s": w["s"], "e": w["e"], "chunk": c["i"]} for w in tk["asr"]]
            if timing and len(chunks) >= 3:                # a part still read > 20 % faster than its neighbours: slow it down
                rates = [_speech_rate(_aw_text(c["text"]), tm, c["breaks"]) if tm else None for c, tm in zip(chunks, tms)]
                for k, c in enumerate(chunks):
                    nb = [r for j, r in enumerate(rates) if r and j != k and abs(j - k) <= 2] or [r for j, r in enumerate(rates) if r and j != k]
                    ref = _median(nb)
                    if rates[k] and ref and rates[k] > 1.2 * ref:
                        f = max(0.8, min(1.0, 1.08 * ref / rates[k]))
                        if f < 0.97:
                            ys[k] = _atempo(ys[k], SR, f, tmpd, c["i"])
                            tms[k] = [(round(s / f, 3), round(e / f, 3)) for s, e in tms[k]]
                            notes.append(f"part {c['i'] + 1}: read {rates[k] / ref:.0%} of its neighbours' speed - slowed x{f:.2f}")
            _say(progress, 90, "Joining the parts")
            rms = [_active_rms(y, SR) for y in ys]
            target = float(np.median(rms))
            parts, flat, at = [], [], 0.0
            for k, (c, y, tm) in enumerate(zip(chunks, ys, tms)):
                if k:
                    P = chunks[k - 1]["pause"]
                    if tms[k - 1] and tm:                  # word end -> next word start = the planned pause
                        ins = max(0.03, P - (len(ys[k - 1]) / SR - tms[k - 1][-1][1]) - tm[0][0])
                    else:
                        ins = P
                    parts.append(np.zeros(int(round(ins * SR)), dtype=np.float32)); at += int(round(ins * SR)) / SR
                g = min(2.0, max(0.5, target / max(rms[k], 1e-5)))                  # +-6 dB loudness match
                parts.append(y * g)
                if tm:
                    flat += [(s + at, e + at) for s, e in tm]
                at += len(y) / SR
            if not timing or any(tm is None for tm in tms):
                flat = None
            stitched = os.path.join(tmpd, "stitched.wav")
            _write(stitched, np.concatenate(parts).astype(np.float32), SR)
            ws_n = [len(c["text"].split()) for c in chunks]
            if qc:
                e_all = sum(best[c["i"]]["wer"] * w for c, w in zip(chunks, ws_n)) / max(1, sum(ws_n))
        _say(progress, 92, "Loudness, speed and the AI-voice tag")
        pre = f"atempo={speed:.3f}" if abs(speed - 1.0) > 0.005 else None
        ext = os.path.splitext(out_path)[1].lower()
        enc = {".mp3": ["-c:a", "libmp3lame", "-q:a", "2"], ".m4a": ["-c:a", "aac", "-b:a", "192k"]}.get(ext, ["-c:a", "pcm_s16le"])
        _loudnorm(stitched, out_path, i_lufs=-16.0, tp=-2.0 if ext in (".mp3", ".m4a") else -1.5, pre=pre, extra=["-ar", "48000", "-ac", "1"] + enc,
                  meta={"comment": f"AI voice: {v['name']}", "title": f"AI voice: {v['name']}"})
        dur = _dur(out_path)
        words = []
        if timing and route == "voicebox":                 # Voicebox: speech segments give the windows, the aligner the times
            _say(progress, 95, "Word times (aligning the script's words)")
            aw = _aw_text(spoken)
            flat, hyp = _long_align(out_path, aw, lang) if len(aw) == sum(t["n"] for t in toks) else (None, "")
            e_all = wer(spoken.split(), hyp.split(), lang) if hyp.strip() else None
            if flat is None:
                asr = _asr(out_path, lang)
                words = align(say_text, asr)
                notes.append("word times from the transcript (the aligner could not place the script)")
            speed_div = 1.0
        else:
            speed_div = speed
        if timing and flat is not None and not words:
            if len(flat) == sum(t["n"] for t in toks):     # spoken words -> the script's own tokens (e.g. "120", "$5")
                idx = 0
                for t in toks:
                    if t["n"]:
                        s, e = flat[idx][0], flat[idx + t["n"] - 1][1]
                        idx += t["n"]
                    else:
                        s = e = flat[idx - 1][1] if idx else 0.0
                    words.append({"w": t["w"], "s": round(s / speed_div, 3), "e": round(max(e, s + 0.02) / speed_div, 3)})
            else:
                notes.append("word mapping fell back to the transcript")
                words = align(say_text, [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in asr])
        if timing and words and not short and dur > 60:      # a long voice-over: a silence the voice left mid-sentence is cut
            words, asr, holes = close_holes(out_path, words, asr, log=log)
            if holes:
                dur = _dur(out_path)
                notes.append(f"closed {len(holes)} long silence(s) the voice left mid-sentence (a voice glitch, not a pause)")
        took = time.time() - t0
        if route == "local" and dur >= 20 and not short:
            busy_s = took - load_s - waited                 # computing only: model loading and waiting for another job left out
            _record_speed(gen_rtf=busy_s / dur if busy_s > 0 else None, load_s=load_s or None, eng=eng)
        v = get(v["id"]); v["uses"] = v.get("uses", 0) + 1; v["last_used"] = _now()
        _w(os.path.join(LIB, v["id"], "meta.json"), v)
        for nt in notes:
            log(f"[voices] note: {nt}")
        _say(progress, 100, f"Done: {dur:.0f} s of voice")
        return {"audio": out_path, "duration": round(dur, 3), "words": words, "asr_words": asr,
                "wer": None if e_all is None else round(e_all, 4),
                "engine": f"{eng_label} - my voice '{v['name']}'", "voice": v["name"], "voice_id": v["id"], "language": lang,
                "chunks": len(chunks) if chunks else None, "retried_chunks": retries, "seconds": round(took, 1), "load_s": round(load_s, 1), "waited_s": round(waited, 1),
                "s_per_min": round(took / max(1e-6, dur / 60), 1), "label": f"AI voice: {v['name']}", "notes": notes}
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)


def synth(text, voice_id, out_path, speed=1.0, language=None, engine="auto", progress=None, qc=True, log=print, timing=True,
          wait=None, short=False):
    """speak text with a saved voice (clone:<id> / id / name) -> out_path (.wav / .mp3). The GPU is shared through the warm
    worker (one request at a time per process, one engine per PC). Returns {"audio", "duration", "words": [{"w", "s", "e"}]
    (the script's words as written), "asr_words", "wer", "engine", "label", "notes", ...}
    "fish:<model id>" (a voice of the member's own Fish Audio account) or engine="fish" (one of My voices with its Fish copy)
    = the online Fish Audio engine (studio/voice_fish.py: parts made in parallel, same word times / tag / loudness)."""
    if str(voice_id or "").strip().startswith("ai33:"):     # an ai33 library voice (online, studio/voice_ai33.py)
        from studio import voice_ai33 as AI33
        return AI33.synth(text, voice_id, out_path, speed=speed, language=language, progress=progress, log=log, timing=timing)
    if str(voice_id or "").strip().startswith("fish:") or engine == "fish":
        from studio import voice_fish as FISH
        return FISH.synth(text, voice_id, out_path, speed=speed, language=language, progress=progress, log=log, timing=timing, qc=qc)
    v = get(voice_id)
    with _busy(v["id"]), (_WARM.holding() if not short else contextlib.nullcontext()):
        return _synth(text, v["id"], out_path, speed=speed, language=language, engine=engine, progress=progress, qc=qc, log=log,
                      timing=timing, wait=wait, short=short)


PREVIEW_TEXT = {"en": "Hi, this is my cloned voice. Every script I write can now be read in my own voice.",
                "fr": "Bonjour, voici ma voix clonée. Chaque script peut maintenant être lu avec ma voix.",
                "es": "Hola, esta es mi voz clonada. Cada guion se puede leer ahora con mi propia voz.",
                "de": "Hallo, das ist meine geklonte Stimme. Jedes Skript kann jetzt mit meiner Stimme gelesen werden."}


def preview(voice_id, text=None, wait=None):
    """a short test sentence in the voice (cached per text; the default one is made right after the voice is added) -> wav.
    Short path: no checks, no word times, and it goes before the next part of a running voice-over."""
    v = get(voice_id)
    text = ((text or "").strip() or PREVIEW_TEXT.get(v["language"], "Hello, this is my cloned voice."))[:300]
    out = os.path.join(LIB, v["id"], f"preview_{hashlib.md5(text.encode('utf-8')).hexdigest()[:10]}.wav")
    if not os.path.exists(out):
        synth(text, v["id"], out + ".part.wav", qc=False, timing=False, short=True, wait=wait, log=lambda s: None)
        os.replace(out + ".part.wav", out)
    return out


# ------------------------------------------------------------------ the free voices (edge-tts): every word, or a clear error
# Bug mwobt28v (2026-11-20): ONE edge-tts request for a whole 1,600-word script came back with ~5 of its ~9.5 minutes - cut
# mid-script twice, no error, and "voice.mp3 ready" - and a later try hung 10+ minutes on one piece. The free service can end a
# long stream early without a word. Now a script is spoken in parts (edge_parts: <= EDGE_PART_CHARS, cut at line / sentence
# ends), each part under a time limit and checked against its own word marks (_edge_check: the WordBoundary events - measured
# 2026-11-20 on English, British +6%, French, Spanish and Chinese voices: a complete part's marks cover 100% of its words and
# end on its last one); a part cut short, refused or hung is asked again (EDGE_TRIES), then the parts are joined, each part's
# trailing silence kept to EDGE_TAIL. Never a partial voice.mp3: a part still short after EDGE_TRIES requests is a VoiceError
# naming it, and the parts already spoken stay in <out>.parts/ for Resume. 2026-11-22: the engines timed on every word
# (studio.threed voice: 3D shorts, 3D Doc Studio, Stickman Studio) use the same parts through edge_timed, joined to the sample.
EDGE_PART_CHARS = 900          # one request: ~150 words, about a minute of voice
EDGE_PART_TIMEOUT = 90         # s per request (the shorts' single request: per EDGE_PART_CHARS of its text)
EDGE_TRIES = 6                 # a part cut short, refused or hung is asked again: 6 requests at most
EDGE_MAX_WPS = 4.5             # words / s at speed 1: the free voices speak 2.3-3.0 - faster = audio missing (a part with no marks)
EDGE_TAIL = 0.45               # s of silence kept after a part's last word at each join (the service adds ~0.85 s)


def _wnorm(s):
    return re.sub(r"\W+", "", str(s).lower())


def edge_parts(text, limit=EDGE_PART_CHARS):
    """a free-voice script -> its parts of <= limit characters: whole lines packed together; a longer line cut at sentence ends
    (. ! ? …, the Hindi danda । and double danda ॥, the Arabic / Urdu full stop ۔ and question mark ؟ - each followed by a
    space - and 。！？), a longer sentence at spaces, a run with no space at the limit. Nothing dropped or reordered: the
    parts hold the script's characters exactly, whitespace apart."""
    pieces = []                                              # (piece, its joiner inside a part: a new line or a space)
    for line in str(text or "").split("\n"):
        line = " ".join(line.split())
        if not line:
            continue
        sents = [line] if len(line) <= limit else [s.strip() for s in re.split(r"(?<=[.!?…।॥۔؟])\s+|(?<=[。！？])", line) if s.strip()]
        for n, s in enumerate(sents):
            runs, cur = [], ""
            for w in ([s] if len(s) <= limit else s.split(" ")):
                while len(w) > limit:                        # a run with no space and no sentence end: cut at the limit
                    if cur:
                        runs.append(cur)
                        cur = ""
                    runs.append(w[:limit])
                    w = w[limit:]
                if cur and len(cur) + 1 + len(w) > limit:
                    runs.append(cur)
                    cur = w
                else:
                    cur = f"{cur} {w}" if cur else w
            if cur:
                runs.append(cur)
            pieces += [(r, "\n" if n == 0 and m == 0 else " ") for m, r in enumerate(runs)]
    parts = []
    for p, j in pieces:
        if parts and len(parts[-1]) + len(j) + len(p) <= limit:
            parts[-1] += j + p
        else:
            parts.append(p)
    return parts


def _edge_check(text, marks, dur, speed=1.0):
    """did the free voice speak ALL of `text`? marks = its word marks [(start s, end s, word)], dur = its audio's length in s
    -> "" when complete, else why not (plain words, for the log and the error)"""
    if dur < 0.3:
        return "no audio came back"
    if marks:                                                # (measured on 10 real texts: cov 1.000, the text ends on the last mark)
        nt = _wnorm(text)
        cov = sum(len(_wnorm(m[2])) for m in marks) / max(1, len(nt))
        last = next((_wnorm(m[2]) for m in reversed(marks) if _wnorm(m[2])), "")
        if cov < 0.97 or not (nt.endswith(last) or cov >= 0.995):   # 0.995: a last word the service spells its own way (AT&amp;T)
            return f"it stopped after \"{marks[-1][2]}\" ({min(cov, 1.0) * 100:.0f}% of the words)"
        if dur < marks[-1][1] - 0.05:
            return f"its audio stops at {dur:.1f} s, before its last word ({marks[-1][1]:.1f} s)"
        return ""
    n = sum(1 for t in str(text).split() if re.search(r"\w", t))
    if n >= 8 and n / dur > EDGE_MAX_WPS * max(float(speed or 1.0), 0.5):
        return f"{dur:.0f} s of voice for {n} words"
    return ""


async def _edge_stream(edge_tts, text, voice, rate):
    """one free-voice request -> (its mp3 bytes, its word marks [(start s, end s, word)])"""
    c = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    audio, marks = bytearray(), []
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            marks.append((ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7, ch["text"]))
    return bytes(audio), marks


def _edge_pause(k):
    time.sleep(min(2 * (k + 1), 10))                         # 2, 4, 6, 8, 10 s between the requests of one part


def _edge_ask(edge_tts, text, voice, rate, mp3, speed=1.0, timeout=None):
    """one checked request -> (marks, dur, why), its audio written to mp3; why = "" when the voice spoke all of `text`.
    timeout None = EDGE_PART_TIMEOUT"""
    import asyncio
    timeout = EDGE_PART_TIMEOUT if timeout is None else timeout
    try:
        audio, marks = asyncio.run(asyncio.wait_for(_edge_stream(edge_tts, text, voice, rate), timeout))
    except Exception as e:                                   # refused, no audio, no internet - or hung (asyncio's TimeoutError)
        if isinstance(e, (asyncio.TimeoutError, TimeoutError)):
            return [], 0.0, f"no answer in {timeout:.0f} s"
        return [], 0.0, f"{type(e).__name__}: {str(e)[:80]}".rstrip(": ")
    with open(mp3, "wb") as f:
        f.write(audio)
    dur = _dur(mp3) if audio else 0.0
    return marks, dur, _edge_check(text, marks, dur, speed)


def _edge_part(edge_tts, text, voice, rate, speed, mp3, i=0, n=1, progress=None, timed=False):
    """part i (0-based) of n, asked until the free voice speaks all of it (_edge_ask: under its time limit, checked against its
    own word marks; EDGE_TRIES requests at most, _edge_pause between them) -> (marks, dur, note), its audio in mp3; note = ""
    when the first answer was whole, else what was wrong with it (the page's log). timed: an answer without word marks is not
    used either (edge_timed: the 3D / stickman pictures are timed on every word). EDGE_TRIES bad answers: a VoiceError naming
    the part (and no mp3) - never a part cut short"""
    whys = []
    for k in range(EDGE_TRIES):
        _say(progress, 10 + int(78 * i / n), f"Free neural voice {voice}: part {i + 1} of {n}" + (f" (asked again: {whys[-1]})" if whys else ""))
        marks, dur, why = _edge_ask(edge_tts, text, voice, rate, mp3 + ".tmp", speed)
        if not why and timed and not marks and re.search(r"\w", text):
            why = "no word times came back"
        if not why:
            sync_retry(os.replace, mp3 + ".tmp", mp3)
            return marks, dur, (f"free voice part {i + 1} of {n}: {whys[0]} - asked again, complete on request {len(whys) + 1}"
                                if whys else "")
        whys.append(why)
        if k < EDGE_TRIES - 1:
            _edge_pause(k)
    if os.path.exists(mp3 + ".tmp"):
        sync_retry(os.remove, mp3 + ".tmp", fatal=False)
    raise VoiceError(f"the free voice service cut part {i + 1} of {n} short {EDGE_TRIES} times (last: {whys[-1]}) - check the "
                     f"internet" + (f"; the {i} part(s) before it are kept" if i else ""))


def _edge_spoken(edge_tts, parts, voice, rate, speed, keep, progress=None, timed=False):
    """the parts of a script (edge_parts) spoken one by one (_edge_part) into keep/ - a part spoken + checked there by an
    earlier try is used again, so a Resume asks only for the rest -> ([(its mp3, its record)], notes on the parts asked
    again). A record: {"ok", "out" (where a join cuts it: EDGE_TAIL after its last word), "spoken" (words in its marks), "chars",
    "marks" [[start s, end s, word]] (its own timeline)}. timed: a kept part is used again only with its word marks"""
    os.makedirs(keep, exist_ok=True)
    done, notes = [], []
    for i, p in enumerate(parts):
        key = hashlib.sha1(f"{voice}|{rate}|{p}".encode("utf-8")).hexdigest()[:12]
        f = os.path.join(keep, f"{i + 1:03d}-{key}.mp3")
        m = _j(f + ".json")
        if not (isinstance(m, dict) and m.get("ok") and os.path.exists(f) and (m.get("marks") or not timed)):
            marks, dur, note = _edge_part(edge_tts, p, voice, rate, speed, f, i, len(parts), progress, timed)
            m = {"ok": True, "out": round(min(dur, marks[-1][1] + EDGE_TAIL), 3) if marks else None,
                 "spoken": sum(len(x[2].split()) for x in marks), "chars": len(p), "marks": [list(x) for x in marks]}
            _w(f + ".json", m)
            if note:
                notes.append(note)
        done.append((f, m))
    return done, notes


def _edge_total(text, done, total=None, speed=1.0):
    """the spoken parts of a whole script: a VoiceError when they do not hold its words (every part with word marks: under 90%
    of its words in them; a part without: more words a second than a voice speaks for `total`, the joined length in s)"""
    n, spoken = sum(1 for t in text.split() if re.search(r"\w", t)), sum(int(m.get("spoken") or 0) for _, m in done)
    marked = all(m.get("spoken") for _, m in done)
    if marked and spoken < 0.9 * n:
        raise VoiceError(f"the free voice spoke {spoken} of the script's {n} words")
    if not marked and total is not None and n >= 30 and n / max(total, 0.1) > EDGE_MAX_WPS * max(float(speed or 1.0), 0.5):
        raise VoiceError(f"the free voice gave {total:.0f} s of voice for {n} words - part of it is missing")


def _edge_long(edge_tts, text, voice, rate, speed, dst, keep, progress=None):
    """a whole script in checked parts (edge_parts) -> dst (wav: the parts joined, each one's trailing silence kept to
    EDGE_TAIL). keep = the folder of the parts spoken + checked so far (a Resume reuses them; the caller removes it once the
    voice-over is finished). Returns notes on the parts that had to be asked again. A VoiceError, never a partial file."""
    parts = edge_parts(text)
    if not parts:
        raise VoiceError("the script has no words to speak")
    done, notes = _edge_spoken(edge_tts, parts, voice, rate, speed, keep, progress)
    lst = os.path.join(keep, "parts.txt")
    with open(lst, "w", encoding="utf-8") as fh:
        fh.write("".join(f"file '{os.path.basename(f)}'\n" + (f"outpoint {m['out']}\n" if m.get("out") else "") for f, m in done))
    _ff(["-f", "concat", "-safe", "0", "-i", lst, "-ac", "1", "-c:a", "pcm_s16le", dst], "joining the free voice's parts")
    _edge_total(text, done, _dur(dst), speed)
    return notes


EDGE_SR = 24000                # Hz: the free voices' own rate (24 kHz mono mp3) - edge_timed decodes and joins its parts at it


def _pcm16(path, sr=EDGE_SR):
    """an audio file -> its samples as 16-bit mono PCM bytes at sr (decoded by ffmpeg)"""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(sr),
                        "pipe:1"], capture_output=True)
    if p.returncode:
        raise VoiceError(f"reading {os.path.basename(path)} failed: {p.stderr.decode('utf-8', 'replace').strip()[-300:]}")
    return p.stdout


def _edge_join_timed(done, dst, sr=EDGE_SR):
    """the spoken parts [(mp3, record)] -> dst (mp3) + every part's word marks on dst's own timeline [(start s, end s, word)].
    Each part is decoded and cut at its "out" TO THE SAMPLE (the last part kept whole: the voice ends as one answer did), so a
    part starts exactly where the samples before it end and its marks move by exactly that much: continuous, in order, no
    drift over 15 parts (the concat demuxer of _edge_long cuts at whole mp3 frames, up to 24 ms a part - fine for a voice
    nothing is timed on, not for word times)"""
    import wave
    pcm, marks = bytearray(), []
    for k, (f, m) in enumerate(done):
        a = _pcm16(f, sr)
        n = len(a) // 2
        if m.get("out") and k < len(done) - 1:
            n = min(n, int(round(float(m["out"]) * sr)))
        at = len(pcm) // 2 / sr                                # where this part starts: the samples before it
        marks += [(float(s) + at, float(e) + at, w) for s, e, w in m.get("marks") or []]
        pcm += a[:2 * n]
    wav = dst + ".wav"
    with wave.open(wav, "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(sr)
        fh.writeframes(bytes(pcm))
    _ff(["-i", wav, "-c:a", "libmp3lame", "-b:a", "96k", dst], "joining the free voice's parts")
    sync_retry(os.remove, wav, fatal=False)
    return marks


def edge_timed(text, voice, rate, out_mp3, progress=None):
    """the free voice WITH every word's time, for the engines that time their pictures on the spoken words (studio.threed
    `voice`: 3D shorts, 3D Doc Studio, Stickman Studio) -> (marks [(start s, end s, word)] on out_mp3's own timeline, notes on
    the parts asked again). 2026-11-22 (bug mwobt28v, its third path): those engines sent a whole 8-15 min script in ONE
    request with no time limit and no check. Now a text that fits in one part (edge_parts: a 3D short's scene) is ONE request,
    its mp3 exactly as the service sent it - timed out, checked against its word marks and asked again like a shorts voice; a
    longer text is spoken in parts like speak()'s (_edge_spoken: checked, asked again, kept in <out_mp3>.parts/ until the
    voice-over is whole - a new try asks only for the rest) and joined to the sample (_edge_join_timed), so the word times run
    on across the parts. Every word, or a VoiceError naming the part - never a voice-over shorter than its text."""
    _need_editor("edge_tts")
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import edge_tts
    try:
        spd = rate_speed(rate) or 1.0
    except VoiceError:
        spd = 1.0
    parts = edge_parts(text)
    if not parts:
        raise VoiceError("the script has no words to speak")
    if len(parts) == 1:                                       # one part: the text as it is, in one request (as always)
        marks, _, note = _edge_part(edge_tts, text, voice, rate, spd, out_mp3, progress=progress, timed=True)
        return marks, [note] if note else []
    keep = out_mp3 + ".parts"
    done, notes = _edge_spoken(edge_tts, parts, voice, rate, spd, keep, progress, timed=True)
    _edge_total(text, done)                                   # (every part has its word marks here)
    _say(progress, 90, f"Joining the {len(parts)} parts")
    joined = os.path.join(keep, "joined.mp3")
    marks = _edge_join_timed(done, joined)
    sync_retry(os.replace, joined, out_mp3)
    shutil.rmtree(keep, ignore_errors=True)                   # the voice-over is whole: its parts are not needed for a new try
    return marks, notes


def speak(text, voice, out_path, language=None, speed=1.0, progress=None):
    """one entry point for the picker values: "clone:<id>" (my voice), "voicebox:<id>" of one of My voices (same voice, via
    synth: tagged + word times), an edge-tts name (free neural voice: -16 LUFS + the AI-voice tag) -> out_path.
    Returns {"engine", "audio", "duration", "words"?, "label"}. Other Voicebox profiles stay in the callers' Voicebox paths."""
    v = str(voice or "").strip()
    if v.startswith(("clone:", "fish:", "ai33:")):          # fish:<model id> = Fish Audio, ai33:<voice id> = ai33 (online)
        return synth(text, v, out_path, speed=speed, language=language, progress=progress)
    if v.startswith("voicebox:") and voice_for_profile(v[9:]):
        return synth(text, voice_for_profile(v[9:])["id"], out_path, speed=speed, language=language, progress=progress, engine="voicebox")
    if not EDGE_RE.match(v):
        raise VoiceError(f"unknown voice '{v}'")
    _need_editor("edge_tts")
    try:
        import truststore; truststore.inject_into_ssl()
    except Exception:
        pass
    import edge_tts
    tmp, keep = out_path + ".edge.wav", out_path + ".parts"
    _say(progress, 10, f"Free neural voice {v}")
    rate = f"{int(round((speed - 1) * 100)):+d}%"
    txt = clean_text(text, v.split("-")[0].lower())         # '%' / '&' are spelled out in English only
    notes = _edge_long(edge_tts, txt, v, rate, speed, tmp, keep, progress)   # in checked parts: every word, or a VoiceError
    label = f"AI voice: {v} (edge-tts)"
    _say(progress, 90, "Loudness and the AI-voice tag")
    finish_audio(tmp, out_path, label)
    sync_retry(os.remove, tmp, fatal=False)                 # (<out>.edge.wav: OneDrive may still hold it - bug 2026-11-12)
    shutil.rmtree(keep, ignore_errors=True)                 # the voice-over is whole: its parts are not needed for a Resume
    return {"engine": f"edge-tts ({v})", "audio": out_path, "duration": _dur(out_path), "label": label,
            **({"notes": notes} if notes else {})}


def words_lang(words, language):
    """the language a voice-over's words.json records -> its code, or "" (none: studio.vlang reads the words). 2026-11-16 (the
    review of bug mwf3kh6m): speak / synth's "language" is the one the voice was told - with no script language given (the page's
    voice-over, a Script Reaper script with none) the voice's own tag (a clone's, Fish's My-voices language): a French script read
    by an 'en'-tagged Fish voice wrote "en", an English one read by a French-tagged clone "fr", and vlang trusts that key over the
    words. It is kept only when the words agree (vlang: the same language, or "" - not English - for a non-English tag) or are
    too few to tell (vlang.MIN_WORDS)"""
    from studio import vlang as VL
    lw = VL.code(language)
    if not lw or len(words or ()) < VL.MIN_WORDS:
        return lw
    heard = VL.video_lang({"words": list(words)})
    return lw if heard == lw or (heard == "" and lw != "en") else ""


# ------------------------------------------------------------------ the shorts engines' voice-over (ONE path for every voice)
SHORTS_RATE = "+6%"                          # the shorts engines' edge-tts default (fact shorts); a cloned voice keeps its own pace
SHORTS_WPS = (2.5, 3.9)                      # the shorts pace band (commentary 2.5-3.5: studio.shorts voice_checks prints the exact one)


def rate_speed(rate):
    """an edge-tts rate ("+6%", "-4%") -> the synth speed (1.06, 0.96); None / "" -> None"""
    if rate in (None, ""):
        return None
    m = re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?)\s*%\s*", str(rate))
    if not m:
        raise VoiceError(f"a rate looks like +6% or -4% (got {rate!r})")
    return round(1 + float(m.group(1)) / 100, 3)


def _edge_words(text, name, rate, raw):
    """edge-tts with WordBoundary events -> raw mp3 + [{"w", "s", "e"}] carrying the script's punctuation (the path
    studio.shorts `voice` always used, moved here so every shorts engine shares it). 2026-11-20 (bug mwobt28v): each request
    is timed out and checked like a long voice-over's parts (_edge_check) - a stream the service ended early is asked again"""
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import edge_tts
    try:
        spd = rate_speed(rate) or 1.0
    except VoiceError:
        spd = 1.0
    wait = EDGE_PART_TIMEOUT * max(1.0, len(text) / EDGE_PART_CHARS)
    for k in range(EDGE_TRIES):          # the free TTS service drops a request now and then (NoAudioReceived) or ends it early unsaid
        bounds, _, why = _edge_ask(edge_tts, text, name, rate, raw, spd, timeout=wait)
        if not why:
            break
        if k == EDGE_TRIES - 1:
            raise VoiceError(f"edge-tts failed {EDGE_TRIES} times ({why}) - check the internet / the voice name {name}")
        print(f"[shorts] edge-tts: {why} - asking again"); _edge_pause(k)
    # give the boundary words back their punctuation from the script (captions + sentence colours need it)
    toks = text.split(); ti, rem, words = 0, "", []
    norm = lambda s: re.sub(r"[^\w]", "", s.lower())
    split = []
    for s, e, bt in bounds:                                       # "In 1971" comes as one boundary: one caption word each
        parts = bt.split()
        if len(parts) > 1:
            tot = sum(len(p) for p in parts); a = s
            for p in parts:
                b = a + (e - s) * len(p) / tot; split.append((a, b, p)); a = b
        else:
            split.append((s, e, bt))
    for s, e, bt in split:
        w = {"w": bt, "s": round(s, 3), "e": round(e, 3)}
        if not rem and ti < len(toks):
            rem = norm(toks[ti])
        nb = norm(bt)
        if nb and rem.startswith(nb):
            rem = rem[len(nb):]
            if not rem:
                w["w"] = bt + re.sub(r"^.*?([.,!?;:]*)[\"')\]]*$", r"\1", toks[ti]); ti += 1
        else:                                                     # resync on the next token that starts with this word
            for j in range(ti, min(ti + 4, len(toks))):
                if norm(toks[j]).startswith(nb):
                    ti = j; rem = norm(toks[j])[len(nb):]
                    if not rem:
                        w["w"] = bt + re.sub(r"^.*?([.,!?;:]*)[\"')\]]*$", r"\1", toks[ti]); ti += 1
                    break
        words.append(w)
    return words


def _tighten_to(raw, words, out_path, max_pause, label):
    """the shorts pass: every pause > max_pause cut down to ~2 x pad (pad = min(0.12, max_pause / 2)), the first word at
    <= 0.15 s -> out_path (48 kHz, 192k mp3, the "AI voice: ..." tag kept) + the words on the new timeline"""
    from studio.clipper import tighten, remap
    total = _dur(raw)
    mp = float(max_pause or 0.35)
    pieces = tighten(words, 0.0, total, gap=mp, pad=min(0.12, mp / 2)) or [(0.0, total)]
    pieces[0] = (max(0.0, pieces[0][0] - 0.02), pieces[0][1])
    words2, _ = remap(words, pieces)
    fl = "".join(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS[p{i}];" for i, (a, b) in enumerate(pieces))
    fl += "".join(f"[p{i}]" for i in range(len(pieces))) + f"concat=n={len(pieces)}:v=0:a=1[o]"
    _ff(["-i", raw, "-filter_complex", fl, "-map", "[o]", "-ar", "48000", "-b:a", "192k",
         "-metadata", f"comment={label}", "-metadata", f"title={label}", out_path], "the pause tightening")
    return words2


def _vb_profile(pid):
    """a Voicebox profile -> (name, its own default engine, its language) (None when Voicebox does not say): a profile made in
    Voicebox keeps the engine it was made for, like the Style catalog's /v1/audio/speech route that lets Voicebox choose"""
    try:
        r = _rq().get(f"{VB}/profiles/{pid}", timeout=5)
        d = (r.json() or {}) if r.ok else {}
    except Exception:
        d = {}
    return (d.get("name") or str(pid)), (d.get("default_engine") or None), (d.get("language") or None)


def _clamp_speed(spd, notes):
    """the synth speed range (atempo 0.7-1.4, as synth() clamps it): the reported speed and the pace note use the real one"""
    s = max(0.7, min(1.4, float(spd)))
    if abs(s - float(spd)) > 1e-6:
        notes.append(f"speed x{float(spd):.2f} is outside 0.70-1.40: x{s:.2f} is used (change the script length instead)")
    return s


def clone_problem(v, language=None):
    """why the cloned voice v (a My-voices entry) cannot read a script in `language` (default: its own) on THIS PC now, or None:
    ("lang", msg) = not a language cloned voices speak, ("mtl", msg) = not English and the multilingual model is missing (and
    Voicebox is not running to speak it), ("setup", msg) = the local engine is not set up and Voicebox is not running.
    Shorts Studio refuses "lang" / "mtl" requests at once (the member must choose); shorts_voice raises all three before it starts."""
    try:
        lang = lang_code(language or v["language"])
    except VoiceError:
        return "lang", (f"Cloned voices cannot read {language} yet - pick a free {language} voice, or another language "
                        f"({', '.join(list(LANGS.values())[:10])} ...)")
    vb = vb_status()
    if vb and vb["clone"] and vb["generate"]:
        return None
    st = engine_state()
    name = LANGS.get(lang, lang)
    if lang != "en" and not st["models"].get(engine_for(lang)):
        return "mtl", (f"Your cloned voice needs the multilingual model for {name}: set it up once in My voices "
                       f"(+{ENGINES['mtl']['gb']} GB), open Voicebox, or pick a free {name} voice")
    if not st["ready"]:
        return "setup", "Your cloned voice needs the voice engine: set it up once in My voices (Set up voice cloning), or open Voicebox"
    return None


def shorts_voice(text, voice, out_path, rate=None, speed=None, language=None, max_pause=0.35, progress=None, log=print,
                 release=True):
    """ONE voice-over path for the shorts engines (`studio.shorts voice`, a studio.threed scene "voice", Shorts Studio
    requests): a script -> out_path (mp3) + the SCRIPT's own words with exact times, for every voice the pickers offer:
      edge-tts name   free neural voice, WordBoundary word times; `rate` = the edge-tts rate (default +6%; `speed` 1.1 = +10%)
      clone:<id>      the member's cloned voice (My voices): synth() - Voicebox profile or the local Chatterbox engine, the
                      script's words forced-aligned. A cloned voice has no edge-tts rate: `speed` (atempo, pitch kept, 0.7-1.4)
                      sets its pace and an explicit `rate` ("+10%") becomes that speed (x1.10); default = its own natural pace
      voicebox:<id>   one of My voices' Voicebox profile = the same as clone (tagged; the local engine when Voicebox is closed);
                      any other Voicebox profile: Voicebox speaks it with the profile's own engine, the word times = the
                      script's words mapped onto a WhisperX transcript
      fish:<id>       Fish Audio (online, studio/voice_fish.py): a voice of the member's own Fish account; parts made in
                      parallel, the script's words forced-aligned like clone:<id>; `speed` / an explicit `rate` as for clone
    A cloned voice is checked first (clone_problem: the language's model, the engine set up, or Voicebox running) - it fails
    with that message before any work, never with another voice. Speeds outside 0.7-1.4 are clamped (and said).
    Then the shorts pass for all of them: pauses > max_pause (0.35; curio 0.15) tightened, the first word at <= 0.15 s, the
    measured words/s reported (a cloned voice's pace is measured, never assumed). `language` = the script's language (a
    cloned voice reads it in that language; default its own). The voice engine is freed afterwards (release) so the render
    has the GPU. Returns {"audio", "duration", "words", "engine", "label", "voice", "speed", "rate", "wps", "notes"}."""
    v = str(voice or "").strip()
    if not re.search(r"\w", str(text or "")):
        raise VoiceError("there is nothing to say (the script is empty)")
    out_path = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmpd = tempfile.mkdtemp(prefix=".shortvo_", dir=os.path.dirname(out_path))
    notes, edge = [], bool(EDGE_RE.match(v))
    try:
        if edge:
            if rate in (None, "") and speed is not None:
                rate = f"{int(round((float(speed) - 1) * 100)):+d}%"
            rate = rate or SHORTS_RATE
            _need_editor("edge_tts")
            raw = os.path.join(tmpd, "edge.mp3")
            _say(progress, 10, f"Free neural voice {v} ({rate})")
            words = _edge_words(text, v, rate, raw)
            label, engine, spd = f"AI voice: {v} (edge-tts)", f"edge-tts {v} {rate}", rate_speed(rate)
        elif v.startswith("clone:") or (v.startswith("voicebox:") and voice_for_profile(v[9:])):
            # the Voicebox profile of one of My voices = that cloned voice (engine "auto": Voicebox when it runs, else the
            # local engine has the same voice - never refused only because Voicebox is closed)
            mine = get(v) if v.startswith("clone:") else voice_for_profile(v[9:])
            spd = _clamp_speed(float(speed) if speed is not None else (rate_speed(rate) or 1.0), notes)
            if rate not in (None, "") and speed is None:
                notes.append(f"a cloned voice has no edge-tts rate: {rate} -> speed x{spd:.2f} (atempo, pitch kept)")
            lang = lang_code(language) if language else None
            bad = clone_problem(mine, lang)                # checked BEFORE the "about N min" line (and before any work)
            if bad:
                raise VoiceError(bad[1])
            if lang and lang != mine["language"]:
                notes.append(f"'{mine['name']}' was recorded in {LANGS.get(mine['language'], mine['language'])}: it reads this "
                             f"{LANGS.get(lang, lang)} script with the {'Turbo' if lang == 'en' else 'multilingual'} model")
            n = len(str(text).split())
            vb = vb_status()
            if not (vb and vb["clone"] and vb["generate"]):
                log(f"[voices] your cloned voice '{mine['name']}' reads {n} words: about {minutes_for(n, lang or mine['language']):.0f} "
                    f"min on this PC (measured speed; a busy or hot PC is slower)")
            raw = os.path.join(tmpd, "clone.wav")
            r = synth(text, mine["id"], raw, speed=spd, language=lang, engine="auto", progress=progress, log=log)
            words, label, engine = r["words"], r["label"], r["engine"]
            notes += r.get("notes") or []
            if not words:                                  # no word aligner for this language: the transcript's times
                from studio import transcribe as T
                words = align(clean_text(text, lang or mine["language"]), T.words(raw)["words"])
                notes.append("word times from the transcript (no word aligner for this language)")
        elif v.startswith("fish:"):                        # Fish Audio (online): a voice of the member's own Fish account
            from studio import voice_fish as FISH
            spd = _clamp_speed(float(speed) if speed is not None else (rate_speed(rate) or 1.0), notes)
            if rate not in (None, "") and speed is None:
                notes.append(f"Fish Audio has no edge-tts rate: {rate} -> speed x{spd:.2f} (atempo, pitch kept)")
            bad = FISH.problem(v, language)                # checked before any work, never another voice
            if bad:
                raise VoiceError(bad)
            mins = FISH.minutes_for(len(str(text).split()))
            log(f"[voices] Fish Audio (online) reads {len(str(text).split())} words: "
                + (f"about {max(1, round(mins))} min (measured on this account)" if mins else "speed not measured yet on this account"))
            raw = os.path.join(tmpd, "fish.wav")
            r = synth(text, v, raw, speed=spd, language=language, engine="fish", progress=progress, log=log)
            words, label, engine = r["words"], r["label"], r["engine"]
            notes += r.get("notes") or []
        elif v.startswith("ai33:"):                        # ai33 (online): a ready-made library voice (studio/voice_ai33.py)
            from studio import voice_ai33 as AI33
            spd = _clamp_speed(float(speed) if speed is not None else (rate_speed(rate) or 1.0), notes)
            bad = AI33.problem(v, language)                # checked before any work, never another voice
            if bad:
                raise VoiceError(bad)
            raw = os.path.join(tmpd, "ai33.wav")
            r = synth(text, v, raw, speed=spd, language=language, progress=progress, log=log)
            words, label, engine = r["words"], r["label"], r["engine"]
            notes += r.get("notes") or []
        elif v.startswith("voicebox:"):
            if not vb_status():
                raise VoiceError("Voicebox is not running: open the Voicebox app (or pick one of My voices / a free voice)")
            spd = _clamp_speed(float(speed) if speed is not None else (rate_speed(rate) or 1.0), notes)
            pname, peng, plang = _vb_profile(v[9:])        # the profile's own engine (as Voicebox / the Style catalog use it)
            try:
                lang = lang_code(language or plang or "en")
            except VoiceError:
                lang = str(language or plang or "en").strip().lower()[:2]
            say_text = clean_text(text, lang)
            spoken, _ = speakable(say_text, lang)
            raw0, raw = os.path.join(tmpd, "voicebox.wav"), os.path.join(tmpd, "voicebox_tag.wav")
            _say(progress, 5, f"Voicebox is speaking {len(say_text.split())} words ({pname})")
            eng = vb_generate(v[9:], spoken, lang, raw0, engine=peng, progress=progress)
            label = f"AI voice: {pname} (Voicebox)"
            _loudnorm(raw0, raw, i_lufs=-16.0, tp=-1.5, pre=f"atempo={spd:.3f}" if abs(spd - 1.0) > 0.005 else None,
                      extra=["-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le"], meta={"comment": label, "title": label})
            _say(progress, 85, "Word times (transcribing the Voicebox voice)")
            from studio import transcribe as T             # told the script's language: only a code we know ("in" from "Indonesian":
            known = lang in LANGS and T.has_align(lang)    # WhisperX refuses it) that it can time words in (ms / sw: detected as before)
            words, engine = align(say_text, T.words(raw, language=lang if known else None)["words"]), f"{eng} ({pname})"
        else:
            raise VoiceError(f"unknown voice '{v}' - an edge-tts name (en-US-AndrewNeural), clone:<id> (My voices), voicebox:<id> "
                             "fish:<id> (Fish Audio) or ai33:<id> (ai33)")
        if not words:
            raise VoiceError("the voice-over came back without word times")
        _say(progress, 96, "Tightening the pauses (shorts pace)")
        words2 = _tighten_to(raw, words, out_path, max_pause, label)
        span = max(0.1, words2[-1]["e"] - words2[0]["s"])
        wps = round(len(words2) / span, 2)
        lo, hi = SHORTS_WPS
        if not edge and not lo <= wps <= hi:
            want = max(0.7, min(1.4, spd * (lo + 0.3 if wps < lo else hi - 0.3) / wps))
            notes.append(f"measured pace {wps:.2f} words/s is outside the shorts band {lo}-{hi}: speed {want:.2f} (now {spd:.2f}) "
                         f"lands it inside - or change the script, never another voice")
        _say(progress, 100, f"{len(words2)} words, {wps:.2f} words/s")
        return {"audio": out_path, "duration": round(_dur(out_path), 3), "words": words2, "engine": engine, "label": label,
                "voice": v, "speed": spd, "rate": rate if edge else None, "wps": wps, "notes": notes}
    finally:
        shutil.rmtree(tmpd, ignore_errors=True)
        if release and not edge and not v.startswith(("fish:", "ai33:")):   # online engines: never stop a local voice job's engine
            release_engine()


def voiceover(slug):
    """a page request without audio: projects/<slug>/script.txt -> voice.mp3 (+ words.json for a cloned voice) with its options.voice"""
    from app import jobs
    p = os.path.join(jobs.PROJ, slug, "job.json")
    j = _j(p)
    if not j:
        raise VoiceError(f"no request projects/{slug}/job.json")
    from studio import teamflag                           # Team mode: never the voice of a video sent to the other PC (or of one
    teamflag.guard_job(slug, j, "make its voice-over")    # from it that is not started here) - no IO without a "team" block
    try:                                                  # (video-time item 13) the console's voice-over keeps no record of its
        from studio import timetable as _TT               # time (the page's own is its job.json stage): its start / end go into
        _tt = _TT.span(slug, "voice", pdir=os.path.join(jobs.PROJ, slug))     # the video's time table
    except Exception:                                     # noqa: BLE001 - the time table never stops a step
        _tt = contextlib.nullcontext()
    try:
        with _tt:
            jobs.s_voice(j)
    finally:
        if not str((j.get("options") or {}).get("voice") or "").startswith(("fish:", "ai33:")):   # online: nothing to free
            release_engine()
    j["stages"]["upload"].update(status="done", pct=100)
    jobs.save(j)
    print(f"[voices] projects/{slug}/{j['audio']} ready ({j.get('audio_seconds') or 0:.0f} s, {j.get('voice_engine', '')})")
    return j


# ------------------------------------------------------------------ doctor
def doctor():
    st, vb = engine_state(), vb_status()
    e = _j(ENGINE_JSON, {}) or {}
    print(f"local engine : {'READY' if st['ready'] else ('installed, not finished - run setup again' if st['installed'] else 'not set up (python -m studio.voices setup, about ' + str(download_gb()) + ' GB)')}")
    if st["ready"]:
        print(f"               Chatterbox {e.get('package')} in {e.get('venv')}, torch {e.get('torch')}, device {e.get('device')}"
              + (f" ({e.get('gpu')}, {e.get('vram_gb')} GB)" if e.get("gpu") else ""))
        print(f"               models: " + ", ".join(f"{ENGINES[m]['name']} {'yes' if ok else 'no'}" for m, ok in st["models"].items()))
        p = e.get("probe") or {}
        print(f"               speed: setup test {p.get('rtf')} s of computing per s of voice on {p.get('device')}, model load "
              f"{p.get('load_s')} s" + (f"; real voice-overs {_recent_median(e.get('recent_gen') or [])} (last {len(e.get('recent_gen') or [])}, "
                                        f"the newest weigh most)"
                                        if e.get("recent_gen") else "") + f" -> ~{minutes_for(1000):.0f} min for a 1000-word English script")
    miss = editor_missing()
    print(f"editor tools : {'OK (soundfile, librosa, demucs, edge-tts)' if not miss else 'MISSING ' + ', '.join(miss) + ' - run: python -m studio.voices setup'}")
    lk = _ENGINE.status()
    print(f"engine lock  : {'free' if not lk else 'held by pid ' + str(lk.get('pid')) + ' (' + str(lk.get('what') or '?') + ')'}")
    print(f"Voicebox     : {'not running' if not vb else ('running, can clone' if vb['clone'] else 'running, no cloning API (update it)')}"
          f" ({VB})" + (f"; {len(_pending())} profile(s) of deleted voices wait to be deleted in Voicebox" if _pending() else ""))
    try:                                                  # Fish Audio (online, optional): never the key itself
        from studio import voice_fish as FISH
        fs = FISH.status(fresh=True)
        print("Fish Audio   : " + ("not set up (FISH_API_KEY in .env - optional, online)" if not fs["enabled"] else
              f"key found; model {fs['model'] or fs['model_error']}; " + (fs["account_error"] or
              f"{fs['parallel']} parts at once (the account allows {fs['cap']}), " + ("paid" if fs["paid"] else
              "free: personal, non-commercial use" if fs["paid"] is False else "no API top-up, plan unknown (a free account = personal, non-commercial use)")
              + (f", {sum(1 for m in fs.get('account_models') or [] if m['private'] and not m['confirmed'])} fish.audio voice(s) "
                 "not confirmed yet" if any(m["private"] and not m["confirmed"] for m in fs.get("account_models") or []) else "")
              + (f", {fs['pending_deletes']} Fish cop(ies) still to delete" if fs.get("pending_deletes") else ""))
              + "; " + (f"about {fs['per_1000_words_min']} min for 1,000 words (measured)" if fs["per_1000_words_min"] else "speed not measured yet")))
    except Exception as e:
        print(f"Fish Audio   : could not check ({type(e).__name__})")
    vs = list_voices()
    print(f"my voices    : {len(vs)}" + "".join(f"\n  clone:{v['id']:30s} {v['name']} ({LANGS.get(v['language'])}) - consent: {_consent_line(v.get('consent'))}"
                                             + (f"\n    also on Fish Audio: fish:{v['engines']['fish']['model_id']}" if ((v.get('engines') or {}).get('fish') or {}).get('model_id') else "")
                                             for v in vs))
    print(f"disk free    : {shutil.disk_usage(ROOT).free / 2 ** 30:.0f} GB" + (f"; engine {e.get('venv_bytes', 0) / 2 ** 30:.1f} GB + models "
                                                                            f"{sum(m.get('bytes', 0) for m in (e.get('models') or {}).values()) / 2 ** 30:.1f} GB" if e else ""))


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    import argparse
    ap = argparse.ArgumentParser(prog="python -m studio.voices", description="My voices: clone your own voice once, reuse it everywhere")
    sp = ap.add_subparsers(dest="cmd")
    a = sp.add_parser("setup"); a.add_argument("--multilingual", action="store_true"); a.add_argument("--cpu", action="store_true")
    a = sp.add_parser("add", help="clone a voice - ONLY after the member confirmed one of the two consent sentences in chat")
    a.add_argument("file", help="your own recording, or the link of ONE of your own YouTube videos")
    a.add_argument("--name", required=True)
    g = a.add_mutually_exclusive_group()
    g.add_argument("--own", action="store_true", help=f'"{CONSENT_OWN}"')
    g.add_argument("--permission-from", default=None, metavar="SPEAKER", help='"' + CONSENT_PERMISSION.format(speaker="SPEAKER") + '"')
    a.add_argument("--consent", action="store_true", help=argparse.SUPPRESS)
    a.add_argument("--language", default="en"); a.add_argument("--source", default="upload")
    a.add_argument("--from", dest="from_", default=None, metavar="M:SS", help="YouTube link: where your voice starts (60 s from there)")
    a.add_argument("--dry-run", action="store_true", help="YouTube link: check the sample only (no engine, nothing saved, no consent needed)")
    a.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
    sp.add_parser("list"); sp.add_parser("doctor")
    a = sp.add_parser("delete"); a.add_argument("id")
    a = sp.add_parser("say"); a.add_argument("id"); a.add_argument("text", nargs="?", default=""); a.add_argument("-o", "--out", default=None)
    a.add_argument("--file", default=None); a.add_argument("--speed", type=float, default=1.0); a.add_argument("--language", default=None)
    a.add_argument("--engine", default="auto", choices=["auto", "local", "voicebox", "fish"]); a.add_argument("--no-qc", action="store_true")
    a = sp.add_parser("voiceover"); a.add_argument("slug")
    a = sp.add_parser("shortvoice", help="the shorts engines' voice-over: any voice -> mp3 + exact word times, pauses tightened")
    a.add_argument("voice", help="clone:<id> | voicebox:<id> | fish:<id> | ai33:<id> | an edge-tts name"); a.add_argument("text", nargs="?", default="")
    a.add_argument("--file", default=None); a.add_argument("-o", "--out", required=True); a.add_argument("--rate", default=None)
    a.add_argument("--speed", type=float, default=None); a.add_argument("--language", default=None)
    a.add_argument("--max-pause", type=float, default=0.35)
    argv = sys.argv[1:]
    for i in range(len(argv) - 1):                          # "--rate -5%": argparse reads -5% as an option
        if argv[i] == "--rate" and argv[i + 1].startswith("-"):
            argv[i:i + 2] = [f"--rate={argv[i + 1]}", ""]
    o = ap.parse_args([x for x in argv if x != ""])
    pr = lambda pct, msg: print(f"[voices] {pct:3.0f}% {msg}" if pct is not None else f"[voices] {msg}", flush=True)
    try:
        if o.cmd == "setup":
            setup(multilingual=o.multilingual, cpu=o.cpu, log=lambda s: print(s, flush=True))
        elif o.cmd == "add":
            if o.consent or (not o.dry_run and o.own == bool(o.permission_from)):
                sys.exit(f"[voices] say whose voice it is: --own (\"{CONSENT_OWN}\") or --permission-from \"Name\" "
                         f"(\"{CONSENT_PERMISSION.format(speaker='Name')}\"). Ask the member to confirm that sentence in chat "
                         "first - never add it yourself. (--consent was replaced by these two.)")
            ck = "own" if o.own else ("permission" if o.permission_from else None)      # a --dry-run needs no consent (saves nothing)
            st0 = parse_time(o.from_) if o.from_ else None
            # --json: stdout carries ONLY the JSON (progress, the Video: line, [yt] / [transcribe] lines go to stderr)
            with (contextlib.redirect_stdout(sys.stderr) if o.json else contextlib.nullcontext()):
                m = add(o.file, o.name, ck, o.language, speaker=o.permission_from, source=o.source, progress=pr, start=st0,
                        dry_run=o.dry_run)
            if o.dry_run:
                print(json.dumps(m, ensure_ascii=False, indent=1, default=_jdefault)) if o.json else _print_check(m)
            else:
                print(f"[voices] saved clone:{m['id']} '{m['name']}' ({LANGS[m['language']]}, {m['prompt']['seconds']} s prompt): "
                      f"\"{m['reference_text'][:120]}\" - consent: {_consent_line(m['consent'])}")
                s = m.get("source") or {}
                if s.get("kind") == "youtube":
                    print(f"[voices] from \"{s.get('title')}\" by {s.get('channel')} ({s.get('handle')}), {s.get('url')}, "
                          f"sample {_mmss((s.get('sample') or [None])[0], True)}-{_mmss((s.get('sample') or [None, None])[1], True)}")
                if not o.json:
                    try:                        # (2026-11-30) the NEXT STEP block: one question with what to do next (studio/suggest.py)
                        from studio import suggest as _SG
                        _SG.emit("voice_added", item=m["id"])
                    except Exception:           # noqa: BLE001 - a suggestion never stops this
                        pass
        elif o.cmd == "list":
            for v in list_voices():
                print(f"clone:{v['id']:32s} {v['name']:24s} {LANGS.get(v['language'])}  consent: {_consent_line(v.get('consent'))}  "
                      f"engines: {', '.join(v.get('engines') or {}) or '-'}")
        elif o.cmd == "delete":
            r = delete(o.id)
            print("deleted", r["id"] + (" (its Voicebox profile is deleted the next time Voicebox runs)" if r["voicebox_pending"] else ""))
        elif o.cmd == "say":
            txt = open(o.file, encoding="utf-8").read() if o.file else o.text
            tag = (("fish-" + re.sub(r"[^A-Za-z0-9]", "", o.id[5:])[:12]) if o.id.startswith("fish:") else
                   ("ai33-" + re.sub(r"[^A-Za-z0-9]", "", o.id[5:])[:12]) if o.id.startswith("ai33:") else get(o.id)["id"])
            out = o.out or os.path.join(ROOT, "output", f"{tag}_{time.strftime('%m%d%H%M%S')}.wav")
            r = synth(txt, o.id, out, speed=o.speed, language=o.language, engine=o.engine, progress=pr, qc=not o.no_qc, wait=pr)
            _w(os.path.splitext(out)[0] + ".words.json", {"audio": r["audio"], "duration": r["duration"], "words": r["words"]})
            print(f"[voices] {r['audio']} - {r['duration']:.1f} s, {r['engine']}, took {r['seconds']} s "
                  f"({r['s_per_min']} s per minute of voice, model load {r['load_s']} s), WER {(r['wer'] or 0) * 100:.1f}%, "
                  f"{r['retried_chunks']} part(s) re-done")
        elif o.cmd == "voiceover":
            voiceover(o.slug)
        elif o.cmd == "shortvoice":
            txt = open(o.file, encoding="utf-8").read() if o.file else o.text
            r = shorts_voice(txt, o.voice, o.out, rate=o.rate, speed=o.speed, language=o.language, max_pause=o.max_pause, progress=pr)
            _w(os.path.splitext(os.path.abspath(o.out))[0] + ".words.json", {k: r[k] for k in ("audio", "duration", "words", "engine", "label", "speed", "wps")})
            print(f"[voices] {r['audio']} - {r['duration']:.1f} s, {len(r['words'])} words, {r['wps']:.2f} words/s, first word at "
                  f"{r['words'][0]['s']:.2f} s, {r['engine']}")
            for n in r["notes"]:
                print(f"[voices] note: {n}")
        elif o.cmd == "doctor":
            doctor()
        else:
            ap.print_help()
    except VoiceError as e:
        sys.exit(f"[voices] {e}")
