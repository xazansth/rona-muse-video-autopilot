# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE LIVE TRACKER around Channel Autopilot (studio/autopilot.py): a 2nd channel of the member's own, the pause while clips are
sourced, and the status dot (Autopilot page + the bell in the studio header).

  python -m studio.autopilot channels                     the tracked channels with their dot in words + what pauses them
  python -m studio.autopilot channel add <link>           track a 2nd channel (only with a download proxy: it is read on a proxy lane)
  python -m studio.autopilot channel remove <cid|@handle> stop tracking it (archived: its numbers stay, adding it again restores them)
  python -m studio.autopilot channel use <cid|@handle>    Full Autopilot makes the videos for that channel instead
  GET /api/autopilot/status                                the dots (no YouTube call: files only)

TWO CHANNELS (state.json "channels", max 2): the first one is the channel Full Autopilot makes videos for (switchable, never during a
video in the making: catalog / angle / queue are kept per channel); the 2nd is tracked only - its own track.json, why-lists, notes,
Studio export and bell items in its folder (channels/<cid>/; dir "" = library/autopilot itself, where the first channel ever keeps
its files). A 2nd channel needs a download proxy (studio.netproxy lanes): it is read on a proxy lane (lane 2 when the member has two
proxies, else the one proxy), never on the home internet - nichefinder._page follows the lane. Two channels on ONE proxy: each is
read half as often (share_factor), so the proxy is never read more than with one channel. Removing a channel archives it (its files
stay, its folder too - "" included); adding the same channel again brings its history back.

NO TRACKING WHILE SOURCING: sourcing() lists what downloads YouTube footage on this PC right now (files only, cached a few s): a project
footage lock (projects/<slug>/.fetch.lock: studio.fetch / rushes download), a link download (projects/<slug>/.download.lock,
user_styles/<id>/.download.lock), a Video Reaper channel fetch (user_styles/<id>/.fetch.lock, not "analyze"), a proxy lane held by a
download, a page / console request at a footage step (job.json, written in the last 45 min), a project whose progress.json is at
"footage" under 85 % (45 min), a download job's own mark (research/.yt.downloads/: studio.ytlock.downloading() - hookdoc clips, the
Head Cast reference, Clone this style, ...), and the YouTube lock held by a download (research/.yt.lock.json: YtLock(what=...) or a
download command). While any is there, and for COOLDOWN after the last one ended (the tracker's own record, or the downloader's
research/.yt.downloads/last.json), the tracker reads nothing (no views check, no feed refresh, no transcript or thumbnail check, no
Shorts winners) and resumes by itself: one channel a step, >= SPACING between two channel reads (a failed one counts), and for
RESUME_S after the pause ONE YouTube read a step in all (no catch-up burst). Every read of the views check re-checks the pause under
the YouTube lock right before it goes out. Video making goes on (renders never touch YouTube).

THE DOT (status(), per channel; the worst one in the header): GREEN "Tracking" = the last read worked, nothing blocks it; ORANGE
"Paused" = clips are being sourced / a video downloads (the tip says what, and that it resumes by itself); RED "Blocked" = YouTube
blocked a read (bot check / 429 / consent page: the tip says it in plain words and when it retries - a blocked channel is not tried
again before then); RED "Problem" = the last read failed for another reason, or the 2nd channel's download proxy does not work right
now (the tip says why; a failed read waits one normal gap before the next try); GREY = tracking off / not read yet / a 2nd channel
without a proxy.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, threading, time

from studio import autopilot as AP
from studio import jsonio as JIO     # (2026-11-17: state.json / track.json read and rewritten while the page polls them)

COOLDOWN = 10 * 60                   # s after the last sourcing signal before the tracker reads again
SPACING = 5 * 60                     # s between two channel reads (two channels never read back to back)
RESUME_S = 20 * 60                   # s after a pause with ONE YouTube read a loop step in all
FRESH_JOB = 45 * 60                  # a job.json / progress.json not written for this long is not "running" any more (a crashed console job)
UI_AGE = 15                          # s the page / the bell reuse the last sourcing scan (the loop: 5 s; a read about to go out: none)
PAUSE_J = "track_pause.json"         # in AP.D: {active, since, last_seen, ended, what, done, last_read, last_try}
NEED_PROXY_2ND = ("A 2nd channel needs a download proxy so your home internet isn't read twice as often - add one under Download proxies on "
                  "the studio page (at the top of HOME), then come back here.")
PROXY_DOWN_2ND = ("Your download proxy is not working right now ({why}) - fix it under Download proxies on the studio page "
                  "(at the top of HOME). This 2nd channel is never read on your home internet, so it waits until a proxy works.")
FOOT = {"fetch": "finding its footage", "footage": "finding its footage", "find": "finding its clips", "breakdown": "breaking down a "
        "reference video", "broll": "finding its b-roll"}
DL_WHAT = re.compile(r"footage fetch|rushes download|clip download|link download|stream (window|sound|download)|reverse download|"
                     r"Video Reaper channel fetch|preview sections|Head Cast reference", re.I)
_WANT = {".fetch.lock", ".download.lock", "job.json", "progress.json"}


class TrackPaused(RuntimeError):
    """the tracker may not read YouTube now (clips are being sourced / a video downloads / its proxy lane is busy) - plain words"""


def _jl(p):
    """the file's JSON, or None (missing / broken / unreadable) - Windows: a read that meets a rewrite is read again (studio.jsonio)"""
    return JIO.read_json(p, None)


def _alive(pid):
    try:
        from studio.joblock import _alive as a
        return bool(pid) and a(int(pid))
    except Exception:
        return False


def _mt(p):
    try:
        return os.path.getmtime(p)
    except OSError:
        return None


def _pidfile(p):
    try:
        with open(p, encoding="utf-8") as f:
            return int(f.read().strip() or 0)
    except Exception:
        return 0


def _hm(t):
    return time.strftime("%H:%M", time.localtime(t)) if t else "?"


# ------------------------------------------------------------------ is YouTube footage being downloaded on this PC right now?
_SC = {"t": 0.0, "v": []}
_SL = threading.Lock()


