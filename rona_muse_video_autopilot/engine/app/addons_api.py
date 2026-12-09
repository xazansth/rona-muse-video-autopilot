# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Add-ons market page + API (http://localhost:8765/addons): browse approved add-ons, install them, rate them; export your own
style / script format / preset, safety-scan it and submit it to Rona."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, time

from flask import Blueprint, jsonify, request, send_from_directory, abort

from studio import addons as A

bp = Blueprint("addons", __name__)
HERE = os.path.dirname(os.path.abspath(__file__))
RCACHE = {}


def _rating(aid):
    c = RCACHE.get(aid)
    if not c or time.time() - c[0] > 600:
        try:
            RCACHE[aid] = (time.time(), A.ratings(aid))
        except Exception:
            RCACHE[aid] = (time.time(), {"avg": None, "count": 0, "comments": []})
    return RCACHE[aid][1]


@bp.get("/addons")
def page():
    return send_from_directory(os.path.join(HERE, "static"), "addons.html")


@bp.get("/addons/<aid>/<fname>")
def addon_file(aid, fname):
    if fname not in ("preview.mp4", "poster.jpg") or not re.fullmatch(r"[a-z0-9_]{2,40}", aid):   # (H-03, 2026-11-22: the add-on id
        abort(404)                                                                          #  rule, checked before the disk)
    return send_from_directory(os.path.join(A.MARKET, aid), fname, conditional=True)


@bp.get("/api/addons")
def overview():
    from studio import user_styles as U
    from studio import scripter as SC
    market = A.market()
    for m in market:
        m["rating"] = _rating(m["id"])
    mine_styles = [r for r in U.requests() if not r.get("pack") and not r.get("addon") and r.get("status") == "ready"
                   and not r.get("anim_builder")             # Animation Builder styles are made of other styles' animations: never shared
                   and os.path.exists(os.path.join(U.DIR, r["id"], "theme.py"))]
    exported = sorted(f for f in os.listdir(A.OUT) if f.endswith(".ybaddon")) if os.path.isdir(A.OUT) else []
    return jsonify(market=market, mine={"styles": [{"id": r["id"], "name": r.get("name")} for r in mine_styles],
                                        "formats": [{"id": c["id"], "name": c.get("name")} for c in SC.catalogs() if not c.get("addon")],
                                        "exported": exported})


@bp.post("/api/addons/install")
def install():
    d = request.get_json(force=True) or {}
    try:
        A.set_installed(d.get("id", ""), bool(d.get("on", True)))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True)


@bp.post("/api/addons/review")
def review():
    d = request.get_json(force=True) or {}
    try:
        A.post_review(d["id"], d.get("stars", 5), d.get("comment", "").strip()[:800])
    except (SystemExit, KeyError) as e:
        return jsonify(error=str(e) or "missing data"), 400
    RCACHE.pop(d["id"], None)
    return jsonify(ok=True)


@bp.post("/api/addons/export")
def export():
    d = request.get_json(force=True) or {}
    try:
        if d.get("kind") == "style":
            p = A.export_style(d["id"], version=d.get("version") or "1.0", description=d.get("description", ""),
                               name=str(d.get("name") or "").strip() or None)
        elif d.get("kind") == "format":
            p = A.export_format(d["id"], version=d.get("version") or "1.0")
        elif d.get("kind") == "guide":
            import tempfile
            g = os.path.join(tempfile.gettempdir(), "guide_upload.md"); open(g, "w", encoding="utf-8").write(d.get("text", ""))
            if len(d.get("text", "").strip()) < 80:
                return jsonify(error="write the guide (at least a few lines: what it does, how to set it up, what it costs)"), 400
            p = A.export_guide(d["name"], g, version=d.get("version") or "1.0", description=d.get("description", ""))
        elif d.get("kind") == "preset":
            p = A.export_preset(d["name"], d["style"], niche=d.get("niche", ""), notes=d.get("notes", ""), project=d.get("project") or None)
        else:
            return jsonify(error="pick what to export"), 400
    except (SystemExit, KeyError, FileNotFoundError) as e:
        return jsonify(error=str(e) or "missing data"), 400
    rep = A.scan(p)
    return jsonify(file=os.path.basename(p), report={k: rep.get(k) for k in ("ok", "block", "warn", "antivirus")})


@bp.post("/api/addons/submit")
def submit():
    d = request.get_json(force=True) or {}
    f = os.path.join(A.OUT, os.path.basename(d.get("file", "")))
    if not os.path.exists(f):
        return jsonify(error="export it first"), 400
    try:
        url = A.submit(f, d.get("note", ""))
    except SystemExit as e:
        return jsonify(error=str(e)), 400
    return jsonify(url=url)
