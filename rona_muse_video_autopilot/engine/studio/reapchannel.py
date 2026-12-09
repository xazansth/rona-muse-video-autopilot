# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""VIDEO REAPER - a whole CHANNEL as the reference (members paste ONE link, Claude studies the channel's best videos, not just one).
Like the Script Reaper's channel scan (top outliers by views x the channel median), but for the edit: rhythm, palette and the graphic
devices that come back in video after video (a STYLE device) vs the ones seen once (a one-off).
The page's Video Reaper slider "How many videos to learn from" (1-30): 1 = the uploaded video only (app.reaper, this module never
runs); 2-30 = request.json "channel" {"url", "n", "kind"} -> pick / fetch / analyze here. The more videos, the less of each one is
fetched (sampling(): 3 windows of 75 s a video up to N = 5, then ~19 min of footage shared by all: N = 10 = 2 x 56 s, N = 15 =
2 x 38 s, never under 2 x 30 s; from N = 8 the top 3 also keep a ~25 s ending window so outros / end cards are still seen), so
N = 30 is ~31 min of footage, not 3 hours; pick / fetch / analyze print the expected download + analyse time before they start
([plan] line, channel.json "estimate", the page's API computes it live). The analysis runs SigLIP on the GPU when PyTorch has CUDA
(~0.27 s a second of footage) or the CPU (~0.55 s, measured 2026-10-21): N = 5 ~9 min, 10 ~12, 15 ~14, 30 ~24 with an NVIDIA GPU;
~15 / 18 / 20 / 33 on a CPU (an_device(); the [plan] / [analyze] lines name it).

  python -m studio.reapchannel pick <reaper id | channel url | @handle | video url> [--n 5 (1-30)] [--kind long|short] [--months 12]
                                  [--id <reaper id>] [--name "My Style"] [--seed keep|skip] [--fresh]
        the channel's uploads (Niche Finder cache, 3 days: no new YouTube call when it is warm) -> drops shorts (long) / long videos
        (short), lives, premieres, trailers (never a breakdown / analysis of one), compilations, videos < 4 days old under the
        x0.5 bar (one already above it is kept) -> score = x channel median, weighed down when older
        than --months -> the top N DISTINCT videos (never 2 parts of one series; World War 1 / 2, F-35 / F-22, 1941 / 1944 are
        different videos) at >= X_FLOOR (half) the channel median: past the channel's real outliers the list is NOT padded with its
        flops ("only 16 long videos beat half the channel median - studying those"; channel.json "fewer") -> table +
        user_styles/<id>/channel.json (+ the next best ones as a bench). A video link: its channel, that video takes slot 1 (--seed
        skip leaves it out) and ITS length sets long / short, over the request's kind (the page's form); a channel with only the
        other kind is studied in that kind - both said aloud. Only an explicit --kind is kept as asked (it stops with "run again
        with --kind ..." when the channel cannot serve it). A link / handle without --id makes a
        new Video Reaper request ("<channel> style"), or reuses the one already made for that link (--name makes a new one). Not a
        YouTube link: stops before any call. Shorts lists carry no dates: the Niche Finder's video cache fills them when it can.
        Ends with the [plan] line: N videos x the sampling plan = footage / MB / download + analyse minutes.
  python -m studio.reapchannel pick <reaper id> --videos <id | link>,<id | link>... [--kind long|short] [--name "<niche words>"]
        (Reaper Intelligence 2a, 2026-11-23: studio/nichestudy.py) the winners of SEVERAL channels into one request (pick_videos):
        the rows in the given order, channel.json "channel" = the niche ("<words> (N channels)", no link, "niche": true); fetch
        reads a length nothing on this PC knows from the video's own page (its windows - never the whole video)
  python -m studio.reapchannel fetch <id> [--full] [--windows "0-75s,40-50%,85-95%"] [--cap 150] [--only 1,3]
        (no --windows / --cap = the sampling plan for N; windows a bigger plan fetched before are kept, never downloaded again)
        each pick 720p, privately, for style study, one video at a time under studio.ytlock.YtLock: only the windows (opening,
        middle, ending; a % window is at most --cap s, centred) fetched as byte ranges of the DASH streams (index -> the fragments
        covering each window, <= 8 MB requests; nothing re-encoded, a window starts on the key frame before it; ffmpeg sections of
        the same extraction are the fallback - YouTube paces those to ~realtime) -> user_styles/<id>/refs/v<N>_w<K>.mp4 (--full:
        v<N>_full.mp4; Shorts up to 3 min are taken whole, a longer video never). A whole download's size is read BEFORE it starts
        (6 GB must stay free; refs/spare goes first). Already downloaded windows are kept. A pick that is still < 4 days old is flagged.
  python -m studio.reapchannel analyze <id> [--every 1.5] [--force]
        per window ONE decode (cached): contact sheets research/v<N>/w<K>_sheet_NN.jpg + w<K>_cuts.txt, frames every 1.5 s, 10 fps
        grey thumbnails. Scene detections < 0.5 s apart are one event; each event is a CUT, a POP-IN or a DIM (thumbnails before /
        after) -> "new scene every X s" (hard cuts: the planner's shot_len) + "something new every Y s". A SHOT (event to event) is
        the unit: its label = its finished frames (SigLIP prompts), its look = its mean image embedding; a near-empty page before a
        scene is that scene's entry, not a device. Devices: a STYLE device = ONE look in >= _need(N) videos (N <= 10: min(3, 60 % of
        N); above: max(2, 30 % of N) - 15 -> 5, 30 -> 9); a label that
        repeats without a shared look = "label only" (unverified); TEXT devices = letters that appear inside a shot (typed / popped
        in: a row of letter-high strokes whose change stays inside its box - a moving mouth / hand / snow is not text; the letters'
        background read just outside the box; one device per piece of text), matched across videos by colour + size + background
        (a drawn channel's are marked VERIFY BY EYE); "ends on" only from a window that reaches the end of the video; overlays over
        footage by screen zone (never on drawn scenes); a
        label over 35 % of the graphic frames with 8+ looks = the base layer, not a device; 1 video = "single". Palette per video,
        card background per video (says when the videos differ), accents counted once per shot (text accents read inside text
        boxes, fill accents >= 0.3 % in enough videos), base layer (illustrated / real / archive / screen recording), a warning for
        a software tutorial. Writes research/CHANNEL_STYLE.md (+ dev_<k>.jpg montage per device: rows = videos, palette.png,
        channel_style.json, .frames/frames.json per frame / shot / text event). DRAWN / 3D (2026-11-15): every shot's P(drawn) and
        P('3d render') -> research/drawn.json "verdict" drawn | look | footage (app.reaper show prints its plan; drawn_check
        measures a request without an analysis - an upload - from a frame sample; no picture model = a marker, "off", and the
        agent's eyes decide; P('3d render') only ever asks for a LOOK - 2026-11-15 review). The 2026-11-15 check: the sample runs
        in study (never show) and, for a finished style nothing measured, once in the video maker's app.status show (drawn_once);
        a GPU install holding its lock = "not measured yet", nothing saved, never a wait; drawn_page_why keeps a style nobody
        decided out of the automatic planner (Autopilot's page render). A FINISHED drawn style's look (Rona's default 4,
        2026-11-15): drawn_make = the one line that makes it - `app.reaper drawn <id>` copies its windows on disk (drawn_windows)
        into a new request, nothing downloaded again; the pick of a new request only when it has none (an upload).
  python -m studio.reapchannel all <ref> [pick options] [fetch options] [--force]   pick + fetch + analyze in one go
  CHANNEL ANALYZER (V5, 2026-11-15 - studio/chananalyze.py, python -m app.reaper analyze <id>): step 1 of a Video Reaper tab request
        runs pick / fetch / analyze here by itself (+ app.reaper own / study, the scripts, the report). Once its report exists
        (request.json "analysis" state analyzed) pick, fetch --full / --windows / --cap and analyze --force / --every refuse it
        without --again: a re-pick re-ranks the videos and redoes the analysis - step 2 builds from what is on disk; a plain fetch /
        analyze that would download or redo work refuses it too, except after a `swap` (its new video); with --again or after a
        swap, the Channel report (research/REPORT.json + .md) is written again. The video the
        member sent is downloaded WHOLE once (app.reaper own); fetch then CUTS its windows from that file (_whole_here: 0 YouTube
        calls; a legacy one-video link request's ref/ref.mp4 too) - estimate() counts such a cut EST_CUT_S a second, no download.
  python -m studio.reapchannel swap <id> <N> "<what differs>"   a studied video in ANOTHER look than the rest (CHANNEL_STYLE.md / the
        reap's BREAKDOWN.md say so): the bench's next video takes v<N>'s place (never the video the member sent); its windows wait in
        refs/spare/, its shot study + SHOTLIST.md rows go to research/swapped/<id>/, then fetch -> analyze -> app.reaper study
  python -m studio.reapchannel show <id>                                     the picks table (+ what is fetched / analysed)
  python -m studio.reapchannel seq <id> <vN_wK> name:start:dur ...           4 fps strips of a moment of ONE reference (app.reaper seq)
  python -m studio.reapchannel zoom <id> <vN_wK> <t> [<t> ...]               full-size frames -> research/f_<vN_wK>_<t>.jpg
  analyze reuses what is done: the same windows + --every = "already analysed" (--force redoes it); a window's decode and the
  SigLIP embeddings are cached in research/.frames.

YouTube etiquette: the channel list is studio.nichefinder.fetch_channel (shared cache library/nichefinder/cache, same lock + pacing),
downloads hold studio.ytlock.YtLock one video at a time (>= 4 s apart, released 8 s after, a heartbeat keeps the lock fresh), ONE
yt-dlp session per fetch run (the player code is read once). A block ("not a bot", HTTP 429) stops the whole run at once and writes
the Niche Finder's blocked.json (every YouTube tool on this PC waits ~1 h). pick / fetch / analyze of one request hold
user_styles/<id>/.fetch.lock: a second run while one is alive says "[lock] ... ALREADY RUNNING - WAIT". Members-only / private /
removed / age-restricted picks are replaced by the next best video (never retried). Windows of a video that drops out of the top N
wait in refs/spare/ (30 days) and come back without a new download. The references stay on this PC (user_styles/ is git-ignored)
and are only used to learn the style: never their footage, logo, voice or music in a member's video.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, math, os, re, shutil, statistics, subprocess, sys, threading, time
from contextlib import contextmanager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import user_styles as U  # noqa: E402
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

DAY = 86400.0
WINDOWS = "0-75s,40-50%,85-95%"         # opening (cold open + title), the middle, the ending (outro / end card)
WIN_CAP = 150                           # s: a % window of a long documentary is cut to this, centred
MIN_FREE_GB = 6
SCENE = 0.32                            # = app.reaper sheets (same cut detector, same numbers)
FMT = "bv*[height<=720][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=720]+ba/b[height<=720]/bv*+ba/b"
LIVE = ("is_live", "is_upcoming", "was_live", "post_live")
TRAILER = r"\b(trailer|teaser|coming soon|announcement|channel update|q ?& ?a|livestream|live stream|premiere|shorts? compilation)\b"
TRAILER_EDIT = (r"\b(break ?down|broken down|analy[sz](is|ed|ing)|explain(ed|s|ing)?|reaction|react(s|ed|ing)?|every (single )?detail|details|"
                r"(things |what )?you (probably )?missed|missed|secrets?|hidden|easter eggs?|theor(y|ies)|everything we know|what we know|"
                r"decoded|deep dive|frame by frame|review(ed)?|predictions?|clues?|compar(ed|ison)|recap|in[- ]depth|really (means?|happened))\b")
# (2026-11-16, the Gaming Docs live test: "CRAZY GTA 6 Launch Trailer Details You (Probably) MISSED" - the channel's own breakdown of a
# trailer, made in its own style - was dropped as "trailer / announcement") a title that names a trailer / teaser / announcement is
# dropped only when it IS one (a re-upload); a breakdown, analysis, explainer, reaction, theory or "everything we know" video about it
# is the channel's own edit and stays
COMPIL = (r"\b(compilation|marathon|binge|full series|all episodes|all parts|supercut|best of|mega ?(episode|video))\b"
          r"|\b\d+\+? ?(hours?|hrs?) (of|long|compilation|marathon|to fall asleep|for sleep)\b|[(\[]\s*\d+\+? ?(hours?|hrs?)\s*[)\]]")
PART = r"\b(?:part|pt|episode|ep|chapter|vol|volume|season|book)\s*\.?\s*(?:\d+|[ivx]{1,4}|one|two|three|four|five|six)\b|\(\s*\d+\s*/\s*\d+\s*\)|\[\s*\d+\s*/\s*\d+\s*\]|#\s*\d+\b"
STOPW = set("the a an of and or in on at to for with is are was were my your his her their this that it its from by as vs how why what when who "
            "will be been has have had not no do does did into over under than then so very most more just about".split())
YT_HOSTS = ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be", "www.youtu.be")
BLOCK_MORE = r"rate[- ]?limited|try again later|captcha challenge"        # + nichefinder.BLOCK_RX ("not a bot", HTTP 429 ...)
REFUSED_RX = r"HTTP Error (403|429)|\b(403|429)\b.*(forbidden|too many)"   # googlevideo refusals: never retried, never the ffmpeg fallback
DEAD_RX = (r"members[- ]only|join this channel|private video|video is private|this video is private|video unavailable|"
           r"no longer available|has been removed|been terminated|confirm your age|age[- ]restricted|inappropriate for some users|"
           r"live event will begin|premieres in")                          # a pick that can never be fetched: replace it, never retry
TUTORIAL = r"\b(guide|tutorial|breakdown|course|masterclass|lesson|walkthrough|how i (made|edit|animate))\b"
SPARE_DAYS = 30
LOCK_STALE_H = 6
N_MAX = 30                              # the page's slider: 1 = the uploaded video only (app.reaper, no channel run), 2-30 = this module
PER_VIDEO_MAX = 225     # s of footage per video up to 5 videos (3 windows of ~75 s: the opening, the middle, the ending)
PER_VIDEO_MIN = 60      # s: never less of one video (2 windows of 30 s: the opening + the middle)
FOOTAGE_BUDGET = 1125   # s in all from 5 videos on: each extra video takes footage from the others (N = 10: 112 s each), so 30 videos
                        # cost ~30 min of footage, not 3 h, and the time on the slider never jumps back down
END_TOP, END_CAP = 3, 25   # from N = 8 (2 windows a video) the top 3 picks keep a ~25 s ending window (88-95 %): outros, end cards,
                        # a closing map or number are still studied (+75 s of footage, no extra YouTube call)
X_FLOOR = 0.5           # a pick must reach half the channel median (x0.5): past the channel's usable outliers, the list is not padded
                        # with its flops
EST_CALL_S = 25         # s per video: its watch page + player + the YouTube lock's pacing (>= 4 s apart, released 8 s after)
EST_DL_S = 0.1          # s per second of footage (720p byte ranges)
EST_MB_S = 0.08         # MB per second of footage (720p) when nothing of the channel is on disk yet - a 25-30 fps channel measured
                        # 0.085-0.10 (2026-11-16); a 60 fps one up to 0.26 (game trailers: the Gaming Docs live test's windows were
                        # 231 MB, not "~69 MB"): byte_rate() reads the channel's own rate as soon as one file of it is on this PC
EST_720_OF_1080 = 0.65  # a 720p window's bytes a second / the same channel's 1080p video's (measured: 1080p60 0.39 -> 720p60 0.25 MB/s)
EST_AN_S = {"cuda": 0.27, "cpu": 0.55}   # s per second of footage to analyse (one decode + contact sheets + SigLIP), measured
                        # 2026-10-21 on 486 s of footage: 145 s with CUDA (RTX 3050), 255 s on the CPU (SigLIP ~0.54 s a frame)
EST_AN_LOAD = 20        # s: loading SigLIP once
EST_CUT_S = 0.3         # s per second of footage CUT from the whole video already on this PC (_whole_here: no YouTube call) -
                        # libx264 veryfast at <= 720p: measured 0.18 s a second (a 1280x720 source, 3 selftests loading the PC)
_DEV = None


# ------------------------------------------------------------------ small helpers
def _j(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def _w(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"; json.dump(obj, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=str); os.replace(tmp, p)


def _home(sid, *p):
    """user_styles/<id>/... (always the member's own folder: never write into the built-in pack)"""
    return os.path.join(U.DIR, sid, *p)


def _cj(sid):
    return _j(_home(sid, "channel.json"))


def _save_cj(sid, ch):
    ch["updated"] = time.time(); _w(_home(sid, "channel.json"), ch)


def sync_files(sid, ch=None):
    """request.json "files" follows channel.json: its other files first (an upload, ref/ - the video the member sent), then every
    pick's windows (refs/) in pick order - app.reaper study / sheets / clips read their reference from it (_ref). The end of every
    fetch, and whatever else puts a pick's windows on disk without one (2026-11-16: the Channel Analyzer's links from another
    request on this PC left "files" [] - its study step stopped every time) -> the list, or None (no channel.json to follow,
    request.json not written)"""
    ch = _cj(sid) if ch is None else ch
    if not isinstance(ch, dict) or "picks" not in ch:
        return None                                         # (a channel.json that could not be read never empties "files")
    try:
        r = U.read(sid)
        files = [f for f in r.get("files") or [] if not f.startswith("refs/")]
        files += [x["file"] for p in ch["picks"] or [] for x in p.get("refs") or []]
        r["files"] = files; U.write(r)
        return files
    except Exception:
        return None


def sampling(n):
    """what a channel run fetches of EACH video for N videos: {"windows", "windows_top", "top", "cap", "label", "per_video"}. The more
    videos, the less of each: 225 s a video up to N = 5 (3 windows of 75 s), then 1125 / N s (N = 6-7: 3 windows of 62 / 54 s; 8-18:
    2 windows of 70 -> 31 s), never under 60 s (2 x 30 s from N = 19). With 2 windows the top END_TOP picks ("windows_top") keep a
    short ending window too (88-95 %, at most END_CAP s), so outros / end cards are still seen. A Short of <= 3 min is always taken
    whole. fetch --windows / --cap override it (for every pick)."""
    n = max(1, min(int(n or 5), N_MAX))
    per = min(PER_VIDEO_MAX, max(PER_VIDEO_MIN, FOOTAGE_BUDGET / n))
    k = 3 if per >= 150 else 2
    w = int(round(per / k))
    spec = f"0-{w}s,40-50%,85-95%" if k == 3 else f"0-{w}s,45-55%"
    top = 0 if k == 3 else min(END_TOP, n)
    label = (f"{k} windows of ~{w} s (the opening, the middle{', the ending' if k == 3 else ''})"
             + (f" + a ~{END_CAP} s ending for the top {top}" if top else ""))
    return {"windows": spec, "windows_top": f"{spec},88-95%@{END_CAP}" if top else spec, "top": top, "cap": w, "label": label,
            "per_video": k * w, "n": n}


def _spec_of(plan, rank, spec=None):
    """the windows asked of pick #rank: an explicit --windows for every pick, else the plan (its top picks also keep the ending)"""
    return spec or (plan["windows_top"] if rank and rank <= plan.get("top", 0) else plan["windows"])


def _mins(s):
    return f"~{max(1, round(s / 60))} min"


def an_device(live=False):
    """'cuda' | 'cpu': where analyze runs SigLIP (the analyse estimate: ~0.27 s a second of footage with CUDA, ~0.55 s on a CPU).
    live (analyze itself) = studio.gate's own choice right now (a render holding the GPU's memory -> cpu). Else a cheap guess that
    imports nothing heavy (the page, pick, fetch): a CUDA build of PyTorch + an NVIDIA driver on this PC."""
    try:                                         # RONA_GATE_DEVICE from .env first, then the environment (overheat Ship A, 2026-11-12)
        from studio import netproxy
        gd = netproxy._get("RONA_GATE_DEVICE").lower()
    except Exception:                            # noqa: BLE001
        gd = (os.environ.get("RONA_GATE_DEVICE") or "").lower()
    if os.environ.get("RONA_NO_GATE") or gd == "cpu":
        return "cpu"
    if live:
        try:
            from studio import gate
            return gate._device()
        except Exception:
            return "cpu"
    global _DEV
    if _DEV is None:
        _DEV = "cpu"
        try:
            import importlib.util
            from importlib.metadata import version
            spec = importlib.util.find_spec("torch")
            libs = [os.path.join(d, "lib") for d in (spec.submodule_search_locations or [])] if spec else []
            cu = "+cu" in version("torch") or any(glob.glob(os.path.join(d, "*c10_cuda*")) for d in libs)
            if cu and shutil.which("nvidia-smi"):
                _DEV = "cuda"
        except Exception:
            pass
    return _DEV


def _dev_name(dev):
    return "the GPU" if dev == "cuda" else "the CPU"


def nominal_minutes(n, kind="long", dev=None):
    """download + analyse minutes for N typical videos BEFORE anything is picked (the page's "about X min to analyse" = the same numbers:
    app/static/index.html rEst)"""
    n = max(1, min(int(n or 5), N_MAX))
    s = 45 if kind == "short" else min(PER_VIDEO_MAX, max(PER_VIDEO_MIN, FOOTAGE_BUDGET / n))      # a typical 12-min video / a Short
    foot = n * s + (0 if kind == "short" else sampling(n)["top"] * END_CAP)                          # + the top picks' endings
    return max(1, int((n * EST_CALL_S + EST_DL_S * foot + EST_AN_LOAD + EST_AN_S[dev or an_device()] * foot) / 60 + 0.5))   # = JS Math.round


def byte_rate(sid, ch):
    """(MB a second of 720p footage of THIS channel, how it is known) - its windows fetched as byte ranges (refs mb / dur), else the
    video the member sent, downloaded whole (request.json sent_video: its size / length, a 1080p one scaled to 720p), else the fps an
    earlier read gave (x fps / 30), else (EST_MB_S, None): a guess. No network, no probe - the page's API reads it on every poll"""
    rates = [x["mb"] / x["dur"] for p in (ch or {}).get("picks") or [] for x in p.get("refs") or []
             if x.get("mb") and (x.get("dur") or 0) > 5 and "cut" not in str(p.get("fetched_by") or "")]
    if rates:
        return round(statistics.median(rates), 3), "measured on its windows"
    try:
        sv = (U.read(sid) or {}).get("sent_video") if sid else None
    except Exception:                                       # noqa: BLE001
        sv = None
    info = (sv or {}).get("info") or {}
    f = _home(sid, sv["file"]) if sv and sv.get("file") else None
    if f and os.path.isfile(f) and (sv.get("duration") or info.get("duration")):
        mbs = os.path.getsize(f) / 2 ** 20 / float(sv.get("duration") or info["duration"])
        return round(mbs * (EST_720_OF_1080 if (info.get("height") or 1080) >= 1000 else 1.0), 3), "measured on the video you sent"
    fps = info.get("fps") or next((float((p.get("meta") or {}).get("fps")) for p in (ch or {}).get("picks") or []
                                   if (p.get("meta") or {}).get("fps")), None)
    if fps:
        return round(EST_MB_S * max(1.0, float(fps) / 30), 3), f"{int(round(float(fps)))} fps"
    return EST_MB_S, None


def plan_label(n, kind="long"):
    """what is fetched of each video, in words (before anything is picked)"""
    return "each Short taken whole" if kind == "short" else sampling(n)["label"]


def estimate(sid, ch, spec=None, cap=None, reuse=True, only=None, dev=None):
    """what pick / fetch / analyze will cost for this channel.json under its sampling plan: footage seconds, MB, download s (videos already
    here cost none), analyse s on this PC's device (an_device). Byte ranges, not realtime: the YouTube lock (other YouTube jobs on this
    PC) is the only unknown. No network: the page's API computes it live."""
    plan = sampling(len(ch.get("picks") or []) or ch.get("n"))
    custom = spec is not None or cap is not None
    cap = cap or plan["cap"]
    kind = ch.get("kind") or "long"
    dev = dev or an_device()
    durs = [p.get("dur") or (p.get("meta") or {}).get("duration") for p in ch.get("picks") or []]
    known = [d for d in durs if d]
    typ = statistics.median(known) if known else (45 if kind == "short" else 12 * 60)
    foot = fetch_s = dl_foot = 0.0; got = todo = whole = 0; kept = []
    for p, dur in zip(ch.get("picks") or [], durs):
        if p.get("dead") or (only and p.get("n") not in only):
            continue
        dur = dur or typ
        wins = None if kind == "short" and dur <= 180 else _windows(dur, _spec_of(plan, p.get("n"), spec), cap)
        whole += wins is None
        s = dur if wins is None else sum(b - a for a, b in wins)
        want = ["full"] if wins is None else [f"w{k}" for k in range(1, len(wins) + 1)]
        have = _have(sid, p, want, wins, reuse) if sid else None
        if have:                                            # already here: what was fetched is what gets analysed
            got += 1; s = sum((x.get("dur") or (x.get("b", 0) - x.get("a", 0))) for x in have) or s
            if [x["w"] for x in have] != want or (wins and [x.get("asked") for x in have] != wins):
                kept.append(have)                           # windows an earlier, bigger plan fetched: not the plan's
        elif sid and wins is not None and _whole_here(sid, p):   # cut from the whole video on this PC: no call, no download
            todo += 1; fetch_s += EST_CUT_S * s
        else:
            todo += 1; fetch_s += EST_CALL_S + EST_DL_S * s; dl_foot += s
        foot += s
    an = EST_AN_LOAD + EST_AN_S[dev] * foot
    rate, how = byte_rate(sid, ch) if sid else (EST_MB_S, None)
    kd = None
    if kept:                                                # "3 kept with their earlier 3 x 75 s windows"
        nws = {len(h) for h in kept}
        ws = int(round(statistics.median([(x.get("dur") or (x.get("b", 0) - x.get("a", 0))) for h in kept for x in h])))
        kd = (f"{len(kept)} kept with their earlier {nws.pop()} x ~{ws} s windows" if len(nws) == 1
              else f"{len(kept)} kept with the bigger windows an earlier plan fetched (~{ws} s each)")
    if kind == "short" and whole and not custom:
        label = f"each taken whole (~{int(round(typ))} s)"
    else:
        label = plan["label"] if not custom else f"windows {spec or plan['windows']} (cap {cap:g} s)"
    return {"videos": got + todo, "fetched": got, "to_fetch": todo, "footage_s": round(foot), "mb": round(dl_foot * rate), "mb_how": how,
            "fetch_s": round(fetch_s), "analyse_s": round(an), "total_min": max(1, int((fetch_s + an) / 60 + 0.5)), "device": dev,
            "windows": spec or plan["windows"], "cap": cap, "label": label, "kind": kind, "kept": kd}


def plan_line(e, step1=None):
    """the [plan] line pick / fetch / app.reaper show print before anything is downloaded. step1 (a Channel Analyzer run - its
    chananalyze.step1(): ONE answer for the whole step 1, the page's card reads the same) replaces the download + analyse total with
    step 1's minutes and MB (the video sent whole, their scripts, the shot study and the report included) - 2026-11-16, the live
    test: "about 16 min", then "about 9 min" 30 s later, then "~69 MB" for 231 + 227 MB"""
    mb = f"~{e['mb']} MB" + ("" if e.get("mb_how") else " at 25-30 fps, up to ~3x for a 60 fps channel")
    dl = f"{_mins(e['fetch_s'])} ({mb})" if e["to_fetch"] else "none"
    here = f", {e['fetched']} already here" if e["fetched"] else ""
    what = f"{e['videos']} Short(s), {e['label']}" if e.get("kind") == "short" and e["label"].startswith("each") else f"{e['videos']} video(s) x {e['label']}"
    head = (f"{what} = {_mins(e['footage_s'])} of footage{' (' + e['kept'] + ')' if e.get('kept') else ''}: download {dl}{here} + "
            f"analyse {_mins(e['analyse_s'])} on {_dev_name(e.get('device'))}")
    if step1:
        return (head + f"; the whole analysis (step 1, the video you sent{' whole' if step1.get('own') else ''}, their scripts, the shot "
                f"study and the report): about {step1['min']} min left, ~{step1['mb']} MB to download"
                + ("" if step1.get("mb_known") else " (up to ~3x for a 60 fps channel)") + " (longer while other YouTube jobs hold the lock)")
    return head + f" = about {e['total_min']} min (longer while other YouTube jobs hold the lock)"


def _step1(sid):
    """the Channel Analyzer's one estimate of step 1 (chananalyze.step1) while it runs this request, else None"""
    try:
        r = _j(_home(sid, "request.json")) or {}
        if (r.get("analysis") or {}).get("state") != "analyzing":
            return None
        from studio import chananalyze as CA
        return CA.step1(sid, r)
    except Exception:                                       # noqa: BLE001 - the plain line then
        return None


def _views(v):
    return "?" if v is None else (f"{v / 1e6:.1f}M" if v >= 1e6 else (f"{v / 1e3:.0f}k" if v >= 1e3 else str(int(v))))


def _mmss(s):
    if s is None:
        return "?"
    s = int(round(s)); return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def _date(ts, approx=False):
    """a video's date - approx (the channel list's "3 weeks ago", before a fetch reads the real one): its month only, "~2026-10",
    so pick never prints a day that fetch then changes (2026-11-16, the live test: 10-24 at pick, 10-19 at fetch)"""
    if not ts:
        return "?"
    return ("~" + time.strftime("%Y-%m", time.localtime(ts))) if approx else time.strftime("%Y-%m-%d", time.localtime(ts))


def _dur(f):
    try:
        from app.reaper import _dur as d                # Rona Studio's own probe (read-only reuse)
        return d(f)
    except Exception:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout
        return float(out.strip() or 0)


def _free_gb():
    return shutil.disk_usage(ROOT).free / 2 ** 30


def _du(path):
    t = 0
    for dp, _, fs in os.walk(path):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return t


def _is_block(msg):
    from studio import nichefinder as NF
    return bool(re.search(NF.BLOCK_RX, msg or "", re.I) or re.search(BLOCK_MORE, msg or "", re.I))


def _stop_blocked(sid, ch, msg):
    """YouTube refused us ("not a bot", 429, rate-limited): written to blocked.json (the Niche Finder's), keep what is done, stop NOW.
    Through the home internet (or when no other download lane is left) every tool on this PC waits ~1 h, as before; through a
    download proxy only that lane (+ the lanes on its YouTube login) rests - the next fetch takes another lane at once (GitHub issue
    #14: one lane's bot check used to pause every lane for 1 h)"""
    from studio import nichefinder as NF
    e = NF._blocked((msg or "").split("\n")[0])
    if ch is not None:
        _save_cj(sid, ch)
    if getattr(e, "lane", None):
        sys.exit(f"[fetch] stopped (finished videos are kept): {e} - run fetch again now")
    sys.exit("[fetch] YouTube is blocking this PC - stopped (finished videos are kept). Wait ~1 h, then run fetch again")


def _dead_why(msg):
    m = (msg or "").lower()
    if re.search(r"members[- ]only|join this channel", m):
        return "members-only"
    if re.search(r"private", m):
        return "private"
    if re.search(r"confirm your age|age[- ]restricted|inappropriate", m):
        return "age-restricted"
    if re.search(r"live event|premieres in", m):
        return "a premiere that has not started"
    return "removed / unavailable"


def _lock_path(sid):
    return _home(sid, ".fetch.lock")


def _lock_alive(info):
    try:
        from studio.joblock import _alive
    except Exception:
        _alive = lambda pid: True
    return bool(info.get("pid")) and time.time() - (info.get("started") or 0) < LOCK_STALE_H * 3600 and _alive(info["pid"])


@contextmanager
def _hold(sid, what):
    """user_styles/<id>/.fetch.lock (O_EXCL: pid + start time) around pick / fetch / analyze: ONE run per request at a time (a re-run
    after a timeout would download the same windows again, delete the first run's files and lose its channel.json). Re-entrant in
    one process (all = pick + fetch + analyze); a lock whose process is gone or older than 6 h is stale (studio.joblock's rule)."""
    p = _lock_path(sid)
    if not os.path.isdir(os.path.dirname(p)):
        sys.exit(f"no Video Reaper request {sid} (python -m app.reaper list)")
    mine = False
    for _ in range(20):
        try:
            fd = excl_open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, json.dumps({"pid": os.getpid(), "what": what, "started": time.time()}).encode()); os.close(fd)
            mine = True
            break
        except FileExistsError:                               # (also Windows' delete-pending lock file: held)
            info = _j(p)
            if info is None:                                  # being written right now by the other run (or a torn file)
                try:
                    young = time.time() - os.path.getmtime(p) < 15
                except OSError:
                    continue
                if young:
                    time.sleep(0.5); continue
                info = {}
            if info.get("pid") == os.getpid():               # nested in this process: the outer hold owns it
                break
            if _lock_alive(info):
                mins = (time.time() - info["started"]) / 60
                sys.exit(f"\n[lock] {info.get('what', 'a channel run')} is ALREADY RUNNING for {sid} (pid {info['pid']}, started {mins:.0f} min ago).\n"
                         f"       WAIT for it to finish - do not start another pick / fetch / analyze (it would download the same videos\n"
                         f"       again and lose the first run's files). Progress: python -m studio.reapchannel show {sid}\n"
                         f"       Only if you are sure nothing runs: delete {p}")
            try:                                              # stale (crashed run): take it over
                if (_j(p) or {}) == info:
                    os.remove(p)
            except OSError:
                pass
    else:
        sys.exit(f"[lock] could not take {p} - try again in a minute")
    try:
        yield
    finally:
        if mine:
            try:
                os.remove(p)
            except OSError:
                pass


@contextmanager
def _beat(lk, every=30):
    """touch the YouTube lock every 30 s while we hold it: yt-dlp's ffmpeg sections report progress only when a section ENDS, and
    a section longer than studio.ytlock's 300 s stale limit would let a waiting job take the lock (two YouTube sessions at once)"""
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


def _progress(sid, pct, detail):
    """moves the page's bar inside Rona Studio's "analyse" stage (0-35 %) while the request runs; a waiting request only gets the detail"""
    try:
        r = U.read(sid)
    except Exception:
        return
    if r.get("status") == "running":
        r.update(stage="analyse", pct=max(r.get("pct", 0), int(pct)))
    r["detail"] = detail
    if isinstance(r.get("analysis"), dict):              # the Channel Analyzer's card: where inside its step (studio/chananalyze.py)
        r["analysis"]["sub"] = {"pct": round(float(pct), 1), "detail": detail, "at": round(time.time(), 1)}
    U.write(r)


# ------------------------------------------------------------------ 1. pick
def _req_channel(r):
    """the channel a request asks for: request.json "channel" (page: {"url", "n", "kind"} or a plain url), else its reference link"""
    c = r.get("channel")
    if isinstance(c, dict):
        return c.get("url"), c.get("n"), c.get("kind")
    if isinstance(c, str) and c.strip():
        return c.strip(), r.get("n"), r.get("kind")
    url = r.get("url") or (re.search(r"Reference link:\s*(\S+)", r.get("notes") or "") or [None, None])[1]
    return url, r.get("n"), r.get("kind")


SERIESW = set("part pt episode ep chapter vol volume season book finale conclusion continued sequel full complete documentary "
               "remastered remaster reupload re upload hd 4k new updated extended cut version edition one two three four five six".split())


def _toks(t):
    return [w for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if w not in STOPW]


def _part_toks(t):
    """the tokens inside a title's part markers ("part 2", "(1/3)", "#4", "episode iv")"""
    return {w for m in re.finditer(PART, t) for w in re.findall(r"[a-z0-9]+", m.group(0))}


def _same_series(a, b):
    """two parts of one series / a re-upload. Channels that title every video from one template ("The ENTIRE History of WW1 / of
    Vietnam Explained") are DIFFERENT videos: only titles whose differing words are part / version words, or numbers / roman
    numerals INSIDE a part marker ("Part 2", "(1/3)", "#4"), count - a number in the subject (World War 1 / 2, F-35 / F-22, 1941 /
    1944, Apollo 11 / 13) is another video. Or titles that both carry a part marker on the same subject (the words before it)."""
    ta, tb = (a or "").lower(), (b or "").lower()
    A, B = set(_toks(ta)), set(_toks(tb))
    if not A or not B:
        return False
    diff = A ^ B
    num = lambda w: w.isdigit() or bool(re.fullmatch(r"[ivx]{1,4}", w))
    if not diff:                                            # the same words: a re-upload
        return True
    if all(num(w) or w in SERIESW for w in diff):
        nums = {w for w in diff if num(w)}
        if not nums or nums <= (_part_toks(ta) | _part_toks(tb)):
            return True
    pa, pb = re.search(PART, ta), re.search(PART, tb)
    if pa and pb:
        subj = lambda t: set(_toks(re.sub(PART, " ", t))) - SERIESW          # the title without its part marker
        sa, sb = subj(ta), subj(tb)
        if {w for w in sa if num(w)} != {w for w in sb if num(w)}:            # World War 1 Part 1 / World War 2 Part 1
            return False
        ha = set(_toks(ta[:pa.start()])) - SERIESW; hb = set(_toks(tb[:pb.start()])) - SERIESW
        if ha and ha == hb:
            return True
        ca = {w for w in sa if not num(w)}; cb = {w for w in sb if not num(w)}
        if ca and cb and len(ca & cb) / min(len(ca), len(cb)) >= 0.6:
            return True
    return False


def _skip_reason(v, kind, med_dur, now):
    t = v.get("title") or ""
    if v.get("live") in LIVE:
        return "live / premiere"
    if not v.get("views"):
        return "no views yet"
    if kind == "long" and v.get("dur") and v["dur"] < 61:
        return "a short"
    if kind == "short" and v.get("dur") and v["dur"] > 180:
        return "not a short (over 3 min)"
    if re.search(TRAILER, t, re.I) and not re.search(TRAILER_EDIT, t, re.I):
        return "trailer / announcement"
    if re.search(COMPIL, t, re.I) or (kind == "long" and v.get("dur") and med_dur and v["dur"] > max(3 * med_dur, 5400)):
        return "compilation / marathon"
    if v.get("ts") and now - v["ts"] < 4 * DAY and (v.get("x") or 0) < X_FLOOR:   # (2026-11-16) growth only matters BELOW the bar:
        return "still growing (< 4 days)"                   # a 2-day-old video already at x6.8 the median is kept, whatever its age
    return None


def _norm_url(u):
    u = (u or "").strip().lower().rstrip("/")
    return re.sub(r"^(https?://)?((www|m)\.)?", "", u)


def _find_req(url, name=None):
    """the Video Reaper request already made for this channel link (a re-run after a timeout must not start a 2nd request that
    downloads the same videos again); --name asks for a new one"""
    if name or not url or not os.path.isdir(U.DIR):
        return None
    want, best = _norm_url(url), None
    for sid in os.listdir(U.DIR):
        r = _j(_home(sid, "request.json"))
        if not r:
            continue
        c = r.get("channel")
        u = c.get("url") if isinstance(c, dict) else c
        if u and _norm_url(u) == want and (best is None or r.get("created", 0) > best[0]):
            best = (r.get("created", 0), sid)
    return best[1] if best else None


def _target(ref, sid=None, name=None):
    """(request, channel ref) for a reaper id, or a link / handle (+ --id of an existing request, else a new request later)"""
    if os.path.exists(_home(ref, "request.json")):
        r = U.read(ref)
        url, _, _ = _req_channel(r)
        if not url:
            sys.exit(f"request {ref} has no channel link (request.json \"channel\" or a reference link)")
        return r, url
    if sid:
        if not os.path.exists(_home(sid, "request.json")):
            sys.exit(f"no Video Reaper request {sid} (python -m app.reaper list)")
        return U.read(sid), ref
    return None, ref


CHAN_RX = r"youtube\.com/(channel/(UC[A-Za-z0-9_-]{22})|@[^/?#]+|c/[^/?#]+|user/[^/?#]+)"    # = nichefinder.channel_base
VID_RX = r"(?:v=|youtu\.be/|shorts/|live/|embed/)([A-Za-z0-9_-]{11})"                      # = nichefinder._vid


def ref_check(url):
    """(the reference as pick reads it, None) or (None, the message for the member): a YouTube channel link, @handle, channel id or one
    of its videos. Pure (no import of the Niche Finder, no call): the page's POST /api/reaper answers with the same rule at once."""
    u = (url or "").strip()
    msg = "Paste a YouTube channel link, its @handle or one of its videos"
    if re.fullmatch(r"UC[A-Za-z0-9_-]{22}", u) or re.fullmatch(r"@[\w.\-]{2,100}", u):
        return u, None
    if re.match(r"^[a-z][a-z0-9+.\-]*://", u, re.I) or re.match(r"^(www\.|m\.)?[\w\-]+(\.[\w\-]+)*\.[a-z]{2,}(/|$)", u, re.I):
        from urllib.parse import urlparse
        full = u if "://" in u else "https://" + u
        try:
            host = (urlparse(full).hostname or "").lower()
        except ValueError:
            host = ""
        if host in YT_HOSTS:
            if re.search(CHAN_RX, full) or re.search(VID_RX, full):
                return full, None
            if "list=" in full:
                return None, msg + " (a playlist link does not say which channel: paste the channel or one of its videos)"
    return None, msg


def _check_ref(url):
    """ref_check, or stop HERE, before any YouTube call (a non-YouTube page with ?v= in it once cost a watch-page request)"""
    ok, msg = ref_check(url)
    if msg:
        sys.exit(msg)
    return ok


def _ts_of(ud):
    try:
        return time.mktime(time.strptime(ud, "%Y%m%d")) if ud else None
    except ValueError:
        return None


def _known_dates(old):
    """real upload dates an earlier fetch read (picks + spare): they beat the flat list's "3 months ago" and the dateless Shorts list"""
    out = {}
    for vid, p in [(p.get("id"), p) for p in old.get("picks") or []] + list((old.get("spare") or {}).items()):
        ts = _ts_of((p.get("meta") or {}).get("upload_date"))
        if vid and ts:
            out[vid] = ts
    return out


def _dead_map(old, now):
    """videos a fetch could never get (members-only, private, removed, age-restricted): left out of every pick for 30 days"""
    return {k: v for k, v in (old.get("dead") or {}).items() if now - (v.get("at") or 0) < SPARE_DAYS * DAY}


def _seed_info(NF, c, seed):
    """what we know about the member's video: the channel lists or the Niche Finder's video cache (no call), else ONE watch page"""
    v = next((v for v in c.get("videos") or [] if v.get("id") == seed), None)
    if v and v.get("dur"):
        return dict(v)
    s = next((s for s in c.get("shorts") or [] if s.get("id") == seed), None)
    if s:
        return dict(s, in_shorts=True, dur=(NF._vcache(seed) or {}).get("dur") or 60)
    vi = NF._vcache(seed) or {}
    if not vi.get("title"):
        try:
            vi = NF.video_info(seed) or {}
        except NF.YtBlocked as e:
            sys.exit(f"[pick] {e}")
    return vi


def _row(p, i, kind, keep):
    approx = bool(p.get("ts_approx"))
    return {"n": i, "id": p["id"], "url": f"https://www.youtube.com/{'shorts/' if kind == 'short' else 'watch?v='}{p['id']}",
            "title": p.get("title"), "views": p.get("views"), "x": p.get("x"), "score": p.get("score"), "dur": p.get("dur"),
            "ts": p.get("ts"), "date": _date(p.get("ts"), approx), **({"ts_approx": True} if approx else {}),
            "age_days": p.get("age_days"), "seed": p.get("seed", False),
            "why": p.get("why"), **({k: keep[k] for k in ("refs", "meta", "fetched_by") if k in keep})}


def _tutorial(p):
    d = p.get("dur") or (p.get("meta") or {}).get("duration") or 0
    return d > 3600 and bool(re.search(TUTORIAL, p.get("title") or "", re.I))


def _move_all(sid, moves):
    """[(rel src, rel dst)] in two steps (unique temp names first), so v1 <-> v2 swaps never overwrite each other"""
    tmp = []
    for a, b in moves:
        if a == b or not os.path.exists(_home(sid, a)):
            continue
        t = _home(sid, b) + f".moving{os.getpid()}"
        os.makedirs(os.path.dirname(t), exist_ok=True)
        os.replace(_home(sid, a), t); tmp.append((t, _home(sid, b)))
    for t, b in tmp:
        os.replace(t, b)


def analysed(r):
    """the request's Channel Analyzer report exists (studio/chananalyze.py: request.json "analysis" state analyzed) - pick / fetch
    --full / --windows / --cap / analyze --force refuse it without --again (step 2 builds from what is on disk)"""
    a = (r or {}).get("analysis")
    return isinstance(a, dict) and a.get("state") == "analyzed"


def swapped_since(sid, r):
    """a `swap` made AFTER the Channel Analyzer's report: its new video still needs fetch -> analyze (the precision protocol's
    one-look rule) - the plain fetch / analyze of an analysed request are allowed then"""
    t = ((r or {}).get("analysis") or {}).get("finished") or 0
    return any((s.get("at") or 0) > t for s in (_cj(sid) or {}).get("swaps") or [])


def _analysed_refuses(sid, cmd, every=1.5):
    """(critic of V5) a PLAIN fetch / analyze of an analysed request that would download or redo work - a pick step 1 left out, a
    window that changed - refuses it: step 2 builds from what is on disk, and REPORT.json would keep the old numbers. None = it may
    run (nothing to do, --again, a swap since the report)"""
    r = _j(_home(sid, "request.json"))
    if not analysed(r) or swapped_since(sid, r):
        return None
    ch = _cj(sid) or {}
    if cmd == "fetch":
        e = estimate(sid, ch)
        if e["to_fetch"]:
            return (f"[fetch] {sid} was analysed by the Channel Analyzer (research/REPORT.md) and {e['to_fetch']} video(s) of it are not on "
                    f"this PC: step 2 builds from what is on disk - the report is what the member saw. On purpose: python -m studio."
                    f"reapchannel fetch {sid} --again (then analyze {sid} --again: the report is written again)")
        return None
    vids = [p for p in ch.get("picks") or [] if not p.get("dead") and any(os.path.exists(_home(sid, x["file"])) for x in p.get("refs") or [])]
    prev = _j(_home(sid, "research", "channel_style.json")) or {}
    now = _sig(sid, vids, every) if vids else None
    if vids and (prev.get("sig") != now or not os.path.exists(_home(sid, "research", "CHANNEL_STYLE.md"))):
        old = prev.get("sig") or {}
        if old.get("videos") == now["videos"] and old.get("every") == now["every"] and old.get("v") != now["v"]:
            return (f"[analyze] {sid} was analysed by the Channel Analyzer (research/REPORT.md) with an older analyzer (before the look "
                    f"check of 2026-11-16: its What to build may call several graphics one device). Step 2 builds from what is on disk; "
                    f"to group its graphics again (nothing downloaded, the frames are cached - about a minute): python -m studio."
                    f"reapchannel analyze {sid} --again (the report is written again)")
        return (f"[analyze] {sid} was analysed by the Channel Analyzer (research/REPORT.md): its videos or windows changed since, and a new "
                f"analysis replaces the devices the member saw. Step 2 builds from what is on disk (python -m app.reaper show {sid}); on "
                f"purpose: python -m studio.reapchannel analyze {sid} --again (the report is written again)")
    return None


def _report_again(sid):
    """an analysed request fetched / analysed again (--again, or after a swap): its Channel report follows (REPORT.json + .md)"""
    if not analysed(_j(_home(sid, "request.json"))):
        return
    try:
        from studio import chananalyze as CA
        CA.report(sid)
        print(f"[report] research/REPORT.json + REPORT.md written again for {sid} (the page shows the new numbers)")
    except Exception as e:                                  # noqa: BLE001 - the fetch / analysis itself is done
        print(f"[report] the Channel report could not be written again: {str(e)[:160]} - python -m app.reaper analyze {sid} --here --only report")


def pick(ref, n=None, kind=None, months=12, sid=None, name=None, seed_mode="keep", fresh=False, again=False):
    t0 = time.time()
    from collections import Counter
    from studio import nichefinder as NF
    r, url = _target(ref, sid, name)
    url = _check_ref(url)
    if not r and _find_req(url, name):                     # this link already has a request: the same one (its windows are reused)
        r = U.read(_find_req(url, name))
        print(f"[pick] using the request already made for this channel: {r['id']} (--name \"...\" makes a new one)")
    if r and analysed(r) and not again:                    # (V5) before any Niche Finder call: a re-pick re-ranks the videos
        sys.exit(f"[pick] {r['id']} was picked and analysed by the Channel Analyzer (research/REPORT.md): a new pick re-ranks the videos "
                 f"and redoes the analysis. Step 2 builds from what is on disk (python -m app.reaper show {r['id']}); another video in "
                 f"its place: python -m studio.reapchannel swap {r['id']} <N> \"<what differs>\"; to start over on purpose: pick "
                 f"{r['id']} --again")
    kind_cli, kind_req = kind, None                         # --kind is the operator's word; the request's kind is the page's form
    if r:
        _, rn, rk = _req_channel(r)
        n = n or rn; kind_req = rk or ("short" if r.get("format") == "short" else None)
    if int(n or 5) > N_MAX:
        print(f"[pick] --n {n} -> {N_MAX} (the most a channel run studies; past it, each video adds little the others did not show)")
    n = max(1, min(int(n or 5), N_MAX))
    seed = NF._vid(url) if not NF.channel_base(url)[0] else None
    now = time.time()
    old = (_cj(r["id"]) or {}) if r else {}
    dead = _dead_map(old, now)
    print(f"[pick] reading the channel of {url} (cached 3 days: Niche Finder) ...", flush=True)
    try:
        c = NF.fetch_channel(url, fresh=fresh)
    except NF.YtBlocked as e:
        sys.exit(f"[pick] {e}")
    if not c.get("name") and not c.get("videos") and not c.get("shorts"):
        sys.exit("Could not find that channel - deleted, private or a mistyped link")
    m = NF.metrics(c, max_age_months=months)               # sets v["x"] (x the channel's median of its recent 30 settled uploads)
    sinfo = _seed_info(NF, c, seed) if seed else None
    KW = {"short": "Shorts", "long": "long videos"}
    seed_kind = None
    if sinfo and ("/shorts/" in url or sinfo.get("in_shorts") or sinfo.get("dur")):   # the member's video says which (a 2 h video
        seed_kind = "short" if "/shorts/" in url or sinfo.get("in_shorts") or NF._video_mode(sinfo, url) == "shorts" else "long"  # of a
    if kind_cli:                                            # Shorts channel is LONG)
        kind = kind_cli
    elif seed_kind:
        kind = seed_kind
        if kind_req and kind_req != seed_kind:
            print(f"[pick] the video you sent is {'a Short' if seed_kind == 'short' else 'a long video'} ({_mmss(sinfo.get('dur'))}): studying the "
                  f"channel's {KW[seed_kind]}, not its {KW[kind_req]} as the request said")
    else:
        kind = kind_req or ("short" if m["kind"] == "shorts" else "long")
        if not kind_req and kind == "short":
            print("[pick] this channel posts mostly Shorts: studying its Shorts (--kind long for its long videos)")
    known = _known_dates(old)

    def pool_of(kind):
        if kind == "short":                                 # the /shorts list has no dates or lengths: the Niche Finder's video
            pool = []                                       # cache has them for the Shorts it already read (no new call)
            for s in c.get("shorts") or []:
                vi = NF._vcache(s.get("id"))
                pool.append(dict(s, dur=vi.get("dur"), ts=known.get(s.get("id")) or vi.get("ts")))
            med = m["median_short_views"]
        else:                                               # (the list's date is "3 weeks ago": approximate until a fetch reads it)
            pool = [dict(v, ts=known.get(v.get("id")) or v.get("ts"), ts_approx=not known.get(v.get("id")) and bool(v.get("ts")))
                    for v in c.get("videos") or []]
            med = m["median_views"]
        if not med:                                         # every upload is < 4 days old (a brand-new channel): all of them
            med = statistics.median([v["views"] for v in pool if v.get("views")] or [0])
        for v in pool:
            v["x"] = round(v["views"] / med, 2) if med and v.get("views") else 0
        if seed and sinfo and sinfo.get("title") and not any(v.get("id") == seed for v in pool):   # older than the list / other kind
            pool.append({"id": seed, "title": sinfo["title"], "views": sinfo.get("views") or 0, "dur": sinfo.get("dur"),
                         "ts": known.get(seed) or sinfo.get("ts"), "live": "was_live" if sinfo.get("live") is True else sinfo.get("live"),
                         "x": round((sinfo.get("views") or 0) / med, 2) if med else 0})
        return pool, med

    def choose(kind, pool, quiet=False):
        durs = [v["dur"] for v in pool if v.get("dur")]
        med_dur = statistics.median(durs) if durs else None
        cands, skipped = [], []
        for v in pool:
            why = _skip_reason(v, kind, med_dur, now)
            if v.get("id") in dead:
                why = f"{dead[v['id']].get('why', 'unavailable')} (a fetch could not get it)"
            elif why and v.get("id") == seed and seed_mode != "skip" and why not in ("live / premiere", "a short", "not a short (over 3 min)"):
                why = None                                  # the member chose this one: a new upload / a long cut still counts
            if why:
                skipped.append({"id": v["id"], "title": v.get("title"), "views": v.get("views"), "reason": why}); continue
            age_m = (now - v["ts"]) / DAY / 30.4 if v.get("ts") else None
            rec = 1.0 if age_m is None or age_m <= months else max(0.2, months / age_m)   # older than the window: weighed down
            v["age_days"] = round(age_m * 30.4) if age_m is not None else None
            v["score"] = round((v.get("x") or 0) * rec, 2); v["recency"] = round(rec, 2)
            cands.append(v)
        cands.sort(key=lambda v: -v["score"])
        picks, low = [], []
        if seed and seed_mode != "skip":
            sv = next((v for v in cands if v["id"] == seed), None)
            if sv:
                picks.append(dict(sv, seed=True, why="the video the member sent"))
            elif not quiet:
                sk = next((s for s in skipped if s["id"] == seed), None)
                why = sk["reason"] if sk else "not a " + kind + " upload of this channel"
                hint = {"a short": " - this request studies long videos: --kind short for a Shorts style",
                        "not a short (over 3 min)": " - this request studies Shorts: --kind long for a long-video style"}.get(why, "")
                print(f"[pick] the video you sent is not used: {why}{hint}")
        for v in cands:
            if len(picks) >= n:
                break
            if any(p["id"] == v["id"] for p in picks):
                continue
            if (v.get("x") or 0) < X_FLOOR:                 # under half the channel median: a flop, never padding for a big N
                low.append(v); continue
            twin = next((p for p in picks if _same_series(p.get("title"), v.get("title"))), None)
            if twin:
                skipped.append({"id": v["id"], "title": v.get("title"), "views": v.get("views"), "reason": f"same series as \"{twin['title'][:50]}\""})
                continue
            picks.append(dict(v, seed=False, why=f"x{v['x']} the channel median" + ("" if v["recency"] >= 1 else f", older (weight {v['recency']})")))
        return cands, skipped, picks, low

    pool, med = pool_of(kind)
    cands, skipped, picks, low = choose(kind, pool, quiet=not kind_cli)
    other = "long" if kind == "short" else "short"
    if not picks and (c.get("shorts") if other == "short" else c.get("videos")):
        if kind_cli:
            sys.exit((f"This channel {'only posts Shorts' if other == 'short' else 'posts no Shorts'}" if not pool else
                      f"No usable {KW[kind]} on this channel ({len(pool)} listed)") + f" - run again with --kind {other}")
        pool2, med2 = pool_of(other)                        # the page's default (long) on a Shorts channel: its Shorts, said aloud
        got = choose(other, pool2, quiet=True)
        if got[2]:
            print(f"[pick] no usable {KW[kind]} on this channel ({len(pool)} listed): studying its {KW[other]} instead"
                  + (" (the request said " + KW[kind] + ")" if kind_req else ""))
            kind, pool, med = other, pool2, med2
            cands, skipped, picks, low = got
    if not pool:
        sys.exit("This channel has no public uploads to study")
    if not picks:
        cnt = Counter(re.sub(r" as \".*| \(a fetch.*", "", x["reason"]) for x in skipped)
        sys.exit(f"no usable {kind} video on this channel ({len(pool)} listed, all skipped: "
                 + ", ".join(f"{k} x{v}" for k, v in cnt.most_common()) + ")")
    if seed and seed_mode != "skip" and not any(p.get("seed") for p in picks) and not kind_cli:
        sk = next((s for s in skipped if s["id"] == seed), None)
        print(f"[pick] the video you sent is not used: {sk['reason'] if sk else 'not a ' + kind + ' upload of this channel'}")
    durs = [v["dur"] for v in pool if v.get("dur")]
    med_dur = statistics.median(durs) if durs else None
    bench = []                                              # the next best ones: a pick a fetch cannot get is replaced from here
    for v in cands:
        if len(bench) >= 6:
            break
        if (v.get("x") or 0) < X_FLOOR:
            continue
        if any(q["id"] == v["id"] for q in picks + bench) or any(_same_series(q.get("title"), v.get("title")) for q in picks + bench):
            continue
        bench.append({k: v.get(k) for k in ("id", "title", "views", "x", "score", "dur", "ts", "age_days", "recency")})
    fewer = None
    kw = {"short": "Short", "long": "long video"}[kind] if len(picks) == 1 else KW[kind]
    if len(picks) < n and low:
        fewer = (f"only {len(picks)} {kw} beat{'s' if len(picks) == 1 else ''} half the channel median (x{X_FLOOR}) - studying "
                 f"{'it' if len(picks) == 1 else 'those'} (the next ones are its weakest: "
                 + ", ".join(f"x{v.get('x')}" for v in low[:4]) + ")")
        for v in low[:max(0, n - len(picks))]:
            skipped.append({"id": v["id"], "title": v.get("title"), "views": v.get("views"), "reason": "under half the channel median"})
    elif len(picks) < n:
        fewer = f"only {len(picks)} usable {kw} on this channel ({len(pool)} listed)"
    if fewer:
        print(f"[pick] {fewer} - the analysis runs on {'that one' if len(picks) == 1 else 'these'}"
              + ("; a style device then means 'in this video' (no cross-video check)" if len(picks) == 1 else ""))
    if not r:                                               # a link or handle on its own: a new Video Reaper request
        nm = (name or f"{c.get('name') or 'Channel'} style")[:40]
        r = U.new_request(nm, NF._handoff_niche(c["id"], c, kind=("shorts" if kind == "short" else "long")), f"Whole channel: {c.get('name')} ({c.get('url')}). Reference link: {url}", [])
        print(f"[pick] new Video Reaper request {r['id']}")
    if r.get("format") == "headcast" or r.get("headcast"):  # a Head Cast Studio style: long / short only picks the videos, it stays headcast
        r["format"] = "headcast"
    elif r.get("format") == "doc3d" or isinstance(r.get("doc3d"), dict):   # a 3D Doc Studio look (16:9 docs): stays doc3d
        r["format"] = "doc3d"
    elif r.get("format") == "stickman" or r.get("stickman"):   # (2026-11-15) a stickman look (its aspect lives in "stickman"): a Shorts
        r["format"] = "stickman"                            # channel made it "short" and it left My stickman styles
    elif kind == "short":
        r["format"] = "short"
    elif r.get("format") == "short":                        # a long-video style after all (the video sent / the channel decided)
        r.pop("format", None)
    r["channel"] = {"url": url, "n": n, "kind": kind, "picked": len(picks)}
    sid = r["id"]
    rows, spare = _place_windows(sid, old, picks, kind, n, now)
    warn = [f"v{p['n']} \"{(p.get('title') or '')[:60]}\" ({_mmss(p.get('dur'))}) looks like a software tutorial / screen recording, not an "
            "edited video - ask the member for a channel of finished videos" for p in rows if _tutorial(p)]
    undated = sum(1 for p in rows if not p.get("ts")) if kind == "short" else 0
    ch = {"id": sid, "ref": url, "kind": kind, "n": n, "months": months,
          "channel": {"id": c.get("id"), "name": c.get("name"), "url": c.get("url"), "subs": c.get("subs"), "median_views": med,
                      "median_minutes": round(med_dur / 60, 1) if med_dur else None, "uploads_listed": len(pool)},
          "picks": rows, "bench": bench, "skipped": skipped[:25], "picked": time.time(), "warnings": warn, "undated": undated,
          "spare": spare, "dead": dead, "dead_ids": sorted(dead), "fewer": fewer,
          "timing": dict(old.get("timing") or {}, pick=round(time.time() - t0, 1))}
    ch["sampling"] = sampling(len(rows)); ch["estimate"] = estimate(sid, ch)
    _save_cj(sid, ch)
    r["detail"] = f"Channel picked: {len(rows)} of {c.get('name')}'s best videos"
    r["files"] = [f for f in r.get("files") or [] if not f.startswith("refs/")] + [x["file"] for p in rows for x in p.get("refs") or []]
    U.write(r)
    print(table(ch))
    for w in warn:
        print(f"[pick] WARNING: {w}")
    if undated:
        print(f"[pick] Shorts are ranked WITHOUT dates ({undated} of {len(rows)} picks: YouTube's Shorts list has none) - the '< 4 days old' "
              f"and --months rules cannot apply to them; fetch reads each pick's real date and flags a short that is still growing")
    print(f"\n[plan] {plan_line(ch['estimate'], _step1(sid))}")
    print(f"\nsaved {_home(sid, 'channel.json')}  ({time.time() - t0:.0f} s)\nnext: python -m studio.reapchannel fetch {sid}")
    return ch


def _place_windows(sid, old, picks, kind, n, now):
    """the windows of a (re-)pick: kept picks follow their new rank, dropped ones wait in refs/spare/ (30 days), returning ones come
    back from it, leftovers (half downloads) go -> (rows through _row, spare). pick()'s own step, shared with pick_videos (2026-11-23)"""
    spare = {}
    for vid, s in (old.get("spare") or {}).items():
        if now - (s.get("at") or 0) > SPARE_DAYS * DAY:
            for x in s.get("refs") or []:
                try:
                    os.remove(_home(sid, x["file"]))
                except OSError:
                    pass
        else:
            spare[vid] = s
    oldrefs = {p["id"]: p for p in old.get("picks") or []}
    new_ids = {p["id"] for p in picks}
    moves, rows = [], []
    for vid, op in oldrefs.items():
        if vid in new_ids:
            continue
        refs2 = []
        for x in op.get("refs") or []:
            if os.path.exists(_home(sid, x["file"])):
                new = f"refs/spare/{vid}_{x['w']}{os.path.splitext(x['file'])[1]}"
                moves.append((x["file"], new)); refs2.append(dict(x, file=new))
        if refs2:
            spare[vid] = dict({k: op[k] for k in ("title", "meta", "fetched_by", "dur") if k in op}, refs=refs2, at=now)
            print(f"[pick] \"{(op.get('title') or vid)[:50]}\" left the top {n}: its windows wait in refs/spare/ ({SPARE_DAYS} days)")
    for i, p in enumerate(picks, 1):
        keep = dict(oldrefs.get(p["id"]) or {})
        if not keep.get("refs") and p["id"] in spare:       # back in the top N: no new download
            s = spare.pop(p["id"])
            keep = dict({k: s[k] for k in ("meta", "fetched_by") if k in s}, refs=s["refs"])
            print(f"[pick] v{i} \"{(p.get('title') or '')[:50]}\" is back: its windows come back from refs/spare/")
        if keep.get("refs"):                                # its windows follow it to its new rank (v<old>_ -> v<new>_)
            refs2 = []
            for x in keep["refs"]:
                new = f"refs/v{i}_{x['w']}{os.path.splitext(x['file'])[1]}"
                moves.append((x["file"], new)); refs2.append(dict(x, file=new))
            keep["refs"] = refs2
        ts = _ts_of((keep.get("meta") or {}).get("upload_date"))
        if ts:                                              # the real date read by an earlier fetch beats the flat list's "3 months ago"
            p = dict(p, ts=ts, ts_approx=False)
        rows.append(_row(p, i, kind, keep))
    _move_all(sid, moves)
    used = {x["file"] for p in rows for x in p.get("refs") or []} | {x["file"] for s in spare.values() for x in s.get("refs") or []}
    for f in glob.glob(_home(sid, "refs", "v*_*")) + glob.glob(_home(sid, "refs", "spare", "*")):   # leftovers (half downloads)
        rel = os.path.relpath(f, _home(sid)).replace("\\", "/")
        if rel not in used and os.path.isfile(f):
            try:
                os.remove(f)
            except OSError:
                pass
    return rows, spare


def _vid_of(v):
    """a video of pick_videos: a dict with its "id", an 11-character id or a YouTube link -> the dict ({"id"} at least), or None"""
    if isinstance(v, dict):
        return dict(v) if re.fullmatch(r"[A-Za-z0-9_-]{11}", str(v.get("id") or "")) else None
    s = str(v or "").strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", s):
        return {"id": s}
    m = re.search(VID_RX, s)
    return {"id": m.group(1)} if m else None


def _known_video(vid):
    """what this PC already knows of a video without a call: another request's pick of it (its length, title, the page's meta), else
    the Niche Finder's video cache - {} when nothing (fetch reads its page then)"""
    out = {}
    try:
        for d in sorted(os.listdir(U.DIR)) if os.path.isdir(U.DIR) else []:
            q = next((q for q in (_cj(d) or {}).get("picks") or [] if isinstance(q, dict) and q.get("id") == vid), None)
            if q and (q.get("dur") or (q.get("meta") or {}).get("duration")):
                out = {"dur": q.get("dur") or (q.get("meta") or {}).get("duration"), "title": q.get("title"), "ts": q.get("ts")}
                break
    except OSError:
        pass
    if not out.get("dur"):
        try:
            from studio import nichefinder as NF
            vi = NF._vcache(vid) or {}
            if vi.get("dur"):
                out = {"dur": vi.get("dur"), "title": out.get("title") or vi.get("title"), "ts": out.get("ts") or vi.get("ts"),
                       "views": vi.get("views")}
        except Exception:                                    # noqa: BLE001
            pass
    return {k: v for k, v in out.items() if v}


def pick_videos(sid, videos, kind="long", label="", bench=()):
    """(Reaper Intelligence 2a, 2026-11-23) the winners of SEVERAL channels - a niche study's videos (studio/nichestudy.py) - into
    ONE request's channel.json, in pick()'s own schema: the rows through _row in the given order (+ each video's "cid" / "channel"),
    pick()'s spare / refs moves (_place_windows), the sampling plan + estimate; "channel" = {"id": None, "name": "<label> (N channels)",
    "url": None, "niche": True, "channels": [{"cid", "name"}]}. No Niche Finder channel read: views, x and the length come with the
    videos ([{"id", "title", "views", "x", "dur", "ts", "cid", "channel", "why"}], an id or a link); a length nothing on this PC knows
    is read by fetch from the video's page (never the whole video). bench = the next videos, in order: a pick no fetch can get is
    replaced by the next one (never retried). request.json gets "channel": {"videos", "n", "kind"}. Every other request's pick /
    fetch / analyze stays as it was."""
    t0 = time.time()
    now = time.time()
    U.read(sid)                                             # (a missing request stops here, before channel.json is written)
    old = _cj(sid) or {}
    picks, seen = [], set()
    for v in videos or []:
        p = _vid_of(v)
        if not p or p["id"] in seen:
            continue
        seen.add(p["id"])
        if not p.get("dur") or not p.get("title"):
            k = _known_video(p["id"])
            p = dict(k, **{a: b for a, b in p.items() if b not in (None, "")})
        p.setdefault("why", "a winner of the niche")
        picks.append(dict(p, seed=False))
    if not picks:
        sys.exit("[pick] no video to study (pick <id> --videos <id | link>,<id | link>...)")
    n = len(picks)
    rows, spare = _place_windows(sid, old, picks, kind, n, now)
    for row, p in zip(rows, picks):
        row.update(cid=p.get("cid"), channel=p.get("channel"))
    chans = []
    for p in picks:
        key = p.get("cid") or p.get("channel")
        if key and key not in [c.get("cid") or c.get("name") for c in chans]:
            chans.append({"cid": p.get("cid"), "name": p.get("channel")})
    nch = len(chans) or n
    durs = [p["dur"] for p in rows if p.get("dur")]
    bn = []
    for b in bench or []:
        b = _vid_of(b)
        if b and b["id"] not in seen:
            seen.add(b["id"])
            bn.append({k: b.get(k) for k in ("id", "title", "views", "x", "score", "dur", "ts", "age_days", "recency", "cid", "channel")})
    dead = _dead_map(old, now)
    ch = {"id": sid, "ref": None, "kind": kind, "n": n, "months": 12,
          "channel": {"id": None, "name": f"{label or 'Niche'} ({nch} channel{'' if nch == 1 else 's'})", "url": None, "niche": True,
                      "channels": chans, "subs": None, "median_views": None,
                      "median_minutes": round(statistics.median(durs) / 60, 1) if durs else None, "uploads_listed": n},
          "picks": rows, "bench": bn, "skipped": [], "picked": now, "warnings": [], "undated": 0, "spare": spare, "dead": dead,
          "dead_ids": sorted(dead), "fewer": None, "timing": dict(old.get("timing") or {}, pick=round(time.time() - t0, 1))}
    ch["sampling"] = sampling(len(rows)); ch["estimate"] = estimate(sid, ch)
    _save_cj(sid, ch)
    r = U.read(sid)
    r["channel"] = {"videos": [p["id"] for p in rows], "n": n, "kind": kind}
    r["files"] = [f for f in r.get("files") or [] if not f.startswith("refs/")] + [x["file"] for p in rows for x in p.get("refs") or []]
    U.write(r)
    print(table(ch))
    print(f"\n[plan] {plan_line(ch['estimate'])}")
    print(f"\nsaved {_home(sid, 'channel.json')}\nnext: python -m studio.reapchannel fetch {sid}")
    return ch


def warnings(sid):
    """what the member must hear before anything is built (a software tutorial / screen recording instead of an edited video ...):
    channel.json (pick) + research/channel_style.json (analyze)"""
    out = []
    for w in ((_cj(sid) or {}).get("warnings") or []) + ((_j(_home(sid, "research", "channel_style.json")) or {}).get("warnings") or []):
        if not any(w[:4] == o[:4] for o in out):         # one line per video (pick and analyze word it differently)
            out.append(w)
    return out


def table(ch):
    c = ch.get("channel") or {}
    mins = c.get("median_minutes")
    s = (f"{c.get('name')}  |  {_views(c.get('subs'))} subs  |  median {_views(c.get('median_views'))} views"
         + (f"  |  median length {mins} min" if mins else "")
         + f"  |  kind {ch.get('kind')}  |  {c.get('uploads_listed')} uploads read\n")
    s += f"{'#':>2}  {'x-med':>6}  {'views':>6}  {'length':>7}  {'date':10}  title\n"
    for p in ch.get("picks") or []:
        got = len(p.get("refs") or [])
        s += (f"{p['n']:>2}  {('x' + str(p.get('x'))):>6}  {_views(p.get('views')):>6}  {_mmss(p.get('dur') or (p.get('meta') or {}).get('duration')):>7}  "
              f"{p.get('date') or '?':10}  {(p.get('title') or '')[:70]}{'  [the video you sent]' if p.get('seed') else ''}"
              f"{f'  ({got} window(s) fetched)' if got else ''}"
              f"{'  [CANNOT BE FETCHED: ' + str(p.get('dead')) + ']' if p.get('dead') else ''}\n")
    sk = ch.get("skipped") or []
    if sk:
        from collections import Counter
        cnt = Counter(re.sub(r" as \".*", "", x["reason"]) for x in sk)
        s += "skipped: " + ", ".join(f"{k} x{v}" for k, v in cnt.most_common()) + "\n"
    return s.rstrip()


# ------------------------------------------------------------------ 2. fetch
def _windows(dur, spec=WINDOWS, cap=WIN_CAP):
    """[(start, end)] seconds of the source for a window spec "0-75s,40-50%,85-95%"; a % window is at most `cap` s (centred), "88-95%@25"
    at most 25 s; overlapping windows merge; None = take it all"""
    if not dur:
        return None
    out = []
    for part in (spec or WINDOWS).split(","):
        mm = re.fullmatch(r"\s*([\d.]+)\s*-\s*([\d.]+)\s*(%|s)?\s*(?:@\s*([\d.]+)\s*s?\s*)?", part)
        if not mm:
            sys.exit(f"bad window '{part}' (use e.g. 0-75s, 40-50% or 88-95%@25)")
        a, b, unit = float(mm.group(1)), float(mm.group(2)), mm.group(3) or "s"
        wcap = min(cap or 1e9, float(mm.group(4))) if mm.group(4) else cap
        if unit == "%":
            a, b = dur * a / 100, dur * b / 100
        if wcap and b - a > wcap and (unit == "%" or mm.group(4)):
            mid = (a + b) / 2; a, b = mid - wcap / 2, mid + wcap / 2
        a, b = max(0.0, min(a, dur - 2)), min(b, dur)
        if b - a >= 3:
            out.append([round(a, 1), round(b, 1)])
    out.sort()
    merged = []
    for a, b in out:
        if merged and a <= merged[-1][1] + 5:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    if not merged or sum(b - a for a, b in merged) >= dur * 0.8:
        return None
    return merged


def _ydl_opts(outtmpl, S=None):
    """the fetch session's yt-dlp options. yt-dlp rewrites its cookie file: a copy of cookies.txt of its own (studio.cookiecopy),
    kept in S["ck"] - _close(S) drops it once the session is closed (security report 1, M-04); none on a download lane with its
    own login (netproxy.apply hands yt-dlp THAT login - asked on the lane of the fetch, netproxy.light, as apply is)"""
    from studio import cookiecopy, netproxy, nichefinder as NF
    NF._ssl()
    o = {"quiet": True, "no_warnings": True, "noprogress": True, "outtmpl": {"default": outtmpl}, "merge_output_format": "mp4",
         "format": FMT, "socket_timeout": 60, "retries": 3, "fragment_retries": 3, "js_runtimes": {"node": {}}, "remote_components": ["ejs:github"],
         "overwrites": True}
    try:
        ck = None if netproxy.lane_cookies() else cookiecopy.copy(os.path.join(ROOT, "cookies.txt"), "reaper")
    except OSError:                                         # (a cookies.txt that cannot be read right now: this session goes
        ck = None                                           #  without the login, as the Niche Finder's helper did before)
    if S is not None:
        S["ck"] = ck
    if ck:
        o["cookiefile"] = ck
    return netproxy.apply(o)                                # the member's download proxy (optional)


CHUNK = 8 << 20                         # bytes per request (YouTube paces one long open request; its own player asks in ranges)


def _stop(e):
    return bool(_is_block(str(e)) or re.search(REFUSED_RX, str(e), re.I))


def _get(y, fmt, a, b, lk=None):
    """bytes a..b (inclusive) of a googlevideo stream: &range= requests of <= 8 MB (studio.ytrange, shared with studio.fetch)"""
    from studio import ytrange
    return ytrange.get(y, fmt, a, b, lk, stop=_stop)


def _index(y, fmt, lk=None):
    """a fragmented MP4 (YouTube's DASH avc1 / m4a streams): (init bytes = ftyp + moov, [(t0, t1, byte0, byte1)] per fragment) or None"""
    from studio import ytrange
    return ytrange.index(y, fmt, lk, stop=_stop)


def _dash_windows(y, info, wins, prefix, lk=None):
    """the windows of a video as byte ranges of its DASH streams (fragments start on key frames, so nothing is re-encoded) ->
    <prefix>_w<K>.mp4 + [(real start, real end)]; None when the streams are not fragmented MP4 (then ffmpeg sections are used)"""
    fmts = info.get("requested_formats") or [info]
    if not fmts or any(f.get("protocol") not in ("https", "http") or f.get("ext") not in ("mp4", "m4a") or not f.get("url") for f in fmts):
        return None
    idx = [_index(y, f, lk) for f in fmts]
    if any(x is None for x in idx):
        return None
    real = []
    for k, (a, b) in enumerate(wins, 1):
        parts, va, vb = [], None, None
        for f, (init, segs) in zip(fmts, idx):
            if va is not None:                               # audio: cover the video's real span
                a2, b2 = va, vb
            else:
                a2, b2 = a, b
            sel = [s for s in segs if s[1] > a2 and s[0] < b2] or segs[-1:]
            from studio import ytrange                       # run by run: a nested index box between two parts is never copied,
            data = ytrange.fragments(y, f, sel, lk, stop=_stop)   # each run checked to be whole fragments (2026-11-22)
            tmp = f"{prefix}_w{k}.{f.get('format_id')}.{f.get('ext')}"
            with open(tmp, "wb") as fh:
                fh.write(init); fh.write(data)
            parts.append((tmp, f.get("vcodec") not in (None, "none"), sel[0][0]))
            if va is None and parts[-1][1]:
                va, vb = sel[0][0], sel[-1][1]
        if va is None:
            va, vb = a, b
        cmd = ["ffmpeg", "-v", "error", "-y"]               # each input starts at 0 (ffmpeg's default); audio fragments start
        for tmp, isv, s0 in parts:                           # earlier than the video's key frame: cut them to it (exact for audio)
            cmd += (["-i", tmp] if isv else ["-ss", f"{max(0.0, va - s0):.3f}", "-t", f"{vb - va:.3f}", "-i", tmp])
        for j, (tmp, isv, _) in enumerate(parts):
            cmd += ["-map", f"{j}:{'v' if isv else 'a'}:0"]
        cmd += ["-c", "copy", "-movflags", "+faststart", f"{prefix}_w{k}.mp4"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        for tmp, _, _ in parts:
            try:
                os.remove(tmp)
            except OSError:
                pass
        if r.returncode or not os.path.exists(f"{prefix}_w{k}.mp4"):
            raise RuntimeError("mux failed: " + r.stderr[-200:])
        real.append((va, vb))
    return real


def meta_of(info):
    """what a pick keeps of the page yt-dlp read (fetch; app.reaper own's vet keeps the same for the video sent): channel.json
    picks[].meta"""
    info = info or {}
    return {"duration": info.get("duration"), "upload_date": info.get("upload_date"), "chapters": [
        {"t": round(c.get("start_time") or 0), "title": c.get("title")} for c in info.get("chapters") or [] if isinstance(c, dict)][:60],
        "description": (info.get("description") or "")[:1500], "tags": (info.get("tags") or [])[:30], "categories": info.get("categories"),
        "width": info.get("width"), "height": info.get("height"), "fps": info.get("fps"), "view_count": info.get("view_count")}


def _whole_here(sid, p):
    """the pick's WHOLE video already on this PC -> its path, else None: the video the member sent (app.reaper own: request.json
    "sent_video"), or a legacy one-video link request's ref/ref.mp4 of the same video - fetch then CUTS its windows (0 YouTube calls)"""
    try:
        r = U.read(sid)
    except Exception:                                       # noqa: BLE001
        return None
    sv = r.get("sent_video") or {}
    if p.get("id") and sv.get("id") == p.get("id") and sv.get("file") and os.path.isfile(_home(sid, sv["file"])):
        return _home(sid, sv["file"])
    try:
        from studio.linkdl import _ytid
        ids = {_ytid(str(u)) for u in (r.get("url"), (r.get("source") or {}).get("url")) if u}
    except Exception:                                       # noqa: BLE001
        ids = set()
    ref = _home(sid, "ref", "ref.mp4")
    if p.get("id") and p["id"] in ids and os.path.isfile(ref):
        return ref
    return None


def _whole_info(sid):
    """what the page of the whole video on this PC said (app.reaper own's vet: request.json "sent_video" "info"; a legacy link
    request: its source's length only) - the cut windows' meta"""
    try:
        r = U.read(sid)
    except Exception:                                       # noqa: BLE001
        return {}
    return (r.get("sent_video") or {}).get("info") or {"duration": (r.get("source") or {}).get("duration")}


def _cut_windows(src, wins, prefix):
    """the windows [(a, b)] of a whole video on this PC -> <prefix>_w<K>.mp4, frame-exact (re-encoded with plain libx264 at <= 720p
    like a fetched window - never the hardware encoders) -> [(a, b)]"""
    real = []
    for k, (a, b) in enumerate(wins, 1):
        out = f"{prefix}_w{k}.mp4"
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", src, "-t", f"{b - a:.3f}", "-vf", "scale=-2:'min(720,ih)'",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                            "-movflags", "+faststart", out], capture_output=True, text=True)
        if r.returncode or not os.path.exists(out):
            raise RuntimeError(f"cutting window {k} from {os.path.basename(src)} failed: " + (r.stderr or "")[-200:])
        real.append((a, b))
    return real


def _have(sid, p, want, wins, reuse=False):
    """the pick's fetched files when they are what this run asks for. reuse (the sampling plan, not an explicit --windows): windows an
    earlier, BIGGER plan fetched (a re-pick with a larger N asks less of each video) or the whole video are kept - never downloaded again"""
    refs = p.get("refs") or []
    have = [x for x in refs if os.path.exists(_home(sid, x["file"]))]
    if not have:
        return None
    if [x["w"] for x in have] == want and (wins is None or [x.get("asked") for x in have] == wins):
        return have
    if reuse and wins is not None and len(have) == len(refs):
        if any(x["w"] == "full" for x in have):
            return have
        span = lambda w: sum(b - a for a, b in w)
        got = [x.get("asked") or [x.get("a", 0), x.get("b", 0)] for x in have]
        if len(got) >= len(wins) and span(got) >= span(wins) and (wins[0][0] > 0.5 or min(a for a, _ in got) <= 0.5):
            return have
    return None


def _est_bytes(info):
    """what a whole download will take (yt-dlp's sizes, else bitrate x duration)"""
    tot, dur = 0, info.get("duration") or 0
    for f in info.get("requested_formats") or [info]:
        sz = f.get("filesize") or f.get("filesize_approx")
        if not sz and f.get("tbr") and dur:
            sz = f["tbr"] * 1000 / 8 * dur
        tot += sz or 0
    return tot


def _free_spare(sid, ch, need_gb):
    """short of disk: the spare windows (videos that left the top N) go first, oldest first"""
    sp = ch.get("spare") or {}
    freed = 0
    for vid in sorted(sp, key=lambda k: sp[k].get("at") or 0):
        if _free_gb() >= need_gb:
            break
        for x in sp[vid].get("refs") or []:
            try:
                freed += os.path.getsize(_home(sid, x["file"])); os.remove(_home(sid, x["file"]))
            except OSError:
                pass
        del sp[vid]
    if freed:
        print(f"[fetch] low disk: deleted {freed / 2 ** 20:.0f} MB of spare windows (videos that left the top N)")
        _save_cj(sid, ch)


def _replace_dead(ch, i, p, why, msg, replace=True):
    """a pick no fetch can get (members-only, private, removed, age-restricted): remembered 30 days in channel.json "dead" (pick leaves it
    out) and the next best video of the bench takes its place and its number"""
    ch.setdefault("dead", {})[p["id"]] = {"why": why, "title": p.get("title"), "at": time.time(), "error": (msg or "")[:160]}
    ch["dead_ids"] = sorted(ch["dead"])
    others = [q for k, q in enumerate(ch["picks"]) if k != i]
    while replace and ch.get("bench"):
        b = ch["bench"].pop(0)
        if b["id"] in ch["dead"] or any(q["id"] == b["id"] for q in others) or any(_same_series(q.get("title"), b.get("title")) for q in others):
            continue
        new = _row(dict(b, seed=False, why=f"x{b.get('x')} the channel median (in place of \"{(p.get('title') or '')[:40]}\": {why})"),
                   p["n"], ch.get("kind"), {})
        ch["picks"][i] = new
        return new
    ch["picks"][i] = dict(p, dead=why, error=(msg or "")[:200])
    return None


def swap(sid, n, why=""):
    """python -m studio.reapchannel swap <id> <N> "<what differs>": a studied video in ANOTHER look than the rest (an older template,
    another format - CHANNEL_STYLE.md or the reap's BREAKDOWN.md says so) leaves the request; the bench's next video takes its place
    and its number, like a pick no fetch can get (2026-11-14: a member's reap kept a video in the channel's old look and studied it
    as part of the style). Never the video the member sent: its look is the one to copy. Its windows wait in refs/spare/ (30 days),
    its shot study + SHOTLIST.md rows go to research/swapped/<video id>/ (the new video is studied fresh); channel.json "swaps"
    remembers it, "dead" keeps it out of a later pick. Nothing is downloaded here: fetch <id> -> analyze <id> next."""
    ch = _cj(sid)
    if not ch:
        sys.exit(f"no channel.json for {sid}: python -m studio.reapchannel pick {sid}")
    i = next((k for k, p in enumerate(ch.get("picks") or []) if p.get("n") == n and not p.get("dead")), None)
    if i is None:
        sys.exit(f"{sid} has no v{n} to swap (python -m studio.reapchannel show {sid})")
    p = ch["picks"][i]
    if p.get("seed"):
        sys.exit(f"v{n} is the video the member sent - its look is the one to copy: swap the OTHER videos instead "
                 f"(python -m studio.reapchannel swap {sid} <N> \"<what differs>\")")
    why = re.sub(r"\s+", " ", why or "").strip()[:200] or "another look than the other videos"
    moves, refs2 = [], []
    for x in p.get("refs") or []:
        if os.path.exists(_home(sid, x["file"])):
            new = f"refs/spare/{p['id']}_{x['w']}{os.path.splitext(x['file'])[1]}"
            moves.append((x["file"], new)); refs2.append(dict(x, file=new))
    _move_all(sid, moves)
    if refs2:
        ch.setdefault("spare", {})[p["id"]] = dict({k: p[k] for k in ("title", "meta", "fetched_by", "dur") if k in p}, refs=refs2,
                                                   at=time.time())
    new = _replace_dead(ch, i, p, f"a different look: {why}", "", replace=True)
    ch.setdefault("swaps", []).append({"n": n, "old": p["id"], "old_title": p.get("title"), "new": (new or {}).get("id"),
                                       "new_title": (new or {}).get("title"), "why": why, "at": time.time()})
    aside = _home(sid, "research", "swapped", p["id"])
    for d in sorted(glob.glob(_home(sid, "research", "study", f"v{n}_w*"))):    # its shot study (dirs + window cuts)
        os.makedirs(os.path.join(aside, "study"), exist_ok=True)
        os.replace(d, os.path.join(aside, "study", os.path.basename(d)))
    sl = _home(sid, "research", "SHOTLIST.md")
    if os.path.exists(sl):                                  # its SHOTLIST.md sections: the new video gets fresh '?' rows from study
        parts = re.split(r"(?m)^(?=## )", open(sl, encoding="utf-8").read())
        out_ = [x for x in parts if re.match(rf"## v{n}_w\d+\b", x)]
        if out_:
            os.makedirs(aside, exist_ok=True)
            open(os.path.join(aside, "SHOTLIST.md"), "w", encoding="utf-8").write("".join(out_))
            open(sl, "w", encoding="utf-8").write("".join(x for x in parts if x not in out_))
    _save_cj(sid, ch)
    try:                                                    # the request's file list follows (fetch keeps it the same way)
        r = U.read(sid)
        r["files"] = [f for f in r.get("files") or [] if not f.startswith("refs/")] + \
                     [x["file"] for q in ch["picks"] if not q.get("dead") for x in q.get("refs") or []]
        U.write(r)
    except Exception:                                       # noqa: BLE001
        pass
    print(f"[swap] v{n} \"{(p.get('title') or '')[:60]}\" is out ({why})"
          + (f": \"{(new.get('title') or '')[:60]}\" (x{new.get('x')}) takes its place as v{n}." if new else
             " - no other usable video left on the bench: it is simply left out.")
          + f"\n  its windows wait in refs/spare/ ({SPARE_DAYS} days); its shot study + SHOTLIST.md rows: research/swapped/{p['id']}/"
          + (f"\n  next: python -m studio.reapchannel fetch {sid} -> analyze {sid} -> python -m app.reaper study {sid} (the new v{n}, shot by "
             f"shot) -> update BREAKDOWN.md for it" if new else f"\n  next: python -m studio.reapchannel analyze {sid}"))
    return new


def _session(S, refs):
    """ONE yt-dlp session for the whole fetch run: its player code (base.js) is downloaded once, not once per video"""
    if S["y"] is None:
        import yt_dlp
        _close(S)                                           # (a session that never opened: its cookie copy goes first)
        o = _ydl_opts(os.path.join(refs, "v0_tmp.%(ext)s"), S)
        if S.get("safari"):                                 # this IP got HTTP 403 on the default player's video pieces
            o["extractor_args"] = {"youtube": {"player_client": ["web_safari"]}}
        o["progress_hooks"] = [lambda d, S=S: S["lk"] and S["lk"].touch()]
        S["y"] = yt_dlp.YoutubeDL(o).__enter__()
    return S["y"]


def _close(S):
    """the fetch session ends: the YoutubeDL is closed (its cookie jar written back into the copy), THEN its cookies.txt copy goes
    (studio.cookiecopy - security report 1, M-04)"""
    y, S["y"] = S.get("y"), None
    if y is not None:
        try:
            y.__exit__(None, None, None)
        except Exception:                                   # noqa: BLE001
            pass
    from studio import cookiecopy
    cookiecopy.drop(S.pop("ck", None))


def _store(sid, ch, p, refs, n, want, wins, real, how, held, info, t1, young):
    """a pick's files are on disk (downloaded, or cut from the whole video on this PC): its refs / meta / date in channel.json"""
    got = []
    for k, w in enumerate(want, 1):
        f = os.path.join(refs, f"v{n}_{w}.mp4")
        if not os.path.exists(f):
            alt = sorted(glob.glob(os.path.join(refs, f"v{n}_{w}.*")))
            alt = [x for x in alt if x.lower().endswith((".mp4", ".mkv", ".webm"))]
            if alt:
                f = alt[0]
        if os.path.exists(f):
            a, b = (real[k - 1] if real else (0.0, info.get("duration") or p.get("dur")))
            got.append({"file": os.path.relpath(f, _home(sid)).replace("\\", "/"), "w": w, "a": round(a, 2), "b": round(b or 0, 2),
                        "asked": wins[k - 1] if wins else None, "dur": round(_dur(f), 2), "mb": round(os.path.getsize(f) / 2 ** 20, 1)})
    p["refs"] = got
    p["fetched_by"] = how
    p["lock_s"] = round(held[1] - held[0], 1) if held[0] and held[1] else None
    p.pop("ts_approx", None)
    p.pop("error", None)
    if not got:
        p["error"] = "no file came back" + (" (bigger than the free disk allows)" if wins is None else "")
    p["meta"] = meta_of(info)
    if not p.get("dur") and info.get("duration"):
        p["dur"] = info["duration"]
    ts = _ts_of(info.get("upload_date"))               # the real date (flat lists say "3 months ago", Shorts lists nothing)
    if ts:
        p["ts"] = ts; p["date"] = _date(ts)
        if time.time() - ts < 4 * DAY:
            young.append(p)
    _save_cj(sid, ch)
    print(f"[fetch] v{n}: {len(got)} file(s), {sum(x['mb'] for x in got):.0f} MB, {time.time() - t1:.0f} s "
          + (f"({p['lock_s']} s holding the YouTube lock, {how})" if p.get("lock_s") is not None else f"(no YouTube call: {how})"), flush=True)
    _progress(sid, 5 + 10 * n / max(1, len(ch["picks"])), f"Downloading the channel's videos ({n}/{len(ch['picks'])})")


def fetch(sid, full=False, spec=None, cap=None, only=None):
    """the whole fetch on ONE download lane (studio.netproxy.light: a free proxy lane when the member has proxies, with that lane's
    own YouTube login - never the home cookies.txt through a proxy; no proxies = the home connection as before). Never a lane that
    rests after a YouTube bot check (studio.nichefinder.lane_free - GitHub issue #14: the other lanes go on)"""
    from studio import netproxy
    from studio import nichefinder as NF
    with netproxy.light("Video Reaper channel fetch", wait=60, pick=NF.lane_free):
        return _fetch(sid, full, spec, cap, only)


def _fetch(sid, full=False, spec=None, cap=None, only=None):
    """spec / cap None = the sampling plan for this many videos (sampling()); an explicit --windows / --cap asks exactly that"""
    t0 = time.time()
    ch = _cj(sid)
    if not ch:
        sys.exit(f"no channel.json for {sid}: python -m studio.reapchannel pick {sid}")
    from studio import nichefinder as NF
    from studio.ytlock import YtLock
    plan = sampling(len(ch.get("picks") or []) or ch.get("n"))
    reuse = spec is None and cap is None                    # the plan: windows a bigger plan fetched before are kept
    if not full:
        e = estimate(sid, ch, spec, cap, reuse, only)
        print(f"[fetch] plan: {plan_line(e, _step1(sid))}", flush=True)
    cap = cap or plan["cap"]
    refs = _home(sid, "refs"); os.makedirs(refs, exist_ok=True)
    S = {"y": None, "lk": None}
    swaps, fails, young = 0, 0, []
    max_swaps = max(3, len(ch["picks"]) // 5)               # dead picks replaced from the bench (30 picks: up to 6)
    i = 0
    try:
        while i < len(ch["picks"]):
            p = ch["picks"][i]; i += 1
            if (only and p["n"] not in only) or p.get("dead"):
                continue
            n = p["n"]
            whole = full or (ch.get("kind") == "short" and (p.get("dur") or 0) <= 180)     # a long video is never taken whole
            late = not whole and bool((ch.get("channel") or {}).get("niche"))   # (2a-3) a niche study's video: its windows from its
            #   page's REAL length, always - a wrong listed length of a long video downloaded it whole (its YouTube-safety lens)
            #                                               unknown length (pick_videos): its windows from its page, read below
            wins = None if whole else _windows(p.get("dur"), _spec_of(plan, n, spec), cap)
            want = ["full"] if wins is None else [f"w{k}" for k in range(1, len(wins) + 1)]
            have = _have(sid, p, want, wins, reuse)
            if have:
                more = [x["w"] for x in have] != want or (wins and [x.get("asked") for x in have] != wins)
                print(f"[fetch] v{n} already here ({len(have)} file(s){', from an earlier, bigger plan: kept' if more else ''})"); continue
            loc = _whole_here(sid, p) if wins is not None else None
            if loc:                                         # (V5) the whole video is on this PC (the video the member sent): its
                t1 = time.time()                            # windows are CUT from it - no YouTube call, no download
                for f in glob.glob(os.path.join(refs, f"v{n}_*")):
                    try:
                        os.remove(f)
                    except OSError:
                        pass
                try:
                    real = _cut_windows(loc, wins, os.path.join(refs, f"v{n}"))
                except Exception as e:                      # noqa: BLE001 - a cut that fails: the windows are downloaded instead
                    print(f"[fetch] v{n}: could not cut it from the whole video on this PC ({str(e)[:120]}) - downloading its windows")
                    loc = None
                if loc:
                    print(f"[fetch] v{n}: cut from the whole video on this PC ({len(real)} windows, 0 YouTube calls)", flush=True)
                    _store(sid, ch, p, refs, n, want, wins, real, "cut from the whole video on this PC", [None, None],
                           _whole_info(sid), t1, young)
                    continue
            free = _free_gb()
            if free < MIN_FREE_GB:
                _free_spare(sid, ch, MIN_FREE_GB); free = _free_gb()
            if free < MIN_FREE_GB:
                _save_cj(sid, ch)
                sys.exit(f"[fetch] paused: only {free:.1f} GB free on this disk (needs {MIN_FREE_GB} GB) - free some space, then run fetch again")
            try:
                NF._check_block()                           # a block another tool met in the last hour: not one request into it
            except NF.YtBlocked as e:
                _save_cj(sid, ch); sys.exit(f"[fetch] {e}")
            print(f"[fetch] v{n}: {(p.get('title') or '')[:60]}  ({('its length from its page' if late else 'whole video') if wins is None else ', '.join(f'{_mmss(a)}-{_mmss(b)}' for a, b in wins)})", flush=True)
            t1 = time.time()
            real, how, held, info = None, "whole", [None, None], {}
            try:
                with YtLock() as lk, _beat(lk):
                    held[0] = time.time()
                    NF._check_block()                       # another job may have been blocked while we waited in the queue
                    cur = next((q for q in (_cj(sid) or {}).get("picks") or [] if q.get("id") == p["id"]), None)
                    if cur and _have(sid, cur, want, wins, reuse):  # fetched by another run while we waited: nothing to download
                        ch["picks"][i - 1] = cur
                        print(f"[fetch] v{n} already here (fetched while we waited)"); continue
                    for f in glob.glob(os.path.join(refs, f"v{n}_*")):     # an earlier fetch with other windows (inside the lock)
                        try:
                            os.remove(f)
                        except OSError:
                            pass
                    S["lk"] = lk
                    y = _session(S, refs)
                    NF._wait()
                    info = y.extract_info(p["url"], download=False) or {}
                    if late:                                # (2a-3) its windows from this page - never the whole video; a Short / a
                        d_ = info.get("duration") or 0      # live is no niche study video: the next one takes its place
                        if d_ < 61 or info.get("is_live") or info.get("live_status") in LIVE:
                            why = "a live / premiere" if info.get("is_live") or info.get("live_status") in LIVE else "a short"
                            new = _replace_dead(ch, i - 1, p, why, "", replace=swaps < max_swaps)
                            swaps += 1
                            print(f"[fetch] v{n} is {why}, not a long video - " + (f"replaced by \"{(new.get('title') or '')[:60]}\""
                                                                                    if new else "left out of the analysis"))
                            i -= 1 if new else 0
                            _save_cj(sid, ch); continue
                        p["dur"], p["title"] = d_, p.get("title") or info.get("title")
                        wins = _windows(d_, _spec_of(plan, n, spec), cap)
                        want = ["full"] if wins is None else [f"w{k}" for k in range(1, len(wins) + 1)]
                    if wins is None:                        # whole video: its size is known BEFORE the download
                        est = _est_bytes(info); free = _free_gb()
                        if free - est / 2 ** 30 < MIN_FREE_GB:
                            _free_spare(sid, ch, MIN_FREE_GB + est / 2 ** 30); free = _free_gb()
                        if free - est / 2 ** 30 < MIN_FREE_GB:
                            _save_cj(sid, ch)
                            sys.exit(f"[fetch] v{n} needs ~{est / 2 ** 30:.1f} GB, only {free:.1f} GB free ({MIN_FREE_GB} GB must stay free) - free "
                                     "some space" + ("" if ch.get("kind") == "short" else ", or fetch without --full (opening / middle / ending only)"))
                        y.params["outtmpl"]["default"] = os.path.join(refs, f"v{n}_full.%(ext)s")
                        y.params["max_filesize"] = max(1, int((free - MIN_FREE_GB) * 2 ** 30))   # a size yt-dlp did not know beforehand
                        try:
                            info = y.process_ie_result(info, download=True) or info
                        finally:
                            y.params.pop("max_filesize", None)
                    else:
                        try:
                            real = None if S.get("noranges") else _dash_windows(y, info, wins, os.path.join(refs, f"v{n}"), lk)
                            how = "byte ranges"
                        except Exception as e:
                            if _is_block(str(e)) or getattr(e, "status", None) == 429 or re.search(r"\b429\b|too many", str(e), re.I):
                                raise                       # a bot block / rate limit: the ffmpeg fallback would only send more requests into it
                            if re.search(REFUSED_RX, str(e), re.I) or getattr(e, "status", None) == 403:
                                S["noranges"] = True        # only the &range= pieces are refused (403) - a member's PC, 2026-10-27: ffmpeg
                                                            # sections of the same video worked; the rest of this run skips the byte ranges
                            print(f"[fetch] v{n}: byte-range fetch failed ({str(e)[:120]}) - ffmpeg sections instead")
                            real = None
                        if real is None:                    # not a DASH mp4: ffmpeg sections of the SAME extraction (no new watch
                            how = "ffmpeg sections"         # page; slow: YouTube paces one long request ~realtime - the heartbeat
                                                            # keeps the lock fresh)
                            def ranges(info_, ydl, wins=wins):
                                for k, (a, b) in enumerate(wins, 1):
                                    yield {"start_time": a, "end_time": b, "title": f"w{k}", "index": k}
                            y.params["download_ranges"] = ranges
                            from studio import ytrange      # ffmpeg asks in 10 MB pieces (when it can): not paced like one request
                            ytrange.section_opts(y.params)
                            y.params["outtmpl"]["default"] = os.path.join(refs, f"v{n}_%(section_title)s.%(ext)s")
                            NF._wait()
                            try:
                                info = y.process_ie_result(info, download=True) or info
                            finally:
                                y.params.pop("download_ranges", None); y.params.pop("external_downloader_args", None)
                            real = wins
                    held[1] = time.time()
            except SystemExit:
                raise
            except NF.YtBlocked as e:
                _save_cj(sid, ch); sys.exit(f"[fetch] {e}")
            except Exception as e:
                msg = str(e)
                if _is_block(msg) or getattr(e, "status", None) == 429:
                    _stop_blocked(sid, ch, msg)             # blocked.json + exit: the other N-1 videos never go into the block
                if re.search(DEAD_RX, msg, re.I):
                    why = _dead_why(msg)
                    new = _replace_dead(ch, i - 1, p, why, msg, replace=swaps < max_swaps)
                    swaps += 1
                    if new:
                        print(f"[fetch] v{n} is {why} - replaced by \"{(new.get('title') or '')[:60]}\" (x{new.get('x')}), fetching it now")
                        i -= 1
                    else:
                        print(f"[fetch] v{n} is {why} - no other usable video left to replace it (it is left out of the analysis)")
                    _save_cj(sid, ch); continue
                if re.search(REFUSED_RX, msg, re.I) and "403" in msg and not S.get("safari"):
                    S["safari"] = True                      # the default player's pieces are refused on this IP: the Safari stream
                    _close(S)                               # often still works (same fix as studio/fetch.py) - one retry, same video
                    i -= 1
                    print(f"[fetch] v{n}: YouTube refused the default player's video pieces (HTTP 403) - retrying with the Safari stream")
                    continue
                fails += 1
                print(f"[fetch] v{n} failed: {msg[:200]}")
                p["error"] = msg[:200]; _save_cj(sid, ch)
                if fails >= 2:                              # twice in a row (403 / stale cookies / no formats): stop asking
                    sys.exit("[fetch] two videos in a row failed - stopped (finished videos are kept). A 403 / 'Requested format is not "
                             "available' usually means stale cookies.txt (the make-video skill's pitfalls); else try again later")
                continue
            fails = 0
            _store(sid, ch, p, refs, n, want, wins, real, how, held, info, t1, young)
    finally:
        _close(S)                                           # the session, then its cookie copy
    sync_files(sid, ch)                                     # Rona Studio's own commands (sheets / clips) find the first reference
    ch.setdefault("timing", {})["fetch"] = round(time.time() - t0, 1)
    ch["disk_mb"] = round(_du(refs) / 2 ** 20, 1)
    ch["estimate"] = estimate(sid, ch)                      # what is left: the analysis (the page computes it live too)
    _save_cj(sid, ch)
    print(table(ch))
    for p in young:
        print(f"[fetch] v{p['n']} is only {(time.time() - p['ts']) / DAY:.0f} day(s) old: its views are still growing, so its rank may be "
              f"wrong - re-pick in a few days (python -m studio.reapchannel pick {sid}; fetched windows are kept)")
    print(f"\nrefs: {refs}  ({ch['disk_mb']:.0f} MB, {time.time() - t0:.0f} s)\nnext: python -m studio.reapchannel analyze {sid}")
    return ch


# ------------------------------------------------------------------ 3. analyze
ANALYSIS_V = 6              # a channel_style.json written by another version is redone, never "already analysed" (5: text devices
PASS_V = 4                  # = letter rows that stay inside their box, background around it, ends_on; 6: the look check, MIXED
                            # groups - 2026-11-16); PASS_V: the cached decodes
GRAPHIC_P = [   # (device type, SigLIP prompt): LAYOUTS a faceless / documentary edit puts on or instead of the footage. A type is only
    # the model's label: a device is a STYLE device when the SAME LOOK (image embeddings of whole shots) comes back across videos.
    ("date card", "a date or a year written on a plain background"),
    ("character card", "a cartoon character on a plain background with a short handwritten caption"),
    ("headline over picture", "a big headline text over a picture"),
    ("title card", "a title card with big bold text on a plain background"),
    ("text on black", "white text on a black screen"),
    ("framed photos", "old photographs in frames on a dark background"),
    ("map", "a map with country names"),
    ("route map", "a map with arrows and a route line"),
    ("globe", "a 3d globe of the earth seen from space"),
    ("lower third", "a name caption box at the bottom of a video frame"),
    ("big number", "a big number on screen"),
    ("chart", "a bar chart or a line graph"),
    ("timeline", "a timeline with years along a line"),
    ("checklist", "a list of points with ticks or crosses next to the text"),
    ("crossed-out icons", "icons crossed out with red X marks"),
    ("framed inset", "a framed picture over a darkened scene"),
    ("document", "an old document or a letter"),
    ("newspaper", "an old newspaper page with headlines"),
    ("quote card", "a quote in large text with quotation marks"),
    ("portrait card", "a portrait photo in a frame with a name label"),
    ("photo collage", "a collage of several photographs on a background"),
    ("infographic", "an infographic with icons and labels"),
    ("diagram", "a labelled technical diagram"),
    ("3d render", "a 3d rendered model on a dark background"),
    ("logo card", "a logo on a plain background"),
    ("screenshot", "a screenshot of a website or an app"),
    ("end screen", "a youtube end screen with video thumbnails"),
    ("split screen", "a split screen comparing two pictures side by side"),
]
FOOTAGE_P = [   # what is the footage itself (an animated channel's drawn scenes are its footage, not a device)
    ("footage", "a photo of a real scene"), ("people", "a photo of people"), ("archive film", "a black and white film still"),
    ("landscape", "a landscape photo"), ("street", "a photo of a city street"), ("talking head", "a person talking to the camera"),
    ("aerial", "an aerial drone photo"), ("object", "a close-up photo of an object"), ("soldiers", "a photo of soldiers"),
    ("old photo", "an old historical photograph"), ("painting", "a classical oil painting"), ("vehicle", "a photo of a vehicle"),
    ("interior", "a photo of a room interior"), ("crowd", "a photo of a crowd"),
    ("illustrated scene", "a cartoon illustration of a scene with several characters"),
    ("screen recording", "a screen recording of video editing software"),
    ("screen recording", "a screenshot of a computer program interface"),
]
DRAWN_P = [("drawn", "a cartoon drawing"), ("drawn", "a hand-drawn illustration with simple characters"),
           ("photo", "a real photograph"), ("photo", "a still frame from a filmed video")]
# DRAWN / 3D ROUTING (2026-11-15, two member cases: a hand-drawn cartoon business channel and a vector explainer channel were reaped as
# catalog styles - their Claude first refused "can't copy frame for frame", then the video maker filled every scene with stock footage).
# drawn_stats() reads EVERY non-black shot (the old 'illustrated' share reads only the non-graphic ones: 5 of the studio's 12 stickman
# looks are 'graphic' in every frame, nothing was left to read) through DRAWN_P without its last prompt: "a still frame from a filmed
# video" matches ANY video frame, flat vector animation too (The Infographics Show measured mean .03 / .11 with it, .48 / .86 without).
# -> research/drawn.json, read by app.reaper show / study / drawn and app.status show. Calibrated on this PC (frame level = 8-24 frames
# of a video, shot level = analyze's shots; share = time on a drawn picture or the 'illustrated scene' label, mean = P(drawn)):
#   drawn   - the hand-drawn business channel's reap (3 videos, 211 shots): share .82 / mean .73 (per video .79-.88 / .70-.77), its
#             6 windows .42-1.00 / .47-.95 (the lowest: a sponsor's screen read); The Infographics Show (2 windows of 30 s, vector
#             animation) .42 / .48 with no character on screen, 1.00 / .86 with them; the studio's 12 stickman looks .50-1.00 / .56-1.00
#   footage - the GTA 6 channel's 2 reaps (123 + 172 shots) .04 / .07 and .02 / .05 (per video <= .08 / .11); 12 catalog previews, 3
#             Head Cast + 2 clip previews, 2 GTA windows, the 2 3D Doc looks: share <= .12, mean <= .13 (all but one .00 / <= .07)
#   the comic lore preview (commentary ON drawn works it did not draw) .88 / .72 is drawn by the numbers: the block names that exception
#   (and the video maker never asks for a commentary video or a style kept with --keep --commentary - 2026-11-15 review)
# 3D (the existing '3d render' prompt in the graphic + footage softmax, mean P) is NEVER a verdict of its own (2026-11-15 review, the
# 24-frame sample on this PC): it ranks dark filmed footage above real 3D - the Deep Wild preview (filmed sharks + glowing HUD diagrams)
# .34, its shark-in-dark-water frames .41-.55, the studio's stock b-roll .40 / .76 - while the real 3D looks measure .50 (Miniature
# History) and .07 (Case File, lamp-lit). From THREED_LOOK it only asks the agent to LOOK (3D-ANIMATED OR FILMED?): never a switch by
# itself, never a question of the video maker. Several studied videos: drawn only when EVERY one is drawn by its own numbers (2026-11-15
# review: pooled, one animated special among 3 filmed videos measured 33 % = 'drawn') - videos that disagree are a LOOK.
ROUTE_DROP = ("a still frame from a filmed video",)
DRAWN_SHARE, DRAWN_MEAN = 0.30, 0.30    # either one = a drawn channel (the drawn path: a Stickman Studio look clone)
LOOK_SHARE, LOOK_MEAN = 0.15, 0.15      # under the drawn bars, over either of these = borderline: LOOK at the sheets, never a switch
THREED_LOOK = 0.18                      # mean P('3d render') from which the agent LOOKS: 3D-animated or filmed? (never more than a look)
DRAWN_FRAMES = 24                       # drawn_check's sample of a request without a channel analysis (an upload, slider at 1)
DRAWN_V = 1                             # research/drawn.json's layout
OFF_RETRY_H = 24                        # a "the picture model does not load" marker (drawn.json "off": "load") is measured again after it
ARCHIVE = ("archive film", "old photo")
MIN_FRAMES = 2              # a device counts in a video from 2 sampled frames on (1 frame = often a wrong label)
CLUSTER_DIST = 0.30         # cosine distance (average link) between SigLIP embeddings of whole shots inside one look
MERGE_GAP = 0.5             # s: scene detections closer than this are ONE event (an animated arrow fired 22 detections in 2.4 s)
THUMB_FPS, TW, TH = 10, 32, 18   # grey thumbnails per second + their size (cut / pop-in / dim test)
BASE_SHARE, BASE_LOOKS = 0.35, 8    # a label over 35 % of the graphic frames with 8+ looks = the channel's base layer, not a device
INK_MIN, INK_MAX = 0.2, 0.9         # share of a text box that changed to the letters' colour (98 labelled events: letters 0.24-0.83)
FONT = os.path.join(ROOT, "library", "fonts", "Inter.ttf")
CARD_SAME_DE = 8.0          # (2026-11-16, the live test: #FDFDFD / #F5F5F5 / #F1F1F1 - all white paper, read through other lighting and
                            # compression - made the report ask the member "which one") card backgrounds of the videos this close
                            # (CIE76 Lab distance) are ONE colour; past it (cream vs white paper ~11, plum vs grey) they differ
HUES = [(20, "crimson / pink"), (55, "red"), (75, "orange"), (105, "yellow"), (140, "yellow-green"), (190, "green"),
        (230, "teal / cyan"), (275, "blue"), (310, "violet"), (345, "purple / magenta"), (361, "crimson / pink")]


def card_bg_differs(cb):
    """[{"lab": [L, a, b]}, ...] the card / page background of each video -> (the largest Lab distance between two, they differ):
    within CARD_SAME_DE they are ONE colour (white paper through other light and compression), never a question for the member"""
    spread = round(max((_de(a["lab"], b["lab"]) for a in cb for b in cb), default=0), 1)
    return spread, spread > CARD_SAME_DE


def _need(nv):
    """videos a look must appear in to be a STYLE device: up to 10 videos >= 3 of N or >= 60 % of N (2 -> 2, 3 -> 2, 5 -> 3, 10 -> 3);
    above, it scales: >= max(2, 30 % of N) (15 -> 5, 20 -> 6, 30 -> 9) - 3 of 30 videos is a coincidence, not the channel's style"""
    if nv <= 1:
        return 1
    return min(nv, max(min(3, math.ceil(0.6 * nv)), max(2, math.ceil(0.3 * nv))))


def _hue_name(h):
    return next(nm for b, nm in HUES if h < b)


def _stats(shots, cuts, span, pops=0, units=None):
    out = {"shots": len(shots), "cuts": cuts, "pops": pops, "span_s": round(span, 1),
           "cuts_per_min": round(cuts / span * 60, 1) if span else 0, "changes_per_min": round((cuts + pops) / span * 60, 1) if span else 0}
    if units:
        out["unit_median"] = round(statistics.median(units), 2)
    if not shots:
        return out
    s = sorted(shots); n = len(s)
    q = lambda f: s[min(n - 1, int(round(f * (n - 1))))]
    out.update(median=round(statistics.median(s), 2), mean=round(statistics.mean(s), 2), p10=round(q(0.1), 2), p90=round(q(0.9), 2),
               under2=round(sum(x < 2 for x in s) / n, 2), over8=round(sum(x > 8 for x in s) / n, 2))
    return out


def _segments(bounds, d, first_real, last_real):
    """[(t, end)] events -> the pieces between them: {a, b, edge_a, edge_b} (edge = cut off by the window, its real length unknown)"""
    out, a = [], 0.0
    pts = sorted(bounds) + [(d, d)]
    for k, (t, end) in enumerate(pts):
        if t - a > 0.04:
            out.append({"a": round(a, 2), "b": round(t, 2), "edge_a": not out and a == 0.0 and not first_real,
                        "edge_b": k == len(pts) - 1 and not last_real})
        a = max(a, end)
    return out


def _cut_kind(A, B):
    """32x18 grey thumbnails before / after a scene detection: 'pop' (something pops in or out over the SAME picture: >= half the
    cells unchanged and >= 40 % of the old content still there), 'dim' (the same picture darker / brighter: the cells keep their
    order, correlation >= 0.6, brightness x0.7 or x1.4) or 'cut' (a new picture). Measured on a drawn channel: a flag group popping in,
    a page dimming to grey and a photo panel over it were 3 of the 13 'cuts' of one window."""
    import numpy as np
    same = np.abs(A - B) <= 14
    content = np.abs(A - np.median(A)) > 24
    kept = same[content].mean() if content.sum() >= 8 else 1.0
    if same.mean() >= 0.5 and kept >= 0.4:
        return "pop"
    if A.std() > 6 and B.std() > 6:
        cc = float(np.corrcoef(A.ravel(), B.ravel())[0, 1])
        ratio = (B.mean() + 1) / (A.mean() + 1)
        if cc >= 0.6 and (ratio < 0.7 or ratio > 1.4):
            return "dim"
    return "cut"


def _events(ts, th, fps=THUMB_FPS):
    """the scene detector's times -> events: detections < 0.5 s apart are ONE event, each one a 'cut', a 'pop' or a 'dim'. + the big
    one-frame changes the detector missed (a text card cut to a page of the same colour: scene > 0.32 never fired), flagged "missed"."""
    import numpy as np
    groups = []
    for t in sorted(ts):
        if groups and t - groups[-1][1] < MERGE_GAP:
            groups[-1][1] = t; groups[-1][2] += 1
        else:
            groups.append([t, t, 1])
    out = []
    for a, b, k in groups:
        kind = "cut"
        if len(th):
            i0 = min(len(th) - 1, max(0, int(math.floor(a * fps)) - 1))
            i1 = min(len(th) - 1, int(math.ceil(b * fps)) + 3)
            kind = _cut_kind(th[i0].astype(float), th[i1].astype(float))
        out.append({"t": round(a, 2), "end": round(b, 2), "n": k, "kind": kind})
    if len(th) > 2:
        f = th.astype(float)
        d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))   # d[i]: frame i -> i + 1
        for i in range(len(d)):
            if d[i] < 20:                                   # a mean change of 20 / 255 in ONE tenth of a second: a new picture
                continue
            nb = np.concatenate([d[max(0, i - 10):i], d[i + 1:i + 11]])
            t = (i + 1) / fps
            if d[i] < 4 * (np.median(nb) if len(nb) else 0) + 2 or any(e["t"] - MERGE_GAP < t < e["end"] + MERGE_GAP for e in out):
                continue
            out.append({"t": round(t, 2), "end": round(t, 2), "n": 0, "kind": _cut_kind(f[max(0, i - 1)], f[min(len(f) - 1, i + 4)]),
                        "missed": True})
    return sorted(out, key=lambda e: e["t"])


def _window_pass(sid, p, x, every, force=False):
    """ONE decode of a reference window (cached in research/.frames/v<N>_w<K>.pass.json while the file, the video and --every stay the
    same): Rona Studio's cut detector (scene > 0.32 on a 320 px copy, as app.reaper sheets), its contact sheet
    (research/v<N>/w<K>_sheet_NN.jpg + w<K>_cuts.txt), frames every `every` s (384 px, research/.frames/v<N>_w<K>_NNNN.jpg) and
    grey thumbnails at 10 fps (research/.frames/v<N>_w<K>.thumbs, 32x18: tells cuts from pop-ins and dims)."""
    import numpy as np
    src = _home(sid, x["file"]); d = x.get("dur") or _dur(src)
    vdir = _home(sid, "research", f"v{p['n']}"); fdir = _home(sid, "research", ".frames")
    os.makedirs(vdir, exist_ok=True); os.makedirs(fdir, exist_ok=True)
    tag = f"v{p['n']}_{x['w']}"
    sheet_every = 3 if d <= 300 else 5
    st = os.stat(src)
    key = {"src": f"{p['id']}|{st.st_size}|{int(st.st_mtime)}", "every": every, "v": PASS_V}
    cache, thf = os.path.join(fdir, tag + ".pass.json"), os.path.join(fdir, tag + ".thumbs")
    c = _j(cache)
    frames = sorted(glob.glob(os.path.join(fdir, tag + "_*.jpg")))
    if (not force and c and c.get("key") == key and os.path.exists(thf) and len(frames) == c.get("nframes")
            and glob.glob(os.path.join(vdir, f"{x['w']}_sheet_*.jpg"))):
        ts, cached = c["ts"], True
    else:
        for f in glob.glob(os.path.join(vdir, f"{x['w']}_sheet_*.jpg")) + frames + [thf, cache]:
            try:
                os.remove(f)
            except OSError:
                pass
        fc = (f"[0:v]split=4[a][b][c][e];[a]scale=320:-2,select='gt(scene,{SCENE})',showinfo[ao];"
              f"[b]fps=1/{sheet_every},scale=320:-2,tile=6x9[bo];[c]fps=1/{every},scale=384:-2[co];"
              f"[e]fps={THUMB_FPS},scale={TW}:{TH}:flags=area,format=gray[eo]")
        r = subprocess.run(["ffmpeg", "-hide_banner", "-y", "-i", src, "-an", "-filter_complex", fc,
                            "-map", "[bo]", os.path.join(vdir, f"{x['w']}_sheet_%02d.jpg"),
                            "-map", "[co]", "-q:v", "4", os.path.join(fdir, tag + "_%04d.jpg"),
                            "-map", "[eo]", "-f", "rawvideo", "-pix_fmt", "gray", thf,
                            "-map", "[ao]", "-f", "null", "-"], capture_output=True, text=True)
        ts = [float(l.split("pts_time:")[1].split()[0]) for l in r.stderr.splitlines() if "pts_time:" in l and "Parsed_showinfo" in l]
        frames = sorted(glob.glob(os.path.join(fdir, tag + "_*.jpg")))
        _w(cache, {"key": key, "ts": ts, "dur": d, "nframes": len(frames)})
        cached = False
    th = np.fromfile(thf, dtype=np.uint8) if os.path.exists(thf) else np.zeros(0, np.uint8)
    th = th[:len(th) // (TW * TH) * TW * TH].reshape(-1, TH, TW)
    ev = _events(ts, th)
    nc = sum(e["kind"] == "cut" for e in ev)
    nm = sum(bool(e.get("missed")) for e in ev)
    open(os.path.join(vdir, f"{x['w']}_cuts.txt"), "w").write(
        f"window {x['w']} = source {_mmss(x['a'])}-{_mmss(x['b'])} ({d:.0f} s), {len(ts)} scene detections + {nm} missed changes = "
        f"{len(ev)} events ({nc} cuts, {len(ev) - nc} pop-ins / dims), one sheet frame every {sheet_every} s (6 per row: t = "
        f"(sheet-1)*{54 * sheet_every} + index*{sheet_every} s from the window start; source = {x['a']:.1f} s + t)\n"
        + " ".join(f"{e['t']:.1f}{'' if e['kind'] == 'cut' else ('p' if e['kind'] == 'pop' else 'd')}{'m' if e.get('missed') else ''}" for e in ev)
        + "\n(p = something pops in / out over the same picture, d = the same picture dims / brightens: not a cut; m = a big change the "
          "scene detector (scene > 0.32, as app.reaper sheets) missed)\n")
    return {"cuts": ts, "events": ev, "dur": d, "frames": frames, "thumbs": th, "cached": cached}


def _siglip():
    from studio import gate
    M = gate._load()
    if not M:
        return None, None
    return M, gate


def _embed(M, paths, bs=32):
    import numpy as np, torch
    from PIL import Image
    out = []
    for i in range(0, len(paths), bs):
        ims = [Image.open(f).convert("RGB") for f in paths[i:i + bs]]
        with torch.no_grad():
            e = M["m"].get_image_features(**M["p"](images=ims, return_tensors="pt")).float()
        out.append(torch.nn.functional.normalize(e, dim=-1).cpu().numpy())
    return np.concatenate(out) if out else np.zeros((0, 768), "float32")


def _siglip_probs(res, F, cache=None, tag="analyze"):
    """SigLIP image embeddings (cached per frame file in research/.frames/emb.npz) + the prompt embeddings (cached with them): the
    ~800 MB model is only loaded for frames or prompts it has not seen. -> (E, graphic+footage probs, drawn probs, routing drawn
    probs: _route_drawn) or (None, ...). cache: another file (drawn_check's sample keeps analyze's cache as it is - 2026-11-15)"""
    import numpy as np
    cache = cache or os.path.join(res, ".frames", "emb.npz")
    names = [os.path.basename(r["f"]) + f"@{os.path.getsize(r['f'])}" for r in F]
    prompts = [p for _, p in GRAPHIC_P] + [p for _, p in FOOTAGE_P] + [p for _, p in DRAWN_P]
    c = None
    if os.path.exists(cache):
        try:                                     # (security report 1, H-01: never unpickled - the cache holds only string + float
            with np.load(cache, allow_pickle=False) as z:    # arrays; a pickled one, a zip's planted file, is refused and rebuilt)
                c = dict(z)
        except Exception:
            c = None
    have = {str(nm): k for k, nm in enumerate(c["names"])} if c is not None and "names" in c else {}
    missing = [k for k, nm in enumerate(names) if nm not in have]
    T = scale = None
    if c is not None and "prompts" in c and [str(x) for x in c["prompts"]] == prompts:
        T, scale = c["T"], float(c["scale"])
    M = gate = None
    if missing or T is None:
        M, gate = _siglip()
        if M is None:
            return None, None, None, None
    Em = {}
    if missing:
        print(f"[{tag}] SigLIP on {len(missing)} new frame(s) ({M.get('dev', 'cpu')}) ...", flush=True)
        for k, e in zip(missing, _embed(M, [F[k]["f"] for k in missing])):
            Em[k] = e
    dim = len(next(iter(Em.values()))) if Em else (c["E"].shape[1] if c is not None and "E" in c else 768)
    E = np.zeros((len(F), dim), "float32")
    for k, nm in enumerate(names):
        E[k] = Em[k] if k in Em else c["E"][have[nm]]
    if T is None:
        T = gate._text_emb(M, prompts).cpu().numpy(); scale = float(M["m"].logit_scale.detach().exp())
    if missing or c is None or "prompts" not in c or [str(x) for x in c["prompts"]] != prompts or list(map(str, c["names"])) != names:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        np.savez(cache, E=E, names=np.array(names), T=T, prompts=np.array(prompts), scale=scale)
    lg = E @ T.T * scale
    ngf = len(GRAPHIC_P) + len(FOOTAGE_P)
    a = lg[:, :ngf] - lg[:, :ngf].max(1, keepdims=True); pa = np.exp(a); pa /= pa.sum(1, keepdims=True)
    b = lg[:, ngf:] - lg[:, ngf:].max(1, keepdims=True); pb = np.exp(b); pb /= pb.sum(1, keepdims=True)
    drawn = pb[:, [i for i, (lab, _) in enumerate(DRAWN_P) if lab == "drawn"]].sum(1)
    return E, pa, drawn, _route_drawn(lg[:, ngf:])


def _route_drawn(lgd):
    """the ROUTING drawn probability per frame (2026-11-15): DRAWN_P's logits (a frame x prompt array, as _siglip_probs has them) in
    one softmax without ROUTE_DROP - a cartoon / a hand-drawn illustration vs a real photograph"""
    import numpy as np
    keep = [i for i, (_, p) in enumerate(DRAWN_P) if p not in ROUTE_DROP]
    b = lgd[:, keep] - lgd[:, keep].max(1, keepdims=True); pb = np.exp(b); pb /= pb.sum(1, keepdims=True)
    return pb[:, [j for j, i in enumerate(keep) if DRAWN_P[i][0] == "drawn"]].sum(1)


def _pix(rgb, w=48):
    import cv2
    h = max(1, int(round(rgb.shape[0] * w / rgb.shape[1])))
    return cv2.cvtColor(cv2.resize(rgb, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2LAB).reshape(-1, 3)


def _labf(px8):
    """OpenCV 8-bit Lab -> L* a* b* floats"""
    import numpy as np
    px = np.asarray(px8, dtype="float32").reshape(-1, 3)
    return np.stack([px[:, 0] * 100 / 255, px[:, 1] - 128, px[:, 2] - 128], 1)


def _lab_hex(lab):
    import cv2, numpy as np
    px = np.clip(np.array(lab, dtype="float32").reshape(1, 1, 3), 0, 255).astype("uint8")
    r, g, b = cv2.cvtColor(px, cv2.COLOR_LAB2RGB)[0, 0]
    return f"#{int(r):02X}{int(g):02X}{int(b):02X}"


def _labf_hex(lab):
    """L* a* b* floats -> #RRGGBB"""
    return _lab_hex([lab[0] * 255 / 100, lab[1] + 128, lab[2] + 128])


def _de(a, b):
    return float(math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))))


def _light_name(lab):
    L, a, b = lab
    c = math.hypot(a, b)
    if c < 2.5:
        return "white" if L >= 97 else "light grey"
    if b > 2 and b >= abs(a):
        return "cream / warm white"
    if b < -2:
        return "cool white"
    return "off-white"


def _kmeans(px, k, seed=0):
    """[(lab centre, share)] biggest first"""
    import numpy as np
    from sklearn.cluster import KMeans
    if len(px) < k * 4:
        return []
    px = px.astype("float32")
    if len(px) > 25000:
        px = px[np.random.default_rng(seed).choice(len(px), 25000, replace=False)]
    km = KMeans(n_clusters=k, n_init=2, random_state=seed).fit(px)
    cnt = np.bincount(km.labels_, minlength=k) / len(px)
    order = np.argsort(-cnt)
    return [(km.cluster_centers_[i], float(cnt[i]), km) for i in order]


def _overlay_boxes(g, gp, gn):
    """static text / graphics laid OVER moving footage (lower thirds, labels, captions, a channel bug): edges that do not move between
    this frame and a neighbour 1.5 s away while most of the picture does (clipper.banners' idea on the whole frame) -> [(x0, y0, x1, y1)] 0-1"""
    import cv2, numpy as np
    H, W = g.shape
    e = cv2.Canny(g, 80, 200) > 0
    best = None
    for nb in (gp, gn):
        if nb is None or nb.shape != g.shape:
            continue
        d = cv2.absdiff(g, nb)
        if (d > 14).mean() < 0.35:                         # the picture itself is still (a card, a photo): nothing to tell apart
            continue
        se = ((d <= 6) & e).astype("uint8")
        best = se if best is None else (best & se)
    if best is None:
        return []
    m = cv2.morphologyEx(best, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (11, 5)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if w < W * 0.06 or h < H * 0.03 or area < 220 or h > H * 0.45 or w > W * 0.98 or w < h * 1.2:
            continue                                        # text and panels are wider than tall; specks are noise
        roi = best[y:y + h, x:x + w]
        if roi.mean() < 0.10 or roi.sum() < 60:
            continue
        nc, _, cst, _ = cv2.connectedComponentsWithStats(roi, 8)        # text = many small strokes (one or two per letter); a still
        glyphs = sum(1 for j in range(1, nc) if cst[j][4] >= 4)          # cloud / roof line / frame edge = one or two long curves
        if glyphs < max(4, 0.5 * w / max(h, 1)):
            continue
        if (y <= 1 or y + h >= H - 1) and h < 8:          # letterbox edge
            continue
        out.append((x / W, y / H, (x + w) / W, (y + h) / H))
    return out


def _glyph_boxes(m, H, W):
    """components of an edge mask that read as a line of text: wider than tall, many small strokes -> [(x, y, w, h)] pixels"""
    import cv2
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (max(9, W // 40), max(3, H // 70)))
    n, _, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_CLOSE, k), 8)
    out = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if w < W * 0.05 or h < H * 0.022 or h > H * 0.2 or w < h * 1.3 or w > W * 0.96:
            continue
        nc, _, cst, _ = cv2.connectedComponentsWithStats(m[y:y + h, x:x + w], 8)
        if sum(1 for j in range(1, nc) if cst[j][4] >= 4) < max(4, 0.6 * w / max(h, 1)):
            continue
        out.append((int(x), int(y), int(w), int(h)))
    return out


def _static_text_boxes(g):
    """lines of text on a still frame (cards, maps, labels) -> [(x, y, w, h)] pixels: where a text colour is read"""
    import cv2
    return _glyph_boxes((cv2.Canny(g, 80, 200) > 0).astype("uint8"), *g.shape)


def _ink(rgb, gray, box, changed=None):
    """the text colour inside a box: the pixels far from the box's background -> (L*a*b* median or None, 'light' | 'dark' background,
    hue name | 'white' | 'black', number of ink pixels). The background is read on a thin ring just OUTSIDE the box: big bold letters
    fill most of their box, and its own median (the letters) flipped white caps on a dark scene into 'black letters on light'."""
    import cv2, numpy as np
    x, y, w, h = box
    H, W = gray.shape
    gb = gray[y:y + h, x:x + w].astype(int)
    pad = max(2, h // 8)
    x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(W, x + w + pad), min(H, y + h + pad)
    ring = np.ones((y1 - y0, x1 - x0), bool)
    ring[y - y0:y - y0 + h, x - x0:x - x0 + w] = False
    rv = gray[y0:y1, x0:x1][ring]
    bg = float(np.median(rv)) if rv.size >= 8 else float(np.median(gb))
    m = np.abs(gb - bg) > 30
    if changed is not None:
        m &= changed[y:y + h, x:x + w]
    if m.sum() < 8:
        return None, ("light" if bg > 128 else "dark"), None, 0
    lab = _labf(cv2.cvtColor(np.ascontiguousarray(rgb[y:y + h, x:x + w]), cv2.COLOR_RGB2LAB)[m])
    C = np.hypot(lab[:, 1], lab[:, 2])
    sat = C > 22
    if sat.mean() >= 0.35:
        hh = (np.degrees(np.arctan2(lab[sat, 2], lab[sat, 1])) + 360) % 360
        names = [_hue_name(v) for v in hh]
        hue = max(set(names), key=names.count)
        keep = np.array([nm == hue for nm in names])
        col = np.median(lab[sat][keep], 0)
    else:
        col = np.median(lab, 0)
        hue = "white" if col[0] * 255 / 100 > bg else "black"
    return [round(float(v), 1) for v in col], ("light" if bg > 128 else "dark"), hue, int(m.sum())


def _glyph_row(m, h):
    """letters: >= 3 strokes of letter height (>= 40 % of the line) in the box's new edges - eyes, a mouth, a hand or snow specks give
    fewer or smaller ones"""
    import cv2
    nc, _, st, _ = cv2.connectedComponentsWithStats(m, 8)
    return sum(1 for j in range(1, nc) if st[j][4] >= 4 and st[j][3] >= 0.4 * h) >= 3


def _moves_around(d, box, share):
    """the change does not stop at the box: a character's mouth / eyes / hand moving, snow falling, a picture sliding in - the box is a
    piece of a bigger moving shape, not letters appearing on a still picture. A camera move changes the whole frame alike (the ring
    around the box no busier than the frame): kept. Measured on a drawn channel's 98 text-in events (half were such shapes)."""
    x, y, w, h = box
    H, W = d.shape
    py, px = max(3, int(h * 0.8)), max(3, int(w * 0.25))
    X0, Y0, X1, Y1 = max(0, x - px), max(0, y - py), min(W, x + w + px), min(H, y + h + py)
    inner = float(d[y:y + h, x:x + w].sum())
    ring = (float(d[Y0:Y1, X0:X1].sum()) - inner) / max(1, (X1 - X0) * (Y1 - Y0) - w * h)
    return ring > 0.45 * max(inner / max(1, w * h), 1e-3) and ring > 2.5 * max(share, 1e-3)


def _text_in(g1, g2, rgb2):
    """text that APPEARS between two frames of one shot (typed word by word, popped in, written on a map): a changed region under
    25 % of the frame whose NEW edges pass the glyph test (a row of letter-high strokes), whose change stays inside the box (not a
    moving mouth / hand / snow: _moves_around) and whose ink covers part of it -> [{box (0-1), h (share of the frame height), bg, hue,
    lab, ink}]"""
    import cv2, numpy as np
    if g1.shape != g2.shape:
        return []
    H, W = g2.shape
    d = cv2.absdiff(g1, g2) > 28
    share = d.mean()
    if share < 0.0015 or share > 0.25:
        return []
    k3, k5 = np.ones((3, 3), "uint8"), np.ones((5, 5), "uint8")
    old = cv2.dilate((cv2.Canny(g1, 80, 200) > 0).astype("uint8"), k3) > 0
    new = ((cv2.Canny(g2, 80, 200) > 0) & ~old & (cv2.dilate(d.astype("uint8"), k5) > 0)).astype("uint8")
    if new.sum() < 40:
        return []
    e2 = cv2.Canny(g2, 80, 200) > 0
    boxes = []
    for box in _glyph_boxes(new, H, W):
        x, y, w, h = box
        if new[y:y + h, x:x + w].sum() < 0.5 * max(1, e2[y:y + h, x:x + w].sum()):
            continue                                        # mostly OLD edges: a drawing that moved, not text that appeared
        if not _glyph_row(new[y:y + h, x:x + w], h) or _moves_around(d, box, share):
            continue                                        # no row of letters / a moving shape (mouth, hand, snow, a sliding picture)
        boxes.append(box)
    if boxes and callable(rgb2):                            # the colour picture is only read when there is text to colour
        rgb2 = rgb2()
    out = []
    for box in boxes:
        col, bg, hue, n = _ink(rgb2, g2, box, cv2.dilate(d.astype("uint8"), k3) > 0)
        x, y, w, h = box
        ink = n / float(w * h)
        if not hue or not INK_MIN <= ink <= INK_MAX:       # text ink covers part of its box (a filled shape covers it all; a few
            continue                                        # specks of change are not letters)
        out.append({"box": (round(x / W, 3), round(y / H, 3), round((x + w) / W, 3), round((y + h) / H, 3)), "h": round(h / H, 3),
                    "bg": bg, "hue": hue, "lab": col, "ink": round(ink, 3)})
    return out


def _zone(b):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    xs = "left" if cx < 0.36 else ("right" if cx > 0.64 else "centre")
    ys = "top" if cy < 0.2 else ("upper" if cy < 0.45 else ("middle" if cy < 0.62 else ("lower third" if cy < 0.85 else "bottom")))
    return f"{ys}, {xs}"


def _zone9(b):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    return f"{'top' if cy < 0.33 else ('bottom' if cy > 0.66 else 'middle')} {'left' if cx < 0.36 else ('right' if cx > 0.64 else 'centre')}"


def _font(sz):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(FONT, sz)
    except Exception:
        return ImageFont.load_default()


def _montage(rows, out, title, boxes=None, tile=(320, 180)):
    """rows = [(row label, [(frame path, caption, box|None)])] -> one JPEG, a row per video"""
    from PIL import Image, ImageDraw
    tw, th = tile
    cols = max(1, max(len(r[1]) for r in rows))
    W = max(980, 150 + cols * (tw + 8) + 8); H = 52 + len(rows) * (th + 34) + 6
    im = Image.new("RGB", (W, H), (16, 18, 24)); dr = ImageDraw.Draw(im)
    dr.text((12, 12), title[:150], fill=(255, 210, 63), font=_font(22))
    y = 52
    for lab, items in rows:
        dr.text((10, y + th // 2 - 18), lab[:16], fill=(240, 240, 245), font=_font(20))
        if len(lab) > 16:
            dr.text((10, y + th // 2 + 6), lab[16:34], fill=(150, 160, 180), font=_font(14))
        x = 150
        for f, cap, box in items:
            try:
                t = Image.open(f).convert("RGB")
            except Exception:
                continue
            t.thumbnail((tw, th))
            ox, oy = x + (tw - t.width) // 2, y + (th - t.height) // 2
            im.paste(t, (ox, oy))
            if box:
                dr.rectangle([ox + box[0] * t.width, oy + box[1] * t.height, ox + box[2] * t.width, oy + box[3] * t.height], outline=(255, 64, 160), width=3)
            dr.text((x + 2, y + th + 6), cap[:44], fill=(150, 160, 180), font=_font(15))
            x += tw + 8
        y += th + 34
    im.save(out, quality=86)
    return out


def _palette_png(out, rows):
    """rows = [(label, [(hex, share)])] -> palette.png (swatch widths = share, at least 26 px). A row too long for one line goes on
    in a "(continued)" line under it, every swatch whole (2026-11-10, 2 member reports: a long tail of rare accents ran past the
    1100 px edge, Pillow refused that swatch and the whole channel analysis stopped here, before CHANNEL_STYLE.md was written)"""
    from PIL import Image, ImageDraw
    W, rh = 1100, 54
    lines = []                                              # (label, [(hex, x, w)]): every swatch inside 10 .. W - 10
    for lab, sw in rows:
        x, tot, cur = 10, sum(s for _, s in sw) or 1, []
        for hx, s in sw:
            w = min(W - 20, max(26, int((W - 20) * s / tot)))
            if cur and x + w > W - 10:                      # the 26 px floors of many small shares add up past the edge
                lines.append((lab, cur)); lab, x, cur = "  (continued)", 10, []
            cur.append((hx, x, w)); x += w
        lines.append((lab, cur))
    im = Image.new("RGB", (W, 20 + len(lines) * (rh + 26)), (16, 18, 24)); dr = ImageDraw.Draw(im)
    y = 10
    for lab, sw in lines:
        dr.text((10, y), lab[:110], fill=(230, 232, 240), font=_font(16))
        for hx, x, w in sw:
            dr.rectangle([x, y + 22, x + w, y + 22 + rh - 8], fill=hx)
            dr.text((x + 4, y + 26), hx, fill=(0, 0, 0) if sum(int(hx[i:i + 2], 16) for i in (1, 3, 5)) > 380 else (255, 255, 255), font=_font(13))
        y += rh + 26
    im.save(out)
    return out


def _picture(out, draw):
    """draw() makes one picture of the analysis (a device montage, palette.png) -> None, or why it could not be drawn. A drawing
    problem never stops the analysis: CHANNEL_STYLE.md is still written and says which picture is missing (member report 2026-11-11:
    a 5-video analysis raised in its palette picture at the very end, CHANNEL_STYLE.md was never written and the reap could not go on)"""
    try:
        draw()
        return None
    except Exception as e:
        try:
            os.remove(out)                                  # a half-written file or an earlier run's picture is not this run's
        except OSError:
            pass
        why = " ".join(f"{type(e).__name__}: {e}".split())[:200]
        print(f"[analyze] {os.path.basename(out)} could not be drawn ({why}) - the analysis goes on: CHANNEL_STYLE.md is written "
              "without it and says so", flush=True)
        return why


def _sig(sid, vids, every):
    """what an analysis was made from: the same videos, files and --every = nothing to redo"""
    out = []
    for p in vids:
        fs = []
        for x in p.get("refs") or []:
            f = _home(sid, x["file"])
            if os.path.exists(f):
                st = os.stat(f); fs.append([x["file"], st.st_size, int(st.st_mtime)])
        out.append([p["n"], p["id"], fs])
    return {"v": ANALYSIS_V, "every": every, "videos": out}


def _vids_counted(js, U):
    from collections import Counter
    c = Counter()
    for j in js:
        c[U[j]["v"]] += len(U[j]["frames"])
    return sorted(v for v, n in c.items() if n >= MIN_FRAMES)


def _cat(u):
    """what a non-graphic shot shows: illustrated / screen recording / archive / real footage"""
    if (u.get("drawn") is not None and u["drawn"] >= 0.5) or u.get("foot") == "illustrated scene":
        return "illustrated"
    if u.get("foot") == "screen recording":
        return "screen recording"
    if u.get("foot") in ARCHIVE or u.get("grey"):
        return "archive"
    return "real footage"


def _composition(units):
    tot = sum(u["len"] for u in units)
    if not tot:
        return {}
    out = {}
    for u in units:
        c = _cat(u); out[c] = out.get(c, 0) + u["len"]
    return {k: round(v / tot, 2) for k, v in sorted(out.items(), key=lambda kv: -kv[1])}


# ------------------------------------------------------------------ drawn / 3D routing (2026-11-15: the bars above DRAWN_P)
def drawn_verdict(share, mean, three=None, per=None):
    """'drawn' (a 2D cartoon / vector / hand-drawn channel: the Stickman look clone), 'look' (borderline, the studied videos disagree,
    or a 3D-looking picture: the agent's eyes decide, never a switch) or 'footage' (the catalog flow, unchanged). per = each studied
    video's own verdict (2+ videos): 'drawn' only when every one is drawn (2026-11-15 review: pooled, 1 animated video of 3 was 'drawn').
    Never '3d' (2026-11-15 review: P('3d render') measures dark filmed footage above real 3D - only a LOOK can tell)"""
    drawn = share >= DRAWN_SHARE or mean >= DRAWN_MEAN
    if drawn and not (per and len(per) >= 2 and any(v != "drawn" for v in per)):
        return "drawn"
    if drawn or share >= LOOK_SHARE or mean >= LOOK_MEAN or (three is not None and three >= THREED_LOOK):
        return "look"
    return "footage"


def drawn_stats(units, key=None):
    """the routing numbers over EVERY non-black shot that has them (analyze's shots; drawn_check's frames are shots of 1 s) ->
    {"share": time on a drawn picture or the 'illustrated scene' label, "mean": P(drawn) by time, "three": P('3d render') by time,
    "verdict", "shots", "seconds"[, "per_video": each video's own numbers (key: a unit's video - analyze "v", a sample "video") - the
    verdict then asks every video to agree]}, or None when nothing was measured (no SigLIP)"""
    us = [u for u in units if u.get("ok", True) and not u.get("black") and u.get("cartoon") is not None and (u.get("len") or 0) > 0]
    tot = sum(u["len"] for u in us)
    if not us or tot <= 0:
        return None
    share = sum(u["len"] for u in us if u["cartoon"] >= 0.5 or u.get("foot") == "illustrated scene") / tot
    mean = sum(u["len"] * u["cartoon"] for u in us) / tot
    t3 = [u for u in us if u.get("p3d") is not None]
    three = sum(u["len"] * u["p3d"] for u in t3) / sum(u["len"] for u in t3) if t3 else None
    out = {"share": round(share, 3), "mean": round(mean, 3), "three": None if three is None else round(three, 3),
           "shots": len(us), "seconds": round(tot, 1)}
    if key:
        out["per_video"] = _drawn_by_video(us, key)
    out["verdict"] = route_verdict(out)
    return out


def route_verdict(d):
    """the verdict of a drawn.json dict from its own numbers - the pooled ones + each studied video's (2026-11-15 review: a saved
    measure follows today's bars, so an older file's '3d' or a pooled 'drawn' its videos disagree on is a LOOK now); a dict without
    numbers (a "no picture model" marker, a choice alone) keeps its own"""
    if not isinstance(d, dict) or d.get("share") is None:
        return (d or {}).get("verdict") if isinstance(d, dict) else None
    per = [drawn_verdict(v.get("share") or 0, v.get("mean") or 0, v.get("three")) for v in (d.get("per_video") or {}).values()
           if isinstance(v, dict) and v.get("share") is not None]
    return drawn_verdict(d["share"], d.get("mean") or 0, d.get("three"), per)


def drawn_look_why(d):
    """why a measure is a LOOK (2026-11-15 review) - 'mixed' (drawn by the pooled numbers, the studied videos disagree), 'drawn'
    (borderline drawn numbers), '3d' (only the '3d render' picture) - '' for any other verdict"""
    if route_verdict(d) != "look":
        return ""
    if (d.get("share") or 0) >= DRAWN_SHARE or (d.get("mean") or 0) >= DRAWN_MEAN:
        return "mixed"
    if (d.get("share") or 0) >= LOOK_SHARE or (d.get("mean") or 0) >= LOOK_MEAN:
        return "drawn"
    return "3d"


def drawn_per(d):
    """'v1 80 %, v2 79 %' - each studied video's drawn share (a sample: each video sampled), '' for fewer than 2"""
    pv = [(k, v) for k, v in sorted(((d or {}).get("per_video") or {}).items()) if isinstance(v, dict)]
    if len(pv) < 2:
        return ""
    an = str((d or {}).get("by") or "").startswith("analyze")
    return ", ".join(f"{'v' if an else ''}{k} {_pc(v.get('share'))}" for k, v in pv)


def _drawn_by_video(units, key):
    """per video (analyze: its number; a sample: the video its frames come from) -> {name: drawn_stats}"""
    out = {}
    for u in units:
        out.setdefault(str(u.get(key)), []).append(u)
    return {k: drawn_stats(v) for k, v in out.items()}


def _route_from_cache(sid):
    """an analysis made before 2026-11-15 (its shots carry no "cartoon"): the routing numbers from its own cache - research/.frames/
    frames.json + emb.npz keep every frame's image embedding AND every prompt's (DRAWN_P included), so no model loads -> its shots
    with "cartoon" / "p3d", or None (no analysis, another prompt list, a cache that is gone)"""
    base = _home(sid, "research", ".frames")
    fr = _j(os.path.join(base, "frames.json")) or {}
    us = fr.get("units") or []
    if not us:
        return None
    if any(u.get("cartoon") is not None for u in us):
        return us
    try:
        import numpy as np
        with np.load(os.path.join(base, "emb.npz"), allow_pickle=False) as z:   # (never unpickled: security report 1, H-01)
            c = dict(z)
    except Exception:                                       # noqa: BLE001 - no cache (or a pickled one): nothing to read
        return None
    prompts = [p for _, p in GRAPHIC_P] + [p for _, p in FOOTAGE_P] + [p for _, p in DRAWN_P]
    if "prompts" not in c or [str(x) for x in c["prompts"]] != prompts:
        return None
    at = {str(nm).rsplit("@", 1)[0]: k for k, nm in enumerate(c["names"])}       # (a frame's name, its size aside: the jpgs may be gone)
    lg = c["E"] @ c["T"].T * float(c["scale"])
    ngf = len(GRAPHIC_P) + len(FOOTAGE_P)
    a = lg[:, :ngf] - lg[:, :ngf].max(1, keepdims=True); pa = np.exp(a); pa /= pa.sum(1, keepdims=True)
    cr, i3d = _route_drawn(lg[:, ngf:]), [lab for lab, _ in GRAPHIC_P].index("3d render")
    idx = [at.get(os.path.basename(str(r.get("f") or "").replace("\\", "/"))) for r in fr.get("frames") or []]
    out = []
    for u in us:
        ks = [idx[k] for k in u.get("frames") or [] if k < len(idx) and idx[k] is not None]
        out.append(dict(u, cartoon=round(float(cr[ks].mean()), 3) if ks else None, p3d=round(float(pa[ks, i3d].mean()), 3) if ks else None))
    return out


def drawn_info(sid):
    """what is known of a request's look WITHOUT a model or a write (app.reaper show / drawn, app.status show): research/drawn.json,
    else an older analysis' own cache -> the drawn.json dict ({"verdict", "share", "mean", "three", "by", "per_video"[, "kept"]})
    or None; {"kept": ...} alone = the member chose a catalog style before anything was measured; {"verdict": None, "off": ...} = the
    picture model was off here (2026-11-15 review: the agent's eyes decide). A saved measure's verdict follows today's bars (route_verdict)"""
    d = _j(_home(sid, "research", "drawn.json")) or {}
    if d.get("share") is not None:
        return dict(d, verdict=route_verdict(d))
    us = _route_from_cache(sid)
    st = drawn_stats([u for u in us if u.get("ok") and not u.get("black")], "v") if us else None
    if st:
        st.update(by="analyze (its cache)")
        for k in ("kept", "look"):                          # (the member's choice: a catalog style / its drawn look - 2026-11-15 check)
            if d.get(k):
                st[k] = d[k]
        return st
    return d or None


def drawn_save(sid, st):
    """research/drawn.json = st, the member's earlier choice ("kept": a catalog style anyway; "look": its drawn look - 2026-11-15
    check) carried over"""
    p = _home(sid, "research", "drawn.json")
    old = _j(p) or {}
    st = dict(st, v=DRAWN_V, at=round(time.time(), 1))
    for k in ("kept", "look"):
        if old.get(k) and k not in st:
            st[k] = old[k]
    _w(p, st)
    return st


KEPT_WHY = ("member", "commentary", "filmed")   # why a catalog style stays: the member's wish / a channel commenting ON drawn works it
                                                # did not draw / the agent judged it filmed by eye (2026-11-15 review: each is said apart)


def drawn_choice(sid, kept=None, why="member", look=False):
    """the choice in research/drawn.json (app.reaper drawn): kept = "keep" / "undo" - a catalog style anyway (show and a video's
    app.status show stop offering the drawn path), why = KEPT_WHY (the video maker words its line from it, says nothing for
    "commentary" / "filmed"); look=True - the member chose the DRAWN LOOK for a finished style's videos (`drawn <style> --look`,
    2026-11-15 check: every video asked again): "look" replaces an earlier "kept" and the reverse; None - the drawn path after all
    (a switch clears an earlier choice)"""
    p = _home(sid, "research", "drawn.json")
    d = _j(p) or {}
    if look:
        d.pop("kept", None)
        d["look"] = {"by": "member", "at": round(time.time(), 1)}
    elif kept:
        d.pop("look", None)
        d["kept"] = {"by": kept, "why": why if why in KEPT_WHY else "member", "at": round(time.time(), 1)}
    elif "kept" in d or "look" in d:
        d.pop("kept", None)
        d.pop("look", None)
    else:
        return d
    _w(p, d)
    return d


OFF_WHY = {"env": "RONA_NO_GATE=1 - the picture check is switched off on this PC",
           "load": "the picture model (SigLIP / PyTorch) does not load on this PC"}


def _model_off():
    """'' when the picture model can measure here, else why not: 'env' (RONA_NO_GATE=1, the switch for a very slow PC) or 'load'
    (SigLIP / PyTorch does not load) - asked BEFORE any frame is grabbed (2026-11-15 review: every show grabbed 24 frames, 3-5 s,
    for a measure that could never come)"""
    if os.environ.get("RONA_NO_GATE"):
        return "env"
    return "" if _siglip()[0] else "load"


def _gpu_busy():
    """(2026-11-15 check of d1498e0: `show` of an upload waited behind tools/gpu_setup.py's install lock - studio.torchguard waits up
    to 20 min before the picture model loads) True while a GPU install holds that lock: the frame sample skips instead of waiting"""
    try:
        from studio import torchguard as TG
        return TG.busy()
    except Exception:                                       # noqa: BLE001 - never stops a step
        return False


def drawn_off(off, by):
    """the "no picture model" marker research/drawn.json keeps (verdict None): show tells the agent its eyes decide, nothing samples
    the request again until drawn_retry says so"""
    return {"verdict": None, "off": off, "why": OFF_WHY.get(off, off), "by": by}


def drawn_retry(d):
    """measure again after a "no picture model" marker? - 'env' once RONA_NO_GATE is off, 'load' after OFF_RETRY_H hours (a PC whose
    PyTorch was repaired since); True for anything else (2026-11-15 review)"""
    off = (d or {}).get("off")
    if off == "env":
        return not os.environ.get("RONA_NO_GATE")
    if off == "load":
        return time.time() - float((d or {}).get("at") or 0) > OFF_RETRY_H * 3600
    return True


def _drawn_sample(sid, files, n=DRAWN_FRAMES):
    """n frames spread over the videos `files` (their first / last 4 % skipped; 384 px like analyze's) -> research/.drawn/d_NN.jpg +
    research/drawn_sheet.jpg (6 a row, to LOOK at) through the same prompts (their own emb.npz: analyze's cache stays as it is)
    -> drawn_stats + "per_video" (per video: a fetched window's frames count for its video), a "no picture model" marker (drawn_off:
    RONA_NO_GATE / not installed - known before any frame is grabbed), or None (no video)"""
    import numpy as np
    from PIL import Image
    vids = [(f, _dur(f)) for f in files if os.path.isfile(f) and f.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))]
    vids = [(f, d) for f, d in vids if d > 0]
    tot = sum(d for _, d in vids)
    if not vids or tot <= 0:
        return None
    if not os.environ.get("RONA_NO_GATE") and _gpu_busy():  # (2026-11-15 check) never wait behind a GPU install: nothing is saved, so
        print("[drawn] drawn or filmed? not measured yet (the GPU install is running) - nothing saved: a later run measures it once "
              "the install ends", flush=True)              # a later study / app.status show measures it (no marker that stops it)
        return None
    off = _model_off()
    if off:
        print(f"[drawn] drawn or filmed? not measured: {OFF_WHY[off]} - the agent's eyes decide (app.reaper show says how)", flush=True)
        return drawn_off(off, "sample")
    print(f"[drawn] drawn or filmed? {n} frames of the reference through the picture model (once) ...", flush=True)
    fd = _home(sid, "research", ".drawn")
    shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd, exist_ok=True)   # (a new sample: never an old frame's cached embedding)
    F = []
    for i in range(n):
        t = tot * (0.04 + 0.92 * (i + 0.5) / n)
        for f, d in vids:
            if t < d:
                out = os.path.join(fd, f"d_{i:02d}.jpg")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-vf", "scale=384:-2", "-q:v", "4", out],
                               capture_output=True)
                if os.path.isfile(out):
                    F.append({"f": out, "src": f})
                break
            t -= d
    if not F:
        return None
    E, PR, _DR, CR = _siglip_probs(_home(sid, "research"), F, cache=os.path.join(fd, "emb.npz"), tag="drawn")
    if E is None:
        return drawn_off("load", "sample")
    ng, flabs = len(GRAPHIC_P), list(dict.fromkeys(lab for lab, _ in FOOTAGE_P))
    i3d = [lab for lab, _ in GRAPHIC_P].index("3d render")
    units = []
    for k, r in enumerate(F):
        g = np.asarray(Image.open(r["f"]).convert("L"), dtype=np.float32)
        fp = {}
        for j, (lab, _) in enumerate(FOOTAGE_P):              # one label can have several prompts: they add up (as analyze)
            fp[lab] = fp.get(lab, 0.0) + float(PR[k, ng + j])
        units.append({"len": 1.0, "ok": True, "black": bool(g.mean() < 18 and np.percentile(g, 98) < 45), "cartoon": float(CR[k]),
                      "p3d": float(PR[k, i3d]), "foot": max(flabs, key=lambda x: fp.get(x, 0.0)),   # (a window v1_w2 counts for v1)
                      "video": re.sub(r"_w\d+$", "", os.path.splitext(os.path.basename(r["src"]))[0])})
    st = drawn_stats(units, "video")
    if not st:
        return None
    st.update(by="sample", frames=len(F))
    try:                                                    # the frames on one sheet: what a borderline LOOK reads
        ims = [Image.open(r["f"]).convert("RGB") for r in F]
        w = 256; h = max(1, int(w * ims[0].height / ims[0].width))
        sheet = Image.new("RGB", (6 * w, -(-len(ims) // 6) * h), (16, 16, 16))
        for i, im in enumerate(ims):
            sheet.paste(im.resize((w, h)), ((i % 6) * w, (i // 6) * h))
        sheet.save(_home(sid, "research", "drawn_sheet.jpg"), quality=85)
    except Exception:                                       # noqa: BLE001 - a sheet that cannot be drawn never stops the measure
        pass
    return st


def drawn_check(sid, files):
    """research/drawn.json for a request without one (2026-11-15: the page's default - an upload with the slider at 1 - never runs
    analyze, so a drawn video was never measured there): an older analysis' own cache (no model), else a frame sample of `files`
    (_drawn_sample: the request's videos - an upload, a link's ref/ref.mp4, fetched windows) -> the saved dict, or None. The picture
    model off here: a marker is saved once and nothing is grabbed again until drawn_retry (2026-11-15 review)"""
    st = drawn_info(sid)
    if st and st.get("verdict"):
        if not os.path.exists(_home(sid, "research", "drawn.json")):
            st = drawn_save(sid, st)
        return st
    if st and st.get("off") and not drawn_retry(st):
        return st
    st = _drawn_sample(sid, files)
    return drawn_save(sid, st) if st else None


def _pc(x):
    return f"{int(round((x or 0) * 100))} %"


def drawn_line(sid, d):
    """the ONE line analyze / study / show print after a measure (none for footage) - never a claim the measure cannot back (2026-11-15
    review: the 3D picture also fires on dark filmed footage; the studied videos may disagree; the model may be off)"""
    d = d or {}
    v = route_verdict(d)
    if v == "drawn":
        return (f"DRAWN CHANNEL: {_pc(d['share'])} of the studied picture time is drawn (filmed channels measure under 15 %) - a cartoon / "
                f"vector / hand-drawn channel: it is rebuilt as a drawn look, never refused - python -m app.reaper show {sid} prints the "
                f"plan (python -m app.reaper drawn {sid})")
    if not v and d.get("off"):
        return (f"DRAWN OR FILMED? NOT MEASURED: {d.get('why') or OFF_WHY.get(d['off'], d['off'])} - LOOK at the sheets and decide "
                f"(python -m app.reaper show {sid} says how)")
    why = drawn_look_why(d)
    if why == "mixed":
        return (f"DRAWN OR FILMED?: {_pc(d['share'])} of the studied picture time is drawn, but the studied videos disagree "
                f"({drawn_per(d)}) - LOOK at each video's sheets and decide (python -m app.reaper show {sid})")
    if why == "3d":
        return (f"3D-ANIMATED OR FILMED?: the '3d render' picture measures {d.get('three') or 0:.2f} - it does on 3D-animated scenes and "
                f"also on dark filmed footage (deep sea, space, products) and CGI stock - LOOK at the sheets and decide (python -m app.reaper "
                f"show {sid})")
    if why:
        return (f"DRAWN OR FILMED?: {_pc(d['share'])} of the studied picture time is drawn (drawn channels measure 30 %+, filmed ones under "
                f"15 %) - LOOK at the sheets and decide (python -m app.reaper show {sid})")
    return ""


def drawn_style(sid, commentary=False):
    """(2026-11-15 review) what the VIDEO MAKER does with a member's style sid - app.status show's DRAWN STYLE block and plan_gemini's
    [plan] line read this ONE answer, so they never disagree -> (case, drawn.json dict, request.json):
      "look" - the style IS a Stickman / 3D Doc look (format stickman / doc3d): a video in it is BUILT by that engine, never planned
      "ask"  - measured drawn (every studied video), no choice saved, not a commentary video: ask the member once
      "kept" - drawn, the member chose a catalog style (--keep / --undo): made as usual with its usual sources, nothing to ask
      "chosen" - drawn, the member chose its DRAWN LOOK (`app.reaper drawn <style> --look`, 2026-11-15 check): a video in it is BUILT
               in that look, nothing to ask
      ""     - nothing to say: not a member's own reap, filmed / borderline / 3D-looking / not measured (no LOOK happened - the reap's
               agent decides those, never the video maker), judged filmed by eye or a channel commenting ON drawn works (--keep --filmed
               / --commentary), or a commentary video (its scenes are the work's own clips / panels, never a drawn look)"""
    r = _j(_home(sid, "request.json")) if sid and os.path.basename(str(sid)) == str(sid) and ":" not in str(sid) else None
    if not isinstance(r, dict) or r.get("pack"):
        return "", {}, {}
    if r.get("format") in ("stickman", "doc3d") or isinstance(r.get("stickman"), dict) or isinstance(r.get("doc3d"), dict):
        return "look", {}, r
    if r.get("format") == "headcast" or r.get("headcast"):
        return "", {}, r
    d = drawn_info(sid) or {}
    k = d.get("kept") or {}
    if d.get("verdict") != "drawn" or k.get("why") in ("commentary", "filmed") or commentary:
        return "", d, r
    if not k and isinstance(d.get("look"), dict):
        return "chosen", d, r
    return ("kept" if k else "ask"), d, r


def drawn_once(sid):
    """(2026-11-15 check of d1498e0: a FINISHED upload / one-link style was never measured - show and study skip a finished style,
    analyze never ran for it - so a video in it became stock footage with no question) the video maker's DRAWN STYLE path
    (app.status show) measures it ONCE: a member's own ready long-form catalog style that nothing measured -> drawn_check over its
    own reference videos, never blocking (a GPU install running: not measured yet, nothing saved; no picture model: the marker),
    cached in research/drawn.json. Never a pack, a look, a Head Cast / clip style, an Animation Builder style, a style the member
    already decided, nor one download_ref reopened (its research stays as `done` verified it) -> the saved dict or None"""
    r = _j(_home(sid, "request.json")) if sid and os.path.basename(str(sid)) == str(sid) and ":" not in str(sid) else None
    if (not isinstance(r, dict) or r.get("pack") or r.get("status") != "ready" or isinstance(r.get("undo"), dict) or r.get("anim_builder")
            or r.get("format") or any(r.get(k) for k in ("stickman", "doc3d", "headcast", "shortstyle"))):
        return None
    d = drawn_info(sid)
    if d and (d.get("verdict") or d.get("kept") or d.get("look") or (d.get("off") and not drawn_retry(d))):
        return None
    vids = [_home(sid, f) for f in r.get("files") or [] if str(f).lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))
            and os.path.isfile(_home(sid, f))]
    if not vids:
        return None
    try:
        return drawn_check(sid, vids)
    except Exception as e:                                  # noqa: BLE001 - a measure that fails never stops the video maker
        print(f"[drawn] not measured: {str(e)[:160]}", flush=True)
        return None


def drawn_page_why(sid):
    """(2026-11-15 check of d1498e0: Autopilot page-rendered a member's drawn catalog style into stock footage - the DRAWN STYLE
    question was only a log line nobody read) why the studio's AUTOMATIC planner (Autopilot's page render, the studio's own
    pipeline) never makes a video in the member's style sid -> one plain line for the member, else "": measured drawn and nobody
    decided (drawn_style "ask": the Claude console asks once - its drawn look, or keep it as a catalog style) or the member chose its
    drawn look ("chosen": built in it). Kept as a catalog style (--keep / --commentary / --filmed), filmed, unmeasured, built-in: ""
    (rendered as before)"""
    try:
        case, _d, r = drawn_style(sid)
    except Exception:                                       # noqa: BLE001 - never stops a page or a step
        return ""
    nm = (r or {}).get("name") or sid
    if case == "ask":
        return (f"{nm} comes from a drawn channel - stock footage would never look like it, so its videos wait for the Claude console "
                f"(say \"make my autopilot videos\"): it asks you once - make them as its drawn look, or keep {nm} as a catalog style")
    if case == "chosen":
        return (f"you chose {nm}'s drawn look - its videos are built in that look in the Claude console (say \"make my autopilot "
                "videos\"), never from stock footage")
    return ""


WIN_RX = r"(^|/)refs/v\d+_(w\d+|full)\.mp4$"    # a fetched window (a Short taken whole: v<N>_full.mp4)


def drawn_windows(sid, r=None):
    """(2026-11-15, Rona's default 4: a finished drawn style's drawn look copies the windows it has instead of downloading them again)
    the fetched windows of a member's style that are ON DISK - refs/v<N>_w<K>.mp4 / v<N>_full.mp4 its request.json lists (a style
    download_ref reopened: the files it had, which `done` puts back) -> [relative paths]"""
    r = r if isinstance(r, dict) else (_j(_home(sid, "request.json")) or {})
    u = r.get("undo") if isinstance(r.get("undo"), dict) else None
    files = (u.get("keep") or {}).get("files", r.get("files")) if u else r.get("files")
    return [f for f in files or [] if re.search(WIN_RX, str(f).replace("\\", "/")) and os.path.isfile(_home(sid, f))]


def drawn_own(sid, r=None):
    """(2026-11-15 review of 9dba3d3) the member's own video(s) of a style that are ON DISK - ref/<file> its request.json lists (an
    upload, a one-link style's video downloaded whole, a channel request's sent video; a style download_ref reopened: the files it
    had) -> [relative paths]. Without fetched windows they are its drawn look's reference: `app.reaper drawn <id>` copies them (the
    stickman / 3D look reads ref/ when refs/ is empty) - the pick of a new request downloaded the same video's windows again.
    2026-11-16 (the review of fd9c5e9), a style download_ref reopened - the video `done` puts back, as user_styles.undo does: its own
    ref/ref.mp4 waiting in ref/<user_styles.UNDO_REF> counts (named ref/ref.mp4, where done puts it), the side video on ref/ref.mp4
    of a style that had none never (done removes it). Words only there: `app.reaper drawn` copies nothing before done"""
    r = r if isinstance(r, dict) else (_j(_home(sid, "request.json")) or {})
    u = r.get("undo") if isinstance(r.get("undo"), dict) else None
    files = (u.get("keep") or {}).get("files", r.get("files")) if u else r.get("files")
    out = []
    for f in files or []:
        rel = str(f).replace("\\", "/")
        if not (rel.startswith("ref/") and rel.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))):
            continue
        at = rel
        if u and rel == "ref/ref.mp4":
            keep = u.get("keep") or {}
            if keep.get("url") and keep.get("url") == r.get("url") and os.path.isfile(_home(sid, "ref", "ref.mp4")):
                pass                                        # (its own link downloaded again: done keeps that copy)
            elif u.get("ref"):
                at = "ref/" + str(u["ref"])                 # (its own video, moved aside: done moves it back)
            elif not u.get("had_ref"):
                continue                                    # (the side video - the style had no ref/ref.mp4: done removes it)
        if os.path.isfile(_home(sid, *at.split("/"))):
            out.append(f)
    return out


def drawn_make(sid, r=None, url=None):
    """(2026-11-15, Rona's default 4) the ONE line that makes the drawn look of a FINISHED member style - app.reaper show, app.status's
    DRAWN STYLE block and plan_gemini's [plan] line all say it: its windows on disk -> `python -m app.reaper drawn <id>` (a NEW "<name>
    drawn" request made from them + its research, copied: nothing downloaded again); no windows but its own video (an upload, a
    one-link style's video downloaded whole - the 2026-11-15 review of 9dba3d3) -> the same command, that video copied as the look's
    reference, and the pick of a new request only as an option (more of the channel's videos studied); neither -> the pick of a NEW
    request from the channel, and why. A pick names a YouTube link only (ref_check - 2026-11-16, the review of fd9c5e9: V5 reaps a
    TikTok / Instagram video whole, and pick refuses that link): else the member is asked for its channel's YouTube link"""
    r = r if isinstance(r, dict) else (_j(_home(sid, "request.json")) or {})
    nm, ch = str(r.get("name") or sid)[:30], r.get("channel")
    if drawn_windows(sid, r):
        return (f"python -m app.reaper drawn {sid} (its fetched windows + research copied into a NEW request \"{nm} drawn\" - nothing "
                "downloaded again; the style stays as it is)")
    u = r.get("undo") if isinstance(r.get("undo"), dict) else None
    link = (u.get("keep") or {}).get("url") if u else r.get("url")      # (reopened by download_ref: its own link, never the side video)
    url = next((x for x in ((url if url and not str(url).startswith("<") else None), (ch.get("url") if isinstance(ch, dict) else ch),
                            link) if x and ref_check(x)[0]), None)    # (2026-11-16, the review of fd9c5e9: pick reads a YouTube link
    own = drawn_own(sid, r)                                           # only - a TikTok / Instagram style's link is never picked)
    if own:
        more = (f"python -m studio.reapchannel pick {url} --n 3 --name \"{nm} drawn\" -> python -m app.reaper drawn <new id>" if url else
                f"ask the member for its channel's YouTube link, then python -m studio.reapchannel pick <its channel link> --n 3 --name "
                f"\"{nm} drawn\" -> python -m app.reaper drawn <new id>")
        return (f"python -m app.reaper drawn {sid} (its video {', '.join(own)} + research copied into a NEW request \"{nm} drawn\" - "
                "nothing downloaded again; the style stays as it is) - only when the member wants more of the channel's videos studied, "
                f"instead: {more} (that downloads them)")
    why = ("an upload whose video is not on disk: ask the member for its channel's YouTube link" if not (ch or link) else
           "a one-video style whose video is not on disk" + ("" if url else ", from a link that is not YouTube's: ask the member for "
                                                            "its channel's YouTube link") if not ch else "its fetched windows are gone")
    return (f"no fetched windows or video on disk to copy ({why}): a NEW request from the channel's videos - python -m "
            f"studio.reapchannel pick {url or '<its channel link>'} --n 3 --name \"{nm} drawn\" -> python -m app.reaper drawn <new id>")


def _unit_device(js, U, kind):
    """shots (units) -> per video occurrences: neighbouring units of ONE shot (only pop-ins / dims between them) are one occurrence;
    hold = how long it stays (event to event), ge = a window edge cut it off (the real hold is longer)"""
    from collections import Counter
    out = {"kind": kind, "videos": {}, "units": len(js), "frames": sum(len(U[j]["frames"]) for j in js)}
    holds, pos, byv = [], Counter(), {}
    for j in sorted(js, key=lambda j: (U[j]["v"], U[j]["w"], U[j]["a"])):
        byv.setdefault(U[j]["v"], []).append(j)
    for vn, jj in byv.items():
        occ = []
        for j in jj:
            u = U[j]
            o = occ[-1] if occ else None
            if o and o["w"] == u["w"] and o["shot"] == u["shot"] and o["units"][-1] == j - 1:
                o["hold"] = round(u["b"] - o["t"], 1); o["ge"] = o["ge"] or u["edge_b"]; o["units"].append(j); o["rep"] = u["rep"]
                continue
            occ.append({"w": u["w"], "t": u["a"], "src": u["src"], "hold": round(u["b"] - u["a"], 1), "ge": bool(u["edge_a"] or u["edge_b"]),
                        "rep": u["rep"], "units": [j], "shot": u["shot"], "entry": u.get("entry")})
        for o in occ:
            holds.append(o["hold"]); pos[o["w"]] += 1
        out["videos"][vn] = {"occ": occ, "frames": sum(len(U[j]["frames"]) for j in jj)}
    strong = [vn for vn, v in out["videos"].items() if v["frames"] >= MIN_FRAMES]
    out["n_videos"] = len(strong) if strong else (1 if out["videos"] else 0)   # a lone frame in a video is not proof
    out["once_in"] = sorted(vn for vn in out["videos"] if vn not in strong) if strong else []
    out["occurrences"] = sum(len(v["occ"]) for v in out["videos"].values())
    out["hold_median_s"] = round(statistics.median(holds), 1) if holds else None
    out["hold_ge"] = sum(o["ge"] for v in out["videos"].values() for o in v["occ"])
    out["where"] = dict(pos)
    out["entries"] = dict(Counter(o["entry"] for v in out["videos"].values() for o in v["occ"] if o.get("entry")))
    return out


def _tsize(h):
    return "small" if h < 0.045 else ("medium" if h < 0.09 else "big")


def _text_device(key, byu, U):
    import numpy as np
    from collections import Counter
    bg, hue, size = key
    byv = {}
    for j, e in sorted(byu.items(), key=lambda kv: (U[kv[0]]["v"], U[kv[0]]["w"], kv[1]["t"])):
        u = U[j]
        byv.setdefault(u["v"], []).append({"w": u["w"], "t": e["t"], "src": e["src"], "hold": round(max(0.5, u["b"] - e["t"]), 1),
                                           "ge": bool(u["edge_b"]), "rep": e["k"], "box": e["box"], "units": [j], "shot": u["shot"],
                                           "lab": e["lab"], "h": e["h"]})
    vids = {vn: {"occ": occ, "frames": len(occ)} for vn, occ in byv.items()}
    occ = [o for v in vids.values() for o in v["occ"]]
    strong = [vn for vn, v in vids.items() if v["frames"] >= 2]
    labs = [o["lab"] for o in occ if o.get("lab")]
    zones = Counter(_zone9(o["box"]) for o in occ).most_common()
    zone = ", ".join(z for z, n in zones[:2] if n * 4 >= len(occ)) or zones[0][0]
    return {"kind": "text", "label": f"text: {size} {hue} letters on a {bg} background ({zone})", "videos": vids, "zones": zones,
            "n_videos": len(strong) if strong else 1, "once_in": sorted(vn for vn in vids if vn not in strong) if strong else [],
            "occurrences": len(occ), "frames": len(occ), "units": len(occ), "hold_median_s": round(statistics.median(o["hold"] for o in occ), 1),
            "hold_ge": sum(o["ge"] for o in occ), "where": dict(Counter(o["w"] for o in occ)), "labels": [],
            "size_pct": round(statistics.median(o["h"] for o in occ) * 100, 1),
            "colour": _labf_hex(np.median(np.array(labs), 0)) if labs else None, "hue": hue, "bg": bg, "zone": zone, "size": size}


# ------------------------------------------------------------------ the LOOK CHECK (2026-11-16): one graphic, or several?
# The Gaming Docs live test (5 videos, 169 graphic shots; every shot of 6 windows named by hand in the manual study): a SigLIP
# whole-shot look follows the CONTENT - one 'logo card' look held GTA logos, covers over their blur, a chapter card, a red stamp and
# an article strip (they all show GTA) and was called ONE style device; the channel's signature - article excerpts with a
# highlighter, one template in 4 videos - never shared a look (other articles) and sat under "label only". Across videos the SigLIP
# distance told the same graphic from another one no better than chance (AUC 0.53 on 2,485 labelled pairs), and so did any single
# picture measure (a content-light one - what KIND of graphic the picture model reads + where the sharp, flat, bright and text parts
# of the frame sit - AUC 0.60-0.68). So a group is called ONE graphic only when BOTH agree across its videos (LOOK_ONE and
# LOOK_SIG): the members furthest from the others leave until the rest agree (its core: >= 3 shots in >= need videos), what left is
# grouped again by label; a group in >= need videos that never agrees is a MIXED group - listed in What to build with its montage
# and about how many graphics it holds, never one device. Measured on that run (the windows' 169 graphic shots, content-light /
# SigLIP): the article excerpts' core 0.53 / 0.35 (21 shots in 3 videos, a pull quote, a mountain and a title peeled off); the
# mixed groups 0.72-1.04 / 0.23-0.51 (the 'logo card' look 0.84 / 0.23, 'text on black' 0.72 / 0.40, 'title card' 0.75 / 0.44).
LOOK_ONE = 0.55             # mean content-light distance of ONE graphic (pairs from different videos; 1.0 = a typical pair of graphics)
LOOK_SIG = 0.38             # mean SigLIP cosine distance of ONE graphic (pairs from different videos) - both must hold
LOOK_CORE = 0.6             # a peeled core keeps at least this share of its group's shots ("mostly one graphic"): a minority that
                            # agrees is no core - with enough shots some subset always passes (a 'text on black' group of logos,
                            # numbers, a chat card and a console: 8 of its 18 shots agreed, the rest were other graphics)
LOOK_STRAY = 1.25           # a member of a group that agrees still leaves it when its own mean distance to the others passes a bar
                            # by this much (a stray among near-identical cards keeps the group's mean under the bars)
LOOK_TWO = 1.25             # a group whose two halves (average link) sit this far apart (x the bars) is two graphics, whatever its mean
LOOK_SCALE = (0.6, 0.26, 1.0)    # the typical distance of each content-light part (type, layout, text + border) - the Gaming Docs
                            # medians; the other cached channels measured 0.23-0.49 / 0.27-0.31 / 1.02-1.32 (a channel of one kind of
                            # card reads closer)
TD_SCALE = (0.18, 0.23, 0.47, 0.24, 0.12, 0.09, 0.22, 0.16, 0.31, 0.16, 0.16, 0.22, 0.08, 0.26, 0.34)   # each text / border feature's spread


def _look_layout(path):
    """a frame's CONTENT-LIGHT layout -> (grid, text): grid = a 4 x 6 grid of sharpness (share of the frame's sharpest cell), edges,
    texture, brightness and colourfulness (where the sharp picture, the flat card, the bright paper and the type sit - not what they
    show); text = 15 numbers: the lines of text (how many, the tallest, the median height, their area, where), the border around the
    centre (blurred / flat / bright / colourful = the stage a card sits on, or a blurred copy of a picture), the centre, big bright or
    dark flat areas (a paper card, a black stage)"""
    import cv2, numpy as np
    from PIL import Image
    rgb = np.asarray(Image.open(path).convert("RGB"))
    g8 = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    g = g8.astype(np.float32)
    H, W = g.shape
    lap = np.abs(cv2.Laplacian(cv2.GaussianBlur(g, (3, 3), 0), cv2.CV_32F))
    ed = (cv2.Canny(g8, 60, 160) > 0).astype(np.float32)
    ch, cw = H // 4, W // 6
    cell = lambda a, f=np.mean: np.array([[f(a[i * ch:(i + 1) * ch, k * cw:(k + 1) * cw]) for k in range(6)] for i in range(4)], np.float32)
    sh = cell(lap)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    grid = np.concatenate([(sh / (sh.max() + 1e-6)).ravel(), np.clip(cell(ed) * 5, 0, 1).ravel(), np.clip(cell(g, np.std) / 64.0, 0, 1).ravel(),
                           (cell(g) / 255.0).ravel(), (cell(hsv[..., 1].astype(np.float32)) / 255.0).ravel()])
    boxes = _static_text_boxes(g8)
    hs = [b[3] / H for b in boxes]
    wts = [b[2] * b[3] for b in boxes]
    by, bx = int(H * .1), int(W * .08)
    ring = np.ones((H, W), bool); ring[by:H - by, bx:W - bx] = False
    cen = np.zeros((H, W), bool); cen[int(H * .25):int(H * .75), int(W * .25):int(W * .75)] = True
    bh, bw = H // 12, W // 16
    blk = g[:bh * 12, :bw * 16].reshape(12, bh, 16, bw)
    bstd, bmean = blk.std(axis=(1, 3)), blk.mean(axis=(1, 3))
    bring = np.ones((12, 16), bool); bring[2:10, 2:14] = False
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    chroma = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
    text = np.array([min(len(boxes), 12) / 12, max(hs, default=0) / 0.25, (statistics.median(hs) if hs else 0) / 0.1,
                     min(sum(wts) / (H * W), 0.3) / 0.3,
                     float(np.average([b[1] + b[3] / 2 for b in boxes], weights=wts) / H) if boxes else 0.5,
                     float(np.average([b[0] + b[2] / 2 for b in boxes], weights=wts) / W) if boxes else 0.5,
                     np.log1p(lap[ring].mean()) / 3, np.log1p(lap[cen].mean()) / 3, float((bstd[bring] < 3).mean()),
                     g[ring].mean() / 255, chroma[ring].mean() / 40, chroma[cen].mean() / 40,
                     float(((bmean > 200) & (bstd < 12)).mean()), float(((bmean < 45) & (bstd < 6)).mean()),
                     float(np.std(bmean[bring])) / 60], np.float32)
    return grid, text


class _LookSpace:
    """two distances between shots (units), read once per unit from its finished state (its last 2 sampled frames, as its label):
    content-light d() = (JS of the label probabilities / LOOK_SCALE[0] + the layout grid's mean |difference| / [1] + the scaled text /
    border numbers' mean |difference| / [2]) / 3 (1.0 = a typical pair of graphics), and the picture model's sig() = 1 - cosine of
    the units' mean SigLIP embeddings (UE, as the looks)"""

    def __init__(self, U, F, PR, ngf, UE):
        import numpy as np
        self.U, self.F, self.PR, self.ngf, self.UE = U, F, PR, ngf, UE
        self.P, self.L, self.T, self._d = {}, {}, {}, {}
        self.ts = np.array(TD_SCALE, np.float32)

    def _feat(self, j):
        import numpy as np
        if j not in self.P:
            u = self.U[j]
            ks = u.get("frames") or []
            late = [k for k in ks if self.F[k]["t"] <= u["b"] - 0.3] or ks
            p = self.PR[late[-2:], :self.ngf].mean(0).astype(np.float64)
            self.P[j] = p / (p.sum() or 1)
            fs = []
            for k in late[-2:]:
                try:
                    fs.append(_look_layout(self.F[k]["f"]))
                except Exception:                           # (a frame that cannot be read: neutral numbers)
                    pass
            self.L[j] = np.mean([a for a, _ in fs], 0) if fs else np.full(120, 0.3, np.float32)
            self.T[j] = np.mean([b for _, b in fs], 0) if fs else np.full(15, 0.3, np.float32)

    def d(self, a, b):
        import numpy as np
        if a == b:
            return 0.0
        k = (a, b) if a < b else (b, a)
        if k not in self._d:
            self._feat(a); self._feat(b)
            p, q = self.P[a], self.P[b]
            m = (p + q) / 2 + 1e-12
            js = 0.5 * float((p * np.log((p + 1e-12) / m)).sum()) + 0.5 * float((q * np.log((q + 1e-12) / m)).sum())
            ly = float(np.abs(self.L[a] - self.L[b]).mean())
            td = float(np.abs((self.T[a] - self.T[b]) / self.ts).mean())
            self._d[k] = (js / LOOK_SCALE[0] + ly / LOOK_SCALE[1] + td / LOOK_SCALE[2]) / 3
        return self._d[k]

    def sig(self, a, b):
        if a == b or a not in self.UE or b not in self.UE:
            return 0.0 if a == b else 1.0
        return 1.0 - float(self.UE[a] @ self.UE[b])

    def _pairs(self, js):
        js = list(js)
        pairs = [(a, b) for i, a in enumerate(js) for b in js[i + 1:] if self.U[a]["v"] != self.U[b]["v"]]
        return pairs or [(a, b) for i, a in enumerate(js) for b in js[i + 1:]]

    def spread(self, js):
        """(content-light, SigLIP) mean distances over the pairs from DIFFERENT videos (a style device must agree across videos),
        else over all pairs"""
        ps = self._pairs(js)
        if not ps:
            return 0.0, 0.0
        return (round(sum(self.d(a, b) for a, b in ps) / len(ps), 3), round(sum(self.sig(a, b) for a, b in ps) / len(ps), 3))

    def agrees(self, js):
        c, s = self.spread(js)
        return c <= LOOK_ONE and s <= LOOK_SIG

    def two(self, js):
        """True when the group is two graphics: split in two by average link, both parts of >= 2 shots sit LOOK_TWO x the bars apart
        (pairs across the parts) - two tight looks (3 logo cards + 3 covers of one game) keep a mixed group's MEAN low"""
        js = list(js)
        if len(js) < 4:
            return False
        import numpy as np
        from scipy.cluster.hierarchy import fcluster, linkage
        from scipy.spatial.distance import squareform
        nd = lambda a, b: max(self.d(a, b) / LOOK_ONE, self.sig(a, b) / LOOK_SIG)
        M = np.zeros((len(js), len(js)))
        for i in range(len(js)):
            for k in range(i + 1, len(js)):
                M[i, k] = M[k, i] = nd(js[i], js[k])
        cl = fcluster(linkage(squareform(M, checks=False), "average"), t=2, criterion="maxclust")
        A = [js[i] for i in range(len(js)) if cl[i] == 1]
        B = [js[i] for i in range(len(js)) if cl[i] != 1]
        if len(A) < 2 or len(B) < 2:
            return False
        return sum(nd(a, b) for a in A for b in B) / (len(A) * len(B)) > LOOK_TWO

    def one(self, js):
        """ONE graphic: the group agrees, no member strays, it is not two looks side by side"""
        return self.agrees(js) and self.stray(js) is None and not self.two(js)

    def stray(self, js):
        """the member that sits furthest from the others when it does not sit with them on its own (its mean distance to the
        others over LOOK_STRAY x a bar) - a logo among near-identical article cards keeps the group's MEAN under the bars - else None"""
        js = list(js)
        if len(js) < 3:
            return None
        mean = lambda a, f: sum(f(a, b) for b in js if b != a) / (len(js) - 1)
        far = max(js, key=lambda a: mean(a, self.d) / LOOK_ONE + mean(a, self.sig) / LOOK_SIG)
        return far if (mean(far, self.d) > LOOK_STRAY * LOOK_ONE or mean(far, self.sig) > LOOK_STRAY * LOOK_SIG) else None

    def graphics(self, js):
        """about how many different graphics a group holds: average-link clusters of its members on both distances (a lone shot
        counts too)"""
        js = list(js)
        if len(js) < 2:
            return len(js)
        import numpy as np
        from scipy.cluster.hierarchy import fcluster, linkage
        from scipy.spatial.distance import squareform
        M = np.zeros((len(js), len(js)))
        for i in range(len(js)):
            for k in range(i + 1, len(js)):
                M[i, k] = M[k, i] = max(self.d(js[i], js[k]) / LOOK_ONE, self.sig(js[i], js[k]) / LOOK_SIG)
        return len(set(fcluster(linkage(squareform(M, checks=False), "average"), t=1.0, criterion="distance")))

    def peel(self, js, need):
        """the group's CORE: the member furthest (on average, both distances) from the others leaves until the rest agree ->
        (core, out); core = [] when no core of >= 3 shots, >= LOOK_CORE of the group, in >= need videos agrees"""
        core, out = list(js), []
        far_of = lambda a: sum(self.d(a, b) / LOOK_ONE + self.sig(a, b) / LOOK_SIG for b in core if b != a)
        keep = max(3, LOOK_CORE * len(js))
        while len(core) > keep and len(_vids_counted(core, self.U)) >= need and (not self.agrees(core) or self.stray(core) is not None):
            far = self.stray(core) if self.agrees(core) else max(core, key=far_of)
            core.remove(far); out.append(far)
        if len(core) >= keep and len(_vids_counted(core, self.U)) >= need and self.one(core):
            return core, out
        return [], list(js)


def _look_groups(groups, LS, U, need):
    """[(units, origin)] (origin: "look" = a SigLIP look in >= need videos, "label" = the rest by the model's label) -> [{"js",
    "origin", "one", "spread", "graphics"}]: a group in >= need videos that does not agree is peeled to its core; what leaves it is
    grouped again by label (checked, never peeled twice); groups that agree (cores too) merge while their union still agrees (one
    graphic split over two SigLIP looks or labels); "one" False = a MIXED group (several graphics) - never presented as one device"""
    out, back = [], []
    for js, origin in groups:
        if len(js) >= 3 and len(_vids_counted(js, U)) >= need and not LS.one(js):
            core, rest = LS.peel(js, need)
            if core:
                out.append({"js": core, "origin": origin, "peeled": len(rest)})
                back += rest
                continue
        out.append({"js": list(js), "origin": origin})
    by = {}
    for j in back:
        by.setdefault(U[j]["label"], []).append(j)
    out += [{"js": js, "origin": "label"} for _, js in sorted(by.items())]
    for g in out:
        g["spread"] = LS.spread(g["js"]) if len(g["js"]) >= 2 else (0.0, 0.0)
        g["one"] = len(g["js"]) < 2 or LS.one(g["js"])
    while True:                                             # one graphic in two groups: merged while the union still agrees
        best = None
        ones = [g for g in out if g["one"] and len(g["js"]) >= 2]
        for i, a in enumerate(ones):
            for b in ones[i + 1:]:
                if LS.one(a["js"] + b["js"]):
                    c, s = LS.spread(a["js"] + b["js"])
                    if best is None or c / LOOK_ONE + s / LOOK_SIG < best[0]:
                        best = (c / LOOK_ONE + s / LOOK_SIG, a, b)
        if not best:
            break
        _, a, b = best
        a["js"] = a["js"] + b["js"]; a["spread"] = LS.spread(a["js"]); a["merged"] = a.get("merged", 1) + b.get("merged", 1)
        a["origin"] = a["origin"] if a["origin"] == b["origin"] else "merged"
        out.remove(b)
    for g in out:
        g["graphics"] = 1 if g["one"] else LS.graphics(g["js"])
    return out


def analyze(sid, every=1.5, force=False):
    t0 = time.time()
    import numpy as np, cv2
    from collections import Counter
    from PIL import Image
    ch = _cj(sid)
    if not ch:
        sys.exit(f"no channel.json for {sid}: pick + fetch first")
    vids = [p for p in ch["picks"] if not p.get("dead") and any(os.path.exists(_home(sid, x["file"])) for x in p.get("refs") or [])]
    if not vids:
        sys.exit(f"nothing fetched yet: python -m studio.reapchannel fetch {sid}")
    res = _home(sid, "research"); os.makedirs(res, exist_ok=True)
    sig = _sig(sid, vids, every)
    prev = _j(os.path.join(res, "channel_style.json")) or {}
    if not force and prev.get("sig") == sig and os.path.exists(os.path.join(res, "CHANNEL_STYLE.md")):
        print(f"[analyze] already analysed (the same videos, windows and --every {every}): {os.path.join(res, 'CHANNEL_STYLE.md')}\n"
              f"          python -m studio.reapchannel analyze {sid} --force to redo it")
        return prev
    for f in glob.glob(os.path.join(res, "dev_*.jpg")):     # a new run replaces the old montages
        os.remove(f)
    nv = len(vids); need = _need(nv)
    foot = sum((x.get("dur") or 0) for p in vids for x in p.get("refs") or [] if os.path.exists(_home(sid, x["file"])))
    dev = an_device(live=True)
    print(f"[analyze] {nv} video(s), {_mins(foot)} of footage: {_mins(EST_AN_LOAD + EST_AN_S[dev] * foot)} on {_dev_name(dev)} (less for "
          f"windows decoded before); a STYLE device must come back in >= {need} of {nv} videos", flush=True)
    keep = {f"v{p['n']}" for p in vids}
    for dd in glob.glob(os.path.join(res, "v*")):            # sheets of videos no longer picked (an earlier pick)
        if os.path.isdir(dd) and re.fullmatch(r"v\d+", os.path.basename(dd)) and os.path.basename(dd) not in keep:
            shutil.rmtree(dd, ignore_errors=True)
    for f in glob.glob(os.path.join(res, ".frames", "v*_*")):
        if os.path.basename(f).split("_")[0] not in keep:
            os.remove(f)
    clock = [time.time()]

    def tick(what):
        print(f"[analyze] {what}: {time.time() - clock[0]:.0f} s", flush=True); clock[0] = time.time()
    _progress(sid, 16, f"Analysing {nv} videos of the channel")
    # ---- per window: events (cut / pop-in / dim), shots (cut to cut), units (event to event), sampled frames
    F, U, rhythm, by_pos = [], [], {}, {}
    for p in vids:
        sh_all, un_all, ncut, npop, span, ndet, nmis, per_w = [], [], 0, 0, 0.0, 0, 0, {}
        for x in p["refs"]:
            if not os.path.exists(_home(sid, x["file"])):
                continue
            rr = _window_pass(sid, p, x, every)            # (its cache follows the file + --every: --force does not decode again)
            ev, d = rr["events"], rr["dur"]
            first_real = x["a"] <= 0.5                     # a window from 0 s starts on the video's real first shot
            last_real = bool(p.get("dur")) and x["b"] >= (p.get("dur") or 0) - 1
            cuts = [(e["t"], e["end"]) for e in ev if e["kind"] == "cut"]
            shots = _segments(cuts, d, first_real, last_real)
            units = _segments([(e["t"], e["end"]) for e in ev], d, first_real, last_real)
            whole_sh = [s["b"] - s["a"] for s in shots if not s["edge_a"] and not s["edge_b"]]
            whole_un = [s["b"] - s["a"] for s in units if not s["edge_a"] and not s["edge_b"]]
            nmiss = sum(bool(e.get("missed")) for e in ev)
            per_w[x["w"]] = dict(_stats(whole_sh, len(cuts), d, len(ev) - len(cuts), whole_un), detections=len(rr["cuts"]), missed=nmiss)
            by_pos.setdefault(x["w"], []).append(per_w[x["w"]])
            sh_all += whole_sh; un_all += whole_un; ncut += len(cuts); npop += len(ev) - len(cuts); span += d; ndet += len(rr["cuts"]); nmis += nmiss

            def shot_of(t, shots=shots, x=x, p=p):
                k = next((k for k, s in enumerate(shots) if s["a"] <= t < s["b"]), None)
                return None if k is None else f"{p['n']}/{x['w']}/{k}"
            base = len(U)
            th = rr["thumbs"]
            for s in units:
                i = min(len(th) - 1, int((s["a"] + s["b"]) / 2 * THUMB_FPS)) if len(th) else -1
                blank = bool(i >= 0 and (np.abs(th[i].astype(float) - np.median(th[i])) > 24).mean() <= 0.06)   # a near-empty page
                U.append(dict(s, v=p["n"], w=x["w"], src=round(x["a"] + s["a"], 1), shot=shot_of(s["a"]), frames=[], len=round(s["b"] - s["a"], 2),
                              blank=blank))
            for j in range(base, len(U) - 1):               # a near-empty page (a date / a word on it), then the scene built under
                u, nx = U[j], U[j + 1]                      # it: one build - the page is its entry, not a device of its own
                if u["blank"] and not nx["blank"] and u["len"] <= 4 and nx["a"] - u["b"] < 0.6:
                    u["entry_of"] = j + 1; nx["entry"] = "builds from a near-empty page, text first"
            for i, f in enumerate(rr["frames"]):
                t = round(i * every, 2)
                uj = next((base + k for k, s in enumerate(units) if s["a"] <= t < s["b"]), None)   # None = inside a transition
                F.append({"v": p["n"], "w": x["w"], "i": i, "t": t, "src": round(x["a"] + t, 1), "f": f, "a": x["a"], "u": uj, "shot": shot_of(t)})
                if uj is not None:
                    U[uj]["frames"].append(len(F) - 1)
        rhythm[p["n"]] = {"all": dict(_stats(sh_all, ncut, span, npop, un_all), detections=ndet, missed=nmis), "windows": per_w,
                          "shots_whole": sh_all, "units_whole": un_all}
        a_ = rhythm[p["n"]]["all"]
        print(f"[analyze] v{p['n']}: new scene every {a_.get('median')} s (median, {a_['cuts']} cuts), something new every "
              f"{a_.get('unit_median')} s ({a_['pops']} pop-ins / dims); {ndet} raw detections", flush=True)
    tick("rhythm + sheets + frames")
    _progress(sid, 20, "Reading the frames (colours, graphics, text)")
    # ---- pixel features per frame
    grays, labs = [], []
    for r in F:
        rgb = np.asarray(Image.open(r["f"]).convert("RGB"))
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        grays.append(g)
        H, W = g.shape
        bh, bw = H // 12, W // 16
        blk = g[:bh * 12, :bw * 16].reshape(12, bh, 16, bw).std(axis=(1, 3))
        r["flat"] = round(float((blk < 3.0).mean()), 3)
        r["edge"] = round(float((cv2.Canny(g, 80, 200) > 0).mean()), 4)
        r["luma"] = round(float(g.mean()), 1); r["luma_med"] = float(np.median(g))
        r["black"] = bool(g.mean() < 18 and np.percentile(g, 98) < 45)
        px = _pix(rgb); labs.append(px)
        L, A, B = px[:, 0].astype(float) * 100 / 255, px[:, 1].astype(float) - 128, px[:, 2].astype(float) - 128
        r["L"], r["chroma"], r["warm"], r["contrast"] = float(L.mean()), float(np.hypot(A, B).mean()), float(B.mean()), float(L.std())
        r["mid"] = round(float(((L >= 15) & (L <= 85)).mean()), 3)          # mid-tones: a photo / film frame, not a white page
        r["text_black"] = (r["luma"] < 26 and r["luma_med"] < 12 and r["flat"] >= 0.6 and r["edge"] >= 0.004 and not r["black"])
    tick("pixel features")
    # ---- SigLIP: embeddings + graphic / footage / drawn prompts (cached; the model loads only for new frames or prompts)
    E, PR, DR, CR = _siglip_probs(res, F)
    have_model = E is not None
    if not have_model:
        print("[analyze] SigLIP unavailable: graphics found by flat colour + edges only (no looks across videos)")
    ng = len(GRAPHIC_P)
    glabs = list(dict.fromkeys(lab for lab, _ in GRAPHIC_P))   # one label can have several prompts: their probabilities add up
    gsum = np.zeros((ng, len(glabs)))
    for i, (lab, _) in enumerate(GRAPHIC_P):
        gsum[i, glabs.index(lab)] = 1
    flabs = list(dict.fromkeys(lab for lab, _ in FOOTAGE_P))
    fsum = np.zeros((len(FOOTAGE_P), len(flabs)))
    for i, (lab, _) in enumerate(FOOTAGE_P):
        fsum[i, flabs.index(lab)] = 1
    tb = glabs.index("text on black")
    i3d = [lab for lab, _ in GRAPHIC_P].index("3d render")     # (a column of PR: the 3D routing measure, 2026-11-15)
    for k, r in enumerate(F):
        r["p_graphic"] = round(float(PR[k, :ng].sum()), 3) if have_model else 0.0
    UE = {}
    for j, u in enumerate(U):                               # ---- one shot (unit) = one unit of analysis
        ks = u["frames"]
        u["ok"] = bool(ks)
        if not ks:
            continue
        u["black"] = all(F[k]["black"] for k in ks)
        late = [k for k in ks if F[k]["t"] <= u["b"] - 0.3] or ks
        last2 = late[-2:]
        u["rep"] = late[-1]                                 # the finished state of a build
        u["p_graphic"] = round(statistics.mean(F[k]["p_graphic"] for k in ks), 3)
        u["flat"] = round(statistics.mean(F[k]["flat"] for k in ks), 3)
        u["edge"] = round(statistics.mean(F[k]["edge"] for k in ks), 4)
        if have_model:
            gp = PR[last2, :ng].sum(0) @ gsum
            if statistics.mean(F[k]["luma"] for k in last2) > 110 or statistics.mean(F[k]["luma_med"] for k in last2) >= 20:
                gp[tb] = -1                                 # SigLIP mixes up the polarity (a white card) and calls a dark-grey UI black
            u["label"] = glabs[int(gp.argmax())]
            u["foot"] = flabs[int((PR[ks, ng:].mean(0) @ fsum).argmax())]
            u["drawn"] = round(float(DR[ks].mean()), 3)
            u["cartoon"] = round(float(CR[ks].mean()), 3)          # (2026-11-15) the routing measure: drawn_stats
            u["p3d"] = round(float(PR[ks, i3d].mean()), 3)
            e = E[ks].mean(0); UE[j] = e / (np.linalg.norm(e) or 1)
        else:
            u["label"], u["foot"], u["drawn"] = "graphic", "footage", None
            u["cartoon"] = u["p3d"] = None
        texty = u["edge"] >= 0.025
        u["graphic"] = (not u["black"]) and (u["p_graphic"] >= 0.55 or (u["flat"] >= 0.45 and texty and u["p_graphic"] >= 0.2)
                                             or (u["flat"] >= 0.7 and texty))
        if sum(F[k]["text_black"] for k in ks) * 2 > len(ks):
            u["graphic"] = True; u["label"] = "text on black"
        photo = [F[k] for k in ks if F[k]["flat"] < 0.5 and F[k]["mid"] > 0.4]
        u["grey"] = bool(photo) and sum(r["chroma"] < 6 for r in photo) * 2 > len(photo)
        f0 = F[ks[0]]
        if len(ks) >= 2 and f0["flat"] >= 0.85 and min(F[k]["flat"] for k in ks[1:]) <= f0["flat"] - 0.2:
            u["entry"] = u.get("entry") or "builds from a near-empty page"
    tick("SigLIP + shots")
    _progress(sid, 24, "Finding the devices that come back in every video")
    OK = [u for u in U if u["ok"] and not u["black"]]
    comp = _composition([u for u in OK if not u["graphic"]])
    ill = comp.get("illustrated", 0)
    dv = drawn_stats(OK, "v")                               # (2026-11-15) drawn / 3D routing over EVERY shot -> research/drawn.json
    if dv:                                                  # (every studied video must agree for 'drawn' - 2026-11-15 review)
        dv.update(by="analyze")
    elif not have_model:                                    # (2026-11-15 review) no picture model: a marker, so show says the eyes
        dv = drawn_off(_model_off() or "load", "analyze")   # decide - never 24 frames of the windows sampled again for nothing
    # ---- text that appears inside a shot (typed kicker lines, numbers on maps, labels): its place, background and colour
    TX = []
    for k in range(1, len(F)):
        r0, r1 = F[k - 1], F[k]
        if (r0["v"], r0["w"]) != (r1["v"], r1["w"]) or not r1["shot"] or r0["shot"] != r1["shot"] or r0["black"] or r1["black"] or r1["u"] is None:
            continue
        for e in _text_in(grays[k - 1], grays[k], lambda f=r1["f"]: np.asarray(Image.open(f).convert("RGB"))):
            TX.append(dict(e, k=k, u=r1["u"], v=r1["v"], w=r1["w"], t=r1["t"], src=r1["src"], zone9=_zone9(e["box"])))
    for e in TX:                                            # text written first on an empty page, the scene built under it
        u = U[e["u"]]
        if u.get("entry") and e["t"] - u["a"] <= 2 * every:
            u["entry"] = "builds from a near-empty page, text first"
    # ---- static overlays over FOOTAGE (lower thirds, labels, a bug): not on drawn scenes (clouds / waves read as text there)
    skip_ov = ill > 0.6
    for k, r in enumerate(F):
        r["boxes"] = []
        u = U[r["u"]] if r["u"] is not None else None
        if skip_ov or not u or not u["ok"] or u["graphic"] or u["black"] or _cat(u) == "illustrated":
            continue
        gp = grays[k - 1] if k and F[k - 1]["v"] == r["v"] and F[k - 1]["w"] == r["w"] else None
        gn = grays[k + 1] if k + 1 < len(F) and F[k + 1]["v"] == r["v"] and F[k + 1]["w"] == r["w"] else None
        r["boxes"] = _overlay_boxes(grays[k], gp, gn)
    tick("text + overlays")
    # ---- graphic devices: looks = SigLIP clusters of whole shots across ALL labels; STYLE = one look in >= need videos
    G = [j for j, u in enumerate(U) if u["ok"] and u["graphic"] and not u["black"] and not u.get("entry_of")]
    gfr = sum(len(U[j]["frames"]) for j in G) or 1
    if UE and len(G) > 1:
        from scipy.cluster.hierarchy import fcluster, linkage
        cl = fcluster(linkage(np.stack([UE[j] for j in G]).astype("float64"), "average", metric="cosine"), t=CLUSTER_DIST, criterion="distance")
    else:
        names = sorted({U[j]["label"] for j in G})
        cl = [names.index(U[j]["label"]) + 1 for j in G]
    for j, c in zip(G, cl):
        U[j]["look"] = int(c)
    lab_fr, lab_looks = Counter(), {}
    for j in G:
        lab_fr[U[j]["label"]] += len(U[j]["frames"]); lab_looks.setdefault(U[j]["label"], set()).add(U[j]["look"])
    base_labels = {lab for lab, nfr in lab_fr.items() if nfr > BASE_SHARE * gfr and len(lab_looks[lab]) > BASE_LOOKS}
    devices, used, groups = [], set(), []
    if nv > 1 and have_model:
        for c in sorted({U[j]["look"] for j in G}):
            js = [j for j in G if U[j]["look"] == c]
            if len(_vids_counted(js, U)) >= need:
                groups.append((js, "look")); used |= set(js)
    rest = {}
    for j in G:
        if j not in used:
            rest.setdefault(U[j]["label"], []).append(j)
    groups += [(js, "label") for js in rest.values()]
    LS = _LookSpace(U, F, PR, ng + len(FOOTAGE_P), UE) if nv > 1 and have_model and len(G) >= 3 else None
    if LS:                                                  # (2026-11-16) one graphic or several? - the look check
        groups = _look_groups(groups, LS, U, need)
    else:                                                   # (no picture model / one video: the groups as they come)
        groups = [{"js": js, "origin": origin} for js, origin in groups]
    for g in groups:
        js = g["js"]
        d = _unit_device(js, U, "graphic")
        lc = Counter()
        for j in js:
            lc[U[j]["label"]] += len(U[j]["frames"])
        d["label"], d["labels"] = lc.most_common(1)[0][0], lc.most_common(3)
        lk = {}
        for j in js:
            lk.setdefault(U[j]["look"], []).append(j)
        d["looks"] = sorted(({"look": int(c), "frames": sum(len(U[j]["frames"]) for j in jj), "videos": _vids_counted(jj, U)} for c, jj in lk.items()),
                            key=lambda x: (-len(x["videos"]), -x["frames"]))
        d["same_look_videos"] = max((len(x["videos"]) for x in d["looks"]), default=0)
        if "one" in g:                                      # the look check's verdict (research/channel_style.json "look_check")
            d["look_check"] = {k: g[k] for k in ("one", "spread", "graphics", "origin", "peeled", "merged") if g.get(k) is not None}
        if d["label"] in base_labels:
            d["class"] = "base layer"
        elif nv == 1:
            d["class"] = "single"
        elif d["n_videos"] >= need:
            d["class"] = ("style" if g.get("one", g["origin"] == "look") else "mixed" if "one" in g else "label only")
        else:
            d["class"] = "occasional" if d["n_videos"] >= 2 else "one-off"
        devices.append(d)
    # ---- text devices: the same letters (colour, size) on the same background in several videos (content-free: it CAN match
    # across videos whatever the words); where they sit is reported, not matched (kicker lines move around the narrator)
    area = lambda b: max(1e-6, (b[2] - b[0]) * (b[3] - b[1]))
    kept = {}                                               # ONE device per piece of text: the same letters seen again in a shot
    for e in sorted(TX, key=lambda e: -(e.get("ink") or 0.1) * area(e["box"])):     # (typed on, another frame pair) count once,
        b = e["box"]                                        # under the reading with the most ink
        if any(max(0, min(b[2], o[2]) - max(b[0], o[0])) * max(0, min(b[3], o[3]) - max(b[1], o[1])) >= 0.5 * min(area(b), area(o))
               for o in kept.get(e["u"], [])):
            continue
        kept.setdefault(e["u"], []).append(b)
        e["kept"] = True
    tcl = {}
    for e in TX:
        if e.pop("kept", False):
            tcl.setdefault((e["bg"], e["hue"], _tsize(e["h"])), {}).setdefault(e["u"], e)
    for key, byu in tcl.items():
        perv = Counter(U[j]["v"] for j in byu)
        nvid = sum(1 for c in perv.values() if c >= 2)
        if nv > 1:
            cls = "style" if nvid >= need else ("occasional" if nvid >= 2 else None)
        else:
            cls = "single" if len(byu) >= 3 else None
        if cls:
            d = _text_device(key, byu, U); d["class"] = cls
            ju = [j for j in byu if U[j].get("frames")]
            if LS and len(ju) >= 3:                         # (2026-11-16) one graphic, or a TYPE seen in several graphics? A text
                one = LS.one(ju)                            # device matches letters, so its shots can be different graphics
                d["look_check"] = {"one": one, "spread": LS.spread(ju), "graphics": 1 if one else LS.graphics(ju)}
            devices.append(d)
    # ---- overlay zones (frames with a static box over footage), one device per zone; zones built from the same frames merge
    zones = {}
    for k, r in enumerate(F):
        for b in r["boxes"]:
            zones.setdefault(_zone(b), []).append((k, b))
    zdev, nonG = [], sum(1 for r in F if r["u"] is not None and U[r["u"]]["ok"] and not U[r["u"]]["graphic"])
    for z, hits in sorted(zones.items(), key=lambda kv: -len(kv[1])):
        per = Counter(F[k]["v"] for k, _ in hits)
        hits = [(k, b) for k, b in hits if per[F[k]["v"]] >= 2]    # a zone counts in a video from 2 frames on (1 = noise)
        if len(hits) < 2:
            continue
        fset = {k for k, _ in hits}
        twin = next((o for o in zdev if len(fset & o["fset"]) >= 0.7 * min(len(fset), len(o["fset"]))), None)
        if twin:
            twin["label"] += f" + {z}"; twin["fset"] |= fset; twin["hits"] += hits
            continue
        zdev.append({"label": f"overlay: {z}", "zone": z, "fset": fset, "hits": hits})
    for zd in zdev:
        hitu = {}
        for k, b in zd["hits"]:
            hitu.setdefault(F[k]["u"], (k, b))
        d = _unit_device(sorted(hitu), U, "overlay")
        for v in d["videos"].values():
            for o in v["occ"]:
                k, b = next((hitu[j] for j in o["units"] if j in hitu), (o["rep"], None))
                o["rep"], o["box"] = k, b
        per = Counter(F[k]["v"] for k in zd["fset"])
        strong = [vn for vn, c in per.items() if c >= 2]
        d["n_videos"], d["frames"] = len(strong) or 1, len(zd["fset"])
        d["label"], d["labels"] = zd["label"], []
        small = [b for _, b in zd["hits"] if (b[2] - b[0]) < 0.16 and (b[3] - b[1]) < 0.12]
        if (("top" in zd["zone"] or "bottom" in zd["zone"]) and ("left" in zd["zone"] or "right" in zd["zone"])
                and len(small) >= 0.7 * len(zd["hits"]) and len(zd["fset"]) / max(1, nonG) > 0.3):
            d["label"] = f"channel bug / watermark: {zd['zone']} (never copy it)"
        d["class"] = ("single" if nv == 1 else "style" if d["n_videos"] >= need else "occasional" if d["n_videos"] >= 2 else "one-off")
        devices.append(d)
    rank = {"style": 0, "single": 0, "mixed": 1, "label only": 1, "occasional": 2, "one-off": 3, "base layer": 4}
    kr = {"text": 0, "graphic": 1, "overlay": 2}
    devices.sort(key=lambda d: (rank[d["class"]], kr[d["kind"]], -d["n_videos"], -d["occurrences"]))
    title_of = {p["n"]: p.get("title") or "" for p in vids}
    k = 0
    for d in devices:
        if d["class"] == "one-off" and d["frames"] < 2:
            continue
        k += 1; d["k"] = k
        rows = []
        for vn in sorted(d["videos"]):
            occ = sorted(d["videos"][vn]["occ"], key=lambda o: -o["hold"])
            bylook = {}
            for o in occ:                                   # round-robin over the looks: every variant shows once before repeats
                bylook.setdefault(U[o["units"][0]].get("look", 0), []).append(o)
            pickk, queues = [], list(bylook.values())
            while len(pickk) < 4 and any(queues):
                for q in queues:
                    if q and len(pickk) < 4:
                        pickk.append(q.pop(0))
            pickk.sort(key=lambda o: (o["w"], o["t"]))
            items = [(F[o["rep"]]["f"], f"{o['w']} {_mmss(o['t'])} (src {_mmss(o['src'])}) {'>=' if o['ge'] else ''}{_hs(o['hold'])}s", o.get("box"))
                     for o in pickk]
            rows.append((f"v{vn}" + (" 1 frame, not counted" if vn in (d.get("once_in") or []) else ""), items))
        tile = (180, 320) if ch.get("kind") == "short" else (320, 180)
        d["montage"] = os.path.join(res, f"dev_{k}.jpg")
        lc_ = d.get("look_check") or {}
        what = (f"MIXED - {lc_.get('graphics')} different graphics, split by eye" if d["class"] == "mixed" else
                f"{d['class'].upper()} - a type seen in {lc_.get('graphics')} graphics" if d["kind"] == "text" and lc_.get("one") is False
                else d["class"].upper())
        bad = _picture(d["montage"], lambda: _montage(rows, d["montage"], f"device {k}: {d['label']}  -  {what}  -  in "
                                                      f"{d['n_videos']}/{nv} videos, {d['occurrences']} times", tile=tile))
        if bad:
            d["not_drawn"] = bad
    tick("devices + montages")
    # ---- palette: per video (footage, graphics, card background), accents counted per shot, colours shared by the videos
    pal = {"videos": {}, "graphics": {}, "card_bg": {}, "accents": [], "shared": []}
    rows_png = []
    for p in vids:
        vn = p["n"]
        ks = [k for u in OK if u["v"] == vn and not u["graphic"] for k in u["frames"] if not F[k]["black"]]
        px = np.concatenate([labs[k] for k in ks]) if ks else np.zeros((0, 3))
        fr = [F[k] for k in ks]
        photo = [r for r in fr if r["flat"] < 0.5 and r["mid"] > 0.4]
        g = {"L": round(statistics.mean(r["L"] for r in fr), 1) if fr else None, "chroma": round(statistics.mean(r["chroma"] for r in fr), 1) if fr else None,
             "warm": round(statistics.mean(r["warm"] for r in fr), 1) if fr else None, "contrast": round(statistics.mean(r["contrast"] for r in fr), 1) if fr else None,
             "greyscale": round(sum(r["chroma"] < 6 for r in photo) / len(photo), 2) if photo else 0.0, "photo_frames": len(photo),
             "black_frames": sum(1 for r in F if r["v"] == vn and r["black"])}
        pal["videos"][vn] = {"colours": [(_lab_hex(c), round(s, 3)) for c, s, _ in _kmeans(px, 6, seed=vn)], "grade": g}
        rows_png.append((f"v{vn} footage: {(p.get('title') or '')[:60]}", pal["videos"][vn]["colours"] or [("#333333", 1)]))
        gu = [j for j in G if U[j]["v"] == vn]
        gpx = np.concatenate([labs[U[j]["rep"]] for j in gu]) if gu else np.zeros((0, 3))
        pal["graphics"][vn] = [(_lab_hex(c), round(s, 3)) for c, s, _ in _kmeans(gpx, 6, seed=10 + vn)]
        if pal["graphics"][vn]:
            rows_png.append((f"v{vn} graphics ({len(gu)} shots)", pal["graphics"][vn]))
        meds = []
        for j in gu:                                        # the card / page background: the bright pixels of each graphic shot
            lf = _labf(labs[U[j]["rep"]])
            m = lf[:, 0] > 92
            if m.mean() >= 0.15:
                meds.append(np.median(lf[m], 0))
        if meds:
            bgc = np.median(np.array(meds), 0)
            pal["card_bg"][vn] = {"hex": _labf_hex(bgc), "lab": [round(float(v), 1) for v in bgc], "name": _light_name(bgc), "shots": len(meds), "of": len(gu)}
    if pal["card_bg"]:
        rows_png.append(("card / page background per video", [(b["hex"], 1) for b in pal["card_bg"].values()]))
        cb = list(pal["card_bg"].values())
        pal["card_bg_spread"], pal["card_bg_differs"] = card_bg_differs(cb)
    acc, tot_v = {}, Counter()                              # accents, counted once per SHOT: (text | fill, hue) -> per video

    def _acc(tag, hue, vn):
        return acc.setdefault((tag, hue), {}).setdefault(vn, {"units": set(), "area": 0, "lab": [], "times": []})
    for j in G:
        u = U[j]; k = u["rep"]
        rgb = np.asarray(Image.open(F[k]["f"]).convert("RGB"))
        small = cv2.resize(rgb, (192, max(1, int(round(rgb.shape[0] * 192 / rgb.shape[1])))), interpolation=cv2.INTER_AREA)
        lf = _labf(cv2.cvtColor(small, cv2.COLOR_RGB2LAB))
        tot_v[u["v"]] += len(lf)
        C = np.hypot(lf[:, 1], lf[:, 2]); sat = C > 30
        if sat.any():                                       # fills: strong colours of the finished frame at 192 px
            hh = (np.degrees(np.arctan2(lf[sat, 2], lf[sat, 1])) + 360) % 360
            nm = np.array([_hue_name(v) for v in hh])
            for hue in set(nm):
                sel = nm == hue
                a = _acc("fill", hue, u["v"]); a["area"] += int(sel.sum())
                if sel.sum() / len(lf) >= 0.003:
                    a["units"].add(j); a["lab"].append(np.median(lf[sat][sel], 0)); a["times"].append((u["w"], u["src"]))
        for box in _static_text_boxes(grays[k])[:14]:      # letters: the ink inside text boxes at full size (thin strokes survive)
            col, bg, hue, n = _ink(rgb, grays[k], box)
            if hue and hue not in ("white", "black") and n >= 12:
                a = _acc("text", hue, u["v"])
                if j not in a["units"]:
                    a["units"].add(j); a["lab"].append(col); a["times"].append((u["w"], u["src"]))
    for e in TX:                                            # letters that appeared (typed kicker lines, numbers on maps)
        if e["hue"] not in ("white", "black") and e.get("lab"):
            a = _acc("text", e["hue"], e["v"])
            if e["u"] not in a["units"]:
                a["units"].add(e["u"]); a["lab"].append(e["lab"]); a["times"].append((e["w"], e["src"]))
    for (tag, hue), pv in acc.items():
        pres = {vn: a for vn, a in pv.items() if len(a["units"]) >= 2 and (tag == "text" or a["area"] / max(1, tot_v[vn]) >= 0.003)}
        if len(pres) < (need if nv > 1 else 1) or sum(len(a["units"]) for a in pres.values()) < 3:
            continue
        times = []
        for vn, a in sorted(pres.items(), key=lambda kv: -len(kv[1]["units"]))[:2]:
            times.append((vn, a["times"][0][0], a["times"][0][1]))
        allc = [c for a in pres.values() for c in a["lab"]]
        pal["accents"].append({"hue": hue, "tag": f"{tag} accent", "hex": _labf_hex(np.median(np.array(allc), 0)) if allc else None,
                               "per_video": {vn: _labf_hex(np.median(np.array(a["lab"]), 0)) for vn, a in sorted(pres.items()) if a["lab"]},
                               "videos": sorted(pres), "shots": sum(len(a["units"]) for a in pres.values()), "times": times,
                               "area": {vn: round(a["area"] / max(1, tot_v[vn]), 4) for vn, a in pres.items()} if tag == "fill" else None})
    pal["accents"].sort(key=lambda a: (a["tag"] != "text accent", -len(a["videos"]), -a["shots"]))
    if pal["accents"]:
        rows_png.append(("accents (once per shot, in enough videos): " + ", ".join(f"{a['hue']} {a['tag']}" for a in pal["accents"][:5]),
                         [(a["hex"], a["shots"]) for a in pal["accents"] if a["hex"]]))
    entries = []                                            # colours shared by the videos: per-video palettes matched by colour distance
    for vn in sorted(pal["videos"]):
        for src, cols in (("footage", pal["videos"][vn]["colours"]), ("graphics", pal["graphics"].get(vn) or [])):
            for hx, s in cols:
                if s >= 0.05:
                    rgbv = np.array([[[int(hx[i:i + 2], 16) for i in (1, 3, 5)]]], "uint8")
                    entries.append((vn, _labf(cv2.cvtColor(rgbv, cv2.COLOR_RGB2LAB))[0], hx, s, src))
    groups = []
    for vn, lab, hx, s, src in sorted(entries, key=lambda e: -e[3]):
        gq = next((gq for gq in groups if _de(gq["lab"], lab) < 8 and vn not in gq["per"]), None)
        if gq:
            gq["per"][vn] = (hx, round(s, 2), src)
        else:
            groups.append({"lab": lab, "hex": hx, "per": {vn: (hx, round(s, 2), src)}})
    pal["shared"] = [{"hex": gq["hex"], "per_video": gq["per"], "videos": len(gq["per"])} for gq in groups if len(gq["per"]) >= max(2, need)]
    if pal["shared"]:
        rows_png.append(("colours shared by the videos (same colour, >= 5 % of a video's frames)", [(x["hex"], x["videos"]) for x in pal["shared"]]))
    png = os.path.join(res, "palette.png")
    bad = _picture(png, lambda: _palette_png(png, rows_png))
    if bad:
        pal["not_drawn"] = bad
    tick("palette")
    # ---- structure, base layer, warnings
    struct = {}
    for p in vids:
        uv = [u for u in U if u["v"] == p["n"] and u["ok"]]
        pos = {}
        for w in sorted({u["w"] for u in uv}):
            uw = [u for u in uv if u["w"] == w]
            tl = sum(u["len"] for u in uw) or 1
            ngf = [F[k] for u in uw if not u["graphic"] for k in u["frames"]]
            pos[w] = {"graphic_share": round(sum(u["len"] for u in uw if u["graphic"]) / tl, 2),
                      "overlay_share": round(sum(bool(r["boxes"]) for r in ngf) / len(ngf), 2) if ngf else 0.0,
                      "black_share": round(sum(u["len"] for u in uw if u["black"]) / tl, 2)}
        first_g = next((u for u in uv if u["graphic"] and not u["black"] and F[u["frames"][0]]["a"] <= 0.5), None)
        ch_meta = (p.get("meta") or {}).get("chapters") or []
        clen = [b["t"] - a["t"] for a, b in zip(ch_meta, ch_meta[1:])]
        lastx = p["refs"][-1] if p.get("refs") else None   # "ends on" only from a window at the END of the video (the 3-window plan's
        dur_p = p.get("dur") or (p.get("meta") or {}).get("duration") or 0     # 85-95 %, the top picks' 88-95 %, a whole video): the
        ending = bool(lastx and dur_p and lastx.get("b", 0) >= 0.85 * dur_p)  # 45-55 % middle is not one
        tail = [u for u in uv if lastx and u["w"] == lastx["w"]][-4:] if ending else []
        struct[p["n"]] = {"duration": p.get("dur") or (p.get("meta") or {}).get("duration"), "positions": pos,
                          "first_graphic": {"t": first_g["src"], "label": first_g["label"]} if first_g else None,
                          "chapters": len(ch_meta), "chapter_median_s": round(statistics.median(clen)) if clen else None,
                          "chapter_titles": [c["title"] for c in ch_meta][:14],
                          "ends_on": (Counter_most([u["label"] if u["graphic"] else ("black" if u["black"] else u["foot"]) for u in tail])
                                      if ending else None),
                          "ending_fetched": ending,
                          "base_layer": _composition([u for u in uv if not u["graphic"] and not u["black"]])}
    warns = list(ch.get("warnings") or [])
    screen = sum(u["len"] for u in OK if u.get("foot") == "screen recording" or (u["graphic"] and u.get("label") == "screenshot"))
    tot_ok = sum(u["len"] for u in OK) or 1
    for p in vids:
        sv = sum(u["len"] for u in OK if u["v"] == p["n"] and (u.get("foot") == "screen recording" or (u["graphic"] and u.get("label") == "screenshot")))
        tv = sum(u["len"] for u in OK if u["v"] == p["n"]) or 1
        if (sv / tv > 0.4 or _tutorial(p)) and not any(f"v{p['n']} " in w for w in warns):
            warns.append(f"v{p['n']} \"{(p.get('title') or '')[:60]}\" is a software tutorial / screen recording ({int(sv / tv * 100)} % of its studied "
                         "time shows a program's interface), not an edited video - ask the member for a channel of finished videos")
    rhythm_all = _stats([s for p in vids for s in rhythm[p["n"]]["shots_whole"]], sum(rhythm[p["n"]]["all"]["cuts"] for p in vids),
                        sum(rhythm[p["n"]]["all"]["span_s"] for p in vids), sum(rhythm[p["n"]]["all"]["pops"] for p in vids),
                        [s for p in vids for s in rhythm[p["n"]]["units_whole"]])
    rhythm_all["detections"] = sum(rhythm[p["n"]]["all"]["detections"] for p in vids)
    rhythm_all["missed"] = sum(rhythm[p["n"]]["all"]["missed"] for p in vids)
    out = {"id": sid, "version": ANALYSIS_V, "sig": sig, "channel": ch.get("channel"), "kind": ch.get("kind"), "videos": nv, "need": need,
           "every_s": every, "warnings": warns, "undated_shorts": ch.get("undated") or 0,
           "rhythm": {"combined": rhythm_all, "videos": {n: {"all": v["all"], "windows": v["windows"]} for n, v in rhythm.items()},
                      "by_window": {w: _avg_stats(sts) for w, sts in by_pos.items()}},
           "palette": pal, "structure": struct, "base_layer": comp, "illustrated": ill, "screen_share": round(screen / tot_ok, 2),
           "drawn": dv, "base_labels": sorted(base_labels),
           "devices": [_clean_dev(d) for d in devices if d.get("k")],
           "frames": len(F), "shots": len(OK), "graphic_frames": sum(len(U[j]["frames"]) for j in G), "graphic_shots": len(G),
           "text_events": len(TX), "siglip": have_model, "analysed": time.time()}
    _w(os.path.join(res, "channel_style.json"), out)
    if dv and (dv.get("verdict") or (_j(_home(sid, "research", "drawn.json")) or {}).get("share") is None):
        drawn_save(sid, dv)                                 # (what app.reaper show / drawn and app.status show read; a marker never
                                                            # replaces a real measure an earlier sample saved)
    _w(os.path.join(res, ".frames", "frames.json"), {"frames": [{k_: v_ for k_, v_ in r.items() if k_ not in ("boxes",)} | {"boxes": r["boxes"]} for r in F],
                                                     "units": U, "text": TX})
    md = _style_md(sid, ch, vids, out, devices, title_of)
    open(os.path.join(res, "CHANNEL_STYLE.md"), "w", encoding="utf-8").write(md)
    ch = _cj(sid) or ch                                     # (re-read: never overwrite what another step saved meanwhile)
    ch.setdefault("timing", {})["analyze"] = round(time.time() - t0, 1)
    ch["research_mb"] = round(_du(res) / 2 ** 20, 1)
    _save_cj(sid, ch)
    _progress(sid, 30, "Channel analysed: reading the style breakdown")
    st = [d for d in devices if d.get("k") and d["class"] in ("style", "single")]
    print(f"\n{len(F)} frames in {len(OK)} shots, {len(G)} graphic shots, {len(TX)} text-in events; "
          f"{sum(1 for d in st if d['kind'] == 'text')} text + {sum(1 for d in st if d['kind'] != 'text')} other "
          f"{'SINGLE-VIDEO' if nv == 1 else 'STYLE'} devices, {sum(1 for d in devices if d.get('k') and d['class'] == 'mixed')} mixed groups, "
          f"{sum(1 for d in devices if d.get('k') and d['class'] == 'label only')} label-only  "
          f"({time.time() - t0:.0f} s)")
    for w in warns:
        print(f"WARNING: {w}")
    for d in devices:
        if d.get("k"):
            print(f"  dev_{d['k']:<2} {d['class']:11s} {d['kind']:7s} {d['n_videos']}/{nv} videos  {d['occurrences']:>3}x  {d['label']}")
    nd = [f"dev_{d['k']}.jpg" for d in devices if d.get("k") and d.get("not_drawn")] + (["palette.png"] if pal.get("not_drawn") else [])
    print(f"\nLOOK at: {os.path.join(res, 'CHANNEL_STYLE.md')} + dev_*.jpg" + ("" if pal.get("not_drawn") else " + palette.png")
          + " + v<N>/w<K>_sheet_*.jpg" + (f"\nNOT drawn: {', '.join(nd)} - CHANNEL_STYLE.md says what to read instead" if nd else ""))
    if drawn_line(sid, dv):                                 # (2026-11-15) a drawn / 3D / borderline channel: said once, plainly
        print("\n" + drawn_line(sid, dv))
    return out


def _clean_dev(d):
    out = {k: v for k, v in d.items() if k not in ("boxes", "fset", "hits")}
    out["videos"] = {vn: {"frames": v["frames"], "occ": [{k: o.get(k) for k in ("w", "t", "src", "hold", "ge", "entry", "box", "h") if o.get(k) is not None}
                                                        for o in v["occ"]]} for vn, v in d["videos"].items()}
    return out


def Counter_most(xs):
    from collections import Counter
    return Counter(xs).most_common(1)[0][0] if xs else None


def _avg_stats(sts):
    keys = ("median", "mean", "unit_median", "under2", "over8", "cuts_per_min", "changes_per_min")
    out = {}
    for k in keys:
        v = [s[k] for s in sts if s.get(k) is not None]
        if v:
            out[k] = round(statistics.mean(v), 2)
    out["videos"] = len(sts)
    return out


def _pct(x):
    return f"{int(round((x or 0) * 100))} %"


def _comp_line(comp):
    names = {"illustrated": "illustrated / cartoon scenes", "real footage": "real footage", "archive": "archive / greyscale photos",
             "screen recording": "screen recording"}
    return ", ".join(f"{names.get(k, k)} {_pct(v)}" for k, v in comp.items()) or "no non-graphic shot studied"


def _style_md(sid, ch, vids, out, devices, title_of):
    c = ch.get("channel") or {}
    nv, need = out["videos"], out["need"]
    R, P, S = out["rhythm"], out["palette"], out["structure"]
    ca = R["combined"]
    ill = out.get("illustrated") or 0
    ks = lambda cls, kind=None: [d for d in devices if d.get("k") and d["class"] == cls and (kind is None or d["kind"] == kind)]
    L = [f"# CHANNEL STYLE - {c.get('name')} ({nv} video{'' if nv == 1 else 's'})", "",
         "> DRAFT: the device list below is a detector's draft. Read EVERY `research/v<N>/w<K>_sheet_*.jpg` (+ `w<K>_cuts.txt`) and every "
         "`dev_<k>.jpg` before you build any template - your eyes decide, not the labels.", ""]
    for w in out.get("warnings") or []:
        L += [f"> **WARNING:** {w}", ""]
    L += [f"Channel: {c.get('url') or (str(c.get('name')) + ' - a niche study' if c.get('niche') else c.get('url'))}  |  "
          f"{_views(c.get('subs'))} subs  |  median {_views(c.get('median_views'))} views per {ch.get('kind')} video"
          + (f"  |  median length {c.get('median_minutes')} min" if c.get('median_minutes') else ""),
          "", f"**Base layer** (what the non-graphic shots show, by time): {_comp_line(out.get('base_layer') or {})}."]
    dv = out.get("drawn") or {}                             # (2026-11-15) the routing verdict - the old "drawings ARE the footage /
    dverd = route_verdict(dv) or ("drawn" if ill > 0.6 else "")     # literal b-roll" text was the refusal's premise: never again
    if dverd == "drawn":
        L.append(f"**A DRAWN / CARTOON CHANNEL** ({_pct(dv.get('share', ill))} of the studied picture time is drawn): the drawings ARE the "
                 f"style, so it is rebuilt the way it is made, as a drawn look - `python -m app.reaper drawn {sid}` makes this request a "
                 "Stickman Studio look clone that carries the graphics listed below as the engine's items (`python -m app.reaper show "
                 f"{sid}` prints the plan). Never real footage in place of the drawings, never 'it cannot be copied'. (A channel that "
                 "comments ON drawn works it did not draw - anime / cartoon clips, comic panels - stays a catalog style: `python -m "
                 f"app.reaper drawn {sid} --keep --commentary`; so does a member who wants one anyway: `python -m app.reaper drawn {sid} "
                 "--keep`, its templates rebuild the text, map and card devices.)")
    elif dverd == "look" and drawn_look_why(dv) == "3d":       # (2026-11-15 review: a LOOK, never a claim - it fires on filmed footage)
        L.append(f"**3D-ANIMATED OR FILMED?** (the '3d render' picture measures {dv.get('three') or 0:.2f}: it does on 3D-animated scenes "
                 "and also on dark filmed footage - deep sea, space, products - and CGI stock): LOOK at the sheets - mostly 3D-animated "
                 f"scenes (people, rooms, miniature sets made in 3D) = a 3D Doc Studio look (`python -m app.reaper drawn {sid} --to doc3d`); "
                 f"filmed footage, gameplay or a few CGI shots = this catalog style (`python -m app.reaper drawn {sid} --keep --filmed`).")
    elif dverd == "look" and drawn_look_why(dv) == "mixed":    # (2026-11-15 review: the studied videos disagree - never 'drawn' pooled)
        L.append(f"**DRAWN OR FILMED?** ({_pct(dv.get('share'))} of the studied picture time is drawn, but the studied videos disagree: "
                 f"{drawn_per(dv)}): LOOK at each video's sheets - a video in another look than the rest (an animated special among "
                 f"filmed videos, or the reverse) is swapped (`python -m studio.reapchannel swap {sid} <N> \"<what differs>\"`); mostly "
                 f"drawn / cartoon scenes = the drawn look (`python -m app.reaper drawn {sid}`), mostly footage = this catalog style "
                 f"(`python -m app.reaper drawn {sid} --keep --filmed`).")
    elif dverd == "look":
        L.append(f"**DRAWN OR FILMED?** ({_pct(dv.get('share'))} of the studied picture time is drawn: drawn channels measure 30 %+, filmed "
                 "ones under 15 %): LOOK at the sheets - mostly drawn / cartoon scenes = the drawn look (`python -m app.reaper drawn "
                 f"{sid}`), mostly footage = this catalog style (`python -m app.reaper drawn {sid} --keep --filmed`).")
    elif dv.get("off"):                                         # (2026-11-15 review: no picture model here - the eyes decide)
        L.append(f"**DRAWN OR FILMED? - NOT MEASURED** ({dv.get('why') or OFF_WHY.get(dv['off'], dv['off'])}): LOOK at the sheets - "
                 f"mostly drawn / cartoon / vector scenes = the drawn look (`python -m app.reaper drawn {sid}`), 3D-animated scenes = "
                 f"`python -m app.reaper drawn {sid} --to doc3d`, mostly footage = this catalog style (`python -m app.reaper drawn {sid} "
                 "--keep --filmed`).")
    if ill > 0.6 or dverd == "drawn":
        L.append("The graphic % per window (Structure) and the device labels are unreliable here: a drawn scene and a drawn card look alike "
                 "to the detector (a 'character card' device is mostly the drawn scenes themselves).")
    if out.get("undated_shorts"):
        L.append("Shorts were ranked WITHOUT dates (YouTube's Shorts list has none): the 'still growing' and recency rules could not weigh them.")
    L += ["", f"Read by `python -m studio.reapchannel analyze {sid}` from {out['frames']} frames in {out['shots']} shots (one frame every "
          f"{out['every_s']} s of the fetched windows; a shot = from one cut or pop-in to the next, judged as a whole: a card that builds up "
          f"is ONE shot; {out['graphic_shots']} graphic shots, {out['text_events']} text-in events). "
          + (f"A device is STYLE only when ONE graphic comes back in >= {need} of {nv} videos: the same look (an image cluster of whole "
             "shots), or - the look check - the same layout + the same kind of graphic while what it shows changes (an article card with "
             "another article: a template). A group whose shots are SEVERAL graphics is MIXED: listed with its montage and how many "
             "graphics it holds, never one device. Text devices are matched by letter colour + size + background, so they can match "
             "across videos whatever the words (often a TYPE several graphics share). 'Label only' = only the model's label repeats "
             "(unverified); in 1 video = a one-off." if nv > 1 else
             "ONLY ONE VIDEO could be studied (the channel has no other usable upload), so nothing is checked across videos: every device "
             "below is 'single' - treat it like a single-reference reap and judge each one by eye."), "",
          "How to use this (Video Reaper steps 2-3, the video-reaper skill): LOOK at every `dev_<k>.jpg` (rows = videos) and `palette.png`, then for each device you "
          f"keep run `python -m studio.reapchannel seq {sid} <vN_wK> <name>:<t>:<dur>` (4 fps strip: how it enters / holds / exits) and "
          f"`python -m studio.reapchannel zoom {sid} <vN_wK> <t>` (fonts, colours, sizes) on the times listed. Write BREAKDOWN.md from this "
          "file + what you see.", "",
          "## The videos", "", "| # | title | views | x median | length | date | windows studied |", "|---|---|---|---|---|---|---|"]
    for p in vids:
        L.append(f"| v{p['n']} | {(p.get('title') or '').replace('|', '/')}{' (sent by the member)' if p.get('seed') else ''} | {_views(p.get('views'))} | "
                 f"x{p.get('x')} | {_mmss(p.get('dur'))} | {p.get('date')} | " + ", ".join(f"{x['w']} {_mmss(x['a'])}-{_mmss(x['b'])}" for x in p.get("refs") or []) + " |")
    pops_min = lambda a: round((a.get("changes_per_min") or 0) - (a.get("cuts_per_min") or 0), 1)
    L += ["", "## Rhythm (cuts)", "",
          f"Combined: **new scene every {ca.get('median')} s** (the median shot between HARD cuts - the planner's `shot_len`; mean "
          f"{ca.get('mean')} s, 10-90 % {ca.get('p10')}-{ca.get('p90')} s, {_pct(ca.get('under2'))} of shots under 2 s, {_pct(ca.get('over8'))} "
          f"over 8 s, {ca.get('shots')} whole shots); **something new every {ca.get('unit_median')} s** (cuts + pop-ins / dims). "
          f"{ca.get('cuts_per_min')} cuts / min + {pops_min(ca)} pop-ins or dims / min. ({ca.get('detections')} raw scene detections "
          f"(+ {ca.get('missed') or 0} big changes the detector missed) = {(ca.get('cuts') or 0) + (ca.get('pops') or 0)} events: detections "
          f"< {MERGE_GAP} s apart are one event - an animation fires the detector many times - and an event that keeps most of the "
          "picture is a pop-in / dim, not a cut. Per window: `research/v<N>/w<K>_cuts.txt`.)", "",
          "| video | whole shots | new scene every (median s) | mean s | 10-90 % s | cuts/min | pop-ins+dims/min | something new every (s) | < 2 s | > 8 s |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for n, v in R["videos"].items():
        a = v["all"]
        L.append(f"| v{n} | {a.get('shots')} | {a.get('median')} | {a.get('mean')} | {a.get('p10')}-{a.get('p90')} | {a.get('cuts_per_min')} | "
                 f"{pops_min(a)} | {a.get('unit_median')} | {_pct(a.get('under2'))} | {_pct(a.get('over8'))} |")
    if R.get("by_window"):
        L += ["", "By position (average over the videos): " + "; ".join(
            f"{w} ({_wname(w)}) " + (f"new scene every {s.get('median')} s, " if s.get("median") is not None else "no whole shot inside, ")
            + f"{s.get('cuts_per_min')} cuts/min" for w, s in sorted(R["by_window"].items()))]
    L += ["", "## Palette and grade", "", (f"`palette.png` could not be drawn this time ({P['not_drawn']}): read the colours below and on the sheets."
                                          if P.get("not_drawn") else
                                          "See `palette.png` (per video: footage, graphics, card background; accents; colours shared by the videos)."), ""]
    cb = P.get("card_bg") or {}
    if cb:
        per = ", ".join(f"v{vn} {b['hex']} {b['name']} ({b['shots']}/{b['of']} graphic shots)" for vn, b in cb.items())
        if P.get("card_bg_differs"):
            grp = {}
            for vn, b in cb.items():
                grp.setdefault(b["name"], []).append(f"v{vn}")
            L.append(f"- Card / page background: {per} - **differs between videos** ("
                     + ", ".join(f"{'/'.join(v)} {nm}" for nm, v in grp.items()) + "): pick ONE with the member, never an average of them.")
        else:
            L.append(f"- Card / page background: {per} - ONE colour in every video" + (f" (the shades differ by {P.get('card_bg_spread')} "
                     f"<= {CARD_SAME_DE:g}: lighting / compression, nothing to ask - use the first)" if (P.get("card_bg_spread") or 0) > 0 and len(cb) > 1 else "") + ".")
    acc = P.get("accents") or []
    if acc:
        L.append(f"- Accents (counted once per shot; kept only when {'in >= ' + str(need) + ' videos' if nv > 1 else 'in 3+ shots'}; text colours are read "
                 "inside text boxes, so a map fill or one shot's background cannot win):")
        for a in acc:
            L.append(f"  - {a['hue']} **{a['tag']}** {a['hex']} (" + ", ".join(f"v{vn} {hx}" for vn, hx in a["per_video"].items())
                     + f") in {len(a['videos'])}/{nv} videos, {a['shots']} shots - e.g. "
                     + ", ".join(f"v{vn} {w} src {_mmss(s)}" for vn, w, s in a["times"])
                     + ("  <- THEME accent candidate" if a["tag"] == "text accent" else ""))
    else:
        L.append(f"- Accents: no strong colour comes back in {'enough videos' if nv > 1 else 'enough shots'} (one video's map fills or "
                 "backgrounds are not the channel's accent) - read the colours off the sheets.")
    for n, v in P["videos"].items():
        g = v["grade"]
        L.append(f"- v{n} footage: " + " ".join(f"{h} {int(s * 100)}%" for h, s in v["colours"]) +
                 (f"  |  brightness L {g['L']}, colourfulness {g['chroma']}, warmth {g['warm']:+.1f} (b*: + warm / - cool), contrast {g['contrast']}, "
                  f"greyscale photo / film frames {_pct(g['greyscale'])} (of {g['photo_frames']} photo-like frames), {g['black_frames']} black frames"
                  if g.get("L") is not None else ""))
        if (P.get("graphics") or {}).get(n):
            L.append(f"- v{n} graphics: " + " ".join(f"{h} {int(s * 100)}%" for h, s in P["graphics"][n]))
    if P.get("shared"):
        L.append(f"- Colours shared by >= {max(2, need)} videos: " + "; ".join(
            f"{x['hex']} (" + ", ".join(f"v{vn} {hx} {int(s * 100)}% {src}" for vn, (hx, s, src) in sorted(x["per_video"].items())) + ")"
            for x in P["shared"][:8]))
    if nv == 1:
        one = [d for d in devices if d.get("k") and d["class"] == "single"]
        L += ["", f"## Devices in the one video (not checked across videos) ({len(one)})", ""]
        for d in one:
            L += _dev_lines(d, sid, nv, drawn=ill > 0.6)
    else:
        tx = ks("style", "text")
        L += ["", f"## Text devices: lines of text that appear (typed / popped in), matched by letter colour + size + background ({len(tx)})", ""]
        if not tx:
            L.append(f"None comes back in >= {need} videos.")
        elif ill > 0.6:
            L += ["**Verify by eye (drawn channel):** a character's mouth, eyes or hands moving can still pass for letters that appear - keep "
                  "a text device only when most cells of its montage show real words (like the graphic % below, this count is less reliable "
                  "on drawn scenes).", ""]
        for d in tx:
            L += _dev_lines(d, sid, nv, drawn=ill > 0.6)
        st = [d for d in ks("style") if d["kind"] != "text"]
        L += ["", f"## Recurring devices = the STYLE: one graphic in >= {need} of {nv} videos ({len(st)})", ""]
        if not st:
            L.append("None: no single graphic comes back in enough videos (SigLIP looks follow the content - a card about 1941 and one "
                     "about Troy look far apart). The mixed groups and text devices around this list and the sheets are where the style is.")
        for d in st:
            L += _dev_lines(d, sid, nv, drawn=ill > 0.6)
        mx = ks("mixed")
        if mx:
            L += ["", f"## Mixed groups: SEVERAL graphics in one group, each group in >= {need} of {nv} videos ({len(mx)})", "",
                  "The detector put shots of different graphics together here (the same subject - a logo, a game - on different cards, or "
                  "one kind of card in different layouts): NEVER build one template from a group. LOOK at its montage, name each graphic "
                  f"it holds, and build every graphic that comes back in >= {need} videos as its own device (seq / zoom on its times).", ""]
            for d in mx:
                L += _dev_lines(d, sid, nv, drawn=ill > 0.6)
        lo = ks("label only")
        if lo:
            L += ["", f"## Label only - unverified ({len(lo)})", "",
                  "Only the model's label repeats; the rows share no look - LOOK at the montage before building anything.", ""]
            for d in lo:
                L += _dev_lines(d, sid, nv, drawn=ill > 0.6)
        oc = ks("occasional")
        if oc:
            L += ["", f"## Occasional (in {'2' if need <= 3 else f'2-{need - 1}'} videos, under the {need}-video bar: build only if it fits)", ""]
            for d in oc:
                L += _dev_lines(d, sid, nv, drawn=ill > 0.6)
    one = ks("one-off")
    if one:
        L += ["", f"## One-offs (in 1 video only: not the style, skip unless the member asks) ({len(one)})", ""]
        for d in one[:25]:
            vn = next((v for v in sorted(d["videos"]) if v not in (d.get("once_in") or [])), sorted(d["videos"])[0])
            o = max(d["videos"][vn]["occ"], key=lambda o: o["hold"])
            L.append(f"- dev_{d['k']}: {d['label']} - v{vn} {o['w']} {_mmss(o['t'])} (src {_mmss(o['src'])}), {d['occurrences']}x, "
                     f"held {'>=' if o['ge'] else '~'}{_hs(o['hold'])} s")
        if len(one) > 25:
            L.append(f"- ... {len(one) - 25} more in channel_style.json")
    L += ["", "## Structure", ""]
    for d in ks("base layer"):
        L.append(f"- **Base layer, not a device**: '{d['label']}' (dev_{d['k']}, {d['frames']} frames in {d['n_videos']}/{nv} videos, "
                 f"{len(d.get('looks') or [])} looks): the channel's everyday picture, it is the footage - no template for it.")
    for n, s in S.items():
        pos = "; ".join(f"{w} ({_wname(w)}): {_pct(v['graphic_share'])} graphic time, {_pct(v['overlay_share'])} of the footage frames with overlays"
                        for w, v in s["positions"].items())
        L.append(f"- v{n} ({_mmss(s['duration'])}): base layer {_comp_line(s.get('base_layer') or {})}; "
                 + (f"first graphic at {_mmss(s['first_graphic']['t'])} ({s['first_graphic']['label']}); " if s.get("first_graphic") else "no graphic in the opening window; ")
                 + pos + (" [graphic % unreliable: drawn channel]" if ill > 0.6 else "")
                 + (f"; ends on: {s['ends_on']}" if s.get("ends_on") else "; ending not fetched (only the opening + the middle of this video)"
                    if s.get("ending_fetched") is False else ""))
        if s.get("chapters"):
            L.append(f"  - {s['chapters']} chapters (median {_mmss(s['chapter_median_s'])}): " + " / ".join(s["chapter_titles"][:10]))
    ref = lambda ds: ", ".join(f"dev_{d['k']}" for d in ds) or "none"
    L += ["", "## What to build", ""]
    if dverd == "drawn":                                    # (2026-11-15) the drawn path first, said where the build list starts
        L.append(f"- DRAWN CHANNEL: the drawn look first - `python -m app.reaper drawn {sid}` (a Stickman Studio look clone); the devices "
                 "below are the graphics that look carries as the engine's items. Templates only when the member keeps a catalog style "
                 f"(`python -m app.reaper drawn {sid} --keep`).")
    elif dverd == "look" or dv.get("off"):
        L.append(f"- {'3D-ANIMATED' if drawn_look_why(dv) == '3d' else 'DRAWN'} OR FILMED? LOOK at the sheets before building anything "
                 f"(`python -m app.reaper show {sid}` prints every path).")
    if any("tutorial" in w for w in out.get("warnings") or []):
        L.append("- A software tutorial / screen recording is not an edited video: there is no edit style to rebuild from it - ask the member "
                 "for a channel of finished videos before building anything.")
    if nv == 1:
        L += ["- ONE video only: every device is 'single' (never checked across videos) - build only what the sheets show again and again.",
              f"- Devices to look at first: {ref([d for d in devices if d.get('k') and d['class'] == 'single'][:6])}."]
    else:
        tone = [d for d in ks("style", "text") if (d.get("look_check") or {}).get("one") is not False]
        ttype = [d for d in ks("style", "text") if (d.get("look_check") or {}).get("one") is False]
        mx = ks("mixed")
        L += [f"- Templates for the STYLE graphics (one graphic in >= {need} videos: {ref([d for d in ks('style') if d['kind'] != 'text'])})"
              + (f" and the text graphics ({ref(tone)}{' - drawn channel: only those whose montage shows real words' if ill > 0.6 else ''})"
                 if tone else "")
              + ", in the card background + text accents above, held as long as listed (a hold marked >= "
              "was cut by a window edge: longer in the real video)."]
        if mx:
            L.append(f"- MIXED groups - several graphics each, every group in >= {need} videos, NEVER one template: "
                     + ", ".join(f"dev_{d['k']} ({(d.get('look_check') or {}).get('graphics') or '?'} graphics, research/dev_{d['k']}.jpg)" for d in mx)
                     + f". LOOK at each montage, split it by eye into its graphics, build every graphic that comes back in >= {need} "
                     "videos as its own device (one seen once: a one-off).")
        if ttype:
            L.append("- Text styles (the same letters in several graphics - the type of those graphics, not a template of their own): "
                     + ", ".join(f"dev_{d['k']} ({(d.get('look_check') or {}).get('graphics') or '?'} graphics)" for d in ttype) + ".")
        L += [f"- Check by eye before building (the sheets must show it repeats): "
              + (f"label-only {ref(ks('label only'))}; " if ks("label only") else "") + f"occasional {ref(ks('occasional'))}.",
              f"- Never: one-offs ({len(one)}), the base layer ({ref(ks('base layer'))}) - it is the footage itself."]
    L += [f"- Shot length: new scene every {ca.get('median')} s - the planner's `shot_len`; something new (a pop-in, a line of text) every {ca.get('unit_median')} s.",
          "- Never copy the channel's name, logo, watermark / bug, intro, music or footage (the video-reaper skill's rules)."]
    return "\n".join(L) + "\n"


def _hs(h):
    return "<1" if h < 1 else f"{h:.0f}"


def _wname(w):
    return {"w1": "opening", "w2": "middle", "w3": "ending", "full": "whole video"}.get(w, w)


def _dev_lines(d, sid, nv, drawn=False):
    occ_all = [o for v in d["videos"].values() for o in v["occ"]]
    ge = d.get("hold_ge") and d["hold_ge"] * 2 >= len(occ_all)
    head = (f"### dev_{d['k']}: {d['label']}  ({d['class']}, {d['kind']}, {d['n_videos']}/{nv} videos, {d['occurrences']} times, "
            f"held {'>=' if ge else '~'}{d['hold_median_s']} s")
    if d["kind"] == "text":
        head += f", text ~{d.get('size_pct')} % of the frame height, colour {d.get('colour')}"
    L = [head + (") - VERIFY BY EYE (drawn channel)" if drawn and d["kind"] == "text" else ")"), ""]
    if d.get("not_drawn"):
        info = f"Montage: `research/dev_{d['k']}.jpg` could not be drawn ({d['not_drawn']}) - look at its times below (strip, `zoom`)."
    else:
        info = f"Montage: `research/dev_{d['k']}.jpg`" + (" (pink box = the text that appeared)" if d["kind"] == "text" else
                                                          " (pink box = the overlay)" if d["kind"] == "overlay" else "") + "."
    if d["kind"] == "graphic" and d.get("labels"):
        info += " Model labels: " + ", ".join(f"{a} x{b}" for a, b in d["labels"]) + "."
    info += " Where: " + ", ".join(f"{w} ({_wname(w)}) x{c}" for w, c in sorted((d.get("where") or {}).items())) + "."
    if d.get("once_in"):
        info += f" Only one frame in v{', v'.join(map(str, d['once_in']))} (not counted)."
    L.append(info)
    lc = d.get("look_check") or {}
    sp = lc.get("spread")
    spw = (f"spread {sp[0]} / {sp[1]}" if isinstance(sp, (list, tuple)) and len(sp) == 2 else f"spread {sp}")
    if d["kind"] == "graphic" and d.get("looks"):
        if d["class"] == "mixed":
            L.append(f"Looks: MIXED - about {lc.get('graphics') or '?'} different graphics ({spw}; ONE graphic reads <= {LOOK_ONE} / "
                     f"{LOOK_SIG}): split it by eye - every graphic that comes back in enough videos is its own device.")
        elif (d["class"] in ("style", "base layer") and d.get("same_look_videos", 0) >= 2 and len(d["looks"]) == 1
              and lc.get("origin") not in ("label", "merged")):
            L.append(f"Look: the SAME look (one image cluster of whole shots) in v{'+v'.join(map(str, d['looks'][0]['videos']))} ({d['looks'][0]['frames']} frames)."
                     + (f" {lc['peeled']} shot(s) of other graphics left this group (listed elsewhere)." if lc.get("peeled") else ""))
        elif d["class"] == "style" and lc.get("one"):
            L.append(f"Look: ONE graphic in {d['n_videos']} videos - the same layout and kind of graphic ({spw}) while what it shows "
                     "changes (another article, logo or number: a template, its content a parameter)."
                     + (f" {lc['peeled']} shot(s) of other graphics left this group (listed elsewhere)." if lc.get("peeled") else ""))
        elif d["class"] == "label only":
            L.append(f"Looks: {len(d['looks'])} - only the model's label repeats; the rows share no look - LOOK before building.")
        elif lc.get("one") is False:
            L.append(f"Looks: about {lc.get('graphics') or '?'} different graphics ({spw}) - judge each by eye.")
        else:
            L.append(f"Looks: {len(d['looks'])} variant(s).")
    elif d["kind"] == "text" and lc.get("one") is False:
        L.append(f"A TYPE, not one graphic: these letters come back in about {lc.get('graphics') or '?'} different graphics ({spw}) - "
                 "the font / size / colour of those graphics, never a template of its own.")
    elif d["kind"] == "text" and lc.get("one"):
        L.append(f"One graphic ({spw}): the same text card in every row - a template of its own.")
    if d.get("entries"):
        L.append("Entry: " + "; ".join(f"{e} (x{n})" for e, n in d["entries"].items())
                 + " - the early frames of a build are its entry, not another device (seq strip shows it).")
    for vn, v in sorted(d["videos"].items()):
        occ = v["occ"]
        L.append(f"- v{vn}: " + ", ".join(f"`{o['w']}` {_mmss(o['t'])} (src {_mmss(o['src'])}, {'>=' if o['ge'] else ''}{_hs(o['hold'])} s)" for o in occ[:8])
                 + (f" ... +{len(occ) - 8}" if len(occ) > 8 else ""))
    o = max(occ_all, key=lambda o: o["hold"])
    vn = next(vn for vn, v in d["videos"].items() if o in v["occ"])
    L += [f"- strip: `python -m studio.reapchannel seq {sid} v{vn}_{o['w']} dev{d['k']}:{max(0, o['t'] - 1):.1f}:{min(12, o['hold'] + 2.5):.1f}`", ""]
    return L


def _refpath(sid, ref):
    ref = ref[:-4] if ref.endswith(".mp4") else ref
    f = _home(sid, "refs", ref + ".mp4")
    if not os.path.exists(f):
        sys.exit(f"no reference {ref} (files in {_home(sid, 'refs')}: v<N>_w<K>)")
    return f


def seq(sid, ref, specs):
    """4 fps strips of one reference window (Rona Studio's seq on refs/<ref>.mp4)"""
    f = _refpath(sid, ref)
    try:
        from app import reaper as R
        R.seq({"id": sid, "files": [os.path.relpath(f, _home(sid)).replace("\\", "/")]}, specs); return
    except SystemExit:
        raise
    except Exception:
        pass
    out = _home(sid, "research", "seq"); os.makedirs(out, exist_ok=True)
    for spec in specs:
        name, a, d = spec.split(":"); rows = (int(float(d) * 4) + 5) // 6
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", a, "-t", d, "-i", f, "-vf", f"fps=4,scale=320:-2,tile=6x{rows}", "-frames:v", "1",
                        os.path.join(out, name + ".jpg")], check=True)
        print(os.path.join(out, name + ".jpg"))


def zoom(sid, ref, ts):
    f = _refpath(sid, ref)
    out = _home(sid, "research"); os.makedirs(out, exist_ok=True)
    for t in ts:
        o = os.path.join(out, f"f_{ref}_{t}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", t, "-i", f, "-frames:v", "1", "-q:v", "3", o], check=True); print(o)


# ------------------------------------------------------------------ console
def _opt(a, flag, default=None, cast=str):
    if flag in a:
        i = a.index(flag)
        v = a[i + 1] if i + 1 < len(a) else None
        del a[i:i + 2]
        if v is None:
            sys.exit(f"{flag} needs a value")
        try:
            return cast(v)
        except ValueError:
            sys.exit(f"{flag} needs a number (got '{v}')")
    return default


def _flag(a, flag):
    if flag in a:
        a.remove(flag); return True
    return False


def _nums(v):
    return [int(x) for x in v.split(",") if x.strip()]


USAGE = {"seq": "python -m studio.reapchannel seq <id> <vN_wK> name:start:dur ...",
         "zoom": "python -m studio.reapchannel zoom <id> <vN_wK> <t> [<t> ...]"}


def main(argv):
    a = list(argv)
    cmd = a.pop(0) if a else "help"
    if cmd in ("help", "-h", "--help") or not a:
        print(__doc__); return
    if cmd == "pick" and "--videos" in a:                   # (2a-3) the winners of several channels (a niche study) into one request
        from studio import flags as _FL
        if not _FL.reaper_style():                          # (its members lens: nothing new while the niche study is off)
            sys.exit("pick --videos is Rona Studio's niche study's (BETA) - off on this PC")
        vids = _opt(a, "--videos") or ""; kind = _opt(a, "--kind") or "long"; name = _opt(a, "--name") or ""
        if kind not in ("long", "short"):
            sys.exit("--kind long|short")
        if not a or not os.path.exists(_home(a[0], "request.json")):
            sys.exit("pick <reaper id> --videos <id | link>,<id | link>...   (an existing request: python -m app.reaper list)")
        with _hold(a[0], "python -m studio.reapchannel pick --videos"):
            pick_videos(a[0], [x.strip() for x in vids.split(",") if x.strip()], kind=kind, label=name)
        return
    if cmd in ("pick", "all"):
        n = _opt(a, "--n", None, int); kind = _opt(a, "--kind"); months = _opt(a, "--months", 12, float)
        sid = _opt(a, "--id"); name = _opt(a, "--name"); seed = _opt(a, "--seed", "keep"); fresh = _flag(a, "--fresh")
        full = _flag(a, "--full"); spec = _opt(a, "--windows"); cap = _opt(a, "--cap", None, float)   # None = the plan for N
        every = _opt(a, "--every", 1.5, float); force = _flag(a, "--force"); again = _flag(a, "--again")
        if kind and kind not in ("long", "short"):
            sys.exit("--kind long|short")
        if seed not in ("keep", "skip"):
            sys.exit("--seed keep|skip")
        if not a:
            sys.exit("pick <reaper id | channel url | @handle | video url>")
        if not 0.5 <= every <= 10 or (cap is not None and cap <= 0) or months <= 0 or (n is not None and n < 1):
            sys.exit(f"--every 0.5-10, --cap / --months above 0, --n 1-{N_MAX}")
        known = a[0] if os.path.exists(_home(a[0], "request.json")) else (sid or _find_req(a[0], name))   # one run per request
        try:
            with (_hold(known, f"python -m studio.reapchannel {cmd}") if known else _nohold()):
                ch = pick(a[0], n=n, kind=kind, months=months, sid=sid, name=name, seed_mode=seed, fresh=fresh, again=again)
                if cmd == "all":
                    with _hold(ch["id"], "python -m studio.reapchannel all"):
                        fetch(ch["id"], full=full, spec=spec, cap=cap)
                        analyze(ch["id"], every=every, force=force)
        except _blocked_exc() as e:
            sys.exit(str(e))
        return
    sid = a.pop(0)
    if not re.fullmatch(r"[A-Za-z0-9_\-]{1,60}", sid):
        sys.exit(f"'{sid}' is not a Video Reaper id (python -m app.reaper list)")
    again = _flag(a, "--again")
    if cmd == "fetch":
        only = _opt(a, "--only", None, _nums); full = _flag(a, "--full")
        spec = _opt(a, "--windows"); cap = _opt(a, "--cap", None, float)       # None = the sampling plan for this many videos
        if cap is not None and cap <= 0:
            sys.exit("--cap needs a number of seconds above 0")
        if (full or spec is not None or cap is not None) and not again and analysed(_j(_home(sid, "request.json"))):
            sys.exit(f"[fetch] {sid} was analysed by the Channel Analyzer: --full / --windows / --cap would delete its windows and redo "
                     f"the analysis - step 2 builds from what is on disk (on purpose: add --again)")
        why = None if again else _analysed_refuses(sid, "fetch")
        if why:
            sys.exit(why)
        rq = _j(_home(sid, "request.json"))
        after = analysed(rq) and (again or swapped_since(sid, rq))
        with _hold(sid, "python -m studio.reapchannel fetch"):
            try:
                fetch(sid, full=full, spec=spec, cap=cap, only=only)
            except _blocked_exc() as e:
                sys.exit(str(e))
        if after:
            _report_again(sid)
        return
    if cmd == "swap":                                       # a studied video in another look: the bench's next one takes its place
        if not a or not re.fullmatch(r"\d{1,2}", a[0]):
            sys.exit(f"usage: python -m studio.reapchannel swap {sid} <N> \"<what differs>\"")
        n = int(a.pop(0))
        with _hold(sid, "python -m studio.reapchannel swap"):
            swap(sid, n, " ".join(a))
        return
    if cmd == "analyze":
        every = _opt(a, "--every", 1.5, float); force = _flag(a, "--force")
        if not 0.5 <= every <= 10:
            sys.exit("--every needs 0.5-10 (seconds between two studied frames)")
        if (force or every != 1.5) and not again and analysed(_j(_home(sid, "request.json"))):
            sys.exit(f"[analyze] {sid} was analysed by the Channel Analyzer: --force / another --every redoes the whole analysis - step 2 "
                     f"builds from what is on disk (python -m app.reaper show {sid}; on purpose: add --again)")
        why = None if again else _analysed_refuses(sid, "analyze", every)
        if why:
            sys.exit(why)
        rq = _j(_home(sid, "request.json"))
        after = analysed(rq) and (again or swapped_since(sid, rq))
        with _hold(sid, "python -m studio.reapchannel analyze"):
            analyze(sid, every=every, force=force)
        if after:
            _report_again(sid)
        return
    if cmd == "show":
        ch = _cj(sid)
        if not ch:
            sys.exit(f"no channel.json for {sid}")
        print(table(ch))
        for w in warnings(sid):
            print(f"WARNING: {w}")
        st = _home(sid, "research", "CHANNEL_STYLE.md")
        print(f"\nanalysis: {st}" if os.path.exists(st) else f"\nnot analysed yet: python -m studio.reapchannel analyze {sid}")
        lk = _j(_lock_path(sid))
        if lk and _lock_alive(lk):
            print(f"running now: {lk.get('what')} (pid {lk['pid']}, {(time.time() - lk['started']) / 60:.0f} min)")
        return
    if cmd in ("seq", "zoom"):
        if not a or (cmd == "seq" and len(a) < 2) or (cmd == "zoom" and len(a) < 2):
            sys.exit("usage: " + USAGE[cmd])
        (seq if cmd == "seq" else zoom)(sid, a[0], a[1:]); return
    sys.exit(f"unknown command {cmd}\n{__doc__}")


@contextmanager
def _nohold():
    yield


def _blocked_exc():
    try:
        from studio import nichefinder as NF
        return NF.YtBlocked
    except Exception:
        return RuntimeError


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