def _project_files(root):
    """(slug, {name: mtime}) for every project with one of the files sourcing() reads - ONE directory listing a project (os.scandir:
    the mtimes come with the listing, a missing file is never opened or stat'ed)"""
    try:
        it = os.scandir(root)
    except OSError:
        return
    with it:
        for e in it:
            try:
                if not e.is_dir():
                    continue
                got = {}
                with os.scandir(e.path) as it2:
                    for f in it2:
                        if f.name in _WANT:
                            try:
                                got[f.name] = f.stat().st_mtime
                            except OSError:
                                pass
            except OSError:
                continue
            if got:
                yield e.name, got


def sourcing(fresh=False, max_age=5):
    """what downloads YouTube footage on this PC right now: [{"what": plain words (present), "done": the same as a noun (for "... just
    finished"), "since", "kind"}] - files only, reused for max_age s (fresh: never)"""
    now = time.time()
    with _SL:
        if not fresh and now - _SC["t"] < max_age:
            return list(_SC["v"])
    out, seen = [], set()

    def add(key, what, since, kind, done):
        if key not in seen:
            seen.add(key)
            out.append({"what": what, "since": since, "kind": kind, "done": done})
    for s, fs in sorted(_project_files(AP.PROJ)):
        d = os.path.join(AP.PROJ, s)
        if ".fetch.lock" in fs:                         # studio.fetch / studio.rushes download (joblock.hold)
            fl = _jl(os.path.join(d, ".fetch.lock"))
            if isinstance(fl, dict) and _alive(fl.get("pid")) and now - (fl.get("started") or 0) < 6 * 3600:
                add(s, f'clips are being downloaded for "{s}"', fl.get("started"), "fetch", f'the clip download for "{s}"')
        if ".download.lock" in fs and _alive(_pidfile(os.path.join(d, ".download.lock"))):     # a podcast / stream link (app/podcast.py)
            add(s, f'a video is downloading for "{s}"', fs[".download.lock"], "download", f'the video download for "{s}"')
        mt = fs.get("job.json")
        if mt and now - mt < FRESH_JOB:
            j = _jl(os.path.join(d, "job.json")) or {}
            stg, stat = j.get("stage"), j.get("status")
            run = next((k for k, v in (j.get("stages") or {}).items() if k in FOOT and isinstance(v, dict) and v.get("status") == "running"), None)
            name = j.get("title") or s
            if stat == "downloading":
                add(s, f'"{name}" is downloading its video', mt, "download", f'the video download for "{name}"')
            elif stat == "running" and (stg in FOOT or run):
                add(s, f'"{name}" is {FOOT.get(stg) or FOOT[run]}', mt, "job", f'the footage step of "{name}"')
            elif stat in ("running", "review") and stg == "review" and "replacing" in str(((j.get("stages") or {}).get("review") or {}).get("detail") or "").lower():
                add(s, f'"{name}" is replacing clips', mt, "job", f'the clip replacement in "{name}"')
        mt = fs.get("progress.json")                    # console work with no job.json (studio.shorts source, studio.fetch by hand)
        if mt and now - mt < FRESH_JOB:
            p = _jl(os.path.join(d, "progress.json")) or {}
            if p.get("current") == "footage" and (((p.get("steps") or {}).get("footage") or {}).get("pct", 100)) < 85:
                add(s, f'clips are being downloaded for "{s}"', mt, "progress", f'the clip download for "{s}"')
    try:
        from studio import user_styles as U
        sd = U.DIR
        sids = sorted(os.listdir(sd))
    except Exception:
        sd, sids = "", []
    for sid in sids:
        dl = os.path.join(sd, sid, ".download.lock")    # a Video Reaper reference download (page link)
        if _alive(_pidfile(dl)):
            add("us:" + sid, f'a reference video is downloading (Video Reaper "{sid}")', _mt(dl), "download",
                f'the reference download (Video Reaper "{sid}")')
        fl = _jl(os.path.join(sd, sid, ".fetch.lock"))  # studio.reapchannel pick / fetch / all (analyze reads no YouTube)
        if isinstance(fl, dict) and _alive(fl.get("pid")) and "analyze" not in str(fl.get("what") or ""):
            add("us:" + sid, f'Video Reaper is downloading a channel\'s videos ("{sid}")', fl.get("started"), "fetch",
                f'the Video Reaper channel download ("{sid}")')
    try:
        from studio import netproxy as NP
        for ln in NP.lanes(every=True):                 # a proxy lane held by a download (lookups like "Script Reaper sources" are fine)
            if not ln.get("locked"):
                continue
            h = NP.holder(ln["id"]) or {}
            if DL_WHAT.search(str(h.get("what") or "")):
                n = ln.get("n") or "?"
                add("lane:" + ln["id"], f"{h['what']} is downloading on proxy lane {n}", h.get("since"), "lane", f"{h['what']} on proxy lane {n}")
    except Exception:
        pass
    try:
        from studio import ytlock
        for m in ytlock.downloads():                    # a download job's own mark: its whole run (also between its items / without a lock)
            add(f"dl:{m.get('pid')}:{m.get('what')}", f"{m.get('what') or 'a YouTube download'} is running", m.get("since"), "download",
                m.get("what") or "a YouTube download")
        info = _jl(ytlock.LOCK + ".json") or {}         # who holds the YouTube lock, and for what (studio.ytlock)
        held = open(ytlock.LOCK, encoding="utf-8").read().strip() if os.path.exists(ytlock.LOCK) else ""
        if info.get("pid") and str(info["pid"]) == held and _alive(info["pid"]) and ytlock.is_download(info.get("what"), info.get("argv") or ""):
            lab = info.get("what") or f"a YouTube download ({str(info.get('argv') or '')[:60]})"
            add("yt", f"{lab} is running", info.get("since"), "yt", lab)
    except Exception:
        pass
    with _SL:
        _SC.update(t=time.time(), v=list(out))
    return out


def _pp():
    return os.path.join(AP.D, PAUSE_J)


