# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Video Reaper - whole channel: what the page shows for a channel request (studio/reapchannel.py does the work in the Claude flow).

  GET /api/reapchannel/<id>                 the picked videos (title, views, x median, length, date, fetched windows, cannot-be-fetched)
                                            + the analysis summary (rhythm, base layer, card background, accents, devices by class,
                                            warnings such as "a software tutorial, not an edited video") + whether a run is going on
                                            + the sampling plan for N (windows per video) and the time still ahead (download of what
                                            is not fetched yet + analyse on this PC's GPU or CPU: reapchannel.estimate, computed
                                            live, no network). "analysed" = the analysis covers exactly the fetched picks (a re-pick
                                            at a bigger N makes it stale: the page shows the estimate again, not the old devices)
  GET /api/reapchannel/<id>/img/<file>      research/ images the page shows: dev_<k>.jpg / palette.png (device montages, palette
                                            strip), the Channel report's contact sheets (sheet_NN.jpg, v<N>/w<K>_sheet_NN.jpg,
                                            study/<ref>/cuts.jpg + sheet_NN.jpg, drawn_sheet.jpg)
CHANNEL ANALYZER (V5, studio/chananalyze.py):
  GET  /api/reapchannel/<id>/analysis       the card: state, steps, %, minutes left, why it stopped, the Channel report, the script
                                            format's state, whether Reap this style unlocks (can_reap) - 404 for an unknown id
  POST /api/reapchannel/<id>/analyze        start step 1 ({"only": "format"}: write their script format again; {"again": true}: an
                                            analysed one again) -> 200 the card / 409 {code, error}; an old waiting request is opted
                                            in only when step 1 starts (its card's "Analyze first") - else left as it was
  POST /api/reapchannel/<id>/format         Save their script format -> 200 {ok, cid, name} / 409 {code: not_written|no_captions|none}
  DELETE /api/reapchannel/<id>              Remove an analysis that stopped before its report (user_styles/<id>/ deleted) -> 200 /
                                            409 {code}

No YouTube call happens in this server: the page's Analyze starts `app.reaper analyze <id> --here` as its own process (under the
shared YouTube lock, the lanes and the block checks); picking and downloading of a request without the Channel Analyzer run in the
Claude flow ("reap my style" -> pick / fetch / analyze). Registered in app/server.py.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, time

from flask import Blueprint, abort, jsonify, request, send_from_directory

from studio import user_styles as U

bp = Blueprint("reapchannel", __name__)
_ID = re.compile(r"^[a-z0-9_]{1,40}$")


