# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LIVE CLIP WATCHER (Clipping Farm -> Stream -> Watch live) + GTA 6 STREAM FARM (V5.1, 2026-11-17): a live Twitch channel recorded
while it is live, its chat read like a logged-out viewer, a vertical clip cut about a minute after the chat explodes; when the stream
ends (or Stop) the recording becomes a normal Clipping Farm stream request ("reap my stream").

  python -m studio.livewatch start <twitch channel | url> --rights own|client|program [--quality 720p60|480p|best|1080p60]
         [--min 5] [--factor 2.5] [--before 20] [--after 10] [--max-h 8] [--grace 10] [--floor 6] [--context clip|gta6]
         [--game gta6|gta5] [--keep all|moments] [--stream-type gaming_cam|gaming|irl|chatting] [--title "..."]
         ASK the member whose stream it is first (their own / a client's / a clipping program that allows it) - never pick --rights
         yourself. A console start makes the Clipping Farm request too (like the page's Watch live). --stream-type: gaming_cam by
         default (the quick clips keep the whole picture); irl / chatting = a centre crop - only for a stream with no game on it.
  python -m studio.livewatch status [<slug>]        RECORDING / RECONNECTING / WAITING / FINISHING / ENDED / STOPPED + one VERDICT
  python -m studio.livewatch list                   one line per watch, live first
  python -m studio.livewatch stop <slug> | all      the recording becomes the stream request (all: every watch + the brain)
  python -m studio.livewatch resume <slug>          a watch whose process is gone carries on (what it recorded is kept)
  python -m studio.livewatch moments <slug>         the watcher's moments (rec seconds = podcast.mp4 / stream_audio.m4a seconds)
  python -m studio.livewatch cut <slug> <moment id> | <a>-<b>    a clip of a moment the watcher listed (or of any part)
  python -m studio.livewatch finish <slug>          the hand-off again (idempotent: chat.json, podcast.mp4 / stream_audio.m4a, the request)
  python -m studio.livewatch run <slug>             (the watch process itself - started detached by start / resume)
  python -m studio.livewatch brain                  (the shared brain process - started by the first watch)

A watch is ITS OWN detached process (studio.detach: no window, its own process group; a studio restart or an update never stops it;
output in projects/<slug>/live.log) - never a Claude background task. "Is my stream stuck?" = python -m app.status check <slug>.
Threads of the watch process: the supervisor (stop flag, heartbeat live/beat.json every 5 s, disk floor every 30 s, max hours, the
request card's line, the Twitch title / category every 10 min, keep-awake), the recorder (studio.livesrc), the probe (each closed part:
its exact duration + its loudness), the chat (studio.livechat: anonymous IRC), the spike thread (10-s buckets, the live rule, the
moments) and the cutter (one quick 9:16 clip at a time: score >= 3.5, <= 15 an hour, >= 60 s apart; the others are listed with a Cut
button). Files: live/watch.json (config + lifecycle), live/beat.json, live/stop.flag, rec/ (studio.livesrc), chat_live.jsonl,
moments_live.json, live_clips/mNNNN.mp4 (+ .jpg poster, .srt from the brain), chat.json + the hand-off at the end.
ONE process per watch: it holds live/.run.lock (an OS lock, freed by the OS when it ends) for its whole life - is_alive() is that
lock, never the heartbeat's age (a PC that slept, a long hand-off), so the watchdog never starts a second run on the same folder;
the hand-off from another process (stop of a stuck watch, `finish`, a manual cut) takes the same lock.

Numbers (DESIGN section 11): parts 60 s; quality 720p60 (Clipping Farm, the whole stream kept) / 1080p60 (GTA); max 8 h / 12 h; disk
floor 6 GB (stop) / 10 GB (warn); offline grace 10 min (60 min before the stream's first second: a watch started early);
at most 6 watches at once; heartbeat stale after 30 s; Stop: the threads end within 15 s, the quick cuts of the last minute still
come, then the hand-off - never killed while it makes the stream request (its heartbeat goes on); a watch stuck before that is
killed at 30 s; at most 5 automatic restarts an hour. Test seams: studio.livesrc / studio.livechat + RONA_LIVE_FREE_GB_FAKE,
RONA_LIVE_AUDIO_FIRST_S, RONA_LIVE_NO_BRAIN=1 (no brain process), RONA_LIVE_NET_GUARD=1, RONA_LIVE_HANDOFF_SLOW_S (a slow join),
RONA_LIVE_RUN_WAIT_S (how long a run waits for the run lock)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import collections, contextlib, glob, json, os, queue, re, shutil, subprocess, sys, threading, time, traceback, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
MAX_WATCHES = 6
BEAT_S, STALE_S = 5.0, 30.0
FLOOR_GB, WARN_GB = 6.0, 10.0
MAX_H = {"clip": 8.0, "gta6": 12.0}
GRACE_MIN = 10.0
START_GRACE_MIN = 60.0                                    # a watch started before the stream: it waits this long for the stream to start
QUICK_SCORE, QUICK_PER_H, QUICK_GAP = 3.5, 15, 60.0
CUT_TAIL_S = 60.0                                         # Stop / the end: quick cuts still start for this long, then the hand-off
BRAIN_EVERY_S = 60.0                                      # each watch checks the shared brain runs (it restarts it when it ended)
RESTARTS_H = 5
MAX_MOMENT = 45.0
PENDING_S = 15 * 60.0                                     # a chat moment whose Twitch second the recording never reached: "gap" after this
FINISH_MAX_S = 6 * 3600.0                                 # Stop waits this long at most for a hand-off that works (its heartbeat goes on)
LEN_TOL_S = 5.0                                           # a part's measured length this far from its segments' EXTINF sum: impossible
#                                                           (the probe thread AND the hand-off: the playlist's own lengths then)
RIGHTS = "Only streams you own, a client's, or a clipping program that allows it."
READ_ONLY = ("The watcher watches like a logged-out viewer: it never uses your Twitch account and never writes in the chat. Ad breaks "
             "are not recorded.")
READ_ONLY_YT = ("The watcher watches like a logged-out viewer: it never uses your YouTube or Google account and never writes in the "
                "chat. YouTube's ads are never recorded.")


def read_only(site="twitch"):
    return READ_ONLY_YT if site == "youtube" else READ_ONLY


def where(w):
    """the stream a watch reads, in plain words: twitch.tv/<login> | youtube.com/@handle (a video: youtube.com/watch?v=<id>)"""
    lg = str((w or {}).get("login") or "")
    if (w or {}).get("site") == "youtube":
        return f"youtube.com/watch?v={lg[2:]}" if lg.startswith("v:") else (f"youtube.com/channel/{lg}" if lg.startswith("UC")
                                                                            else f"youtube.com/{lg}")
    return f"twitch.tv/{lg}"
RIGHTS_KEYS = ("own", "client", "program")
RIGHTS_WORDS = {"own": "your own stream", "client": "a client's stream", "program": "a clipping program that allows it"}
SLUG_RX = re.compile(r"[a-z0-9][a-z0-9_-]{2,70}")
MID_RX = re.compile(r"m\d{4}")


def P(slug, *a):
    if not SLUG_RX.fullmatch(str(slug or "")):
        raise SystemExit(f"not a watch: {slug!r}")
    return os.path.join(PROJ, slug, *a)


def _rj(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _wj(p, obj):
    from studio.livesrc import wj
    wj(p, obj)


def free_gb():
    v = os.environ.get("RONA_LIVE_FREE_GB_FAKE")
    if v:
        return float(v)
    try:
        return shutil.disk_usage(PROJ if os.path.isdir(PROJ) else ROOT).free / 1e9
    except OSError:
        return 99.0


def audio_first_s():
    v = os.environ.get("RONA_LIVE_AUDIO_FIRST_S")
    if v:
        return float(v)
    try:
        from app.podcast import AUDIO_FIRST_S
        return float(AUDIO_FIRST_S)
    except Exception:                                     # noqa: BLE001
        return 90 * 60.0


def hms(s):
    s = int(max(0, s or 0))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def _alive(pid):
    if not pid:
        return False
    from studio.joblock import _alive as a
    try:
        return a(int(pid))
    except (TypeError, ValueError):
        return False


# ------------------------------------------------------------------------------------------------ the run lock (one process per watch)
class RunLock:
    """live/.run.lock: an OS lock (Windows msvcrt.locking, Mac fcntl.flock) held by the ONE process that works on a watch - the
    watch process for its whole life (recording + hand-off), or a hand-off / cut run from another process while none runs. The OS
    frees it the moment the holder ends (a crash, a kill, a PC restart), so it never stays stuck and a pid another program reused
    never counts. Before (2026-11-17 review): a watch whose heartbeat was 2 min old - a PC that slept, a long hand-off - counted as
    dead while its process lived, and the watchdog started a SECOND run on the same folder (two recorders, a truncated part, a watch
    stuck in "finishing")"""

    def __init__(self, slug):
        self.path, self.fh = P(slug, "live", ".run.lock"), None

    def _try(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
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
            time.sleep(0.2)
        return True

    def release(self):
        fh, self.fh = self.fh, None
        if fh is None:
            return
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
        with contextlib.suppress(OSError):
            fh.close()


_HELD = {}                                                # slug -> this process's RunLock while it holds it


def run_held(slug):
    """True while a process holds the watch's run lock (this one included)"""
    if slug in _HELD:
        return True
    if not os.path.exists(P(slug, "live", ".run.lock")):
        return False
    lk = RunLock(slug)
    if lk.acquire(0.0):                                   # (free: nobody works on it - given back at once)
        lk.release()
        return False
    return True


@contextlib.contextmanager
def holding(slug, wait=30.0, what="the watch"):
    """with holding(slug): ... - this process works on the watch (held already by this process: nested, kept); another process holds
    it -> SystemExit with plain words"""
    if slug in _HELD:
        yield _HELD[slug]
        return
    lk = RunLock(slug)
    if not lk.acquire(wait):
        raise SystemExit(f"{slug}: another process works on this watch right now ({what} waits for it) - python -m studio.livewatch "
                         f"status {slug}")
    _HELD[slug] = lk
    try:
        yield lk
    finally:
        _HELD.pop(slug, None)
        lk.release()


# ------------------------------------------------------------------------------------------------ watch.json
class _WLock:
    def __init__(self, slug):
        self.f = P(slug, "live", ".watch.lock")

    def __enter__(self):
        from studio.fslock import drop_stale, excl_open
        end = time.time() + 10
        while True:
            try:
                fd = excl_open(self.f)
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    old = time.time() - os.path.getmtime(self.f) > 15
                except OSError:
                    old = True
                if (old and drop_stale(self.f)) or time.time() > end:
                    if time.time() > end:
                        return self                       # (never blocks the watcher: a stuck lock file is ignored)
                    continue
                time.sleep(0.05)

    def __exit__(self, *a):
        with contextlib.suppress(OSError):
            os.remove(self.f)


def wjson(slug):
    return _rj(P(slug, "live", "watch.json"), {}) or {}


def wupd(slug, **ch):
    """read-modify-write of live/watch.json (the watch process, the stop command and resume all write it)"""
    with _WLock(slug):
        w = wjson(slug)
        w.update(ch)
        _wj(P(slug, "live", "watch.json"), w)
        return w


def beat(slug):
    return _rj(P(slug, "live", "beat.json"), {}) or {}


SPAWN_S = 90.0                                            # a process start() spawned that has not taken the run lock yet (startup)


def is_alive(slug, w=None, b=None):
    """a process works on the watch: it holds live/.run.lock (an OS lock - never an old heartbeat or a reused pid), or start() spawned
    it less than SPAWN_S ago and it is still starting (python + streamlink imports) - never judged by the heartbeat's age"""
    if run_held(slug):
        return True
    w = w if w is not None else wjson(slug)
    pid = w.get("pid")
    return bool(pid) and time.time() - float(w.get("spawned") or 0) < SPAWN_S and _alive(pid)


def watches():
    """every watch on this PC (newest first) -> [watch.json + "slug"]"""
    out = []
    for p in glob.glob(os.path.join(PROJ, "*", "live", "watch.json")):
        w = _rj(p, None)
        if isinstance(w, dict) and w.get("slug"):
            out.append(w)
    out.sort(key=lambda w: -(w.get("created") or 0))
    return out


def live_watches():
    """the watches still on (want on, not ended)"""
    return [w for w in watches() if w.get("want") == "on" and w.get("state") not in ("ended", "error")]


# ------------------------------------------------------------------------------------------------ create / start
def new_slug(login):
    """projects/<login[:20]>-live-<4 hex> that does not exist yet (members watch the same streamer day after day: a repeat watch
    never lands in an old folder - its job.json / watch.json / parts / moments)"""
    base = f"{re.sub(r'[^a-z0-9_]', '', (login or '').lower())[:20] or 'stream'}-live-"
    for _ in range(200):
        slug = base + uuid.uuid4().hex[:4]
        if not os.path.exists(os.path.join(PROJ, slug)):
            return slug
    return base + uuid.uuid4().hex[:12]


def create(login, context="clip", rights="client", slug=None, quality=None, min_=5, factor=2.5, before=20.0, after=10.0,
           max_h=None, grace_min=GRACE_MIN, floor_gb=FLOOR_GB, game=None, keep=None, request=None, display=None, stream_type=None,
           start_grace_min=None, extra=None, site="twitch"):
    """live/watch.json of a new watch (its folder: projects/<login>-live-<4 hex>, or the request's own) -> the watch dict. extra: more
    keys for watch.json (the Live now block's Farm it: {"via": "hunt"}). site "youtube" (login = studio.livesrc.parse_youtube's key):
    only while YouTube Live is unlocked (livesrc.yt_unlocked) - else refused in plain words"""
    from studio import livesrc as S
    if rights not in RIGHTS_KEYS:
        raise SystemExit("whose stream is it? --rights own | client | program (ask the member - never pick it yourself)")
    site = site if site in S.SITES else "twitch"
    if site == "youtube" and not S.yt_unlocked():
        raise SystemExit("YouTube lives cannot be watched yet - coming soon (Twitch channels can)")
    context = "gta6" if context == "gta6" else "clip"
    slug = slug or new_slug(login)
    os.makedirs(P(slug, "live"), exist_ok=True)
    q = quality if quality in S.QUALITY else ("1080p60" if context == "gta6" else "720p60")
    w = {"v": 1, "slug": slug, "site": site, "login": login, "url": S.channel_url(login, site),
         "display": display or (("YouTube live" if str(login).startswith("v:") else login) if site == "youtube" else login),
         "context": context, "game": (game if game in ("gta6", "gta5") else None) if context == "gta6" else None,
         "rights": rights, "rights_line": RIGHTS, "rights_at": time.time(),
         "quality": q, "q_got": None, "min": max(2, min(200, int(min_ or 5))), "factor": max(1.5, min(5.0, float(factor or 2.5))),
         "before": max(5.0, min(60.0, float(before or 20))), "after": max(5.0, min(30.0, float(after or 10))),
         "max_h": max(0.001, min(24.0, float(max_h if max_h is not None else MAX_H[context]))),
         "floor_gb": max(0.5, min(100.0, float(floor_gb or FLOOR_GB))),
         "keep": keep if keep in ("all", "moments") else ("moments" if context == "gta6" else "all"), "buffer_min": 45,
         "grace_min": max(0.05, min(60.0, float(grace_min if grace_min is not None else GRACE_MIN))),
         "start_grace_min": max(0.05, min(240.0, float(start_grace_min if start_grace_min is not None else
                                                       max(START_GRACE_MIN, float(grace_min if grace_min is not None else GRACE_MIN))))),
         "request": request,
         "stream_type": stream_type or ("gaming_cam" if context == "gta6" else None),
         "want": "on", "state": "starting", "why": None, "created": time.time(), "started": 0, "ended": 0, "pid": 0, "restarts": [],
         "meta": [], "handoff": None}
    if extra:
        w.update({k: v for k, v in extra.items() if k not in w})
    _wj(P(slug, "live", "watch.json"), w)
    return w


def start(slug, say=print):
    """the watch's detached process (python -m studio.livewatch run <slug>) -> pid"""
    from studio import detach
    w = wjson(slug)
    if not w:
        raise SystemExit(f"no watch {slug}")
    if is_alive(slug, w):
        return w.get("pid")
    with contextlib.suppress(OSError):
        os.remove(P(slug, "live", "stop.flag"))
    wupd(slug, want="on")
    pid = detach.relaunch(slug, "studio.livewatch", ["run", slug], "live", root=ROOT)
    wupd(slug, pid=pid, spawned=round(time.time(), 1))
    _brain(say)
    return pid


def _brain(say=print):
    """the shared brain runs (captions, the GTA idea filing, the watchdog) - started when it does not; never a blocker"""
    if os.environ.get("RONA_LIVE_NO_BRAIN") == "1":
        return None
    try:
        from studio import livebrain
        return livebrain.ensure()
    except Exception as e:                                # noqa: BLE001 - the brain is a help, never a blocker
        say(f"[live] the brain did not start: {e}")
        return None


# ------------------------------------------------------------------------------------------------ the watch process
class Watch:
    def __init__(self, slug):
        from studio import livechat as LC, livesrc as S
        self.slug, self.pd = slug, P(slug)
        self.cfg = wjson(slug)
        if not self.cfg:
            raise SystemExit(f"no watch {slug}")
        self.login = self.cfg["login"]
        self.stop_ev, self.why, self.lock = threading.Event(), None, threading.RLock()
        self.probe_q = queue.Queue()
        self.seg_cv = threading.Condition()
        self.writer = S.PartWriter(P(slug, "rec"), on_close=self.probe_q.put, on_segment=self._on_seg)
        self.chat = LC.ChatLog(P(slug, "chat_live.jsonl"))
        self.buckets = LC.Buckets()
        self.hist = collections.deque(maxlen=18)          # (k, count) of the last closed buckets the chat was up for (the 3-min median)
        self.chat_st = {"state": "connecting", "tls": None, "tls_blocked": False, "n": self.chat.n, "ended": False,
                        "t": collections.deque(maxlen=4000)}   # (n: a resumed run counts on from what chat_live.jsonl holds)
        mj = _rj(P(slug, "moments_live.json"), {}) or {}
        self.moments = [m for m in mj.get("moments") or [] if isinstance(m, dict) and MID_RX.fullmatch(str(m.get("id")))]
        self.mid = max([int(m["id"][1:]) for m in self.moments] + [0]) + 1
        self.quick = [m["made"] for m in self.moments if m.get("clip") and m.get("auto")]
        self.k_closed = None
        self.db_prev = None
        self.grace_s = float(self.cfg.get("grace_min") or GRACE_MIN) * 60.0
        self.start_grace_s = float(self.cfg.get("start_grace_min") or max(START_GRACE_MIN, self.grace_s / 60.0)) * 60.0
        self.site = self.cfg.get("site") if self.cfg.get("site") in S.SITES else "twitch"
        self.rec = S.Recorder(self.login, self.cfg.get("quality") or "720p60", self.writer, self._rec_report, grace_s=self.grace_s,
                              start_grace_s=self.start_grace_s, site=self.site)
        if self.site == "youtube":                        # (YouTube's live chat, read like a logged-out viewer: studio.livechat_yt)
            from studio import livechat_yt as YC
            self.irc = YC.YtChat(self._yt_video, self._on_msg, self._on_event, self.stop_ev)
        else:
            self.irc = LC.IrcClient(self.login, self._on_msg, self._on_event, self.stop_ev)
        self.threads = {}
        self.meta_at = 0.0
        self.kbps = collections.deque(maxlen=30)
        self.cut_until = None                             # stopping: quick cuts still START until this time, then none
        self.handoff = False                              # the hand-off owns moments_live.json now (a late cutter never writes it)
        self.stop_at = None                               # the time the watch began to stop (the chat's last word on the stream)
        self.q_said = None                                # (the quality live.log named last)
        self.started = time.time()
        self.last_beat = self.last_disk = self.last_req = self.last_prune = self.last_brain = 0.0

    # ---- callbacks
    def _yt_video(self):
        """the YouTube video the watch records now (its chat is that video's): a video link's own id, else the id the recorder's
        last resolve read (a channel's live: a stream it restarts is a new video - the chat follows it); None until known"""
        if str(self.login).startswith("v:"):
            return self.login[2:]
        return (self.rec.meta or {}).get("id") or None

    def _on_seg(self, line):
        with self.seg_cv:
            self.seg_cv.notify_all()

    def _rec_report(self, state, **k):
        ch = {}
        if state in ("recording", "reconnecting", "waiting"):
            ch["state"] = state
        if k.get("q_got"):
            ch["q_got"] = k["q_got"]
        if k.get("meta"):
            self._meta(k["meta"])
        if state == "waiting":
            ch["offline_until"] = k.get("until")
        if state == "recording":
            ch.update(offline_until=None, q_px=k.get("q_px"), q_note=k.get("q_note"))
            said = (k.get("q_got"), k.get("q_px"), k.get("q_note"))
            if said != self.q_said:                       # live.log says which quality it records (once, and on every change)
                self.q_said = said
                print(f"[live] recording {k.get('q_got')}" + (f" = {k['q_px']}" if k.get("q_px") and k["q_px"] != k.get("q_got") else "")
                      + (f" - {k['q_note']}" if k.get("q_note") else ""), flush=True)
        if ch:
            wupd(self.slug, **ch)
        if k.get("msg"):
            print(f"[live] {state}: {k['msg']}", flush=True)

    def _meta(self, meta):
        if not meta:
            return
        w = wjson(self.slug)
        tl = w.get("meta") or []
        cur = {"title": meta.get("title"), "category": meta.get("category")}
        if not tl or {k: tl[-1].get(k) for k in ("title", "category")} != cur:
            with self.writer.lock:                        # (the newest recorded second - never this PC's clock against Twitch's)
                rec, last = self.writer.clock.length(), (self.writer.clock.segs[-1]["pdt"] if self.writer.clock.segs else None)
            tl.append(dict(cur, wall=round(last, 1) if last else None, rec=round(rec, 1), seen=round(time.time(), 1)))
            ch = {"meta": tl[-200:]}
            if meta.get("author") and (w.get("display") in (None, "", w.get("login"), "YouTube live")):   # (a YouTube video's
                #                                           watch: its channel's name once the recorder read it - the clips' credit)
                ch["display"] = meta["author"]
            wupd(self.slug, **ch)

    def _on_msg(self, m, arrival):
        from studio import livechat as LC
        if not LC.counted(m):
            return
        if m.get("w") is None:
            m["w"] = arrival
        self.chat.add(m)
        self.buckets.add_msg(m, arrival)
        self.chat_st["n"] += 1
        self.chat_st["t"].append(arrival)

    def _on_event(self, kind, **k):
        if kind in ("state", "down_span") and self.chat_st.get("ended"):
            return                                        # (the watch stops: its own stop closed the chat - no chat outage. The state
            #                                               it had stays for the last parts' loudness rule; status: "ended with the watch")
        if kind == "state":
            self.chat_st.update(state=k.get("state"), tls=k.get("tls"), tls_blocked=bool(k.get("tls_blocked")))
            self.buckets.set_state(k.get("state") == "ok", k.get("since"))   # (the buckets closing while it is down stay out)
        elif kind == "down_span":
            self.buckets.mark_down(k["a"], k["b"])
        elif kind == "notice":
            self.buckets.add_notice(k.get("w"))
        elif kind == "clearmsg":
            self.chat.drop_id(k.get("id"))
        elif kind == "clearchat":
            if k.get("login"):
                self.chat.drop_login(k["login"])
            else:
                self.chat.drop_since((k.get("w") or time.time()) - 60)
        elif kind == "gone":
            self.chat_st.update(state="down", gone=True)

    # ---- moments
    def _save_moments(self):
        with self.lock:
            if self.handoff:                              # (the hand-off owns moments_live.json now: a late cut never overwrites
                return                                    #  its re-timed moments)
            _wj(P(self.slug, "moments_live.json"),
                {"watch": self.slug, "clock": "rec seconds (= chat.json t = podcast.mp4 / stream_audio.m4a seconds)",
                 "moments": self.moments})

    def _gap_kind(self, t):
        for e in self.writer.parts:
            if abs(float(e.get("t0") or 0) - t) < 0.6 and (e.get("gap_before") or [0, None])[1]:
                return e["gap_before"][1]
        op = self.writer.open
        if op and (op.get("gap_before") or [0, None])[1]:
            return op["gap_before"][1]
        return "drop"

    def _new_moment(self, kind, t, wall, score, chips, why, flag=None, k=None, chat=None):
        b4, af = float(self.cfg["before"]), float(self.cfg["after"])
        m = {"id": f"m{self.mid:04d}", "kind": kind, "t": round(t, 2), "a": round(max(0.0, t - b4), 2), "b": round(t + af, 2),
             "wall": round(wall, 3) if wall else None, "score": round(score, 2), "why": why, "chips": chips, "chat": chat,
             "state": "waiting", "clip": None, "poster": None, "srt": None, "made": round(time.time(), 1), "k_last": k, "auto": None}
        if flag == "gap":                                 # the chat reacted to seconds this recording does not have
            m.update(state="ad" if self._gap_kind(t) == "ad" else "gap", settled=round(time.time(), 1))
        self.mid += 1
        self.moments.append(m)
        return m

    def _spikes(self, now=None):
        from studio import livechat as LC
        purge = self.buckets.take_purge()
        if purge:                                         # (a down span learned only now - the silence before a dead link was
            self.hist = collections.deque([(k, c) for k, c in self.hist if not self.buckets.overlaps(k, purge)], maxlen=18)
        for k, bk, down in self.buckets.close(now or time.time()):   # noticed: its empty buckets leave the 3-min history)
            self.k_closed = k
            if down:                                      # (the chat was not connected: never an empty bucket in the history - the
                continue                                  #  normal chat after an outage would look like a x10 spike)
            res = LC.spike_rule([c for _, c in self.hist], bk["c"], bk["e"], bk["callers"], bk["n"], self.cfg.get("min") or 5,
                                self.cfg.get("factor") or 2.5)
            self.hist.append((k, bk["c"]))
            if not res:
                continue
            w0 = k * self.buckets.size
            with self.writer.lock:
                t, flag = self.writer.clock.rec_of_wall(w0)
            if t is None:
                continue
            chips = [{"k": "chat", "x": res["x"], "n": res["n"], "base": res["base"]}]
            why = [f"chat x{res['x']:.1f} ({res['n']} in 10 s, usual {res['base']:.0f})"]
            if res["emote"] >= 0.4:
                chips.append({"k": "emote", "p": res["emote"]})
                why.append(f"emotes {res['emote'] * 100:.0f}%")
            if res["calls"]:
                chips.append({"k": "call", "n": res["calls"]})
                why.append(f"'clip it' x{res['calls']}")
            with self.lock:
                last = next((m for m in reversed(self.moments) if m["kind"] in ("chat", "call")), None)
                if last and last.get("k_last") is not None and 0 < k - last["k_last"] <= 2 and last["state"] == "waiting" \
                        and not last.get("settled"):
                    last["b"] = round(min(last["a"] + MAX_MOMENT, max(last["b"], t + float(self.cfg["after"]))), 2)
                    last["k_last"] = k
                    if res["score"] > last["score"]:
                        last.update(score=res["score"], chips=chips, why=why, chat=res)
                elif not (last and t - last["t"] < 30):
                    self._new_moment("call" if res["calls"] >= 2 and "chat" not in res["kinds"] else "chat", t, w0, res["score"],
                                     chips, why, flag, k, res)
                self._save_moments()
        self._settle(now)

    def _settle(self, now=None):
        """a moment the next 2 buckets can no longer extend: decide its quick clip - once the recording has REACHED the moment's
        Twitch second. Until then (an ad break or a drop holds the recording; the live edge) its rec time is only a guess: it waits.
        Then "ad" / "gap" when that second was not recorded - never a clip of the seconds before an ad, labelled as the moment"""
        now = now or time.time()
        changed = False
        with self.lock:
            for m in self.moments:
                if m["state"] != "waiting" or m.get("settled"):
                    continue
                if m["kind"] in ("chat", "call") and self.k_closed is not None and m.get("k_last") is not None \
                        and self.k_closed < m["k_last"] + 2 and m["b"] - m["a"] < MAX_MOMENT:
                    continue
                if m.get("wall") and m["kind"] in ("chat", "call"):     # the clock knows more now: the Twitch time again
                    with self.writer.lock:
                        t, flag = self.writer.clock.rec_of_wall(m["wall"])
                    if flag in ("after", "before"):       # the recording has not got there (yet): wait - until the watch ends or
                        over = self.stop_ev.is_set() and not self.rec_running()     # PENDING_S passed (the stream never came back)
                        if not over and now - float(m.get("made") or now) < PENDING_S:
                            m["pending"] = True
                            continue
                        m.update(state="gap", settled=round(now, 1), pending=False, fail="not recorded")
                        changed = True
                        continue
                    m.pop("pending", None)
                    if flag == "gap":
                        m.update(state="ad" if self._gap_kind(t) == "ad" else "gap", settled=round(now, 1))
                        changed = True
                        continue
                    if t is not None and abs(t - m["t"]) > 0.05:
                        d = t - m["t"]
                        m.update(t=round(t, 2), a=round(max(0.0, m["a"] + d), 2), b=round(m["b"] + d, 2))
                m["settled"] = round(now, 1)
                self.quick = [x for x in self.quick if now - x < 3600]
                ok = m["score"] >= QUICK_SCORE and len(self.quick) < QUICK_PER_H and self._gap_ok(m)
                m["auto"] = bool(ok)
                m["state"] = "cutting" if ok else "skipped"
                if ok:
                    self.quick.append(now)
                changed = True
            if changed:
                self._save_moments()

    def _gap_ok(self, m):
        """a quick clip at least QUICK_GAP (60 s) from every other quick clip - the settle AND the loudness upgrade (2026-11-17 live
        test: the upgrade skipped the rule and cut m0002 40 s after m0001, the same scene, windows overlapping by 5 s)"""
        return all(abs(float(m["t"]) - float(x["t"])) >= QUICK_GAP for x in self.moments if x.get("auto") and x is not m)

    def _kind(self):
        st = self.cfg.get("stream_type")
        if not st and self.cfg.get("request"):
            st = ((_rj(P(self.slug, "job.json"), {}) or {}).get("options") or {}).get("stream_type")
        return "crop916" if st in ("irl", "chatting") else "v916"

    def _cut_one(self, m):
        """one quick clip: the index must reach b + 0.5 s (60 s; while an ad break / a reconnect holds the recording, up to 10 min;
        a stream that drops: cut what exists), then the moment's Twitch time once more - no clip for seconds that were not recorded"""
        from studio import livecut as LC
        rec = P(self.slug, "rec")
        timed = bool(m.get("wall") and m["kind"] in ("chat", "call"))
        t_start = time.time()
        with self.seg_cv:
            while True:
                with self.writer.lock:
                    have, ad = self.writer.clock.length(), self.writer.ad_now
                    t, flag = self.writer.clock.rec_of_wall(m["wall"]) if timed else (None, None)
                b = m["b"] + (t - m["t"] if (t is not None and flag is None) else 0.0)
                pending = flag in ("after", "before")     # (its own second is not recorded yet)
                if not pending and have >= b + 0.5:
                    break
                if self.stop_ev.is_set() and not self.rec_running():
                    break
                el = time.time() - t_start
                held = ad or self.rec.state in ("reconnecting", "waiting")
                if el >= 600 or (el >= 60 and not (pending and held)):
                    break
                self.seg_cv.wait(1.0)
        if timed:
            with self.writer.lock:
                t, flag = self.writer.clock.rec_of_wall(m["wall"])
            if flag in ("gap", "after", "before"):        # (an ad break / a drop under it - "after": the recording never got there)
                with self.lock:
                    m["state"] = ("ad" if self._gap_kind(t) == "ad" else "gap") if flag == "gap" else "gap"
                    self._save_moments()
                return
            if t is not None and abs(t - m["t"]) > 0.05:
                d = t - m["t"]
                with self.lock:
                    m.update(t=round(t, 2), a=round(max(0.0, m["a"] + d), 2), b=round(m["b"] + d, 2))
        os.makedirs(P(self.slug, "live_clips"), exist_ok=True)
        out = P(self.slug, "live_clips", f"{m['id']}.mp4")
        try:
            with LC.cut_lock(self.pd):
                ok, why = LC.cut(rec, m["a"], m["b"], out, self._kind())
                if ok:
                    LC.poster(out, max(0.0, m["t"] - m["a"]), P(self.slug, "live_clips", f"{m['id']}.jpg"))
        except Exception as e:                            # noqa: BLE001
            ok, why = False, str(e)[:160]
        with self.lock:
            if ok:
                m.update(state="cut", clip=f"live_clips/{m['id']}.mp4", poster=f"live_clips/{m['id']}.jpg", cut_at=round(time.time(), 1))
            else:
                m.update(state="failed", fail=why)
            self._save_moments()
        print(f"[live] {m['id']} {'cut' if ok else 'not cut: ' + why} ({hms(m['a'])}-{hms(m['b'])})", flush=True)

    def _requests(self):
        """manual cuts the page / console asked for (live/cut_req/*.json: {mid} or {a, b})"""
        d = P(self.slug, "live", "cut_req")
        for f in sorted(glob.glob(os.path.join(d, "*.json"))):
            r = _rj(f, {}) or {}
            with contextlib.suppress(OSError):
                os.remove(f)
            with self.lock:
                m = next((x for x in self.moments if x["id"] == r.get("mid")), None) if r.get("mid") else None
                if m is None and r.get("a") is not None and r.get("b") is not None:
                    a, b = float(r["a"]), float(r["b"])
                    wall = self.writer.clock.wall_of_rec((a + b) / 2)
                    m = self._new_moment("manual", (a + b) / 2, wall, 0.0, [{"k": "manual"}], ["asked for"])
                    m.update(a=round(max(0.0, a), 2), b=round(b, 2))
                if m and m["state"] in ("skipped", "failed", "waiting"):
                    m.update(state="cutting", settled=round(time.time(), 1), manual=True)
                self._save_moments()

    def t_cutter(self):
        """one cut at a time. Once the watch stops, cuts still START for CUT_TAIL_S (the moments of the last minute get their clip),
        then none: the hand-off waits for this thread and then owns moments_live.json (the moments left keep a Cut button)"""
        while True:
            stopping = self.stop_ev.is_set()
            if not stopping or time.time() < (self.cut_until or 0.0):
                self._requests()
                with self.lock:
                    m = next((x for x in self.moments if x["state"] == "cutting"), None)
                if m:
                    self._cut_one(m)
                    continue
            if stopping:
                return
            time.sleep(0.5)

    def t_spikes(self):
        while not self.stop_ev.is_set():
            try:
                self._spikes()
            except Exception:                             # noqa: BLE001
                traceback.print_exc()
            self.stop_ev.wait(1.0)

    def t_probe(self):
        from studio import livecut as LC
        while True:
            try:
                e = self.probe_q.get(timeout=1.0)
            except queue.Empty:
                if self.stop_ev.is_set() and not self.rec_running():
                    return
                continue
            path = P(self.slug, "rec", e["file"])
            try:                                          # (an fMP4 part on Twitch's own clock: its length, never its end time)
                d = LC.probe_dur(path, e.get("ext"))
            except Exception:                             # noqa: BLE001 - a probe that fails never ends this thread: the part keeps
                traceback.print_exc()                     #  its EXTINF length, its loudness is still read
                d = None
            if d and abs(d - float(e.get("ext") or d)) < LEN_TOL_S:
                self.writer.set_dur(e["p"], d)
            try:
                self._loud(e, LC.part_db(path))
            except Exception:                             # noqa: BLE001
                traceback.print_exc()

    def rec_running(self):
        th = self.threads.get("rec")
        return bool(th and th.is_alive())

    def _chat_up(self, now=None):
        """the chat was read up to now: connected, a message in the last 3 min. Once the watch stops, "now" is the stop and the state
        the chat had then (the stop itself closes it - that is no chat outage)"""
        now = self.stop_at or now or time.time()
        ts = self.chat_st["t"]
        return self.chat_st.get("state") == "ok" and bool(ts) and now - ts[-1] <= 180

    def _loud(self, e, db):
        """the part's loudness spikes confirm the chat moments around them (+1, +2 at >= 8 dB); with the chat down, a spike of >= 10
        dB whose loud run is >= 0.8 s is a moment of its own. "Down" = the chat while this part was recorded: the last part, probed
        after Stop closed the chat, is judged by the chat before the stop (2026-11-17 verifier: every Stop made a stray "loud" moment
        of it); a part of the run before (resume) by that run's last heartbeat (e["chat_up"])"""
        from studio import livecut as LC
        import numpy as np
        if not len(db):
            return
        with self.writer.lock:
            t0 = self.writer.clock.t0(e["p"])
        prev = self.db_prev if (self.db_prev is not None and abs(self.db_prev[0] - t0) < 0.5) else None
        ctx = np.concatenate([prev[1], db]) if prev else db
        off = t0 - (len(prev[1]) * 0.1 if prev else 0.0)
        self.db_prev = (t0 + len(db) * 0.1, db[-600:])
        sp = [(off + tp, over, run) for tp, over, run in LC.loud_spikes(ctx) if off + tp >= t0 - 0.05]
        if not sp:
            return
        chat_down = (not e["chat_up"]) if e.get("chat_up") is not None else not self._chat_up()
        with self.lock:
            for ts, over, run in sp:
                hit = False
                for m in self.moments:
                    if m["kind"] in ("chat", "call") and m["t"] - 15 <= ts <= m["t"] + 5 and not m.get("loud"):
                        m["loud"] = over
                        m["score"] = round(m["score"] + (2 if over >= 8 else 1), 2)
                        m["chips"].append({"k": "loud", "db": round(over)})
                        m["why"].append(f"loud +{over:.0f} dB")
                        if m["state"] == "skipped" and m["score"] >= QUICK_SCORE and len(self.quick) < QUICK_PER_H \
                                and self._gap_ok(m):      # (never a near-duplicate of a quick clip: its Cut button stays)
                            m.update(state="cutting", auto=True)
                            self.quick.append(time.time())
                        hit = True
                if not hit and chat_down and over >= 10 and run >= 0.8 and \
                        not any(abs(m["t"] - ts) < 30 for m in self.moments):
                    wall = self.writer.clock.wall_of_rec(ts)
                    m = self._new_moment("loud", ts, wall, over / 4.0, [{"k": "loud", "db": round(over)}], [f"loud +{over:.0f} dB"])
                    m["loud"] = over
            self._save_moments()
        self._settle()

    # ---- the supervisor
    def _beat(self, state=None):
        w = wjson(self.slug)
        st = self.writer.state()
        with self.writer.lock:                            # (the gaps ride along: the page never re-reads rec/index.jsonl every 3 s)
            gaps = self.writer.clock.gaps(self.writer.parts + ([self.writer.open] if self.writer.open else []))
        now = time.time()
        self.kbps.append((now, st["bytes"]))
        kb = None
        if len(self.kbps) >= 2 and self.kbps[-1][0] - self.kbps[0][0] > 5:
            kb = (self.kbps[-1][1] - self.kbps[0][1]) * 8 / 1000 / (self.kbps[-1][0] - self.kbps[0][0])
        ts = self.chat_st["t"]
        per = len([x for x in ts if now - x < 60])
        meta = (w.get("meta") or [{}])[-1] if w.get("meta") else {}
        with self.lock:
            nm = len([m for m in self.moments if m["state"] not in ("ad", "gap")])
            nc = len([m for m in self.moments if m.get("clip")])
        b = {"pid": os.getpid(), "t": round(now, 1), "state": state or w.get("state"), "rec_s": st["rec_s"], "segs": st["segs"],
             "parts": st["parts"], "mb": round(st["bytes"] / 1e6, 1), "kbps": round(kb) if kb else None,
             "seg_age": round(now - st["last_recv"], 1) if st["last_recv"] else None, "ad": st["ad"],
             "chat": {"state": "ended" if self.chat_st.get("ended") else self.chat_st.get("state"),   # (it ends WITH the watch)
                      "was": self.chat_st.get("state") if self.chat_st.get("ended") else None, "tls": self.chat_st.get("tls"),
                      "tls_blocked": bool(self.chat_st.get("tls_blocked")), "n": self.chat_st["n"], "per_min": per,
                      "gone": bool(self.chat_st.get("gone"))},
             "moments": nm, "clips": nc, "free_gb": round(free_gb(), 1), "q_got": w.get("q_got"), "title": meta.get("title"),
             "category": meta.get("category"), "reconnects": len(self.rec.reconnects),
             "offline_until": w.get("offline_until"), "gaps": gaps}
        try:
            from studio import livebrain
            b["brain"] = livebrain.status_for(self.slug)
        except Exception:                                 # noqa: BLE001
            b["brain"] = None
        _wj(P(self.slug, "live", "beat.json"), b)
        return b

    def _start_thread(self, name, fn):
        th = threading.Thread(target=self._guard, args=(name, fn), daemon=True, name=f"live-{name}")
        self.threads[name] = th
        th.start()

    def _guard(self, name, fn):
        try:
            fn()
        except Exception:                                 # noqa: BLE001
            print(f"[live] the {name} thread stopped:", flush=True)
            traceback.print_exc()

    def _meta_refresh(self):
        def go():
            from studio import livesrc as S
            try:
                m = S.meta_refresh(self.rec.sess or S.warm(S.session(), self.login, self.site), self.login, self.site)   # (the
                #                                           recorder's own session)
                if m:
                    self._meta(m)
            except Exception as e:                        # noqa: BLE001
                print(f"[live] title / category not read: {S._said(e)}", flush=True)
        threading.Thread(target=go, daemon=True, name="live-meta").start()

    def _request_line(self, b):
        if not self.cfg.get("request"):
            return
        try:
            from app import podcast as PC
            PC.live_progress(self.slug, b)
        except Exception as e:                            # noqa: BLE001
            print(f"[live] the request card was not updated: {e}", flush=True)

    def run(self):
        print(f"[live] watching {where(self.cfg)} ({self.cfg.get('context')}) - rights: "
              f"{RIGHTS_WORDS.get(self.cfg.get('rights'), '?')}. {RIGHTS}", flush=True)
        print(f"[live] {read_only(self.site)}", flush=True)
        now = time.time()
        w = wjson(self.slug)
        pc = beat(self.slug).get("chat") or {}            # (the run before: was its chat read when it stopped? - for its parts the
        up = (pc.get("was") if pc.get("state") == "ended" else pc.get("state")) == "ok"   # probe takes now, while this chat connects)
        wupd(self.slug, pid=os.getpid(), state="starting", started=w.get("started") or now, run_started=now,
             resumed=bool(self.writer.resumed or w.get("started")))
        for e in self.writer.parts:
            if not e.get("probed"):
                self.probe_q.put(dict(e, chat_up=up))
        _awake(True)
        from studio import livesrc as S                   # ONE streamlink session for this watch, its Twitch plugin loaded BEFORE the
        try:                                              # threads (the recorder's resolve() and the title thread's own new session
            self.rec.sess = S.warm(S.session(), self.login, self.site)   # raced on the lazy loader: "cannot import name
            #                                               'TwitchHLSStream'")
        except Exception as e:                            # noqa: BLE001 - (the recorder makes its own then, and says what is wrong)
            print(f"[live] streamlink: {S._said(e)}", flush=True)
        self._start_thread("rec", self.rec.run)
        self._start_thread("chat", self.irc.run)
        self._start_thread("spikes", self.t_spikes)
        self._start_thread("probe", self.t_probe)
        self._start_thread("cut", self.t_cutter)
        self.started = float(wjson(self.slug).get("started") or now)
        self._meta_refresh()
        self.meta_at = time.time()
        try:
            self._supervise()
        finally:
            self._stop_all()

    def _supervise(self, iters=None, pause=1.0):
        """the supervisor: a round every second (_tick). A round that fails - a file Windows holds open for a moment, a full disk
        for one write - is printed and the next round goes on (it ended the whole watch before, as "stopped"); 30 failed rounds in a
        row end it (error:supervisor)"""
        errs, n = 0, 0
        while iters is None or n < iters:
            n += 1
            try:
                if self._tick(time.time()):
                    return
                errs = 0
            except Exception:                             # noqa: BLE001
                errs += 1
                print(f"[live] a supervisor round failed ({errs} in a row) - the watch goes on:", flush=True)
                traceback.print_exc()
                if errs >= 30:
                    self.why = "error:supervisor"
                    return
            time.sleep(pause)

    def _tick(self, now):
        """one supervisor round -> True when the watch ends (self.why says why): the stop flag, the recorder, max hours, the disk
        floor (30 s), the heartbeat (5 s), the request card (30 s), the title / category (10 min), the rolling buffer (GTA, 60 s) and
        the shared brain (60 s: started again when it ended - captions, the GTA idea filing and the watchdog depend on it)"""
        w = wjson(self.slug)
        if w.get("want") == "off" or os.path.exists(P(self.slug, "live", "stop.flag")):
            self.why = "stopped"
        elif self.rec.state == "ended":
            self.why = self.rec.why or "ended"
        elif not self.rec_running():
            self.why = "error:recorder"
        elif now - self.started >= float(w.get("max_h") or 8) * 3600:
            self.why = "max_hours"
        if self.why:
            return True
        if now - self.last_disk >= (5.0 if os.environ.get("RONA_LIVE_FREE_GB_FAKE") else 30.0):
            self.last_disk = now
            if free_gb() < float(w.get("floor_gb") or FLOOR_GB):
                self.why = "disk"
                return True
        if now - self.last_beat >= BEAT_S:
            self.last_beat = now
            b = self._beat()
            if now - self.last_req >= 30:
                self.last_req = now
                self._request_line(b)
        if now - self.meta_at >= 600:
            self.meta_at = now
            self._meta_refresh()
        if w.get("keep") == "moments" and now - self.last_prune >= 60:
            self.last_prune = now
            self._prune_buffer()
        if now - self.last_brain >= BRAIN_EVERY_S:
            self.last_brain = now
            _brain(lambda x: print(x, flush=True))
        return False

    def _prune_buffer(self):
        """(GTA 6 Stream Farm, keep "moments") a rolling buffer: closed parts older than buffer_min (45 min) go - unless the brain has
        not scored them yet (then up to 90 min) or a quick clip still needs them"""
        buf = float(self.cfg.get("buffer_min") or 45) * 60.0
        with self.writer.lock:
            ln = self.writer.clock.length()
            parts = [dict(e) for e in self.writer.parts if not e.get("gone")]
        done = set((_rj(P(self.slug, "brain", "done.json"), {}) or {}).get("parts") or [])
        with self.lock:
            keep = [(m["a"] - 2.0, m["b"] + 2.0) for m in self.moments if m["state"] in ("waiting", "cutting")]
        gone = []
        for e in parts:
            t0 = float(e.get("t0") or 0)
            t1 = t0 + float(e.get("dur") or 0)
            if t1 >= ln - buf or (e["p"] not in done and t1 >= ln - 90 * 60) or any(a < t1 and b > t0 for a, b in keep):
                continue
            for f in (e.get("file"), e.get("init")):
                if f:
                    with contextlib.suppress(OSError):
                        os.remove(P(self.slug, "rec", f))
            gone.append(e["p"])
        if gone:
            self.writer.mark_gone(gone)
            print(f"[live] rolling buffer: {len(gone)} older part(s) removed (the moments are kept)", flush=True)

    def _stop_all(self):
        """the end of the recording: the threads stop, the quick cuts of the last minute still come (CUT_TAIL_S), then the hand-off
        (finish) in THIS process - the heartbeat goes on meanwhile (a long join of the recording is never taken for a dead watch,
        and Stop never cuts it off). The chat ends WITH the watch: the "down" its own stop causes is no chat outage (the last part's
        loudness is judged by the chat before the stop; status: "ended with the watch")"""
        self.stop_at = time.time()
        self.chat_st["ended"] = True
        print(f"[live] stopping ({self.why})", flush=True)
        wupd(self.slug, state="finishing", why=self.why)
        self._beat("finishing")
        beating = threading.Event()

        def beats():
            while not beating.wait(BEAT_S):
                with contextlib.suppress(Exception):
                    self._beat("finishing")
        bt = threading.Thread(target=beats, daemon=True, name="live-beat")
        bt.start()
        try:
            self.cut_until = time.time() + CUT_TAIL_S
            self.stop_ev.set()
            self.rec.stop()
            self.irc.stop()
            for name in ("rec", "chat", "spikes"):
                th = self.threads.get(name)
                if th:
                    th.join(15)
            self.writer.close("stop")                     # (closed: a segment streamlink still hands over never opens a part)
            th = self.threads.get("cut")
            if th:
                th.join(CUT_TAIL_S + 960)                 # (the cuts it still started - each within ffmpeg's own 900-s limit)
            th = self.threads.get("probe")
            if th:
                th.join(60)
            self.chat.close()
            _awake(False)
            with self.lock:
                self.handoff = True                       # (from here on only the hand-off writes moments_live.json)
            try:
                finish(self.slug, why=self.why)
            except BaseException:                         # noqa: BLE001
                traceback.print_exc()
                wupd(self.slug, state="error", why="error:handoff")
        finally:
            beating.set()
            bt.join(BEAT_S + 5)                           # (its last "finishing" beat never lands after the final one)
        self._beat()


def _awake(on):
    """keep this PC awake while recording (a PC that sleeps ends the recording)"""
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if on else 0))
        elif sys.platform == "darwin" and on:
            subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:                                     # noqa: BLE001
        pass


def run(slug):
    """the watch process (detached): the network guard in tests, the OS trust store, then - holding the watch's run lock for its
    whole life - the supervisor; a second process for the same watch ends at once. The run before died during its hand-off
    (state finishing / error:handoff): only the hand-off runs - nothing is recorded again"""
    from studio import livescrub
    livescrub.install()                                   # (2026-11-17 audit F: every print, traceback and log record of this process
    if os.environ.get("RONA_LIVE_NET_GUARD") == "1":       #  masked - streamlink's "Reloading failed: Unable to open URL: <signed url>")
        from studio import livesrc as S
        S.net_guard(P(slug, "live", "net_refused.txt"))
    try:
        import truststore
        truststore.inject_into_ssl()
    except Exception:                                     # noqa: BLE001
        pass
    import logging
    logging.basicConfig(level=logging.WARNING, format="[streamlink] %(levelname)s %(message)s", stream=sys.stderr)
    for h in logging.getLogger().handlers:
        h.addFilter(livescrub.FILTER)
    lk = RunLock(slug)
    if not lk.acquire(float(os.environ.get("RONA_LIVE_RUN_WAIT_S") or 30.0)):   # (a probe holds it for a moment; another run for good)
        print(f"[live] {slug}: another process already works on this watch - this one ends (nothing is touched)", flush=True)
        return
    _HELD[slug] = lk
    try:
        w = wjson(slug)
        if w.get("state") == "ended" and (w.get("handoff") or {}).get("done"):
            print(f"[live] {slug} has ended - nothing to do", flush=True)
            return
        if w.get("state") == "finishing" or w.get("why") == "error:handoff":
            print(f"[live] {slug}: its hand-off did not finish - it runs now (nothing is recorded again)", flush=True)
            wupd(slug, pid=os.getpid(), run_started=round(time.time(), 1))
            finish(slug)
            return
        Watch(slug).run()
    finally:
        _HELD.pop(slug, None)
        lk.release()


# ------------------------------------------------------------------------------------------------ the end: the hand-off
def _gap_kind_of(parts, t):
    """the kind of the gap a rec second sits on ("ad" | "drop"): the part that starts there says what was before it"""
    for e in parts or []:
        g = e.get("gap_before") or [0, None]
        if abs(float(e.get("t0") or 0) - t) < 0.6 and g[1]:
            return g[1]
    return "drop"


def finish(slug, why=None, say=print):
    """the end of a watch, from any process (it holds the watch's run lock - never while another process works on it): the open
    part closed, every part's LENGTH measured (an impossible one - |length - its segments' EXTINF sum| >= 5 s - is the playlist's own
    length), chat.json on the rec clock, every moment re-timed by its Twitch time onto that clock (a moment the recording does not
    have: "ad" / "gap"), then (a request) podcast.mp4 (<= 90 min) or stream_audio.m4a + the request "waiting". Idempotent: done once
    the hand-off WORKED - a join that failed stays to do (state error:handoff: `python -m studio.livewatch finish <slug>` tries again;
    nothing is recorded again). A hand-off whose stored part lengths are impossible (the 2026-11-17 code took an fMP4 part's END time
    on Twitch's clock: a 15:32 recording became 638,913 s) is made again by `finish` - while its request has not been started; what
    the old clock made then goes (_redo_aside: a window cut from it + its analysis -> *.prev, the other joined file deleted)"""
    if not wjson(slug):
        raise SystemExit(f"no watch {slug}")
    with holding(slug, wait=30.0, what="the hand-off"):
        return _finish(slug, why, say)


def _part_lengths(rec):
    """part -> the sum of its segments' EXTINF (rec/index.jsonl: the playlist's own lengths)"""
    from studio.livesrc import read_index
    out = {}
    for s in read_index(rec):
        out[s["p"]] = out.get(s["p"], 0.0) + float(s.get("d") or 0)
    return out


def _ref_len(e, lens):
    """a part's reference length - ONE for the hand-off's check of a reading, its fallback and bad_lengths (2026-11-17 review of the
    fixes, finding 3: the check and bad_lengths took parts.json's EXTINF sum, the fallback rec/index.jsonl's - two sums 5 s or more
    apart made every `finish` join the recording again): the sum of its indexed segments' EXTINF (what its file holds, the clock's
    own lines), else parts.json's"""
    return float(lens.get(e["p"]) or 0.0) or float(e.get("ext") or 0.0)


def bad_lengths(slug):
    """the closed parts (their file still there) whose stored length is impossible: |dur - its reference length| >= LEN_TOL_S"""
    rec = P(slug, "rec")
    pj = _rj(os.path.join(rec, "parts.json"), {}) or {}
    lens, out = _part_lengths(rec), []
    for e in pj.get("parts") or []:
        if e.get("gone") or not os.path.exists(os.path.join(rec, str(e.get("file") or "-"))):
            continue
        ref = _ref_len(e, lens)
        if ref and abs(float(e.get("dur") or 0) - ref) >= LEN_TOL_S:
            out.append(e["p"])
    return out


def _redo_ok(slug, w):
    """a hand-off may be made again: no request (a GTA watch: its parts.json / chat.json / moments only) or a request nobody has
    started yet ("waiting" / "error" / still "recording") - never one being reaped or done"""
    if not w.get("request"):
        return True
    return ((_rj(P(slug, "job.json"), {}) or {}).get("status") or "waiting") in ("waiting", "error", "recording")


def _redo_aside(slug, audio, say):
    """a hand-off MADE AGAIN (its old part lengths were impossible) and joined: what was made on the old clock goes (2026-11-17 review
    of the fixes, finding 3 - a window cut with `app.podcast fetch <slug> --window a-b` stayed: window.json made streamclips shift
    chat.json by a stale vod_a against the new full-length podcast.mp4). The analysis of podcast.* + window.json -> *.prev
    (studio.streamclips.set_aside: the list every tool uses), the other joined file deleted - the old stream_audio.m4a next to the
    new podcast.mp4, a window's podcast.mp4 next to the new stream_audio.m4a (rec/ keeps everything: --window cuts it again, on the
    right clock) - and the request's window step back to to-do -> the names moved / deleted"""
    from studio.streamclips import set_aside
    moved = set_aside(slug, ".prev", extra=("window.json",))
    gone = []
    for f in (("stream_audio.m4a",) if audio == "podcast.mp4" else ("podcast.mp4",)):
        with contextlib.suppress(OSError):
            os.remove(P(slug, f))
            gone.append(f)
    if "window.json" in moved:
        jp = P(slug, "job.json")
        j = _rj(jp, None)
        st = ((j or {}).get("stages") or {}).get("clips") if isinstance(j, dict) else None
        if isinstance(st, dict) and st.get("status") == "done":
            st.update(status="pending", pct=0, detail="")
            _wj(jp, j)
    if moved or gone:
        say(f"[live] {slug}: made on the old clock, so set aside: " + ", ".join([f"{f} -> {f}.prev" for f in moved]
                                                                              + [f"{f} deleted" for f in gone]))
    return moved + gone


def _finish(slug, why, say):
    from studio import livecut as LC, livechat as LCH, livesrc as S
    w = wjson(slug)
    h0 = w.get("handoff") or {}
    redo = bool(h0.get("redo"))                           # (a redo whose join failed: the finish that joins it cleans up all the same)
    if h0.get("done"):
        bad = bad_lengths(slug) if _redo_ok(slug, w) else []
        if not bad:
            if w.get("state") != "ended" or w.get("want") != "off":      # (another run found it done: the watch is over all the same)
                wupd(slug, state="ended", want="off", why=h0.get("why") or w.get("why"), ended=w.get("ended") or round(time.time(), 1))
            return h0
        say(f"[live] {slug}: its hand-off is made again - {len(bad)} part(s) stored an impossible length (an fMP4 part's end time on "
            f"Twitch's own clock); nothing is recorded again")
        why = why or h0.get("why")
        redo = True
    why = why or h0.get("why") or (w.get("why") if w.get("why") != "error:handoff" else None) or "stopped"
    rec = P(slug, "rec")
    wr = S.PartWriter(rec)                                # (a crashed run's open part is cut back and closed here)
    wr.close("stop")
    pj = _rj(os.path.join(rec, "parts.json"), {}) or {}
    lens = _part_lengths(rec)
    for e in pj.get("parts") or []:
        if e.get("gone"):
            continue
        ref = _ref_len(e, lens)                           # (the same reference as bad_lengths: a fallback never looks impossible)
        if e.get("probed") and (not ref or abs(float(e.get("dur") or 0) - ref) < LEN_TOL_S):
            continue                                      # (measured while it recorded: a possible length)
        d = LC.probe_dur(os.path.join(rec, e["file"]), ref or None)
        if d and (not ref or abs(d - ref) < LEN_TOL_S):
            e.update(dur=round(d, 3), probed=True)
            e.pop("len_from", None)
        elif ref:                                         # (no reading / an impossible one: the playlist's own lengths - never a
            e.update(dur=round(ref, 3), probed=True, len_from="playlist")   # part 42172 s long)
    if pj.get("parts"):
        acc = 0.0
        for e in pj["parts"]:
            e["t0"] = round(acc, 3)
            acc += float(e.get("dur") or 0)
        _wj(os.path.join(rec, "parts.json"), {"parts": pj["parts"], "open": None})
    clock = S.Clock.load(rec)
    chat = LCH.ChatLog.compact(P(slug, "chat_live.jsonl"), clock, w.get("login"))
    _wj(P(slug, "chat.json"), chat)
    mj = _rj(P(slug, "moments_live.json"), {}) or {}
    ms = mj.get("moments") or []
    for m in ms:
        if m.get("wall") and m.get("kind") in ("chat", "call", "loud", "manual"):
            t, flag = clock.rec_of_wall(m["wall"])
            if t is not None and flag is None:            # (EVERY moment - a cut one too - on this clock = chat.json / podcast.mp4
                d = t - float(m["t"])                     #  seconds: the clock it was cut on may have read other part lengths)
                if abs(d) > 0.005:
                    m.update(t=round(t, 2), a=round(max(0.0, m["a"] + d), 2), b=round(m["b"] + d, 2))
            elif m.get("state") == "cut" or m.get("kind") not in ("chat", "call"):
                pass                                      # (its clip exists / its second came from the recording itself)
            elif flag == "gap":                           # (its Twitch second fell in an ad break / a drop: not recorded)
                m.update(state="ad" if _gap_kind_of(pj.get("parts"), t) == "ad" else "gap", pending=False)
            else:                                         # ("after" / "before": the recording never got there)
                m.update(state="gap", pending=False, fail="not recorded")
        if m.get("state") in ("cutting", "waiting"):
            m["state"] = "skipped"
    said = _rj(P(slug, "brain", "said.json"), {}) or {}
    for m in ms:
        if said.get(m.get("id")):
            m["said"] = said[m["id"]]
        if not m.get("srt") and os.path.exists(P(slug, "live_clips", f"{m.get('id')}.srt")):
            m["srt"] = f"live_clips/{m['id']}.srt"
    mj.update(watch=slug, moments=ms, clock="rec seconds (= chat.json t = podcast.mp4 / stream_audio.m4a seconds)")
    _wj(P(slug, "moments_live.json"), mj)
    rec_s = clock.length()
    info = {"done": 0, "audio": None, "rec_s": round(rec_s, 2), "mb": round(LC.rec_bytes(rec) / 1e6, 1), "chat_n": len(chat["messages"]),
            "moments_n": len([m for m in ms if m.get("state") not in ("ad", "gap")]), "why": why,
            "gaps": clock.gaps(pj.get("parts") or []), "parts": len(pj.get("parts") or []), "by": os.getpid()}
    if redo:
        info["redo"] = True
    ok = True
    if w.get("request"):
        if rec_s > 0:
            if os.environ.get("RONA_LIVE_HANDOFF_SLOW_S"):  # (tests only: the join of a long recording, which takes minutes)
                time.sleep(float(os.environ["RONA_LIVE_HANDOFF_SLOW_S"]))
            if rec_s <= audio_first_s() and free_gb() >= info["mb"] / 1000 + 3:
                info["audio"] = "podcast.mp4" if LC.concat_all(rec, P(slug, "podcast.mp4")) else None
            if not info["audio"]:
                info["audio"] = "stream_audio.m4a" if LC.concat_all(rec, P(slug, "stream_audio.m4a"), audio_only=True) else None
            ok = bool(info["audio"])                      # (nothing joined: the hand-off stays to do - finish tries again)
            if ok and redo:                               # (made again: what the old clock made goes - window.json, its analysis,
                try:                                      #  the other joined file)
                    info["aside"] = _redo_aside(slug, info["audio"], say)
                except Exception as e:                    # noqa: BLE001 - the new hand-off stands; what could not be moved is said
                    say(f"[live] {slug}: the old analysis was not set aside ({e}) - move window.json / moments.json aside by hand")
        try:
            from app import podcast as PC
            PC.live_ready(slug, w, info)
        except Exception as e:                            # noqa: BLE001
            say(f"[live] the stream request was not updated: {e}")
            traceback.print_exc()
    now = round(time.time(), 1)
    if ok:
        info["done"] = now
        wupd(slug, state="ended", why=info["why"], ended=now, handoff=info, want="off")
        say(f"[live] {slug}: ended ({info['why']}) - {hms(rec_s)} recorded, {info['chat_n']} chat messages, {info['moments_n']} moments"
            + (f" -> {info['audio']}" if info["audio"] else ""))
    else:
        info["error"] = "the recording could not be joined into one file"
        wupd(slug, state="error", why="error:handoff", ended=now, handoff=info, want="off")
        say(f"[live] {slug}: {hms(rec_s)} recorded, but the recording could not be joined into one file - python -m studio.livewatch "
            f"finish {slug} tries again (nothing is recorded again; live.log says why)")
    return info


# ------------------------------------------------------------------------------------------------ stop / resume / the watchdog
def _kill_posix(pid):
    """Mac / Linux: a detached watch leads its own session (studio.detach: start_new_session) - its whole process group goes, its
    ffmpeg children too (os.kill of the pid alone left an ffmpeg writing the same temp file as the hand-off that runs next). A
    process that leads no group of its own: only that pid (never its parent's group)"""
    import signal
    kill = getattr(signal, "SIGKILL", 9)
    try:
        pg = os.getpgid(pid)
    except (OSError, AttributeError):
        pg = None
    if pg is not None and pg == pid:
        os.killpg(pg, kill)
    else:
        os.kill(pid, kill)


def _kill_tree(pid):
    try:
        pid = int(pid)
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, creationflags=0x08000000, timeout=30)
        else:
            _kill_posix(pid)
    except Exception:                                     # noqa: BLE001
        pass


def stop(slug, wait=30.0, say=print):
    """Stop: want off + live/stop.flag; the watch ends its threads and makes the stream request itself. A watch that is making it
    ("finishing", its heartbeat going) is WAITED for - never killed in the middle of joining the recording (the join of a 90-min
    recording or the sound of many hours takes minutes); a process that does not reach "finishing" within `wait` s (stuck) is
    killed (its whole tree), then the hand-off runs here (finish: idempotent, it waits for the run lock the kill freed)"""
    w = wjson(slug)
    if not w:
        raise SystemExit(f"no watch {slug}")
    if w.get("state") == "ended":
        say(f"{slug}: already ended ({w.get('why')})")
        return w.get("handoff")
    wupd(slug, want="off")
    with open(P(slug, "live", "stop.flag"), "w") as fh:
        fh.write(str(time.time()))
    t0, said = time.time(), False
    while is_alive(slug):
        w = wjson(slug)
        if w.get("state") == "ended":
            break
        el = time.time() - t0
        working = w.get("state") == "finishing" and time.time() - float(beat(slug).get("t") or 0) < STALE_S * 2
        if working and el < FINISH_MAX_S:
            if not said:
                say(f"{slug}: finishing - the watch makes the stream request now (a minute or two for a long recording)")
                said = True
        elif el >= wait:
            pid = w.get("pid") or beat(slug).get("pid")
            say(f"{slug}: the watch did not stop in {el:.0f} s - it is stopped now")
            if pid:
                _kill_tree(pid)
            end = time.time() + 15
            while run_held(slug) and time.time() < end:   # (the OS frees the run lock as the process ends)
                time.sleep(0.25)
            break
        time.sleep(0.5)
    w = wjson(slug)
    if w.get("state") != "ended":
        return finish(slug, say=say)          # (why: the one the watch wrote, else "stopped")
    say(f"{slug}: stopped - " + (f"the recording is the stream request now: tell Claude \"reap my stream {slug}\""
                                 if w.get("request") else "its moments are kept"))
    return w.get("handoff")


def resume(slug, say=print, auto=False):
    """a watch whose process is gone carries on (a new part; chat goes on). Refused while a process works on it or once it ended.
    A watch whose hand-off did not finish (state finishing / error:handoff): only its hand-off runs again - never a new recording"""
    w = wjson(slug)
    if not w:
        raise SystemExit(f"no watch {slug}")
    if is_alive(slug, w):
        say(f"{slug}: it is running (pid {w.get('pid')}) - nothing to resume")
        return None
    if w.get("state") == "ended":
        say(f"{slug}: it has ended ({w.get('why')}) - start a new watch for the next stream")
        return None
    handoff = w.get("state") == "finishing" or w.get("why") == "error:handoff"
    now = time.time()
    rs = [t for t in (w.get("restarts") or []) if now - t < 3600]
    if auto and len(rs) >= RESTARTS_H:
        wupd(slug, state="error", why="error:keeps_stopping", restarts=rs)
        say(f"{slug}: it stopped {len(rs)} times this hour - not restarted again (state error)")
        return None
    wupd(slug, restarts=rs + [now], want="on", state="finishing" if handoff else "starting")
    pid = start(slug, say=say)
    say(f"{slug}: " + (f"its hand-off runs again (pid {pid}) - nothing is recorded again" if handoff
                       else f"resumed (pid {pid}) - what it recorded is kept"))
    return pid


def resume_dead(max_age_h=6.0, say=print):
    """the watchdog (the brain every 60 s, the page server at its start): watches that should run (want on, not ended) whose process
    is gone - no process holds their run lock (an old heartbeat alone never counts: a PC that slept, a long hand-off) - last seen
    less than max_age_h ago -> resumed (at most RESTARTS_H an hour each; a hand-off that died: only the hand-off again)"""
    out = []
    for w in live_watches():
        slug = w["slug"]
        if is_alive(slug, w):
            continue
        b = beat(slug)
        last = float(b.get("t") or w.get("run_started") or w.get("created") or 0)
        if time.time() - last > max_age_h * 3600:
            continue
        if time.time() - float(w.get("run_started") or w.get("created") or 0) < 20:
            continue                                      # (just started: its first beat is on its way)
        if resume(slug, say=say, auto=True):
            out.append(slug)
    return out


def cut_request(slug, mid=None, a=None, b=None, background=False):
    """a manual cut: handed to the running watch (live/cut_req/), or cut here when no process works on it ("busy" while the watch
    makes its stream request: the hand-off owns moments_live.json). background: the cut here runs in a thread (-> "cutting")"""
    w = wjson(slug)
    if not w:
        raise SystemExit(f"no watch {slug}")
    if mid is not None and not MID_RX.fullmatch(str(mid)):
        raise SystemExit("not a moment id")
    req = {"mid": mid} if mid else {"a": float(a), "b": float(b)}
    if w.get("state") == "finishing":
        return "busy"
    if is_alive(slug, w):
        if w.get("state") == "ended":
            return "busy"
        os.makedirs(P(slug, "live", "cut_req"), exist_ok=True)
        _wj(P(slug, "live", "cut_req", f"{int(time.time() * 1000)}.json"), req)
        return "queued"
    if background:
        threading.Thread(target=cut_now, args=(slug,), kwargs=req, daemon=True, name=f"live-cut-{slug}").start()
        return "cutting"
    return cut_now(slug, **req)


def cut_now(slug, mid=None, a=None, b=None):
    """a cut from the files (no process works on the watch - this one holds its run lock meanwhile, so a hand-off or a resumed run
    never writes moments_live.json at the same time): the moment's clip -> state cut | failed ("busy" when another holds it)"""
    try:
        with holding(slug, wait=5.0, what="the cut"):
            return _cut_now(slug, mid, a, b)
    except SystemExit:
        return "busy"


def _cut_now(slug, mid=None, a=None, b=None):
    from studio import livecut as LC
    mj = _rj(P(slug, "moments_live.json"), {}) or {"watch": slug, "moments": []}
    ms = mj.setdefault("moments", [])
    m = next((x for x in ms if x.get("id") == mid), None) if mid else None
    if m is None:
        if a is None or b is None:
            return "no such moment"
        n = max([int(x["id"][1:]) for x in ms if MID_RX.fullmatch(str(x.get("id")))] + [0]) + 1
        m = {"id": f"m{n:04d}", "kind": "manual", "t": round((a + b) / 2, 2), "a": round(max(0.0, a), 2), "b": round(b, 2), "wall": None,
             "score": 0.0, "why": ["asked for"], "chips": [{"k": "manual"}], "state": "cutting", "clip": None, "poster": None,
             "srt": None, "made": round(time.time(), 1), "manual": True}
        ms.append(m)
    st = wjson(slug).get("stream_type") or (((_rj(P(slug, "job.json"), {}) or {}).get("options") or {}).get("stream_type"))
    os.makedirs(P(slug, "live_clips"), exist_ok=True)
    out = P(slug, "live_clips", f"{m['id']}.mp4")
    try:
        with LC.cut_lock(P(slug)):
            ok, why = LC.cut(P(slug, "rec"), m["a"], m["b"], out, "crop916" if st in ("irl", "chatting") else "v916")
            if ok:
                LC.poster(out, max(0.0, m["t"] - m["a"]), P(slug, "live_clips", f"{m['id']}.jpg"))
    except TimeoutError as e:
        ok, why = False, str(e)
    m.update(state="cut" if ok else "failed", clip=f"live_clips/{m['id']}.mp4" if ok else None,
             poster=f"live_clips/{m['id']}.jpg" if ok else None, manual=True, fail=None if ok else why)
    _wj(P(slug, "moments_live.json"), mj)
    return "cut" if ok else f"failed: {why}"


# ------------------------------------------------------------------------------------------------ status
def verdict(slug, w=None, b=None):
    """-> (code, plain words): live | waiting | finishing | ended | stopped | error"""
    w = w if w is not None else wjson(slug)
    b = b if b is not None else beat(slug)
    ch = w.get("display") or w.get("login")
    alive = is_alive(slug, w, b)
    fresh = alive and time.time() - float(b.get("t") or 0) < STALE_S
    st = w.get("state")
    if st == "ended":
        h = w.get("handoff") or {}
        return "ended", (f"the live recording ended ({h.get('why') or w.get('why')}) - "
                         + (f"the request waits for 'reap my stream {slug}'" if w.get("request") else "its moments are kept"))
    if st == "error" and w.get("why") == "error:handoff":
        return "error", (f"the live recording could not be joined into the stream request - python -m studio.livewatch finish {slug} "
                         f"tries again (nothing is recorded again; projects/{slug}/live.log says why)")
    if st == "error":
        return "error", (f"the live watcher stopped with an error ({w.get('why')}) - read projects/{slug}/live.log; "
                         f"python -m studio.livewatch resume {slug} tries again (what it recorded is kept)")
    if alive and st == "finishing":
        return "finishing", "the live watcher is finishing: it makes the stream request now (a minute or two)"
    if st == "finishing":
        age = time.time() - float(b.get("t") or w.get("run_started") or w.get("created") or 0)
        return "stopped", (f"the live watcher stopped {hms(age)} ago while it made the stream request (its process is gone) - "
                           f"python -m studio.livewatch resume {slug} finishes it (nothing is recorded again)")
    if fresh and st == "waiting":
        until = w.get("offline_until")
        return "waiting", (f"the stream is offline - the watcher waits for it until "
                           f"{time.strftime('%H:%M', time.localtime(until)) if until else '?'}, then hands the recording to Claude")
    if fresh:
        return "live", (f"running, not stuck - the live watcher records {ch} ({hms(b.get('rec_s'))}, {b.get('moments') or 0} moments); "
                        f"python -m studio.livewatch stop {slug} stops it and the recording becomes the stream request")
    if alive and not b.get("t"):
        return "live", "the live watcher is starting - give it a few seconds"
    if alive:
        return "live", f"the live watcher runs but its heartbeat is {time.time() - float(b.get('t') or 0):.0f} s old - give it a minute"
    age = time.time() - float(b.get("t") or w.get("run_started") or w.get("created") or 0)
    return "stopped", (f"the live watcher stopped (its process is gone) {hms(age)} ago - carry on with: python -m studio.livewatch "
                       f"resume {slug} (what it recorded is kept)")


def q_words(w, b=None):
    """the quality recorded, for status: the variant's name (+ its own size when the name has none: Twitch's source "chunked") + why
    it is not the quality chosen (a channel without that variant)"""
    q = (b or {}).get("q_got") or w.get("q_got") or w.get("quality")
    px, note = w.get("q_px"), w.get("q_note")
    return f"{q}" + (f" = {px}" if px and px != q else "") + (f" ({note})" if note else "")


def chat_line(code, w, b):
    """the status's CHAT line. Live: its state, the port (TLS / plain / plain because TLS is blocked on this PC), the messages read.
    Over: the chat ended WITH the watch (+ the chat.json count) - never "could not be read" for the chat its own stop closed
    (2026-11-17 verifier)"""
    c = b.get("chat") or {}
    n = int(c.get("n") or 0)
    if code == "ended":
        h = w.get("handoff") or {}
        was = c.get("was") if c.get("state") == "ended" else None
        return (f"CHAT: ended with the watch - {int(h['chat_n']) if h.get('chat_n') is not None else n:,} messages in chat.json"
                + (" (the chat could not be read at the end: moments from the sound only)" if was == "down" else ""))
    if code == "finishing":
        return f"CHAT: ended with the watch - {n:,} messages read (chat.json comes with the hand-off)"
    if code in ("stopped", "error"):
        return f"CHAT: not read now - the watch is not running ({n:,} messages read)"
    port = (" (TLS)" if c.get("tls") else " (plain - TLS blocked on this PC)" if c.get("tls_blocked")
            else " (plain)" if c.get("tls") is False else "")
    return (f"CHAT: {c.get('state') or '?'}{port} - {n:,} messages, {c.get('per_min') or 0} a minute"
            + (" - the chat could not be read: moments from the sound only" if c.get("state") == "down" else ""))


def status_lines(slug):
    from studio import livesrc as S
    w, b = wjson(slug), beat(slug)
    if not w:
        return [f"no watch {slug}"]
    code, words = verdict(slug, w, b)
    ctx = "GTA 6 Stream Farm" if w.get("context") == "gta6" else "Clipping Farm"
    out = [f"WATCH {slug}: {where(w)} ({w.get('display')}) - {ctx} - rights: {RIGHTS_WORDS.get(w.get('rights'), '?')}"]
    pj = _rj(P(slug, "rec", "parts.json"), {}) or {}
    gaps = S.Clock.load(P(slug, "rec")).gaps(pj.get("parts") or []) if pj else []
    ads = [g for g in gaps if g[2] == "ad"]
    drops = [g for g in gaps if g[2] == "drop"]
    lab = {"live": "RECORDING", "waiting": "WAITING (offline)", "finishing": "FINISHING", "ended": "ENDED", "stopped": "STOPPED",
           "error": "ERROR"}[code]
    if w.get("state") == "reconnecting" and code == "live":
        lab = "RECONNECTING"
    gl = []
    if ads:
        gl.append(f"{len(ads)} ad break(s) ({hms(sum(g[1] for g in ads))})")
    if drops:
        gl.append(f"{len(drops)} drop(s) ({hms(sum(g[1] for g in drops))})")
    out.append(f"{lab}: {hms(b.get('rec_s'))} recorded - {q_words(w, b)} - {b.get('mb') or 0:.0f} MB"
               + (f" - {b['kbps']} kbps" if b.get("kbps") else "")
               + (f" - last segment {b['seg_age']:.0f} s ago" if b.get("seg_age") is not None and code == "live" else "")
               + (f" - not recorded: {' + '.join(gl)}" if gl else ""))
    out.append(chat_line(code, w, b))
    ms = (_rj(P(slug, "moments_live.json"), {}) or {}).get("moments") or []
    real = [m for m in ms if m.get("state") not in ("ad", "gap")]
    out.append(f"MOMENTS: {len(real)} ({len([m for m in ms if m.get('clip')])} clips)"
               + (f" - last {hms(real[-1]['t'])} in: {', '.join(real[-1].get('why') or [])}" if real else "")
               + f" - python -m studio.livewatch moments {slug}")
    meta = (w.get("meta") or [{}])[-1] if w.get("meta") else {}
    if meta:
        out.append(f"STREAM: {meta.get('title') or '?'} - {meta.get('category') or '?'}")
    st0 = float(w.get("started") or 0)
    out.append(f"DISK: {free_gb():.0f} GB free (the watcher stops below {float(w.get('floor_gb') or FLOOR_GB):.0f} GB)"
               + (f" - stops by itself at {time.strftime('%H:%M', time.localtime(st0 + float(w.get('max_h') or 8) * 3600))} "
                  f"({float(w.get('max_h') or 8):g} h)" if st0 and code in ("live", "waiting") else ""))
    out.append(f"LOG: projects/{slug}/live.log")
    out.append("VERDICT: " + words)
    return out


def list_lines():
    ws = watches()
    if not ws:
        return ["no live watches"]
    rows = []
    for w in ws:
        code, _ = verdict(w["slug"], w)
        b = beat(w["slug"])
        rows.append((0 if code in ("live", "waiting", "finishing") else 1, -(w.get("created") or 0),
                     f"{w['slug']:34s} {code:9s} {where(w):30s} {hms(b.get('rec_s'))} recorded, "
                     f"{b.get('moments') or 0} moments, {b.get('clips') or 0} clips"
                     + (f"  -> reap my stream {w['slug']}" if code == "ended" and w.get("request") else "")))
    return [r[2] for r in sorted(rows)]


def moments_lines(slug):
    ms = (_rj(P(slug, "moments_live.json"), {}) or {}).get("moments") or []
    said = _rj(P(slug, "brain", "said.json"), {}) or {}
    out = [f"moments of {slug} (rec seconds = podcast.mp4 / stream_audio.m4a seconds; candidates - confirm each with streamhooks / "
           f"the transcript):"]
    for m in ms:
        out.append(f"  {m['id']} {m.get('kind'):6s} t {hms(m['t'])} [{hms(m['a'])}-{hms(m['b'])}] score {m.get('score')} "
                   f"{m.get('state')}: {', '.join(m.get('why') or [])}" + (f" - {m['clip']}" if m.get("clip") else "")
                   + (f' - said: "{(said.get(m["id"]) or m.get("said") or "")[:80]}"' if (said.get(m["id"]) or m.get("said")) else ""))
    if not ms:
        out.append("  (none yet)")
    return out


# ------------------------------------------------------------------------------------------------ the console
def _opt(a, k, default=None, cast=str):
    if k in a:
        i = a.index(k)
        if i + 1 < len(a):
            try:
                return cast(a[i + 1])
            except ValueError:
                raise SystemExit(f"{k}: not a valid value ({a[i + 1]})") from None
    return default


def console_start(a):
    from studio import livesrc as S
    if len(a) < 2:
        raise SystemExit("usage: python -m studio.livewatch start <twitch channel | url | youtube live link> --rights own|client|program "
                         "[...]")
    site, login, bad = S.parse_source(a[1])
    if bad:
        raise SystemExit({"vod_link": "that is a past broadcast or a clip - paste it on the Stream tab (Paste a link) instead",
                          "kick": "Kick cannot be watched live (its chat needs a developer app, its video a browser check) - paste a "
                                  "Kick VOD link on the Stream tab instead",
                          "youtube_locked": "YouTube lives cannot be watched yet - coming soon (paste a YouTube VOD link on the Stream "
                                            "tab instead: its chat replay works)",
                          "clip": "that is a YouTube clip, not a live - paste it on the Stream tab (Paste a link) instead",
                          "not_twitch": "only Twitch channels and YouTube lives can be watched live",
                          "bad_name": "that is not a Twitch channel name or a YouTube live link",
                          "empty": "which Twitch channel or YouTube live?"}.get(bad, bad))
    ok, why = S.ready(site)
    if not ok:
        raise SystemExit(why)
    rights = _opt(a, "--rights")
    if rights not in RIGHTS_KEYS:
        raise SystemExit("whose stream is it? --rights own | client | program - ASK the member, never pick it yourself")
    if len(live_watches()) >= MAX_WATCHES:
        raise SystemExit(f"{MAX_WATCHES} streams are watched already - stop one first")
    floor = _opt(a, "--floor", FLOOR_GB, float)
    if free_gb() < floor + 4:
        raise SystemExit(f"only {free_gb():.0f} GB free - the watcher needs at least {floor + 4:.0f} GB to start")
    ctx = _opt(a, "--context", "clip")
    kw = dict(quality=_opt(a, "--quality"), min_=_opt(a, "--min", 5, int), factor=_opt(a, "--factor", 2.5, float),
              before=_opt(a, "--before", 20.0, float), after=_opt(a, "--after", 10.0, float), max_h=_opt(a, "--max-h", None, float),
              grace_min=_opt(a, "--grace", GRACE_MIN, float), floor_gb=floor, game=_opt(a, "--game"), keep=_opt(a, "--keep"),
              stream_type=_opt(a, "--stream-type"))
    if kw["stream_type"] not in (None, "irl", "chatting", "gaming_cam", "gaming"):
        raise SystemExit("--stream-type irl | chatting | gaming_cam | gaming")
    kw["stream_type"] = kw["stream_type"] or "gaming_cam"  # (the Stream tab's own default: the quick clips keep the whole picture -
    print(f"rights: {RIGHTS}")                            #  a centre crop for IRL / chatting only when the member says so)
    print(read_only(site))
    if ctx == "gta6" and (kw["keep"] or "moments") == "moments":
        w = create(login, context="gta6", rights=rights, site=site, **kw)
        slug = w["slug"]
    else:
        from app import podcast as PC
        j = PC.new_live_request(_opt(a, "--title", ""), login, {"live_rights": rights, "stream_type": kw["stream_type"]}, console=True,
                                site=site)
        slug = j["slug"]
        w = create(login, context=ctx, rights=rights, slug=slug, request=slug, site=site, **kw)
    pid = start(slug)
    print(f"watching {where(w)} -> projects/{slug} (pid {pid})")
    print(f"  status:  python -m studio.livewatch status {slug}   (or python -m app.status check {slug})")
    print(f"  stop:    python -m studio.livewatch stop {slug}")
    return slug


def main(a):
    cmd = a[0] if a else "list"
    if cmd == "start":
        console_start(a)
    elif cmd == "run":
        run(a[1])
    elif cmd == "brain":
        from studio import livebrain
        livebrain.run()
    elif cmd == "status":
        slugs = [a[1]] if len(a) > 1 else [w["slug"] for w in watches()]
        if not slugs:
            print("no live watches")
        for s in slugs:
            print("\n".join(status_lines(s)))
            print()
    elif cmd == "list":
        print("\n".join(list_lines()))
    elif cmd == "stop":
        if len(a) < 2:
            raise SystemExit("usage: python -m studio.livewatch stop <slug> | all")
        if a[1] == "all":
            for w in live_watches():
                stop(w["slug"])
            with open(os.path.join(PROJ, ".live_brain.stop"), "w") as fh:
                fh.write(str(time.time()))
        else:
            stop(a[1])
    elif cmd == "resume":
        resume(a[1])
    elif cmd == "moments":
        print("\n".join(moments_lines(a[1])))
    elif cmd == "cut":
        if len(a) < 3:
            raise SystemExit("usage: python -m studio.livewatch cut <slug> <moment id> | <a>-<b>")
        if MID_RX.fullmatch(a[2]):
            print(cut_request(a[1], mid=a[2]))
        else:
            from studio.streamclips import hms as _h
            x, _, y = a[2].partition("-")
            print(cut_request(a[1], a=_h(x), b=_h(y)))
    elif cmd == "finish":
        finish(a[1])
    elif cmd in ("memory", "take"):
        from studio import livememory
        livememory.main(a)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-17 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    from studio import detach as _dt, urlorder as _uo
    _uo.ensure()                                     # the watch / brain process: yt-dlp's urllib3 patch before streamlink's (studio.urlorder -
    with _dt.ending("studio.livewatch"):             #  a later yt-dlp import would break every request, the recording's too)
        main(sys.argv[1:])
