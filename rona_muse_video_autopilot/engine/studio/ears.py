# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""EARS (BETA, optional): a listening layer for the sound pass. earshot 0.4.0 (MIT, Leon Lin, github.com/Leonxlnx/earshot, pinned
commit) hears sounds on the CPU: two audio models (LAION CLAP, Apache-2.0, + an AudioSet tagger, BSD-3-Clause; analysis only,
nothing of them ends up in a video) and a plain onset detector. It lives in its OWN venv (.venv_ears, torch CPU) - the studio
never imports it: it talks to one subprocess (studio/ears_worker.py) and falls back to the normal sound pass whenever anything goes
wrong. Members without it get exactly the old behaviour.

  python -m studio.ears setup        (= python -m studio.sounddesign ears setup) one-time install: .venv_ears + PyTorch CPU +
                                     earshot + its two models (1.1 GB) into library/ears_cache - about 2.4 GB on disk plus up to
                                     0.5 GB of decoded-audio cache that cleans itself, ~1.6 GB download, 5-20 min. Never runs by
                                     itself (not during a render, not on an update). Run it again to repair a half-finished install
  python -m studio.ears status       what is installed / missing, the sizes, what the sound pass does with it
  python -m studio.ears match <file> "<what>"    one check by hand: z score + verdict (cached)

