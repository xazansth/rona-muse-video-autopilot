# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""My videos / the Autopilot ready card -> "Post on YouTube" (studio/videopost.py): the publish kit checked against YouTube's own limits (the
dry run: exactly what goes into YouTube Studio, nothing is sent), the next upload slot and the Studio steps; "scheduled" and the video's
link are remembered. "Upload it for me" = the member's yes for that video: it goes on the queue that the member's OWN Claude posts from,
in the member's own browser (the youtube-post skill). The studio itself never uploads to YouTube, never logs in there and never drives
a browser.

  GET  /api/videopost?video=<slug>/out/<video>.mp4      -> studio.videopost.dry_run(): {checks, kit, thumb, slot, settings, answers, mark, ...}
  POST /api/videopost/settings {time: "HH:MM", tz: "" | "Area/City", video?}   -> the posting time of every video (+ that video's dry run)
  POST /api/videopost/answers {kids?, altered?, paid?: "yes" | "no", auto?: bool, browser?, profile?, video?}
                                                                                  -> the member's own answers to YouTube's questions + where
                                                                                     the channel is signed in (+ that video's dry run)
  POST /api/videopost/want {video, altered?: "yes" | "no"}  |  {video, cancel: true}
                                                                                  -> on / off the queue for Claude (+ the dry run again)
  POST /api/videopost/mark {video, slot: true | epoch s, link?, clear?}       -> remembered (an Autopilot video's link: its tracker too)
                                                                                  + the dry run again
An error answers {error (English, for the console), code}: the page shows its own words for the code (post.err.<code>).
video = the path My videos plays (app/thumbnail_api.py's _video(): only a finished video in projects/<slug>/out/); this PC only
(server.py's before_request refuses other hosts and other web sites)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()

from flask import Blueprint, jsonify, request

from app import thumbnail_api as THA
from studio import videopost as VP

bp = Blueprint("videopost", __name__)
ERR = {"bad_time": "Pick a time like 17:00.",
       "bad_zone": "This PC cannot read that time zone - keep this PC's time zone.",
       "no_link": "Paste the video's YouTube link first (youtu.be/... or youtube.com/watch?v=...).",
       "bad_answer": "Pick Yes or No for each question.",
       "bad_browser": "Pick where your channel is signed in.",
       "not_ready": "Fix the lines marked with a cross first: YouTube would refuse them.",
       "no_answers": "Answer YouTube's three questions first, then press Save.",
       "posted": "This video is already scheduled or posted.",
       "gone": "That video is not in your projects folder any more - reload the page."}


def _err(code, status=400):
    return jsonify(error=ERR.get(code, ERR["gone"]), code=code if code in ERR else "gone"), status


@bp.get("/api/videopost")
def info():
    v = THA._video()
    return jsonify(VP.dry_run(v)) if v else _err("gone")


@bp.post("/api/videopost/settings")
def settings_post():
    b = request.get_json(silent=True) or {}
    try:
        VP.save_settings(b.get("time"), b.get("tz"))
    except ValueError as e:
        return _err(str(e))
    v = THA._video()
    return jsonify(VP.dry_run(v) if v else {"settings": VP.settings(), "slot": VP.next_slot()})


@bp.post("/api/videopost/answers")
def answers_post():
    """the box's / the dashboard's form: a new sign-in there belongs to the box's video's channel (an Autopilot video's own; else the
    channel Autopilot makes videos for) - form=True: the saved sign-in the form sends back unchanged never moves to another channel
    (2026-11-22, studio/videopost.py save_answers)"""
    b = request.get_json(silent=True) or {}
    v = THA._video()
    try:
        VP.save_answers(**{k: b.get(k) for k in ("kids", "altered", "paid", "auto", "browser", "profile", "read")},
                        cid=VP.cid_ok(VP.video_channel(v)), form=True)
    except ValueError as e:
        return _err(str(e))
    return jsonify(VP.dry_run(v) if v else {"answers": VP.answers() | {"other": VP.switch_words(VP._ap_now())}})   # (the dashboard's line)


@bp.post("/api/videopost/want")
def want():
    v = THA._video()
    if not v:
        return _err("gone")
    b = request.get_json(silent=True) or {}
    try:
        if b.get("cancel"):
            VP.cancel(v)
        else:
            VP.want(v, by="page", altered=b.get("altered") or None)
    except ValueError as e:
        return _err(str(e))
    return jsonify(VP.dry_run(v))


@bp.post("/api/videopost/mark")
def mark():
    v = THA._video()
    if not v:
        return _err("gone")
    b = request.get_json(silent=True) or {}
    try:
        if b.get("clear"):
            VP.mark(v, clear=True)
        else:
            slot = b.get("slot")
            if slot is True:
                s = VP.next_slot(skip=v)
                slot = s and s["at"]
            ok_slot = isinstance(slot, (int, float)) and not isinstance(slot, bool) and slot > 0
            link = str(b.get("link") or "").strip() or None
            if not ok_slot and not link:
                return _err("no_link")
            VP.mark(v, slot=slot if ok_slot else None, link=link)
    except ValueError as e:
        return _err(str(e))
    except SystemExit:                                     # autopilot.posted(): a run that went away / a link it refused
        return _err("no_link")
    return jsonify(VP.dry_run(v))
