# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""HOME -> Link your channel (BETA) (studio/aplink.py; the card: app/static/linkchannel.js - handoff 2026-11-20-autopilot-full-loop,
part 2). The channel goes to Autopilot's own setup (the tracker), the posting choices to the member's answers (studio/videopost.py) -
one code path with the Autopilot page. The studio itself never logs in to YouTube, never posts and never drives a browser: the member's
own Claude reads YouTube Studio and posts, in the member's own signed-in browser, only with the member's switches on.

  GET  /api/link                                  -> the card (studio.aplink.view()); {"retry": true} = ask again in a moment
  POST /api/link {link, browser, profile?, kids, altered, paid, post: bool, read: bool}     -> linked + the card (+ post_line: the
       card's plain posting line when posting is on); post / read not sent = studio.aplink.link()'s rule (posting: a new link is
       refused - 400 no_post -, a re-link or a link after Unlink keeps the saved choice; reading: the saved choice); post / read
       sent as anything but true / false = 400 bad_answer (2026-11-23: never read as "not said")
  POST /api/link/later                            -> "Set it up later" (the card becomes one small line) + the card
  POST /api/link/unlink                           -> posting + Studio reading off, the small line again + the card
  POST /api/link/look {style, voice}              -> the style + voice the member's picks are made with + the card + relook
                                                     (the video in the making: switched, or kept past its render request)
"Make this video" on the card is Autopilot's own POST /api/autopilot/idea/<key>/make.
An error answers {error (English, for the console), code}: the page shows its own words (link.err.<code>). This PC only (server.py's
before_request refuses other hosts and other web sites)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()

from flask import Blueprint, abort, jsonify, request

from studio import aplink as LK

bp = Blueprint("aplink", __name__)


@bp.before_request
def _on():
    """BETA, ON for every member since the owner's release (2026-11-25); RONA_LINK=0 turns it off on one PC (studio/flags.py link()):
    then every route here answers 404, so HOME never draws the card"""
    from studio.flags import link
    if not link():
        abort(404)
ERR = {"bad_link": "Paste your channel's link (youtube.com/@yourchannel).",
       "bad_answer": "Pick Yes or No for each question.",
       "bad_browser": "Pick where your channel is signed in.",
       "no_post": "Say whether Claude posts your videos: posting on, or Link for analytics only.",
       "no_answers": "Answer YouTube's three questions, or link for analytics only.",
       "no_browser": "Pick where your channel is signed in: Claude reads your numbers and posts there.",
       "other_channel": "Full Autopilot makes videos for another channel: change it on the Autopilot page first, or link that channel.",
       "look": "Pick your style and your voice.",
       "read": "Could not read your channel."}


def _card():
    v = LK.view()
    return {"retry": True} if v is None else v


def _err(code, msg=None, status=400):
    return jsonify(error=msg or ERR.get(code, ERR["read"]), code=code if code in ERR else "read"), status


def _first_step():
    """the tracker's first step now, as the Autopilot page's own setup does (never two at once)"""
    try:
        from app import autopilot_api as APA
        APA._bg(APA._step_now)
    except Exception:                                  # noqa: BLE001 - the studio's loop takes it within 2 minutes anyway
        pass


@bp.get("/api/link")
def card():
    if request.args.get("brief") == "1":               # the AI assistant tab's one line: the stage + the channel, not the channel card
        v = LK.view(brief=True)
        return jsonify({"retry": True} if v is None else v)
    return jsonify(_card())


@bp.post("/api/link")
def link():
    d = request.get_json(force=True, silent=True)
    d = d if isinstance(d, dict) else {}
    s = lambda k: None if d.get(k) is None else str(d.get(k))
    if any(k in d and not isinstance(d[k], bool) for k in ("post", "read")):   # (A7, 2026-11-23) sent as anything but true / false
        return _err("bad_answer")                      # (null, "yes", 1): no answer - refused, never read as "not said" (it was ON)
    try:                                               # the card always sends both; not sent = studio.aplink.link() decides
        r = LK.link(str(d.get("link") or ""), browser=s("browser"), profile=s("profile"), kids=s("kids"), altered=s("altered"),
                    paid=s("paid"), post=d.get("post"), read=d.get("read"), form=True)   # (the card sends the saved sign-in back: never moved)
    except ValueError as e:
        return _err(str(e))
    except SystemExit as e:                            # YouTube could not read that channel (plain words)
        return _err("read", str(e))
    except Exception as e:                             # noqa: BLE001
        from studio import netproxy
        return _err("read", netproxy.explain(e, 200))
    _first_step()
    return jsonify(_card() | {"note": r.get("note") or "", "post_line": LK.post_line() if r.get("post") else ""})   # (the card's own words)


@bp.post("/api/link/later")
def later():
    LK.later()
    return jsonify(_card())


@bp.post("/api/link/unlink")
def unlink():
    LK.unlink()
    return jsonify(_card())


@bp.post("/api/link/look")
def look():
    d = request.get_json(force=True, silent=True) or {}
    try:
        st = LK.set_look(str(d.get("style") or ""), str(d.get("voice") or ""))
    except SystemExit as e:
        return _err("look", str(e))
    return jsonify(dict(_card(), relook=st.get("relook") or []))
