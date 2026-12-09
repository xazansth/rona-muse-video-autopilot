# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Rona Studio Intelligence tab's numbers (HOME's top-bar tab, app/static/ri.js): what Rona Studio remembers, the niche studies it made and
what "Let Rona Studio build my style" offers in one click (the member's own channel, the channels this PC analyzed).
This PC only - every route reads files of this PC (library/taste/taste.json, library/nichestudy/index.json, Autopilot's state.json, the
measured requests in user_styles/) and sends nothing anywhere: no YouTube call, nothing starts.
The parts follow their own switches (studio/flags.py): the taste (taste()), the niche studies, mine and analyzed (reaper_style()), the
scene memory (scenemem()), the AI assistant card (assistant()).

  GET  /api/ri                    -> {flags: {taste, reaper_style, scenes, assistant}, fresh_days,
                                      taste: {on, items: [{id, text, area, never, all, label, made}], undo: [the same - the lines of the last forget]},
                                      studies: [{words, label, made, stale, state, videos, channels, shot, share}],
                                      mine: {name, link} | null (the member's OWN channel - Autopilot's, from Track my channel or Link
                                            your channel: the "Use my channel" chip),
                                      analyzed: [{id, name, link, niche}] (the channels this PC measured, newest first, at most
                                                MAX_ANALYZED: a finished analysis only - never a niche pick or the member's own channels)}
  POST /api/ri/taste/forget {id}  -> the same view (studio/taste.py forget: the line is hidden and kept for undo)
  POST /api/ri/taste/undo         -> the same view (the lines of the last forget come back)
An error answers {error (English), code}; the page shows its own words for the code (ri.err.<code>). The composed styles are not here:
the page reads them from /api/styles ("composed": true, the REAPER badge). Another web site's request is refused by server.py's
before_request. Nothing here starts a study or a video: "Let Rona Studio build my style" only fills HOME's own form."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import re, time

from flask import Blueprint, jsonify, request

from studio import flags as FL
from studio import taste as TS

bp = Blueprint("ri", __name__)
ERR = {"off": "The memory is off on this PC.",
       "gone": "That line is not there any more - reload the list.",
       "failed": "That did not work. Try again."}
ID = re.compile(r"[A-Za-z0-9_.-]{1,64}")
MAX_STUDIES = 12                                           # the newest studies only (the index keeps a few anyway)
MAX_ANALYZED = 8                                           # the build card's "Channels you analyzed" chips: the newest channels this PC measured


def _err(code, status=400):
    return jsonify(error=ERR.get(code, code), code=code), status


def _safe(fn, default):
    """one part of the answer: a failure is printed and the rest of the answer still goes out"""
    try:
        return fn()
    except Exception as e:                                 # noqa: BLE001
        print(f"[ri] {getattr(fn, '__name__', 'part')}: {type(e).__name__}")   # (the type only: a taste line's words stay off the console)
        return default


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _n(v):
    """a real number or None (a hand-edited study file never reaches the page as text)"""
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _line(it):
    return {"id": it["id"], "text": it["text"], "area": it["area"], "never": it["never"], "all": it["niche"] == TS.ALL,
            "label": it["label"], "made": it["made"]}


def _taste():
    if not FL.taste():
        return {"on": False, "items": [], "undo": []}
    back = set(TS._read()["undo"])                          # (the ids of the last forget: taste.forget(undo=True) brings exactly these back)
    return {"on": True, "items": [_line(x) for x in TS.items()],
            "undo": [_line(x) for x in TS.items(hidden=True) if x["id"] in back]}


def _studies():
    if not FL.reaper_style():
        return []
    from studio import nichestudy as NS
    now, out = time.time(), []
    rows = sorted(((k, e) for k, e in NS._index().items() if isinstance(e, dict) and NS._is_ns(e.get("id"))),
                  key=lambda kv: -_num(kv[1].get("made")))
    for _k, e in rows[:MAX_STUDIES]:
        s = NS._study(e["id"]) or {}
        m, p, g = [s.get(x) if isinstance(s.get(x), dict) else {} for x in ("measured", "pace", "graphics")]
        made = _num(e.get("made"))
        try:
            state = NS.state(e["id"]).get("state") or "none"
        except Exception:                                  # noqa: BLE001
            state = "none"
        out.append({"words": NS.label_words(e.get("label")), "label": str(e.get("label") or "")[:80], "made": made,
                    "stale": bool(made) and now - made > NS.FRESH_DAYS * NS.DAY, "state": state,
                    "videos": _n(m.get("videos")), "channels": _n(m.get("channels")), "shot": _n(p.get("shot_median")),
                    "share": _n(g.get("share"))})
    return out


def _days():
    from studio import nichestudy as NS
    return NS.FRESH_DAYS


def _scenes():
    from studio import scenemem as SM
    return bool(SM.on())


def _mine():
    """the member's OWN channel for the build card's "Use my channel" chip -> {name, link}, or None: Autopilot's channel (Track my
    channel, or Link your channel) as this PC's state.json holds it - no YouTube call. None while Rona Studio's own style is off, with
    no channel set up, or when that read stayed refused (an _Unread state)"""
    if not FL.reaper_style():
        return None
    from studio import autopilot as AP
    st = AP.state()
    ch = st.get("channel") if isinstance(st, dict) and not isinstance(st, AP._Unread) else None
    link = str(ch.get("link") or "").strip() if isinstance(ch, dict) else ""
    if not link:
        return None
    return {"name": str(ch.get("name") or ch.get("handle") or link)[:80], "link": link[:300]}


def _analyzed():
    """the channels this PC measured (a Video Reaper / NICHE MATCH / Channel Analyzer request with its analysis on disk), newest first,
    for the build card's one-click chips -> [{id, name, link, niche}], at most MAX_ANALYZED and one row per channel. Left out: an
    analysis that is not finished, a niche pick (no channel of its own), the member's own channels (Autopilot's). Files of this PC
    only - nothing starts, nothing is read from YouTube"""
    if not FL.reaper_style():
        return []
    from studio import nichestudy as NS
    from studio import reapchannel as RC
    from studio import user_styles as U
    own, seen, out = NS._own_cids(), set(), []
    for r in NS._measured_requests():
        a = r.get("analysis")
        if isinstance(a, dict) and a.get("state") != "analyzed":
            continue                                       # (still analyzing, or stopped before its report)
        cj = NS._j(U.path(r["id"], "channel.json"), {})
        ch = cj.get("channel") if isinstance(cj, dict) else None
        cid = ch.get("id") if isinstance(ch, dict) else None
        if not isinstance(cid, str) or not cid or ch.get("niche") or cid in own or cid in seen:
            continue                                       # (a niche pick, one of the member's own channels, a channel listed already)
        link = RC.ref_check(str(ch.get("url") or RC._req_channel(r)[0] or cid))[0]
        if not link:
            continue
        if re.fullmatch(r"@[\w.\-]{2,100}", link):         # (a bare @handle / channel id: the full link, as HOME's ytLink() makes it)
            link = "https://www.youtube.com/" + link
        elif re.fullmatch(r"UC[A-Za-z0-9_-]{22}", link):
            link = "https://www.youtube.com/channel/" + link
        seen.add(cid)
        out.append({"id": r["id"], "name": str(ch.get("name") or r.get("name") or "")[:60], "link": link[:300],
                    "niche": str(r.get("niche") or "")[:80]})
        if len(out) >= MAX_ANALYZED:
            break
    return out


def _view():
    return {"flags": {"taste": bool(FL.taste()), "reaper_style": bool(FL.reaper_style()), "scenes": _safe(_scenes, False),
                      "assistant": bool(FL.assistant())},
            "fresh_days": _safe(_days, 30),
            "taste": _safe(_taste, {"on": bool(FL.taste()), "items": [], "undo": []}),
            "studies": _safe(_studies, []),
            "mine": _safe(_mine, None),
            "analyzed": _safe(_analyzed, [])}


@bp.get("/api/ri")
def view():
    return jsonify(_view())


@bp.post("/api/ri/taste/forget")
def forget():
    i = str((request.get_json(silent=True) or {}).get("id") or "")
    if not ID.fullmatch(i) or i in ("last", "all"):         # (taste.forget reads "last" / "all" as words: only a real line id goes through)
        return _err("gone", 404)
    try:
        hit = TS.forget(i)
    except TS.TasteError:
        return _err("off", 409)
    except Exception as e:                                 # noqa: BLE001
        print(f"[ri] forget: {type(e).__name__}")
        return _err("failed", 500)
    if not hit:
        return _err("gone", 404)
    return jsonify(_view())


@bp.post("/api/ri/taste/undo")
def undo():
    try:
        back = TS.forget(undo=True)
    except TS.TasteError:
        return _err("off", 409)
    except Exception as e:                                 # noqa: BLE001
        print(f"[ri] undo: {type(e).__name__}")
        return _err("failed", 500)
    if not back:
        return _err("gone", 404)
    return jsonify(_view())