def pause_info():
    return _jl(_pp()) or {}


def _wpause(p):
    try:
        AP._w(_pp(), p)
    except Exception:
        pass


def _last_dl():
    """{what, at} of the last YouTube download a downloader reported as ended (studio.ytlock: downloading() / YtLock(what))"""
    try:
        from studio import ytlock
        return ytlock.last_download()
    except Exception:
        return {}


def gate(record=True, fresh=False, max_age=5):
    """[] = the tracker may read YouTube now; else the reasons [{what, done, since, kind}] - something is being sourced, or the last
    download ended less than COOLDOWN ago (kind "cooldown", with "until"). record=True (the loop / a read) remembers the pause
    (track_pause.json) so the tip can say since when / until when, and the resume window starts when it ends; the page and the bell
    only look (record=False)."""
    now = time.time()
    src = sourcing(fresh, max_age)
    p = pause_info()
    if src:
        if record:
            if not p.get("active"):
                p.update(active=True, since=now)
            p.update(last_seen=now, what=[x["what"] for x in src][:4], done=[x["done"] for x in src][:4])
            _wpause(p)
        return src
    last, done = p.get("last_seen") or 0, ((p.get("done") or ["the download"])[0])
    ld = _last_dl()
    if (ld.get("at") or 0) > last:                      # a download the loop never saw (shorter than a step): its own "ended" mark
        last, done = ld["at"], ld.get("what") or "a YouTube download"
    if last and now - last < COOLDOWN:
        if record and not p.get("active"):
            p.update(active=True, since=last)
            _wpause(p)
        return [{"what": f"{done} just finished", "done": done, "since": p.get("since") or last, "kind": "cooldown", "until": last + COOLDOWN}]
    if p.get("active") and record:
        p.update(active=False, ended=now)
        _wpause(p)
    return []


def paused_words(g):
    """the plain-words reason for a pause (the orange tip, the "Check views now" answer)"""
    if not g:
        return ""
    x = g[0]
    more = f" (+{len(g) - 1} more)" if len(g) > 1 else ""
    if x.get("kind") == "cooldown":
        return (f"Paused until about {_hm(x.get('until'))}: {x.get('done') or 'a download'} just finished, and the tracker waits "
                f"{COOLDOWN // 60} min after every download so YouTube sees one thing at a time from this PC. Then it resumes by itself.")
    return (f"Paused while {x['what']}{more}. Reading YouTube at the same time could get this PC blocked. It resumes by itself about "
            f"{COOLDOWN // 60} min after that ends.")


def wait_words(g, doing):
    """a refusal in plain words for an action that reads YouTube once ("adding a channel", ...) while the tracker is paused"""
    x = g[0]
    if x.get("kind") == "cooldown":
        return (f"Try again after about {_hm(x.get('until'))}: {x.get('done') or 'a download'} just finished, and {doing} reads YouTube "
                "once - never right after a download on this PC.")
    return f"Try again when it is done: {x['what']} right now, and {doing} reads YouTube once - never during a download on this PC."


def check(fresh=False):
    """raise TrackPaused when the tracker must not read YouTube now (track() calls it at the start, and fresh=True under the YouTube
    lock right before each of its reads)"""
    g = gate(fresh=fresh)
    if g:
        raise TrackPaused(paused_words(g))


def resuming():
    p = pause_info()
    return bool(p.get("ended") and time.time() - p["ended"] < RESUME_S)


def mark_read():
    """a channel was just read (the spacing between two channel reads)"""
    p = pause_info()
    p["last_read"] = time.time()
    _wpause(p)


def mark_try():
    """a channel read is about to go out (it may fail): the next channel still waits SPACING (a failed read on an IP counts too)"""
    p = pause_info()
    p["last_try"] = time.time()
    _wpause(p)


class Budget:
    """the YouTube reads one loop step may make: none while clips are sourced (or just after - also when a download starts during the
    step), ONE in all for RESUME_S after a pause (no catch-up burst), else as before (each activity keeps its own pace). take()
    reserves one; give() hands it back when the activity read nothing (it was not due)."""

    def __init__(self):
        self.paused = bool(gate())
        self.resuming = not self.paused and resuming()
        self.left = 1

    def take(self):
        if self.paused or gate():
            self.paused = True
            return False
        if not self.resuming:
            return True
        if self.left <= 0:
            return False
        self.left -= 1
        return True

    def give(self):
        if self.resuming:
            self.left = min(1, self.left + 1)


# ------------------------------------------------------------------ lanes: a 2nd channel is read on a proxy, never the home internet
def _saved_proxies():
    """the download lanes that are real proxies the member saved (never the "direct" home lane), working or not"""
    try:
        from studio import netproxy as NP
        return [l for l in NP.lanes() if l.get("proxy") and l.get("id") != "direct"]
    except Exception:
        return []


def proxy_pool():
    """the saved download proxies that work (one this studio found down in the last 10 min is left out: netproxy._down)"""
    try:
        from studio import netproxy as NP
        return [l for l in _saved_proxies() if not NP._down(l["proxy"])]
    except Exception:
        return []


def proxy_trouble():
    """'' = no proxy saved, or one works; else why the saved proxies don't work right now (netproxy's plain words)"""
    saved = _saved_proxies()
    if not saved or proxy_pool():
        return ""
    try:
        from studio import netproxy as NP
        why = next((NP._STATE[l["proxy"]][0] for l in saved if (NP._STATE.get(l["proxy"]) or ("",))[0]), "")
    except Exception:
        why = ""
    return str(why or "it does not answer")[:160]


def lane_for(c):
    """the proxy lane a 2nd channel is read on: lane 2 when there are two proxies ("another proxy line"), else the one proxy -
    unless that lane rests after a YouTube bot check (the Niche Finder's blocked.json "lanes", GitHub issue #14): the next lane
    that does not, for this read (none: its own lane - the read then says why it waits)"""
    px = proxy_pool()
    if not px:
        return None
    i = (c.get("lane") or 1) % len(px)
    try:
        from studio import nichefinder as NF
        return next((l for l in px[i:] + px[:i] if NF.lane_free(l)), px[i])
    except Exception:                                  # noqa: BLE001
        return px[i]


