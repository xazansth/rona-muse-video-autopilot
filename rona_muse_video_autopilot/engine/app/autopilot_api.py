# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Channel Autopilot (Ideation -> Autopilot, /autopilot): the member's channel + style + cloned voice + 1 or 2 videos a day, the live tracker,
the next ideas, the learned notes and the "ready to download" cards with their publish kit (studio/autopilot.py). The loop runs in this
server's background (a full step every 2 min while Autopilot is on, and a making step within seconds of a saved script / a finished
voice-over, render or sound pass); a console step shares its locks."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, threading

from flask import Blueprint, abort, jsonify, request, send_from_directory

from studio import autopilot as AP, aptrack as APT

bp = Blueprint("autopilot", __name__)


def _ch():
    """?ch=<cid> = the tracked channel the page shows (the Autopilot channel when missing / not tracked any more)"""
    cid = (request.args.get("ch") or "").strip()
    return cid if cid and any(c["cid"] == cid for c in AP.channels()) else None


def _view():
    """the page's view of the selected channel + the channel chips and their dots (studio/aptrack.py) + the posting switch's answers"""
    cid = _ch()
    with AP.on_channel(cid):
        v = AP.view()
    return v | APT.page_info(cid) | {"post": _post(), "link_on": _link_on()}


def _link_on():
    """Link your channel (BETA) released on this studio? (studio/flags.py link()) - until then a tracker-only dashboard shows the
    posting switch only while posting is on (so it can be turned off), never just because the member's picks can be made"""
    try:
        from studio.flags import link
        return bool(link())
    except Exception:                                  # noqa: BLE001 - the page treats it as off
        return False


def _post():
    """the dashboard's Post on YouTube switch (handoff 2026-11-20-autopilot-full-loop) = the member's own answers file
    (studio/videopost.py: kids / altered / paid / auto / browser / profile / cid) + the questions still unanswered + other = the words
    of post.ap.other_channel when posting is set up for another channel than the Autopilot one (2026-11-22: after "Make videos for this
    channel instead" the sign-in stays with its own channel); None = no posting here"""
    try:
        from studio import videopost as VP
        a = VP.answers()
        return a | {"missing": VP.missing_answers(a), "other": VP.switch_words(VP._ap_now(), a)}
    except Exception:                                  # noqa: BLE001 - the page works without it
        return None


def _stays(cid):
    """a setup / a channel switch: Post on YouTube stays with the channel its saved sign-in belongs to -> the words of the page's
    post.ch.stays, None = nothing to say (studio/videopost.py switch_words)"""
    try:
        from studio import videopost as VP
        return VP.switch_words(cid)
    except Exception:                                  # noqa: BLE001 - the note is left out, the switch is done
        return None
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_BG = {"t": None}
AP_STUDIO_MAX = 20 * 1024 * 1024                       # studio/studiocsv.py MAX_BYTES


@bp.record_once
def _boot(_state):
    """the loop starts with the studio (it does nothing while Autopilot is off or not set up)"""
    if not os.environ.get("RONA_NO_AUTOPILOT"):
        AP.start_loop()


@bp.get("/autopilot")
def page():
    return send_from_directory(STATIC, "autopilot.html")


@bp.get("/api/autopilot")
def view():
    return jsonify(_view())


def _bg(fn, *a):
    """one Autopilot action at a time from this page (a setup reads the channel: YouTube lock)"""
    t = _BG["t"]
    if t is not None and t.is_alive():
        AP.wake("page")                                # a step runs already: the loop takes another one right after it
        return False
    _BG["t"] = threading.Thread(target=lambda: AP._quiet(fn, *a), daemon=True, name="autopilot-page")
    _BG["t"].start()
    return True


def _step_now(in_server=True):
    """the page's "first step now" (setup, Turn on, Make this video, a voice-over upload): a full step; when the loop's own step holds
    the lock, the loop takes another one right after it (never 2 minutes later)"""
    if AP.tick(in_server) == AP.BUSY:
        AP.wake("page")


@bp.post("/api/autopilot/setup")
def setup():
    d = request.get_json(force=True) or {}
    try:
        if d.get("mode") == "tracker":                 # the tracker alone: the channel link only
            st, note = AP.setup_tracker(str(d.get("link") or ""))
        else:
            st, note = AP.setup(str(d.get("link") or ""), str(d.get("style") or ""), str(d.get("voice") or ""), str(d.get("per_day") or "1"),
                                str(d.get("render") or "page"), kind=str(d.get("kind") or "long"), short_format=str(d.get("short_format") or "auto"),
                                sfx=d.get("sfx", True))          # "Sound effects": with (default, an old page) / without
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    except Exception as e:
        from studio import netproxy
        return jsonify(error=f"Could not read your channel: {netproxy.explain(e, 200)}"), 400
    _bg(_step_now)                                 # the first step now, not in 2 minutes
    return jsonify(_view() | {"note": note, "post_stays": _stays((st.get("channel") or {}).get("cid"))})


