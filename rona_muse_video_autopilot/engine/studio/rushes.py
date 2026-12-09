# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Precise rushes for niche subjects: work from WHOLE real films instead of random search hits.

Generic search finds the wrong car/plane/brand, presenters, subtitles, slides and clips with hidden cuts. What works
(an owner test video, 2026-10-09): download a handful of real subject films whole, catalogue every clean camera take, look
at it, and place exact moments on each narration line.

  python -m studio.rushes download <slug> <youtube_id>:<name> [...] [--audio]   whole films -> projects/<slug>/pool/<name>.mp4
                                                                       (--audio keeps the sound: talking heads for studio.facecam)
                                                                       the project lock is held while the films DOWNLOAD only: the
                                                                       catalog pre-scan after the last one runs without it;
                                                                       a cookies.txt whose login expired is said once and left out,
                                                                       a film under 720p gets a WARNING line + the end-of-run list
  python -m studio.rushes images   <slug> <urls.json>                 {"group": [url, ...]} -> pool/<group>_<n>.jpg + contact sheet;
                                                                       about how long first, then one line per URL as it is done
                                                                       (its row in img_index.json at once: a stopped run keeps its
                                                                       photos); every URL that did not make it is printed with why
                                                                       (red on the sheet) - run it again later: only those are
                                                                       fetched again
  python -m studio.rushes strips   <slug> <name> [step_s]             one frame every step s -> pool/strips/<name>_N.jpg
  python -m studio.rushes catalog  <slug> [name ...] [--detach]       clean single takes (no cut inside, no big face, not dark,
                                                                       not slowed down: re-uploads at ~6 real fps look 'barely playing')
                                                                       -> pool/cat/cat_NN.jpg sheets + segments.json (--detach: its
                                                                       own process, output in projects/<slug>/rushes.log)
  python -m studio.rushes place    <slug> <picks.json>                cut the picked moments into the shots (sources.json + media);
                                                                       a re-place keeps unchanged shots and prints the ids that changed
  python -m studio.rushes review   <slug> [id,id,...]                 3 frames per shot (start / middle / end) -> rv/rv_N.jpg

picks.json: {"<shot id>": {"film": "<pool name>", "from": 123.4, "crop": "<optional ffmpeg crop filter,>", "title": "...",
                          "url": "https://www.youtube.com/watch?v=..."}  or  {"image": "<pool image file>", "url": "..."}}
Every pick is a real moment you LOOKED at in the catalog/strip sheets. After placing: run studio.clean_cuts, then review.
A pick never leaves the camera take its "from" is in (the film's cut list / the catalog's takes): a cut, dissolve or the take's end
in view moves it to the nearest clean start INSIDE that take ("shot N: kept inside its take"); a take too short for the shot
becomes a still of the picked moment, same take ("shot N: take too short -> still at X s"). An optional "window": [a, b] (a range
you reviewed) bounds the clean start instead, exactly as before; "layout": "vfill" = a vertical source full-height on its blur.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import bisect, contextlib, csv, io, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from studio import enc as ENC  # noqa: E402  (NVENC when available)
from concurrent.futures import ThreadPoolExecutor
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CV_LOCK = threading.Lock()
VF = "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30,format=yuv420p"
# (2026-11-16, bug mwjmxkk5) a picture WIDER than 16:9 (a letterboxed trailer with its own bars cut away: Trailer 2 = 1920x860) laid
# full-width, centred where it sits in its own frame, over a blurred, darkened copy of itself that fills 1920x1080 - VFILL's look
# turned sideways; the blur made at 480x270 (boxblur 7:4 there = 28:4 at full size: the same look, 0.6 s a clip instead of 2.9 s)
HFILL = ("split[a][b];[a]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,boxblur=7:4,eq=brightness=-0.10:saturation=0.85,"
         "scale=1920:1080[bg];[b]scale=1920:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30,format=yuv420p")
_TAIL = ",fps=30,format=yuv420p"                         # (a still's filter stops before it)


_PROBE = {}


def _probed(fn):
    """cache a probe per file version (path + size + mtime): place() asked ffprobe 2-3 times per pick (~1 s each on a busy PC)"""
    def wrap(path):
        try:
            st = os.stat(path); k = (fn.__name__, os.path.abspath(path), st.st_size, st.st_mtime_ns)
        except OSError:
            return fn(path)
        if k not in _PROBE:
            _PROBE[k] = fn(path)
        return _PROBE[k]
    return wrap


@_probed
def is_vertical(path):
    """True for portrait / 9:16 sources (phone clips, Shorts, TikTok, Reels)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation",
                          "-of", "csv=p=0", path], capture_output=True, text=True, errors="replace").stdout
    nums = [int(x) for x in re.findall(r"-?\d+", out)]
    if len(nums) < 2:
        return False
    w, h = nums[0], nums[1]
    if len(nums) > 2 and abs(nums[2]) in (90, 270):
        w, h = h, w
    return h > w * 1.05


def vfill_vf():
    """vertical clip full-height in the centre on its own blurred, darkened copy (no black bars, no hard crop)"""
    from studio.motion_consumer import VFILL
    return VFILL


def hfill_vf(still=False):
    """a picture wider than 16:9 full-width over its own blurred, darkened copy (HFILL); still=True: a picture's (no fps / format)"""
    return HFILL[:-len(_TAIL)] if still else HFILL


def entry_fit(e):
    """(crop, layout, derived) - how a sources.json entry's file was framed: its own "crop" / "layout". An official GTA 6 pack shot
    placed before 2026-11-16 has neither (gta6.place stored no framing then): its framing from its video now (gta6.fit_of), derived
    = True - the caller stores it on the entry (bug mwjmxkk5: a re-cut brought the trailer's black bars back)"""
    e = e or {}
    if "crop" not in e and "layout" not in e:
        from studio import gtakit as GK
        if GK.pack_moment(e):
            from studio import gta6 as G
            crop, layout = G.fit_of(e)
            return crop, layout, True
    return str(e.get("crop") or ""), str(e.get("layout") or ""), False


def entry_vf(e, src, still=False):
    """the ffmpeg filter that cuts a sources.json entry again exactly as it was framed - gta6.place, gta6.recut and clean_cuts all
    take it from here: its crop + HFILL ("layout": "hfill" - a letterboxed trailer's whole picture on its blur), VFILL ("vfill", or no
    crop and a vertical source: the rule clean_cuts always had), else the 16:9 fill VF; still=True = a picture's filter (no fps /
    format)"""
    crop, layout, _d = entry_fit(e)
    if layout == "hfill":
        vf = crop + HFILL
    elif layout == "vfill" or (not crop and is_vertical(src)):
        vf = crop + vfill_vf()
    else:
        vf = crop + VF
    return vf[:-len(_TAIL)] if still and vf.endswith(_TAIL) else vf


def P(slug, *a):
    return os.path.join(ROOT, "projects", slug, *a)


@_probed
def _dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, errors="replace").stdout.strip()
    return float(out or 0)


# ------------------------------------------------------------------------------------------------ cache files shared by runs
# A download's catalog pre-scan goes on after its project lock is released (2026-11-08), so a catalog or a place in ANOTHER process
# may read and write the same pool/cat files at that moment. So: every cache file is written whole (a temp file next to it + one
# rename: a reader sees the old file or the new one, never half of one); cuts.json's read-modify-write runs under a short lock
# across processes (no film's cut list lost when two runs save at once); and one run at a time scans a film (_film_lock: the
# other waits for it, then reads its cache - no film decoded twice at once).
SCAN_WAIT = 30 * 60                                      # a run waiting for another run's scan of a film scans it itself after this
_HELD = threading.local()


def _tmp_of(path):
    """a temp name next to `path` with the same extension (ffmpeg picks its format from it), unique per process + thread"""
    d, b = os.path.split(path)
    stem, ext = os.path.splitext(b)
    return os.path.join(d, f".{stem}.{os.getpid()}.{threading.get_ident()}.tmp{ext}")


def _commit(tmp, path):
    """put a finished temp file in place in one rename (Windows: a reader holding the old file open blocks it for a moment -
    retried; still blocked after ~2 s: copied over it, the way the file used to be written)"""
    try:
        for _ in range(40):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                time.sleep(0.05)
        shutil.copyfile(tmp, path)
    finally:
        with contextlib.suppress(OSError):
            os.remove(tmp)


def _jput(path, obj, encoding=None, **kw):
    """json.dump(obj, open(path, "w")) - written whole (never half a file for a reader in another process)"""
    tmp = _tmp_of(path)
    try:
        with open(tmp, "w", encoding=encoding) as fh:
            json.dump(obj, fh, **kw)
    except BaseException:
        with contextlib.suppress(OSError):
            os.remove(tmp)
        raise
    _commit(tmp, path)


def _gone(path, empty_s=5.0):
    """a lock file whose run is gone: its pid is dead, or it holds no pid and is older than empty_s (a crash between create and
    write) - a file being written right now (empty, a moment old) is alive"""
    from studio.joblock import _alive
    try:
        raw = open(path, encoding="utf-8").read().strip()
        age = time.time() - os.path.getmtime(path)
    except OSError:
        return False                                     # gone already, or held open while it is written: try again
    try:
        pid = int(json.loads(raw)["pid"]) if raw.startswith("{") else int(raw)
    except (ValueError, KeyError, TypeError):
        return age > empty_s
    return not _alive(pid) or age > 6 * 3600


def _unlink(path):
    for _ in range(40):                                  # Windows: a waiter reading the lock blocks the delete for a moment
        try:
            os.remove(path)
            return
        except PermissionError:
            time.sleep(0.025)
        except OSError:
            return


@contextlib.contextmanager
def _flock(path, wait=30.0):
    """a short lock across processes (one O_EXCL file, held for milliseconds) around a read-modify-write of a shared cache file;
    a lock left by a killed run (dead pid, or older than 30 s) is taken over"""
    t0 = time.time()
    while True:
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode()); os.close(fd)
            break
        except PermissionError:                          # Windows: the lock file a run just removed is still being deleted (a
            if time.time() - t0 > wait:                  # reader / the virus scanner has it open): busy, like a held lock
                raise                                    # (2026-11-08: a child of rushes_place_selftest died on it under load)
            time.sleep(0.02)
        except FileExistsError:
            try:
                old = time.time() - os.path.getmtime(path) > 30
            except OSError:
                continue
            if old or _gone(path, 2.0) or time.time() - t0 > wait:
                with contextlib.suppress(OSError):
                    os.remove(path)
                continue
            time.sleep(0.02)
    try:
        yield
    finally:
        _unlink(path)


@contextlib.contextmanager
def _film_lock(slug, name):
    """ONE scan of a pool film at a time, across runs (pool/cat/.scan_<film>.lock): the pre-scan a download finishes after its lock
    is released and a catalog / place started meanwhile never decode the same film at once - the second waits for the first and
    then reads its cache. A lock whose run is gone is taken over; after SCAN_WAIT the waiter scans the film itself (safe: every
    cache file is written whole). Nested use in one thread is free."""
    lp = P(slug, "pool", "cat", f".scan_{name}.lock")
    held = _HELD.__dict__.setdefault("s", set())
    if lp in held:
        yield
        return
    os.makedirs(os.path.dirname(lp), exist_ok=True)
    t0, said, mine = time.time(), False, False
    while True:
        try:
            fd = excl_open(lp, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, json.dumps({"pid": os.getpid(), "t": round(time.time(), 1)}).encode()); os.close(fd)
            mine = True
            break
        except FileExistsError:                          # (also Windows' delete-pending lock file: held, waited for)
            if _gone(lp):
                with contextlib.suppress(OSError):
                    os.remove(lp)
                continue
            if time.time() - t0 > SCAN_WAIT:
                print(f"[rushes] {name}: waited {SCAN_WAIT // 60} min for another run's scan of this film - scanning it here too",
                      flush=True)
                break
            if not said:
                said = True
                print(f"[rushes] {name}: another run is scanning this film right now - waiting for it (it is never decoded twice "
                      f"at once)", flush=True)
            time.sleep(0.25)
    if mine:
        held.add(lp)
    try:
        yield
    finally:
        if mine:
            held.discard(lp)
            _unlink(lp)