def _no_lane_words():
    why = proxy_trouble()
    return PROXY_DOWN_2ND.format(why=why) if why else NEED_PROXY_2ND.replace("A 2nd channel needs", "This 2nd channel needs")


def _is_on(c, i, raw):
    return (raw.get("tracking", True) is not False) if i == 0 else c.get("tracking", True) is not False


def any_tracking(st=None):
    raw = AP._raw_state() if st is None or AP._ctx_rec() else st
    return any(_is_on(c, i, raw) for i, c in enumerate(AP.channels(raw)))


def share_factor():
    """2 when two tracked channels share ONE proxy (each read half as often: the proxy is never read more than with one channel)"""
    raw = AP._raw_state()
    on = [c for i, c in enumerate(AP.channels(raw)) if _is_on(c, i, raw)]
    return 2 if len(on) >= 2 and len(proxy_pool()) == 1 else 1


class _OnLane:
    """with _OnLane(lane, what): this thread's YouTube reads go through that lane (its lock taken; busy = TrackPaused, no waiting)"""

    def __init__(self, ln, what, busy=None):
        self.ln, self.what, self.busy = ln, what, busy

    def __enter__(self):
        from studio import netproxy as NP
        if not NP._take(self.ln, self.what):
            h = NP.holder(self.ln["id"]) or {}
            n, who = self.ln.get("n") or "?", h.get("what") or "another job"
            raise TrackPaused(self.busy.format(n=n, who=who) if self.busy else
                              f"Paused: proxy lane {n} is busy ({who}) - the views check waits for it and tries again by itself.")
        self.cm = NP.using(self.ln, what=self.what)
        self.cm.__enter__()
        return self.ln

    def __exit__(self, *a):
        from studio import netproxy as NP
        try:
            self.cm.__exit__(*a)
        finally:
            NP.release(self.ln)


def _read_2nd(c, fn, busy=None):
    """run fn (a channel read) on the 2nd channel's proxy lane under the PC-wide YouTube lock -> fn()'s result"""
    ln = lane_for(c)
    if not ln:
        raise TrackPaused(_no_lane_words())
    from studio import nichefinder as NF
    with NF._lock():
        with _OnLane(ln, f"Autopilot tracker ({c.get('name') or c['cid']})", busy):
            return fn()


# ------------------------------------------------------------------ the loop's views check (one channel a step)
def _tr(c):
    return _jl(os.path.join(AP._dir_of(c), "track.json")) or {}


def _last_read(c, i, raw, tr=None):
    tr = _tr(c) if tr is None else tr
    return max(tr.get("last_track") or 0, (raw.get("last_track") or 0) if i == 0 else 0)


def _last_try(c, i, raw, tr=None):
    """the last read OR failed read: a failed read waits one normal gap before the next try (never a retry every loop step)"""
    tr = _tr(c) if tr is None else tr
    return max(_last_read(c, i, raw, tr), tr.get("err_at") or 0)


def _note(c, **kw):
    """this channel's problem / block in its own track.json (the dot reads it; a good read clears both). The channel's history is
    read strictly under its lock (2026-11-17): a read that stays refused raises - a note never replaces every snapshot"""
    with AP.on_channel(c["cid"]):
        p = AP._cf("track.json")
        with JIO.locked(p):
            tr = AP._j(p, None, strict=True) or {"videos": {}, "fetched": 0}
            for k, v in kw.items():
                if v is None:
                    tr.pop(k, None)
                else:
                    tr[k] = v
            AP._w(p, tr)


def track_step(yt=None):
    """the loop's tracker part: at most ONE channel read a step (the most overdue one), >= SPACING after the last channel read or try,
    never while clips are sourced, never before a block's end -> a plain line for the step message (None = nothing to say)"""
    raw = AP.state()
    chans = [(i, c) for i, c in enumerate(AP.channels(raw)) if _is_on(c, i, raw)]
    if not chans:
        return None
    yt = yt or Budget()
    if yt.paused:
        w = paused_words(gate(record=False))
        return "views check " + (w[:1].lower() + w[1:] if w else "paused")
    now = time.time()
    every = AP.track_every()
    due = []
    for i, c in chans:
        if i and not lane_for(c):
            continue                                   # a 2nd channel without a working proxy is never read (grey / red on its dot)
        tr = _tr(c)
        if ((tr.get("block") or {}).get("until") or 0) > now:
            continue                                   # YouTube blocked its last read: nothing before the block's end (the tip says when)
        last = _last_try(c, i, raw, tr)
        if now - last >= every:
            due.append(((now - last) / every, i, c))
    if not due:
        return None
    p = pause_info()
    if len(chans) > 1 and now - max(p.get("last_read") or 0, p.get("last_try") or 0) < SPACING:
        return None                                    # two channels never read back to back (a failed read counts too)
    _, i, c = max(due, key=lambda x: x[0])
    if not yt.take():
        return None
    name = c.get("name") or c.get("handle") or c["cid"]
    tag = "tracker" if len(chans) == 1 else f"tracker ({name})"
    try:
        _read(i, c, False)
        return None
    except TrackPaused as e:
        return f"views check: {str(e)[:200]}"
    except BaseException as e:                         # a block / a failed read never stops the videos being made
        if isinstance(e, KeyboardInterrupt):
            raise
        return f"{tag}: {str(e)[:160]}"