@bp.post("/api/autopilot/on")
def on():
    d = request.get_json(force=True) or {}
    try:
        AP.set_on(bool(d.get("on")))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    if d.get("on"):
        _bg(_step_now)
    return jsonify(_view())


@bp.post("/api/autopilot/tracking")
def tracking():
    d = request.get_json(force=True) or {}
    try:
        with AP.on_channel(_ch()):
            AP.set_tracking(bool(d.get("on")))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    if d.get("on"):
        _bg(_step_now)
    return jsonify(_view())


@bp.post("/api/autopilot/track")
def track():
    """Check views now (the selected channel): never while clips are sourced / YouTube blocks this PC / a 2nd channel has no working
    proxy or its proxy lane is busy - the answer says why (nothing is started then)"""
    why = APT.why_not_now(_ch())
    if why:
        return jsonify(_view() | {"started": False, "why": why})
    ok = _bg(APT.track_now, _ch())
    return jsonify(_view() | {"started": ok})


@bp.get("/api/autopilot/status")
def track_status():
    """the status dots (Autopilot page + the header next to the bell): files only, no YouTube call"""
    return jsonify(APT.status())


@bp.post("/api/autopilot/channels")
def channel_add():
    """track a 2nd channel of the member's own (needs a download proxy: it is read on a proxy lane)"""
    d = request.get_json(force=True) or {}
    try:
        rec = APT.add_channel(str(d.get("link") or ""))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    except Exception as e:
        from studio import netproxy
        return jsonify(error=f"Could not read that channel: {netproxy.explain(e, 200)}"), 400
    with AP.on_channel(rec["cid"]):
        v = AP.view()
    return jsonify(v | APT.page_info(rec["cid"]) | {"note": f"Now tracking {rec.get('name') or 'it'} too. Add its competitors in My feeds "
                                                            "if it is in another niche."})


@bp.delete("/api/autopilot/channels/<cid>")
def channel_remove(cid):
    try:
        rec = APT.remove_channel(cid)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(_view() | {"note": f"Stopped tracking {rec.get('name') or 'it'} - its numbers stay on this PC."})


@bp.post("/api/autopilot/channels/<cid>/tracking")
def channel_tracking(cid):
    d = request.get_json(force=True) or {}
    if not any(c["cid"] == cid for c in AP.channels()):
        return jsonify(error="That channel is not tracked here."), 400
    try:
        with AP.on_channel(cid):
            AP.set_tracking(bool(d.get("on")))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(_view())


@bp.post("/api/autopilot/channels/<cid>/autopilot")
def channel_use(cid):
    """Full Autopilot makes the videos for this tracked channel instead (never while a video is being made)"""
    try:
        st = APT.use_channel(cid)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    v = AP.view()
    return jsonify(v | APT.page_info(None) | {"note": f"Autopilot now makes the videos for {(st.get('channel') or {}).get('name')}. "
                                                   "Check the settings (Long-form / Shorts, style, voice) in Change settings.",
                                           "post_stays": _stays((st.get("channel") or {}).get("cid"))})   # (posting: its sign-in's)


@bp.post("/api/autopilot/studio")
def studio_upload():
    """the member's YouTube Studio export: a dropped / picked file (ZIP or CSV) or the table pasted as text"""
    f = request.files.get("file")
    text = request.form.get("text") or ((request.get_json(silent=True) or {}).get("text") if request.is_json else None)
    with AP.on_channel(_ch()):                         # the selected channel's own numbers (a 2nd channel keeps its own export)
        return _studio_upload(f, text)


def _studio_upload(f, text):
    try:
        if f and f.filename:
            data = f.read(AP_STUDIO_MAX + 1)
            if len(data) > AP_STUDIO_MAX:
                return jsonify(error="That file is too big for a YouTube Studio export (over 20 MB)."), 400
            res = AP.import_studio(data, os.path.basename(f.filename))
        elif text and text.strip():
            res = AP.import_studio(str(text)[:AP_STUDIO_MAX], "pasted table")
        else:
            return jsonify(error="Drop your YouTube Studio export here, pick the file, or paste the table first."), 400
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    try:
        AP.learn()
    except Exception:
        pass
    return jsonify(_view() | {"studio_result": res})


@bp.delete("/api/autopilot/studio")
def studio_forget():
    with AP.on_channel(_ch()):
        AP.forget_studio()
        try:
            AP.learn()
        except Exception:
            pass
    return jsonify(_view())


