# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""PODCAST REAPER console tool: requests saved by the page's "Podcast Reaper" tab (projects/<slug>/job.json, kind "podcast").
Claude picks the moments, studio.clipper cuts and styles them; progress shows on the page under My videos.

  python -m app.podcast list                               podcast requests (waiting first)
  python -m app.podcast show <slug>                        what the member asked for (intro? how many shorts? which clip style?)
                                                           + the moment-picking helpers (studio.clipper hooks / punchlines)
  python -m app.podcast rules <slug>                       only the member's rules (they beat the style defaults; re-read at every step)
  python -m app.podcast start <slug>
  python -m app.podcast set <slug> <stage> <pct> [detail]  stage = transcribe|pick|cut|render|done-ish (moves the page's bar)
  python -m app.podcast add <slug> <video> [...]           one finished clip shows on the page right away (parallel agents call it)
  python -m app.podcast done <slug>                        lists projects/<slug>/out/*.mp4 as the results on the page
  python -m app.podcast error <slug> <message>
  python -m app.podcast fetch <slug> [--force]             (re)download a "Paste a link" request in this console (after an interrupted
                                                           page download / a YouTube block; finished parts are kept). Only while it is
                                                           downloading / error or has no podcast.mp4; --force downloads it again.
                                                           The page server also resumes interrupted downloads when it starts.
  python -m app.podcast fetch <slug> --window a-b          STREAM requests: download ONLY that part of the VOD (h:mm:ss or s; +30 s each
                                                           side is a good margin) into podcast.mp4 + window.json (its VOD offset: chat
                                                           times and moments.json stay comparable); an earlier analysis is kept as *.prev
  python -m app.podcast fetch <slug> --audio               STREAM requests: the sound only (stream_audio.m4a) for `streamhooks`
  python -m app.podcast fetch <slug> --extra N [--window a-b]   the N-th extra stream of a Score Ladder request -> extra_N.mp4

Source "Paste a link" (options.source_link, a YouTube video / podcast episode; yt-dlp reads most podcast sites): the page saves the request
with status "downloading" and the page server downloads it in the background (studio/linkdl.py: <= 1080p h264 + AAC, the YouTube lock,
free disk checked first) into projects/<slug>/podcast.mp4; stages.upload shows the progress; then status "waiting" = a normal request.
A failed download = status "error" + the reason in plain words (blocked / private / members-only / no space) - `start` refuses both.

STREAM requests (the Podcast Reaper "Stream" sub-tab; research/stream_clips/LESSONS.md; command "reap my stream"): kind "podcast" +
options.source_type "stream" (old podcast requests have no source_type and work exactly as before). Extra options:
  window [a, b] | null      the part of the VOD to clip (seconds); null = Claude scans the whole stream
  stream_type               irl | chatting | gaming_cam | gaming (frame advice in `show`; facecam boxes are given by hand for now)
  cast {"you": "Sam", "crew": ["Ana", "Leo"]}   the streamer (white captions) + crew / guests who agreed to appear
  chat "replay" | "file" | null, chat_names false, strip_music false, extra_links / extra files (Score Ladder: 3-5 streams)
  + every podcast field (clip_styles, per_style, instructions, notes, rules). Stages: upload / scan / pick / clips / transcribe / cut /
  render / join. A link with no window to a VOD over 90 min downloads the SOUND first (stream_audio.m4a, status waiting): `streamhooks`
  scans it, then `fetch <slug> --window a-b` downloads only the minutes that are clipped.

V3 options: clip_styles = several clip styles the member ticked (clip_style = the first one, kept for old requests), per_style = clips
in EACH style (shorts = per_style x styles), instructions = the member's "set up also instructions" (follow them like a brief).
Several styles -> pick the moments ONCE (one transcript read), then run parallel agents (Agent tool), one per clip style: each builds
and renders its own shorts with ids "<style>_<n>" from the shared moments (same clips.json, per-short "style" key) and reports the
files; `done` collects every out/*.mp4. One agent per style, max 3 at a time. Each agent edits ONLY its shorts with
`python -m studio.clipper short <slug> <id> [file.json]` (locked merge into clips.json) and calls `add <slug> <video>` per finished clip.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, os, sys, time
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
STAGES = [("upload", "Podcast upload"), ("transcribe", "Transcribe + track faces"), ("pick", "Pick the best moments"), ("cut", "Cut + reframe + style"),
          ("render", "Render"), ("join", "Check + deliver")]
STREAM_STAGES = [("upload", "Stream upload"), ("scan", "Scan the stream for moments"), ("pick", "Pick the moments"),
                 ("clips", "Download the clipped minutes"), ("transcribe", "Transcribe + track faces"), ("cut", "Cut + reframe + style"),
                 ("render", "Render"), ("join", "Check + deliver")]
AUDIO_FIRST_S = 90 * 60                 # a stream link longer than this, with no window: the sound first, then only the clipped minutes
RIGHTS = "Only streams you own, a client's, or a clipping program that allows it."


def is_stream(j):
    o = (j or {}).get("options") or {}
    return o.get("source_type") == "stream" or o.get("mode") == "stream"


def _stages(opts):
    return STREAM_STAGES if (opts or {}).get("source_type") == "stream" else STAGES


# a podcast WAV that could not be made clean (held open, no room on the disk): its clips are cut from it by seeking (2026-11-17 review:
# the log said "its render parts are still cut right", true only for a b-roll video's voice-over)
SEEK_NOTE = ("its clips are cut from it by seeking, so on an older ffmpeg they can come from the wrong moment - upload it again once "
             "no other program has it open and the disk has room")


def new_request(title, filename, save, opts, extras=None):
    """save(path) writes the uploaded file (streamed to disk: podcasts are several GB). extras = [(filename, save), ...]: more stream files
    of a Score Ladder request (extra_1.<ext> ...)"""
    import re, uuid
    jid = uuid.uuid4().hex[:8]
    stream = (opts or {}).get("source_type") == "stream"
    base = re.sub(r"[^a-z0-9]+", "-", (title or os.path.splitext(filename)[0]).lower()).strip("-")[:28] or ("stream" if stream else "podcast")
    slug = f"{base}-{jid[:4]}"
    pd = os.path.join(PROJ, slug); os.makedirs(pd, exist_ok=True)
    ext = os.path.splitext(filename)[1].lower() or ".mp4"
    save(os.path.join(pd, "podcast" + ext))
    from studio import voicecheck                         # 2026-11-16 (bug mwj48xrg): an audio-only podcast WAV whose header is not its
    voicecheck.make_clean(os.path.join(pd, "podcast" + ext), say=lambda m: _log(slug, m),    # sound is made clean once (it is cut by
                          orig="original_podcast" + ext,  # seeking); its original never named podcast.* (the scans and trim_upload glob it)
                          after=SEEK_NOTE)
    size = os.path.getsize(os.path.join(pd, "podcast" + ext))
    xs = []
    for n, (fn, sv) in enumerate(extras or [], 1):
        x = f"extra_{n}" + (os.path.splitext(fn)[1].lower() or ".mp4"); sv(os.path.join(pd, x)); xs.append(x)
        voicecheck.make_clean(os.path.join(pd, x), say=lambda m: _log(slug, m), after=SEEK_NOTE)
        size += os.path.getsize(os.path.join(pd, x))
    if xs:
        opts = dict(opts, extra_files=xs)
    j = {"id": jid, "slug": slug, "title": title or os.path.splitext(filename)[0], "created": time.time(), "kind": "podcast",
         "status": "waiting", "stage": "upload", "options": dict(opts, runner="claude"),
         "stages": {k: {"label": l, "status": "pending", "pct": 0, "detail": ""} for k, l in _stages(opts)}, "audio": "podcast" + ext}
    j["stages"]["upload"].update(status="done", pct=100, detail=f"{size / 1e6:.0f} MB" + (f" ({1 + len(xs)} streams)" if xs else ""))
    json.dump(j, open(os.path.join(pd, "job.json"), "w", encoding="utf-8"), indent=1)
    return j


def start_download(slug):
    """the background download of a link request (new_link_request(start=False) + extra files saved first)"""
    import threading
    threading.Thread(target=download, args=(slug,), daemon=True, name=f"podcast-dl-{slug}").start()


def new_link_request(title, url, opts, start=True):
    """the page's "Paste a link" source: the request is saved at once (status "downloading"), the episode downloads in a background
    thread of the page server (download() below) into projects/<slug>/podcast.mp4, then it is a normal request"""
    import re, threading, uuid
    jid = uuid.uuid4().hex[:8]
    stream = (opts or {}).get("source_type") == "stream"
    base = re.sub(r"[^a-z0-9]+", "-", (title or ("stream" if stream else "podcast")).lower()).strip("-")[:28] or ("stream" if stream else "podcast")
    slug = f"{base}-{jid[:4]}"
    pd = os.path.join(PROJ, slug); os.makedirs(pd, exist_ok=True)
    j = {"id": jid, "slug": slug, "title": title or ("Stream" if stream else "Podcast episode"), "created": time.time(), "kind": "podcast",
         "status": "downloading", "stage": "upload", "options": dict(opts, runner="claude", source_link=url, title_auto=not title),
         "stages": {k: {"label": l, "status": "pending", "pct": 0, "detail": ""} for k, l in _stages(opts)}, "audio": "podcast.mp4"}
    j["stages"]["upload"].update(label="Stream download" if stream else "Podcast download", status="running", pct=0,
                                 detail="Waiting to download the stream" if stream else "Waiting to download the episode")
    _save(os.path.join(pd, "job.json"), j)
    _log(slug, f"Download requested: {url}")
    if start:
        threading.Thread(target=download, args=(slug,), daemon=True, name=f"podcast-dl-{slug}").start()
    return j


LIVE_RULES = ("The stream itself is the footage: no stock filler, inserts only when they show exactly what is said. Graphics only as "
              "accents (max one every ~8 s), never a graphic every second.")


def is_live(j):
    return bool(((j or {}).get("options") or {}).get("source_live"))


def new_live_request(title, login, opts, console=False, slug=None, site="twitch"):
    """the Stream sub-tab's "Watch live" source (and `livewatch start` in the console): the request exists from the start in status
    "recording" (kind podcast, source_type stream, options.source_live); studio.livewatch records into the same folder and turns it
    "waiting" at the end (live_ready). The slug is the watch's: <login>-live-<4 hex>. site "youtube": login = the YouTube key
    (studio.livesrc.parse_youtube: @handle | UC... | v:<id>)"""
    import re, uuid
    from studio import livesrc as S
    site = site if site in S.SITES else "twitch"
    url = S.channel_url(login, site)
    shown = url.split("://", 1)[-1].replace("www.", "")
    jid = uuid.uuid4().hex[:8]
    if not slug:                                         # (a folder that does not exist yet: members watch the same streamer daily)
        from studio import livewatch as LW
        slug = LW.new_slug(login)
    pd = os.path.join(PROJ, slug); os.makedirs(pd, exist_ok=True)
    o = dict(opts or {})
    rights = o.pop("live_rights", None) or "client"
    if console:                                          # (no page form: the Stream tab's defaults)
        o.setdefault("clip_styles", ["stream_crew"]); o.setdefault("clip_style", "stream_crew"); o.setdefault("per_style", 3)
        o.setdefault("shorts", 3); o.setdefault("intro", False); o.setdefault("intro_style", "pop"); o.setdefault("rules", LIVE_RULES)
        o.setdefault("sfx", "with"); o.setdefault("instructions", ""); o.setdefault("notes", ""); o.setdefault("podcast", "")
        o.setdefault("guest", "")
    o.update(source_type="stream", mode="stream", window=None, chat="live", runner="claude", title_auto=not title,
             source_live={"site": site, "channel": login, "url": url, "watch": "live/watch.json", "rights": rights})
    o.setdefault("stream_type", "gaming_cam")             # (the Stream tab's default: the quick clips keep the whole picture)
    o.setdefault("cast", {"you": "", "crew": []})
    o.setdefault("chat_names", False)
    o.setdefault("strip_music", False)
    j = {"id": jid, "slug": slug, "title": title or f"{login} (live)", "created": time.time(), "kind": "podcast",
         "status": "recording", "stage": "upload", "options": o,
         "stages": {k: {"label": l, "status": "pending", "pct": 0, "detail": ""} for k, l in STREAM_STAGES}, "audio": "podcast.mp4"}
    j["stages"]["upload"].update(label="Stream recording", status="running", pct=0, detail="Starting the live watcher")
    _save(os.path.join(pd, "job.json"), j)
    _log(slug, f"Live watch requested: {shown} (rights: {rights})")
    return j


def live_progress(slug, b):
    """the watch's heartbeat -> the request card's line (every 30 s while recording)"""
    p = os.path.join(PROJ, slug, "job.json")
    try:
        j = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return
    if j.get("status") not in ("recording",):
        return
    s = int(b.get("rec_s") or 0)
    rec = f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"
    st = b.get("state") or "recording"
    word = {"waiting": "The stream is offline - waiting for it", "reconnecting": "Reconnecting to the stream"}.get(st, "Recording live")
    j["stages"]["upload"].update(status="running", detail=f"{word}: {rec} · {b.get('moments') or 0} moments")
    _save(p, j)


def live_ready(slug, w, info):
    """the end of a live watch (studio.livewatch.finish): the request turns "waiting" - podcast.mp4 (<= 90 min) or stream_audio.m4a
    (longer: `fetch <slug> --window a-b` cuts the clipped minutes FROM THE RECORDING), chat.json (rec clock) + moments_live.json"""
    p = os.path.join(PROJ, slug, "job.json")
    if not os.path.exists(p):
        return None
    j = json.load(open(p, encoding="utf-8"))
    o = j.setdefault("options", {})
    meta = (w.get("meta") or [{}])[-1] if w.get("meta") else {}
    rec_s = float(info.get("rec_s") or 0)
    h, m_ = int(rec_s // 3600), int(rec_s % 3600 // 60)
    dur = (f"{h} h {m_} min" if h else f"{m_} min") if rec_s >= 60 else f"{rec_s:.0f} s"
    ok = bool(info.get("audio"))
    if ok:
        det = f"{dur} recorded live · {info.get('moments_n') or 0} moments · {info.get('chat_n') or 0:,} chat messages"
    elif rec_s <= 0:                                     # (nothing to join - and nothing a retry could join: a terminal state)
        det = ("Nothing was recorded: the stream did not go live while the watcher waited for it - start watching again when the "
               "streamer is live")
    else:
        det = (f"{dur} recorded, but the recording could not be joined into one file - tell Claude to finish the live recording {slug} "
               f"(it joins it again; nothing is recorded again)")
    j["stages"]["upload"].update(label="Stream recording", status="done" if ok else "error", pct=100 if ok else 0, detail=det)
    if ok:
        j.update(status="waiting", stage="upload", audio=info["audio"])
        j.pop("error", None)
    else:
        j.update(status="error", error=det)
    j["source"] = {"title": meta.get("title"), "uploader": w.get("display") or w.get("login"), "duration": round(rec_s, 1),
                   "url": w.get("url"), "site": w.get("site") or "twitch", "mb": info.get("mb"), "live": True,
                   "audio_only": info.get("audio") == "stream_audio.m4a",
                   "started": w.get("started"), "ended": time.time()}
    sl = o.setdefault("source_live", {})
    sl.update(ended=time.time(), why=info.get("why"), rec_s=round(rec_s, 2), parts=info.get("parts"), gaps=info.get("gaps") or [],
              chat_n=info.get("chat_n"), moments="moments_live.json")
    if o.get("title_auto") and meta.get("title"):
        j["title"] = f"{w.get('display') or w.get('login')}: {meta['title']}"[:80]
    _save(p, j)
    _log(slug, f"Live recording ended ({info.get('why')}): {det}")
    return j


def live_window(slug, window):
    """`fetch <slug> --window a-b` on a live request: that part cut FROM THE RECORDING (stream copy, frame 0 = the start of the
    segment holding a) -> podcast.mp4 + window.json; the old analysis moves aside (*.prev)"""
    from studio import livecut as LC
    pd = os.path.join(PROJ, slug)
    a, b = float(window[0]), float(window[1])
    tmp = os.path.join(pd, "window_new.mp4")
    r = LC.window_file(os.path.join(pd, "rec"), a, b, tmp)
    if not r:
        print(f"{slug}: that part is not in the recording ({a:.0f}-{b:.0f} s) - python -m studio.livewatch status {slug} says how much "
              f"was recorded"); return False
    moved = _set_aside(slug)
    os.replace(tmp, os.path.join(pd, "podcast.mp4"))
    json.dump({"vod_a": r[0], "asked": [a, b], "vod_b": r[1], "file": "rec/",
               "note": "podcast.mp4 frame 0 = second vod_a of the live recording (the rec clock of chat.json / moments_live.json / "
                       "stream_audio.m4a)"}, open(os.path.join(pd, "window.json"), "w"), indent=1)
    p = os.path.join(pd, "job.json"); j = json.load(open(p, encoding="utf-8")); j["audio"] = "podcast.mp4"
    st = j["stages"].get("clips") or j["stages"]["upload"]
    st.update(status="done", pct=100, detail=f"Window {a / 60:.1f}-{b / 60:.1f} min cut from the live recording"); _save(p, j)
    print(f"{slug}: podcast.mp4 = {r[0]:.1f}-{r[1]:.1f} s of the live recording" + (f" (old analysis -> *.prev: {', '.join(moved)})" if moved else ""))
    return True


def _dl_lock(slug):
    """one download per request (the page thread and a console `fetch` never write the same file): projects/<slug>/.download.lock"""
    f = os.path.join(PROJ, slug, ".download.lock")
    for _ in range(2):
        try:
            fd = excl_open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd)
            return f
        except FileExistsError:                              # (also Windows' delete-pending lock file: held)
            try:
                pid = int(open(f).read().strip() or 0)
                from studio.joblock import _alive
                alive = pid and _alive(pid)
            except Exception:
                alive = False
            if alive:                                        # another process, or another page thread of this server, downloads it
                return None
            try:
                os.remove(f)                                 # a dead download (the page server was restarted): take it over
            except OSError:
                return None
    return None


def _dl_alive(j):
    """True while a download of this request runs (its lock file belongs to a live process)"""
    f = os.path.join(PROJ, j["slug"], ".download.lock")
    try:
        pid = int(open(f).read().strip() or 0)
        from studio.joblock import _alive
        return bool(pid and _alive(pid))
    except Exception:
        return False


def interrupted():
    """slugs of "Paste a link" requests still marked downloading with no live download (the page server stopped mid-download)"""
    out = []
    for p in glob.glob(os.path.join(PROJ, "*", "job.json")):
        try:
            j = json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(j, dict) and j.get("kind") == "podcast" and (j.get("status") == "downloading" or j.get("extras_pending")) \
                and (j.get("options") or {}).get("source_link") and j.get("slug") and not _dl_alive(j):
            out.append(j["slug"])
    return out


def download(slug, window=None, audio=False, extra=None):
    """download options.source_link into projects/<slug>/podcast.mp4 (page thread, or `python -m app.podcast fetch <slug>`); the request
    card shows the progress (stages.upload); ends as status "waiting" (a normal request) or "error" with the reason.
    Stream requests (options.source_type "stream") go through stream_download() (window / sound first / chat / extra streams)."""
    from studio import linkdl
    p = os.path.join(PROJ, slug, "job.json")
    try:
        if is_stream(json.load(open(p, encoding="utf-8"))):
            return stream_download(slug, window=window, audio=audio, extra=extra)
    except (OSError, ValueError):
        pass
    lk = _dl_lock(slug)
    if not lk:
        print(f"{slug}: a download of this request is already running - wait for it"); return False
    try:
        j = json.load(open(p, encoding="utf-8"))
        url = (j.get("options") or {}).get("source_link")
        if not url:
            print(f"{slug}: not a link request"); return False
        j.update(status="downloading", stage="upload"); j.pop("error", None)
        j["stages"]["upload"].update(status="running", detail="Starting the download"); _save(p, j)
        t0 = [0.0]

        def prog(done, total, phase, note=""):
            if phase != "done" and time.time() - t0[0] < 2:
                return
            t0[0] = time.time()
            if phase == "queue":
                txt, pct = "Waiting for the YouTube queue (one YouTube download at a time on this PC)", 0
            elif phase == "info":
                txt, pct = "Reading the episode page", 1
            elif phase == "convert":
                txt, pct = "Converting the video to mp4 (h264)", 99
            elif phase == "done":
                txt, pct = "Downloaded", 100
            else:
                pct = max(1, min(99, int(done * 100 / total))) if total else 1
                txt = f"Downloading the episode: {done / 1e6:.0f} of ~{total / 1e6:.0f} MB" if total else f"Downloading the episode: {done / 1e6:.0f} MB"
            jj = json.load(open(p, encoding="utf-8"))
            jj["stages"]["upload"].update(status="running" if pct < 100 else "done", pct=pct, detail=txt); _save(p, jj)

        try:
            info = linkdl.download(url, os.path.join(PROJ, slug, "podcast.mp4"), progress=prog)
        except linkdl.LinkError as e:
            j = json.load(open(p, encoding="utf-8"))
            j.update(status="error", error=str(e)); j["stages"]["upload"].update(status="error", detail=str(e)[:300]); _save(p, j)
            _log(slug, "Download failed: " + str(e)); print(f"{slug}: download failed - {e}"); return False
        except Exception as e:                                # never leave the card at "downloading"
            j = json.load(open(p, encoding="utf-8"))
            msg = f"The download failed: {str(e)[:200]}"
            j.update(status="error", error=msg); j["stages"]["upload"].update(status="error", detail=msg); _save(p, j)
            _log(slug, msg); print(f"{slug}: {msg}"); return False
        j = json.load(open(p, encoding="utf-8"))
        mins = f", {info['duration'] / 60:.0f} min" if info.get("duration") else ""
        j["stages"]["upload"].update(status="done", pct=100, detail=f"{info['mb']:.0f} MB downloaded{mins}")
        j.update(status="waiting", stage="upload", audio="podcast.mp4",
                 source={k: info.get(k) for k in ("title", "uploader", "duration", "url", "site", "mb")})
        if (j.get("options") or {}).get("title_auto") and info.get("title"):
            j["title"] = info["title"][:80]
        _save(p, j); _log(slug, f"Episode downloaded ({info['mb']:.0f} MB{mins}) - waiting for the Claude console")
        print(f"{slug}: downloaded {info['mb']:.0f} MB -> projects/{slug}/podcast.mp4"); return True
    finally:
        try:
            os.remove(lk)
        except OSError:
            pass


def _prog(p, stage, what):
    """a linkdl progress callback that moves the request card (stages[stage])"""
    t0 = [0.0]

    def prog(done, total, phase, note=""):
        if phase != "done" and time.time() - t0[0] < 2:
            return
        t0[0] = time.time()
        if phase == "queue":
            txt, pct = note or "Waiting for the download queue (one download at a time on this PC)", 0
        elif phase == "info":
            txt, pct = "Reading the stream page", 1
        elif phase == "convert":
            txt, pct = note or "Converting", 99
        elif phase == "done":
            txt, pct = "Downloaded", 100
        else:
            pct = max(1, min(99, int(done * 100 / total))) if total else 1
            txt = f"Downloading {what}: {done / 1e6:.0f} of ~{total / 1e6:.0f} MB" if total else f"Downloading {what}: {done / 1e6:.0f} MB"
        jj = json.load(open(p, encoding="utf-8"))
        jj["stages"][stage].update(status="running" if pct < 100 else "done", pct=pct, detail=txt); _save(p, jj)
    return prog


def _real_start(f, a, b):
    """a stream-copy cut starts at the keyframe BEFORE a: the file runs (duration - (b - a)) s longer -> the real VOD second of its frame 0"""
    import subprocess
    try:
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout or 0)
    except (OSError, ValueError):
        return a
    return round(max(0.0, a - max(0.0, d - (b - a))), 3) if d else a


def _set_aside(slug):
    """a new window replaces podcast.mp4: the old analysis (words / faces / info / vocals / strip_mix / moments) belongs to the old file
    -> *.prev (one list for every tool: studio.streamclips.ANALYSIS)"""
    from studio.streamclips import set_aside
    return set_aside(slug, ".prev")


def stream_download(slug, window=None, audio=False, extra=None):
    """a stream link: a window of the VOD -> podcast.mp4 + window.json; no window + longer than 90 min -> the SOUND first
    (stream_audio.m4a) for streamhooks; a YouTube chat replay when the member asked for it; then the extra streams (Score Ladder)"""
    from studio import linkdl
    p = os.path.join(PROJ, slug, "job.json"); pd = os.path.join(PROJ, slug)
    try:
        j0 = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        j0 = {}
    if is_live(j0):                                      # a live recording never downloads: everything is on this PC already
        if window is not None and not extra:
            return live_window(slug, window)
        print(f"{slug}: recorded live - everything is on this PC already (fetch {slug} --window a-b cuts the minutes you clip "
              f"from the recording)"); return False
    lk = _dl_lock(slug)
    if not lk:
        print(f"{slug}: a download of this request is already running - wait for it"); return False
    try:
        j = json.load(open(p, encoding="utf-8")); o = j.get("options") or {}
        links = [o.get("source_link")] + list(o.get("extra_links") or [])
        n = int(extra or 0)
        if n and n >= len(links):
            print(f"{slug}: no extra stream {n} (this request has {len(links) - 1})"); return False
        url = links[n]
        if not url and window is not None and not n:          # an UPLOADED stream: cut the window out of the file here (no download)
            return trim_upload(slug, window)
        if not url:
            print(f"{slug}: not a link request"); return False
        win = window if window is not None else (o.get("window") if not n and not audio else None)
        stage = "clips" if (window is not None and not n) else "upload"
        first_time = j.get("status") == "downloading"
        j.update(status="downloading" if first_time else j.get("status"), stage=stage if first_time else j.get("stage")); j.pop("error", None)
        j["stages"][stage].update(status="running", detail="Starting the download"); _save(p, j)
        out = os.path.join(pd, f"extra_{n}.mp4" if n else "podcast.mp4")
        what = (f"stream {n + 1} of {len(links)}" if len(links) > 1 else "the stream") + (" (window)" if win else "")
        kw = {"window": tuple(win) if win else None, "audio_only": bool(audio), "audio_out": os.path.join(pd, f"extra_{n}.m4a" if n else "stream_audio.m4a"),
              "audio_if_longer": None if (win or audio) else AUDIO_FIRST_S, "chat": bool(o.get("chat") == "replay" and not n and not window)}
        replace = bool(win and not n and os.path.exists(out))
        dl_out = os.path.join(pd, "window_new.mp4") if replace else out     # a new window: the old podcast.mp4 + its analysis stay until
        try:                                                                 # the new one has fully arrived
            info = linkdl.download(url, dl_out, progress=_prog(p, stage, what), **kw)
        except linkdl.LinkError as e:
            if replace and os.path.exists(dl_out):
                os.remove(dl_out)
            j = json.load(open(p, encoding="utf-8"))
            if first_time:
                j.update(status="error", error=str(e))
            j["stages"][stage].update(status="error", detail=str(e)[:300]); _save(p, j)
            _log(slug, "Download failed: " + str(e)); print(f"{slug}: download failed - {e}"); return False
        except Exception as e:
            j = json.load(open(p, encoding="utf-8")); msg = f"The download failed: {str(e)[:200]}"
            if first_time:
                j.update(status="error", error=msg)
            j["stages"][stage].update(status="error", detail=msg); _save(p, j)
            _log(slug, msg); print(f"{slug}: {msg}"); return False
        if replace and os.path.exists(dl_out):
            moved = _set_aside(slug)
            os.replace(dl_out, out)
            if moved:
                print(f"{slug}: a new window - the old analysis moved aside: {', '.join(f + '.prev' for f in moved)}")
        j = json.load(open(p, encoding="utf-8"))
        mins = f", {info['duration'] / 60:.0f} min" if info.get("duration") else ""
        if info.get("window") and not n:
            a, b = info["window"]
            json.dump({"vod_a": _real_start(out, a, b), "asked": [a, b], "vod_b": b, "url": url,
                       "note": "podcast.mp4 frame 0 = VOD second vod_a (cut at the keyframe before the asked start)"},
                      open(os.path.join(pd, "window.json"), "w"), indent=1)
        if info.get("chat"):
            try:
                from studio import streamclips
                streamclips.import_chat(slug, info["chat"])
            except SystemExit as e:
                print(f"{slug}: chat replay not read ({e})")
        src = {k: info.get(k) for k in ("title", "uploader", "duration", "vod_duration", "url", "site", "mb", "window", "audio_only")}
        if n:
            j.setdefault("extras", {})[str(n)] = dict(src, file=os.path.basename(info.get("audio") or out))
            j["stages"][stage].update(status="done", pct=100, detail=f"Stream {n + 1}: {info['mb']:.0f} MB{mins}")
        elif info.get("audio_only"):
            j["stages"]["upload"].update(status="done", pct=100, detail=f"Sound downloaded ({info['mb']:.0f} MB{mins}) - Claude scans it, then "
                                                                      f"downloads only the minutes it clips")
            j.update(audio="stream_audio.m4a", source=src)
        else:
            j["stages"][stage].update(status="done", pct=100, detail=f"{info['mb']:.0f} MB downloaded{mins}" + (" (your window)" if info.get("window") else ""))
            j.update(audio="podcast.mp4", source=src)
        if n:
            j["extras_pending"] = [k for k in (j.get("extras_pending") or []) if k != n]
        elif first_time and len(links) > 1:
            j["extras_pending"] = list(range(1, len(links)))   # the other streams of a Score Ladder request (resumed after a restart)
        if first_time:
            j.update(status="waiting", stage="upload")
        if o.get("title_auto") and info.get("title") and not n:
            j["title"] = info["title"][:80]
        _save(p, j); _log(slug, f"Stream {n + 1 if n else 1} downloaded ({info['mb']:.0f} MB{mins}" + (", sound only" if info.get("audio_only") else "") + ")")
        print(f"{slug}: downloaded {info['mb']:.0f} MB -> projects/{slug}/{os.path.basename(info.get('audio') or out)}")
    finally:
        try:
            os.remove(lk)
        except OSError:
            pass
    if first_time and not n and len(links) > 1:              # a Score Ladder request: the other streams, one after another
        download_extras(slug)
    return True


def download_extras(slug):
    """the extra streams of a Score Ladder request still to download (job.json extras_pending), one after another"""
    p = os.path.join(PROJ, slug, "job.json")
    for k in list((json.load(open(p, encoding="utf-8")) or {}).get("extras_pending") or []):
        stream_download(slug, audio=False, extra=k)


def resume(slug):
    """the page server restarted: a request still downloading starts again; a Score Ladder request whose extra streams were not all
    downloaded gets the rest"""
    p = os.path.join(PROJ, slug, "job.json")
    j = json.load(open(p, encoding="utf-8"))
    if j.get("status") == "downloading":
        return download(slug)
    if j.get("extras_pending"):
        return download_extras(slug)


def trim_upload(slug, window):
    """an uploaded stream (up to 12 h): only the window becomes podcast.mp4 (stream copy, cut at keyframes); the upload is kept once as
    source_full.<ext>; window.json records the offset; an earlier analysis moves aside (*.prev)"""
    import subprocess
    pd = os.path.join(PROJ, slug)
    full = glob.glob(os.path.join(pd, "source_full.*"))
    if not full:
        srcs = [f for f in glob.glob(os.path.join(pd, "podcast.*")) if not f.endswith((".prev", ".mp3", ".before_compile"))]
        if not srcs:
            print(f"{slug}: no uploaded stream file"); return False
        dst = os.path.join(pd, "source_full" + os.path.splitext(srcs[0])[1]); os.replace(srcs[0], dst); full = [dst]
        undo = (dst, srcs[0])
    else:
        undo = None
    a, b = float(window[0]), float(window[1])
    out, tmp = os.path.join(pd, "podcast.mp4"), os.path.join(pd, "window_new.mp4")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", full[0], "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy",
                        "-avoid_negative_ts", "make_zero", "-movflags", "+faststart", tmp], capture_output=True, text=True)
    if r.returncode or not os.path.exists(tmp):
        if undo:
            os.replace(*undo)                             # the upload goes back to podcast.* (nothing changed)
        print(f"{slug}: the window could not be cut ({(r.stderr or '')[-160:]})"); return False
    moved = _set_aside(slug)                              # only now: a failed cut leaves the old podcast.mp4 + its analysis as they were
    for old in [f for f in glob.glob(os.path.join(pd, "podcast.*")) if f.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".m4v"))]:
        os.remove(old)                                    # an earlier window (the upload itself is source_full.*)
    os.replace(tmp, out)
    json.dump({"vod_a": _real_start(out, a, b), "asked": [a, b], "vod_b": b, "file": os.path.basename(full[0]),
               "note": "podcast.mp4 frame 0 = second vod_a of the upload (cut at the keyframe before the asked start)"},
              open(os.path.join(pd, "window.json"), "w"), indent=1)
    p = os.path.join(pd, "job.json"); j = json.load(open(p, encoding="utf-8")); j["audio"] = "podcast.mp4"
    st = j["stages"].get("clips") or j["stages"]["upload"]
    st.update(status="done", pct=100, detail=f"Window {a / 60:.1f}-{b / 60:.1f} min cut from the upload"); _save(p, j)
    print(f"{slug}: podcast.mp4 = {a:.0f}-{b:.0f} s of {os.path.basename(full[0])}" + (f" (old analysis -> *.prev: {', '.join(moved)})" if moved else ""))
    return True


def _cast_block(o, style="stream_crew"):
    """the member's cast as a clips.json "cast" (A = the streamer, white in Crew Colors)"""
    c = o.get("cast") or {}
    out = {"A": {"label": (c.get("you") or "YOU").upper()[:24]}}
    for k, name in enumerate([x for x in c.get("crew") or [] if x][:6]):
        out[chr(ord("B") + k)] = {"label": str(name).upper()[:24]}
    return out


def _load(slug):
    p = os.path.join(PROJ, slug, "job.json")
    if not os.path.exists(p):
        sys.exit(f"no request {slug}")
    return p, json.load(open(p, encoding="utf-8"))


def _save(p, j):
    tmp = p + ".tmp"; json.dump(j, open(tmp, "w", encoding="utf-8"), indent=1); os.replace(tmp, p)


def _log(slug, msg):
    with open(os.path.join(PROJ, slug, "job.log"), "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')}  {msg}\n")


FRAME_ADVICE = {
    "irl": "IRL / handheld: the style's frame rules (close crop on whoever acts or reacts, the window on its own blur for group moments); "
           "\"track\" follows the face",
    "chatting": "just chatting: the webcam fills the frame - close crops; jump cuts reframe (Neon Talk) - keep the member's own overlay as proof it was live",
    "gaming_cam": "gaming with a facecam: give \"frames\" by hand - [a, b, \"cam\", {\"box\": [x, y, w, h]}] for reactions, [a, b, \"stack\", "
                  "{\"top\": <cam box>, \"bottom\": <game box>}] for play + face, [a, b, \"game\", {\"box\": ...}]; read the boxes off a frame "
                  "(automatic facecam detection is not built yet - no gameplay study so far)",
    "gaming": "gaming without a facecam: [a, b, \"game\"] frames (+ \"box\" for the action), the streamer's voice in the captions; "
              "rage / clutch moments come from loudness + chat + turn words",
}


def _show_live(slug, j):
    """the LIVE block of `show`: what the live watcher recorded, what it could not, the chat, its moments (candidates)"""
    sl = (j.get("options") or {}).get("source_live") or {}
    rec_s = float(sl.get("rec_s") or (j.get("source") or {}).get("duration") or 0)
    gaps = sl.get("gaps") or []
    ads, drops = [g for g in gaps if g[2] == "ad"], [g for g in gaps if g[2] == "drop"]
    fm = lambda s: f"{int(s) // 60}:{int(s) % 60:02d}"                         # noqa: E731
    h, m_ = int(rec_s // 3600), int(rec_s % 3600 // 60)
    nr = " + ".join(x for x in ((f"{len(ads)} ad break(s) ({fm(sum(g[1] for g in ads))})" if ads else ""),
                                (f"{len(drops)} drop(s) ({fm(sum(g[1] for g in drops))})" if drops else "")) if x)
    src = (sl.get("url") or "").split("://", 1)[-1].replace("www.", "") or f"twitch.tv/{sl.get('channel')}"
    print(f"LIVE: recorded live from {src}: " + (f"{h} h {m_} min" if h else f"{m_} min")
          + (f"; not recorded: {nr}" if nr else "") + f"; chat: {sl.get('chat_n') or 0:,} live messages (names stay on this PC)"
          + (f"; ended: {sl.get('why')}" if sl.get("why") else ""))
    if j.get("status") in ("recording", "finishing"):
        print(f"  still {'recording' if j['status'] == 'recording' else 'finishing'} - python -m studio.livewatch status {slug}; "
              f"`start` waits until it is a normal request")
    print(f"  the watcher's moments: python -m studio.livewatch moments {slug} (rec seconds = podcast.mp4 / stream_audio.m4a seconds) - "
          f"candidates: confirm each with streamhooks / the transcript")
    if j.get("audio") == "stream_audio.m4a":
        print(f"  over 90 min: only the SOUND was joined (stream_audio.m4a); `python -m app.podcast fetch {slug} --window a-b` cuts the "
              f"minutes you clip FROM THE RECORDING (rec/ - no download)")


def _show_stream(slug, j, sts):
    o = j["options"]
    win = o.get("window")
    from studio.streamclips import fmt_t
    print(f"STREAM request: type {o.get('stream_type') or '?'} | window {fmt_t(win[0]) + '-' + fmt_t(win[1]) if win else 'none (scan the whole stream)'}"
          f" | chat {o.get('chat') or 'no'} (names {'shown' if o.get('chat_names') else 'anonymised'}) | strip music {'yes' if o.get('strip_music') else 'no'}"
          + (f" | {1 + len(o.get('extra_links') or o.get('extra_files') or [])} streams (Score Ladder)" if (o.get('extra_links') or o.get('extra_files')) else ""))
    print(f"rights: {RIGHTS}")
    if is_live(j):
        _show_live(slug, j)
    have_v = os.path.exists(os.path.join(PROJ, slug, "podcast.mp4")) or glob.glob(os.path.join(PROJ, slug, "podcast.*"))
    have_a = glob.glob(os.path.join(PROJ, slug, "stream_audio.*"))
    print(f'clips.json "cast": {json.dumps(_cast_block(o), ensure_ascii=False)}   (A = the streamer; only people who agreed to appear)')
    print("frames: " + FRAME_ADVICE.get(o.get("stream_type") or "irl", FRAME_ADVICE["irl"]))
    print("steps (\"reap my stream\"):")
    steps = []
    trimmed = os.path.exists(os.path.join(PROJ, slug, "window.json"))
    if win and have_v and not trimmed and not o.get("source_link"):     # an UPLOAD with a window: cut that part out first
        steps.append(f"python -m app.podcast fetch {slug} --window {fmt_t(win[0])}-{fmt_t(win[1])}   (cuts the member's part out of the upload; "
                     f"the whole recording is kept as source_full.*) - BEFORE anything else")
    steps.append(f"python -m studio.clipper streamhooks {slug}" + (" --window a-b" if not win and not have_v else "") +
                 "   (moments from the sound: spikes, laughs / crowd, the held breath, chat, turns; moments.json = podcast.mp4 seconds"
                 + (", VOD seconds while only the sound is here" if have_a and not have_v else "") + ")"
                 + ("   <- the SOUND is here, the video not yet" if have_a and not have_v else ""))
    if have_a and not have_v:
        steps.append(f"python -m app.podcast fetch {slug} --window h:mm:ss-h:mm:ss   (only the minutes you clip, ~30 s margin each side; "
                     f"streamhooks prints the window), then streamhooks again on the video")
    steps.append(f"python -m studio.clipper ingest {slug} --stream   (Demucs vocals + WhisperX small: crowd audio) + faces {slug}"
                 + ("; then streamhooks again (words + faces join the scores)" if not (have_a and not have_v) else ""))
    steps.append("clips.json shorts in the stream styles: \"segments\", \"speakers\", \"labels\", \"lines\" (hand-timed captions on crowd audio), "
                 "\"frames\", \"payoff\", \"verdict\" (keys: studio/streamclips.py docstring); build / render / sheet as usual")
    for k, line in enumerate(steps, 1):
        print(f"  {k}. {line}")
    if j.get("extras_pending"):
        print(f"  (still downloading the other streams: {', '.join('extra_' + str(x) for x in j['extras_pending'])} - wait, or "
              f"python -m app.podcast fetch {slug} --extra N)")
    if o.get("chat") == "file" or o.get("chat_file"):
        print(f"  chat: python -m studio.clipper chat {slug} projects/{slug}/{o.get('chat_file') or 'chat.<ext>'}")
    if o.get("extra_links") or o.get("extra_files"):
        xs = o.get("extra_files") or [f"extra_{k}.mp4" for k in range(1, len(o.get('extra_links') or []) + 1)]
        print(f"  Score Ladder: python -m studio.clipper compile {slug} podcast.mp4:<a>-<b> " + " ".join(f"{x}:<a>-<b>" for x in xs)
              + "   (smallest number first; the counter keys = the member's REAL numbers)")
    from app.reqtool import sfx_on
    other = ("the sound agent with the style's sound_note (clip.json)" if sfx_on(j) else
             "NO sound effects (the member's choice): `python -m studio.sounddesign auto <slug>:<clip id> <video> --no-sfx` per clip (SOUND block above)")
    if "stream_crew" in sts or any(s.startswith("stream_crew") for s in sts):
        print("  sound: stream_crew = RAW stream sound (-13 LUFS), NO sound agent (clip.json \"sound\": \"raw\"); the other stream styles: " + other)
    else:
        print("  sound: " + ("the sound agent per clip, with the style's sound_note (clip.json)" if sfx_on(j) else other))


def main(a):
    cmd = a[0] if a else "list"
    if cmd == "list":
        rows = [json.load(open(p, encoding="utf-8")) for p in glob.glob(os.path.join(PROJ, "*", "job.json"))]
        rows = [j for j in rows if isinstance(j, dict) and j.get("kind") == "podcast" and j.get("status") != "done"]
        for j in sorted(rows, key=lambda x: x.get("created") or 0):
            o = j["options"]
            if j["status"] in ("recording", "finishing"):     # a Watch live request: the live watcher records it right now
                st = j["stages"]["upload"]
                print(f'{j["slug"]:36s} {"recording live" if j["status"] == "recording" else "finishing"} - {st.get("detail", "")}  '
                      f'(python -m studio.livewatch status {j["slug"]})  "{j["title"]}"')
                continue
            if j["status"] == "downloading":                  # a "Paste a link" request still on its way
                st = j["stages"]["upload"]
                print(f'{j["slug"]:36s} downloading {st.get("pct", 0)}% - {st.get("detail", "")}'
                      + ("" if _dl_alive(j) else f'  (INTERRUPTED: python -m app.podcast fetch {j["slug"]})') + f'  "{j["title"]}"')
                continue
            print(f'{j["slug"]:36s} {j["status"]:8s} {"[stream] " if is_stream(j) else ""}intro={o.get("intro")} shorts={o.get("shorts")} intro_style={o.get("intro_style")} '
                  f'clip_styles={",".join(o.get("clip_styles") or [o.get("clip_style") or "pop"])} per_style={o.get("per_style") or o.get("shorts")} '
                  f'instructions={"yes" if o.get("instructions") else "no"} "{j["title"]}"')
        if not rows:
            print("no podcast requests waiting")
        return
    keys = [k for k, _ in STAGES]
    verbs = ("show", "rules", "start", "set", "add", "done", "error", "fetch")
    if len(a) >= 2 and os.path.exists(os.path.join(PROJ, a[1], "job.json")):
        try:
            keys = list(json.load(open(os.path.join(PROJ, a[1], "job.json"), encoding="utf-8")).get("stages") or {}) or keys   # stream requests
        except (OSError, ValueError):
            pass
    if cmd not in verbs or len(a) < 2:
        sys.exit(f"usage: python -m app.podcast list | {' | '.join(verbs)} <slug> ...   (set <slug> <stage> <pct> [detail], stages: {' | '.join(keys)})")
    slug = a[1]; p, j = _load(slug)
    if cmd == "fetch" and is_stream(j) and ("--window" in a or "--audio" in a or "--extra" in a):
        win = None
        if "--window" in a:
            w = a[a.index("--window") + 1].split("-", 1)
            from studio.streamclips import hms
            win = [hms(w[0]), hms(w[1])]
        ex = int(a[a.index("--extra") + 1]) if "--extra" in a else None
        sys.exit(0 if stream_download(slug, window=win, audio="--audio" in a, extra=ex) else 1)
    if cmd == "fetch" and is_live(j):
        sys.exit(0 if stream_download(slug) else 1)
    if cmd == "fetch":                                # only a request still waiting for its episode: never overwrite a podcast in use
        have = os.path.exists(os.path.join(PROJ, slug, "podcast.mp4"))
        if j.get("status") not in ("downloading", "error") and have and "--force" not in a:
            sys.exit(f"{slug}: the episode is already downloaded ({j.get('status')}) - `fetch {slug} --force` downloads it again "
                     "(and puts the request back to downloading)")
        sys.exit(0 if download(slug) else 1)
    if cmd == "start" and j.get("status") in ("recording", "finishing"):
        sys.exit(f"{slug}: still recording live - it becomes a normal request when the stream ends or you press Stop "
                 f"(python -m studio.livewatch status {slug})")
    if cmd == "start" and (j.get("status") == "downloading" or not (os.path.exists(os.path.join(PROJ, slug, j.get("audio") or "podcast.mp4"))
                                                                    or (is_stream(j) and glob.glob(os.path.join(PROJ, slug, "stream_audio.*"))))):
        st = j["stages"]["upload"]
        sys.exit(f"{slug}: the episode is not on this PC yet ({j.get('status')}: {st.get('detail') or j.get('error') or 'no podcast file'})"
                 + ("" if j.get("status") == "downloading" and _dl_alive(j) else f" - python -m app.podcast fetch {slug} downloads it again"))
    if cmd == "show":
        print(json.dumps({k: j.get(k) for k in ("slug", "title", "status", "options", "audio")}, indent=1, ensure_ascii=False))
        o = j["options"]; sts = o.get("clip_styles") or [o.get("clip_style") or "pop"]
        if o.get("source_link"):
            src_ = j.get("source") or {}
            print(f'source: a link ({o["source_link"]}) - {j.get("status")}, {j["stages"]["upload"].get("detail")}'
                  + (f' | {src_.get("title")}' + (f' by {src_["uploader"]}' if src_.get("uploader") else "") if src_ else ""))
        print(f'plan: {"intro (" + str(o.get("intro_style")) + ") + " if o.get("intro") else ""}{o.get("per_style") or o.get("shorts")} clip(s) in each of: {", ".join(sts)}'
              + (" -> one parallel agent per style" if len(sts) > 1 else ""))
        if o.get("instructions"):
            print("member's instructions:")
            print(o["instructions"])
        from app.reqtool import rules_block, sound_block
        print(rules_block(j))
        print(sound_block(j))                              # the member's "Sound effects" choice: with = the agent per clip, without = auto --no-sfx
        if not is_stream(j):
            print(f"moment picking (research/clips_viral/LESSONS.md): python -m studio.clipper hooks {slug}  (scored candidates + cut-in / cut-out),"
                  f" punchlines {slug} --from <cut-in>  (buttons, loop words, reaction pauses to keep); then read them in `transcript`")
        if not is_stream(j):
            print("talking-head effects (optional ACCENTS on one-speaker close-ups, full-frame styles: pop, karaoke, visualpod, reactcut "
                  "+ the 16 Clipper styles; not podpro / newsframe): clips.json fx {\"type\": \"talkfx\", \"fx\": ..., \"a\", \"b\"} on the key word, max one "
                  "every ~8 s - `python -m studio.talkfx list` / `info <fx>`; reels, numbers, names = the member's own (never invented); "
                  "NO profile cards here (pastel-word / profile-wall / glass-widgets name, comment-box reply: the speaker's face next to a name - the face "
                  "on screen is the guest's / the show's - refused unless the member clips their OWN show and is on screen: \"speaker_is_member\": true)")
        if any(s in ("visualpod", "reactcut") for s in sts):
            print("visualpod = b-roll on every named thing (40-70 % for a description moment), face for opinions + the button; "
                  "reactcut = react fx after the strong lines, keep_pauses, split on a held pause")
        if is_stream(j):
            _show_stream(slug, j, sts)
        return
    if cmd == "rules":
        from app.reqtool import rules_of
        print(rules_of(j) or "(no rules given - use the style defaults)"); return
    if cmd == "start":
        j["status"] = "running"; j.pop("error", None); _log(slug, "Claude started working on it")
    elif cmd == "set":
        try:
            key, pct = a[2], int(float(a[3])); detail = " ".join(a[4:])
        except (IndexError, ValueError):
            sys.exit(f"usage: python -m app.podcast set <slug> <stage> <pct> [detail]   stages: {' | '.join(keys)}")
        if key not in keys:
            sys.exit(f"unknown stage {key} - stages: {' | '.join(keys)}")
        for k in keys[:keys.index(key)]:
            j["stages"][k].update(status="done", pct=100)
        st = j["stages"][key]; st.update(status="done" if pct >= 100 else "running", pct=pct)
        if detail:
            st["detail"] = detail; _log(slug, f"{st['label']}: {detail}")
        j["stage"] = key; j["status"] = "running"
    elif cmd == "add":                                # a parallel style agent finished a clip: it shows under My videos right away
        vids = j.get("videos") or []
        for f in a[2:]:
            f = os.path.abspath(f if os.path.isabs(f) or os.path.exists(f) else os.path.join(PROJ, f))
            if not os.path.exists(f):
                sys.exit(f"no such video: {f}")
            r = os.path.relpath(f, PROJ).replace("\\", "/")
            if r.startswith(".."):
                sys.exit(f"the video must be inside projects/: {f}")
            if r not in vids:
                vids.append(r)
        if len(a) < 3:
            sys.exit("usage: python -m app.podcast add <slug> <video> [...]")
        j["videos"] = vids; j["video"] = vids[0] if vids else None; _log(slug, f"{len(vids)} clip(s) ready")
    elif cmd == "done":
        for k in keys:
            j["stages"][k].update(status="done", pct=100)
        outs = sorted(f for f in glob.glob(os.path.join(PROJ, slug, "out", "*.mp4")) if not os.path.basename(f).endswith("_raw.mp4"))
        found = [os.path.relpath(f, PROJ).replace("\\", "/") for f in outs]   # + clips added with `add` from elsewhere (still on disk)
        from app.reqtool import _prefer_sd                              # <clip>_sd.mp4 (sound design) replaces its raw twin on the page
        j["videos"] = _prefer_sd(found + [v for v in (j.get("videos") or []) if v not in found and os.path.exists(os.path.join(PROJ, v))])
        outs = j["videos"]
        j["video"] = j["videos"][0] if j["videos"] else None
        j["status"] = "done"; j["stage"] = "join"; _log(slug, f"All done: {len(outs)} videos.")
    elif cmd == "error":
        j["status"] = "error"; j["error"] = " ".join(a[2:]); _log(slug, "ERROR: " + j["error"])
    _save(p, j); print(slug, j["status"], j["stage"])
    if cmd == "done":
        try:                                    # (2026-11-30) the NEXT STEP block: one question with what to do next (studio/suggest.py)
            from studio import suggest as _SG
            _SG.emit("clip_done", slug=slug, video=j.get("video"), job=j)
        except Exception:                       # noqa: BLE001 - a suggestion never stops this
            pass


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