def _read(i, c, force):
    """one read of channel c (i = its place: 0 = the Autopilot channel, on the route it always had; 1 = on its proxy lane), its
    problem / block written where the dot reads it; the 2nd channel learns right after (the Autopilot channel learns every step)"""
    from studio import nichefinder as NF
    now = time.time()
    mark_try()
    try:
        if i == 0:
            AP.track(force=force, cb=lambda m: None)
        else:
            with AP.on_channel(c["cid"]):
                _read_2nd(c, lambda: AP.track(force=force, cb=lambda m: None))
                AP.learn()
    except TrackPaused:
        raise
    except NF.YtBlocked as e:
        b = _jl(NF.BLOCK_FILE) or {}
        pc = (b.get("at") or 0) + NF.BLOCK_WAIT > now   # this PC's block (blocked.json) - else a consent page: no PC-wide file
        old = _tr(c).get("block") or {}
        live = (old.get("until") or 0) > now
        own = getattr(e, "until", None)                 # only the proxy lane it read through rests (GitHub issue #14): its end
        until = max(b["at"] + NF.BLOCK_WAIT if pc else own or now + NF.BLOCK_WAIT, old.get("until") or 0 if live else 0)
        _note(c, block={"at": old.get("at") if live and old.get("at") else (b.get("at") if pc else now), "until": until,
                        "why": str(e)[:300]})
        _ap_error(i, e)
        raise
    except BaseException as e:
        if not isinstance(e, KeyboardInterrupt):
            _note(c, err=str(e)[:300], err_at=now)
            _ap_error(i, e)
        raise


def track_now(cid=None):
    """"Check views now" (the page / the console) for one channel: a forced read - the pause while clips are sourced still applies
    (TrackPaused), a block / a failed read is recorded for its dot and raised"""
    lst = AP.channels(_raw())
    i, c = next(((i, c) for i, c in enumerate(lst) if c["cid"] == (cid or (lst[0]["cid"] if lst else None))), (None, None))
    if c is None:
        raise SystemExit("set up Autopilot first" if not lst else "That channel is not tracked here.")
    check()
    _read(i, c, True)
    if i == 0:
        AP.learn()


def why_not_now(cid=None):
    """'' = "Check views now" may read that channel right now; else the plain-words reason it can't (files only, no YouTube call)"""
    from studio import nichefinder as NF
    g = gate()
    if g:
        return paused_words(g)
    try:
        NF._check_block()
    except NF.YtBlocked as e:
        return str(e)
    lst = AP.channels(_raw())
    i, c = next(((i, c) for i, c in enumerate(lst) if c["cid"] == (cid or (lst[0]["cid"] if lst else None))), (None, None))
    if c is None:
        return "Set up Autopilot first." if not lst else "That channel is not tracked here."
    if i:
        ln = lane_for(c)
        if not ln:
            return _no_lane_words()
        try:
            from studio import netproxy as NP
            h = NP.holder(ln["id"]) if ln.get("locked") else None
        except Exception:
            h = None
        if h:
            return (f"Proxy lane {ln.get('n') or '?'} is busy right now ({h.get('what') or 'another job'}) - try again in a few minutes "
                    "(the tracker also checks this channel by itself).")
    return ""


def _ap_error(i, e):
    if i == 0:                                         # the Autopilot channel's warning on the page, exactly as before
        with AP._state_edit() as st:                   # (2026-11-17: locked, read strictly - never {} + the error over the setup)
            st["track_error"] = str(e)[:300]


# ------------------------------------------------------------------ the dots (no YouTube call)
WORDS = {"ok": "Tracking", "paused": "Paused", "blocked": "Blocked", "error": "Problem", "proxy_down": "Problem", "off": "Off",
         "never": "Not read yet", "needs_proxy": "Needs proxy"}
COLOR = {"ok": "green", "paused": "orange", "blocked": "red", "error": "red", "proxy_down": "red", "off": "grey", "never": "grey",
         "needs_proxy": "grey"}
GLYPH = {"ok": "●", "paused": "❚❚", "blocked": "✕", "error": "!", "proxy_down": "!", "off": "○", "never": "○", "needs_proxy": "○"}
HEAD = {"ok": "Tracker on", "paused": "Tracker paused", "blocked": "Tracker blocked", "error": "Tracker problem", "proxy_down": "Tracker problem",
        "off": "Tracker off", "never": "Tracker starting", "needs_proxy": "Tracker: needs proxy"}       # the header's word (next to the bell)
RANK = {"red": 3, "orange": 2, "green": 1, "grey": 0}


def _ago(t, now):
    m = max(0, (now - t) / 60)
    return f"{int(m)} min ago" if m < 90 else f"{m / 60:.0f} h ago" if m < 48 * 60 else f"{m / 1440:.0f} days ago"


def _in(t, now):
    m = (t - now) / 60
    return "now" if m < 1 else f"in about {int(round(m))} min" if m < 90 else f"in about {m / 60:.0f} h"


def _lane_hint(ln, why):
    """the 2nd channel's read on proxy lane ln was refused (a bot check, too many requests, 403) and that lane's YouTube login is the
    same spare Google account as another lane's (allowed): netproxy's one plain hint - '' otherwise (another failure, its own
    account, no login)"""
    try:
        from studio import netproxy as NP
        return NP.shared_hint(ln["n"]) if NP.is_block(why) else ""
    except Exception:
        return ""


def _block_kind(why):
    """YouTube's answer in plain words (the raw yt-dlp line stays in track.json / the log, never in the tip)"""
    w = str(why or "").lower()
    if "consent" in w:
        return "consent"
    if re.search(r"not a bot|not a robot|sign in to confirm", w):
        return "a bot check"
    if re.search(r"429|too many requests|unusual traffic|sorry", w):
        return "too many requests"
    return "a block"