What the sound pass does with it (measured on this PC 2026-10-25, i5-12450H, fp32 CPU - numbers in the comments below):
  1. fetch (a soft gate): every web sound `sounddesign fetch "<what>"` downloads is heard after the trim against two phrasings,
     "a <what>" and "the sound of a <what>". Only when BOTH score z < 2.4 is it set aside: moved to library/sfx_web/_rejected/
     with its scores (never deleted, never remembered as bad - the next fetch hears it again) and the next candidate is tried;
     2.4-2.8 is kept with a WEAK flag, >= 2.8 kept; the score goes into library/sfx_web/INDEX.json ("ears"). Short UI / foley
     requests (clicks, kicks, dings, taps, punches, glass ...) are not checked: the models confuse those (right description first
     only 44 % of the time on the library's UI sounds). One earshot process per fetch COMMAND, started at its first download (the
     model loads while that file downloads: ~20-60 s once); several sounds in one command share it. Another ears job on this PC =
     that fetch is not checked (one line says so), never a wait.
  2. listen (a REPORT, opt-in): `sounddesign listen <slug>`, `apply <slug> <video> --ears` or env RONA_EARS_LISTEN=1: earshot's onset
     detector + cue sync (no AI model) hears the effects stem - is each cue's sound there at its moment? -> sound/ears.md +
     ears.json. Never a WARN in check / brief / gaps.
  NOT used (measured, not worth it): "buried in the mix" from earshot's mix timeline (its prominence is the broadband rise at the
  NEAREST onset: on reaper_v35_promo + stick_long_demo_cozy that onset was often a syllable or a music hit, so audible effects were
  flagged and masked ones passed), picking library files by ear inside `auto` (the wording of the description moved the order more
  than the files differed; every click scored "no match" for "a soft UI button tap"; the used impact ranked #40 of 52 for "a punchy
  impact hit"), critique as a gate (its norms come from music-led launch films, not voice-over videos).
Env: RONA_NO_EARS=1 = off everywhere (kill switch); RONA_EARS_LISTEN=1 = every apply listens; RONA_EARS_THREADS = torch threads
(default earshot's min(4, cores / 2); use 2 next to a render). One model job at a time per PC (library/ears_cache/.ears.lock);
the models never download during a sound pass (EARSHOT_OFFLINE=1 outside setup)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, hashlib, json, os, platform, queue, re, shutil, subprocess, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = os.path.join(ROOT, ".venv_ears")
HOME = os.path.join(ROOT, "library", "ears_cache")                  # EARSHOT_HOME: models (hf/), embeddings (emb/), decoded audio
REQ = os.path.join(ROOT, "tools", "ears_requirements.txt")
CONS = os.path.join(ROOT, "tools", "ears_constraints.txt")          # every other package of the tested install, pinned too
WORKER = os.path.join(ROOT, "studio", "ears_worker.py")
COMMIT = "591fa3e028032e6dce56620a20e932e35667e8d8"                 # earshot v0.4.0, MIT - installed from GitHub, never vendored
EARSHOT_GIT = f"earshot @ git+https://github.com/Leonxlnx/earshot@{COMMIT}"
EARSHOT_ZIP = f"earshot @ https://github.com/Leonxlnx/earshot/archive/{COMMIT}.zip"    # the same commit without git
PYPI = "https://pypi.org/simple"
TORCH = {"cpu": {"pk": ["torch==2.14.1+cpu"], "idx": "https://download.pytorch.org/whl/cpu"},     # Windows / Linux: CPU build
         "mac": {"pk": ["torch==2.14.1"], "idx": None}}                                           # Apple Silicon: PyPI
PYTHONS = ("3.12", "3.13")      # numpy 2.5.4 / scipy 1.18.1 / librosa 1.0.0 need 3.12+ (resolution tested for 3.12 + 3.13)
MAC_MIN = 14                    # torch 2.14.1 has macOS wheels for 14.0+ (arm64) only
# the files earshot itself pins next to the weights (earshot/config.py PINS): a cache with only the weights is NOT ready
MODELS = {"CLAP (laion/larger_clap_general, Apache-2.0)": ("models--laion--larger_clap_general", ("model.safetensors", "pytorch_model.bin"),
                                                         ("config.json", "preprocessor_config.json", "merges.txt", "special_tokens_map.json",
                                                          "tokenizer.json", "tokenizer_config.json", "vocab.json")),
          "AudioSet tagger (MIT/ast-finetuned-audioset, BSD-3-Clause)": ("models--MIT--ast-finetuned-audioset-10-10-0.4593", ("model.safetensors",),
                                                                        ("config.json", "preprocessor_config.json"))}
DECODED_GB = (0.5, 0.25)        # earshot's decoded-audio cache: pruned back to 0.25 GB once it passes 0.5 GB (and files > 14 days)
SIZE = {"download_gb": 1.6, "disk_gb": 2.4}                          # measured: .venv_ears 1.3 GB + models 1.1 GB

# fetch check (2026-10-25): 108 right request / file pairs (50 library + private recordings trimmed like a download, 20 real
# downloads; 2-3 wordings each) and 481 wrong-kind pairs. Rejecting when the BEST of "a <what>" / "the sound of a <what>" is
# < 2.4: 94.6 % of the wrong-kind pairs set aside, 6 of the 108 right pairs (5 of them on 3 files that do not sound like their
# label to the models; 1 of the other 103). The single phrasing < 2.0 (the first beta): 94.0 % and 7 of 108 (2 of 103).
KEEP_Z = 2.8                    # >= : kept
REJECT_Z = 2.4                  # <  (every phrasing): set aside, the next candidate is tried; in between: kept + flagged "weak"
SILENT_DBFS = -70.0             # a near-silent file scores meaninglessly: set aside
FOLEY = re.compile(r"\b(clicks?|clicking|kicks?|kicking|taps?|tapping|dings?|pops?|popping|buttons?|keys?|keyboards?|typing|typewriters?|"
                   r"switch(es)?|toggles?|knocks?|knocking|footsteps?|steps?|punch(es)?|punching|glass|thuds?|slaps?|claps?|clapping|"
                   r"snaps?|ticks?|ticking|beeps?|beeping|blips?|shutters?|notifications?|ui)\b", re.I)   # whole words: not dingo / typhoon / steppe
BUSY = "another ears job is running on this PC"
# listen: earshot's cue sync on the effects stem (no model). OFF_MS = a non-whoosh cue further off than this is listed
OFF_MS = 150
MAX_LISTEN_S = 1200             # longer videos: listen is skipped (one line says so; the stem is not even written)
WINDOW_S = 240                  # files over 300 s are heard in 240 s windows, each inside +-CTX_S of context (bounded RAM)
CTX_S = 30.0
FIRST_S = 300                   # a call that may load a model: 40-65 s on this PC (PyTorch import ~24 s + CLAP ~17 s), 72 s+ cold
SECRET = re.compile(r"KEY|TOKEN|SECRET|PASSW|COOKIE|CREDENTIAL|^RONA_PROX", re.I)     # never handed to the earshot process
_AV = {}


def _truthy(v):
    return str(v or "").strip().lower() in ("1", "true", "on", "yes")


def venv_python():
    return os.path.join(VENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(VENV, "bin", "python")


def disabled():
    return _truthy(os.environ.get("RONA_NO_EARS"))


def _models_missing():
    """[model name: what is missing] - every model needs one snapshot holding its weights AND the config / tokenizer files"""
    out = []
    for name, (d, weights, files) in MODELS.items():
        snaps = glob.glob(os.path.join(HOME, "hf", d, "snapshots", "*"))
        best = None
        for s in snaps:
            miss = ([] if any(os.path.exists(os.path.join(s, w)) for w in weights) else [weights[0]]) + \
                   [f for f in files if not os.path.exists(os.path.join(s, f))]
            if best is None or len(miss) < len(best):
                best = miss
        if best is None or best:
            out.append(f"{name.split(' (')[0]}: " + (", ".join(best) if best else "not downloaded"))
    return out


def _models_ok():
    return not _models_missing()


def _site_packages():
    return glob.glob(os.path.join(VENV, "Lib", "site-packages")) + glob.glob(os.path.join(VENV, "lib", "python3*", "site-packages"))


def _dist(name):
    """installed version of a package in .venv_ears from its dist-info folder name (no subprocess, no import)"""
    for sp in _site_packages():
        for d in glob.glob(os.path.join(sp, f"{name}-*.dist-info")):
            return os.path.basename(d)[len(name) + 1:-len(".dist-info")]
    return None


def _missing():
    """what a complete install still lacks, in plain words ([] = complete)"""
    m = []
    if not os.path.exists(venv_python()):
        m.append(f"the {os.path.basename(VENV)} python")
    else:
        if not _dist("torch"):
            m.append("PyTorch")
        if not _dist("earshot"):
            m.append("earshot")
    m += ["model " + x for x in _models_missing()]
    if not os.path.exists(WORKER):
        m.append("studio/ears_worker.py")
    return m


def available(refresh=False):
    """ears can run: .venv_ears with PyTorch + earshot in it, both models complete in library/ears_cache, and not switched off
    (RONA_NO_EARS=1). Cheap (a few file checks, cached per process) - safe on every sound pass"""
    if disabled():
        return False
    if refresh or "ok" not in _AV:
        _AV["ok"] = not _missing()
    return _AV["ok"]


def _env(offline=True):
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith("PYTHON") and not SECRET.search(k)}
    e.update(EARSHOT_HOME=HOME, HF_HUB_DISABLE_TELEMETRY="1")
    if offline:                                                     # a sound pass never starts a hidden 1.1 GB download
        e.update(EARSHOT_OFFLINE="1", HF_HUB_OFFLINE="1")
    else:
        for k in ("EARSHOT_OFFLINE", "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE"):
            e.pop(k, None)
    if os.environ.get("RONA_EARS_THREADS", "").strip().isdigit():
        e["EARSHOT_THREADS"] = os.environ["RONA_EARS_THREADS"].strip()
    return e


def _nowin():
    return {"creationflags": 0x08000000} if os.name == "nt" else {}    # no console window for the helper process


def _cmd(*a):
    """the ears python, isolated (-I: no studio folder on sys.path, no PYTHON* env) in UTF-8 mode"""
    return [venv_python(), "-I", "-X", "utf8", *a]


def _jr(p, d=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _w(p, d):
    """atomic JSON write (a reader never sees half a file; Windows: retried while a reader holds it)"""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    for _ in range(20):
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            time.sleep(0.05)
    os.replace(tmp, p)


# ------------------------------------------------------------------ one model job per PC (the models take 1.2-1.9 GB of RAM)
class _Lock:
    """PC-wide file lock (msvcrt / fcntl): the OS frees it when the process ends, so it can never stay stuck"""
    def __init__(self, name):
        self.path, self.fh = os.path.join(HOME, name), None

    def _try(self):
        os.makedirs(HOME, exist_ok=True)
        fh = open(self.path, "a+b")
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
        self.fh = fh
        return True

    def acquire(self, wait=0.0):
        end = time.time() + max(0.0, wait)
        while not self._try():
            if time.time() >= end:
                return False
            time.sleep(0.5)
        return True

    def release(self):
        if self.fh:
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


# ------------------------------------------------------------------ the earshot process (a model stays warm for one job)
class Worker:
    """one earshot process for one job (a fetch command, a listen): started on the first call, killed on close / timeout. Every
    failure is an answer of None (the sound pass then carries on as without ears) and a reason in .err / .last_error.
    lock=True (model jobs): holds the PC's ears lock; a busy lock is remembered (.busy, .err = BUSY), so every later call answers
    None at once - never a second wait. lock=False: jobs without a model (listen's cue sync)"""
    def __init__(self, wait=0.0, warm=False, lock=True):
        self.wait, self.warm, self.use_lock = wait, warm, lock
        self.p, self.q, self.n, self.logf = None, queue.Queue(), 0, None
        self.err = self.last_error = self.version = None
        self.busy, self.loaded, self.timed_out, self.calls = False, False, False, 0
        self.lock = _Lock(".ears.lock")

    def start(self, wait=None):
        if self.p:
            return True
        if self.err:
            return False
        if not available():
            self.err = "ears is not installed" if not disabled() else "ears is switched off (RONA_NO_EARS=1)"
            return False
        if self.use_lock and not self.lock.fh and not self.lock.acquire(self.wait if wait is None else wait):
            self.busy, self.err = True, BUSY                         # remembered: later calls never wait again
            return False
        try:
            self.logf = self.logf or open(os.path.join(HOME, "worker.log" if self.use_lock else "worker_listen.log"), "w",
                                          encoding="utf-8", errors="replace")
            self.p = subprocess.Popen(_cmd(WORKER, *(["--warm"] if self.warm else [])), cwd=HOME, env=_env(), stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=self.logf, text=True, encoding="utf-8", errors="replace",
                                      bufsize=1, **_nowin())
        except OSError as e:
            self.err = f"could not start the ears python: {e}"
            self.p = None
            self.lock.release()
            return False
        self.q = queue.Queue()
        threading.Thread(target=self._read, args=(self.p, self.q), daemon=True).start()
        return True

    @staticmethod
    def _read(p, q):
        try:
            for line in p.stdout:
                q.put(line)
        except Exception:                                           # noqa: BLE001 - the pipe closed under us
            pass
        q.put(None)

    def _log_tail(self):
        try:
            with open(os.path.join(HOME, "worker.log" if self.use_lock else "worker_listen.log"), encoding="utf-8", errors="replace") as f:
                return " | ".join(x.strip() for x in f.read().strip().splitlines()[-3:])[-300:]
        except OSError:
            return ""

    def call(self, op, timeout=60.0, **kw):
        """the worker's answer (a dict) or None"""
        if not self.start():
            return None
        if self.use_lock and not self.loaded:                       # a model job: this call may be the one that loads the model
            timeout = max(timeout, FIRST_S)                         # (earshot's own result cache can answer the first calls without it)
        self.n += 1
        self.calls += 1
        rid = self.n
        try:
            self.p.stdin.write(json.dumps(dict(kw, id=rid, op=op), ensure_ascii=True) + "\n")
            self.p.stdin.flush()
        except (OSError, ValueError):
            self._fail("the ears process stopped: " + self._log_tail())
            return None
        t0 = time.time()
        end = t0 + timeout
        while True:
            try:
                line = self.q.get(timeout=max(0.01, end - time.time()))
            except queue.Empty:
                self.timed_out = True
                self._fail(f"no answer within {timeout:.0f} s")
                return None
            if line is None:
                self._fail("the ears process stopped: " + self._log_tail())
                return None
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if "ready" in d:
                if not d["ready"]:
                    self._fail(d.get("error") or "earshot does not start")
                    return None
                self.version = d.get("version")
                continue
            if "warmed" in d:                                       # --warm: the model is in memory now
                self.loaded = True
                continue
            if d.get("id") != rid:
                continue
            if time.time() - t0 > 8:                                # that call loaded the model
                self.loaded = True
            if d.get("ok"):
                return d.get("result")
            self.last_error = d.get("error")                        # one bad file: the process carries on
            return None

    def _fail(self, why):
        self.err = why
        self._kill()

    def revive(self):
        """after a timeout or a crash (max 3 times): the next call starts a fresh process (the lock, if held, is kept); False when it cannot (busy, the ears
        python does not start, earshot does not import)"""
        died = (self.err or "").startswith("the ears process stopped")       # a crash: the next window gets a fresh process too
        if self.busy or not (self.timed_out or died) or getattr(self, "revives", 0) >= 3:
            return False
        self.revives = getattr(self, "revives", 0) + 1
        self._kill()
        self.err, self.timed_out, self.loaded = None, False, False
        return True

    def _kill(self):
        p, self.p = self.p, None
        if not p:
            return
        if p.poll() is None:
            if os.name == "nt":                                     # the venv python.exe is a launcher: end its child too
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, **_nowin())
            try:
                p.kill()
            except OSError:
                pass
        try:
            p.wait(5)
        except Exception:                                           # noqa: BLE001
            pass

    def close(self):
        p = self.p
        if p and p.poll() is None and self.calls and not self.timed_out:   # it answered: let it end cleanly (else kill it at once)
            try:
                p.stdin.write(json.dumps({"op": "quit"}) + "\n")
                p.stdin.flush()
                p.stdin.close()
                p.wait(8)
            except Exception:                                       # noqa: BLE001
                pass
        self._kill()
        if self.logf:
            try:
                self.logf.close()
            except OSError:
                pass
            self.logf = None
        if self.lock.fh:
            self.lock.release()
            prune()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


# ------------------------------------------------------------------ cached checks
CACHE = os.path.join(HOME, "studio_scores.json")
_C = {}


def _ckey(op, path, *extra):
    st = os.stat(path)
    ap = os.path.abspath(path)
    return hashlib.sha1(json.dumps([op, ap.lower() if os.name == "nt" else ap, st.st_size, st.st_mtime_ns, COMMIT, *extra]).encode()).hexdigest()[:24]


def _cache():
    if "d" not in _C:
        _C["d"] = _jr(CACHE, {}) or {}
    return _C["d"]


def _cache_put(k, v):
    d = _cache()
    d[k] = dict(v, at=int(time.time()))
    if len(d) > 6000:                                               # keep the newest 4000
        for old in sorted(d, key=lambda x: d[x].get("at", 0))[:len(d) - 4000]:
            d.pop(old, None)
    try:
        _w(CACHE, d)
    except OSError:
        pass


def match(path, query, worker=None, timeout=60.0):
    """{"z" (the best phrasing), "verdict", "query" (that phrasing), "zs" {phrasing: z}, "peak_dbfs", "like", "cached"}: how well
    one sound matches one or several descriptions (earshot's calibrated z), or None (not installed, busy, failed). Cached on disk
    per (file path + size + mtime, descriptions): a repeat costs no process"""
    qs = [query] if isinstance(query, str) else list(query)
    try:
        k = _ckey("match", path, *qs)
    except OSError:
        return None
    hit = _cache().get(k)
    if hit:
        return dict(hit, cached=True)
    own = worker is None
    w = worker or Worker(wait=120)
    try:
        r = w.call("match", timeout=timeout, path=os.path.abspath(path), query=qs)
    finally:
        if own:
            w.close()
    if not r or r.get("z") is None:
        return None
    zs = {q: round(float(z), 2) for q, z in (r.get("zs") or []) if z is not None}
    v = {"z": round(float(r["z"]), 2), "verdict": r.get("verdict"), "query": r.get("query") or qs[0], "zs": zs or {qs[0]: round(float(r["z"]), 2)},
         "peak_dbfs": r.get("peak_dbfs"), "like": ", ".join(f"{t} (z {z:+.1f})" for t, z in (r.get("like") or []) if t)}
    _cache_put(k, v)
    return dict(v, cached=False)


def fetch_query(what):
    """the description earshot hears best: a short phrase with an article ('a wolf growl'), the form the thresholds were measured on"""
    w = re.sub(r"\s+", " ", str(what or "").strip())
    return w if re.match(r"(a|an|the)\b", w, re.I) else ("an " if w[:1].lower() in "aeiou" else "a ") + w


def fetch_queries(what):
    """the phrasings a download is heard against: 'a wolf growl', 'the sound of a wolf growl' (a sound is set aside only when every
    one of them is clearly wrong)"""
    q = fetch_query(what)
    return [q, "the sound of " + (q if not q.lower().startswith("the sound of") else q[13:])]


def judge(r):
    """keep / weak / reject for one fetch check on the BEST phrasing (None = could not check)"""
    if not r:
        return None
    if r.get("peak_dbfs") is not None and r["peak_dbfs"] < SILENT_DBFS:
        return "reject"
    return "reject" if r["z"] < REJECT_Z else "weak" if r["z"] < KEEP_Z else "keep"


class FetchGate:
    """hears every sound one `sounddesign fetch` command downloads against what was asked for. The earshot process starts only
    when a file is actually downloaded (prepare(), right before the download: the model loads meanwhile) and stays warm for the
    whole command (several sounds share it); it holds the PC's ears lock until close(). A busy lock = this fetch is not checked:
    one line says so, no wait"""
    def __init__(self, worker=None, log=print):
        self.own = worker is None                                   # a caller's worker (a test) stays open
        self.w, self.log, self.said = worker, log, False
        self.what = self.queries = None
        self.skip = False

    def ask(self, what):
        """the request the next downloads are for (one fetch command may ask for several sounds)"""
        self.what, self.queries = what, fetch_queries(what)
        self.skip = bool(FOLEY.search(str(what)))
        return self

    @property
    def query(self):
        return self.queries[0] if self.queries else None

    def _worker(self):
        if self.w is None:
            self.w = Worker(wait=0, warm=True)
        return self.w

    def _busy_line(self):
        if self.w is not None and self.w.busy and not self.said:
            self.said = True
            self.log(f"[sound] ears: {BUSY} - this fetch's downloads are not checked by ear (no wait)")

    def prepare(self):
        """a download starts now: start the earshot process (no wait for the lock) so its model loads while the file downloads"""
        if self.skip:
            return
        w = self._worker()
        if not w.p and not w.err:
            w.start(wait=0)
        self._busy_line()

    def check(self, path):
        """{"decision": keep|weak|reject, "z", "zs", "verdict", "query", "like"} | {"skipped": why} | {"unchecked": why}"""
        if self.skip:
            return {"skipped": "short UI / foley sound - ears cannot tell those apart reliably"}
        w = self._worker()
        r = match(path, self.queries, worker=w)
        if not r:
            self._busy_line()
            return {"unchecked": w.err or w.last_error or "ears did not answer"}
        out = {"decision": judge(r), "z": r["z"], "zs": r.get("zs"), "verdict": r["verdict"], "query": r.get("query") or self.query}
        if r.get("like"):
            out["like"] = r["like"]
        if r.get("peak_dbfs") is not None and r["peak_dbfs"] < SILENT_DBFS:
            out["why"] = "near-silent"
        return out

    def park(self):
        """a long wait comes (another YouTube job holds the PC's YouTube lock): free the model and the PC's ears lock now; the
        next download starts a fresh process"""
        if self.own and self.w is not None and self.w.p and not self.w.busy:
            self.w.close()
            self.w = None

    def close(self):
        if self.w and self.own:
            self.w.close()


def windows(total, size=WINDOW_S):
    """[(start, end)] for listen: one piece up to 300 s, else windows (each heard inside +-CTX_S of context)"""
    if total <= 300:
        return [(None, None)]
    out, a = [], 0.0
    while a < total - 0.5:
        out.append((round(a, 2), round(min(total, a + size), 2)))
        a += size
    return out


def cuesync(path, cues, start=None, end=None, worker=None, timeout=None, total=None):
    """earshot's cue sync on one window of an effects stem (no AI model): {"items", "stats", "heard_s", "seconds"} or None"""
    own = worker is None
    w = worker or Worker(lock=False)
    span = ((end - start) if end is not None else (total or 300)) + (2 * CTX_S if end is not None else 0)
    try:
        return w.call("cuesync", timeout=timeout or listen_timeout(span, first=not w.calls), path=os.path.abspath(path), cues=cues,
                      start=start, end=end, ctx=CTX_S)
    finally:
        if own:
            w.close()


def listen_timeout(audio_s, first=False):
    """seconds one cue-sync call may take: the onset detector ran at ~0.2x real time on this PC under load (73 s stem: 15 s), so
    1.0x leaves room for a 5x slower laptop; the first call also starts the ears python (~5 s, longer on a cold disk)"""
    return 90 + 1.0 * audio_s + (60 if first else 0)


def prune(keep_days=14, max_gb=DECODED_GB[0], to_gb=DECODED_GB[1]):
    """earshot's decoded-audio cache has no cleanup of its own: drop files older than keep_days, then the oldest until it is under
    to_gb when it grew over max_gb. Never follows links"""
    d = os.path.join(HOME, "decoded")
    if not os.path.isdir(d):
        return 0
    fs = []
    for dp, dn, fn in os.walk(d):
        dn[:] = [x for x in dn if not os.path.islink(os.path.join(dp, x))]
        for f in fn:
            p = os.path.join(dp, f)
            try:
                st = os.lstat(p)
            except OSError:
                continue
            if not os.path.islink(p):
                fs.append((st.st_mtime, st.st_size, p))
    now, freed, total = time.time(), 0, sum(s for _, s, _ in fs)
    for mt, sz, p in sorted(fs):                                    # oldest first
        old = now - mt > keep_days * 86400
        big = total > max_gb * 2 ** 30 and total - freed > to_gb * 2 ** 30
        if not (old or big):
            break
        try:
            os.remove(p)
            freed += sz
        except OSError:
            pass
    return freed


# ------------------------------------------------------------------ setup / status
def _dir_gb(p):
    t = 0
    for dp, dn, fn in os.walk(p):
        dn[:] = [x for x in dn if not os.path.islink(os.path.join(dp, x))]
        for f in fn:
            try:
                t += os.lstat(os.path.join(dp, f)).st_size
            except OSError:
                pass
    return t / 2 ** 30


def _pyver(exe):
    """'3.12' of a python executable, or None when it does not run"""
    try:
        p = subprocess.run([exe, "-c", "import sys;print('%d.%d' % sys.version_info[:2])"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout.strip() if p.returncode == 0 else None


def _guard_platform():
    """stop BEFORE any download where the pinned PyTorch cannot install (each would fail at step 2 on every re-run)"""
    if sys.platform != "darwin":
        return
    if platform.machine().lower() not in ("arm64", "aarch64"):
        raise SystemExit("[ears] Intel Macs cannot run ears (PyTorch has no new builds for them) - the sound pass works the same without it.")
    v = platform.mac_ver()[0] or ""
    try:
        major = int(v.split(".")[0])
    except ValueError:
        return
    if major < MAC_MIN:
        raise SystemExit(f"[ears] ears needs macOS {MAC_MIN} (Sonoma) or newer - this Mac runs macOS {v}, and the PyTorch build ears uses "
                         f"has no version for it. Nothing was downloaded. The sound pass works the same without ears.")


def _has_pip():
    return subprocess.run([venv_python(), "-m", "pip", "--version"], capture_output=True).returncode == 0


def _ensure_venv(base, ver, log, run):
    """.venv_ears with a working python of the right version AND pip: made when missing, broken (its Python was removed) or of
    another version; a venv whose pip never arrived (a setup stopped while it was made) gets pip back (ensurepip, else re-made)"""
    venv = os.path.basename(VENV)
    again = f" (still failing: delete the {venv} folder, then run setup again)"
    if _pyver(venv_python()) not in PYTHONS:
        run([base, "-m", "venv", "--clear", VENV], f"1/5 creating {venv} (Python {ver})", hint=again)
    if not _has_pip():
        log(f"[ears] 1/5 {venv} has no pip (an interrupted setup) - restoring it")
        if subprocess.run([venv_python(), "-m", "ensurepip", "--upgrade"], cwd=ROOT, capture_output=True).returncode or not _has_pip():
            run([base, "-m", "venv", "--clear", VENV], f"1/5 re-creating {venv} (Python {ver})", hint=again)
            if not _has_pip():
                raise SystemExit(f"[ears] {venv} still has no pip - delete the {venv} folder, then run setup again")


def setup(log=print):
    """create .venv_ears, install PyTorch CPU + the pinned libraries + earshot (pinned commit), download its two models into
    library/ears_cache, test one sound. Re-running continues where it stopped and repairs a half-made venv"""
    _guard_platform()
    lk = _Lock(".setup.lock")
    if not lk.acquire(0):
        raise SystemExit("[ears] setup is already running on this PC - wait for it to finish")
    try:
        return _setup(log)
    finally:
        lk.release()
        available(refresh=True)


def _setup(log):
    t0 = time.time()
    base = getattr(sys, "_base_executable", None) or sys.executable
    ver = _pyver(base)
    if ver not in PYTHONS:
        raise SystemExit(f"[ears] needs Python {' or '.join(PYTHONS)} (found {ver or 'none'} at {base}): the pinned libraries need 3.12+. "
                         "setup.ps1 / setup.sh install 3.12 - nothing was downloaded")
    fl = "mac" if sys.platform == "darwin" else "cpu"
    T = TORCH[fl]
    venv = os.path.basename(VENV)
    log(f"[ears] setup: earshot {COMMIT[:7]} (MIT, Leon Lin - github.com/Leonxlnx/earshot) + PyTorch CPU into {venv}, "
        f"separate from the editor's .venv (the editor never loads it)")
    log(f"[ears] DOWNLOAD about {SIZE['download_gb']} GB once (PyTorch CPU, libraries, two audio models of 1.1 GB); about "
        f"{SIZE['disk_gb']} GB on disk + up to {DECODED_GB[0]} GB of decoded-audio cache that cleans itself; "
        f"~{SIZE['download_gb'] * 1024 / 6 / 60:.0f} min at 50 Mbit/s, ~{SIZE['download_gb'] * 1024 / 1.2 / 60:.0f} min at 10 Mbit/s")
    have_gb = (_dir_gb(VENV) if os.path.isdir(VENV) else 0) + (_dir_gb(os.path.join(HOME, "hf")) if os.path.isdir(os.path.join(HOME, "hf")) else 0)
    free = shutil.disk_usage(ROOT).free / 2 ** 30
    need = max(0.3, SIZE["disk_gb"] + DECODED_GB[0] + 0.3 - have_gb)
    log(f"[ears] disk: needs ~{need:.1f} GB more, {free:.0f} GB free")
    if free < need:
        raise SystemExit(f"[ears] not enough free disk space: about {need:.1f} GB needed, {free:.1f} GB free (try: python tools/free_space.py)")

    def run(args, what, env=None, hint=""):
        log(f"[ears] {what}")
        p = subprocess.run(args, cwd=ROOT, env=env or _env(offline=False))
        if p.returncode:
            raise SystemExit(f"[ears] setup step failed: {what} (exit {p.returncode}) - run setup again; it continues where it stopped{hint}")

    again = f" (still failing: delete the {venv} folder, then run setup again)"
    _ensure_venv(base, ver, log, run)
    run([venv_python(), "-m", "pip", "install", "--disable-pip-version-check", "-q", "--upgrade", "pip"], "1/5 updating pip", hint=again)
    pip = lambda *a: [venv_python(), "-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir", *a]
    want = T["pk"][0].split("==")[1]
    if _dist("torch") != want:                                      # its own dependencies pinned too (the constraints file)
        idx = ["--index-url", T["idx"], "--extra-index-url", PYPI] if T["idx"] else []
        run(pip(*T["pk"], "-c", CONS, *idx), f"2/5 PyTorch {want} (CPU) - the biggest download")
    else:
        log(f"[ears] 2/5 PyTorch {want} already installed")
    tv = _dist("torch")
    if not tv:
        raise SystemExit(f"[ears] PyTorch did not install in {venv} - run setup again")
    tcons = os.path.join(VENV, "constraints.txt")
    with open(tcons, "w") as f:
        f.write(f"torch=={tv}\n")                                   # the libraries never swap the torch build
    run(pip("-r", REQ, "-c", CONS, "-c", tcons),
        "3/5 libraries (tools/ears_requirements.txt + every dependency pinned in tools/ears_constraints.txt)")
    dd = [p for sp in _site_packages() for p in glob.glob(os.path.join(sp, "earshot-*.dist-info", "direct_url.json"))]
    if not (dd and COMMIT in json.dumps(_jr(dd[0], {}) or {})):     # git install: vcs_info.commit_id; zip install: the url
        src = EARSHOT_GIT if shutil.which("git") else EARSHOT_ZIP
        run(pip("--no-deps", "--force-reinstall", src), f"4/5 earshot {COMMIT[:7]} (MIT) from GitHub")
    else:
        log(f"[ears] 4/5 earshot {COMMIT[:7]} already installed")
    os.makedirs(HOME, exist_ok=True)
    run(_cmd("-m", "earshot", "doctor", "--fetch", "--out", os.path.join(HOME, "doctor.json")),
        "5/5 the two audio models (~1.1 GB from huggingface.co, pinned revisions) -> library/ears_cache")
    if not available(refresh=True):
        raise SystemExit("[ears] still missing after the download: " + "; ".join(_missing()) + " - run setup again (it continues where it stopped)")
    test = next(iter(sorted(glob.glob(os.path.join(ROOT, "library", "sfx", "whoosh-*.wav")))), None)
    r, t1 = None, time.time()
    if test:
        log("[ears] testing one library sound (the first check loads the models: ~20-70 s)")
        with Worker(wait=120) as w:
            r = w.call("match", path=test, query="a fast whoosh", timeout=FIRST_S)
            err = w.err or w.last_error
        if not r:
            raise SystemExit(f"[ears] the test check failed: {err} - run setup again (details: library/ears_cache/worker.log)")
        log(f"[ears] heard {os.path.basename(test)} as 'a fast whoosh': z {r['z']:+.2f} ({r['verdict']}) in {time.time() - t1:.0f} s")
    info = {"earshot": COMMIT, "torch": tv, "python": ver, "when": time.strftime("%Y-%m-%dT%H:%M:%S"), "setup_s": round(time.time() - t0),
            "venv_gb": round(_dir_gb(VENV), 2), "models_gb": round(_dir_gb(os.path.join(HOME, "hf")), 2),
            "test": {"file": os.path.basename(test), "z": r.get("z")} if r else None}
    _w(os.path.join(HOME, "ready.json"), info)
    log(f"[ears] READY in {info['setup_s'] / 60:.1f} min - {venv} {info['venv_gb']} GB + models {info['models_gb']} GB. The sound pass now "
        f"checks fetched sounds by ear; `python -m studio.sounddesign apply <slug> <video> --ears` adds a listening report. Off: RONA_NO_EARS=1")
    return info


def status(log=print):
    miss = _missing()
    av = available(refresh=True)
    started = os.path.isdir(VENV) or os.path.isdir(os.path.join(HOME, "hf"))
    st = {"available": av, "switched_off": disabled(), "venv": os.path.exists(venv_python()), "earshot": _dist("earshot"),
          "torch": _dist("torch"), "models": _models_ok(), "missing": miss, "ready": _jr(os.path.join(HOME, "ready.json"))}
    if av:
        head = "READY - the sound pass uses it"
    elif not miss and disabled():
        head = "installed, switched off (RONA_NO_EARS=1)"
    elif started:
        head = "INCOMPLETE (a setup that stopped half-way) - missing: " + "; ".join(miss)
    else:
        head = "not installed (optional)"
    log(f"[ears] {head}")
    log(f"  earshot {st['earshot'] or '-'} (MIT, Leon Lin, github.com/Leonxlnx/earshot @ {COMMIT[:7]}), torch {st['torch'] or '-'}, "
        f"venv {os.path.relpath(VENV, ROOT)}: {'yes' if st['venv'] else 'no'}")
    mm = {x.split(":")[0]: x for x in _models_missing()}
    for name in MODELS:
        short = name.split(" (")[0]
        log(f"  model {name}: " + ("complete" if short not in mm else "MISSING " + mm[short].split(": ", 1)[1]))
    if os.path.isdir(HOME):
        parts = {s: _dir_gb(os.path.join(HOME, s)) for s in ("hf", "emb", "decoded") if os.path.isdir(os.path.join(HOME, s))}
        log("  library/ears_cache: " + ", ".join(f"{k} {v:.2f} GB" for k, v in parts.items())
            + f" (decoded audio is pruned back to {DECODED_GB[1]} GB once it passes {DECODED_GB[0]} GB)")
        st["cache_gb"] = {k: round(v, 2) for k, v in parts.items()}
    if av:
        log(f"  uses: fetch checks every download by ear (set aside to library/sfx_web/_rejected only when 'a <what>' AND 'the sound "
            f"of a <what>' score z < {REJECT_Z}; {REJECT_Z}-{KEEP_Z} flagged weak); `sounddesign apply <slug> <video> --ears` writes a "
            "listening report (sound/ears.md)")
    elif started and miss:
        log("  fix: python -m studio.sounddesign ears setup   (run it again: it continues where it stopped)")
    elif not miss and disabled():
        log("  on again: remove RONA_NO_EARS=1")
    else:
        log(f"  install (optional, ~{SIZE['disk_gb']} GB + up to {DECODED_GB[0]} GB cache): python -m studio.sounddesign ears setup")
    return st


def main(a):
    if not a or a[0] not in ("setup", "status", "match", "prune"):
        sys.exit(__doc__)
    if a[0] == "setup":
        setup()
    elif a[0] == "status":
        status()
    elif a[0] == "prune":
        print(f"[ears] freed {prune() / 2 ** 20:.0f} MB of decoded audio")
    else:
        if len(a) < 3:
            sys.exit('match <file> "<what>"')
        if not available():
            sys.exit("[ears] not available: " + ("RONA_NO_EARS=1 is set" if disabled() else "run `python -m studio.sounddesign ears setup` first"))
        qs = fetch_queries(a[2])
        r = match(a[1], qs)
        if not r:
            sys.exit("[ears] the check failed (details: library/ears_cache/worker.log)")
        print(f"[ears] {os.path.basename(a[1])} vs " + " / ".join(f"'{q}' z {z:+.2f}" for q, z in (r.get("zs") or {}).items())
              + f": best {r['z']:+.2f} ({r['verdict']}, {judge(r)}){' [cached]' if r.get('cached') else ''}"
              + (f" - sounds most like {r['like']}" if r.get("like") else ""))


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
