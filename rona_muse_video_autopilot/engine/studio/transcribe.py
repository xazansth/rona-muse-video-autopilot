# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Step 1: audio -> projects/<slug>/words.json (word-level timestamps via WhisperX).

  python -m studio.transcribe <audio> <slug>

Speed (2026-10-21): the WhisperX + align models are loaded ONCE per process (every later call reuses them), the model files are
opened from the local Hugging Face cache without network checks once downloaded, and every result is cached by the audio's
content hash + model + device (CPU int8 / GPU float16 differ slightly) in projects/.transcribe_cache (the same voice-over in
another project, a retime or a re-run costs ~0 s).
In code: words(audio) -> {"audio", "duration", "words": [{"w", "s", "e"}], "language"} without writing a project file ("language" =
the one WhisperX heard or was told - 2026-11-16: words.json keeps it, studio.vlang reads a video's language from it).
RONA_NO_TRANSCRIBE_CACHE=1 skips the hash cache."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, os, re, sys, threading, time
import truststore; truststore.inject_into_ssl()

MODEL = "base"
_PIPE_V = 1                                      # bump when the words output changes (invalidates the hash cache)
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CDIR = os.path.join(_REPO, "projects", ".transcribe_cache")
_WX, _AL, _LOCK = {}, {}, threading.RLock()


_DEV = {}                                        # "ok": the GPU really runs here, "cpu": a GPU error happened - the processor from now on


def _cuda_ok():
    """True when the CUDA build sees the card AND a kernel runs on it (torch.cuda.is_available() is True even for a build with no
    code for the card: an RTX 50 on a CUDA 12.6 build, a Maxwell card on 2.8 - every video then failed at transcription) - once a
    process"""
    if "ok" not in _DEV:
        ok = False
        try:
            from studio.torchguard import before_torch; before_torch("the transcription")
            import torch
            if torch.cuda.is_available():
                x = torch.ones(256, device="cuda")
                ok = float((x * 2).sum().item()) == 512.0
        except Exception:
            ok = False
        _DEV["ok"] = ok
    return _DEV["ok"]


def _ct2_type():
    """the best compute type WhisperX's engine (CTranslate2) has on this GPU: float16 from compute 7.0, int8 on Pascal (GTX 10xx has no
    float16 there: 'float16' failed every transcription), float32 else; None = its engine has no CUDA on this PC"""
    try:
        import ctranslate2
        t = set(ctranslate2.get_supported_compute_types("cuda"))
    except Exception:
        return None
    return next((c for c in ("float16", "int8_float16", "int8", "float32") if c in t), None)


def _device():
    """(device, compute type) for WhisperX: the GPU only when it really runs and the engine supports it, else the processor (int8).
    RONA_TRANSCRIBE_DEVICE=cpu forces the processor - in .env or the environment, read at every call (overheat Ship A, 2026-11-12:
    environment-only before); after a GPU error in this process the processor is used (gpu_failed)"""
    try:
        from studio import netproxy                  # (stdlib only, no side effect at import, never imports transcribe: no cycle)
        want = netproxy._get("RONA_TRANSCRIBE_DEVICE").lower()
    except Exception:                                # noqa: BLE001
        want = os.environ.get("RONA_TRANSCRIBE_DEVICE", "").lower()
    if want == "cpu" or _DEV.get("cpu"):
        return "cpu", "int8"
    if _cuda_ok():
        ct = _ct2_type()
        if ct:
            return "cuda", ct
    return "cpu", "int8"


_GPU_WORDS = ("cuda", "cublas", "cudnn", "nvrtc", "cufft", "curand", "out of memory", "kernel image", "device-side",
              "acceleratorerror", "compute type")


def _gpu_err(e):
    """a GPU error (the same words as gate._cuda_err + CTranslate2's 'compute type'), also when load_align wrapped it (__cause__) -
    any other error (no internet for a model download, a language without an align model) is NOT one: it is raised as it is"""
    for x in (e, getattr(e, "__cause__", None)):
        if x is not None and any(w in str(x).lower() for w in _GPU_WORDS):
            return True
    return False


def gpu_failed(err=None):
    """a GPU run failed (out of memory, a missing CUDA library, no kernel for the card): the processor from now on in this process -
    the models already on the GPU are dropped so they load again on the processor"""
    if not _DEV.get("cpu"):
        print(f"[transcribe] the GPU failed ({str(err)[:120]}) - the processor does it instead", flush=True)
    _DEV["cpu"] = True
    with _LOCK:
        for k in [k for k in _WX if k[1] == "cuda"]:
            _WX.pop(k, None)
        for k in [k for k in _AL if k[1] == "cuda"]:
            _AL.pop(k, None)
    try:
        import torch
        torch.cuda.empty_cache()
    except Exception:
        pass


def model(name=MODEL):
    """the WhisperX ASR model, loaded once per process (local files first: no Hugging Face round trips)"""
    from studio.torchguard import before_torch; before_torch("the transcription")
    import whisperx
    device, ctype = _device()
    k = (name, device, ctype)
    with _LOCK:
        if k not in _WX:
            try:
                _WX[k] = whisperx.load_model(name, device=device, compute_type=ctype, local_files_only=True)
            except Exception:                    # not downloaded yet (or an older whisperx without the option)
                _WX[k] = whisperx.load_model(name, device=device, compute_type=ctype)
        return _WX[k]


def _dev_tag():
    """'cpu-int8' / 'cuda-float16' for the cache key (the two give slightly different transcripts), worked out WITHOUT importing
    torch on a CPU-only build (most PCs, every Mac), so a cache hit there stays ~0 s"""
    if "torch" not in sys.modules:
        try:
            import importlib.util
            spec = importlib.util.find_spec("torch")
            src = open(os.path.join(os.path.dirname(spec.origin), "version.py"), encoding="utf-8").read()
            gpu_build = [ln for ln in src.splitlines() if re.match(r"(cuda|hip)\b", ln) and not re.search(r"=\s*None\b", ln)]
            if not gpu_build:
                return "cpu-int8"
        except Exception:
            pass
    return "-".join(_device())


def _align_cached(lang):
    """True: this language's Hugging Face align model is on disk (load it with no network checks); False: it must be
    downloaded first; None: a torchaudio language (en, fr, de, es, it) or one whisperx has no model for (normal load).
    A cache-only load of a missing model makes whisperx print "Error loading model from huggingface" before the download."""
    try:
        from whisperx.alignment import DEFAULT_ALIGN_MODELS_HF as HF
        name = HF.get(lang)
        if not name:
            return None
        from huggingface_hub import try_to_load_from_cache
        return all(isinstance(try_to_load_from_cache(name, f), str) for f in ("config.json", "preprocessor_config.json"))
    except Exception:
        return False


def _drop_partial_align(lang):
    """delete this language's word-alignment model files from the caches (a half-downloaded one never loads, and whisperx never
    downloads it again by itself) -> the paths deleted"""
    import shutil
    gone = []
    try:
        from whisperx.alignment import DEFAULT_ALIGN_MODELS_TORCH as TT, DEFAULT_ALIGN_MODELS_HF as HF
        if lang in TT:                                       # en / fr / de / es / it: a torchaudio checkpoint in the torch hub cache
            import torch, torchaudio
            name = getattr(getattr(torchaudio.pipelines, TT[lang], None), "_path", None)
            ck = os.path.join(torch.hub.get_dir(), "checkpoints")
            old = [x for x in (os.listdir(ck) if os.path.isdir(ck) else [])        # a dead download's temp files (never one that
                   if x.startswith("tmp") and time.time() - os.path.getmtime(os.path.join(ck, x)) > 600]   # still runs)
            for f in ([name] if name else []) + old:
                p = os.path.join(ck, os.path.basename(f))
                if os.path.isfile(p):
                    os.remove(p); gone.append(p)
        elif HF.get(lang):                                   # the other languages: a Hugging Face snapshot
            from huggingface_hub.constants import HF_HUB_CACHE
            p = os.path.join(HF_HUB_CACHE, "models--" + HF[lang].replace("/", "--"))
            if os.path.isdir(p):
                shutil.rmtree(p, ignore_errors=True); gone.append(p)
    except Exception:
        pass
    return gone


def has_align(lang):
    """True when WhisperX has a word-timing model for this language - most of Whisper's languages have none (Swahili, Malay,
    Breton ...); also True when its tables cannot be read (its own load decides then)"""
    from studio.torchguard import before_torch; before_torch("the transcription")
    try:
        from whisperx.alignment import DEFAULT_ALIGN_MODELS_TORCH as TT, DEFAULT_ALIGN_MODELS_HF as HF
        return lang in TT or lang in HF
    except Exception:
        return True


def load_align(lang, device):
    """whisperx.load_align_model with ONE clean retry (a member, 2026-11-07: the model's download was cut half way and every later
    transcript only printed "word alignment skipped"): the half-downloaded files are deleted and it downloads again; still failing ->
    RuntimeError in plain words (the internet, an antivirus cutting big downloads) - the callers fall back to segment times.
    A language WhisperX has NO word-timing model for (has_align) raises at once and says so: there is nothing to download, so no
    files deleted, no second try and no internet / antivirus hint (bug mw6iix8c)"""
    from studio.torchguard import before_torch; before_torch("the transcription")
    import whisperx
    if not has_align(lang):
        raise RuntimeError(f"there is no word-timing model for '{lang}': WhisperX has none for this language (if the audio is in "
                           f"another language, it was misheard as '{lang}')")
    try:
        return whisperx.load_align_model(language_code=lang, device=device)
    except Exception as e1:
        gone = _drop_partial_align(lang)
        print(f"[transcribe] the word-timing model for '{lang}' did not load ({str(e1)[:120]})"
              + (f" - deleted its half-downloaded files ({len(gone)})" if gone else "") + ", downloading it again...", flush=True)
        try:
            return whisperx.load_align_model(language_code=lang, device=device)
        except Exception as e2:
            raise RuntimeError(f"the word-timing model for '{lang}' could not be downloaded ({str(e2)[:160]}) - check the internet "
                               "connection (an antivirus or firewall can cut big downloads) and run it again") from e2


def align_model(lang):
    from studio.torchguard import before_torch; before_torch("the transcription")
    import whisperx
    device, _ = _device()
    with _LOCK:
        if (lang, device) not in _AL:
            m = None
            if _align_cached(lang):              # downloaded before: open it without Hugging Face round trips
                try:
                    m = whisperx.load_align_model(language_code=lang, device=device, model_cache_only=True)
                except Exception:                # incomplete download / an older whisperx without the option
                    m = None
            _AL[(lang, device)] = m or load_align(lang, device)
        return _AL[(lang, device)]


def audio_hash(audio):
    h = hashlib.sha1()
    with open(audio, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _key(audio, name, language=None):
    """the hash cache's file name: content hash + model + device, + the language when the caller gave it (a transcript told its
    language is not the one WhisperX guessed); no language = the same name as always (the transcripts already cached still hit)"""
    return f"{audio_hash(audio)}_{name}_{_dev_tag()}_v{_PIPE_V}" + (f"_{language}" if language else "")


def words(audio, name=MODEL, language=None):
    """word timings of an audio file (cached by content hash + model + device). Same output as the words.json of transcribe().
    language = the audio's KNOWN language (a voice-over read from a script): WhisperX never guesses it then - guessed on a short
    English part full of Ugandan names it heard Swahili, which has no word-timing model, and the voice-over stopped (bug mw6iix8c,
    2026-11-07). None = WhisperX detects it, as before (a member's own recording)."""
    key = _key(audio, name, language)
    cf = os.path.join(_CDIR, key + ".json")
    if not os.environ.get("RONA_NO_TRANSCRIBE_CACHE") and os.path.exists(cf):
        try:
            d = json.load(open(cf, encoding="utf-8"))
            print("[transcribe] same audio transcribed before: reusing it", flush=True)
            lg = d.get("language") or language              # (2026-11-16: the cache file keeps the language heard)
            return {"audio": os.path.abspath(audio), "duration": d["duration"], "words": d["words"], **({"language": lg} if lg else {})}
        except Exception:
            pass
    from studio.torchguard import before_torch; before_torch("the transcription")
    import whisperx
    device, _ = _device()
    print(f"[transcribe] WhisperX on {device}...", flush=True)
    a = whisperx.load_audio(audio)
    for attempt in (1, 2):
        try:
            m = model(name)
            with _LOCK:                          # one transcription at a time per process (one GPU / shared CPU)
                res = m.transcribe(a, batch_size=16, language=language)   # (None: WhisperX detects it)
                heard = res.get("language")      # (2026-11-16: kept - the align step's answer has no language)
                am, meta = align_model(res["language"])
                res = whisperx.align(res["segments"], am, meta, a, device, return_char_alignments=False)
            break
        except Exception as e:                   # a GPU error: once more on the processor (any other error is a real error)
            if device != "cuda" or attempt == 2 or not _gpu_err(e):
                raise
            gpu_failed(e)
            device, _ = _device()
            key = _key(audio, name, language)
            cf = os.path.join(_CDIR, key + ".json")
    ws = [{"w": str(w["word"]).strip(), "s": float(round(w["start"], 2)), "e": float(round(w["end"], 2))}   # float(): WhisperX gives numpy floats (a comparison on them = np.bool_, which json can't dump)
          for seg in res["segments"] for w in seg.get("words", []) if "start" in w and "end" in w]
    d = {"audio": os.path.abspath(audio), "duration": ws[-1]["e"] if ws else 0.0, "words": ws}
    lg = heard or language                               # (2026-11-16, bug mwf3kh6m: the language WhisperX heard - or was told - goes
    if lg:                                               # into words.json: the footage step judges a non-English voice-over's lines
        d["language"] = lg                               # in English, studio.vlang reads it)
    if ws and not os.environ.get("RONA_NO_TRANSCRIBE_CACHE"):
        tmp = f"{cf}.{os.getpid()}.{threading.get_ident()}.tmp"
        try:
            os.makedirs(_CDIR, exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"duration": d["duration"], "words": ws, "language": lg}, fh, ensure_ascii=False)
            for i in range(5):                   # Windows: the replace fails while another process is reading the file
                try:
                    os.replace(tmp, cf)
                    break
                except OSError:
                    time.sleep(0.05 * (i + 1))
        except Exception:
            pass
        finally:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)               # never leave the tmp file behind
            except OSError:
                pass
    return d