def status(max_age=UI_AGE):
    """{"now", "dot", "word", "head", "glyph", "show", "sourcing", "resume_after", "channels": [{cid, name, autopilot, state, color, word,
    glyph, tip, last_read, next_read, retry_at, every, route}]} - reads files only (state.json, each track.json, blocked.json, the
    sourcing signals, the lanes); never records anything"""
    from studio import nichefinder as NF
    now = time.time()
    raw = AP._raw_state()
    chans = AP.channels(raw)
    g = gate(record=False, max_age=max_age) if chans else []
    b = _jl(NF.BLOCK_FILE) or {}
    pc_until = (b.get("at") or 0) + NF.BLOCK_WAIT
    pc_block = pc_until > now
    px = proxy_pool()
    trouble = proxy_trouble() if not px else ""
    try:
        from studio import netproxy as NP
        first = NP.first()
        first_lab = next((l["label"] for l in NP.lanes(every=True) if l.get("proxy") and l["proxy"] == first), "") if first else ""
    except Exception:
        first, first_lab = "", ""
    every = AP.track_every() if chans else 0           # the same for both channels (proxies, work on the PC, two on one proxy)
    resume = max([x.get("until") or 0 for x in g if x.get("kind") == "cooldown"] or [0]) or None
    out = []
    for i, c in enumerate(chans):
        tr = _jl(os.path.join(AP._dir_of(c), "track.json")) or {}
        on = _is_on(c, i, raw)
        last = _last_read(c, i, raw, tr) or None
        tried = max(last or 0, tr.get("err_at") or 0)
        nxt = (tried + every) if tried else now
        blk = tr.get("block") if ((tr.get("block") or {}).get("until") or 0) > now else None
        ln = lane_for(c) if i else None
        route = (f"proxy lane {ln.get('n')} ({ln.get('label')})" if ln else "a download proxy (none working)") if i else \
            (f"your proxy ({first_lab})" if first else "your home internet")
        say = (f"proxy lane {ln.get('n')}" if ln else "a download proxy") if i else ("your proxy" if first else "your home internet")
        retry = None
        if not on:
            s, tip = "off", "Tracking is off for this channel - turn it on to read its views again. Its numbers are kept."
        elif i and not px and trouble:
            s, tip = "proxy_down", PROXY_DOWN_2ND.format(why=trouble)
        elif i and not px:
            s, tip = "needs_proxy", NEED_PROXY_2ND.replace("A 2nd channel needs", "This 2nd channel needs")
        elif blk or pc_block:
            retry = max((blk or {}).get("until") or 0, pc_until if pc_block else 0)
            at = (blk or {}).get("at") or b.get("at")
            kind = _block_kind((blk or {}).get("why") if blk else b.get("why"))
            if kind == "consent":
                s, tip = "blocked", (f"YouTube showed its cookie-consent page instead of the channel at {_hm(at)} - a fresh cookies.txt "
                                     "fixes it (export it again from Chrome, logged in to YouTube). The tracker stopped at once and tries "
                                     f"again at {_hm(retry)} by itself. Your numbers are kept.")
            else:
                s, tip = "blocked", (f"YouTube asked this PC to slow down at {_hm(at)} ({kind}). The tracker stopped at once and tries "
                                     f"again at {_hm(retry)} by itself. Your numbers are kept.")
        elif g:
            s, tip = "paused", paused_words(g)
        elif tr.get("err"):
            retry = nxt
            err = re.sub(r"\s*-\s*it tries again by itself after the usual gap\.?\s*$", "", str(tr["err"]))[:140]
            s, tip = "error", (f"The last views check failed: {err}. It tries again {_in(nxt, now)} by itself"
                               + (f" (last good read {_ago(last, now)})." if last else "."))
        elif not last:
            s, tip = "never", f"Not read yet - the first views check runs {_in(nxt, now)}, through {say}."
        else:
            s, tip = "ok", f"Last read {_ago(last, now)}, next {_in(nxt, now)}, through {say}. Nothing blocks it."
        if i and ln and (s == "blocked" and blk or s == "error"):   # its own read on that proxy was refused: when the lane's login
            h = _lane_hint(ln, (blk or {}).get("why") if s == "blocked" else tr.get("err"))   # is another lane's account too,
            if h:                                                      # netproxy's one hint goes in the tip
                tip += " " + h
        out.append({"cid": c["cid"], "name": c.get("name") or c.get("handle") or c["cid"], "handle": c.get("handle"),
                    "autopilot": i == 0, "tracking": on, "state": s, "color": COLOR[s], "word": WORDS[s], "glyph": GLYPH[s], "tip": tip,
                    "last_read": last, "next_read": nxt if on else None, "retry_at": retry, "every": every, "route": route,
                    "kind": c.get("kind")})
    live = [x for x in out if x["tracking"]]
    worst = max(live, key=lambda x: (RANK[x["color"]], x["state"] == "blocked")) if live else None
    return {"now": now, "show": bool(live), "dot": worst["color"] if worst else "grey", "word": worst["word"] if worst else "Off",
            "head": HEAD[worst["state"]] if worst else HEAD["off"], "glyph": worst["glyph"] if worst else GLYPH["off"],
            "sourcing": [{"what": x["what"], "since": x.get("since"), "kind": x.get("kind")} for x in g], "resume_after": resume,
            "channels": out}


def page_info(selected=None):
    """what the Autopilot page needs to draw the channel chips (added to every /api/autopilot answer)"""
    raw = AP._raw_state()
    chans = AP.channels(raw)
    stt = status()
    ap = chans[0]["cid"] if chans else None
    sel = selected if selected and any(c["cid"] == selected for c in chans) else ap
    return {"channels": stt["channels"], "tracker": {k: stt[k] for k in ("dot", "word", "head", "show", "sourcing", "resume_after")},
            "selected": sel, "autopilot_cid": ap, "ap_mode": AP.mode(raw) if chans else None, "proxy_count": len(proxy_pool()),
            "proxy_saved": len(_saved_proxies()), "proxy_problem": proxy_trouble(),
            "can_add": bool(chans) and len(chans) < AP.MAX_CHANNELS, "need_proxy_2nd": NEED_PROXY_2ND,
            "archived": [{"cid": c.get("cid"), "name": c.get("name"), "removed": c.get("removed")} for c in raw.get("archived") or []
                         if isinstance(c, dict)][-5:]}


# ------------------------------------------------------------------ channel operations
_OPS = threading.Lock()


def _find(ref, lst):
    ref = (ref or "").strip()
    low = ref.lower().rstrip("/")
    for c in lst:
        if ref and (ref == c.get("cid") or low == (c.get("handle") or "").lower() or low == (c.get("link") or "").lower().rstrip("/")
                    or low == (c.get("name") or "").lower() or (c.get("handle") and low.endswith("/" + c["handle"].lower()))):
            return c
    return None


