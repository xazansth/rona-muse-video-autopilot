# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""ANIMATION BUILDER - the saved style + the Claude console (research/animation_builder/DESIGN.md 5.7, 5.8, 5.9, 6.1).

A member ticks animations (1 to 24) on the Animation Builder tab, picks colours / a theme, names the set and saves it: it becomes a
normal member style user_styles/ab_<name>/ - status READY right after a ~2-3 s save (YOUR STYLE in the catalog, "make my video",
Channel Autopilot), its preview reel made later by a detached low-priority job (python -m app.reaper preview <id>).

  request.json   {id, name, niche, notes, files, status "ready", stage "done", pct 100, detail, created, updated,
                  "anim_builder": RECIPE (studio/animtext.py recipe_of: the source of truth for Edit / refresh),
                  "anim_reel": {"state": "waiting|rendering|done|error", "detail", "pid", "t" (queued at), "tries"},
                  "anim_swatches": {accent, accent2, light, dark} (the 4 colours the page shows)}       (never a "format" key)
  theme.py       GENERATED (animtext.theme_text) - never hand-edited; checked as theme.next.py (module user_style_<id>__next) first
  poster.jpg     a 2x2 collage of 4 picks of different kinds (research/collage.jpg keeps a copy: the reel job puts it back)
  research/devices.json, research/BUILDER.md, research/preview.log (the last reel render's output)

API (frozen in DESIGN 9.2 - the page's API app/animbuilder_api.py returns these dicts as they are):
  save(body) -> {ok: True, id, name, status: "ready", reel: "waiting", n, version, warnings} | refusal
        body = {name, niche?, keys, labels? {key: label}, keep? [key], colors {preset, accent, accent2, light, dark}, fonts?, look?,
                pace?, density?, update?: "<id>"}   (update = Edit: same id, frozen wrapper names, dropped picks RETIRED, version + 1)
  get_style(id) -> {ok, id, name, niche, recipe, keys, labels, keep, colors, fonts, look, pace, density, reel, poster_url,
                    preview_url} | None
  styles() -> [B]   B = {id, name, n, status, reel, detail, gone, min, poster_url, preview_url, colors, updated}   (files only)
  rename(id, name) -> {ok, id, name} | refusal          delete(id) -> {ok, moved: True, id, to} | refusal
  restore(id) -> {ok, id, name} | refusal               refresh(id=None) -> [str]      check(id) -> [str] (problems; [] = fine)
  live(body) -> {ok, id, url, slots: [{key, name, t0, dur}], total, failed: [{key, code}]} | refusal
        body = {keys, labels?, keep?, colors, fonts?, look?}; url = /api/animbuilder/live/<id>/index.html (play.html beside it)
  presets() -> [P]  P = {id, name_key | style, accent, accent2, light, dark, fonts?, user?}   (files only: like:<style> from the index)
  reel_queue(id) -> {ok, id, reel: "waiting"} | refusal       reel_requeue() -> int (styles waiting when it started the job)
  run_reel()        the reel job itself (python -m studio.animbuilder reel --bg)
  main(argv)        the console (below)
A refusal is {"ok": False, "code": <code>, "why": [data]}: codes no_name, name_taken, none_ticked, too_many, twice, source_gone,
broken, busy, bad_color, bad_key, not_builder, not_found, in_use, exists (HTTP = the status the API answers with). Nothing heavy at
import time: studio.motion / studio.styles are imported inside save / live / check / refresh only - styles(), presets(),
reel_requeue() and get_style() read files (the page's GET path).

Locks (library/animbuilder = env RONA_ANIMBUILDER_DIR): .save.lock {pid, started} = one Save / Edit / rename / delete / restore /
refresh at a time on this PC (page + console; a dead pid is taken over), .reel.lock = the one reel job (reel.log = its output). A
holder is alive only while its pid runs AND that process started before the lock's "started" (animindex.lock_alive): a pid the PC
gave to a newer process after a crash or a shutdown never holds a lock (and anim_reel's "rendering" pid the same way).

CONSOLE: python -m studio.animbuilder ...
  list [--mine|--public|--all] [--kind maps] [--style <id>] [--video <slug>] [--search "<words>"]   keys + names + where from
  show <key | builder style id>      one animation, or a built style (picks, colours, reel)
  index [--video <slug>] [--force] [--no-cut]    (re)build this PC's index (low priority; the page does it by itself)
  add <key>... | hide <key>... | unhide <key>... | remove <key>...   My animations
  draft                              what the member ticked on the page right now
  presets                            the colour presets with their colours
  save "<name>" <key>... [--niche "..."] [--preset original|gta6|neon|gold|red|teal|custom|like:<style>] [--accent #RRGGBB]
       [--accent2 #RRGGBB|keep] [--light #RRGGBB|keep] [--dark #RRGGBB|keep] [--fonts keep|gta6] [--look <style id>|none]
       [--keep <key>...] [--pace auto|calm|normal|fast] [--density auto|calm|normal|busy] [--from-draft]
  edit <id> [--add <key>...] [--drop <key>...] [--name "..."] [the same colour / look / rhythm / --niche flags]
  rename <id> "<name>" | delete <id> | restore <id> | styles | check <id> | refresh <id> | refresh --all
  reel <id>                          make the preview reel again (queued; the job waits for a free PC)   (internal: reel --bg)
  live <key>... [colour flags]       prints http://localhost:8765/api/animbuilder/live/<h>/play.html
  publish --owner                    OWNER PC only: probe the catalog / pack demos -> library/animbuilder/public.json
  probe <sid> --out <file>           (internal) a member style's demo windows + args as JSON
index, list, show <key>, add, hide, unhide, remove, draft, publish and probe are studio.animindex's (forwarded).
Selftest: python tools/animbuilder_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, glob, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.environ.get("RONA_ANIMBUILDER_DIR") or os.path.join(ROOT, "library", "animbuilder")
AP_DIR = os.environ.get("RONA_AUTOPILOT_DIR") or os.path.join(ROOT, "library", "autopilot")     # read-only: is Autopilot's style ours?
MIN_PICKS, MAX_PICKS = 1, 24
NAME_MAX, NICHE_MAX = 40, 80
CSS_MAX = 600 * 1024                       # the joined style sheet of one builder style
REEL_TRIES = 3                             # a reel that failed this many times waits for "Make it again" (reel_queue)
JOB_FINISHED = ("done", "error", "cancelled")               # a job.json in any other status is still being made (scripter.JOB_FINISHED:
#                                                             waiting / queued / running / review, "interrupted" by a restart - it resumes)
AP_ACTIVE = ("script", "voice", "render", "sound")          # an Autopilot run in the making (studio.autopilot.ACTIVE - read-only)
ID_RX = re.compile(r"^ab_[a-z0-9_]{1,24}$")
KEY_RX = re.compile(r"^[a-z0-9_]{1,40}:[a-z][a-z0-9_]{1,60}$")
HEX_RX = re.compile(r"^#[0-9A-Fa-f]{6}$")
LIVE_RX = re.compile(r"^[0-9a-f]{12}$")
PACES = ("auto", "calm", "normal", "fast")
DENSITIES = ("auto", "calm", "normal", "busy")
GENERIC = {"clip", "tpl", "full", "media", "ch", "shade", "vig", "vig2"}        # hf_build / motion's own layer classes
HTTP = {"no_name": 400, "none_ticked": 400, "too_many": 400, "twice": 400, "bad_color": 400, "bad_key": 400, "broken": 400,
        "name_taken": 409, "source_gone": 409, "busy": 409, "in_use": 409, "exists": 409, "not_builder": 404, "not_found": 404}
WHY = {"no_name": "Give your style a name", "name_taken": "You already have a style with this name",
       "none_ticked": "Tick the animations you want first", "too_many": "{max} animations at most - untick a few",
       "twice": "{names}: ticked twice - untick one", "source_gone": "{names}: its style is no longer on this PC - untick it",
       "broken": "{names} could not be built - untick it and save again", "busy": "Saving already - wait a moment",
       "in_use": "A video in the making uses it: {names}. Finish it first.", "not_builder": "This style was not made with the Animation Builder",
       "not_found": "Not found", "bad_color": "Colours look like #FF2D55 ({names})", "bad_key": "not an animation key on this PC: {names}",
       "exists": "a style with this id is on this PC again: {names}"}
_SAVE_T = threading.Lock()                 # one Save at a time in this process (the .save.lock file covers the other processes)
_LIVE_T = threading.Lock()
_SPAWNED = [0.0]                           # when this process last started the reel job (no spawn storm from many GETs)
_RQ = {}                                   # request.json path -> ((mtime_ns, size), data): the GET path's reads


# ================================================================================================ small helpers
def _U():
    from studio import user_styles as U
    return U


def _AI():
    from studio import animindex as AI
    return AI


def _AT():
    from studio import animtext as AT
    return AT


def _RT():
    from studio import animbuilder_rt as RT
    return RT


def _M():
    from studio import motion as M          # FIRST (it registers every style): user_styles._load before it loads a theme.py twice
    return M


def _f(*p):
    return os.path.join(DIR, *p)


def _J(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _int(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def _alive(pid):
    try:
        from studio.joblock import _alive as al
        return bool(pid) and al(int(pid))
    except Exception:
        return False


def _lock_alive(pid, started=None):
    """a pid lock's holder is alive AND is still the process that wrote it (animindex.lock_alive: a pid a newer process got after a
    crash / a shutdown is no holder - the reel job was never started again, review ab-locks-pid-reuse)"""
    try:
        return _AI().lock_alive(pid, started)
    except Exception:
        return _alive(pid)


def _no(code, why=(), **extra):
    """a refusal: a CODE the page maps to idx.anim.why.<code> + its data (never a sentence)"""
    out = {"ok": False, "code": code, "why": [x for x in (why or [])]}
    out.update(extra)
    return out


def say(res):
    """a refusal in plain English (the console)"""
    if not isinstance(res, dict) or res.get("ok"):
        return ""
    why = [str(x) for x in res.get("why") or []]
    t = WHY.get(res.get("code"), res.get("code") or "refused")
    return t.format(names=", ".join(why) or "-", max=res.get("max") or MAX_PICKS)


def _text(s, n):
    """one line of member text: printable, spaces collapsed, no braces / backslashes (the planner header), at most n chars"""
    s = "".join(c for c in str(s or "") if c.isprintable())
    return re.sub(r"[{}\\]", "", " ".join(s.split()))[:n].strip()


def _replace(tmp, dst):
    """os.replace with the user_styles.write retry (Windows: a reader holding the file for a moment) -> True when it landed"""
    for k in range(20):
        try:
            os.replace(tmp, dst)
            return True
        except PermissionError:
            time.sleep(0.05)
        except OSError:
            break
    try:
        os.remove(tmp)
    except OSError:
        pass
    return False


def _write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
    if not _replace(tmp, path):
        raise OSError(f"could not write {path} (the file is held open)")


def _write_json(path, data):
    _write_text(path, json.dumps(data, indent=1, ensure_ascii=False))


def _rm(path):
    try:
        os.remove(path)
    except OSError:
        pass


# ------------------------------------------------------------------------------------------------ pid locks (.save.lock, .reel.lock)
def _pidlock(path):
    """{pid, started} written with O_EXCL: path = taken, None = a live process holds it (a dead holder's lock is taken over; this
    process's own is ours - the thread lock guards its threads)"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for _ in range(4):
        try:
            fd = excl_open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)       # (Windows delete pending -> FileExistsError: held)
            os.write(fd, json.dumps({"pid": os.getpid(), "started": round(time.time(), 1)}).encode())
            os.close(fd)
            return path
        except FileExistsError:
            info = _J(path) or {}
            pid = _int(info.get("pid"))
            if pid == os.getpid():
                return path
            if pid and _lock_alive(pid, info.get("started")):
                return None
            if not pid:
                try:
                    if time.time() - os.path.getmtime(path) < 5:   # being written by a process that started a moment ago
                        return None
                except OSError:
                    continue
            _rm(path)                                    # a dead process's lock: taken over
        except OSError:
            return None
    return None


def _unlock(path):
    if path and _int((_J(path) or {}).get("pid")) == os.getpid():
        _rm(path)


def _holder(path):
    """the live pid holding a lock file, else None (a dead pid, or one a newer process got)"""
    info = _J(path) or {}
    pid = _int(info.get("pid"))
    return pid if pid and _lock_alive(pid, info.get("started")) else None


@contextlib.contextmanager
def _locked(wait=0.0):
    """the Save lock (this process's thread lock + .save.lock): yields True when held, False = busy (after `wait` seconds)"""
    end = time.time() + max(0.0, wait)
    got = _SAVE_T.acquire(timeout=wait) if wait > 0 else _SAVE_T.acquire(blocking=False)
    if not got:
        yield False
        return
    f = None
    try:
        while True:
            f = _pidlock(_f(".save.lock"))
            if f or time.time() >= end:
                break
            time.sleep(0.1)
        yield bool(f)
    finally:
        _unlock(f)
        _SAVE_T.release()


# ------------------------------------------------------------------------------------------------ the builder styles (files only)
def _req_path(sid):
    return os.path.join(_U().DIR, sid, "request.json")


def _req_cached(sid):
    """a style's request.json, read once per change (mtime + size) - SHARED: never mutate it"""
    f = _req_path(sid)
    try:
        st = os.stat(f)
    except OSError:
        return None
    sig = (st.st_mtime_ns, st.st_size)
    c = _RQ.get(f)
    if c and c[0] == sig:
        return c[1]
    d = _J(f)
    _RQ[f] = (sig, d)
    return d


def _req(sid):
    """a style's request.json, freshly read (a copy to change)"""
    d = _J(_req_path(sid))
    return d if isinstance(d, dict) else None


def _is_builder(r):
    return isinstance(r, dict) and isinstance(r.get("anim_builder"), dict)


def _builder_ids():
    """every Animation Builder style on this PC (user_styles/<id>/request.json with "anim_builder")"""
    d = _U().DIR
    try:
        names = sorted(os.listdir(d))
    except OSError:
        return []
    return [s for s in names if ID_RX.match(s) and _is_builder(_req_cached(s))]


def _url(sid, f):
    p = os.path.join(_U().DIR, sid, f)
    try:
        return f"/user_styles/{sid}/{f}?v={int(os.path.getmtime(p))}"
    except OSError:
        return None


def _reel_view(reel):
    """the reel state the page shows: a "rendering" whose job is gone is "waiting" (the next GET starts the job again)"""
    st = (reel or {}).get("state") or "waiting"
    if st == "rendering" and not _lock_alive(_int(reel.get("pid")), reel.get("started")):
        return "waiting"
    return st if st in ("waiting", "rendering", "done", "error") else "waiting"


def _reel_minutes(rec):
    """about how long the reel render takes (DESIGN 5.7: ~0.09-0.15 s a frame + 20-40 s start)"""
    slot = {"over": 3.5, "full": 4.5}
    by = {p.get("w"): p for p in (rec or {}).get("picks") or [] if isinstance(p, dict)}
    show = (rec or {}).get("show") or list(by)
    secs = sum(slot["full" if (by.get(w) or {}).get("layout") == "full" else "over"] for w in show if w in by)
    return max(1, int(round((secs * 30 * 0.12 + 30) / 60)))


def _gone_count(rec, anims=None):
    """picks whose source is no longer on this PC - files only (no studio.motion): the index says so (anims = animindex.animations(),
    read once per listing), or the source's file is gone"""
    U = _U()
    n = 0
    for p in (rec or {}).get("picks") or []:
        if not isinstance(p, dict):
            continue
        A = (anims or {}).get(p.get("key"))
        gone = bool(A) and A.get("ok") is False
        mod = str(p.get("mod") or "")
        if mod.startswith("user:"):
            gone = gone or not os.path.isfile(U.path(mod[5:], "theme.py"))
        elif mod.startswith("studio.motion_"):
            gone = gone or not os.path.isfile(os.path.join(ROOT, "studio", mod[len("studio."):] + ".py"))
        n += bool(gone)
    return n


# ================================================================================================ records, entries, colours
def _style_entry(sid, cache=None):
    """a source style's catalog entry (its planner text, plan, niche ...): built-in (styles.STYLES), else its theme.py STYLE (packs,
    member and add-on styles - hidden ones too; user_styles' mtime cache: a re-reaped style is read again), else styles.available()
    (the owner's private house styles); None = none. cache = one call's dict (never across calls: a source can change)"""
    if not sid or sid == "classic":
        return None
    cache = {} if cache is None else cache
    if sid in cache:
        return cache[sid]
    from studio import styles as S
    e = None
    cat = next((s for s in S.STYLES if s.get("id") == sid), None)
    if cat:
        e = S._with_borrow(dict(cat))
    else:
        try:
            mod = _U()._load(sid)
        except Exception:
            mod = None
        st = getattr(mod, "STYLE", None) if mod is not None else None
        if isinstance(st, dict) and st and not _is_builder(_req_cached(sid)):
            e = S._with_borrow(dict(st, id=sid, theme=sid, name=st.get("name") or sid))
        elif mod is None and re.match(r"^(signal\d*|dossier|private.*)$", sid):   # a private house style (studio/motion_signal ...)
            try:
                e = next((dict(s) for s in S.available() if s.get("id") == sid), None)
            except Exception:
                e = None
    cache[sid] = e
    return e


def _record(key):
    """the animation behind a key (studio.animindex's record: index.json, else public.json) - or, before the index knows it, one made
    from the function itself when it is a pickable template of that style (the console works before the first index)"""
    try:
        A = _AI().entry(key)
    except Exception:
        A = None
    if A:
        return A
    if not KEY_RX.match(str(key or "")):
        return None
    style, fn = key.split(":", 1)
    M = _M()
    f = getattr(M, fn, None)
    if f is None or not callable(f):
        return None
    from studio import animkinds as K
    ent = _style_entry(style)
    theme = (ent or {}).get("theme") or ("" if style == "classic" else style)
    if style != "classic" and ent is None and theme not in M.THEMES:
        return None
    try:
        if not K.pickable(f, ent if ent else (None if style == "classic" else style)):
            return None
        AI = _AI()
        return {"key": key, "fn": fn, "style": style, "style_name": (ent or {}).get("name") or AI.STYLE_NAMES.get(style) or style,
                "mod": K.mod_of(f), "bundle": K.bundle(theme, f), "inline": K.inline(theme, f), "name": K.name(f, style),
                "desc": K.desc(f), "kind": K.kind(f), "layout": K.layout(f), "params": K.params(f), "keep_name": fn in K.KEEP_NAME,
                "from": [], "ok": True, "why": None}
    except Exception:
        return None


def _builder_src(A):
    """an animation keyed under / bundled with an Animation Builder style (an index made before 2026-11-08 keyed a lower_third of a
    video made in a builder style as "<ab id>:lower_third")"""
    try:
        return any(ID_RX.match(str(t or "")) and _is_builder(_req_cached(str(t)))
                   for t in [A.get("style")] + list(A.get("bundle") or []) + [A.get("inline")])
    except Exception:
        return False


def _keys(body):
    """the ticked keys in order (each once) -> (keys, refusal | None)"""
    raw = body.get("keys") if isinstance(body, dict) else None
    keys = list(dict.fromkeys(str(k).strip() for k in (raw or []) if str(k or "").strip())) if isinstance(raw, (list, tuple)) else []
    if len(keys) < MIN_PICKS:
        return keys, _no("none_ticked")
    if len(keys) > MAX_PICKS:
        return keys, _no("too_many", [MAX_PICKS], max=MAX_PICKS)
    bad = [k for k in keys if not KEY_RX.match(k)]
    if bad:
        return keys, _no("bad_key", bad[:8])
    return keys, None


def _labels(body):
    lb = body.get("labels") if isinstance(body, dict) else None
    return {str(k): _text(v, NAME_MAX) for k, v in lb.items() if _text(v, NAME_MAX)} if isinstance(lb, dict) else {}


def _keepset(body):
    kp = body.get("keep") if isinstance(body, dict) else None
    if isinstance(kp, dict):
        return {str(k) for k, v in kp.items() if v}
    return {str(k) for k in kp or []} if isinstance(kp, (list, tuple, set)) else set()


def _like(sid):
    """a style's palette as a colour preset (like:<style>): the index's / public.json's palette, else the runtime's"""
    try:
        pal = (_AI().styles_view().get(sid) or {}).get("palette") or {}
    except Exception:
        pal = {}
    if not (isinstance(pal.get("accent"), str) and HEX_RX.match(pal["accent"])):
        try:
            ent = _style_entry(sid)
            pal = _RT().palette((ent or {}).get("theme") or sid) or {}
        except Exception:
            pal = {}
    out = {k: (pal.get(k).upper() if isinstance(pal.get(k), str) and HEX_RX.match(pal.get(k)) else None)
           for k in ("accent", "accent2", "light", "dark")}
    return out if out["accent"] else None


def _colors(c):
    """the body's colours -> (COLORS {preset, accent, accent2, light, dark}, refusal | None). original = every colour its own
    (the accent is set later: the dominant source's); a preset gives its colours, a key the body sends wins (None = keep theirs);
    #RRGGBB only; light parts L >= 0.6, dark parts L <= 0.35"""
    RT = _RT()
    from studio import animcolor as AC
    c = c if isinstance(c, dict) else {}
    pid = str(c.get("preset") or "").strip() or ("custom" if c.get("accent") else "original")
    if pid == "original":
        return {"preset": "original", "accent": None, "accent2": None, "light": None, "dark": None}, None
    if pid.startswith("like:"):
        base = _like(pid[5:])
    elif pid == "custom":
        base = {}
    else:
        base = RT.preset(pid)
    if base is None:
        return None, _no("bad_color", ["preset"])
    out, bad = {"preset": pid}, []
    for k in ("accent", "accent2", "light", "dark"):
        v = c[k] if k in c else base.get(k)
        if v is None or (isinstance(v, str) and v.strip().lower() in ("", "keep", "none")):
            out[k] = None
        elif isinstance(v, str) and HEX_RX.match(v.strip()):
            out[k] = v.strip().upper()
        else:
            out[k] = None
            bad.append(k)
    if not out["accent"] and "accent" not in bad:
        bad.append("accent")                             # a main colour for every preset but "Their own colours"
    if out["light"] and "light" not in bad and AC.hls(out["light"])[1] < 0.6:
        bad.append("light")
    if out["dark"] and "dark" not in bad and AC.hls(out["dark"])[1] > 0.35:
        bad.append("dark")
    return (None, _no("bad_color", bad)) if bad else (out, None)


def _look(v, ents):
    """the "Footage look" (C2): a style / theme id -> (theme id for the runtime, style id for INFO's plan) | (None, None)"""
    if not v or str(v).strip().lower() in ("none", "natural", "null", "false"):
        return None, None
    sid = str(v).strip()
    e = ents.get(sid) if sid in ents else _style_entry(sid)
    theme = (e or {}).get("theme") or sid
    try:
        if _RT()._theme_dict(theme) is None:
            return None, None
    except Exception:
        return None, None
    return theme, sid


def _choice(v, allowed, default):
    v = str(v or "").strip().lower()
    return v if v in allowed else default


def _resolve(keys, sid, labels, keep, frozen=None, taken=None, entries=None, whens=None):
    """keys -> (pick records, refusal | None, catalog keys): animindex record -> animtext.pick_record (frozen wrapper names kept);
    bad_key (unknown / not pickable), source_gone (function or theme gone), broken (no wrapper name), twice (two keep_name picks of
    one function)"""
    AT, RT = _AT(), _RT()
    frozen = frozen or {}
    taken = set(frozen.values()) if taken is None else taken
    ents = {} if entries is None else entries
    picks, bad, gone, broken, cat = [], [], [], [], []
    for k in keys:
        A = _record(k)
        if not A:
            bad.append(k)
            continue
        if _builder_src(A):                             # a builder style is never a SOURCE (DESIGN 1.6 / 8.2): its picks are listed
            bad.append(k)                               # under their original keys - "ab_mix:lower_third" would draw with the
            continue                                    # first builder style's joined, already scoped CSS (nested scoping)
        if A.get("ok") is False:
            if A.get("why") == "source_gone":
                gone.append(A.get("name") or k)
            else:                                       # not_pickable
                bad.append(k)
            continue
        st = A.get("style")
        if st not in ents:
            ents[st] = _style_entry(st)
        p = AT.pick_record(A, sid, taken, style_entry=ents[st], label=labels.get(k), keep=k in keep, w=frozen.get(k),
                           when=(whens.get(k, "") if isinstance(whens, dict) else None))   # (RI 2b: a composed pick's line)
        if not p.get("w"):
            broken.append(p.get("label") or k)
            continue
        if RT.source(p) is None or any(RT._theme_dict(t) is None for t in p.get("bundle") or []):
            gone.append(p.get("label") or k)
            continue
        picks.append(p)
        if not set(A.get("from") or []) & {"video", "style"}:
            cat.append(k)
    if bad:
        return picks, _no("bad_key", bad[:8]), cat
    if gone:
        return picks, _no("source_gone", gone), cat
    if broken:
        return picks, _no("broken", broken), cat
    seen, twice = {}, []
    for p in picks:
        if p.get("keep_name"):
            me = f"{p['label']} ({p.get('style_name') or p.get('style')})"
            if p["fn"] in seen:
                for x in (seen[p["fn"]], me):
                    if x not in twice:
                        twice.append(x)
            seen.setdefault(p["fn"], me)
    if twice:
        return picks, _no("twice", twice), cat
    return picks, None, cat


def _swatches(colors, info, picks):
    """the 4 colours the page shows for a saved style: the member's, else the dominant source's palette"""
    out = {k: (colors or {}).get(k) for k in ("accent", "accent2", "light", "dark")}
    if all(out.values()):
        return out
    dom = (info or {}).get("dominant")
    th = next((p.get("inline") or (p.get("bundle") or [None])[-1] for p in picks if p.get("style") == dom), None) or dom
    try:
        pal = _RT().palette(th) or {}
    except Exception:
        pal = {}
    for k in out:
        out[k] = out[k] or (pal.get(k) if isinstance(pal.get(k), str) else None)
    out["accent"] = out["accent"] or (info or {}).get("accent")
    out["dark"] = out["dark"] or (info or {}).get("background")
    return out


# ================================================================================================ the Save check (theme.next.py)
def _braces(text):
    """plan_gemini._braces (a copy: never an import of plan_gemini here)"""
    return text if not re.search(r"[{}]", re.sub(r"\{\{|\}\}", "", text)) else text.replace("{", "{{").replace("}", "}}")


def _strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css or "", flags=re.S)


def _defined(css):
    """the class names a style sheet has a rule for (a class in a selector)"""
    return set(re.findall(r"\.([A-Za-z_][\w-]*)(?=[^{}]*\{)", _strip_comments(css)))


def _used(els):
    """the class names an emitted HTML fragment uses (motion's own layer classes and the scope classes left out)"""
    out = set()
    for e in els:
        for m in re.finditer(r"""\bclass\s*=\s*["']([^"']*)["']""", e if isinstance(e, str) else ""):
            out |= {c for c in m.group(1).split() if re.fullmatch(r"[A-Za-z_][\w-]*", c) and not re.fullmatch(r"ab\d+", c)}
    return out - GENERIC


@contextlib.contextmanager
def _fast_stock():
    """previews only (the Save check, the live page): a template that normalises its clip ITSELF (hf_build.norm_video - Reveal
    Radar's _media: ~10 s a call) gets the already normalised stock clip linked / copied instead of a re-encode; any other file
    is normalised as always. (The reel is rendered in its own process, untouched.)"""
    try:
        from studio import hf_build as HB
        real = HB.norm_video
    except Exception:
        yield
        return
    RT = _RT()
    stock = {os.path.normcase(os.path.abspath(os.path.join(RT.STOCK, n))) for n in ("clip_a.mp4", "clip_b.mp4")}

    def nv(src, dst, need=None, *a, **k):
        try:
            if os.path.normcase(os.path.abspath(str(src))) in stock and os.path.isfile(src):
                _rm(dst)
                try:
                    os.link(src, dst)
                except OSError:
                    shutil.copyfile(src, dst)
                return None
        except Exception:
            pass
        return real(src, dst, need, *a, **k)
    HB.norm_video = nv
    try:
        yield
    finally:
        HB.norm_video = real


@contextlib.contextmanager
def _spy(calls):
    """during the Save check's samples: every call of a SOURCE template is recorded (calls[w] = [(t0, dur, kwargs, ok)]) - so a pick
    that fails here can be tried on its own with the very same values (animbuilder_rt.source is wrapped, signature kept)"""
    import functools
    RT = _RT()
    real = RT.source

    def source(pick):
        f = real(pick)
        if f is None:
            return None
        w = (pick or {}).get("w")

        @functools.wraps(f)
        def g(ctx, t0, dur, *a, **kw):
            rec = [t0, dur, dict(kw), False]
            calls.setdefault(w, []).append(rec)
            out = f(ctx, t0, dur, *a, **kw)
            rec[3] = True
            return out
        g._ab_real = f
        return g
    RT.source = source
    try:
        yield calls
    finally:
        RT.source = real


def _alone(p, rec, tmp):
    """the source template drawn with these values in its OWN style (a plain motion.Ctx of its theme, the same stock media) ->
    that ctx, None when it fails there too"""
    RT, M = _RT(), _M()
    fn = RT.source(p)
    fn = getattr(fn, "_ab_real", fn)                    # (never the check's recording wrapper)
    if fn is None:
        return None
    th = next((t for t in [p.get("inline")] + list(reversed(p.get("bundle") or [])) if t and t in M.THEMES), None)
    try:
        ctx = M.Ctx(tmp, theme=th)
    except Exception:
        return None
    st = RT.stock()
    names = {os.path.normcase(os.path.abspath(v)): os.path.basename(v) for v in st.values()}
    orig = ctx.media

    def media(src):
        k = os.path.normcase(os.path.abspath(str(src)))
        return "media/" + names[k] if k in names else orig(src)
    ctx.media = media
    t0, dur, kw = rec[0], rec[1], rec[2]
    try:
        with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
            fn(ctx, t0, dur, **kw)
        return ctx
    except Exception:
        return None


def _node_parse(scripts):
    """[index of every script that does not parse] (node + new Function, as app/reaper.py preview) - None when node cannot run"""
    code = ("const a=JSON.parse(require('fs').readFileSync(0,'utf8'));const bad=[];a.forEach((s,i)=>{try{new Function(s)}"
            "catch(e){bad.push([i,String(e).slice(0,160)])}});process.stdout.write(JSON.stringify(bad));")
    try:
        r = subprocess.run(["node", "-e", code], input=json.dumps(scripts), capture_output=True, text=True, timeout=60, encoding="utf-8")
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode:
        return None
    try:
        return json.loads(r.stdout or "[]")
    except ValueError:
        return None


def _draft_check(sid, recipe, text, skip=()):
    """DESIGN 5.7 step 3: the theme text as user_styles/<id>/theme.next.py, loaded as user_style_<id>__next (never user_styles'
    cache), then: THEME / TEMPLATES / STYLE / sample / demo, the names, STYLE + its planner, the joined CSS, every pick drawn on the
    sample footage with no failure, its timeline JS parses, its classes styled. -> (problems, broken labels, warnings); the draft
    module, its registry entry and theme.next.py are dropped again. skip = labels of picks whose source is gone (refresh only)"""
    U, RT, AT = _U(), _RT(), _AT()
    M = _M()
    from studio import tplsync as TS
    probs, bad, warn = [], [], []
    picks = [p for p in recipe.get("picks") or [] if isinstance(p, dict)]
    retired = [p for p in recipe.get("retired") or [] if isinstance(p, dict)]
    by_w = {}
    for p in picks + retired:
        by_w.setdefault(p["w"], p)
    d = os.path.join(U.DIR, sid)
    f = os.path.join(d, "theme.next.py")
    name = f"user_style_{sid}__next"
    tmp = tempfile.mkdtemp(prefix="abcheck_")
    old_bc = sys.dont_write_bytecode

    def fail(label, why):
        probs.append(f"{label}: {why}")
        if label not in bad:
            bad.append(label)
    try:
        _write_text(f, text)
        sys.dont_write_bytecode = True                  # never a .pyc of a draft
        spec = importlib.util.spec_from_file_location(name, f)
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
        except Exception as e:
            probs.append(f"theme.py does not load: {type(e).__name__}: {str(e)[:200]}")
            return probs, [p["label"] for p in picks], warn
        for k in ("THEME", "TEMPLATES", "STYLE", "sample", "demo"):
            if not hasattr(mod, k):
                probs.append(f"theme.py has no {k}")
        if probs:
            return probs, [p["label"] for p in picks], warn
        if getattr(mod, "ID", None) != sid + "__next":
            probs.append(f"theme.next.py has ID {getattr(mod, 'ID', None)!r}")
        tn = [getattr(fn, "__name__", "") for fn in mod.TEMPLATES]
        want = list(dict.fromkeys(p["w"] for p in picks + retired if not p.get("keep_name")))
        if tn != want:
            probs.append(f"TEMPLATES {tn} are not the wrapped picks {want}")
        for w in tn:
            p = by_w.get(w) or {}
            lab = p.get("label") or w
            if not w.startswith(sid + "_"):
                fail(lab, f"its template {w} is not named {sid}_<what>")
            if len(w) > AT.W_MAX or not AT.W_RX.fullmatch(w):
                fail(lab, f"its template name {w} is too long or not clean")
            if p and bool(TS.ON_CUT.search(p.get("fn") or "")) != bool(TS.ON_CUT.search(w)):
                fail(lab, f"its template name {w} would change when it starts (on the cut / on its word)")
        st = mod.STYLE if isinstance(mod.STYLE, dict) else {}
        for k in ("name", "niche", "tagline", "description", "templates", "plan", "shot_len", "planner"):
            if k not in st:
                probs.append(f"STYLE has no {k}")
        if st.get("formats") != ["long"]:
            probs.append(f"STYLE formats {st.get('formats')!r} (a long-form style: ['long'])")
        if st.get("builder") or st.get("engine"):
            probs.append("STYLE has a builder / engine key (Autopilot would make it console-only)")
        vis = set(AT.VISUAL) | (set(AT.COMPOSED_PLAN) if recipe.get("composed") else set())   # (RI 2b: a composed style's
        if set(st.get("plan") or {}) - vis:                                                    #  measured cuts too)
            probs.append(f"STYLE plan keys {sorted(set(st.get('plan') or {}) - vis)} are not visual-only")
        pl = str(st.get("planner") or "")
        if _braces(pl) != pl:
            probs.append("the planner text's braces are not consistent")
        for ph, _x in AT.FORBIDDEN:
            if ph.lower() in pl.lower():
                probs.append(f"the planner says '{ph}' (Autopilot would make it console-only)")
        word = lambda w: re.search(r"(?<![A-Za-z0-9_])" + re.escape(w) + r"(?![A-Za-z0-9_])", pl)   # noqa: E731
        live = []
        for p in picks:
            if p["label"] in skip:
                continue
            if RT.source(p) is None:
                fail(p["label"], "its source template is not on this PC")
                continue
            live.append(p)
            if p.get("hand"):                           # (animtext.hand_only: pictures no planner can give - AB-RT-1)
                if word(p["w"]):
                    fail(p["label"], f"the planner text names {p['w']}, which only a hand-made plan can use")
                warn.append(f"{p['label']}: used only when Claude plans a video by hand - it needs pictures no planner can give "
                            f"({', '.join(p['hand'])}); the automatic planners leave it out")
            elif not word(p["w"]):
                fail(p["label"], f"the planner text does not name {p['w']}")
        for p in retired:
            if p["w"] not in {q["w"] for q in picks} and word(p["w"]):
                probs.append(f"the retired {p['w']} is still in the planner")
        try:
            css = mod.THEME["css"]
            if not isinstance(css, str):
                raise TypeError(type(css).__name__)
        except Exception as e:
            probs.append(f"THEME css does not compute: {type(e).__name__}: {str(e)[:120]}")
            css = ""
        if css.count("{") != css.count("}"):
            probs.append("THEME css braces are not balanced")
        if len(css) > CSS_MAX:
            probs.append(f"THEME css is {len(css) // 1024} KB (at most {CSS_MAX // 1024} KB): untick a few animations")
        rep = RT.report(sid + "__next") or {}
        for t in list(rep.get("skipped") or []) + list(rep.get("missing") or []):
            for p in live:
                if t in (p.get("bundle") or []) or t == p.get("inline"):
                    fail(p["label"], f"the style sheet of {t} could not be read")
        for kf, ths in (rep.get("keyframes") or {}).items():
            warn.append(f"@keyframes {kf} is defined differently by {', '.join(ths)} (the later one wins)")
        ours = _defined(M.CSS + css)
        base = _defined(M.CSS)
        scripts, owner, calls = [], [], {}
        with _LIVE_T, _fast_stock(), _spy(calls):       # each pick once, alone: its failure, its classes, its timeline JS
            for p in live:
                try:
                    ctx, _tot, slots = mod.sample(tmp, only=[p["w"]])
                except Exception as e:
                    fail(p["label"], f"the sample could not run: {type(e).__name__}: {str(e)[:120]}")
                    continue
                failed = [s for s in slots if s.get("failed")]
                if failed or not slots:
                    code = failed[0]["failed"] if failed else "none"
                    why = next((x.get("why") for x in getattr(ctx, "ab_failed", []) or [] if x.get("why")), "")
                    recs = list(calls.get(p["w"]) or [])[:3]
                    if code == "source_gone":
                        fail(p["label"], "its style is not on this PC any more")
                    elif any(r[3] for r in recs) or any(_alone(p, r, tmp) is not None for r in recs):
                        fail(p["label"], f"it draws in its own style but not in this one ({code}{': ' + why if why else ''})")
                    else:                               # it fails the same way on its own: the sample's values, not this build
                        warn.append(f"{p['label']}: not drawn on the sample footage ({code}{': ' + why[:90] if why else ''}) - it fails "
                                    f"the same way in its own style with these sample values; in a video the planner gives it real ones")
                    continue
                own = set()
                for t in p.get("bundle") or []:
                    th = RT._theme_dict(t) or {}
                    try:
                        own |= _defined(str(th.get("css") or ""))
                    except Exception:
                        pass
                used = _used(ctx.els) & (own | base)    # the classes its own source styles: they must be styled here too
                if used and not used & ours:
                    fail(p["label"], f"its classes {sorted(used)[:4]} have no style here (it would render unstyled)")
                scripts.append("\n".join(x for x in ctx.js if isinstance(x, str)))
                owner.append(p)
        res = _node_parse(scripts) if scripts else []   # (one page holds them all in a render: a template never declares a top-level
        if res is None:                                 # name - it is used many times a video - so each alone is the check)
            warn.append("node could not run here: the timeline JS was not checked")
        for i, err in res or []:
            if not 0 <= i < len(owner):
                continue
            p = owner[i]                                # the same values on its own: does ITS timeline parse? (then this build broke it)
            alone = [c for c in (_alone(p, r, tmp) for r in [r for r in calls.get(p["w"]) or [] if r[3]][:2]) if c is not None]
            ok_alone = _node_parse(["\n".join(x for x in c.js if isinstance(x, str)) for c in alone]) if alone else None
            if alone and ok_alone is not None and len(ok_alone) < len(alone):
                fail(p["label"], f"its timeline code does not parse in this style ({err})")
            else:
                warn.append(f"{p['label']}: its timeline code does not parse with the sample values ({err}) - the same in its own "
                            f"style; in a video the planner gives it real ones")
        return probs, bad, warn
    finally:
        sys.dont_write_bytecode = old_bc
        try:
            RT.forget(sid + "__next")
        except Exception:
            pass
        sys.modules.pop(name, None)
        _rm(f)
        shutil.rmtree(tmp, ignore_errors=True)          # (our own temp folder - never a style folder)


# ================================================================================================ writing a style
def _write_theme(sid, text):
    """theme.py via temp + os.replace; its whole-second mtime always moves on and its .pyc goes (a rename of the same length within
    one second would otherwise load the OLD bytecode)"""
    U = _U()
    d = os.path.join(U.DIR, sid)
    f = os.path.join(d, "theme.py")
    try:
        old = os.path.getmtime(f)
    except OSError:
        old = None
    _write_text(f, text)
    try:
        if old is not None and int(os.path.getmtime(f)) <= int(old):
            t = int(old) + 1.25
            os.utime(f, (t, t))
    except OSError:
        pass
    for pyc in glob.glob(os.path.join(d, "__pycache__", "theme.*.pyc")):
        _rm(pyc)


def _still(p):
    """a pick's poster for the collage: its own (animindex, when already made), else its style's poster, else the neutral still"""
    AI, U = _AI(), _U()
    try:
        A = AI.entry(p.get("key")) or {}
        n = AI.poster_name(A) if A else None
        if n and os.path.isfile(AI._f("posters", n + ".jpg")):
            return AI._f("posters", n + ".jpg")
    except Exception:
        pass
    st = p.get("style") or ""
    cands = []
    try:
        sp = (AI.styles_view().get(st) or {}).get("poster")
        if sp:
            cands.append(AI._abs(sp))
    except Exception:
        pass
    if re.fullmatch(r"[a-z0-9_]{1,40}", st):
        cands += [os.path.join(ROOT, "app", "static", "styles", st + ".jpg"), U.path(st, "poster.jpg")]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    try:
        return AI.poster("neutral")
    except Exception:
        return None


def _collage(sid, picks):
    """poster.jpg = a collage of up to 4 picks of different kinds (1280x720); research/collage.jpg keeps a copy (the reel's
    app.reaper preview overwrites poster.jpg - the reel job puts the collage back). Never fails a Save."""
    U = _U()
    d = os.path.join(U.DIR, sid)
    try:
        from PIL import Image, ImageOps
        order, kinds = [], set()
        for p in picks:
            if p.get("kind") not in kinds and len(order) < 4:
                order.append(p)
                kinds.add(p.get("kind"))
        for p in picks:
            if p not in order and len(order) < 4:
                order.append(p)
        Wd, Hd, g = 1280, 720, 6
        hw, hh = (Wd - g) // 2, (Hd - g) // 2
        boxes = {1: [(0, 0, Wd, Hd)], 2: [(0, 0, hw, Hd), (hw + g, 0, hw, Hd)],
                 3: [(0, 0, hw, Hd), (hw + g, 0, hw, hh), (hw + g, hh + g, hw, hh)]}.get(len(order)) or \
            [(0, 0, hw, hh), (hw + g, 0, hw, hh), (0, hh + g, hw, hh), (hw + g, hh + g, hw, hh)]
        canvas = Image.new("RGB", (Wd, Hd), (10, 10, 14))
        for (x, y, w, h), p in zip(boxes, order):
            src = _still(p)
            if not src:
                continue
            try:
                with Image.open(src) as im:
                    canvas.paste(ImageOps.fit(im.convert("RGB"), (w, h)), (x, y))
            except Exception:
                continue
        os.makedirs(os.path.join(d, "research"), exist_ok=True)
        col = os.path.join(d, "research", "collage.jpg")
        tmp = col + f".{os.getpid()}.{threading.get_ident()}.tmp.jpg"
        canvas.save(tmp, quality=86)
        _replace(tmp, col)
        _put_collage(sid)
        return True
    except Exception as e:
        print(f"[animbuilder] {sid}: the poster collage could not be made ({type(e).__name__}: {str(e)[:100]})")
        return False


def _put_collage(sid):
    """research/collage.jpg -> poster.jpg (temp + os.replace with the Windows retry)"""
    d = os.path.join(_U().DIR, sid)
    col = os.path.join(d, "research", "collage.jpg")
    if not os.path.isfile(col):
        return False
    dst = os.path.join(d, "poster.jpg")
    tmp = dst + f".{os.getpid()}.{threading.get_ident()}.tmp.jpg"
    try:
        shutil.copyfile(col, tmp)
    except OSError:
        return False
    return _replace(tmp, dst)


def _slots(recipe):
    """the reel's slots (the same arithmetic as animbuilder_rt.sample over SHOW: 3.5 s on the footage, 4.5 s full-screen)"""
    try:
        slot = dict(_RT().SLOT)
    except Exception:
        slot = {"over": 3.5, "full": 4.5}
    by = {p["w"]: p for p in recipe.get("picks") or [] if isinstance(p, dict) and p.get("w")}
    t, out = 0.0, []
    for w in recipe.get("show") or list(by):
        p = by.get(w)
        if not p:
            continue
        d = slot["full" if p.get("layout") == "full" else "over"]
        out.append({"w": w, "key": p.get("key"), "t0": round(t, 3), "dur": d})
        t += d
    return out


def _research(sid, name, recipe):
    """research/devices.json (the reel's slots: names for the graphics quota) + research/BUILDER.md"""
    AT = _AT()
    d = os.path.join(_U().DIR, sid, "research")
    os.makedirs(d, exist_ok=True)
    try:
        me = recipe.get("measured") if recipe.get("composed") else None   # (RI 2b: a composed style's counts + minutes)
        _write_json(os.path.join(d, "devices.json"), AT.devices(_slots(recipe), recipe.get("picks") or [],
                                                                **({"counts": me.get("count"), "minutes": me.get("minutes")}
                                                                   if isinstance(me, dict) else {})))
    except Exception as e:
        print(f"[animbuilder] {sid}: devices.json not written ({type(e).__name__})")
    try:
        _write_text(os.path.join(d, "BUILDER.md"), AT.builder_md(sid, name, recipe))
    except Exception as e:
        print(f"[animbuilder] {sid}: BUILDER.md not written ({type(e).__name__})")


def _register(sid):
    """the style's theme.py loaded again + OUR names forced onto the running studio (user_styles.register keeps a stale function
    after an Edit: it only adds names studio.motion lacks)"""
    U = _U()
    mod = U._load(sid)
    M = sys.modules.get("studio.motion")
    if M is not None and mod is not None and hasattr(mod, "THEME"):
        M.THEMES[sid] = mod.THEME
        for fn in getattr(mod, "TEMPLATES", None) or []:
            n = getattr(fn, "__name__", "")
            if n.startswith(sid + "_") and n != "reaper_scene":   # (a style id "reaper": never over the scenes' interpreter)
                setattr(M, n, fn)
    return mod


# ================================================================================================ Save / Edit
def save(body, composed=False, measured=None, whens=None):
    """DESIGN 5.7: validate -> resolve the picks -> the draft check (theme.next.py) -> theme.py + request.json (ready, reel waiting) +
    the collage poster + devices.json + BUILDER.md + My animations -> force-register -> the reel job. Edit = body "update": "<id>"."""
    body = body if isinstance(body, dict) else {}
    try:
        return _save(body, composed, measured, whens)   # (RI 2b: composed / measured / whens - the composer's Python call only)
    except Exception as e:                              # a Save must answer a code, never a traceback on the page
        print(f"[animbuilder] save failed: {type(e).__name__}: {str(e)[:300]}")
        return _no("broken", [f"{type(e).__name__}: {str(e)[:160]}"])


def _clean_measured(m):
    """(RI 2b) a composed save's "measured" - every field checked, anything else left out: shot_len "a-b", gap_s 4-60, plan
    cut_mix / dissolve_len (stylekeys' own parsers), <= 4 niche lines of <= 400 characters, count {key: 0-200}, minutes 0-600,
    source <= 120 characters"""
    m = m if isinstance(m, dict) else {}
    AT = _AT()
    out = {}
    if AT._lenstr(m.get("shot_len")):
        out["shot_len"] = AT._lenstr(m.get("shot_len"))
    if isinstance(m.get("gap_s"), (int, float)) and not isinstance(m.get("gap_s"), bool) and 4 <= m["gap_s"] <= 60:
        out["gap_s"] = int(round(m["gap_s"]))
    from studio import stylekeys as SK
    pl = m.get("plan") if isinstance(m.get("plan"), dict) else {}
    plan = {}
    if "cut_mix" in pl and SK.mix({"cut_mix": pl["cut_mix"]}, log=None) is not None:
        plan["cut_mix"] = pl["cut_mix"]
    if "dissolve_len" in pl and SK.dissolve_len({"dissolve_len": pl["dissolve_len"]}, log=None) != SK.T:
        plan["dissolve_len"] = pl["dissolve_len"]
    if plan:
        out["plan"] = plan
    lines = [_text(x, 400) for x in (m.get("lines") or [])[:4] if isinstance(x, str)]
    if [x for x in lines if x]:
        out["lines"] = [x for x in lines if x]
    cnt = {str(k)[:120]: int(v) for k, v in (m.get("count") or {}).items()
           if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 200} if isinstance(m.get("count"), dict) else {}
    if cnt:
        out["count"] = cnt
    if isinstance(m.get("minutes"), (int, float)) and not isinstance(m.get("minutes"), bool) and 0 < m["minutes"] <= 600:
        out["minutes"] = round(float(m["minutes"]), 2)
    if isinstance(m.get("source"), str) and _text(m["source"], 120):
        out["source"] = _text(m["source"], 120)
    return out


def _save(body, composed=False, measured=None, whens=None):
    U = _U()
    upd = str(body.get("update") or "").strip() or None
    old_req = None
    if upd:
        if not ID_RX.match(upd) or not os.path.isfile(_req_path(upd)):
            return _no("not_found", [upd])
        old_req = _req(upd)
        if not _is_builder(old_req):
            return _no("not_builder", [upd])
    old = (old_req or {}).get("anim_builder") or {}
    by_composer = bool(composed)
    composed = bool(composed) or bool(old.get("composed"))   # (RI 2b: only the composer's call sets it - a page body never; an
    measured = _clean_measured(measured) if (composed and measured is not None) else (   #  Edit keeps it, its measured too)
        _clean_measured(old.get("measured")) if composed else None)
    if composed and whens is None:                       # (an Edit of a composed style: each pick's own "when" line again)
        whens = {p["key"]: p.get("when") or "" for p in old.get("picks") or [] if isinstance(p, dict) and p.get("key")}
    name = _text(body.get("name") if "name" in body else (old_req or {}).get("name"), NAME_MAX)
    if not name:
        return _no("no_name")
    niche = _text(body.get("niche") if "niche" in body else old.get("niche"), NICHE_MAX)
    keys, refusal = _keys(body)
    if refusal:
        return refusal
    colors, refusal = _colors(body.get("colors") if "colors" in body else old.get("colors"))
    if refusal:
        return refusal
    fonts = "gta6" if str(body.get("fonts") if "fonts" in body else old.get("fonts") or "").lower() == "gta6" else "keep"
    pace = _choice(body.get("pace") if "pace" in body else old.get("pace"), PACES, "auto")
    density = _choice(body.get("density") if "density" in body else old.get("density"), DENSITIES, "auto")
    labels, keep = _labels(body), _keepset(body)
    if upd and "labels" not in body:
        labels = {p["key"]: p["label"] for p in old.get("picks") or [] if p.get("key") and p.get("label")}
    if upd and "keep" not in body:
        keep = {p["key"] for p in old.get("picks") or [] if p.get("keep")}
    with _locked() as held:
        if not held:
            return _no("busy")
        mine = name.casefold()
        for r in U.requests():
            if r.get("id") != upd and not r.get("pack") and not r.get("addon") and os.path.isdir(os.path.join(U.DIR, str(r.get("id")))) \
                    and _text(r.get("name"), 200).casefold() == mine:
                return _no("name_taken", [r.get("name")])
        AT, RT = _AT(), _RT()
        _M()
        sid = upd or AT.make_id(name)
        frozen = AT.frozen(old) if upd else {}
        ents = {}
        picks, refusal, cat = _resolve(keys, sid, labels, keep, frozen=frozen, entries=ents,
                                       whens=(dict(whens or {}) if composed else None))
        if refusal:
            return refusal
        look_t, look_s = _look(body.get("look") if "look" in body else old.get("look"), ents)
        info = AT.info(name, niche, picks, ents, pace=pace, density=density, look=look_s,
                       **({"measured": measured, "composed": True} if composed else {}))
        if colors["preset"] == "original":
            colors = dict(colors, accent=info.get("accent"))
        retired = AT.retire(old, keys) if upd else []
        recipe = AT.recipe_of(name, picks, info, colors, fonts=fonts, look=look_t, pace=pace, density=density,
                              scope=old.get("scope", True) if upd else True, retired=retired, old=old or None,
                              **({"composed": True, "measured": measured} if composed else {}))
        recipe["show"] = AT.show(picks)
        text = AT.theme_text(sid, recipe)
        d = os.path.join(U.DIR, sid)
        new_dir = not os.path.isdir(d)
        os.makedirs(os.path.join(d, "research"), exist_ok=True)
        try:
            probs, bad, warn = _draft_check(sid, recipe, AT.theme_text(sid, recipe, draft=True))
        except Exception:
            if new_dir:
                _drop_new(d)
            raise
        for w in warn:
            print(f"[animbuilder] {sid}: warning: {w}")
        if probs:
            for x in probs:
                print(f"[animbuilder] {sid}: {x}")
            if new_dir:
                _drop_new(d)
            return _no("broken", bad or [p["label"] for p in picks], problems=probs[:12])
        now = time.time()
        req = dict(old_req or {})
        same_reel = bool(composed and upd and isinstance(req.get("anim_reel"), dict) and req.get("name") == name   # (RI 2b: a
                         and [(p.get("key"), p.get("label"), bool(p.get("keep"))) for p in old.get("picks") or []   # composed
                              if isinstance(p, dict)]                                                                       # style's
                         == [(p.get("key"), p.get("label"), bool(p.get("keep"))) for p in picks] and old.get("colors") == colors   # Edit
                         and (old.get("fonts") or "keep") == fonts and old.get("look") == look_t)   # of only its measured numbers:
        req.update({"id": sid, "name": name, "niche": info.get("niche") or niche, "notes": req.get("notes") or "", "files": req.get("files") or [],
                    "status": "ready", "stage": "done", "pct": 100, "detail": "Made with the Animation Builder",   # its reel stays)
                    "created": req.get("created") or now, "anim_builder": recipe,
                    "anim_reel": (dict(req["anim_reel"]) if same_reel else
                                  {"state": "waiting", "detail": "", "pid": None, "t": now, "tries": 0}),
                    "anim_swatches": _swatches(colors, info, picks)})
        for k in ("format", "error", "hidden"):
            req.pop(k, None)
        tf = os.path.join(d, "theme.py")
        try:
            old_text = open(tf, encoding="utf-8").read() if os.path.isfile(tf) else None
        except OSError:
            old_text = None
        try:
            _write_theme(sid, text)
            U.write(req)
        except Exception:
            if new_dir:
                _drop_new(d)
            elif old_text is not None:                  # an Edit whose request.json could not be written: the old theme.py again
                try:
                    _write_theme(sid, old_text)
                except Exception:
                    pass
            raise
        _collage(sid, picks)
        _research(sid, name, recipe)
        if old.get("composed") and not by_composer:      # (RI 2b: the composer's picks are not the member's likes - a page Edit of
            cat = [k for k in cat if k not in {p.get("key") for p in old.get("picks") or [] if isinstance(p, dict)}]   # a composed
        if cat and not by_composer:                      #  style adds only the picks the member added)
            try:
                _AI().mine_update(add=cat)
            except Exception as e:
                print(f"[animbuilder] {sid}: My animations not updated ({type(e).__name__})")
        mod = _register(sid)
    if not same_reel:
        _kick()
    return {"ok": True, "id": sid, "name": name, "status": "ready", "reel": req["anim_reel"].get("state") if same_reel else "waiting",
            "n": len(picks), "version": recipe["version"], "update": bool(upd), "warnings": warn,
            "templates": [f.__name__ for f in getattr(mod, "TEMPLATES", None) or []]}


def _drop_new(d):
    """a NEW style's folder after a failed check: only what this Save put there (never a recursive delete)"""
    for f in ("theme.next.py", "theme.py", "request.json", "poster.jpg"):
        _rm(os.path.join(d, f))
    for f in glob.glob(os.path.join(d, "research", "*")) + glob.glob(os.path.join(d, "__pycache__", "*.pyc")):
        if os.path.basename(f) in ("collage.jpg", "devices.json", "BUILDER.md") or f.endswith(".pyc"):
            _rm(f)
    for sub in ("research", "__pycache__", ""):
        try:
            os.rmdir(os.path.join(d, sub) if sub else d)
        except OSError:
            pass


# ================================================================================================ read side (files only)
def get_style(id):
    """a builder style for Edit: its recipe + what the page needs to load it into the tray and the panel (None = not a builder style)"""
    if not ID_RX.match(str(id or "")):
        return None
    r = _req(id)
    if not _is_builder(r):
        return None
    rec = r["anim_builder"]
    picks = [p for p in rec.get("picks") or [] if isinstance(p, dict)]
    return {"ok": True, "id": id, "name": r.get("name") or rec.get("name") or id, "niche": r.get("niche") or rec.get("niche") or "",
            "recipe": rec, "keys": [p.get("key") for p in picks], "labels": {p.get("key"): p.get("label") for p in picks},
            "keep": [p.get("key") for p in picks if p.get("keep")], "colors": rec.get("colors") or {}, "fonts": rec.get("fonts") or "keep",
            "look": rec.get("look"), "pace": rec.get("pace") or "auto", "density": rec.get("density") or "auto",
            "reel": _reel_view(r.get("anim_reel") or {}), "poster_url": _url(id, "poster.jpg"), "preview_url": _url(id, "preview.mp4")}


def styles():
    """[B] the "Your Animation Builder styles" row, newest first - request.json files only (the page's GET)"""
    out = []
    ids = _builder_ids()
    try:
        anims = _AI().animations() if ids else {}
    except Exception:
        anims = {}
    for sid in ids:
        r = _req_cached(sid) or {}
        rec = r.get("anim_builder") or {}
        reel = r.get("anim_reel") or {}
        b = {"id": sid, "name": r.get("name") or rec.get("name") or sid, "n": len(rec.get("picks") or []),
             "status": r.get("status") or "ready", "reel": _reel_view(reel), "detail": str(reel.get("detail") or ""),
             "gone": _gone_count(rec, anims), "min": _reel_minutes(rec), "poster_url": _url(sid, "poster.jpg"),
             "preview_url": _url(sid, "preview.mp4"), "colors": dict(r.get("anim_swatches") or rec.get("colors") or {}),
             "updated": rec.get("edited") or r.get("created") or r.get("updated")}       # the member's last change (not a reel write)
        out.append((_num(b["updated"]), _num(r.get("created")), b))
    out.sort(key=lambda x: (-x[0], -x[1]))         # "edited" is whole seconds: two saves in one second -> the later created first
    return [b for _, _, b in out]


def _num(v):
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def presets():
    """[P] the colour presets (animbuilder_rt.PRESETS) + "like:<style>" for every style whose palette the index knows (the page
    shows the ticked sources' and the member's own styles)"""
    out = [dict(p) for p in _RT().PRESETS]
    try:
        sv = _AI().styles_view()
    except Exception:
        sv = {}
    for sid, st in sv.items():
        pal = (st or {}).get("palette") or {}
        acc = pal.get("accent")
        if not (isinstance(acc, str) and HEX_RX.match(acc)):
            continue
        out.append({"id": f"like:{sid}", "style": st.get("name") or sid, "user": bool(st.get("user")),
                    **{k: (pal.get(k).upper() if isinstance(pal.get(k), str) and HEX_RX.match(pal.get(k)) else None)
                       for k in ("accent", "accent2", "light", "dark")}})
    return out


# ================================================================================================ rename / delete / restore
def rename(id, name):
    """STYLE name + request.json name + theme.py regenerated (id and wrapper names unchanged)"""
    name = _text(name, NAME_MAX)
    if not name:
        return _no("no_name")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", str(id or "")) or not os.path.isfile(_req_path(id)):
        return _no("not_found", [id])
    if not ID_RX.match(id):
        return _no("not_builder", [id])
    U, AT = _U(), _AT()
    with _locked(wait=5) as held:
        if not held:
            return _no("busy")
        r = _req(id)
        if not _is_builder(r):
            return _no("not_builder", [id])
        for o in U.requests():
            if o.get("id") != id and not o.get("pack") and not o.get("addon") and _text(o.get("name"), 200).casefold() == name.casefold():
                return _no("name_taken", [o.get("name")])
        rec = dict(r["anim_builder"], name=name, info=AT.rename_info(r["anim_builder"].get("info") or {}, name), edited=int(time.time()))
        text = AT.theme_text(id, rec)
        compile(text, "theme.py", "exec")               # (only literals changed: a compile is the check)
        r.update(name=name, anim_builder=rec)
        _write_theme(id, text)
        U.write(r)
        _research(id, name, rec)
        if "studio.motion" in sys.modules:
            _register(id)
    return {"ok": True, "id": id, "name": name}


def _users(sid, skip=None):
    """what still uses a style - read-only: videos in the making (projects/*/job.json options.style, any status but done / error /
    cancelled - studio/scripter.py's JOB_FINISHED rule: "interrupted" = a studio restart cut its render off and it resumes, "pending"
    / "downloading" go on too), Channel Autopilot (library/autopilot/state.json "style") and every Autopilot video in the making
    (library/autopilot/runs/<id>.json at stage script / voice / render / sound - autopilot.ACTIVE: each run keeps the style it was
    started with, Autopilot's own style may have been switched since)"""
    out = []
    try:
        proj = _AI().PROJ
        names = sorted(os.listdir(proj))
    except Exception:
        proj, names = None, []
    for slug in names:
        if slug.startswith((".", "_")) or (skip and slug == skip):   # (RI 2b: skip = the video the composer is building it for)
            continue
        j = _J(os.path.join(proj, slug, "job.json"))
        status = j.get("status") if isinstance(j, dict) else None
        if (isinstance(status, str) and status and status not in JOB_FINISHED
                and str((j.get("options") or {}).get("style") or "") == sid):
            out.append(str(j.get("title") or (j.get("options") or {}).get("title") or slug))
    st = _J(os.path.join(AP_DIR, "state.json"))
    ap = isinstance(st, dict) and str(st.get("style") or "") == sid
    if not ap:
        try:
            runs = sorted(f for f in os.listdir(os.path.join(AP_DIR, "runs")) if f.endswith(".json"))
        except OSError:
            runs = []
        for f in runs:
            r = _J(os.path.join(AP_DIR, "runs", f))
            if isinstance(r, dict) and r.get("stage") in AP_ACTIVE and str(r.get("style") or "") == sid:
                ap = True
                break
    if ap:
        out.append("Channel Autopilot")
    return out


def _move(src, dst):
    """a style folder moved whole: os.rename (atomic; retried while Windows holds a file in it); another drive -> shutil.move"""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for _ in range(20):
        try:
            os.rename(src, dst)
            return True
        except PermissionError:
            time.sleep(0.1)
        except OSError as e:
            if getattr(e, "errno", None) == 18 or getattr(e, "winerror", None) == 17:   # EXDEV / ERROR_NOT_SAME_DEVICE
                shutil.move(src, dst)
                return True
            time.sleep(0.1)
    return False


def delete(id):
    """refused (in_use) while a video in the making or Autopilot uses it; else user_styles/<id> -> library/animbuilder/removed/
    <id>-<YYYYmmdd-HHMMSS> (nothing is lost: restore <id>). Any style not made with the Animation Builder: not_builder, kept."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", str(id or "")):
        return _no("not_found", [id])
    U = _U()
    r = _req(id)
    if r is None:
        return _no("not_found", [id])
    if not _is_builder(r) or not ID_RX.match(id):
        return _no("not_builder", [id])
    with _locked(wait=5) as held:
        if not held:
            return _no("busy")
        users = _users(id)
        if users:
            return _no("in_use", users)
        reel = r.get("anim_reel") or {}
        if reel.get("state") == "rendering" and _lock_alive(_int(reel.get("pid")), reel.get("started")):
            return _no("busy", ["its preview reel is being made"])
        dst = _f("removed", f"{id}-{time.strftime('%Y%m%d-%H%M%S')}")
        k = 2
        while os.path.exists(dst):
            dst = _f("removed", f"{id}-{time.strftime('%Y%m%d-%H%M%S')}-{k}")
            k += 1
        if not _move(os.path.join(U.DIR, id), dst):
            return _no("busy", ["a file of the style is open"])
        _RQ.pop(_req_path(id), None)
    return {"ok": True, "moved": True, "id": id, "to": dst}


def restore(id):
    """the newest removed copy of a builder style back into user_styles/<id> (refused when that id is on this PC again)"""
    if not ID_RX.match(str(id or "")):
        return _no("not_found", [id])
    U = _U()
    cands = sorted(glob.glob(_f("removed", f"{id}-*")), key=os.path.getmtime, reverse=True)
    cands = [c for c in cands if os.path.isfile(os.path.join(c, "request.json")) and re.fullmatch(re.escape(id) + r"-\d{8}-\d{6}(-\d+)?",
                                                                                                   os.path.basename(c))]
    if not cands:
        return _no("not_found", [id])
    with _locked(wait=5) as held:
        if not held:
            return _no("busy")
        dst = os.path.join(U.DIR, id)
        if os.path.exists(dst):
            return _no("exists", [id])
        if not _move(cands[0], dst):
            return _no("busy", ["a file of the removed copy is open"])
        r = _req(id) or {}
        if "studio.motion" in sys.modules:
            try:
                _register(id)
            except Exception as e:
                print(f"[animbuilder] {id}: restored, but its theme.py does not load here ({type(e).__name__})")
    return {"ok": True, "id": id, "name": r.get("name") or id}


# ================================================================================================ check / refresh
def check(id):
    """what is wrong with a builder style ([] = nothing): picks whose source is gone, picks whose source changed its parameters or
    its planner line ("run refresh"), source style sheets that cannot be read, a failed preview reel"""
    r = _req(id) if ID_RX.match(str(id or "")) else None
    if r is None:
        return [f"{id}: no such style on this PC"]
    if not _is_builder(r):
        return [f"{id} was not made with the Animation Builder"]
    U, AT, RT = _U(), _AT(), _RT()
    _M()
    out = []
    try:
        U._load(id)
    except Exception as e:
        return [f"theme.py does not load: {type(e).__name__}: {str(e)[:200]}"]
    rec = r["anim_builder"]
    ents = {}
    for p in rec.get("picks") or []:
        lab, fn = p.get("label") or p.get("w"), p.get("fn")
        src = RT.source(p)
        gone = [t for t in p.get("bundle") or [] if RT._theme_dict(t) is None]
        if src is None or gone:
            out.append(f"{lab} ({p.get('style_name') or p.get('style')}'s {fn}): its style is not on this PC any more - its shots keep "
                       f"their footage (python -m studio.animbuilder edit {id} --drop {p.get('key')})")
            continue
        if p.get("keep_name"):
            continue
        cur = AT.sig_of(src)
        if json.loads(json.dumps(cur)) != (p.get("sig") or []):
            was = ", ".join(str(x[0]) for x in p.get("sig") or [])
            now = ", ".join(str(x[0]) for x in cur)
            out.append(f"{lab}: {fn} changed its parameters ({was} -> {now}) - run: python -m studio.animbuilder refresh {id}")
            continue
        A = _record(p.get("key"))
        if A and A.get("ok") is not False:
            st = A.get("style")
            if st not in ents:
                ents[st] = _style_entry(st)
            if AT.planner_line(ents[st], fn, p.get("w")) is None:
                continue                                # a synthesised line follows the member's newest examples: never a nag
            q = AT.pick_record(A, id, set(), style_entry=ents[st], label=p.get("label"), keep=p.get("keep"), w=p.get("w"),
                               when=p.get("when") if "when" in p else None)   # (RI 2b: a composed pick's own line)
            if q.get("line") and q["line"] != p.get("line"):
                out.append(f"{lab}: its planner line changed in {p.get('style_name') or st} - run: python -m studio.animbuilder refresh {id}")
    rep = RT.report(id) or {}
    for t in rep.get("skipped") or []:
        out.append(f"the style sheet of {t} cannot be read - its animations skip (the shots keep their footage)")
    reel = r.get("anim_reel") or {}
    if reel.get("state") == "error":
        out.append(f"its preview reel could not be made ({reel.get('detail') or 'see research/preview.log'}) - "
                   f"python -m studio.animbuilder reel {id}")
    return out


def refresh(id=None):
    """DESIGN 5.9 G5: every pick's planner line, sample, bundle, doc and fallback signature read again from the CURRENT sources (a
    git pull, a re-reaped member style), through the same draft check; wrapper names, labels, colours and INFO stay. id None = all"""
    ids = [id] if id else _builder_ids()
    out = []
    for sid in ids:
        try:
            out += _refresh_one(sid)
        except Exception as e:
            out.append(f"{sid}: NOT refreshed ({type(e).__name__}: {str(e)[:160]}) - its theme.py stays as it was")
    return out or ["no Animation Builder style on this PC"]


def _refresh_one(sid):
    U, AT, RT = _U(), _AT(), _RT()
    _M()
    with _locked(wait=30) as held:
        if not held:
            return [f"{sid}: a save runs right now - try again in a moment"]
        r = _req(sid) if ID_RX.match(str(sid or "")) else None
        if not _is_builder(r):
            return [f"{sid}: not an Animation Builder style"]
        rec = r["anim_builder"]
        ents, changed, gone = {}, [], []

        def again(p):
            A = _record(p.get("key"))
            if not A or A.get("ok") is False or RT.source(p) is None:
                gone.append(p.get("label") or p.get("w"))
                return p
            st = A.get("style")
            if st not in ents:
                ents[st] = _style_entry(st)
            q = AT.pick_record(A, sid, set(), style_entry=ents[st], label=p.get("label"), keep=p.get("keep"), w=p.get("w"),
                               when=p.get("when") if "when" in p else None)   # (RI 2b: a composed pick keeps its own line)
            q["from"] = p.get("from") or q.get("from")
            if q != p:
                changed.append(p.get("label") or p.get("w"))
            return q
        picks = [again(p) for p in rec.get("picks") or [] if isinstance(p, dict)]
        n_live = len(changed)
        retired = [again(p) for p in rec.get("retired") or [] if isinstance(p, dict)]
        note = f" ({len(gone)} no longer on this PC: {', '.join(gone)} - their shots keep the footage)" if gone else ""
        if not changed:
            return [f"{sid}: up to date ({len(picks)} animations){note}"]
        rec2 = dict(rec, picks=picks, retired=retired, refreshed=int(time.time()))
        probs, bad, warn = _draft_check(sid, rec2, AT.theme_text(sid, rec2, draft=True), skip=set(gone))
        if probs:
            return [f"{sid}: NOT refreshed - {'; '.join(probs[:4])} - its theme.py stays as it was"]
        r["anim_builder"] = rec2
        _write_theme(sid, AT.theme_text(sid, rec2))
        U.write(r)
        _research(sid, r.get("name") or sid, rec2)
        if "studio.motion" in sys.modules:
            _register(sid)
    what = ", ".join(changed[:n_live]) or "retired ones only"
    return [f"{sid}: refreshed {len(changed)} animation{'' if len(changed) == 1 else 's'} ({what}){note}"]


# ================================================================================================ the live preview
def live(body):
    """keys -> pick records -> animbuilder_rt.live_page in library/animbuilder/live/<h>/ (the API serves it): the page's live preview"""
    body = body if isinstance(body, dict) else {}
    keys, refusal = _keys(body)
    if refusal:
        return refusal
    colors, refusal = _colors(body.get("colors"))
    if refusal:
        return refusal
    AT, RT = _AT(), _RT()
    M = _M()
    fonts = "gta6" if str(body.get("fonts") or "").lower() == "gta6" else "keep"
    labels, keep = _labels(body), _keepset(body)
    with _LIVE_T:
        picks, failed, taken = [], [], set()
        for k in keys:
            A = _record(k)
            if not A:
                return _no("bad_key", [k])
            p = AT.pick_record(A, "ab_live", taken, style_entry=None, label=labels.get(k) or A.get("name"), keep=k in keep)
            if not p.get("w"):
                failed.append({"key": k, "code": "broken"})
                continue
            picks.append(p)
        if not picks:
            return {"ok": True, "id": None, "url": None, "slots": [], "total": 0, "failed": failed}
        if colors["preset"] == "original":
            cnt = {}
            for p in picks:
                cnt[p["style"]] = cnt.get(p["style"], 0) + 1
            dom = max(cnt, key=lambda s: cnt[s])
            th = next((p.get("inline") or (p.get("bundle") or [None])[-1] for p in picks if p["style"] == dom), None) or dom
            acc = str((M.THEMES.get(th) or {}).get("accent") or "")
            colors = dict(colors, accent=acc.upper() if HEX_RX.match(acc) else None)
        look_t, _ls = _look(body.get("look"), {})
        h = hashlib.sha1(json.dumps([[p["key"], p["keep"], p["label"]] for p in picks] + [colors, look_t, fonts], sort_keys=True,
                                    default=str).encode("utf-8")).hexdigest()[:12]
        out_dir = os.path.join(RT.LIVE, h)
        with _fast_stock():
            res = RT.live_page(out_dir, picks, colors, look_t, fonts)
    return {"ok": True, "id": h, "url": f"/api/animbuilder/live/{h}/index.html", "slots": res.get("slots") or [],
            "total": res.get("total") or 0, "failed": list(res.get("failed") or []) + failed}


# ================================================================================================ the preview reel (G6)
def _reel_lockf():
    return _f(".reel.lock")


def _needs_reel(r):
    reel = (r or {}).get("anim_reel") or {}
    st = reel.get("state")
    return st == "waiting" or (st == "rendering" and not _lock_alive(_int(reel.get("pid")), reel.get("started")))


def _set_reel(sid, expect_t=None, **kw):
    """anim_reel of request.json updated (only those keys, on a fresh read, under the Save lock); expect_t = only while it is still
    the queue entry the job took (an Edit meanwhile queued it again) -> True when written"""
    U = _U()
    with _locked(wait=30) as held:
        r = _req(sid)
        if not _is_builder(r):
            return False
        reel = dict(r.get("anim_reel") or {})
        if expect_t is not None and reel.get("t") != expect_t:
            return False
        reel.update(kw)
        r["anim_reel"] = reel
        if not held:
            print(f"[animbuilder] {sid}: the save lock was busy for 30 s - its reel state is written anyway")
        U.write(r)
        return True


def _spawn_reel():
    """python -m studio.animbuilder reel --bg, DETACHED at low priority (it survives a studio restart; the 2.7 spawn pattern)"""
    U = _U()
    os.makedirs(DIR, exist_ok=True)
    cmd = [sys.executable, "-u", "-m", "studio.animbuilder", "reel", "--bg"]
    if os.path.abspath(U.DIR) != os.path.abspath(os.path.join(ROOT, "user_styles")):
        cmd += ["--styles", U.DIR]                      # a test's temp user_styles
    env = dict(os.environ, PYTHONIOENCODING="utf-8", RONA_ANIMBUILDER_DIR=DIR)
    env.pop("_RONA_LICENSE_OK", None)                    # the job checks the licence itself
    if os.name == "nt":
        kw = {"creationflags": 0x08000000 | 0x00004000}  # CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS (every child inherits it)
    else:
        cmd = ["nice", "-n", "10", *cmd]
        kw = {"start_new_session": True}
    try:
        lf = _f("reel.log")                             # appended: a job that is still starting keeps its own lines (a second
        big = os.path.isfile(lf) and os.path.getsize(lf) > 256 * 1024   # spawn exits on the lock - it never wipes the log)
        with open(lf, "w" if big else "a", encoding="utf-8") as log:
            log.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')} reel job started\n")
            log.flush()
            subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, **kw)
    except OSError as e:
        print(f"[animbuilder] the preview reel job could not start: {e}")
        return False
    return True


def _kick():
    """start the reel job unless one runs (at most once every 2 min from this process: never a spawn storm - a job started at low
    priority on a busy PC took up to a minute to take its lock, and the page's GETs in between started a second one)"""
    if _holder(_reel_lockf()):
        return False
    if time.time() - _SPAWNED[0] < 120:
        return False
    ok = _spawn_reel()
    if ok:
        _SPAWNED[0] = time.time()
    return ok


def reel_queue(id):
    """make the preview reel (again): anim_reel waiting (its tries reset), the job started unless one runs"""
    r = _req(id) if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", str(id or "")) else None
    if r is None:
        return _no("not_found", [id])
    if not _is_builder(r) or not ID_RX.match(id):
        return _no("not_builder", [id])
    _set_reel(id, state="waiting", detail="", pid=None, t=time.time(), tries=0)
    _kick()
    return {"ok": True, "id": id, "reel": "waiting"}


def reel_requeue():
    """restart-safe (every GET of the page): builder styles waiting for their reel, or "rendering" by a job that is gone, while no
    reel job runs -> the job is started (it takes them all). -> how many were waiting when it started it (0 = nothing to do / runs)"""
    try:
        if _holder(_reel_lockf()):
            return 0
        n = sum(1 for sid in _builder_ids() if _needs_reel(_req_cached(sid)))
        return n if n and _kick() else 0
    except Exception as e:
        print(f"[animbuilder] reel_requeue: {type(e).__name__}: {str(e)[:120]}")
        return 0


# lifted from the owner tool studio/tplcatalog.py (616-664, untracked - never imported): one HyperFrames render at a time on this PC
def _free_ram_gb():
    try:
        if os.name == "nt":
            import ctypes

            class _MS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                            ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong), ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong),
                            ("ae", ctypes.c_ulonglong)]
            m = _MS()
            m.l = ctypes.sizeof(_MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.avail / 2 ** 30
        if sys.platform == "darwin":                    # macOS: free + inactive + speculative pages (no psutil needed)
            out = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=10).stdout
            ps = int((re.search(r"page size of (\d+)", out) or re.search(r"(4096)", "4096")).group(1))
            pages = sum(int(m.group(1)) for k in ("free", "inactive", "speculative")
                        for m in [re.search(r"Pages %s:\s+(\d+)" % k, out)] if m)
            return pages * ps / 2 ** 30
        import psutil
        return psutil.virtual_memory().available / 2 ** 30
    except Exception:
        return 99.0


def _renders_running():
    """command lines of HyperFrames renders running on this PC (any project)"""
    try:
        if os.name == "nt":
            ps = "Get-CimInstance Win32_Process -Filter \"name='node.exe'\" | ForEach-Object { $_.CommandLine }"
            o = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60).stdout
        else:
            o = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True, timeout=30).stdout
        return [ln.strip()[:120] for ln in o.splitlines() if "hyperframes" in ln and " render" in ln]
    except Exception:
        return []


def _wait_resources(min_ram=3.0, min_disk=6.0, max_wait=3 * 3600, log=print):
    """before the reel render: free RAM >= 3 GB, free disk >= 6 GB, no other HyperFrames render (checked every 30 s, at most 3 h)
    -> (True, "") | (False, why)"""
    t0, said = time.time(), 0.0
    while True:
        ram, disk, busy = _free_ram_gb(), shutil.disk_usage(ROOT).free / 2 ** 30, _renders_running()
        if ram >= min_ram and disk >= min_disk and not busy:
            log(f"[animbuilder] free RAM {ram:.1f} GB, disk {disk:.1f} GB, no other render - go")
            return True, ""
        if time.time() - t0 > max_wait:
            return False, f"the PC stayed busy for 3 hours (free RAM {ram:.1f} GB, disk {disk:.1f} GB, other renders {len(busy)})"
        if time.time() - said > 300:
            log(f"[animbuilder] waiting for a free PC: RAM {ram:.1f} GB (need {min_ram}), disk {disk:.1f} GB (need {min_disk}), "
                f"other renders running: {len(busy)}")
            said = time.time()
        time.sleep(30)


def _last_line(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = [ln.strip() for ln in fh.read().splitlines() if ln.strip()]
        return lines[-1][:300] if lines else ""
    except OSError:
        return ""


def _next_reel(seen):
    """(sid, t) of the oldest builder style waiting for its reel (or "rendering" by a job that is gone) not taken in this run yet"""
    rows = []
    for sid in _builder_ids():
        r = _req(sid) or {}
        reel = r.get("anim_reel") or {}
        if _needs_reel(r) and (sid, reel.get("t")) not in seen:
            rows.append((float(reel.get("t") or r.get("updated") or 0), sid, reel.get("t")))
    rows.sort()
    return (rows[0][1], rows[0][2]) if rows else (None, None)


def run_reel(log=print):
    """the reel job (python -m studio.animbuilder reel --bg): .reel.lock, then every waiting builder style, oldest first: a free PC
    -> "rendering" -> python -m app.reaper preview <id> at low priority (research/preview.log) -> the collage back over poster.jpg,
    "done" (or "error" + the log's last line); none left -> the lock goes. -> 0"""
    from studio import procprio
    lk = _pidlock(_reel_lockf())
    if not lk:
        log("[animbuilder] another preview reel job runs - it takes every waiting style")
        return 0
    seen = set()
    try:
        while True:
            sid, t = _next_reel(seen)
            if not sid:
                _unlock(lk)                             # a Save between the last look and here: look once more
                sid, t = _next_reel(seen)
                if not sid or not _pidlock(_reel_lockf()):
                    return 0
                lk = _reel_lockf()
            seen.add((sid, t))
            U = _U()
            d = os.path.join(U.DIR, sid)
            r = _req(sid) or {}
            tries = _int((r.get("anim_reel") or {}).get("tries")) + 1
            if tries > REEL_TRIES:
                _set_reel(sid, expect_t=t, state="error", pid=None, detail=f"the preview reel could not be made ({REEL_TRIES} tries)")
                continue
            ok, why = _wait_resources(log=log)
            if not ok:
                _set_reel(sid, expect_t=t, state="error", pid=None, detail=why)
                continue
            if not os.path.isfile(os.path.join(d, "theme.py")):
                continue
            if not _set_reel(sid, expect_t=t, state="rendering", pid=os.getpid(), started=time.time(), tries=tries, detail=""):
                continue                                # queued again meanwhile: the next look takes the new entry
            os.makedirs(os.path.join(d, "research"), exist_ok=True)
            logf = os.path.join(d, "research", "preview.log")
            env = dict(os.environ, PYTHONIOENCODING="utf-8")
            env.pop("_RONA_LICENSE_OK", None)
            log(f"[animbuilder] {sid}: making its preview reel (python -m app.reaper preview {sid}) ...")
            try:
                with open(logf, "w", encoding="utf-8") as fh:
                    rc = procprio.run([sys.executable, "-m", "app.reaper", "preview", sid], low=lambda: True, stdout=fh,
                                      stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=ROOT, env=env)
            except Exception as e:
                rc, msg = 1, f"{type(e).__name__}: {str(e)[:200]}"
                try:
                    with open(logf, "a", encoding="utf-8") as fh:
                        fh.write("\n" + msg + "\n")
                except OSError:
                    pass
            if not os.path.isdir(d):                    # deleted meanwhile
                continue
            _put_collage(sid)
            if rc == 0:
                _set_reel(sid, expect_t=t, state="done", pid=None, tries=0, detail="", done=time.time())
                log(f"[animbuilder] {sid}: preview reel ready")
            else:
                why = _last_line(logf) or f"the render stopped (exit {rc})"
                _set_reel(sid, expect_t=t, state="error", pid=None, detail=why)
                log(f"[animbuilder] {sid}: the preview reel could not be made - {why}")
    finally:
        _unlock(lk)


# ================================================================================================ the console
FWD = ("index", "list", "add", "hide", "unhide", "remove", "draft", "publish", "probe")


def _take(argv, flags=(), values=(), multi=()):
    """--flag / --value v / --multi a b c (until the next --x) -> (opts, positionals)"""
    out, rest, i = {}, [], 0
    while i < len(argv):
        x = argv[i]
        k = x[2:] if x.startswith("--") else None
        if k in flags:
            out[k] = True
        elif k in values and i + 1 < len(argv):
            out[k] = argv[i + 1]
            i += 1
        elif k in multi:
            vals = []
            while i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                vals.append(argv[i + 1])
                i += 1
            out.setdefault(k, []).extend(vals)
        else:
            rest.append(x)
        i += 1
    return out, rest


COLOR_FLAGS = ("preset", "accent", "accent2", "light", "dark", "fonts", "look", "pace", "density", "niche", "name")


def _body_flags(o, base=None):
    """the console's colour / look / rhythm flags over a body (an Edit's recipe, the page's draft)"""
    b = dict(base or {})
    c = dict(b.get("colors") or {})
    if o.get("preset"):
        c = {"preset": o["preset"]}
    for k in ("accent", "accent2", "light", "dark"):
        if k in o:
            c[k] = None if str(o[k]).lower() in ("keep", "none") else o[k]
            if not o.get("preset") and c.get("preset") in (None, "original"):
                c["preset"] = "custom"
    if c:
        b["colors"] = c
    for k in ("fonts", "look", "pace", "density", "niche", "name"):
        if k in o:
            b[k] = o[k]
    return b


def _print_save(res, what="Saved"):
    if not res.get("ok"):
        print(f"NOT {what.upper()} ({res.get('code')}): {say(res)}")
        for p in res.get("problems") or []:
            print(f"  - {p}")
        return 1
    print(f'{what} "{res["name"]}" ({res["id"]}): {res["n"]} animation{"" if res["n"] == 1 else "s"}, ready now - it is on HOME '
          f'(the first tab) with YOUR STYLE ("make my video" and Channel Autopilot can use it). Its preview reel is made in the background as soon as '
          f'the PC is free (python -m studio.animbuilder show {res["id"]}).')
    for w in res.get("warnings") or []:
        print(f"  warning: {w}")
    return 0


def _show_style(sid):
    r = _req(sid)
    rec = r["anim_builder"]
    reel = r.get("anim_reel") or {}
    c = rec.get("colors") or {}
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(rec.get("edited") or rec.get("made") or time.time()))
    print(f'{sid}  "{r.get("name")}"  - an Animation Builder style, version {rec.get("version") or 1}, saved {when}')
    print(f"  niche: {rec.get('niche') or '-'}   shots {rec.get('shot_len') or '?'} s   about one animation every {rec.get('gap_s') or 12} s"
          f"   fonts: {'GTA 6' if rec.get('fonts') == 'gta6' else 'each animation' + chr(39) + 's own'}   footage look: {rec.get('look') or 'natural'}")
    col = lambda k: c.get(k) or "its own"          # noqa: E731
    print(f"  colours: preset {c.get('preset') or 'custom'} - main {col('accent')}, second {col('accent2')}, light parts {col('light')}, "
          f"dark parts {col('dark')}")
    st = _reel_view(reel)
    print(f"  preview reel: {st}" + (f" - {reel.get('detail')}" if reel.get("detail") else "")
          + (f" ({os.path.join(_U().DIR, sid, 'preview.mp4')})" if st == "done" else ""))
    picks = rec.get("picks") or []
    print(f"  animations ({len(picks)}):")
    for p in picks:
        print(f"    {p.get('w'):<41} {p.get('label')}  <- {p.get('style_name')} {p.get('fn')} ({p.get('layout')}, {p.get('kind')}"
              f"{', its own colours' if p.get('keep') else ''}{', its own name' if p.get('keep_name') else ''})  [{p.get('key')}]")
    if rec.get("retired"):
        print(f"  retired ({len(rec['retired'])}: still drawn for videos planned before, never planned again): "
              + ", ".join(p.get("w") for p in rec["retired"]))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv.pop(0) if argv else "help"
    if cmd in FWD or (cmd == "show" and argv and KEY_RX.match(argv[0])):
        return _AI().main([cmd] + argv)
    if cmd == "show":
        if not argv:
            print("show <key | builder style id>")
            return 1
        if not _is_builder(_req(argv[0]) if ID_RX.match(argv[0]) else None):
            print(f"{argv[0]}: neither an animation key (style:function) nor an Animation Builder style on this PC")
            return 1
        _show_style(argv[0])
        probs = check(argv[0])
        print("  check: " + ("OK" if not probs else "\n    - " + "\n    - ".join(probs)))
        return 0
    if cmd == "presets":
        names = {"original": "Their own colours", "custom": "My colours", "gta6": "GTA 6 - Vice City", "neon": "Neon night",
                 "gold": "Gold documentary", "red": "Breaking red", "teal": "Cold teal"}
        for p in presets():
            cols = ", ".join(f"{k} {p.get(k)}" for k in ("accent", "accent2", "light", "dark") if p.get(k))
            nm = f"Like {p['style']}" if p.get("style") else names.get(p["id"], p["id"])
            none = "--accent #RRGGBB [--accent2 / --light / --dark #RRGGBB]" if p["id"] == "custom" else "each animation keeps its own colours"
            print(f"{p['id']:<24} {nm:<22} {cols or '(' + none + ')'}" + ("  fonts: GTA 6" if p.get("fonts") == "gta6" else ""))
        return 0
    if cmd == "styles":
        rows = styles()
        for b in rows:
            print(f"{b['id']:<28} \"{b['name']}\"  {b['n']} animation{'' if b['n'] == 1 else 's'}  reel {b['reel']}"
                  + (f"  ({b['gone']} no longer on this PC)" if b["gone"] else ""))
        if not rows:
            print("no Animation Builder style on this PC yet (the page's Animation Builder tab, or: python -m studio.animbuilder save ...)")
        return 0
    if cmd == "save":
        o, rest = _take(argv, flags=("from-draft",), values=COLOR_FLAGS, multi=("keep",))
        body = {}
        if o.get("from-draft"):
            dr = _AI().draft() or {}
            if not dr:
                print("no draft: nothing is ticked on the page (give the keys instead)")
                return 1
            body = {k: dr.get(k) for k in ("keys", "labels", "keep", "colors", "fonts", "look", "pace", "density", "name", "niche")
                    if dr.get(k) not in (None, "")}
            if dr.get("update"):
                body["update"] = dr["update"]
        if rest and KEY_RX.match(rest[0]) and not o.get("from-draft") and "name" not in o:
            print('save "<name>" <key>... - the name first (python -m studio.animbuilder list --mine shows the keys)')
            return 1
        if rest and not KEY_RX.match(rest[0]):
            body["name"] = rest.pop(0)
        if rest:
            body["keys"] = list(body.get("keys") or []) + rest
        if o.get("keep"):
            body["keep"] = list(body.get("keep") or []) + o["keep"]
            body["keys"] = list(body.get("keys") or []) + [k for k in o["keep"] if k not in (body.get("keys") or [])]
        body = _body_flags(o, body)
        return _print_save(save(body), "Saved")
    if cmd == "edit":
        o, rest = _take(argv, values=COLOR_FLAGS, multi=("add", "drop", "keep", "unkeep"))
        if not rest:
            print("edit <id> [--add <key>...] [--drop <key>...] [--name \"...\"] [colour / look / rhythm flags]")
            return 1
        sid = rest[0]
        g = get_style(sid)
        if not g:
            print(f"{sid}: not an Animation Builder style on this PC (python -m studio.animbuilder styles lists them)")
            return 1
        keys = [k for k in g["keys"] if k not in set(o.get("drop") or [])] + [k for k in o.get("add") or [] if k not in g["keys"]]
        keep = [k for k in g["keep"] if k not in set(o.get("unkeep") or [])] + list(o.get("keep") or [])
        body = {"update": sid, "keys": keys, "labels": g["labels"], "keep": keep, "name": g["name"], "niche": g["niche"],
                "colors": g["colors"], "fonts": g["fonts"], "look": g["look"], "pace": g["pace"], "density": g["density"]}
        return _print_save(save(_body_flags(o, body)), "Saved the changes to")
    if cmd == "rename":
        if len(argv) < 2:
            print('rename <id> "<name>"')
            return 1
        res = rename(argv[0], " ".join(argv[1:]))
        print(f'Renamed {res["id"]} to "{res["name"]}" (its id and template names stay).' if res.get("ok") else f"NOT RENAMED ({res['code']}): {say(res)}")
        return 0 if res.get("ok") else 1
    if cmd == "delete":
        if not argv:
            print("delete <id>")
            return 1
        res = delete(argv[0])
        print(f"Deleted {argv[0]}: moved to {res['to']} (python -m studio.animbuilder restore {argv[0]} brings it back; videos already "
              f"made keep their files)." if res.get("ok") else f"NOT DELETED ({res['code']}): {say(res)}")
        return 0 if res.get("ok") else 1
    if cmd == "restore":
        if not argv:
            print("restore <id>")
            return 1
        res = restore(argv[0])
        print(f'Restored {res["id"]} ("{res["name"]}") - it is on HOME again.' if res.get("ok") else f"NOT RESTORED ({res['code']}): {say(res)}")
        return 0 if res.get("ok") else 1
    if cmd == "check":
        if not argv:
            print("check <id>")
            return 1
        probs = check(argv[0])
        print("\n".join(probs) if probs else f"{argv[0]}: OK")
        return 1 if probs else 0
    if cmd == "refresh":
        if not argv:
            print("refresh <id> | refresh --all")
            return 1
        for ln in refresh(None if argv[0] == "--all" else argv[0]):
            print(ln)
        return 0
    if cmd == "reel":
        o, rest = _take(argv, flags=("bg",), values=("styles",))
        if o.get("styles"):
            _U().DIR = o["styles"]
        if o.get("bg"):
            sys.dont_write_bytecode = True               # never a __pycache__ written into a member's style folder by the job
            return run_reel()
        if not rest:
            print("reel <id>")
            return 1
        res = reel_queue(rest[0])
        print(f"{rest[0]}: its preview reel is queued - it is made as soon as the PC is free (show {rest[0]} says when it is ready)."
              if res.get("ok") else f"NOT QUEUED ({res['code']}): {say(res)}")
        return 0 if res.get("ok") else 1
    if cmd == "live":
        o, rest = _take(argv, values=COLOR_FLAGS, multi=("keep",))
        body = _body_flags(o, {"keys": rest + [k for k in o.get("keep") or [] if k not in rest], "keep": o.get("keep") or []})
        res = live(body)
        if not res.get("ok"):
            print(f"NO LIVE PREVIEW ({res['code']}): {say(res)}")
            return 1
        if not res.get("id"):
            print("nothing could be drawn: " + ", ".join(f"{x['key']} ({x['code']})" for x in res.get("failed") or []))
            return 1
        print(f"http://localhost:8765/api/animbuilder/live/{res['id']}/play.html")
        print(f"  {len(res['slots'])} animation{'' if len(res['slots']) == 1 else 's'}, {res['total']:.1f} s"
              + ("; not drawn: " + ", ".join(f"{x['key']} ({x['code']})" for x in res["failed"]) if res.get("failed") else ""))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main())