def merge_split_names(words, script):
    """heard words that are the script's words in ANOTHER COUNT -> the script's words (the 1:1 speller cannot fix them): 1 -> 2
    "Al Jazeera" for Algeciras (test 8), "San Cudo" for Zancudo; 2 -> 3 "Jolyne Cranley Evans" for "Jolene Cranley-Evans"; 2 -> 1
    "Abalus." for "a Ballas.". Decided by ALIGNMENT, never by sound alone (a sound-alike test turned "It is" into "British"): the
    transcript is lined up with the script (a heard number keyed as said, "6." = six, so "Number six. Lester's" lines up), and a
    replace block of <= 3 vs <= 3 words with no digit in its heard words takes the script's words when their letters are >= 70 %
    alike, or (the first rule) when it is one capitalised 5+ letter name against two heard words starting with its letter. Each
    script word gets the time of the heard letters it stands on. -> (words, n blocks)"""
    import difflib, re
    norm = lambda s: re.sub(r"[\W_]", "", str(s).lower())   # letters of ANY script (a-z only dropped "è", "à", "в" from the captions)
    try:
        from studio.voices import _heard
    except Exception:                                    # noqa: BLE001
        _heard = lambda ws: ws
    script = re.sub(r"([\u2014\u2013\u2026]+|-{2,}|\.{3,})(?=\S)", r"\1 ", str(script or ""))   # after any dash / ellipsis run: "base—hidden", "boom!—then", "base--hidden" = 2 words (the review)
    toks = script.split()                                # a word with no letters ("&") stays a placeholder that never matches
    key = lambda s: norm("".join(_heard([s]))) if any(c.isdigit() for c in s) else norm(s)
    a = [key(t) or f"\x00{n_}" for n_, t in enumerate(toks)]
    b = [key(w["w"]) for w in words]
    out, last, n = [], 0, 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag != "replace" or i2 - i1 == j2 - j1 or max(i2 - i1, j2 - j1) > 3:
            continue
        if any(not norm(t) for t in toks[i1:i2]):
            continue                                     # a letterless script word ("&") inside: the heard "y" / "et" stays
        if any(not x for x in b[j1:j2]):
            continue                                     # a heard word with no letters is never dropped by a rebuild
        if any(c.isdigit() for t in toks[i1:i2] + [w["w"] for w in words[j1:j2]] for c in t):
            continue                                     # a heard number stays digits (the counters / stats match them)
        sa, sb = "".join(a[i1:i2]), "".join(b[j1:j2])
        name = toks[i1].strip(".,;:!?\"'()")
        first = (i2 - i1, j2 - j1) == (1, 2) and len(sa) >= 5 and name[:1].isupper() and sb[:1] == sa[:1]
        if not sa or not (first or (abs(len(sa) - len(sb)) <= 2 and difflib.SequenceMatcher(None, sa, sb, autojunk=False).ratio() >= 0.7)):
            continue
        hw, hc = words[j1:j2], [max(1, len(x)) for x in b[j1:j2]]

        def at(f, end):                                  # a letter position in the script's words -> a time on the heard words
            pos, acc = f * sum(hc), 0
            for w, c in zip(hw, hc):
                if pos < acc + c or (end and pos <= acc + c):
                    return w["s"] + (w["e"] - w["s"]) * (pos - acc) / c
                acc += c
            return hw[-1]["e"]
        acc = 0
        out += words[last:j1]
        for t, x in zip(toks[i1:i2], a[i1:i2]):
            out.append({**hw[0], "w": t, "s": round(at(acc / len(sa), False), 2), "e": round(at((acc + len(x)) / len(sa), True), 2)})
            acc += len(x)
        last, n = j2, n + 1
    return out + words[last:], n