def _raw(strict=False):
    """state.json itself (never a 2nd channel's view), a fresh copy to change. strict (a read-modify-write, under AP._state_lock):
    a read that stays refused raises"""
    with AP.on_channel(None):
        return AP.state(strict=strict)


def _keep_dir(old, cid):
    """the folder of a channel coming back (archived / switched): its own one, "" (library/autopilot itself) included"""
    return old["dir"] if old and "dir" in old and old["dir"] is not None else f"{AP.CH_DIR}/{cid}"


def add_channel(link, cb=None):
    """track a 2nd channel of the member's own: only with a working download proxy (read on a proxy lane, never the home internet)
    -> its record. Refused in plain words: no proxy / a proxy that does not work, two channels already, the same channel, clips being
    sourced right now, the proxy lane busy."""
    from studio import nichefinder as NF
    raw = _raw()
    if not raw.get("channel"):
        raise SystemExit("Set up your first channel first (Track my channel only, or Full Autopilot).")
    link = AP._channel_link(link)
    if not proxy_pool():
        why = proxy_trouble()
        raise SystemExit(f"Your download proxy is not working right now ({why}) - fix it under Download proxies on the studio page "
                         "(at the top of HOME), then add the channel again (a 2nd channel is never read on your home internet)." if why
                         else NEED_PROXY_2ND)
    lst = AP.channels(raw)
    if len(lst) >= AP.MAX_CHANNELS:
        raise SystemExit(f"Two channels are tracked already ({', '.join(c.get('name') or c['cid'] for c in lst)}). Stop tracking the 2nd one first.")
    known = _find(link, lst)
    if known:
        raise SystemExit(f"{known.get('name') or 'That channel'} is tracked already.")
    g = gate()
    if g:
        raise SystemExit(wait_words(g, "adding a channel"))
    try:
        NF._check_block()
    except NF.YtBlocked as e:
        raise SystemExit(str(e))
    tmp = {"cid": "UC" + "x" * 22, "lane": 1, "name": "new channel"}
    try:
        c, cid = _read_2nd(tmp, lambda: AP._read_channel(link, cb),
                           busy="Proxy lane {n} is busy right now ({who}) - try adding the channel again in a few minutes.")
    except TrackPaused as e:
        raise SystemExit(str(e))
    with _OPS, AP._state_lock():                       # (2026-11-17: read strictly under the state's lock - never over a state it
        raw = _raw(strict=True)                        # could not read)
        raw = dict(raw)
        lst = AP.channels(raw)
        if any(x["cid"] == cid for x in lst):
            raise SystemExit(f"{c.get('name') or 'That channel'} is tracked already.")
        if len(lst) >= AP.MAX_CHANNELS:
            raise SystemExit("Two channels are tracked already. Stop tracking the 2nd one first.")
        arch = [x for x in raw.get("archived") or [] if isinstance(x, dict)]
        old = next((x for x in arch if x.get("cid") == cid), None)
        kind = "shorts" if len(c.get("shorts") or []) > len(c.get("videos") or []) else "long"   # what it posts (read just now)
        rec = dict(old or {}, cid=cid, link=link, name=c.get("name"), subs=c.get("subs"), handle=c.get("handle"), tracking=True, lane=1,
                   added=(old or {}).get("added") or time.time(), dir=_keep_dir(old, cid), kind=kind)
        rec.pop("removed", None)
        raw["archived"] = [x for x in arch if x.get("cid") != cid]
        raw["channels"] = lst + [rec]
        with AP.on_channel(None):
            AP._save_state(raw)
    with AP.on_channel(cid):
        AP._seed_track(c)                              # the read above = its first snapshot (0 extra calls); a restored channel keeps its history
        p = AP._cf("track.json")
        with JIO.locked(p):                            # (its history read strictly under its lock: never written back empty)
            tr = AP._j(p, None, strict=True) or {"videos": {}, "fetched": 0}
            tr["last_track"] = time.time()             # read just now: "Tracking", the next read after its normal gap
            for k in ("err", "err_at", "block"):
                tr.pop(k, None)
            AP._w(p, tr)
        try:
            AP.learn()
        except Exception:
            pass
    mark_read()
    return rec


def remove_channel(ref):
    """stop tracking the 2nd channel: archived (its files stay - adding it again restores its history). The Autopilot channel can't
    be removed here: switch Autopilot to the other channel first, or change it in Change settings."""
    with _OPS, AP._state_lock():                       # (2026-11-17: read strictly under the state's lock)
        raw = _raw(strict=True)
        raw = dict(raw)
        lst = AP.channels(raw)
        c = _find(ref, lst)
        if not c:
            raise SystemExit("That channel is not tracked here.")
        if c["cid"] == lst[0]["cid"]:
            raise SystemExit("That's the channel Autopilot works for. To stop it, turn tracking off - or make the other channel the "
                             "Autopilot channel first, then remove this one.")
        rec = dict(c, tracking=False, removed=time.time())
        raw["archived"] = [x for x in raw.get("archived") or [] if isinstance(x, dict) and x.get("cid") != c["cid"]][-9:] + [rec]
        raw["channels"] = [x for x in lst if x["cid"] != c["cid"]]
        with AP.on_channel(None):
            AP._save_state(raw)
    return rec


def _stash_out(st, out):
    out["stash"] = {k: st.pop(k) for k in AP.STASH_KEYS if k in st}
    out.setdefault("kind", st.get("kind") or "long")   # what the channel posts (never overwritten by the Autopilot setting)
    st.pop("last_track", None)
    st.pop("track_error", None)


def _bring_in(st, inc):
    for k, v in (inc.pop("stash", None) or {}).items():
        st[k] = v
    tr = _jl(os.path.join(AP._dir_of(inc), "track.json")) or {}
    if tr.get("last_track"):
        st["last_track"] = tr["last_track"]
    if tr.get("err"):
        st["track_error"] = tr["err"]
    inc["lane"] = 0


