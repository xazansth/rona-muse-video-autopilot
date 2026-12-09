# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""My feeds (Ideation step 4, /feeds): up to 5 niche sections, each its own anonymous YouTube viewer (studio/nichefeed.py).
GET /api/feeds starts the daily refresh of stale sections by itself (one at a time, in the background)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, time

from flask import Blueprint, jsonify, request, send_from_directory

from studio import nichefeed as NFD

bp = Blueprint("feeds", __name__)
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


@bp.get("/feeds")
def feeds_page():
    return send_from_directory(STATIC, "feeds.html")


def _view(auto=True):
    ss = NFD.sections()
    if auto:
        st = NFD.stale()                               # the daily refresh: sections older than 20 h, one after another
        from app import jobs as _J
        if st and not _J.update_stopped():             # (not while the 48-hour update rule stops this copy)
            NFD.refresh_bg(st)
    out = []
    for s in ss:
        f = NFD.feed(s["id"])
        out.append({k: s.get(k) for k in ("id", "name", "seed", "channel", "subs", "kind", "refreshed", "words", "leads")}
                   | {"items": f.get("items") or [], "stats": f.get("stats"), "prev_stats": f.get("prev_stats"), "trends": f.get("trends") or [],
                      "run": NFD._RUN.get(s["id"])})
    return {"sections": out, "saved": NFD.saved(), "max": NFD.MAX_SECTIONS, "now": time.time()}


@bp.get("/api/feeds")
def feeds():
    return jsonify(_view(auto=request.args.get("auto") != "0"))


@bp.post("/api/feeds")
def feed_add():
    d = request.get_json(force=True) or {}
    try:
        s = NFD.add(str(d.get("link") or ""), (str(d.get("name") or "").strip() or None), str(d.get("kind") or "both"))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    except Exception as e:
        return jsonify(error=f"Could not read that channel: {str(e)[:160]}"), 400
    NFD.refresh_bg([s["id"]], force=True)
    return jsonify(_view(auto=False))


@bp.delete("/api/feeds/<sid>")
def feed_remove(sid):
    NFD.remove(sid)
    return jsonify(_view(auto=False))


@bp.post("/api/feeds/<sid>/refresh")
def feed_refresh(sid):
    NFD.refresh_bg([sid], force=True)
    return jsonify(_view(auto=False))


@bp.post("/api/feeds/<sid>/save")
def feed_save(sid):
    d = request.get_json(force=True) or {}
    vid = str(d.get("vid") or "")
    if not re.fullmatch(r"[\w-]{11}", vid):
        return jsonify(error="bad video id"), 400
    NFD.save(sid, vid, str(d.get("note") or ""))
    return jsonify(_view(auto=False))


@bp.delete("/api/feeds/saved/<vid>")
def feed_unsave(vid):
    NFD.unsave(vid)
    return jsonify(_view(auto=False))


@bp.post("/api/feeds/<sid>/hide")
def feed_hide(sid):
    d = request.get_json(force=True) or {}
    NFD.hide(sid, str(d.get("vid") or ""), bool(d.get("channel")))
    return jsonify(_view(auto=False))
