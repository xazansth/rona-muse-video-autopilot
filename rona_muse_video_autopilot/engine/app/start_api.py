# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Don't know where to start (Ideation step 0, /start): niches breaking out this week (studio/nichestart.py) -> My feeds, or the
Saved channels box when the feed sections are full. The find runs in the background; GET /api/start polls it."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, time

from flask import Blueprint, jsonify, request, send_from_directory

from studio import nichefeed as NFD, nichestart as NS

bp = Blueprint("start", __name__)
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


@bp.get("/start")
def start_page():
    return send_from_directory(STATIC, "start.html")


def _view():
    st = NS.state()
    secs = NFD.sections()
    return {"last": st.get("last"), "error": st.get("error"), "running": NS.running(), "box": NS.box(),
            "feeds": {"used": len(secs), "max": NFD.MAX_SECTIONS, "cids": [s.get("cid") for s in secs]}, "now": time.time()}


@bp.get("/api/start")
def start_state():
    return jsonify(_view())


@bp.post("/api/start/find")
def start_find():
    d = request.get_json(force=True, silent=True) or {}
    if NS.state().get("error"):                         # a new search clears the last error (2026-11-17: one locked change, read
        NS.set_state(error=None)                        # strictly - the find thread writes the same file)
    try:
        NS.find_bg("shorts" if d.get("mode") == "shorts" else "long")
    except SystemExit as e:
        return jsonify(error=str(e)), 409
    return jsonify(_view())


@bp.post("/api/start/save")
def start_save():
    d = request.get_json(force=True, silent=True) or {}
    try:
        where, x = NS.save(int(d.get("n") or 0), name=(str(d.get("name") or "").strip() or None))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    except Exception as e:                              # noqa: BLE001 - a channel YouTube would not give us
        return jsonify(error=f"Could not read that channel: {str(e)[:160]}"), 400
    if where == "feed":
        NFD.refresh_bg([x["id"]], force=True)
    return jsonify(dict(_view(), saved={"where": where, "name": x.get("name"), "niche": x.get("niche")}))


@bp.post("/api/start/box/<cid>/feed")
def start_box_feed(cid):
    if not re.fullmatch(r"UC[\w-]{22}", cid):
        return jsonify(error="bad channel id"), 400
    try:
        sec = NS.box_to_feed(cid)
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    except Exception as e:                              # noqa: BLE001
        return jsonify(error=f"Could not read that channel: {str(e)[:160]}"), 400
    NFD.refresh_bg([sec["id"]], force=True)
    return jsonify(_view())


@bp.delete("/api/start/box/<cid>")
def start_unbox(cid):
    NS.unbox(cid)
    return jsonify(_view())