def switch_in(old, cid):
    """setup() / setup_tracker() with another channel than the Autopilot one (old = state.json, changed in place, saved by the setup):
    the 2nd tracked channel -> it becomes the Autopilot channel, the other one becomes the 2nd (both keep everything); a new channel ->
    its own folder channels/<cid>/ (or its archived one - "" = library/autopilot itself), the old Autopilot channel is archived with
    its files. Post on YouTube's saved sign-in never moves with it (2026-11-22): it stays with the channel it was said for
    (studio/videopost.py keep_for_switch - an older answers file is pinned to the old channel here, in the same save) until the
    member says where the new one is signed in - the switch's note says so (post_note)"""
    lst = AP.channels(old)
    if not lst:                                         # the first channel ever: its files in D itself
        return
    inc = next((c for c in lst[1:] if c["cid"] == cid), None)
    out = lst[0]
    if inc and AP.active_run():                         # its queue / format would be mixed up with the video in the making
        raise SystemExit("A video is being made for your current channel - wait until it is ready (or remove it in In the making), "
                         "then switch the channel.")
    from studio import videopost as VP
    VP.keep_for_switch(old, out["cid"])                 # (the sign-in stays with the channel it belongs to - never the new one's)
    _stash_out(old, out)
    if inc:
        out["tracking"] = old.get("tracking", True) is not False
        out["lane"] = 1
        inc_tracking = inc.get("tracking", True) is not False
        _bring_in(old, inc)
        old["tracking"] = inc_tracking
        old["channels"] = [inc, out]
        return
    arch = [x for x in old.get("archived") or [] if isinstance(x, dict)]
    prev = next((dict(x) for x in arch if x.get("cid") == cid), None)
    out.update(tracking=False, removed=time.time())
    inc = dict(prev or {}, cid=cid, dir=_keep_dir(prev, cid))
    inc.pop("removed", None)
    inc.pop("archived", None)
    _bring_in(old, inc)
    old["archived"] = [x for x in arch if x.get("cid") not in (cid, out["cid"])][-9:] + [out]
    old["channels"] = [inc] + lst[1:]


def post_note(cid):
    """a switch's note about posting (the console's words = the page's post.ch.stays): Post on YouTube stays with the channel its
    saved sign-in belongs to until the member tells Claude where cid is signed in - "" when there is nothing to say"""
    try:
        from studio import videopost as VP
        w = VP.switch_words(cid)
        return VP._en("post.ch.stays", **w) if w else ""
    except Exception:                                   # noqa: BLE001 - the switch itself is done: only its note is left out
        return ""


def use_channel(ref):
    """Full Autopilot makes the videos for that tracked channel instead (never during a video in the making) -> the new state.
    Posting stays with the channel its sign-in belongs to (switch_in; the note: post_note)"""
    with _OPS, AP._state_lock():                       # (2026-11-17: read strictly under the state's lock)
        st = _raw(strict=True)
        st = dict(st)
        lst = AP.channels(st)
        c = _find(ref, lst)
        if not c:
            raise SystemExit("That channel is not tracked here - add it first.")
        if c["cid"] == lst[0]["cid"]:
            return st
        switch_in(st, c["cid"])
        st["channel"] = {k: c.get(k) for k in ("link", "cid", "name", "subs", "handle")}
        with AP.on_channel(None):
            AP._save_state(st)
    return st


# ------------------------------------------------------------------ console
def print_status():
    s = status(max_age=5)
    if not s["channels"]:
        return
    for c in s["channels"]:
        print(f"[{c['word'].upper()}] {c['name']}{' (Autopilot channel)' if c['autopilot'] else ''}: {c['tip']}")
    if s["sourcing"]:
        print("tracker paused while: " + "; ".join(x["what"] for x in s["sourcing"]))


def cli(a):
    """`channels` / `channel add|remove|use ...` (handled here -> None); `--channel <cid|@handle>` = the rest of the command works on
    that channel (removed from the arguments) -> the remaining arguments"""
    if a[0] == "channels":
        print_status() if AP.channels() else print("No channel yet: python -m studio.autopilot setup <your channel> --tracker-only")
        return None
    if a[0] == "channel":
        sub, arg = (a[1] if len(a) > 1 else ""), (a[2] if len(a) > 2 else "")
        try:
            if sub == "add" and arg:
                r = add_channel(arg)
                print(f"Now tracking {r.get('name')} too (read on a proxy lane, its own notes and why-lists). "
                      "Its views are checked by the studio's loop - `python -m studio.autopilot channels` shows the dots.")
            elif sub == "remove" and arg:
                r = remove_channel(arg)
                print(f"Stopped tracking {r.get('name')}. Its numbers stay on this PC - add it again to get them back.")
            elif sub == "use" and arg:
                st = use_channel(arg)
                print(f"Autopilot now makes the videos for {(st.get('channel') or {}).get('name')}; the other channel stays tracked. "
                      "Check the settings (Long-form / Shorts, style) in Change settings.")
                n = post_note((st.get("channel") or {}).get("cid"))
                if n:
                    print(n)
            else:
                print("python -m studio.autopilot channel add <link> | remove <cid|@handle> | use <cid|@handle>")
        except SystemExit as e:
            print(e)
        return None
    i = a.index("--channel")
    ref = a[i + 1] if i + 1 < len(a) else ""
    c = _find(ref, AP.channels())
    if not c:
        raise SystemExit(f"no tracked channel '{ref}' - `python -m studio.autopilot channels` lists them")
    rest = a[:i] + a[i + 2:]
    if rest and rest[0] == "thumbs" and c["cid"] != AP.channels()[0]["cid"]:
        raise SystemExit("Thumbnail checks run for the Autopilot channel only (for now).")
    if rest and rest[0] == "track":                     # the 2nd channel: on its proxy lane, the pause still applies
        try:
            track_now(c["cid"])
            print(f"{c.get('name')}: views read")
        except (TrackPaused, SystemExit) as e:
            print(e)
        return None
    AP._CTX.cid = c["cid"]                              # this console run works on that channel's files
    return rest
