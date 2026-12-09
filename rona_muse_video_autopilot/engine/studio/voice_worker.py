# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Voice-cloning worker: runs INSIDE .venv_voice (Chatterbox by Resemble AI - MIT code, MIT weights), started by
studio.voices as a subprocess. Never import it from the editor's .venv: its torch 2.6 / numpy<2 / transformers 5.2 pins
differ (that is why it has its own environment).

  .venv_voice/Scripts/python -m studio.voice_worker probe
  .venv_voice/Scripts/python -m studio.voice_worker download <spec.json>
  .venv_voice/Scripts/python -m studio.voice_worker prepare <job.json>    voice prompt -> conds_<engine>.pt (+ speaker check)
  .venv_voice/Scripts/python -m studio.voice_worker synth <job.json>      text chunks -> chunk wavs with the saved voice
  .venv_voice/Scripts/python -m studio.voice_worker serve                 WARM worker: the model loads ONCE, jobs come on stdin

Protocol: every result / progress line on stdout starts with "@@ " followed by one JSON object; anything else is log.
serve: one JSON request per stdin line {"rid", "cmd": "synth" | "prepare" | "quit", "job": {...}}; every request ends with
"@@ {"rid": ..., "end": true}" (+ "error" when it failed - the worker then exits, so the next job gets a fresh process and a
clean GPU). studio.voices keeps it alive for a few minutes between jobs (QC re-dos, the test sentence after a voice is added,
"Hear it") and holds the PC-wide engine lock (user_voices/.engine.lock) while it lives: never two models on one GPU.
Device order: cuda -> mps -> cpu (env RONA_VOICE_DEVICE=cpu|cuda|mps forces one); out of GPU memory -> reloads on CPU.
Every output keeps Resemble's inaudible PerTh watermark (we never strip it)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, sys, time

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")      # Apple Silicon: ops MPS lacks run on the CPU instead of failing
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
try:
    import truststore; truststore.inject_into_ssl()               # same certificate store as the editor (antivirus / proxies)
except Exception:
    pass


def say(**k):
    print("@@ " + json.dumps(k, ensure_ascii=False), flush=True)


def _torch():
    import torch
    return torch


def pick_device():
    torch = _torch()
    want = (os.environ.get("RONA_VOICE_DEVICE") or "").strip().lower()
    if want in ("cpu", "cuda", "mps"):
        return want
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def local_dir(spec, download=False):
    """the model folder in the Hugging Face cache (pinned revision of the official ResembleAI repo)"""
    from huggingface_hub import snapshot_download
    kw = dict(repo_id=spec["repo"], revision=spec["revision"], allow_patterns=spec["files"])
    if download:
        return snapshot_download(token=os.environ.get("HF_TOKEN") or None, **kw)
    return snapshot_download(local_files_only=True, **kw)


def load(engine, spec, device):
    if engine == "turbo":
        from chatterbox.tts_turbo import ChatterboxTurboTTS as M
    else:
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS as M
    return M.from_local(local_dir(spec), device)


def conds_cls(engine):
    if engine == "turbo":
        from chatterbox.tts_turbo import Conditionals
    else:
        from chatterbox.mtl_tts import Conditionals
    return Conditionals


def _oom(e):
    s = f"{type(e).__name__} {e}".lower()
    return "out of memory" in s or "outofmemory" in s or "cuda error" in s or "mps backend out of memory" in s or "not supported at the mps" in s


class Engine:
    """the model on the best device; falls back to the CPU once if the GPU runs out of memory"""

    def __init__(self, engine, spec):
        self.engine, self.spec = engine, spec
        self.device = pick_device()
        t = time.time()
        try:
            self.m = load(engine, spec, self.device)
        except Exception as e:
            if self.device == "cpu" or not _oom(e):
                raise
            self._to_cpu(e)
        self.builtin = getattr(self.m, "conds", None)          # the engine's own demo voice (setup speed test)
        self.load_s = round(time.time() - t, 1)

    def _to_cpu(self, e):
        torch = _torch()
        say(event="fallback", device="cpu", why=f"{type(e).__name__}: {str(e)[:160]}")
        self.m = None
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        self.device = "cpu"
        self.m = load(self.engine, self.spec, "cpu")
        self.builtin = getattr(self.m, "conds", None)

    def run(self, fn):
        try:
            return fn(self.m)
        except Exception as e:
            if self.device == "cpu" or not _oom(e):
                raise
            conds = getattr(self.m, "conds", None)
            self._to_cpu(e)
            if conds is not None:
                self.m.conds = conds.to("cpu")
            return fn(self.m)


def cmd_probe():
    torch = _torch()
    d = {"torch": torch.__version__, "cuda": torch.cuda.is_available(), "device": pick_device(), "python": sys.version.split()[0]}
    if torch.cuda.is_available():
        p = torch.cuda.get_device_properties(0)
        d.update(gpu=p.name, vram_gb=round(p.total_memory / 2 ** 30, 1), capability=f"{p.major}.{p.minor}")
    d["mps"] = bool(getattr(torch.backends, "mps", None) and torch.backends.mps.is_available())
    try:
        import chatterbox
        d["chatterbox"] = chatterbox.__version__
    except Exception as e:
        d["chatterbox_error"] = f"{type(e).__name__}: {str(e)[:200]}"
    say(probe=d)