@bp.post("/api/autopilot/thumbs")
def thumbs_now():
    """Check thumbnails now: one batch against the niche winners (this PC's Claude when it is logged in, else it waits for a Claude tab)"""
    st = AP.state()
    if not st.get("channel"):
        return jsonify(error="Paste your channel link first."), 400
    if _ch() and _ch() != st["channel"].get("cid"):
        return jsonify(error=f"Thumbnail checks run for {st['channel'].get('name') or 'the channel Autopilot works for'} (the Autopilot "
                             "channel) for now."), 400
    try:
        msg = AP._thumbs(AP.report(), AP.niche_winners((st.get("channel") or {}).get("cid")), AP._scripts_auto(st), force=True, bg=True)
    except Exception as e:
        return jsonify(error=f"The thumbnail check could not start: {str(e)[:200]}"), 400
    return jsonify(_view() | {"thumbs_msg": msg or "Your niche winners are not known yet (My feeds) - nothing to compare with."})


@bp.post("/api/autopilot/notes")
def notes():
    with AP.on_channel(_ch()):                         # each tracked channel has its own "Your notes"
        AP.set_member_notes(str((request.get_json(force=True) or {}).get("text") or ""))
        try:
            AP.learn()
        except Exception:
            pass
    return jsonify(_view())


@bp.post("/api/autopilot/run/<rid>/posted")
def posted(rid):
    try:
        AP.posted(rid, str((request.get_json(force=True) or {}).get("link") or ""))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(_view())


@bp.post("/api/autopilot/run/<rid>/retry")
def retry(rid):
    try:
        AP.retry(rid)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    _bg(_step_now)
    return jsonify(_view())


@bp.delete("/api/autopilot/run/<rid>")
def dismiss(rid):
    try:
        AP.dismiss(rid)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(_view())


@bp.get("/api/autopilot/run/<rid>/video")
def video(rid):
    from app import jobs
    r = AP.run_get(rid) or {}
    v = r.get("video")
    if not v:
        abort(404)
    p = os.path.normpath(os.path.join(jobs.PROJ, v))
    if not p.startswith(os.path.normpath(jobs.PROJ) + os.sep) or not os.path.isfile(p):
        abort(404)
    name = ((r.get("kit") or {}).get("title") or os.path.basename(p)).strip()
    name = "".join(c for c in name if c.isalnum() or c in " -_")[:80].strip() or "autopilot-video"
    from app import fileserve as FS                    # (opened shared: a download never blocks a rename / delete of the project's file)
    return FS.send_from_directory(os.path.dirname(p), os.path.basename(p), as_attachment=True, download_name=name + ".mp4")


@bp.get("/api/autopilot/run/<rid>/script")
def script_txt(rid):
    """the script of a run waiting for the member's own voice-over, as a .txt to read from"""
    try:
        title, text = AP.run_script(rid)
    except SystemExit as e:
        return jsonify(error=str(e)), 404
    name = "".join(c for c in (title or "script") if c.isalnum() or c in " -_")[:80].strip() or "script"
    resp = AP_text(f"{title}\n\n{text}\n")
    resp.headers["Content-Disposition"] = f'attachment; filename="{name}.txt"'
    return resp


def AP_text(body):
    from flask import Response
    return Response(body, mimetype="text/plain; charset=utf-8")


@bp.post("/api/autopilot/run/<rid>/voice")
def voice_upload(rid):
    """the member's own voice-over (any audio / video file) for a run waiting at "voice" -> render next"""
    import tempfile
    f = request.files.get("audio")
    if not f or not f.filename:
        return jsonify(error="Pick your voice-over file (mp3, wav, m4a or a video)"), 400
    ext = os.path.splitext(f.filename)[1].lower()[:6] or ".bin"
    fd, tmp = tempfile.mkstemp(prefix="rona_ap_voice_", suffix=ext)
    os.close(fd)
    try:
        f.save(tmp)
        AP.add_voice(rid, tmp)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass
    _bg(_step_now)
    return jsonify(_view())


@bp.get("/api/alerts")
def alerts():
    """the bell (home page + Ideation): new outliers in the member's niche (My feeds) and their own uploads turning outlier"""
    return jsonify(AP.alerts())


@bp.post("/api/alerts/seen")
def alerts_seen():
    ids = (request.get_json(silent=True) or {}).get("ids")
    AP.alerts_seen([str(i) for i in ids] if isinstance(ids, list) else None)
    return jsonify(AP.alerts())


@bp.post("/api/autopilot/idea/<key>/make")
def make_idea(key):
    """"Make this video" on a next idea: queued, it starts at the next step (one video at a time), in the member's style + voice"""
    try:
        with AP.on_channel(_ch()):                     # a 2nd tracked channel is refused in plain words (one channel makes videos)
            AP.make_idea(key)
    except SystemExit as e:
        return jsonify(error=str(e), need_setup=not AP.can_make()), 400
    _bg(_step_now)
    return jsonify(_view())


@bp.delete("/api/autopilot/idea/<key>/make")
def unmake_idea(key):
    """Cancel on a queued idea: off the queue - a pick of Claude's own is dropped with it (studio/autopilot.py unqueue; 2026-11-23
    release blockers: only unqueued, it stayed first in the ideas and Full Autopilot still made the video the member cancelled)"""
    AP.unqueue(key)
    return jsonify(_view())