def transcribe(audio: str, slug: str) -> str:
    out_dir = os.path.join("projects", slug)
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "words.json")
    if os.path.exists(out):
        print(f"[transcribe] cached: {out}")
        return out
    from studio import progress
    progress.set(slug, "transcribe", 5, "WhisperX running")
    d = words(audio)
    if not d["words"]:
        raise RuntimeError(f"no words found in {audio}")
    sp = os.path.join(out_dir, "script.txt")               # the voice-over's script is here: spell the words like it (test 7:
    if os.path.exists(sp):                                 # "perovskite" came out pirovskite / peravskite / perovskyte, and
        try:                                               # the plan, its cards and its searches read those)
            from studio import voices as V
            heard = d["words"]
            fixed, _ = V.spell_fix(heard, open(sp, encoding="utf-8").read())
            # names and words only: a heard number stays digits ("15", "3.8%") - the plan's counters and stats match the
            # spoken numbers as digits, and the script spells them out ("fifteen")
            d["words"] = [h if any(c.isdigit() for c in h["w"] + f["w"]) else f for h, f in zip(heard, fixed)]
            n = sum(h["w"].strip(".,?!").lower() != f["w"].strip(".,?!").lower() for h, f in zip(heard, d["words"]))
            d["words"], m = merge_split_names(d["words"], open(sp, encoding="utf-8").read())
            n += m
            if n:
                print(f"[transcribe] {n} misheard words spelled like script.txt")
        except Exception as e:                             # noqa: BLE001 - the transcript as heard is still usable
            print(f"[transcribe] spelling from script.txt skipped: {e}")
    json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"[transcribe] {len(d['words'])} words -> {out}")
    progress.set(slug, "transcribe", 100, f"{len(d['words'])} words")
    return out


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    from studio import voicecheck                  # 2026-11-16 (bug mwj48xrg): a voice-over given here whose WAV header is not its sound
    audio, slug = sys.argv[1], sys.argv[2]         # is made clean first (the original kept as <name>.orig.wav) - only a file in this
    if voicecheck.in_folder(audio, os.path.join("projects", slug)):   # video's project folder (2026-11-17 review: the member's own file
        voicecheck.make_clean(audio)                                  # on their Desktop / a synced folder was rewritten in place):
    else:                                                             # anything else is transcribed as it is, never changed
        why = voicecheck.problem(audio)
        if why:
            print(f"[voice] {os.path.basename(audio)}: {why} - your own file is left as it is (it is not in projects/{slug}/); "
                  "its render parts are still cut right (by decoding)")
    try:                                           # (video-time item 13) its start / end in the video's time table
        from studio import timetable as _TT
        _tt = _TT.span(slug, "transcribe", pdir=os.path.join("projects", slug))
    except Exception:                              # noqa: BLE001 - the time table never stops a step
        import contextlib
        _tt = contextlib.nullcontext()
    with _tt:
        transcribe(audio, slug)
