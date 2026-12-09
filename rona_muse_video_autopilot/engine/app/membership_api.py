# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""MEMBERSHIP ENDING for the page (2026-12-01): GET /api/membership -> {"ending": bool} - True only when this PC's member cancelled
their Rona membership on Skool (the owner's list, studio/membership.py) and did not tell their Claude they already kept it
(python -m studio.membership kept: false until a newer list still names them). HOME and the Editor window then show a small banner
(app/static/membership.js): the banner says the membership is ending (a notice only - the open source build keeps running). A read - never new
work, never in server.WORK / OPEN (those are POSTs); any problem answers false."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
from flask import Blueprint, jsonify

bp = Blueprint("membership", __name__)


@bp.get("/api/membership")
def membership():
    try:
        from studio import membership as M
        return jsonify(ending=bool(M.ending()))
    except Exception:                                       # noqa: BLE001 - a banner never breaks the page
        return jsonify(ending=False)
