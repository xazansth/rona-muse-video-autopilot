# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""HOME -> Smart finder (studio/smartlib.py): the member's own clip library on this PC - its size against its cap, the settings, the
request form's live line ("from your first video" - THE OPEN LIBRARY, every member's default since 2026-12-07; "X/10 videos in
this niche" on a PC that turned it off) and the niche of past videos (stage 4, 2026-11-16).

  GET  /api/smartlib                              -> {unlocked, growing, items, clips, pictures, bytes, cap, gone, retired, videos,
                                                      settings: {smart_reuse, reuse_days, cap_gb, share}, community: {on,
                                                      share, told}, need, niches: [{niche, label,
                                                      count, need, unlocked}], unnamed: [slug], last_niche, open}
  GET  /api/smartlib/lock?niche=&channel=&style=  -> {niche, label, count, need, unlocked, released, open, reuse, never} - the
                                                      form's live line (what the request WOULD count toward, as studio.smartlib.
                                                      niche_of reads a request). open = THE OPEN LIBRARY's switch is on
                                                      (smartlib.open_lib): no niche lock - the page says "from your first video",
                                                      never X/10. never = this request's style never reuses clips (a GTA 6 /
                                                      commentary style: smartlib.reuse_forbidden, commentary.STYLES); reuse = it
                                                      may (not never, and the member's reuse is not turned off) - the form's line
                                                      never says reuse is on for a request that will not reuse (the smart-open
                                                      review)
  POST /api/smartlib/settings  JSON {smart_reuse?: bool, reuse_days?: 0-365, cap_gb?: 0-20 | "auto", share?: bool, consent?:
                               "keep" | "off"} -> the GET answer | 400 (share: the community library's switch - off drops what
                               waited, review D13; consent: the card's one-time "Keep sharing" / "Turn off" - nothing is sent
                               before it, re-review 4)
  POST /api/smartlib/niche     JSON {niche: "<= 80 chars", slugs?: [slug], unnamed?: true} -> {named: [slug]} + the GET answer | 400
Both POSTs are OPEN in app/server.py (settings, never new work - the 48-hour update rule leaves them alone) and come from the studio
page only (an Origin other than this PC refused, the X-Studio header required - app/gemkeys_api.py's rule). On for every member
since the unlock (2026-11-17): unlocked / released true, the page's live card and form line. Only in a future lock of the release
switch (smartlib.unlocked() False) the page shows the card greyed as "coming soon"; the counts and the niche names still work
(the way out and the X/10 line are never locked)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re

from flask import Blueprint, abort, jsonify, request

bp = Blueprint("smartlib", __name__)
MAX_BODY = 4096


def _from_page():
    from urllib.parse import urlsplit
    o = request.headers.get("Origin")
    if (o and urlsplit(o).hostname not in ("localhost", "127.0.0.1", "::1")) or request.headers.get("X-Studio") != "1":
        abort(403)


def _body():
    if (request.content_length or 0) > MAX_BODY:
        return None
    raw = request.get_data(cache=False, as_text=False)[:MAX_BODY + 1]
    if len(raw) > MAX_BODY:
        return None
    try:
        d = json.loads(raw.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return None
    return d if isinstance(d, dict) else None


def _last_niche():
    """the niche the member's newest request named (the form's field starts with it)"""
    from studio import smartlib as SL
    best, at = "", -1.0
    try:
        names = os.listdir(SL.PROJ)
    except OSError:
        return ""
    for d in names:
        p = os.path.join(SL.PROJ, d, "job.json")
        try:
            t = os.path.getmtime(p)
        except OSError:
            continue
        if t <= at:
            continue
        try:
            with open(p, encoding="utf-8") as fh:
                o = (json.load(fh) or {}).get("options") or {}
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(o, dict) and str(o.get("niche") or "").strip():
            best, at = " ".join(str(o["niche"]).split())[:SL.NICHE_MAX], t
    return best


def _view():
    from studio import smartlib as SL
    s = SL.summary()
    s["last_niche"] = _last_niche()
    return s


@bp.get("/api/smartlib")
def summary():
    return jsonify(_view())


@bp.get("/api/smartlib/lock")
def lock():
    from studio import smartlib as SL
    q = lambda k, n: " ".join(str(request.args.get(k) or "").split())[:n]   # noqa: E731
    opts = {"niche": q("niche", SL.NICHE_MAX), "channel": q("channel", 40), "style": q("style", 80)}
    job = {"options": {k: v for k, v in opts.items() if v}}
    st = SL.lock_status(job=job)
    never = _never(opts["style"], job)
    return jsonify(niche=st["niche"], label=st["label"] if st["niche"] else "", count=st["count"], need=st["need"],
                   unlocked=st["unlocked"], released=SL.unlocked(), open=bool(st.get("open")), never=never,
                   reuse=bool(not never and SL.settings().get("smart_reuse") is not False))


def _never(style, job):
    """a request of this style never reuses clips - its licence mode (studio.smartlib.reuse_forbidden: a gta_* style, a no-reuse
    request) or a catalog style built on the work itself (studio.commentary.STYLES: the movie / comic / game explainers + the GTA 6
    Farm's packs; a commentary video's footage is the work - never another video's clip)"""
    from studio import smartlib as SL
    try:
        if SL.reuse_forbidden({}, job):
            return True
    except Exception:                                   # noqa: BLE001 - only the form's line
        pass
    try:
        from studio import commentary as CM
        return str(style or "") in CM.STYLES
    except Exception:                                   # noqa: BLE001
        return False


@bp.post("/api/smartlib/settings")
def settings():
    _from_page()
    d = _body()
    if d is None:
        return jsonify(error="bad"), 400
    from studio import smartlib as SL
    keys = [k for k in ("smart_reuse", "reuse_days", "cap_gb", "share", "share_shapes", "consent") if k in d]
    if not keys:
        return jsonify(error="bad"), 400
    try:
        for k in keys:
            v = d[k]
            if k in ("smart_reuse", "share", "share_shapes") and not isinstance(v, bool):
                raise ValueError(f"{k} is true or false")
            if k == "reuse_days" and (isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v)):
                raise ValueError("reuse_days is a whole number")
            if k == "cap_gb" and not (v == "auto" or v is None or (isinstance(v, (int, float)) and not isinstance(v, bool))):
                raise ValueError("cap_gb is a number or auto")
            if k == "consent":
                from studio import communitylib as CL
                if v not in ("keep", "off") or not CL.active():
                    raise ValueError("consent is keep or off, while the community library is on")
        for k in keys:                                  # (each checked first: a bad one changes nothing)
            if k == "consent":                          # (the community library's one-time choice: told_at - re-review 4)
                from studio import communitylib as CL
                CL.consent(d[k] == "keep")
                continue
            SL.set_setting(k, d[k] if k != "reuse_days" else int(d[k]))
        if "cap_gb" in keys:
            SL.trim(say=lambda m: None)                 # (a lower cap gives its oldest files back now - the rows stay)
    except (ValueError, TypeError) as e:
        return jsonify(error="bad", why=str(e)), 400
    except SL.Busy:
        return jsonify(error="busy"), 409
    return jsonify(_view())


@bp.post("/api/smartlib/niche")
def niche():
    _from_page()
    d = _body()
    if d is None:
        return jsonify(error="bad"), 400
    from studio import smartlib as SL
    name = " ".join(str(d.get("niche") or "").split())[:SL.NICHE_MAX]
    if not name or not re.search(r"[^\W_]", name):
        return jsonify(error="bad"), 400
    if d.get("unnamed") is True:
        slugs = [s for s, _ in SL.unnamed()]
    elif isinstance(d.get("slugs"), list):
        mine = {s for s, _job, _fin in SL.finished_videos()}
        slugs = [str(s) for s in d["slugs"][:500] if str(s) in mine]
    else:
        return jsonify(error="bad"), 400
    try:
        named = SL.set_niche(slugs, name)
    except ValueError:
        return jsonify(error="bad"), 400
    except SL.Busy:
        return jsonify(error="busy"), 409
    return jsonify(named=named, **_view())
