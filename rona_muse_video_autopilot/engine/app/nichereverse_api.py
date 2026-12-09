# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Ideation -> Niche Finder -> 3 · Niche blueprint (BETA, LOCKED until its real test: studio/flags.py reverse()) - the page's side of
studio/nichereverse.py (Builder 3; to-main/2026-11-21-owner-ideas-gta-niche-guide.md section 2, the owner's picks 11-15). The page
starts a run (its own process), shows its 9 steps live and the report; it NEVER runs Claude (the owner's pick 13): step 9 is the
member's own Claude in the chat - the page copies the words to say. Per idea: Write the script (a Script Reaper request - the
member's own click) or Not for me.

  GET  /api/niche/blueprint                           -> {runs: [{id, words, link, mode, state, k, created}] newest first}
  POST /api/niche/blueprint {words, link?, mode?, fresh?} -> {id} (a link always comes with words; the same words + link + mode
                                                         go on from where they stopped)
  GET  /api/niche/blueprint/<id>                      -> {id, words, link, mode, state, k, step, pct, eta_min, error, done, sheets,
                                                         report (once Claude's answer is saved)}
  POST /api/niche/blueprint/<id>/write {n}          -> {ok, script, format}: Write the script (a Script Reaper request = new work:
                                                         WORK in server.py's 48-hour update rule; format = true when a long-video
                                                         blueprint made the niche's script format first - the script follows by itself)
  POST /api/niche/blueprint/<id>/skip {n}           -> {ok}: Not for me (a mark only: OPEN)
  GET  /api/niche/blueprint/<id>/sheet/<winners|flops>    -> the thumbnail sheet (jpg)
Every route answers 404 while the switch is off (the page then never draws the panel). An error answers {error (English, for the
console), code}: the page shows its own words (niche.blueprint.err.<code>). This PC only (server.py's before_request)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()

import os

from flask import Blueprint, abort, jsonify, request, send_file

from studio import nichereverse as NR

bp = Blueprint("nichereverse", __name__)
ERR = {"no_words": "Give the niche in a few words (a link alone found the wrong niche).",
       "bad_mode": "Long videos or Shorts.",
       "busy": "A niche blueprint is already running on this PC - wait for it to end, then press again.",
       "no_ideas": "No ideas yet: your Claude writes them first.",
       "bad_idea": "That idea is not in this blueprint.",
       "failed": "The niche blueprint could not do that."}


@bp.before_request
def _on():
    """BETA, LOCKED until its real test (studio/flags.py reverse()): every route answers 404, so the page never draws the panel"""
    if not NR._flag():
        abort(404)


def _err(code, msg=None, status=400, **kw):
    return jsonify(error=msg or ERR.get(code, ERR["failed"]), code=code if code in ERR else "failed", **kw), status


def _short(s):
    return {k: s.get(k) for k in ("id", "words", "link", "mode", "state", "k", "created")}


@bp.get("/api/niche/blueprint")
def runs():
    rs = sorted(NR.runs(), key=lambda s: -(s.get("created") or 0))
    return jsonify(runs=[_short(s) for s in rs][:30])


@bp.post("/api/niche/blueprint")
def start():
    j = request.get_json(silent=True) or {}
    words = str(j.get("words") or "").strip()[:80]
    link = str(j.get("link") or "").strip()[:300] or None
    mode = j.get("mode") or None
    if not words:
        return _err("no_words")
    if mode not in (None, "long", "shorts"):
        return _err("bad_mode")
    fresh = bool(j.get("fresh"))
    for s in NR.runs():                                # one run on this PC at a time (the runner's own lock would stop the new one) -
        same = (s.get("words") or "").lower() == words.lower() and s.get("link") == link and s.get("mode") == mode
        if s.get("state") == "running" and (not same or fresh) and NR._alive(s.get("pid")):    # Refresh data makes a NEW run too
            return _err("busy", status=409, id=s.get("id"))
    try:
        rid = NR.start(words, link=link, mode=mode, fresh=fresh)
    except SystemExit as e:
        busy = "runs on this PC" in str(e) or "is running now" in str(e)
        return _err("busy" if busy else "failed", str(e), status=409 if busy else 400)
    return jsonify(id=rid)


def _rid(rid):
    if not NR._ok_id(rid) or not os.path.exists(NR.rdir(rid, "state.json")):
        abort(404)
    return rid


@bp.get("/api/niche/blueprint/<rid>")
def one(rid):
    try:
        s = NR.status(_rid(rid))
    except SystemExit as e:                            # a state read refused for a moment (Windows): an answer, never a dead request
        return _err("failed", str(e), status=503)
    out = {k: s.get(k) for k in ("id", "words", "link", "mode", "state", "k", "step", "pct", "eta_min", "error", "created")}
    out["done"] = s.get("done") or []
    out["sheets"] = [k for k in ("winners", "flops") if os.path.exists(NR.rdir(rid, f"thumbs_{k}.jpg"))]
    if s.get("state") == "done":
        out["report"] = NR._j(NR.rdir(rid, "report.json"), None)
    return jsonify(out)


def _pick(rid, what):
    _rid(rid)
    j = request.get_json(silent=True) or {}
    try:
        n = int(j.get("n"))
    except (TypeError, ValueError):
        return _err("bad_idea")
    try:
        r = NR.pick(rid, n, what)
    except SystemExit as e:
        m = str(e)
        return _err("no_ideas" if "no ideas yet" in m else "bad_idea" if m.startswith("idea 1-") else "failed", m)
    pk = str(((NR._j(NR.rdir(rid, "state.json"), {}) or {}).get("picks") or {}).get(str(n)) or "")
    return jsonify(ok=True, script=r, format=pk.startswith("format request"))


@bp.post("/api/niche/blueprint/<rid>/write")
def write(rid):
    return _pick(rid, "write")


@bp.post("/api/niche/blueprint/<rid>/skip")
def skip(rid):
    return _pick(rid, "no")


@bp.get("/api/niche/blueprint/<rid>/sheet/<kind>")
def sheet(rid, kind):
    _rid(rid)
    if kind not in ("winners", "flops"):
        abort(404)
    p = NR.rdir(rid, f"thumbs_{kind}.jpg")
    if not os.path.exists(p):
        abort(404)
    return send_file(p, mimetype="image/jpeg", max_age=60)