def cmd_download(spec_path):
    spec = json.load(open(spec_path, encoding="utf-8"))
    t = time.time()
    p = local_dir(spec, download=True)
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs)
    say(downloaded=spec["repo"], path=p, bytes=size, seconds=round(time.time() - t, 1))


def do_prepare(job, E, load_s):
    """job: {engine, spec, prompt, conds_out, check: {wav, windows: [[s, e], ...]}}"""
    torch = _torch()
    with torch.inference_mode():
        if job["engine"] == "turbo":
            E.run(lambda m: m.prepare_conditionals(job["prompt"], norm_loudness=True))
        else:
            E.run(lambda m: m.prepare_conditionals(job["prompt"], exaggeration=0.5))
    E.m.conds.save(job["conds_out"])
    res = {"conds": job["conds_out"], "device": E.device, "load_s": load_s}
    chk = job.get("check")
    if chk and chk.get("windows"):                       # one voice only? the voice encoder's embedding of every ~3 s window
        import librosa
        y, _ = librosa.load(chk["wav"], sr=16000)
        wins = [y[int(a * 16000):int(b * 16000)] for a, b in chk["windows"]]
        keep = [i for i, w in enumerate(wins) if len(w) >= 16000]
        if keep:
            emb = E.m.ve.embeds_from_wavs([wins[i] for i in keep], sample_rate=16000)
            res["speaker"] = [{"s": chk["windows"][i][0], "e": chk["windows"][i][1], "emb": [round(float(x), 5) for x in row]}
                              for i, row in zip(keep, emb)]
    say(prepared=res)


def do_synth(job, E, load_s):
    """job: {engine, spec, conds, chunks: [{i, text, seed}], out_dir, language, cfg_weight, exaggeration, temperature}"""
    import soundfile as sf
    torch = _torch()
    if job["conds"] == "builtin":                         # the engine's own demo voice (setup speed test only)
        E.m.conds = E.builtin
    else:
        E.m.conds = conds_cls(job["engine"]).load(job["conds"], map_location=E.device).to(E.device)
    say(event="loaded", device=E.device, load_s=load_s, chunks=len(job["chunks"]))
    os.makedirs(job["out_dir"], exist_ok=True)
    n, t_all, audio_all = len(job["chunks"]), time.time(), 0.0
    for k, ch in enumerate(job["chunks"]):
        torch.manual_seed(int(ch.get("seed", 0)))
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(int(ch.get("seed", 0)))
        t = time.time()

        def gen(m):
            with torch.inference_mode():
                if job["engine"] == "turbo":
                    return m.generate(ch["text"], temperature=float(job.get("temperature", 0.8)))
                return m.generate(ch["text"], language_id=job.get("language") or "en",
                                  exaggeration=float(job.get("exaggeration", 0.5)), cfg_weight=float(job.get("cfg_weight", 0.5)),
                                  temperature=float(job.get("temperature", 0.8)))
        wav = E.run(gen)
        a = wav.squeeze(0).detach().cpu().numpy().astype("float32")
        out = os.path.join(job["out_dir"], f"chunk_{ch['i']:04d}_{int(ch.get('seed', 0))}.wav")
        sf.write(out, a, E.m.sr, subtype="PCM_16")
        took, secs = time.time() - t, len(a) / E.m.sr
        audio_all += secs
        say(chunk=ch["i"], done=k + 1, n=n, file=out, audio_s=round(secs, 2), took=round(took, 2), device=E.device)
    say(finished=True, device=E.device, load_s=load_s, gen_s=round(time.time() - t_all, 1), audio_s=round(audio_all, 1))


def cmd_prepare(job_path):
    job = json.load(open(job_path, encoding="utf-8"))
    E = Engine(job["engine"], job["spec"])
    do_prepare(job, E, E.load_s)


def cmd_synth(job_path):
    job = json.load(open(job_path, encoding="utf-8"))
    E = Engine(job["engine"], job["spec"])
    do_synth(job, E, E.load_s)


def cmd_serve():
    """the warm worker: ONE engine stays loaded; requests arrive one per stdin line, results go to stdout"""
    cache = {}
    say(event="serving", pid=os.getpid())
    while True:
        line = sys.stdin.readline()
        if not line:                                      # the parent closed the pipe (or died): free the GPU
            break
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            continue
        if req.get("cmd") == "quit":
            break
        rid = req.get("rid")
        try:
            job = req.get("job") or {}
            E, load_s = cache.get(job["engine"]), 0.0
            if E is None:                                 # another engine was loaded: drop it first (one model on the GPU)
                for k in list(cache):
                    cache.pop(k)
                import gc
                gc.collect()
                torch = _torch()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                E = cache[job["engine"]] = Engine(job["engine"], job["spec"])
                load_s = E.load_s
            {"synth": do_synth, "prepare": do_prepare}[req["cmd"]](job, E, load_s)
            say(rid=rid, end=True)
        except Exception as e:
            import traceback
            traceback.print_exc()
            say(rid=rid, end=True, error=f"{type(e).__name__}: {str(e)[:400]}")
            sys.exit(3)                                   # a fresh process for the next job (a failed CUDA call can break the context)


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if not a:
            sys.exit(__doc__)
        {"probe": lambda: cmd_probe(), "download": lambda: cmd_download(a[1]), "prepare": lambda: cmd_prepare(a[1]),
         "synth": lambda: cmd_synth(a[1]), "serve": lambda: cmd_serve()}[a[0]]()
    except SystemExit:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        say(error=f"{type(e).__name__}: {str(e)[:400]}")
        sys.exit(2)