def _j(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def _running(sid):
    """the pick / fetch / analyze run that holds user_styles/<id>/.fetch.lock right now (None when free or stale)"""
    info = _j(os.path.join(U.DIR, sid, ".fetch.lock"))
    if not info or time.time() - (info.get("started") or 0) > 6 * 3600:
        return None
    try:
        from studio.joblock import _alive
        if not _alive(info.get("pid", -1)):
            return None
    except Exception:
        pass
    return {"what": info.get("what"), "minutes": round((time.time() - info["started"]) / 60)}


@bp.get("/api/reapchannel/<sid>")
def channel(sid):
    if not _ID.match(sid):
        abort(404)
    ch = _j(os.path.join(U.DIR, sid, "channel.json"))
    if not ch:
        return jsonify(picked=False, running=_running(sid))
    st = _j(os.path.join(U.DIR, sid, "research", "channel_style.json")) or {}
    live = [p for p in ch.get("picks") or [] if not p.get("dead")]
    got = [p for p in live if any(os.path.exists(os.path.join(U.DIR, sid, x["file"])) for x in p.get("refs") or [])]
    done = sorted(str(v[1]) for v in (st.get("sig") or {}).get("videos") or [] if len(v) > 1)
    analysed = bool(st) and bool(got) and len(got) == len(live) and done == sorted(p["id"] for p in got)   # this pick, all of it
    try:                                                    # what is LEFT now (no network): after a fetch only the analysis
        from studio import reapchannel as RC
        est = RC.estimate(sid, ch)
    except Exception:
        est = ch.get("estimate")
    picks = [{"n": p["n"], "title": p.get("title"), "views": p.get("views"), "x": p.get("x"), "dur": p.get("dur"), "date": p.get("date"),
              "url": p.get("url"), "seed": p.get("seed", False), "windows": len(p.get("refs") or []), "dead": p.get("dead"),
              "error": p.get("error"), "thumb": f"https://i.ytimg.com/vi/{p['id']}/mqdefault.jpg"} for p in ch.get("picks") or []]
    devs = [{"k": d.get("k"), "label": d.get("label"), "class": d.get("class"), "kind": d.get("kind"), "videos": d.get("n_videos"),
             "times": d.get("occurrences"), "hold": d.get("hold_median_s"), "colour": d.get("colour"),
             "img": f"/api/reapchannel/{sid}/img/dev_{d.get('k')}.jpg"} for d in st.get("devices") or [] if d.get("k")]
    pal = st.get("palette") or {}
    accents = [{"hex": a.get("hex"), "hue": a.get("hue"), "tag": a.get("tag"), "videos": len(a.get("videos") or []), "shots": a.get("shots")}
               for a in pal.get("accents") or [] if isinstance(a, dict)]
    rh = (st.get("rhythm") or {}).get("combined") or {}
    return jsonify(picked=True, channel=ch.get("channel"), kind=ch.get("kind"), n=ch.get("n"), picks=picks,
                   analysed=analysed, analysis_videos=len(done), running=_running(sid),
                   warnings=(st.get("warnings") if analysed else None) or ch.get("warnings") or [],
                   rhythm=rh, new_scene_every=rh.get("median"), something_new_every=rh.get("unit_median"),
                   base_layer=st.get("base_layer"), card_bg=pal.get("card_bg"), card_bg_differs=pal.get("card_bg_differs", False),
                   accents=accents, devices=devs,
                   palette=[[a["hex"], a["shots"]] for a in accents if a.get("hex")],
                   palette_img=f"/api/reapchannel/{sid}/img/palette.png" if st else None, timing=ch.get("timing"),
                   sampling=ch.get("sampling"), estimate=est, fewer=ch.get("fewer"))


IMG = re.compile(r"(dev_\d{1,3}\.jpg|palette\.png|drawn_sheet\.jpg|sheet_\d{2}\.jpg|v\d{1,2}/w\d{1,2}_sheet_\d{2}\.jpg|"
                 r"study/(?:v\d{1,2}_w\d{1,2}|ref(?:_open|_mid|_end)?|[A-Za-z0-9_-]{1,60})/(?:cuts|sheet_\d{2})\.jpg)")


@bp.get("/api/reapchannel/<sid>/img/<path:name>")
def img(sid, name):
    if not _ID.match(sid) or ".." in name or not IMG.fullmatch(name):
        abort(404)
    d = os.path.join(U.DIR, sid, "research")
    if not os.path.isfile(os.path.join(d, *name.split("/"))):
        abort(404)
    return send_from_directory(d, name, conditional=True)


def _ca():
    from studio import chananalyze as CA
    return CA


@bp.get("/api/reapchannel/<sid>/analysis")
def analysis(sid):
    if not _ID.match(sid):
        abort(404)
    v = _ca().view(sid)
    if v is None:
        abort(404)
    return jsonify(v)


@bp.post("/api/reapchannel/<sid>/analyze")
def analyze(sid):
    """Analyze the channel / Analyze again / Write it again ({"only": "format"}) / an old request's Analyze first (recommended)"""
    if not _ID.match(sid):
        abort(404)
    CA = _ca()
    r = CA._read(sid)
    if not r:
        return jsonify(code="unknown", error="No such style request"), 404
    d = request.get_json(silent=True) or {}
    only = "format" if d.get("only") == "format" else None
    try:
        if not CA._an(r):                           # an old request's Analyze first (recommended): opted in only when it starts
            if not CA.opt_in_ok(r):
                return jsonify(code="not_reap", error="This request cannot be analyzed (it is finished, being reaped, or another studio's)"), 409
            return jsonify(CA.opt_in_start(sid, only=only))
        return jsonify(CA.start(sid, only=only, again=bool(d.get("again"))))
    except CA.CAError as e:                         # (blocked / disk: start wrote why on the card too)
        return jsonify(code=e.code, error=str(e)), 404 if e.code == "unknown" else 409
    except OSError as e:
        return jsonify(code="failed", error=f"Step 1 could not start: {e}"), 409


@bp.delete("/api/reapchannel/<sid>")
def remove(sid):
    """the card's Remove: a Channel Analyzer request that stopped before its report (a mistyped channel, one with no usable video)
    - user_styles/<id>/ deleted (the page asks the member first, ask.js); 409 for anything else"""
    if not _ID.match(sid):
        abort(404)
    CA = _ca()
    try:
        return jsonify(ok=True, id=sid, name=CA.remove(sid))
    except CA.CAError as e:
        return jsonify(code=e.code, error=str(e)), 404 if e.code == "unknown" else 409
    except OSError as e:
        return jsonify(code="failed", error=f"Could not remove it: {e}"), 409


@bp.post("/api/reapchannel/<sid>/format")
def save_format(sid):
    if not _ID.match(sid):
        abort(404)
    CA = _ca()
    try:
        return jsonify(CA.save_format(sid))
    except CA.CAError as e:
        return jsonify(code=e.code, error=str(e)), 404 if e.code == "unknown" else 409
