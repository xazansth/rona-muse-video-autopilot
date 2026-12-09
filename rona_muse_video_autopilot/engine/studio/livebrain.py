# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LIVE CLIP WATCHER - the shared "brain" process (V5.1, 2026-11-17): ONE detached process per PC for the heavy models, so RAM does
not grow with the number of streams - a second watch adds its own ~85 MB, never another model. Measured in the first real live test
(2026-11-17, WhisperX base + its aligner on CUDA): the brain's working set 2.4 GB, the PC's free RAM 4.97 -> 3.40 GB;
SigLIP base (GTA watches) adds about 0.8 GB more. Each model is loaded once, only when work arrives and at least 3 GB of RAM are
free; once loaded it keeps working down to 2 GB (room()). Below-normal priority; children inherit it.

  python -m studio.livewatch brain     (started by the first watch: livebrain.ensure(); never by hand)

Every few seconds it:
  1. (every 60 s) the WATCHDOG: a watch that should run (want on) whose process died is resumed (studio.livewatch.resume_dead, at
     most 5 times an hour each) - the watch processes never depend on the page server;
  2. CAPTIONS for the quick clips (Clipping Farm and GTA watches): the words of a clipped moment's window (studio.transcribe, the
     hash cache off) -> live_clips/<id>.srt + brain/said.json {moment id: the words} (the brain is said.json's only writer);
  3. (GTA 6 Stream Farm watches) the idea scorer - studio.livememory: the streamer's words + what is on screen (SigLIP picture /
     scene tags of a frame every 6 s) + the chat's words + the spikes -> idea moments filed in the clip memory.
With less than 3 GB of RAM free it loads no model: "light" mode (chat + loudness only, the captions wait), said in
projects/.live_brain.json ("mode": full | light | off; per watch "modes" + what it "wait"s for - status_for); a model loaded already
keeps working down to 2 GB ("full"), under 2 GB the models are unloaded (unload_if_low) - "light" until there are 3 GB again.
Between 2 and 3 GB nothing new loads (waits()): the words only in a language heard on that stream whose word-timing model is
loaded (a new one is a model load: Japanese ~1.2 GB), a GTA watch's idea scorer only with BOTH models loaded - else that watch waits
doing nothing ("light": the page says "Claude listens: partly") - never a model's work thrown away every few seconds. Every
watch checks about once a minute that the brain runs and starts it again when it ended (ensure). It ends 5 minutes after the last watch ended with nothing left to do, or at
projects/.live_brain.stop (`livewatch stop all`). Output: projects/.live_brain.log.
Tests: RONA_LIVE_FAKE_BRAIN=<json> {"words": [{"w", "s", "e"}] (rec seconds, for every watch), "tags": {"<rec s>": [[phrase, p], ...]},
"scene": {"<rec s>": "gameplay" | "webcam" | "menu" | "brb"}} - no WhisperX, no SigLIP, no download; RONA_LIVE_WATCHDOG_S (0 = off),
RONA_LIVE_BRAIN_IDLE_S."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, json, os, sys, time, traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
LOCK = os.path.join(PROJ, ".live_brain.lock")
STOP = os.path.join(PROJ, ".live_brain.stop")
STATE = os.path.join(PROJ, ".live_brain.json")
LOGF = os.path.join(PROJ, ".live_brain.log")
SPAWNF = os.path.join(PROJ, ".live_brain.spawn")
RAM_GB = 3.0
UNLOAD_GB = 2.0                                           # free RAM under this: the models are unloaded
SPAWN_S = 60.0
_M = {}
_HEARD = {}                                               # watch slug -> {language: times WhisperX heard it} (this process's models)
_SAID_WAIT = {}                                           # watch slug -> the wait the brain's log said last (a line per change)
WAIT_WORDS = {"ram": f"under {UNLOAD_GB:.0f} GB of RAM free the models are unloaded",
              "words": f"the speech model (WhisperX) is not loaded - it loads with {RAM_GB:.0f} GB of RAM free",
              "tags": f"the picture model (SigLIP) is not loaded - it loads with {RAM_GB:.0f} GB of RAM free",
              "lang": f"the word-timing model of this stream's language is not loaded - it loads with {RAM_GB:.0f} GB of RAM free"}