# ------------------------------------------------------------------------------------------------ download whole films
def download(slug, specs, height=1080, audio=False):
    """The project lock (projects/<slug>/.fetch.lock) is held while the films DOWNLOAD: the moment the last one lands it is
    released - the footage fetch, `place` and a re-plan may start - and the catalog pre-scan of the films (cuts, black frames,
    takes, thumbnails) finishes without it. 2026-11-08: a video's 11 downloads ended after 3 min, then the pre-scan kept the lock
    4+ more minutes and the footage fetch waited (killed by hand). A catalog / place started during the pre-scan shares its cache
    files safely (see "cache files shared by runs"); `catalog` scans whatever the pre-scan has not done yet."""
    from studio import joblock, teamflag
    outer = joblock.holder(slug)                         # this process holds it already (a nested call): it stays held after this
    with joblock.hold(slug, "rushes download"), teamflag.yt_turn(slug, "rushes download"):   # (Team mode: the YouTube turn)
        pend = _download(slug, specs, height, audio, wait=False)
    _scan_wait(pend, free=not (outer and outer.get("pid") == os.getpid()))


def _scan_wait(pend, free=False):
    """the films' catalog pre-scan: say what still runs once the lock is free, wait for it, say how it went"""
    if not pend:
        return
    jobs, t_dl = pend["jobs"], pend["t"]
    left = sum(1 for j in jobs if not j.done())
    if free:
        print("[rushes] downloads done - the project lock is released (studio.fetch, rushes place or a re-plan may start now)"
              + (f"; {left} of {len(jobs)} film(s) still being pre-scanned for the catalog (cuts, black frames, takes, thumbnails) "
                 f"without the lock - `rushes catalog` takes what is done and scans the rest" if left else ""), flush=True)
    for j in jobs:                                       # the scans finish a few seconds / minutes after the last download
        try:
            j.result()
        except Exception as e:
            print("[rushes] pre-scan failed (catalog will scan it):", str(e)[:100], flush=True)
    pend["scan"].shutdown()
    if jobs:
        print(f"[rushes] {len(jobs)} films pre-scanned for the catalog (cuts, black frames, takes, thumbnails) "
              + (f"- the last {left} {(time.time() - t_dl) / 60:.1f} min after the downloads, without the project lock" if free and left
                 else "while downloading"), flush=True)


GAP_S = 6                                                # seconds between two downloads of ONE lane (YouTube rate limits)
LOGIN = re.compile(r"sign in|not a bot|--cookies|members[- ]only|join this channel|age[- ]restrict", re.I)   # YouTube wants a login
BOT = re.compile(r"not a bot", re.I)
DEAD_CK = re.compile(r"cookies are no longer valid", re.I)   # yt-dlp's warning when Google retired the login in a cookie file
#                                                          (the same as studio.netproxy.DEAD_CK - fetch, the lane test, rushes)
HD_MIN = 720                                             # a film below this gets a WARNING line and is listed at the end of the run
REFUSED = re.compile(r"\b403\b|forbidden|requested format", re.I)   # YouTube would not hand over a stream it listed
_GONE = {}                                               # this process: login file -> its _stamp() when yt-dlp said Google retired it


def _stamp(p):
    """(size, mtime) of a login file - a fresh export is another file to _GONE; None = it is not there"""
    try:
        st = os.stat(p)
        return st.st_size, st.st_mtime_ns
    except OSError:
        return None


class _YtLog:
    """film()'s yt-dlp logger: as silent as quiet + no_warnings (an error still comes back as the exception), but it KEEPS the
    warnings - a cookie file whose login Google retired shows up as nothing else (2026-11-07: a member's whole batch at 360p)"""
    def __init__(self):
        self.warnings = []

    def debug(self, m):
        pass

    info = debug

    def error(self, m):
        pass

    def warning(self, m):
        self.warnings.append(str(m))