def _rj(p, d=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return d


def _alive(pid):
    from studio.joblock import _alive as a
    try:
        return bool(pid) and a(int(pid))
    except (TypeError, ValueError):
        return False


def running():
    """the brain's pid when it runs, else None"""
    try:
        pid = int(open(LOCK).read().strip() or 0)
    except (OSError, ValueError):
        return None
    return pid if _alive(pid) else None


def ensure():
    """the brain runs (started detached when it does not) -> its pid. Every watch calls it about once a minute (a brain that crashed
    or was killed - out of memory, a model fault - comes back: captions, the GTA idea filing and the watchdog depend on it); a brain
    one of them started less than SPAWN_S ago counts as starting (six watches never start six brains at once)"""
    pid = running()
    if pid:
        return pid
    try:
        sp = json.load(open(SPAWNF, encoding="utf-8")) or {}
    except (OSError, ValueError):
        sp = {}
    if time.time() - float(sp.get("t") or 0) < SPAWN_S and _alive(sp.get("pid")):
        return sp.get("pid")
    from studio import detach
    os.makedirs(PROJ, exist_ok=True)
    with contextlib.suppress(OSError):
        os.remove(STOP)
    p = detach.spawn([sys.executable, "-u", "-m", "studio.livewatch", "brain"], LOGF, cwd=ROOT,
                     env=dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", **{detach.MARK: "studio.livewatch"}))
    with contextlib.suppress(OSError):
        from studio.livesrc import wj
        wj(SPAWNF, {"pid": p.pid, "t": round(time.time(), 1)})
    return p.pid


def unload_if_low(free=None):
    """under UNLOAD_GB of free RAM the models go (WhisperX + its aligner, SigLIP and its text embeddings): the brain works "light"
    until there is room again (DESIGN section 11) - they stayed resident before while the PC ran out of memory -> True when it
    unloaded something"""
    free = free_ram() if free is None else free
    if free >= UNLOAD_GB:
        return False
    gone = False
    for name, attrs in (("studio.transcribe", ("_WX", "_AL")), ("studio.gate", ("_M", "_TXT")), ("studio.livememory", ("_TXT",))):
        mod = sys.modules.get(name)                       # (only what is loaded: nothing is imported for it)
        lock = getattr(mod, "_LOCK", None) if mod else None
        for a in attrs:
            d = getattr(mod, a, None) if mod else None
            if isinstance(d, dict) and d:
                if lock is not None:
                    with lock:
                        d.clear()
                else:
                    d.clear()
                gone = True
    if gone:
        import gc
        gc.collect()
        print(f"[brain] {free:.1f} GB of RAM free - the models are unloaded (light mode until there is room)", flush=True)
    return gone


def status_for(slug):
    """the brain for one watch (its heartbeat -> the page): mode full | light | off - THIS watch's (a GTA watch whose idea scorer
    waits for RAM is "light" while a Clipping Farm watch's captions run "full"), behind = its clips without captions yet, wait =
    what it waits for (a WAIT_WORDS code) while light"""
    st = _rj(STATE, {}) or {}
    if not st or time.time() - float(st.get("t") or 0) > 180 or not _alive(st.get("pid")):
        return {"mode": "off", "behind": None}
    out = {"mode": (st.get("modes") or {}).get(slug) or st.get("mode") or "light", "behind": (st.get("behind") or {}).get(slug)}
    if (st.get("wait") or {}).get(slug):
        out["wait"] = st["wait"][slug]
    return out


def _take_lock():
    from studio.fslock import drop_stale, excl_open
    for _ in range(3):
        try:
            fd = excl_open(LOCK)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            pid = None
            with contextlib.suppress(OSError, ValueError):
                pid = int(open(LOCK).read().strip() or 0)
            if pid and _alive(pid) and pid != os.getpid():
                return False
            if not drop_stale(LOCK):
                return False
    return False


def _low_priority():
    try:
        if os.name == "nt":
            import ctypes
            k = ctypes.windll.kernel32
            k.SetPriorityClass(k.GetCurrentProcess(), 0x00004000)     # BELOW_NORMAL_PRIORITY_CLASS
        else:
            os.nice(10)
    except Exception:                                     # noqa: BLE001
        pass


def free_ram():
    v = os.environ.get("RONA_LIVE_FREE_RAM_FAKE")
    if v:
        return float(v)
    from studio.streamclips import free_ram_gb
    return free_ram_gb()


def fake():
    f = os.environ.get("RONA_LIVE_FAKE_BRAIN")
    if not f:
        return None
    if "fake" not in _M or _M.get("fake_at", 0) < os.path.getmtime(f):
        _M["fake"], _M["fake_at"] = _rj(f, {}) or {}, os.path.getmtime(f)
    return _M["fake"]


def loaded(kind):
    """a model of this kind is in this process already: "words" = WhisperX (studio.transcribe), "tags" = SigLIP (studio.gate) - only
    what is loaded counts (nothing is imported for it)"""
    if kind == "words":
        mod = sys.modules.get("studio.transcribe")
        return bool(mod is not None and getattr(mod, "_WX", None))
    if kind == "tags":
        mod = sys.modules.get("studio.gate")
        return bool(mod is not None and (getattr(mod, "_M", None) or {}).get("m"))
    return False


def room(kind, free=None):
    """RAM for a model's work (2026-11-17 live test + audit, finding G): LOADING it needs RAM_GB (3 GB) free; once loaded it keeps
    working down to UNLOAD_GB (2 GB - under it unload_if_low() unloads it). The 3 GB rule held for the WORK too before: WhisperX
    alone took the PC from 4.97 to 3.40 GB free, and between 2 and 3 GB the loaded models sat idle - captions and the GTA idea filing
    waited with no word said"""
    free = free_ram() if free is None else free
    return free >= RAM_GB or (free >= UNLOAD_GB and loaded(kind))


def _lang_for(slug):
    """under RAM_GB: the language this watch's words are transcribed in - the one WhisperX heard most on this stream (in this brain)
    whose word-timing model (aligner, studio.transcribe._AL) is loaded already -> None: none is. A new aligner is a model LOAD too
    (Japanese ~1.2 GB): untold, WhisperX hears a clip's language itself, and a new one between 2 and 3 GB (the ja / tr seeds, English
    game words, game sound) loaded one - the 3-GB rule broken, the PC pushed under 2 GB, everything unloaded, the cycle again
    (2026-11-17 review of the fixes, finding 2)"""
    mod = sys.modules.get("studio.transcribe")
    al = dict(getattr(mod, "_AL", None) or {}) if mod is not None else {}
    heard = dict(_HEARD.get(slug) or {})
    if not al or not heard:
        return None
    try:
        dev = mod._device()[0]                            # (the aligners of THIS device: after a GPU error the processor's)
    except Exception:                                     # noqa: BLE001
        dev = None
    have = {k[0] for k in al if isinstance(k, tuple) and len(k) == 2 and (dev is None or k[1] == dev)}
    return next((lg for lg in sorted(heard, key=lambda x: -heard[x]) if lg in have), None)


def kinds(w):
    """the models a watch's brain work needs: the captions' words; a GTA 6 Stream Farm watch's idea scorer the pictures too"""
    return ("words", "tags") if (w or {}).get("context") == "gta6" else ("words",)


def waits(slug, need=("words",), free=None):
    """what this watch's brain work waits for now -> a WAIT_WORDS code ("ram" | "words" | "tags" | "lang"), or None: it can run. A
    model LOADS only with RAM_GB free and a loaded one works down to UNLOAD_GB (room()); under RAM_GB the words also need the
    stream's language with its aligner loaded (_lang_for). The GTA idea scorer needs BOTH models: with one alone it did that one's
    work every 3 s for nothing (2026-11-17 review of the fixes, finding 1: WhisperX loaded - it always loads first - and SigLIP not,
    between 2 and 3 GB: the newest part transcribed again and again, never scored, the page saying "listens: yes")"""
    if fake() is not None:
        return None
    free = free_ram() if free is None else free
    if free < UNLOAD_GB:
        return "ram"
    for k in need:
        if not room(k, free):
            return k
    if "words" in need and free < RAM_GB and _lang_for(slug) is None:
        return "lang"
    return None


def mode(w=None):
    """"full" | "light" (chat + loudness only, or some of the work waits for RAM): the brain as a whole (w None: a model can work -
    >= 3 GB free, or a model loaded and >= 2 GB), or ONE watch (w: full only when ALL of its work can run - its captions, a GTA
    watch's idea scorer too: waits())"""
    if fake() is not None:
        return "full"
    free = free_ram()
    if w is not None:
        return "light" if waits(w.get("slug"), kinds(w), free) else "full"
    return "full" if free >= RAM_GB or (free >= UNLOAD_GB and (loaded("words") or loaded("tags"))) else "light"


# ------------------------------------------------------------------------------------------------ the words
def words(slug, a, b):
    """the streamer's words in [a, b] rec seconds -> [{"w", "s", "e"}] in rec seconds, or None (no model / not enough RAM: waits()).
    Under RAM_GB they are transcribed in the language heard on this stream (_lang_for) - never with a new word-timing model"""
    fk = fake()
    if fk is not None:
        return [w for w in fk.get("words") or [] if a <= float(w["s"]) < b]
    free = free_ram()
    if waits(slug, ("words",), free):                     # (3 GB to LOAD WhisperX / an aligner; loaded, they work down to 2 GB)
        return None
    lang = _lang_for(slug) if free < RAM_GB else None     # (with 3 GB: WhisperX hears the language itself, as always)
    from studio import livecut as LC
    from studio import livewatch as LW
    tmp = os.path.join(LW.P(slug, "brain"), f"w_{int(a * 10)}.wav")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    try:
        if not LC.audio_window(LW.P(slug, "rec"), a, b, tmp):
            return []
        os.environ["RONA_NO_TRANSCRIBE_CACHE"] = "1"
        from studio import transcribe
        d = transcribe.words(tmp, language=lang)
        if d.get("language"):                             # (the language heard - or told - on this stream: _lang_for)
            h = _HEARD.setdefault(slug, {})
            h[d["language"]] = h.get(d["language"], 0) + 1
        return [{"w": x["w"], "s": round(float(x["s"]) + a, 2), "e": round(float(x["e"]) + a, 2)} for x in d.get("words") or []
                if x.get("s") is not None]
    except Exception as e:                                # noqa: BLE001 - the words are a help, never a blocker
        print(f"[brain] no words for {slug} {a:.0f}-{b:.0f}: {str(e)[:120]}", flush=True)
        return []
    finally:
        with contextlib.suppress(OSError):
            os.remove(tmp)


def _captions(w):
    """the quick clips of one watch that have no captions yet -> .srt + said.json; -> how many were done"""
    from studio import livecut as LC
    from studio import livewatch as LW
    slug = w["slug"]
    ms = (_rj(LW.P(slug, "moments_live.json"), {}) or {}).get("moments") or []
    sp = LW.P(slug, "brain", "said.json")
    said = _rj(sp, {}) or {}
    done = 0
    for m in ms:
        if not m.get("clip") or m["id"] in said:
            continue
        ws = words(slug, float(m["a"]), float(m["b"]))
        if ws is None:
            return done                                   # (light mode: later)
        srt = LW.P(slug, "live_clips", f"{m['id']}.srt")
        if ws:
            LC.write_srt(ws, float(m["a"]), float(m["b"]), srt)
        said[m["id"]] = " ".join(x["w"].strip() for x in ws)[:600]
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        LW._wj(sp, said)
        done += 1
    return done


def _modes(ws, free=None):
    """each watch's OWN mode for .live_brain.json -> ({slug: "full" | "light"}, {slug: what it waits for}) - a GTA watch's idea
    scorer may wait for RAM while the captions of the others run (2026-11-17 review of the fixes: the one brain-wide "full" showed
    "Claude listens: yes" on a GTA watch whose scorer could not work); the brain's log says each change, once"""
    if fake() is not None:                                # (the fake brain of the tests: everything runs)
        return {w["slug"]: "full" for w in ws}, {}
    free = free_ram() if free is None else free
    modes, wait = {}, {}
    for w in ws:
        c = waits(w["slug"], kinds(w), free)
        modes[w["slug"]] = "light" if c else "full"
        if c:
            wait[w["slug"]] = c
        if _SAID_WAIT.get(w["slug"]) != c:
            if c or w["slug"] in _SAID_WAIT:
                print(f"[brain] {w['slug']}: " + (f"waits for RAM ({free:.1f} GB free) - {WAIT_WORDS.get(c, c)}" if c else
                                                  "its work goes on - the models have room"), flush=True)
            _SAID_WAIT[w["slug"]] = c
    return modes, wait


def _behind(w):
    from studio import livewatch as LW
    ms = (_rj(LW.P(w["slug"], "moments_live.json"), {}) or {}).get("moments") or []
    said = _rj(LW.P(w["slug"], "brain", "said.json"), {}) or {}
    return len([m for m in ms if m.get("clip") and m["id"] not in said])


# ------------------------------------------------------------------------------------------------ the loop
def run():
    from studio import livescrub, livewatch as LW
    livescrub.install()                                   # (every line of .live_brain.log masked: no signed URL, token or IP)
    if not _take_lock():
        print("[brain] another brain runs", flush=True)
        return
    _low_priority()
    if os.environ.get("RONA_LIVE_NET_GUARD") == "1":
        from studio import livesrc as S
        S.net_guard(os.path.join(PROJ, ".live_brain_net_refused.txt"))
    print(f"[brain] started (pid {os.getpid()})", flush=True)
    wd_s = float(os.environ.get("RONA_LIVE_WATCHDOG_S") or 60)
    idle_s = float(os.environ.get("RONA_LIVE_BRAIN_IDLE_S") or 300)
    last_wd, idle_since = 0.0, None
    try:
        while True:
            if os.path.exists(STOP):
                with contextlib.suppress(OSError):
                    os.remove(STOP)
                print("[brain] stop asked", flush=True)
                break
            now = time.time()
            if wd_s > 0 and now - last_wd >= wd_s:
                last_wd = now
                try:
                    for s in LW.resume_dead(say=lambda x: print("[brain] " + x, flush=True)):
                        print(f"[brain] resumed {s}", flush=True)
                except Exception:                         # noqa: BLE001
                    traceback.print_exc()
            if fake() is None:
                unload_if_low()                           # (under 2 GB of free RAM the models go: "light" until there is room)
            ws = LW.watches()
            live = [w for w in ws if w.get("want") == "on" and w.get("state") not in ("ended", "error")]
            recent = [w for w in ws if w.get("state") == "ended" and now - float(w.get("ended") or 0) < 1800]
            did = 0
            for w in live + recent:
                try:
                    did += _captions(w)
                    if w.get("context") == "gta6":
                        from studio import livememory
                        did += livememory.brain_step(w)
                except Exception:                         # noqa: BLE001
                    traceback.print_exc()
            modes, wait = _modes(live + recent)
            LW._wj(STATE, {"pid": os.getpid(), "t": round(time.time(), 1), "mode": mode(), "modes": modes, "wait": wait,
                           "behind": {w["slug"]: _behind(w) for w in live + recent}})
            if live or did:
                idle_since = None
            else:
                idle_since = idle_since or now
                if now - idle_since >= idle_s:
                    print("[brain] no watch left - ending", flush=True)
                    break
            time.sleep(1.0 if did else 3.0)
    finally:
        with contextlib.suppress(OSError):
            os.remove(LOCK)
        with contextlib.suppress(OSError):
            os.remove(STATE)