def _rung(f):
    """a picture's quality rung (YouTube's 1080p / 720p ...): its height - for a frame wider than 16:9 the height of the 16:9
    frame its width fills (a 2.39:1 trailer's 1280x536 is its 720p, 1920x804 its 1080p: never "below 720p")"""
    w, h = f.get("width") or 0, f.get("height") or 0
    return max(h, w * 9 // 16) if w > h else h


def _best_height(info, cap):
    """the tallest picture (its _rung) a raw (unprocessed) yt-dlp answer offers, up to cap (in pixels, as the format string
    filters); 0 = it lists none (yt-dlp has already left out the streams this session may not fetch: a session without a
    working login often keeps only 360p)"""
    return max((_rung(f) for f in info.get("formats") or []
                if f.get("url") and f.get("vcodec") != "none" and (f.get("height") or 0) <= cap), default=0)


def _download(slug, specs, height=1080, audio=False, wait=True):
    """audio=True keeps the sound (talking heads for studio.facecam / interviews); b-roll films are video only.
    wait=False: return as soon as the last film landed, with the catalog pre-scan still running ({"scan", "jobs", "t"} for
    _scan_wait - download() waits for it after releasing the project lock); wait=True: wait for it here (as before).
    Download lanes (studio.netproxy, one per proxy / IP): the films are spread over the free lanes - one worker per lane, each one
    film at a time and GAP_S apart, exactly like a single run. A lane that dies hands its film to another lane (waiting for one that
    is busy with another video if needed); a lane freed by another video joins in; a lane is given back after its film when another
    video waits for one. The member's cookies.txt rides on ONE lane of this video at a time (RONA_LANES_COOKIES=all: every lane); a
    film a lane without cookies can't get (YouTube wants a login) goes to that lane once. One lane or no proxy: one loop exactly as
    before."""
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import yt_dlp
    from studio import cookiecopy, netproxy
    pool = P(slug, "pool"); os.makedirs(pool, exist_ok=True)
    reg_p = os.path.join(pool, "films.json")
    reg = json.load(open(reg_p, encoding="utf-8")) if os.path.exists(reg_p) else {}
    from studio import progress
    pc = progress.Counter(slug, "footage", len(specs), "films downloaded", 0, 45, every=1)
    scan = ThreadPoolExecutor(2) if not audio else None          # catalog scan of each film while the next one downloads
    jobs = []
    def prescan(name):
        if scan and os.path.exists(os.path.join(pool, name + ".mp4")):
            jobs.append(scan.submit(_film_takes, slug, name))
    say = netproxy.say                                          # one line per print, even from parallel lanes
    for w in netproxy.login_warnings():                         # a lane's login that is the home account: bot checks ahead
        say("[rushes] WARNING: " + w)
    split = lambda spec: spec.split(":", 1) if ":" in spec else (spec, spec)
    todo = [s for s in specs if not os.path.exists(os.path.join(pool, split(s)[1] + ".mp4"))]
    multi = len(netproxy.lanes()) > 1 and bool(todo)            # several lanes: spread the films (one film too: a dead lane hands it on)
    what = f"rushes download ({slug})"
    main_ck = os.path.join(ROOT, "cookies.txt")
    lock, t0 = threading.Lock(), time.time()

    flying, best = {}, [0.0]                                    # film name -> its share done (0-1); the bar's highest %
    ck_src, worse = {}, {}                                      # cookie copy -> the file it came from; login file -> films in a
    #                                                             row it got SD while HD came without it
    dead = {p for p, s in list(_GONE.items()) if s == _stamp(p)}   # login files found dead this run - or retired (yt-dlp said so)
    #                                                             in an earlier run of this process (studio.facecam: one film a run)
    nobare, low = {}, []                                        # lane -> why its films keep a dead login (YouTube bot-checks this
    #                                                             PC / offers even less without it); [(film, height)] of the films
    #                                                             that came down below HD_MIN

    def dead_login(src, tag, how="gone"):
        """a login Google retired (how "gone": yt-dlp said so; "worse": SD twice in a row while HD came without it) - said ONCE
        per file; this run's films then go without it (call it under the lock). yt-dlp's own verdict also holds for the later
        runs of this process until the file changes (a fresh export): studio.facecam downloads ONE film per run - each one said
        it again and paid the extra look"""
        if src in dead:
            return
        dead.add(src)
        if how == "gone":
            _GONE[src] = _stamp(src)
        home = src == main_ck
        if not home:                                            # a lane's own login: its box, the bell and preflight say it too
            netproxy.login_note_path(src, "stale", "YouTube says its saved cookies are no longer valid" if how == "gone" else
                                     "it gets only SD from YouTube while HD comes without it")
        who = "your cookies.txt" if home else f"{tag.strip(' []') or 'this download lane'}'s own YouTube login"
        say(f"[rushes] WARNING: {who} " + ("no longer works - Google retired that login" if how == "gone" else
                                          "gets only SD from YouTube while HD comes without it - its login has likely expired")
            + ". The films go on without it. Export a fresh one soon (Chrome, logged in to YouTube, 'Get cookies.txt LOCALLY' -> "
            + ("Export, into the tool's folder)" if home else "Export through that proxy, then add it to that lane again)")
            + ": without a working login YouTube may ask this PC for a bot check")

    def hook_for(name, tag):
        """yt-dlp progress hook of one film: a line every 20 s (MB, speed, time left) and the page's footage bar inside the film
        (a whole film is minutes of download: the bar used to stand still until it was done)"""
        st = {"t": time.time(), "bar": 0.0, "team": 0.0}

        def hook(d):
            if d.get("status") != "downloading":
                return
            from studio import teamflag                          # Team mode: the fence INSIDE a long film too (no IO on an unlinked
            if teamflag.HELD and time.monotonic() - st["team"] >= 5:   # PC or while the turn is fresh; fenced / lost: the
                st["team"] = time.monotonic()                    # download pauses here until the turn is this PC's again)
                teamflag.yt_check()
            got, tot = d.get("downloaded_bytes") or 0, d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            with lock:
                flying[name] = min(0.99, got / tot) if tot else flying.get(name, 0.0)
            now = time.time()
            if now - st["t"] >= 20:
                st["t"] = now
                sp, eta = d.get("speed") or 0, d.get("eta")
                say(f"[rushes] {tag}{name}: {got / 2 ** 20:.0f}" + (f" of {tot / 2 ** 20:.0f}" if tot else "") + " MB"
                    + (f", {sp / 2 ** 20:.1f} MB/s" if sp else "") + (f", ~{int(eta)} s left" if eta else ""))
            if now - st["bar"] >= 15:
                st["bar"] = now
                with lock:                               # under the lock like pc.tick(): the lanes' updates never overlap
                    part = pc.n + sum(flying.values())
                    best[0] = max(best[0], 45 * min(part, len(specs)) / max(len(specs), 1))     # never backwards
                    progress.set(slug, "footage", best[0],
                                 f"{pc.n}/{len(specs)} films downloaded - {name} {flying.get(name, 0) * 100:.0f} %", quiet=True)
        return hook

    def film(vid, name, ck, tag):
        """one whole film through this thread's lane -> None, or the error (already said in plain words).
        A cookie file whose login Google retired still "works": YouTube then offers that session 360p only, and yt-dlp says so as
        a warning only - which quiet + no_warnings hid: a member's whole batch came down at 360p, twice (2026-11-07). So: ONE look
        at what YouTube offers (process=False: the download below uses that same answer - no extra request), and when the login
        is dead or offers less than HD_MIN, ONE more look without it on the same lane; the sharper answer is downloaded, and the
        login's answer stays the floor (a sharper stream YouTube then refuses falls back to it). A dead login is left out for the
        rest of the run (said once) - except on a lane YouTube bot-checks or offers even less without it, and once for a film
        YouTube wants a login for (age-restricted, members only) or offers no picture of without it. A film below HD_MIN (its
        _rung: a 2.39:1 trailer's 1280x536 is 720p) gets a WARNING line with why and is listed at the end of the run - never
        skipped (old films often exist in SD only)."""
        from studio import teamflag; teamflag.yt_check()  # Team mode: waits while the team's YouTube turn is fenced (no IO unlinked)
        url = "https://www.youtube.com/watch?v=" + vid
        want, opened, why, keep, again = min(height, HD_MIN), [], "", None, False
        o = {"quiet": True, "no_warnings": True, "noprogress": True, "js_runtimes": {"node": {}}, "remote_components": ["ejs:github"],
             "progress_hooks": [hook_for(name, tag)],
             "extractor_args": {"youtube": {"player_client": ["mweb", "tv_simply", "web_embedded", "web_safari"]}}, "socket_timeout": 60, "retries": 10, "fragment_retries": 20, "concurrent_fragment_downloads": 4,
             "outtmpl": os.path.join(pool, name + ".%(ext)s"), "merge_output_format": "mp4",
             "postprocessors": [{"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"}],   # a webm-only film used to vanish
             "format": (f"bv*[height<={height}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={height}]+ba/b[height<={height}]" if audio else
                        f"bv*[height<={height}][height>=720][vcodec^=avc1]/bv*[height<={height}][height>=720][ext=mp4]/"
                        f"b[height<={height}][height>=720]/bv*[height<={height}]/b[height<={height}]")}     # h264 first: no AV1/HDR re-encode
        if ck:
            o["cookiefile"] = ck
        netproxy.apply(o)                                # this lane's proxy (none: straight out, as before); a lane's OWN login
        jar = o.pop("cookiefile", "")                    # cookies.txt's copy or that lane's login: given per look below
        src = (ck_src.get(jar) or netproxy.lane_cookies()) if jar else ""   # the login file it came from
        use = not (src and src in dead and tag not in nobare)                # a login found dead: straight out without it
        login = src and use
        try:
            while True:
                log = _YtLog()
                y = yt_dlp.YoutubeDL({**o, **({"cookiefile": jar} if jar and use else {}), "logger": log}); opened.append(y)
                try:
                    raw = y.extract_info(url, download=False, process=False)
                    if src and not use and not again and raw.get("_type", "video") == "video" and not _best_height(raw, height):
                        use = login = again = True       # the login was left out, and without it YouTube offers this PC no
                        why = "without the login YouTube offers this PC no picture of it, so the login's copy was kept"
                        continue                         # picture of this film (its sound only): back to the login, once
                    break
                except Exception as e:
                    if src and not use and not again and LOGIN.search(str(e)):   # the login was left out and YouTube wants one
                        if BOT.search(str(e)):           # for this film: back to it, once (a bot check: for the rest of the run
                            with lock:                   # on this lane)
                                nobare[tag] = "YouTube bot-checks this PC without the login, so the login's copy was kept"
                            say(f"[rushes] {tag}YouTube asks this PC for a bot check without the login - the films go on with it "
                                f"(they may come down at 360p)")
                        use = login = again = True
                        continue
                    if login and any(DEAD_CK.search(w) for w in log.warnings):
                        with lock:
                            dead_login(src, tag)         # (a film that needs the login, and the login is dead: said why)
                    raise
            if login and raw.get("_type", "video") == "video":
                gone, has = any(DEAD_CK.search(w) for w in log.warnings), _best_height(raw, height)
                if gone:
                    with lock:
                        dead_login(src, tag)
                elif has >= want:
                    with lock:
                        worse.pop(src, None)             # the login works: "in a row" starts again
                if (gone or has < want) and (tag in nobare or again):
                    why = nobare.get(tag) or why or "YouTube wants the login for this film, so the login's copy was kept"
                elif gone or has < want:
                    try:                                 # the same film without the login (same lane, same proxy)
                        y2 = yt_dlp.YoutubeDL({**o, "logger": _YtLog()}); opened.append(y2)
                        raw2 = y2.extract_info(url, download=False, process=False)
                        h2 = _best_height(raw2, height)
                        if h2 > has or (gone and h2 >= has):
                            keep, y, raw = (y, raw), y2, raw2    # the login's answer stays the floor if this one will not download
                            if not gone and h2 >= want:
                                with lock:
                                    worse[src] = worse.get(src, 0) + 1
                                    if worse[src] >= 2:
                                        dead_login(src, tag, "worse")
                        elif gone and h2 < has:          # without the login this PC gets even LESS: the retired login stays
                            with lock:                   # the floor on this lane (its later films: no more looks without it)
                                nobare[tag] = why = "without the login YouTube offers this PC even less, so the login's copy was kept"
                        else:
                            why = "YouTube offers no sharper copy of it to this PC, with or without the login"
                    except Exception as e:               # it wants the login after all: the login's answer is kept
                        if BOT.search(str(e)):
                            with lock:
                                nobare[tag] = "YouTube bot-checks this PC without the login, so the login's copy was kept"
                        why = (f"without the login YouTube says: {netproxy.explain(e, 70)}"
                               + (" - export a fresh login (the WARNING above says how), then download it again" if gone else ""))
            try:
                i = y.process_ie_result(raw, download=True)
            except Exception as e:
                if not keep or not REFUSED.search(str(e)) or BOT.search(str(e)) or netproxy.failed(e):
                    raise                                # (a network hiccup: FAILED as before - never an SD file in pool/)
                say(f"[rushes] {tag}{name}: the sharper copy YouTube listed without the login would not download "
                    f"({netproxy.explain(e, 90)}) - taking the login's {has}p")
                y, raw = keep
                y.params["continuedl"] = False           # a half-written .part of the sharper copy is never resumed into this one
                i = y.process_ie_result(raw, download=True)
                why = why or "the sharper copy YouTube listed without the login would not download"
            with lock:                                   # (+ YouTube's licence line: fetch's subject films credit it - 2026-11-10)
                reg[name] = {"id": vid, "title": i.get("title", ""), "channel": i.get("channel", ""), "url": url,
                             **({"license": i["license"]} if i.get("license") else {})}
            say(tag + name, int(i.get("duration") or 0), "s", i.get("height"), "p -", i.get("title", "")[:60])
            got = _rung(i)
            if got and got < want:
                with lock:
                    low.append((name, got))
                say(f"[rushes] WARNING: {tag}{name} came down at only {got}p - "
                    + (why or "YouTube offered this PC nothing sharper (an old / SD upload, or YouTube is holding HD back from this IP)"))
            prescan(name)
            return None
        except Exception as e:
            say(tag + name, "FAILED", netproxy.explain(e, 120))    # a proxy failure: the next films skip it (check)
            netproxy.hint_once(e, f"[rushes] {tag}")    # a block on a lane that shares its login: ONE hint per run (Rona, 2026-10-26)
            return e
        finally:
            for d in opened:
                with contextlib.suppress(Exception):
                    d.close()                            # (writes the cookie copy back, as the with-block did)
            with lock:
                flying.pop(name, None)
                _jput(reg_p, reg, encoding="utf-8", indent=1, ensure_ascii=False)   # whole: place / handplan read it

    def one(lane):
        """one lane (or no proxy): the loop exactly as before"""
        # yt-dlp rewrites its cookie file: never hand it the original - a copy of cookies.txt of its own for this run
        # (studio.cookiecopy: never a name another run or tool uses, never the copy an earlier run left in %TEMP% - an expired
        # login lived on in one, 2026-11-07), dropped in the finally for every lane. A lane with its OWN login: no copy here -
        # netproxy.apply hands yt-dlp this thread's copy of that login (film), never a second one nobody uses
        ck = "" if lane.get("cookies") else (cookiecopy.copy(main_ck, "rushes") or "")
        if ck:
            ck_src[ck] = main_ck
        try:
            with netproxy.using(lane):
                for spec in specs:
                    vid, name = split(spec)
                    if os.path.exists(os.path.join(pool, name + ".mp4")):
                        say(name, "already in pool"); prescan(name); continue
                    if netproxy.check():                 # the download proxy is down (said once, in plain words): skip, don't hang
                        pc.tick(); continue
                    film(vid, name, ck, "")
                    pc.tick()
                    if spec is not specs[-1]:
                        time.sleep(GAP_S)                # YouTube rate limits: keep downloads apart (not after the last one)
        finally:
            cookiecopy.drop(ck)                          # every lane's (the films' YoutubeDLs are closed: film()'s finally)

    def spread():
        """several lanes: one worker per lane over one shared queue"""
        lanes0 = netproxy.lanes()
        all_ck = netproxy._get("RONA_LANES_COOKIES").lower() == "all"
        have_ck = os.path.exists(main_ck)
        st = {"q": [[s, False] for s in todo],           # [spec, needs cookies.txt]
              "run": {}, "ck": None, "stop": set(), "used": set(), "tries": {}, "ckdone": set(), "gave": [], "lost": []}
        for spec in specs:
            if spec not in todo:
                say(split(spec)[1], "already in pool"); prescan(split(spec)[1])

        def usable(l):                                   # a lane this video may still use (not seen failing here)
            return l["id"] not in st["stop"] and not (l["proxy"] and netproxy._down(l["proxy"]))

        def worker(lane):
            lid, tag, own = lane["id"], f"[lane {lane['n']}] ", lane.get("cookies") or ""
            ckf, it = [], None                           # this lane's cookie copy (made at its first film that carries a login)

            def cookies():
                """this film's cookies: the lane's own (an AdsPower download account), else cookies.txt when this lane is the video's
                cookies lane (or RONA_LANES_COOKIES=all), else none"""
                if own:                                  # this thread's copy of the lane's own login - the one netproxy.apply
                    return netproxy.with_lane_login({}).get("cookiefile") or ""   # hands yt-dlp in film(): never a second copy
                src = main_ck if all_ck or st["ck"] == lid else ""
                if not src or not os.path.exists(src):
                    return ""
                if not ckf:                              # yt-dlp rewrites its cookie file: never hand it the original - a copy of
                    c = cookiecopy.copy(src, "rushes")   # its own (studio.cookiecopy), dropped in this worker's finally
                    if not c:
                        return ""
                    ckf.append(c); ck_src[c] = src
                return ckf[0]

            try:
                with netproxy.using(lane):
                    while True:
                        with lock:
                            it = next((x for x in st["q"] if not x[1] or own or all_ck or st["ck"] in (None, lid)), None)
                            if it is None:
                                return
                            st["q"].remove(it)
                            if have_ck and not own and not all_ck and st["ck"] is None:
                                st["ck"] = lid           # cookies.txt (one Google login) on ONE lane of this video at a time
                        vid, name = split(it[0])
                        if os.path.exists(os.path.join(pool, name + ".mp4")):
                            say(name, "already in pool"); prescan(name); it = None; continue
                        if netproxy.check():             # this lane's proxy is down (said once, in plain words): its film waits for another
                            with lock:
                                st["q"].insert(0, it); st["stop"].add(lid); it = None
                            return
                        ck = cookies()
                        e = film(vid, name, ck, tag)
                        again = bot = False
                        with lock:
                            if e is None:
                                st["used"].add(lid)
                            elif netproxy.failed(e):     # the lane's proxy failed, not the film: another lane tries it
                                st["stop"].add(lid)
                                st["tries"][name] = st["tries"].get(name, 0) + 1
                                if st["tries"][name] <= len(lanes0):
                                    st["q"].insert(0, it); again = True
                                else:
                                    st["lost"].append(name)  # failed on every lane: named in the summary
                            elif not ck and have_ck and LOGIN.search(str(e)) and name not in st["ckdone"]:
                                st["ckdone"].add(name); st["q"].insert(0, [it[0], True]); again = True   # the cookies lane tries it once
                                if BOT.search(str(e)):   # this IP gets the bot check without cookies: no more films on it here
                                    st["stop"].add(lid); bot = True
                            it = None
                            if not again:
                                pc.tick()
                            more, stop = bool(st["q"]), lid in st["stop"]
                        if bot:
                            say(f"{tag}YouTube wants a login on this proxy without cookies - its films go to the lane with your cookies.txt")
                        if stop:
                            return
                        waiting = netproxy.others_waiting() if more else 0
                        if waiting:                      # other videos wait for a lane: give them one each (never our last one)
                            with lock:
                                now = time.time()
                                st["gave"] = [g for g in st["gave"] if now - g < 15]
                                give = len(st["run"]) > 1 and len(st["gave"]) < waiting
                                if give:
                                    st["gave"].append(now)
                            if give:
                                say(f"{tag}another video is waiting for a download lane - lane {lane['n']} goes to it")
                                return
                        if more:
                            time.sleep(GAP_S)            # YouTube rate limits: keep this lane's downloads apart
            except Exception as e:                       # never a silent dead worker, never a lost film
                say(f"{tag}stopped: {netproxy.explain(e, 150)}")
                with lock:
                    st["stop"].add(lid)
                    if it is not None:
                        st["q"].insert(0, it)
            finally:
                with lock:
                    st["run"].pop(lid, None)
                    if st["ck"] == lid:
                        st["ck"] = None                  # the next lane that picks a film carries cookies.txt
                for c in ckf:
                    cookiecopy.drop(c)                   # (its films' YoutubeDLs are closed: film()'s finally)
                netproxy.release(lane)                   # free for another video right away

        def start(l):
            with lock:
                st["run"][l["id"]] = l
            threading.Thread(target=worker, args=(l,), daemon=True, name=f"lane-{l['n']}").start()

        got = netproxy.take(len(todo), what, pick=usable)
        if got:
            say(f"[lanes] {len(todo)} films over {len(got)} download lane(s): " + ", ".join(f"lane {l['n']} {l['label']}" for l in got) +
                (" - your cookies.txt goes on one of them at a time (one Google login on several IPs at once looks stolen)"
                 if have_ck and not all_ck and len(got) > 1 else ""))
        for l in got:
            start(l)
        tried = time.time()
        while got:
            time.sleep(0.3)
            with lock:
                pend, nrun = len(st["q"]), len(st["run"])
            if not pend and not nrun:
                break
            if not pend:
                continue
            if not nrun:                                 # films left, no lane of ours running: wait for a free WORKING lane
                more = netproxy.take(1, what, pick=usable)
                if not more:
                    break                                # every lane failed here: nothing left to try
                say(f"[lanes] lane {more[0]['n']} ({more[0]['label']}) takes the films left")
                start(more[0])
                continue
            if time.time() - tried > 10 and not netproxy.others_waiting():
                tried = time.time()
                for l in netproxy.take(pend, what, timeout=0, pick=usable):   # a lane freed by another video joins in
                    say(f"[lanes] lane {l['n']} came free - it joins in")
                    start(l)
        left = [split(x[0])[1] for x in st["q"]]
        for _ in left:
            pc.tick()
        left += st["lost"]
        if left:
            say(f"[lanes] not downloaded - no working download lane left: {', '.join(left)} ({netproxy.FIX})")
        say(f"[lanes] {len(todo)} films in {(time.time() - t0) / 60:.1f} min over {len(st['used'])} lane(s)")

    if multi:
        spread()
    else:
        got = netproxy.take(1, what) if todo else [None]
        try:
            if got[0]:
                one(got[0])                              # one lane (or no proxy): the loop exactly as before
            else:
                for spec in specs:                       # nothing to download
                    say(split(spec)[1], "already in pool"); prescan(split(spec)[1])
        finally:
            netproxy.release(got[0])
    if low:
        say(f"[rushes] WARNING: {len(low)} of {len(specs)} film(s) came down below {min(height, HD_MIN)}p: "
            + ", ".join(f"{n} ({h}p)" for n, h in low) + " - why is on each film's line above. To try again later: delete those "
            "files from pool/ and run the same command (films already in pool/ are kept)")
    pend = {"scan": scan, "jobs": jobs, "t": time.time()} if scan else None   # every film has landed (or failed) by now
    if not wait:
        return pend
    _scan_wait(pend)


# ------------------------------------------------------------------------------------------------ real photos
def images(slug, urls_json, min_w=700):
    """{"group": [url, ...]} -> pool/<group>_<n>.jpg (photos at least min_w px wide), the contact sheet pool/_img_sheet.jpg (look
    at it) and pool/img_index.json [[group, n, file, [w, h], url], ...] (place() reads a pick's url there). The downloads go
    through studio.photodl (2026-11-08: the bare "Mozilla/5.0" User-Agent got HTTP 429 from Wikimedia and refusals from Flickr,
    and a failed download was dropped without a word - two photo agents fetched 21 of ~70 photos by hand): the tool's own
    User-Agent on Wikimedia / Flickr, each site paced, HTTP 429 / 5xx asked again with backoff (Retry-After honoured, capped).
    It first says how many URLs on how many sites and about how long (photodl.plan); then every URL prints ONE line the moment it
    is done (landed with its size / kept / did NOT make it with why + the URL) and a photo's row goes into img_index.json as soon
    as it lands (merged under the lock) - a run that is stopped (a 2-min console timeout: a slow site takes minutes) has already
    said what failed, and its photos are kept by the next run and found by place() (2026-11-08 review: everything was printed
    and indexed only after the last download, so a stopped run said nothing and its saved photos had no rows). At the end every
    URL that did not make it is listed again with why (an HTTP code, not a picture, too small) and drawn as a red cell on the
    sheet - never dropped silently. Run the same command again later: a URL whose photo an earlier run already put in pool/ is
    kept (not fetched again), so only the missing ones are asked for; img_index.json keeps the rows of earlier runs whose files
    are still in pool/ (a second urls.json never wipes the first one's).
    -> {"images": [this run's rows], "failed": [{"group", "n", "url", "why"}, ...], "kept": n reused, "sheet": its path}"""
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass
    import textwrap
    from PIL import Image, ImageDraw
    from studio import photodl
    pool = P(slug, "pool"); os.makedirs(pool, exist_ok=True)
    U = {k: v if isinstance(v, list) else [v] for k, v in json.load(open(urls_json, encoding="utf-8")).items()}   # "g": "url" = one
    jobs = [(k, i, u) for k, v in U.items() for i, u in enumerate(v)]
    if not jobs:
        print(f"[rushes] no URLs in {urls_json}")
        return {"images": [], "failed": [], "kept": 0, "sheet": None}
    ip = os.path.join(pool, "img_index.json")

    def index():
        try:
            return [r for r in json.load(open(ip, encoding="utf-8"))
                    if isinstance(r, list) and len(r) > 4 and isinstance(r[2], str) and isinstance(r[4], str)]
        except (OSError, ValueError, TypeError):
            return []
    have = {(r[2], r[4]): r for r in index()}

    def kept(k, i, f, u):
        """this very URL's photo is in pool/ already (an earlier run's row, the file still that size): its row, else None"""
        r0 = have.get((f, u))
        if not r0:
            return None
        try:
            with Image.open(os.path.join(pool, f)) as im0:
                size = list(im0.size)
            return [k, i, f, size, u] if size == list(r0[3]) and size[0] >= min_w else None
        except Exception:                                # (no file / not a picture / an odd row: fetched again)
            return None

    def land(row):
        """a photo's row into img_index.json the moment it lands (a stopped run keeps it), merged with every other run's rows"""
        with _flock(ip + ".lock"):
            _jput(ip, [r for r in index() if r[2] != row[2]] + [row], indent=0)

    said, n_said = threading.Lock(), [0]

    def say(f, u, row, why):
        """one line per URL the moment it is done (flushed: a console that stops the run has seen it)"""
        with said:
            n_said[0] += 1
            at = f"  [{n_said[0]}/{len(jobs)}] {f}"
            if row:
                print(f"{at} {row[3][0]}x{row[3][1]}" + (" - already in pool/ from an earlier run, kept" if why == "kept" else ""),
                      flush=True)
            else:
                print(f"{at} did NOT make it: {why}\n        {u}", flush=True)

    def get(j):
        k, i, u = j
        f = f"{k}_{i}.jpg"
        try:
            out = kept(k, i, f, u), "kept"
            if not out[0]:
                out = fetch(k, i, f, u)
        except Exception as e:                           # one photo's error never stops the others - and is never silent
            out = None, f"{type(e).__name__}: {str(e)[:160]}"
        if out[0] and out[1] != "kept":
            with contextlib.suppress(Exception):         # (the index is written whole again at the end of the run, as before)
                land(out[0])
        with contextlib.suppress(Exception):             # (a console that cannot print a line never loses the photo)
            say(f, u, *out)
        return out

    def fetch(k, i, f, u):
        b, why = photodl.get(u, timeout=30)
        if b is None:
            return None, why
        try:
            im = Image.open(io.BytesIO(b.content)).convert("RGB")
        except Exception:
            return None, f"not a picture ({(b.headers.get('Content-Type') or 'no type').split(';')[0]}, {len(b.content):,} bytes)"
        if im.width < min_w:
            return None, f"too small: {im.width}x{im.height} (needs at least {min_w} px wide)"
        im.save(os.path.join(pool, f), quality=92)
        return [k, i, f, list(im.size), u], None
    todo = [u for k, i, u in jobs if (f"{k}_{i}.jpg", u) not in have or not os.path.exists(os.path.join(pool, f"{k}_{i}.jpg"))]
    est, by = photodl.plan(todo)                         # (said first: a console with a 2-min timeout runs a long one in the background)
    sites = ", ".join(f"{s or '?'} {n}" for s, n in sorted(by.items(), key=lambda x: -x[1])[:4]) + (" ..." if len(by) > 4 else "")
    about = f"{est:.0f} s" if est < 90 else f"{est / 60:.0f} min"
    print(f"[rushes] {len(jobs)} photo URL(s)" + (f", {len(jobs) - len(todo)} of them already in pool/" if len(todo) < len(jobs) else "")
          + (f" - {len(todo)} to fetch from {len(by)} site(s) ({sites}): about {about} while no site asks to slow down (each site "
             f"{photodl.AT_ONCE} at a time, {photodl.GAP_S:g} s apart; a slow-down makes it longer)" if todo else "")
          + ". One line per URL as it is done; a stopped run keeps what landed - run the same command again for the rest.", flush=True)
    with ThreadPoolExecutor(8) as ex:
        got = list(ex.map(get, jobs))
    res = [r for r, _ in got if r]
    failed = [{"group": k, "n": i, "url": u, "why": why} for (k, i, u), (r, why) in zip(jobs, got) if not r]
    reused = sum(1 for r, why in got if r and why == "kept")
    with _flock(ip + ".lock"):                           # (two photo agents' runs at once: neither loses the other's rows)
        mine = {r[2] for r in res}
        _jput(ip, [r for r in index() if r[2] not in mine and os.path.exists(os.path.join(pool, str(r[2])))] + res, indent=0)
    rows = list(U); cw, ch = 300, 170; cols = max(len(v) for v in U.values())
    sheet = Image.new("RGB", (cols * cw + 110, len(rows) * ch)); d = ImageDraw.Draw(sheet)
    for y, k in enumerate(rows):
        d.text((2, y * ch + 70), k[:16], fill=(255, 220, 0))
        for r in [r for r in res if r[0] == k]:
            im = Image.open(os.path.join(pool, r[2])); im.thumbnail((cw - 6, ch - 16)); x = 110 + r[1] * cw
            sheet.paste(im, (x, y * ch + 14)); d.text((x, y * ch + 1), f"{r[2]} {r[3][0]}x{r[3][1]}", fill=(0, 255, 255))
        for fl in [fl for fl in failed if fl["group"] == k]:     # a red cell: what did not make it, and why
            x = 110 + fl["n"] * cw
            d.rectangle([x, y * ch + 14, x + cw - 10, y * ch + ch - 4], outline=(255, 64, 64), width=3)
            d.text((x, y * ch + 1), f"{k}_{fl['n']} FAILED", fill=(255, 64, 64))
            for m, line in enumerate(textwrap.wrap(fl["why"], 44)[:9]):
                d.text((x + 8, y * ch + 22 + m * 14), line, fill=(255, 160, 160))
    sp = os.path.join(pool, "_img_sheet.jpg")
    sheet.save(sp, quality=80)
    print(len(res), "of", len(jobs), "images ->", sp, "(look at it: reject wrong subject, watermarks, renders)"
          + (f" - {reused} already in pool/ from an earlier run, not fetched again" if reused else ""))
    if failed:
        print(f"[rushes] {len(failed)} of {len(jobs)} URL(s) did NOT make it (red on the sheet) - run the same command again in a few "
              f"minutes (only these are fetched again), or pick other photos:")
        for fl in failed:
            f = f"{fl['group']}_{fl['n']}.jpg"
            print(f"  {f}: {fl['why']}" + (f" (a pool/{f} from before is still there - not from this run)"
                                           if os.path.exists(os.path.join(pool, f)) else ""))
            print(f"      {fl['url']}")
    return {"images": res, "failed": failed, "kept": reused, "sheet": sp}


# ------------------------------------------------------------------------------------------------ frame strips
def strips(slug, name, step=4.0):
    from PIL import Image, ImageDraw
    src = P(slug, "pool", name + ".mp4"); out = P(slug, "pool", "strips"); os.makedirs(out, exist_ok=True)
    td = tempfile.mkdtemp()
    subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"fps=1/{step},scale=240:-2", os.path.join(td, "f%05d.jpg")], check=True)
    fs = sorted(os.listdir(td)); cols, per = 10, 12
    w, h = Image.open(os.path.join(td, fs[0])).size; rows = (len(fs) + cols - 1) // cols
    for p in range(0, rows, per):
        n = min(per, rows - p); sh = Image.new("RGB", (cols * w, n * (h + 14))); d = ImageDraw.Draw(sh)
        for i, f in enumerate(fs[p * cols:(p + n) * cols]):
            x, y = (i % cols) * w, (i // cols) * (h + 14)
            sh.paste(Image.open(os.path.join(td, f)), (x, y + 14)); d.text((x + 2, y), f"{(p * cols + i) * step:.0f}", fill=(255, 255, 0))
        sh.save(os.path.join(out, f"{name}_{p // per}.jpg"), quality=75)
    shutil.rmtree(td, ignore_errors=True)
    print(name, len(fs), "frames ->", out)


# ------------------------------------------------------------------------------------------------ clean-take catalog
def _cut_cache(slug):
    """pool/cat/cuts.json {film: {cuts, dur}} - a film's entry is dropped when the film file is newer than its scan. A bad_ scan
    (before 2026-10-20) has the same take cuts: no silent whole-film re-decode; place() adds the dissolve scan for the films it uses"""
    out = P(slug, "pool", "cat"); cp = os.path.join(out, "cuts.json")
    try:
        C = json.load(open(cp))
    except (OSError, ValueError):
        return {}
    for name in list(C):
        src = P(slug, "pool", name + ".mp4")
        if not (os.path.exists(src) and any(os.path.exists(bp) and os.path.getmtime(bp) >= os.path.getmtime(src)
                                            for bp in (os.path.join(out, f"bad2_{name}.json"), os.path.join(out, f"bad_{name}.json")))):
            C.pop(name)
    return C


def _scan_film(slug, name):
    """ONE decode per film for both jobs: the take cuts (scene > 0.22) for the catalog sheets AND the bad times (cuts, dissolves,
    black frames) that place() needs. Called by catalog, and by download right after each film lands (CPU work overlapping
    the next download, so `catalog` afterwards only draws the sheets)."""
    from studio import clean_cuts as CC
    out = P(slug, "pool", "cat"); os.makedirs(out, exist_ok=True)
    src = P(slug, "pool", name + ".mp4")
    sc = CC.scores(src)
    ts = [t for t, sv, _ in sc if sv > 0.22]
    drift = CC.drift_times(src)                        # slow cross-dissolves never spike the scene score
    # bad2_: the dissolves are bad times too (bad_ held only hard cuts / black frames, so place() let a slow dissolve
    # through: a member-visible stray frame at the start of a shot, found in the 2026-10-20 pipeline test)
    _jput(os.path.join(out, f"bad2_{name}.json"), sorted(CC.bad_times(sc) + drift))
    for t in drift:
        if all(abs(t - x) > 0.6 for x in ts):
            ts.append(t)
    return name, sorted(ts), _dur(src)


_CUTS_LOCK = threading.Lock()


def _save_scan(slug, res):
    """one film's cut list into pool/cat/cuts.json - read, change, write under a lock across processes (a pre-scan and a catalog
    saving at once used to lose one film's entry) and written whole"""
    name, ts, d = res
    cp = P(slug, "pool", "cat", "cuts.json")
    os.makedirs(os.path.dirname(cp), exist_ok=True)
    with _CUTS_LOCK, _flock(cp + ".lock"):
        try:
            C = json.load(open(cp))
        except (OSError, ValueError):
            C = {}
        C[name] = {"cuts": ts, "dur": d}
        _jput(cp, C)


_CASC = {}


def _slowed(src, a, e):
    """share of repeated frames: re-uploads that were slowed down (or low-fps) look like they are 'barely playing'"""
    o = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{a:.2f}", "-t", f"{min(e - a, 3.0):.2f}", "-i", src, "-an", "-vf",
                        "scale=160:-2,format=gray,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    v = [float(x) for x in re.findall(r"YAVG=([\d.]+)", o)]
    # a slowed re-upload repeats frames (difference ~0) between real jumps; smooth slow camera moves change every frame
    if not v or max(v) < 1.0:
        return 0.0
    return round(sum(1 for x in v if x < 0.06) / len(v), 2)


def _takes_cached(tp, src, min_len):
    """takes_<film>.json's takes while it is valid (same min_len, newer than the film, every thumbnail on disk), else None"""
    try:
        c = json.load(open(tp))
        if (c.get("min_len") == min_len and os.path.getmtime(tp) >= os.path.getmtime(src)
                and all(os.path.exists(f) for t in c["takes"] for f in t["th"])):
            return c["takes"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None


def _film_takes(slug, name, min_len=3.2):
    """Every clean take of ONE film with its 2 thumbnails, face size, luma and slowed share, cached in pool/cat/takes_<film>.json
    (valid while the film is unchanged). download() runs this right after each film lands, so `catalog` only draws the sheets.
    One run at a time works on a film (_film_lock): a catalog started while the pre-scan still runs waits for the film being
    scanned and takes its result. Thumbnails are named after their take (t_<film>_<a>_<e>_<n>.jpg: another take list - a catalog
    --min= - never writes over the frames of a sheet being drawn) and written whole, like takes_<film>.json."""
    import cv2
    out = P(slug, "pool", "cat"); os.makedirs(out, exist_ok=True)
    src = P(slug, "pool", name + ".mp4"); tp = os.path.join(out, f"takes_{name}.json")
    got = _takes_cached(tp, src, min_len)
    if got is not None:
        return got
    with _film_lock(slug, name):
        got = _takes_cached(tp, src, min_len)          # another run scanned it while this one waited
        if got is not None:
            return got
        C = _cut_cache(slug)
        if name not in C:
            res = _scan_film(slug, name); _save_scan(slug, res); C[name] = {"cuts": res[1], "dur": res[2]}
        b = [0.0] + C[name]["cuts"] + [C[name]["dur"]]
        segs = [{"film": name, "a": round(x + 0.25, 2), "e": round(y - 0.25, 2)} for x, y in zip(b, b[1:]) if y - x - 0.5 >= min_len]
        from studio import cvsafe
        with CV_LOCK:
            # (bug, 2026-11-12: a tool folder under OneDrive\<Arabic name>: OpenCV loaded this face model EMPTY from a path with
            # non-English letters and detectMultiScale crashed with '!empty()'.) cvsafe: a plain-letter copy, else None = no face size
            if "c" not in _CASC:
                _CASC["c"] = cvsafe.cascade(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        casc = _CASC["c"]

        def work(s):
            face = luma = 0
            s["dup"] = _slowed(src, s["a"], s["e"])
            ths = [os.path.join(out, f"t_{name}_{s['a']:.2f}_{s['e']:.2f}_{j}.jpg") for j in range(2)]
            tmps = [_tmp_of(p) for p in ths]
            ts = [s["a"] + (s["e"] - s["a"]) * frac for frac in (0.3, 0.75)]
            # both thumbnails from ONE ffmpeg process (two accurate seeks): half the process start-ups of the old loop
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ts[0]:.2f}", "-i", src, "-ss", f"{ts[1]:.2f}", "-i", src,
                            "-map", "0:v:0", "-frames:v", "1", "-vf", "scale=240:-2", tmps[0],
                            "-map", "1:v:0", "-frames:v", "1", "-vf", "scale=240:-2", tmps[1]])
            for tmp, pth in zip(tmps, ths):
                if os.path.exists(tmp):
                    _commit(tmp, pth)
            for pth in ths:
                if os.path.exists(pth):
                    with CV_LOCK:                    # OpenCV's cascade is not thread-safe: parallel calls crash Python (0xc0000374)
                        # cvsafe.imread = cv2.imread, also in a project folder with non-English letters (cv2.imread gave None there
                        # and cvtColor crashed - bug 2026-11-12)
                        g = cv2.cvtColor(cvsafe.imread(pth), cv2.COLOR_BGR2GRAY); luma += g.mean() / 2
                        if casc is not None:
                            face = max(face, max([w for (_, _, w, _) in casc.detectMultiScale(g, 1.1, 5, minSize=(28, 28))], default=0))
            s.update(face=int(face), luma=round(luma, 1), th=ths)
            return s
        with ThreadPoolExecutor(max(4, (os.cpu_count() or 8) // 2)) as ex:
            segs = list(ex.map(work, segs))
        if casc is not None:                            # no face model (cvsafe warned): face=0 takes are never cached as measured -
            _jput(tp, {"min_len": min_len, "takes": segs})   # a run with a working model scans them again (bug 2026-11-12)
    return segs


def catalog(slug, names=None, min_len=3.2):
    """Split every pool film at its own cuts, keep takes >= min_len s without a big face (presenter / interview) and not dark,
    and draw sheets labelled  <index>  <film> <start>-<end>  so exact moments can be picked. Films that download() already
    pre-scanned are not decoded again (takes_<film>.json)."""
    from PIL import Image, ImageDraw
    pool = P(slug, "pool"); out = os.path.join(pool, "cat"); os.makedirs(out, exist_ok=True)
    names = names or sorted(f[:-4] for f in os.listdir(pool) if f.endswith(".mp4"))
    for f in os.listdir(out):                           # temp files of a run killed mid-write (written whole: _jput / _commit)
        if f.startswith(".") and ".tmp" in f:
            with contextlib.suppress(OSError):
                if time.time() - os.path.getmtime(os.path.join(out, f)) > 3600:
                    os.remove(os.path.join(out, f))
    from studio import progress
    pc = progress.Counter(slug, "footage", len(names), "films scanned", 45, 80, every=1)
    by = {}
    with ThreadPoolExecutor(min(len(names), 3) or 1) as ex:          # each film already uses several threads for its takes
        for name, takes in zip(names, ex.map(lambda n: _film_takes(slug, n, min_len), names)):
            by[name] = takes; print(name, len(takes), "takes", flush=True); pc.tick()
    segs = []
    for name in names:
        for s in by[name]:
            segs.append(dict(s, i=len(segs)))
    _jput(os.path.join(out, "segments.json"), segs, indent=0)
    from studio import commentary as CM                 # a movie / comic / game explainer: the actors' and characters' close-ups
    big = 10 ** 6 if CM.for_slug(slug)[0] else 40       # in its trailers ARE the footage (a presenter face only elsewhere)
    keep = [s for s in segs if s["face"] < big and s["luma"] > 25 and s.get("dup", 0) < 0.3]   # dup: slowed / low-fps footage
    TW, TH, cols, per = 240, 135, 4, 48
    for p in range(0, len(keep), per):
        chunk = keep[p:p + per]; rows = (len(chunk) + cols - 1) // cols
        sh = Image.new("RGB", (cols * (2 * TW + 6), rows * (TH + 15)), (18, 18, 18)); d = ImageDraw.Draw(sh)
        for k, s in enumerate(chunk):
            x, y = (k % cols) * (2 * TW + 6), (k // cols) * (TH + 15)
            d.text((x + 2, y + 1), f"{s['i']}  {s['film'][:14]} {s['a']:.1f}-{s['e']:.1f} ({s['e'] - s['a']:.1f}s)", fill=(200, 255, 61))
            for j, f in enumerate(s.get("th", [])):
                if os.path.exists(f):
                    sh.paste(Image.open(f).resize((TW, TH)), (x + j * TW, y + 15))
        sh.save(os.path.join(out, f"cat_{p // per:02d}.jpg"), quality=78)
    slow = sorted({s["film"] for s in segs if s.get("dup", 0) >= 0.3})
    if slow:
        print("WARNING slowed / low-frame-rate footage (plays choppy, dropped from the sheets):", ", ".join(slow))
    print(f"{len(segs)} takes, {len(keep)} usable ({'faces kept: commentary video' if big > 40 else 'no big face'}, not dark, "
          f"real frame rate) -> {out}\\cat_NN.jpg")
    progress.set(slug, "footage", 85, f"{len(keep)} clean takes on {(len(keep) + per - 1) // per} sheets - picking moments")


# ------------------------------------------------------------------------------------------------ place picks
_BAD = {}


def _bad_fresh(slug, name):
    bp, src = P(slug, "pool", "cat", f"bad2_{name}.json"), P(slug, "pool", name + ".mp4")
    return os.path.exists(bp) and os.path.getmtime(bp) >= os.path.getmtime(src)


def _bad_read(slug, name):
    """pool/cat/bad2_<film>.json while it is newer than the film (and whole), else None"""
    if not _bad_fresh(slug, name):
        return None
    try:
        return json.load(open(P(slug, "pool", "cat", f"bad2_{name}.json")))
    except (OSError, ValueError):
        return None


def _bad(slug, name):
    """bad times of a pool film (cuts, dissolves, black frames): pool/cat/bad2_<film>.json, scanned once when missing (one run at
    a time: a pre-scan still running for that film is waited for, not done twice)"""
    if (slug, name) not in _BAD:
        got = _bad_read(slug, name)
        if got is None:
            with _film_lock(slug, name):
                got = _bad_read(slug, name)
                if got is None:
                    from studio import clean_cuts as CC
                    src, bp = P(slug, "pool", name + ".mp4"), P(slug, "pool", "cat", f"bad2_{name}.json")
                    got = sorted(CC.bad_times(CC.scores(src)) + CC.drift_times(src))
                    os.makedirs(os.path.dirname(bp), exist_ok=True); _jput(bp, got)
        _BAD[slug, name] = got
    return _BAD[slug, name]


def _dirty(bad, st, play, slack=0.0):
    """a cut / dissolve / black frame inside what is SEEN of a clip cut at st (the renderer starts every clip 0.3 s in). slack: a
    re-check of a start place stored rounded to 0.01 s (a start found right at the 0.05 s margin must not turn dirty on re-place)"""
    vis0 = st + 0.3
    return any(vis0 - 0.05 + slack <= b <= vis0 + play + 0.05 - slack for b in bad)


def _clean_start(slug, name, st, play, lo=None, hi=None, bad=None):
    """Never let a source cut, dissolve or black flash show inside a shot. Scans the film once (pool/cat/bad2_<name>.json) and moves the
    pick to the nearest clean start, staying inside [lo, hi] (the pick's reviewed window; default +-8 s). Returns (start, None) or
    (None, still_time) when the film has no clean take that long: then the shot becomes a still of the SAME film - never off-topic footage."""
    from studio import clean_cuts as CC
    src = P(slug, "pool", name + ".mp4")
    bad = _bad(slug, name) if bad is None else bad; flen = _dur(src)
    lo = max(0.0, st - 8 if lo is None else lo); hi = min(flen - 0.2, st + play + 8 if hi is None else hi)
    vis0 = st + 0.3                                           # the renderer starts every clip 0.3 s in
    if not _dirty(bad, st, play):
        return st, None
    c = CC.clean_window(bad, vis0, play, lo + 0.3, hi)
    if c is not None:
        return round(c - 0.3, 2), None
    gaps = [(b2 - b1, (b1 + b2) / 2) for b1, b2 in zip([lo] + bad, bad + [hi]) if lo <= (b1 + b2) / 2 <= hi]
    return None, round(min(max(gaps)[1] if gaps else st + 1, flen - 0.5), 2)


# A pick without a "window" never leaves the camera take its moment is in. 2026-11-08 (a Learjet crash video): _clean_start's
# +-8 s search slid picks off a cut into the NEXT take of the film - a fire-scene pick became a governor's press conference with
# a station logo, a fire-crew pick the dashcam of the crash moment, cockpit picks landed on takes with the creator's burnt-in
# labels / subtitles - and its still path took the middle of the widest clean gap, in another take too; the log only said "moved
# off a cut / dissolve". Now the take comes from the film's cut list (or the catalog's takes) and the clean start stays inside it.
EDGE = 0.25                     # the catalog's takes start 0.25 s after their cut and end 0.25 s before the next one (sheet labels)


def _edges(slug, name):
    """[0, cut, cut, ..., length] of a pool film from its cut list (pool/cat/cuts.json - every take, the short ones the sheets
    leave out too), or None: no valid cut list, or one of another download of the film (its length differs)"""
    c = _cut_cache(slug).get(name)
    if not c:
        return None
    flen, d = _dur(P(slug, "pool", name + ".mp4")), float(c.get("dur") or 0)
    if d <= 0 or (flen and abs(d - flen) > 0.5):
        return None
    return [0.0] + sorted({float(t) for t in c.get("cuts") or [] if 0 < float(t) < d}) + [d]


def _catalog_takes(slug, name):
    """the film's takes as the catalog sheets label them, [(a, e), ...]: takes_<film>.json, else segments.json (only a file newer
    than the film)"""
    src = P(slug, "pool", name + ".mp4")
    for f in (P(slug, "pool", "cat", f"takes_{name}.json"), P(slug, "pool", "cat", "segments.json")):
        try:
            if os.path.getmtime(f) < os.path.getmtime(src):
                continue
            d = json.load(open(f))
            rows = d.get("takes") if isinstance(d, dict) else d
            got = sorted((float(s["a"]), float(s["e"])) for s in rows if s.get("film") == name)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
        if got:
            return got
    return []


def _take(slug, name, t, scan=True):
    """the camera take of a pool film that holds second t: (x, y, where) - x / y = the cuts around it (the film's start / end at
    its edges). From the film's cut list ("cut list"), else the catalog's takes ("catalog": a sheet label a - e widened by the
    0.25 s the catalog keeps off each cut), else - scan=True - one scan of the film ("scan": the catalog's own scan, saved for the
    next runs). None: the film is not in the pool, or scan=False and nothing tells."""
    if not os.path.exists(P(slug, "pool", name + ".mp4")):
        return None
    b, where = _edges(slug, name), "cut list"
    if b is None:
        for a, e in _catalog_takes(slug, name):
            if a - EDGE - 0.01 <= t <= e + EDGE + 0.01:
                return round(max(0.0, a - EDGE), 2), round(e + EDGE, 2), "catalog"
        if not scan:
            return None
        with _film_lock(slug, name):
            b = _edges(slug, name)                         # (another run may have scanned it while this one waited)
            if b is None:
                print(f"[rushes] {name}: no cut list yet - scanning it once (the catalog's scan) so its shots stay inside their "
                      f"takes", flush=True)
                res = _scan_film(slug, name); _save_scan(slug, res)
                b, where = [0.0] + sorted({x for x in res[1] if 0 < x < res[2]}) + [res[2]], "scan"
    i = max(0, min(bisect.bisect_right(b, t) - 1, len(b) - 2))
    return round(b[i], 2), round(b[i + 1], 2), where


def _take_bad(bad, take):
    """the bad times that matter inside a take, its own two cuts included (the clip's seen part never touches them)"""
    x, y = take[0], take[1]
    return sorted({b for b in bad if x - 0.2 <= b <= y + 0.2} | {x, y})


def _take_bounds(take, at, play, flen):
    """where the SEEN part of a clip of the pick at `at` may lie: inside its camera take and, as _clean_start, at most 8 s from
    the pick (a press conference with no cut in 15 min is one take - its other speakers are still not the picked moment)"""
    hi = min(take[1], at + play + 8)
    return max(take[0], at - 8 + 0.3), (min(hi, flen - 0.2) if flen else hi)


def _take_start(slug, name, st, play, take, bad=None, at=None):
    """_clean_start for a pick without a window: the nearest clean start (searched from st) whose SEEN part [start + 0.3,
    start + 0.3 + play] lies inside its camera take `take` (no cut / dissolve / black frame in view, the take's cuts included)
    and within 8 s of the pick's moment `at` (default st) -> (start, None); a take too short for the shot (or with no clean
    stretch that long) -> (None, still_time): a still of the pick's moment, inside the same take - never another take."""
    from studio import clean_cuts as CC
    at = st if at is None else at
    lo, hi = _take_bounds(take, at, play, _dur(P(slug, "pool", name + ".mp4")))
    edges = _take_bad(_bad(slug, name) if bad is None else bad, take)
    if not _dirty(edges, st, play) and lo <= st + 0.3 and st + 0.3 + play <= hi:
        return st, None
    c = CC.clean_window(edges, st + 0.3, play, lo, hi)    # the seen part: inside [lo, hi], nothing bad in it
    if c is not None:
        return round(c - 0.3, 2), None
    return None, _still_in(edges, at, take[0], take[1])


def _still_in(bad, at, x, y, r=EDGE):
    """the second a still is made of: the pick's moment, inside its take [x, y] and >= r s off any cut / dissolve / black frame
    (the nearest such second to it), else the second of the take farthest from one"""
    lo, hi = x + 0.05, y - 0.05
    if hi <= lo:
        return round((x + y) / 2, 2)
    m = round(min(max(at, lo), hi), 2)
    near = [b for b in bad if lo - r <= b <= hi + r] + [x, y]
    best = None
    grid = {m} | {round(lo + 0.05 * k, 2) for k in range(int((hi - lo) / 0.05) + 1)}
    for t in sorted(grid, key=lambda v: (abs(v - m), v)):
        room = min(abs(t - b) for b in near)
        if room >= r - 1e-6:
            return t
        if best is None or room > best[0] + 1e-9:
            best = (room, t)
    return best[1]


def _left_take(old, pk, take, play):
    """the shot's clip from an earlier place (this same pick) lies outside the pick's take: that place slid it into another take"""
    was, fr = old.get("pick") or {}, old.get("from")
    if not (take and fr is not None and old.get("pool_src") == pk.get("film") and was.get("film") == pk.get("film")
            and abs(float(was.get("from", -1)) - float(pk["from"])) < 0.01):
        return False
    fr = float(fr)
    if old.get("kind") == "image":
        return not take[0] - 0.01 <= fr <= take[1] + 0.01
    return old.get("kind") == "video" and not (take[0] - 0.06 <= fr + 0.3 and fr + 0.3 + play <= take[1] + 0.06)


def _pick_of(pk):
    """what a shot's clip was cut from, kept in its sources.json entry ("pick"): a re-place compares the new pick with it"""
    return {k: (float(pk[k]) if k == "from" else pk[k]) for k in ("film", "from", "window", "crop", "layout", "image") if pk.get(k) not in (None, "")}


def _reuse(slug, pk, old, play, dur, take=None):
    """"keep" when the shot's current file already IS this pick (a re-place keeps it), "extend" when it is this pick but now too
    short and its start is still clean for the longer shot (re-cut at the SAME moment), "near" when a cut / dissolve now shows
    at that start (re-cut at the clean start nearest to it), else None (a fresh cut from the pick).
    A re-place used to redo the clean-cut search from the pick's `from` and re-cut the shot whenever the answer moved: a shot
    length change, a new / wider window or the 2026-10-20 dissolve scan moved shots that had PASSED review (members: "windows
    ... broke shots that had already passed"). Reused only when as clean as a fresh cut: same film / from / crop / layout,
    inside the pick's window and nothing bad (cut, dissolve, black frame of the current scan) in what is seen.
    take = the camera take of a pick WITHOUT a window (_take): its clip / still must lie inside that take - a clip an earlier
    place slid into another take is cut again; one inside it is kept exactly as before."""
    if "image" in pk:                                      # a pool photo: kept when the shot already holds that exact file
        import filecmp
        f, src = P(slug, old.get("file") or "-"), P(slug, "pool", pk["image"])
        ok = old.get("platform") == "web-image" and os.path.exists(f) and os.path.exists(src) and filecmp.cmp(f, src, shallow=False)
        return "keep" if ok else None
    name, st, was = pk.get("film"), float(pk.get("from", -1)), old.get("pick")
    if not (name and old.get("pool_src") == name and old.get("crop", "") == pk.get("crop", "") and os.path.exists(P(slug, old.get("file") or "-"))):
        return None
    if was and not (was.get("film") == name and abs(float(was.get("from", -1)) - st) < 0.01 and was.get("layout", "") == pk.get("layout", "")):
        return None                                        # the pick changed: cut it again
    win = pk.get("window") or [None, None]
    if old.get("kind") == "image":                         # a still of this film: kept while the film still has no clean take here
        if take:                                           # ... and while the still is of the pick's own take
            st2, still = _take_start(slug, name, st, play, take, at=st)
            fr0 = float(old.get("from", -1))
            ok = still is not None and (abs(fr0 - still) < 0.01 or bool(was and take[0] - 0.01 <= fr0 <= take[1] + 0.01))
        else:
            st2, still = _clean_start(slug, name, st, play, *win)
            ok = still is not None and (abs(old.get("from", -1) - still) < 0.01 or bool(was and was.get("window") == pk.get("window")))
        return "keep" if ok else None
    if old.get("kind") != "video":
        return None
    fr = float(old.get("from", -1)); flen = _dur(P(slug, "pool", name + ".mp4"))
    if take:                                               # +-8 s as below, and its seen part STARTS inside the pick's take (one
        lo = max(take[0], st - 8 + 0.3) - 0.3              # that now runs into the take's end is "near": the take's cut is bad)
        hi = min(flen - 0.2, st + play + 8)
    else:
        lo = max(0.0, st - 8 if win[0] is None else win[0]); hi = min(flen - 0.2, st + play + 8 if win[1] is None else win[1])
    if abs(fr - st) >= 0.01:                               # a moved clip: still inside the pick's (new) window, and this pick's?
        if fr < lo - 0.01 or fr + 0.3 + play > hi + 0.01 or (take and fr + 0.3 > take[1] - 0.05):
            return None
        if not was:
            # cut before picks were stored (old projects): the same pick if the clean-cut search of then (the bad_ scan of
            # before 2026-10-20, or today's), with or without the window, lands on this clip's start again
            bp = P(slug, "pool", "cat", f"bad_{name}.json")
            lists = [_bad(slug, name)] + ([sorted(json.load(open(bp)))] if os.path.exists(bp) else [])
            old_play = old.get("to", fr) - fr - (dur - play)
            if not any(s2 is not None and abs(s2 - fr) < 0.01
                       for b in lists for w in ([tuple(win)] + ([(None, None)] if pk.get("window") else []))
                       for s2 in [_clean_start(slug, name, st, old_play, *w, bad=b)[0]]):
                return None
    dirty = _dirty(_take_bad(_bad(slug, name), take), fr, play, 0.011) if take else _dirty(_bad(slug, name), fr, play)
    if dirty:
        return "near"                                      # a cut / dissolve shows at the new length: nearest clean start to THIS clip
    return "keep" if old.get("to", -1) - fr >= dur - 0.01 else "extend"


def _prescan(slug, picks):
    """films catalogued before the 2026-10-20 update have no dissolve scan (bad2_): scan the ones these picks use all at once,
    up front and SAID (it ran silently, one film after another, inside place: members thought it was stuck). The same for a film
    never catalogued that a pick without a window uses: its cut list (one decode gives both) - place keeps such a pick inside
    its camera take."""
    have = lambda n: n and os.path.exists(P(slug, "pool", n + ".mp4"))
    cuts = sorted({pk["film"] for pk in picks.values() if have(pk.get("film")) and "image" not in pk and not pk.get("window")
                   and _take(slug, pk["film"], float(pk.get("from", 0)) + 0.3, scan=False) is None})
    diss = sorted({pk["film"] for pk in picks.values() if have(pk.get("film")) and pk["film"] not in cuts
                   and not _bad_fresh(slug, pk["film"])})
    todo = cuts + diss
    if not todo:
        return
    from studio import clean_cuts as CC, progress
    mins = sum(_dur(P(slug, "pool", n + ".mp4")) for n in todo) / 60
    msg = f"one-time {'cut / ' if cuts else ''}dissolve scan of {len(todo)} film(s) ({mins:.0f} min of footage)"
    why = ([f"{', '.join(cuts)} not catalogued yet (their cut list keeps each shot inside its camera take)"] if cuts else []) + \
          ([f"{', '.join(diss)} catalogued before the 2026-10-20 update"] if diss else [])
    print(f"[rushes] {msg}: {'; '.join(why)}. A few minutes per film; NOT stuck, do not restart (it happens once per film)", flush=True)
    progress.set(slug, "footage", 90, msg)
    t0 = time.time()
    CC.prefetch([(P(slug, "pool", n + ".mp4"), 0.0, None) for n in todo])     # parallel where CPU / RAM allow, cached
    for n in cuts:
        with _film_lock(slug, n):
            if _edges(slug, n) is None:
                _save_scan(slug, _scan_film(slug, n))     # the cut list + bad2_ from the one decode
    for n in diss:
        _bad(slug, n)
    print(f"[rushes] {'cut / ' if cuts else ''}dissolve scan done in {(time.time() - t0) / 60:.1f} min", flush=True)


def place(slug, picks_json, tail=1.5):
    """Cut each picked moment into its shot: clip length = shot length + tail (transitions / 0.3 s media start).
    Re-placing a whole picks.json keeps every shot whose file already is its pick (_reuse) and prints the ids that changed.
    A pick without a "window" never leaves the camera take its moment is in (_take / _take_start): moved inside it off a cut /
    dissolve / the take's end ("kept inside its take"), or a still of the picked moment when the take is too short ("take too
    short -> still at X s"); a "window" pick keeps the window rules of before (_clean_start). Before a shot's media/shot_<id>.* is
    deleted, every OTHER shot that plays one of those files gets its own copy (studio.srcjson.give_own); a shot studio.review cards
    made a device / a text card keeps it (its pick is left out); a cut that fails stops place only after all its cuts ended."""
    from studio import joblock; joblock.guard_plan(slug)
    plan = json.load(open(P(slug, "plan.json"), encoding="utf-8"))
    total = json.load(open(P(slug, "words.json"), encoding="utf-8"))["duration"] + 0.4
    reg_p = P(slug, "sources.json"); reg = json.load(open(reg_p, encoding="utf-8")) if os.path.exists(reg_p) else {}
    films = json.load(open(P(slug, "pool", "films.json"), encoding="utf-8")) if os.path.exists(P(slug, "pool", "films.json")) else {}
    idx = {r[2]: r[4] for r in json.load(open(P(slug, "pool", "img_index.json")))} if os.path.exists(P(slug, "pool", "img_index.json")) else {}
    S = plan["shots"]; by_id = {str(s["id"]): k for k, s in enumerate(S)}
    os.makedirs(P(slug, "media"), exist_ok=True)
    picks = json.load(open(picks_json, encoding="utf-8"))
    _prescan(slug, picks)
    cutter, cutjobs = ThreadPoolExecutor(3), []            # the cuts run 3 at a time (were one after another; NVENC allows 3+ sessions)
    try:
        kept, changed, moved, inside, stills, owned, devs = _place_loop(slug, S, by_id, total, reg, reg_p, films, idx, picks, tail,
                                                                        cutter, cutjobs)
    finally:                                               # every cut has ended before anything stops place: a failed one never
        cutter.shutdown(wait=True)                         # leaves the others' ffmpeg writing media/ while a caller puts files back
    for j in cutjobs:
        j.result()                                         # raises like check=True did
    json.dump(reg, open(reg_p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    json.dump(plan, open(P(slug, "plan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    if owned:
        print(f"[rushes] shot(s) {','.join(dict.fromkeys(owned))} played a file of a shot cut again here (an older fill's borrower): "
              f"each has its own copy now (the same clip)")
    if devs:
        print(f"[rushes] shot(s) {','.join(devs)} are a style device / a text card now (studio.review cards): their picks are left out "
              f"- a pick replaces a device / a card only through studio.review cards (it gives the shot its own graphics back)")
    _place_report(slug, S, picks, kept, changed, moved, inside, stills)


def _clear_shot(slug, sid, old):
    """media/shot_<sid>.* removed before a new cut - the file the shot's entry plays LAST - through fetch._rm (2026-12-01: a file
    another program holds, a clip playing in a player, is tried again for fetch.LOCK_WAIT_S; it was a crash of place) -> True;
    False = a file is still held: nothing after it was touched, so the shot's own clip is still there and its entry stays true"""
    from studio import fetch as F
    own = os.path.basename(str(old.get("file") or "")) if isinstance(old, dict) else ""
    names = sorted((f for f in os.listdir(P(slug, "media")) if f.startswith(f"shot_{sid}.")), key=lambda f: f == own)
    return all(F._rm(P(slug, "media", f)) for f in names)


def _place_loop(slug, S, by_id, total, reg, reg_p, films, idx, picks, tail, cutter, cutjobs):
    """place()'s cuts, one pick after another (the clips go to `cutter`: their jobs in cutjobs) -> (kept, changed, moved, inside,
    stills, the shots given their own copy of a file cut again, the device / card shots left out)"""
    from studio import srcjson as SJ
    kept, changed, moved, inside, stills, owned, devs = [], [], [], [], [], [], []
    for sid, pk in picks.items():
        k = by_id[str(sid)]; s = S[k]
        if s.get("kind") == "card" and isinstance(s.get("no_footage"), dict):   # studio.review cards made it a device / a text card:
            devs.append(str(sid)); continue                                    # an old pick never cuts the rejected clip back under it
        end = S[k + 1]["start"] if k + 1 < len(S) else total
        old = reg.get(str(sid)) or {}
        tk = None                                              # the camera take of a pick without a window: never left
        if "image" not in pk and pk.get("film") and not pk.get("window"):
            tk = _take(slug, pk["film"], float(pk["from"]) + 0.3)    # the take its first SEEN frame is in (clips start 0.3 s in)
        how = _reuse(slug, pk, old, end - s["start"] + 0.45, end - s["start"] + tail, tk)
        if how == "keep":
            old["pick"] = _pick_of(pk); old.update({k2: pk[k2] for k2 in ("title", "url") if pk.get(k2)})
            if tk:
                old["take"] = [tk[0], tk[1]]
            else:                                          # (a pick that gained a window: an older take never bounds its re-cuts -
                old.pop("take", None)                      # clean_cuts read the take before the window)
            s["kind"] = old.get("kind", s.get("kind")); kept.append(str(sid)); continue    # unchanged: no re-cut, no 2nd look
        if _left_take(old, pk, tk, end - s["start"] + 0.45):
            print(f"shot {sid}: the clip an earlier place gave it ({old.get('pool_src')} @ {float(old['from']):.1f}s) is in another "
                  f"take - cut again inside its own take {tk[0]:.1f}-{tk[1]:.1f}s")
        changed.append(str(sid))
        mine = {f"media/{f}" for f in os.listdir(P(slug, "media")) if f.startswith(f"shot_{sid}.")}
        if mine:                                               # another shot that plays one of these files (an older fill's borrower
            got = SJ.give_own(P(slug), reg, lambda f: f.replace("\\", "/") in mine, keep=(str(sid),))   # of this lender) gets its
            if got:                                            # own copy first: deleting it crashed that shot's build (2026-11-08)
                owned += got
                SJ.merge(reg_p, {x: reg[x] for x in got})      # (on disk at once: a cut that fails later never loses the copies)
        if not _clear_shot(slug, sid, old):                             # (and the picture-check scores of the rest stay cached)
            changed.remove(str(sid))
            print(f"shot {sid}: a clip file was in use by another program - this shot keeps its clip (place it again later)")
            continue
        if "image" in pk:
            dst = f"media/shot_{sid}.jpg"; shutil.copy(P(slug, "pool", pk["image"]), P(slug, dst))
            reg[str(sid)] = {"platform": "web-image", "kind": "image", "file": dst, "from": 0, "to": 0, "title": pk.get("title", pk["image"]),
                             "url": pk.get("url") or idx.get(pk["image"], ""), "query": "hand-picked", "pick": _pick_of(pk)}
            s["kind"] = "image"
            continue
        name = pk["film"]; st = float(pk["from"]); dur = end - s["start"] + tail; crop = pk.get("crop", "")
        win = pk.get("window") or [None, None]                 # optional reviewed window [a, b]: the clean start never leaves it
        # same pick, the shot got longer: "extend" re-cuts at the SAME moment, "near" at the clean start nearest to it (inside the
        # pick's take, or its window / +-8 s) - not a new search from the pick, which could land on other footage than the shot that passed
        play = end - s["start"] + 0.45
        if how == "extend":
            st2, still = float(old["from"]), None
        elif how == "near":
            if tk:
                st2, still = _take_start(slug, name, float(old["from"]), play, tk, at=st)
            else:
                st2, still = _clean_start(slug, name, float(old["from"]), play, st - 8 if win[0] is None else win[0],
                                          st + play + 8 if win[1] is None else win[1])
        elif tk:
            st2, still = _take_start(slug, name, st, play, tk, at=st)
        else:
            st2, still = _clean_start(slug, name, st, play, *win)
        at_take = {"take": [tk[0], tk[1]]} if tk else {}       # sources.json: the take the shot may never leave (later re-cuts)
        if still is not None:
            dst = f"media/shot_{sid}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{still:.2f}", "-i", P(slug, "pool", name + ".mp4"), "-frames:v", "1",
                            "-vf", crop + "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080", "-q:v", "2", P(slug, dst)], check=True)
            f = films.get(name, {})
            reg[str(sid)] = {"platform": "youtube-frame", "kind": "image", "file": dst, "from": still, "to": still, "title": f.get("title", name),
                             "channel": f.get("channel", ""), "url": f.get("url", ""), "query": "hand-picked", "pool_src": name, "crop": crop,
                             "pick": _pick_of(pk), **at_take}
            s["kind"] = "image"; stills.append(str(sid))
            if tk:
                why = "take too short" if tk[1] - tk[0] - 0.1 < play else "no clean stretch that long in its take"
                print(f"shot {sid}: {why} -> still at {still:.1f}s ({name} take {tk[0]:.1f}-{tk[1]:.1f}s = {tk[1] - tk[0]:.1f}s, the "
                      f"shot shows {play:.1f}s; the picked moment, same take, Ken Burns)")
            else:
                print(f"shot {sid}: {name} has no clean take -> still at {still:.1f}s (same subject, Ken Burns)")
            continue
        if how == "extend":
            print(f"shot {sid}: {name} @ {st2:.1f}s, same moment, longer clip")
        elif how == "near":
            (inside if tk else moved).append(str(sid))
            print(f"shot {sid}: {name} {float(old['from']):.1f} -> {st2:.1f} (nearest clean start to the clip it had"
                  + (f" - kept inside its take {tk[0]:.1f}-{tk[1]:.1f}s)" if tk else ")"))
        elif st2 != st and tk:
            inside.append(str(sid)); print(f"shot {sid}: kept inside its take - {name} {st:.1f} -> {st2:.1f} (take {tk[0]:.1f}-{tk[1]:.1f}s: "
                                           f"a cut / dissolve / the take's end was in view)")
        elif st2 != st:
            moved.append(str(sid)); print(f"shot {sid}: {name} {st:.1f} -> {st2:.1f} (clean cut)")
        st = st2
        dst = f"media/shot_{sid}.mp4"
        vf = crop + (vfill_vf() if (pk.get("layout") == "vfill" or (not crop and is_vertical(P(slug, "pool", name + ".mp4")))) else VF)
        cutjobs.append(cutter.submit(ENC.run, ["ffmpeg", "-v", "error", "-y", "-ss", f"{st:.2f}", "-i", P(slug, "pool", name + ".mp4"),
                                               "-t", f"{dur:.2f}", "-an", "-vf", vf, *ENC.v(), P(slug, dst)], check=True))
        f = films.get(name, {})
        reg[str(sid)] = {"platform": "youtube", "id": f.get("id", ""), "title": pk.get("title") or f.get("title", name),
                         "channel": f.get("channel", ""), "url": pk.get("url") or f.get("url", ""), "license": "any (hand-cut)",
                         "file": dst, "from": st, "to": st + dur, "kind": "video", "query": "hand-cut", "pool_src": name, "crop": crop,
                         "pick": _pick_of(pk), **at_take}
        s["kind"] = "video"
        print(f"shot {sid}: {name} @ {st:.1f}s ({dur:.1f}s)")
    return kept, changed, moved, inside, stills, owned, devs


def _place_report(slug, S, picks, kept, changed, moved, inside, stills):
    """place()'s summary lines and its progress note"""
    print(f"[rushes] {len(picks)} picks: {len(changed)} cut now" + (f", {len(kept)} unchanged (kept - do not look at them again)" if kept else "")
          + (f"; kept inside their take (moved off a cut / dissolve / the take's end): {','.join(inside)}" if inside else "")
          + (f"; moved off a cut / dissolve (inside the pick's window): {','.join(moved)}" if moved else "")
          + (f"; stills (take too short for the shot): {','.join(stills)}" if stills else ""))
    if stills:
        print("  still -> video: pick another moment inside one catalog take (cat sheets) about 0.5 s longer than the shot (it "
              "shows from + 0.3 s to its end + 0.45 s). Never add or widen windows on shots that passed")
    if not changed:
        print("placed - nothing changed, nothing to re-check")
    elif kept:
        print(f"placed. Next: python -m studio.review lines {slug} {','.join(changed)}  - only the shots cut now")
    else:
        print("placed (cuts already cleaned). Next: python -m studio.review lines", slug, " - check every row")
    from studio import progress
    progress.set(slug, "footage", 100, f"{len(S)} shots placed")


# ------------------------------------------------------------------------------------------------ review sheets
def review(slug, ids=None):
    """Three frames per shot (0.35 s in, middle, end): a presenter, subtitle or cut that appears only mid-shot is caught."""
    from PIL import Image, ImageDraw
    plan = json.load(open(P(slug, "plan.json"), encoding="utf-8"))
    reg = json.load(open(P(slug, "sources.json"), encoding="utf-8"))
    S = plan["shots"]; total = json.load(open(P(slug, "words.json"), encoding="utf-8"))["duration"] + 0.4
    for a, b in zip(S, S[1:]):
        a["end"] = b["start"]
    S[-1]["end"] = total
    want = {int(x) for x in ids.split(",")} if ids else None
    td = tempfile.mkdtemp(); TW, TH = 256, 144

    def frames(s):
        r = reg.get(str(s["id"]))
        if not r or not r.get("file") or not os.path.exists(P(slug, r["file"])):
            return s, None
        f = P(slug, r["file"]); d = s["end"] - s["start"]
        if f.lower().endswith((".jpg", ".png")):
            im = Image.open(f).convert("RGB"); im.thumbnail((TW, TH)); return s, [im]
        out = []
        for k, t in enumerate([0.35, 0.3 + d / 2, 0.3 + d - 0.1]):
            pth = os.path.join(td, f"{s['id']}_{k}.jpg")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-vf", f"scale={TW}:{TH}", pth])
            out.append(Image.open(pth).convert("RGB") if os.path.exists(pth) else Image.new("RGB", (TW, TH), (255, 0, 0)))
        return s, out
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(frames, [s for s in S if want is None or s["id"] in want]))
    os.makedirs(P(slug, "rv"), exist_ok=True)
    for f in os.listdir(P(slug, "rv")):
        os.remove(P(slug, "rv", f))
    per, cols, cw = 24, 2, 3 * TW + 8
    for p in range(0, len(res), per):
        chunk = res[p:p + per]; rows = (len(chunk) + cols - 1) // cols
        sh = Image.new("RGB", (cols * cw, rows * (TH + 16)), (20, 20, 20)); d = ImageDraw.Draw(sh)
        for i, (s, ims) in enumerate(chunk):
            x, y = (i % cols) * cw, (i // cols) * (TH + 16); r = reg.get(str(s["id"]), {})
            d.text((x + 2, y + 2), f"#{s['id']} {s['start']:.0f}s {'T ' if s.get('template') else ''}{r.get('pool_src') or r.get('title', '')[:18]} "
                                   f"{r.get('from', 0):.0f} | {s.get('must_show', '')[:28]}", fill=(200, 255, 61))
            for k, im in enumerate(ims or []):
                sh.paste(im, (x + k * TW, y + 16))
        sh.save(P(slug, "rv", f"rv_{p // per}.jpg"), quality=80)
    shutil.rmtree(td, ignore_errors=True)
    print((len(res) + per - 1) // per, "sheets ->", P(slug, "rv"), "(look at EVERY frame)")


if __name__ == "__main__":
    from studio import progress as _progress
    _progress.live_output()                             # every line shows at once, also when the output goes to a log
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__); sys.exit()
    cmd, slug = a[0], a[1]
    if cmd == "catalog" and "--detach" in a:            # 2026-11-15: a long catalog as its own process (studio/detach.py) - it
        from studio import detach                       # outlives the Claude session; output in projects/<slug>/rushes.log
        detach.relaunch(slug, "studio.rushes", a, "rushes", root=ROOT)
        sys.exit(0)
    try:                                                # (video-time item 13) download / catalog / place: the subject films' step
        from studio import timetable as _TT             # in the video's time table, with its start / end
        _tt = _TT.span(slug, "films", pdir=P(slug), what=cmd) if cmd in ("download", "catalog", "place") else contextlib.nullcontext()
    except Exception:                                   # noqa: BLE001 - the time table never stops a step
        _tt = contextlib.nullcontext()
    if cmd == "download":
        with _tt:
            download(slug, [x for x in a[2:] if not x.startswith("--")], audio="--audio" in a)
    elif cmd == "images":
        images(slug, a[2])
    elif cmd == "strips":
        strips(slug, a[2], float(a[3]) if len(a) > 3 else 4.0)
    elif cmd == "catalog":
        mn = [x for x in a[2:] if x.startswith("--min=")]
        from studio import detach
        with detach.ending("studio.rushes"):            # (bug mwfjey50: the --detach run ends right after it, whatever its teardown does)
            with _tt:
                catalog(slug, [x for x in a[2:] if not x.startswith("--")] or None, *([float(mn[0][6:])] if mn else []))
    elif cmd == "place":
        with _tt:
            place(slug, a[2])
    elif cmd == "review":
        review(slug, a[2] if len(a) > 2 else None)
    else:
        print(__doc__)
