# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""MY SHORT STYLES (Shorts Studio): a competitor's short FORMAT broken down once, saved, and replayed on any new topic with one click.

The first time, a "My competitor's format" request (format "competitor") brings a reference short: Claude breaks it down
(`studio.shorts reverse` -> reverse.md + format.json, `studio.soundreap` -> sound_map.json), picks the engine and makes the member's
short. The page's "Save this format as my short style" tick (on by default) stores options.save_style = the name; when the short is
delivered Claude runs
  python -m app.shorts_req save-style <slug> [--name "..."] [--from <slug>_N] [--notes "..."] [--engine E]
which keeps what makes the FORMAT - never the competitor's footage, voice or words - in user_styles/<id>/ (git-ignored, this PC only):
  request.json     the Video Reaper store's record (studio/user_styles.py: ids never clash with the member's other styles):
                   {id, name, niche "Shorts", format "shortstyle", status "ready", "shortstyle": {engine, seconds, from_slug, uses, ...}}
  shortstyle.json  the recipe (v1, below): engine, length, pace, story structure (beat tags + timing + word counts - NO text), edit
                   rhythm, the shorts.json look keys (or the 3D scene.json style keys), device kinds + the beat they sit on, the sound
  STYLE.md         the same in plain words + Claude's format notes (hook mechanics, captions, pace, ending)
  sound_map.json   soundreap's timing map of their sound design (a copy - never their audio files)
  poster.jpg / preview.mp4   a frame / a 10 s muted clip of the MEMBER'S OWN short made in this style (only when no short exists: a
                   frame of the reference, request.json "preview_src": "reference" - shown on this PC only)
  ref/             PRIVATE copies for a later re-breakdown (reverse.md with their words, competitor.info.json, the reference video):
                   never footage, never shown on the page, never shipped (studio/addons.py export_style skips ref/)
Saving twice: a request already saved as a style refreshes THAT style (no second card of the same name); `--update <id>` from a
request made FROM the style (no breakdown of its own) keeps the format (beat map, their pace / rhythm / length / sound map, source) and
refreshes only our own short's parts (poster, look keys, devices, our sound). `add` repeats the SAVE THIS FORMAT reminder and `done`
saves a ticked format by itself when Claude skipped save-style (a failure is printed and shown on the page: "not saved yet").
Reuse: Shorts Studio step 1 "My short styles" (GET /api/shorts/styles) -> POST /api/shorts format "competitor" + short_style=<id> and
NO upload; the recipe is COPIED into projects/<slug>/style.json (+ style_sound_map.json) at once, so a style deleted while a short is
still being made never breaks it (load() falls back to that copy; Autopilot runs carry their own copy; an Autopilot set to a deleted
style pauses with the reason before it uses an idea). The Delete confirm names the requests / Autopilot that use the style (users()).
`app.shorts_req show` prints the SAVED STYLE block (do not re-run reverse; replay this recipe on the member's topic);
`app.shorts_req length` takes the style's measured length (the member's own number wins); `studio.shorts auto <slug>` and
`app.shorts_req apply-style <slug>_N` write the recipe into the short's shorts.json (after `new`) / scene.json.
Autopilot Shorts: format "style:<id>" (studio/autopilot.py) - the script follows the beat map, the project carries style.json.
These styles never show in the Style catalog, Head Cast, the Podcast Reaper clip styles or Stickman looks (no theme.py / CLIP /
HEADCAST / theme.json; studio.user_styles.entries skips format "shortstyle").

shortstyle.json v1:
 {"v": 1, "id", "name", "engine": "commentary|curio|textcomm|fact|topn|replay|<other shorts.json format>|3d|stickman",
  "shorts_format", "shorts_style": null|"curio", "voiced": true,
  "length": {"seconds", "source", "theirs_s"}, "pace": {"wps_theirs", "wps_ours", "words_theirs", "words_ours"},
  "structure": {"beats": [{"tag", "a", "b" (shares 0-1 of the runtime), "s" (their seconds), "words"}], "hook_s", "turn_pct",
                "payoff_pct", "vo_end_pct", "ending": "question|payoff"},
  "rhythm": {"shot_s_theirs", "cuts_theirs", "shot_s_ours", "shots_ours"},
  "recipe": {shorts.json look keys}, "scene": {3D / stickman style keys}, "devices": [{"type", "n", "beat"}],
  "sound": {"map": "sound_map.json"|null, "cues", "kinds": {kind: n}, "on_cut", "per_10s"},
  "rules": "<the member's rules of that request>", "notes": "<Claude's format notes>", "voice", "language",
  "source": {"request", "title", "short", "ref_url", "channel_url"} (private: never in a video), "made_with": [...], "created"}
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, glob, io, json, os, re, shutil, subprocess, sys, time

from app import reqtool as R
from studio import user_styles as U

FMT = "shortstyle"
# shorts.json keys that make a LOOK and replay on any topic (studio/shorts.py docstring); topic-bound keys (topic, title, shots,
# devices' positions, emph, drop, pre, subs, payoff, music_stop, flash_open frames) are never kept
RECIPE_KEYS = ("format", "style", "caption", "caption_opts", "color_rule", "layout", "box", "bg", "fps", "end_pad", "zoom", "still_zoom",
               "punch", "auto_punch", "hook_pick", "opener", "cut_fx", "cut_every", "grade", "loop", "duck", "music", "music_db", "bpm",
               "beats", "snap_beats", "sfx", "sfx_vol", "hold", "end_on_word", "watermark", "watermark_opacity", "watermark_y",
               "fit_rules", "end_check", "devices_max", "device_gap")
SCENE_KEYS = ("captions", "grade", "motionBlur", "end_pad", "dof", "accent", "theme", "aspect")      # 3D / stickman scene.json style keys
ENGINE_NAMES = {"commentary": "Commentary on a viral clip", "curio": "Curiosity explainer", "textcomm": "Text commentary (no voice)",
                "fact": "Fact short", "topn": "Top-N countdown", "replay": "Replay breakdown", "montage": "Music montage",
                "duel": "Silent duel", "twoacts": "Silent two acts", "beatcut": "Beat cut", "choice": "Choice game",
                "3d": "3D explainer", "stickman": "Stickman"}
SCRIPT_FMT = {"commentary": "commentary", "curio": "commentary", "textcomm": "silent", "fact": "fact", "topn": "list", "replay": "story",
              "montage": "silent", "duel": "silent", "twoacts": "silent", "beatcut": "silent", "choice": "silent", "3d": "3d",
              "stickman": "stickman"}                                        # engine -> Script Reaper / studio.shortslint format
SAVE_TAG = "Save this format as my short style"


def _jl(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8-sig"))
    except (OSError, ValueError):
        return d


def _w(p, d):
    _wt(p, json.dumps(d, indent=1, ensure_ascii=False))


def _wt(p, text):
    """write a text file whole or not at all (the text is built BEFORE the file is touched: a failure never empties it)"""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, p)


def _proj(*a):
    return os.path.join(R.PROJ, *a)


def _dir(sid, *a):
    """the style's own folder (user_styles/<id>/ only: never the shipped pack or an add-on)"""
    return os.path.join(U.DIR, sid, *a)


def _rdir(sid, *a):
    """READ-ONLY lookups: the style's own folder, else the shipped pack copy (library/style_pack/<id>/: the Instagram styles ig_*,
    request.json "pack": true + "group": "instagram"). Writes / renames / deletes always use _dir() and refuse a pack-only style."""
    mine = _dir(sid, *a)
    return mine if os.path.exists(mine) else os.path.join(U.PACK, sid, *a)


def is_pack(sid):
    """a shipped pack style the member has no own copy of (no rename / delete: `git pull` would bring it back)"""
    return not os.path.isdir(_dir(sid)) and os.path.isdir(os.path.join(U.PACK, sid))


def is_style(r):
    return isinstance(r, dict) and (r.get("format") == FMT or isinstance(r.get(FMT), dict))


def _safe_id(sid):
    return bool(sid) and bool(re.fullmatch(r"[a-z0-9_]{1,40}", str(sid)))


def _read(sid):
    if not _safe_id(sid):
        return None
    r = _jl(_rdir(sid, "request.json"))
    return r if is_style(r) else None


def _md_notes(sid):
    """Claude's "## Format notes (Claude)" in STYLE.md (written there by hand after save-style), '' while it is the placeholder"""
    try:
        m = re.search(r"## Format notes \(Claude\)\n(.*)", open(_rdir(sid, "STYLE.md"), encoding="utf-8").read(), re.S)
    except OSError:
        return ""
    t = m.group(1).strip() if m else ""
    return "" if t.startswith("(not written yet") else t


def get(sid):
    """(request.json, shortstyle.json) of a READY saved short style, else (None, None); notes Claude wrote into STYLE.md count"""
    r = _read(sid)
    if not r or r.get("status") != "ready":
        return None, None
    rec = _jl(_rdir(sid, "shortstyle.json"))
    if not isinstance(rec, dict):
        return None, None
    if not rec.get("notes"):
        rec["notes"] = _md_notes(sid)
    return r, rec


COPY = "style.json"                 # the recipe kept WITH a request / short (projects/<slug>/style.json): it survives a delete
COPY_SOUND = "style_sound_map.json"  # the style's sound_map.json copied beside it


def copy_of(sid):
    """a ready style's recipe as a self-contained copy (name + saved date inside), else None"""
    r, rec = get(sid)
    if not rec:
        return None
    return dict(rec, id=sid, name=r.get("name") or rec.get("name"), saved=r.get("created") or rec.get("created"), copied=time.time())


def keep_copy(slug, sid=None, rec=None):
    """projects/<slug>/style.json (+ style_sound_map.json): the recipe goes WITH the request when it is sent, so deleting the style
    later never breaks a short that is still being made (POST /api/shorts, Autopilot). Returns the copy or None."""
    rec = rec or (copy_of(sid) if sid else None)
    if not rec or not slug:
        return None
    _w(_proj(slug, COPY), rec)
    sm = _dir(rec.get("id") or sid or "-", "sound_map.json")
    if _safe_id(rec.get("id")) and os.path.isfile(sm):
        shutil.copy2(sm, _proj(slug, COPY_SOUND))
    return rec


def _copy_for(sid, slug):
    """the copy of style <sid> kept with this request / short: projects/<slug>/style.json, its request's or its <slug>_N's
    -> (recipe, the folder it is in) or (None, None)"""
    if not slug or not sid:
        return None, None
    slug = str(slug).replace("\\", "/").strip("/").removeprefix("projects/")
    base = re.sub(r"_\d+$", "", slug) if re.search(r"_\d+$", slug) else slug
    for c in dict.fromkeys([slug, base] + [os.path.basename(d) for d in _subs(base)]):
        rec = _jl(_proj(c, COPY))
        if isinstance(rec, dict) and rec.get("id") == sid and rec.get("v"):
            return rec, c
    return None, None


def load(sid, slug=None):
    """(request-like dict, recipe, copy folder or None): the saved style - or, when it was deleted (or broken) after the request was
    sent, the copy kept with that request. (None, None, None) when neither exists."""
    r, rec = get(sid)
    if rec:
        return r, rec, None
    c, where = _copy_for(sid, slug)
    if c:
        return {"id": sid, "name": c.get("name") or sid, "status": "ready", "created": c.get("saved") or c.get("created")}, c, where
    return None, None, None


def problem(sid, slug=None, name=None):
    """None when the saved style can be used (or this request kept its own copy of it), else what to tell the member (plain words,
    the style's NAME - name = the one the request / Autopilot stored, for a style that is gone)"""
    if not sid:
        return "No saved style was picked"
    if load(sid, slug)[1]:
        return None
    r = _read(sid)
    nm = (r or {}).get("name") or name or sid
    if not r:
        return (f"Your saved short style '{nm}' is not on this PC any more (it was deleted). Pick another one in Shorts Studio "
                "step 1, or save a new one from a competitor's short (My competitor's format).")
    if r.get("status") != "ready":
        return f"Your saved short style '{nm}' is not ready yet."
    return (f"Your saved short style '{nm}' is broken (shortstyle.json is missing). Save it again from the "
            "competitor request (python -m app.shorts_req save-style <slug>).")


def users(sid):
    """who still needs style <sid>: Shorts / Stickman requests waiting or running in it (they finish on their own copy) and an
    Autopilot set to it (it pauses after a delete) -> {"requests": [{slug, title, status}], "autopilot": bool, "autopilot_runs": n}"""
    reqs = []
    for p in glob.glob(_proj("*", "job.json")):
        j = _jl(p)
        if isinstance(j, dict) and j.get("kind") in ("shorts", "stickman") and (j.get("options") or {}).get("short_style") == sid \
                and j.get("status") in ("waiting", "running", "downloading"):
            reqs.append({"slug": j.get("slug"), "title": j.get("title"), "status": j.get("status")})
    ap, runs = False, 0
    try:
        from studio import autopilot as AP
        st = AP.state()
        ap = st.get("kind") == "shorts" and st.get("short_format") == f"style:{sid}" and bool(st.get("channel"))
        runs = sum(1 for x in AP.runs() if x.get("short_format") == f"style:{sid}" and x.get("stage") in AP.ACTIVE)
    except Exception:
        pass
    return {"requests": sorted(reqs, key=lambda x: x["slug"] or ""), "autopilot": ap, "autopilot_runs": runs}


def live_names(o):
    """My videos: the CURRENT names of the styles a request points to (a rename shows at once) -> {"saved": name | False (deleted) |
    None (none), "made_from": name | False | None}"""
    out = {}
    for k, key in (("saved", "saved_style"), ("made_from", "short_style")):
        sid = (o or {}).get(key)
        r = _read(sid) if sid else None
        out[k] = None if not sid else ((r.get("name") or sid) if r else False)
    return out


def requests():
    """every saved short style's request.json (newest first), ready or not"""
    return [r for r in U.requests() if is_style(r) and (os.path.isdir(_dir(r.get("id") or "-")) or (r.get("pack") and is_pack(r.get("id") or "-")))]


def _media(sid, f):
    p = _rdir(sid, f)
    return f"/user_styles/{sid}/{f}?v={int(os.path.getmtime(p))}" if os.path.exists(p) else None


def card(r, rec=None):
    rec = rec or _jl(_rdir(r["id"], "shortstyle.json"), {}) or {}
    ss = r.get(FMT) or {}
    eng = rec.get("engine") or ss.get("engine") or "commentary"
    secs = (rec.get("length") or {}).get("seconds") or ss.get("seconds")
    beats = ((rec.get("structure") or {}).get("beats") or [])
    return {"id": r["id"], "name": r.get("name") or r["id"], "engine": eng, "engine_name": ENGINE_NAMES.get(eng, eng),
            "seconds": secs, "voiced": rec.get("voiced", True), "beats": len(beats), "ready": r.get("status") == "ready",
            "created": r.get("created"), "updated": r.get("updated"), "made_from": (rec.get("source") or {}).get("title") or ss.get("from_title"),
            "from_slug": ss.get("from_slug"), "uses": ss.get("uses", 0), "last_used": ss.get("last_used"),
            "poster": _media(r["id"], "poster.jpg"), "preview": _media(r["id"], "preview.mp4"),
            "preview_src": r.get("preview_src") or "own", "summary": summary(rec),
            "pack": is_pack(r["id"]), "group": r.get("group")}


def cards():
    return [card(r) for r in requests() if r.get("status") == "ready"]


def unsaved(j):
    """a FINISHED competitor request whose ticked "Save this format" never became a style (Claude skipped save-style and the
    automatic save at `done` failed) -> True"""
    o = (j or {}).get("options") or {}
    return (j or {}).get("kind") == "shorts" and o.get("format") == "competitor" and bool(o.get("save_style")) and not o.get("short_style") \
        and (j or {}).get("status") == "done" and not o.get("saved_style")


def learning():
    """competitor requests that will be saved as a style when Claude finishes them (the page shows them as 'being learned' cards),
    + finished ones whose format was NOT saved (status "not_saved": "ask Claude: save-style <slug>")"""
    out = []
    for p in glob.glob(_proj("*", "job.json")):
        j = _jl(p)
        if not isinstance(j, dict) or j.get("kind") != "shorts":
            continue
        o = j.get("options") or {}
        if unsaved(j):
            out.append({"slug": j.get("slug"), "name": o["save_style"], "status": "not_saved", "pct": 100, "created": j.get("created"),
                        "detail": f"not saved yet - ask Claude: save-style {j.get('slug')}", "why": o.get("save_style_error")})
            continue
        if o.get("format") != "competitor" or not o.get("save_style") or o.get("saved_style") or j.get("status") not in ("waiting", "running"):
            continue
        st = j.get("stages") or {}
        pct = int(100 * sum(1 for s in st.values() if s.get("status") == "done") / max(1, len(st)))
        out.append({"slug": j.get("slug"), "name": o["save_style"], "status": j.get("status"), "pct": pct, "created": j.get("created"),
                    "detail": "waiting for Claude" if j.get("status") == "waiting" else (st.get(j.get("stage")) or {}).get("label") or "in the making"})
    return sorted(out, key=lambda x: -(x.get("created") or 0))


_FILLER = set("""the a an same format style but in my own words for like this that these one channel channels please make it its about on of
with and video videos short shorts competitor competitors copy just i want me we our your to do as from same exact exactly new way kind
type similar version""".split())


def guess_name(idea="", ref_link=None):
    """a default name from the member's idea ("the same format, but about Roman history" -> "Roman History format")"""
    ws = [w for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9'&-]*", str(idea or "")) if w.lower() not in _FILLER][:3]
    return ((" ".join(w[:1].upper() + w[1:] for w in ws) + " format")[:40]) if ws else "My short style"


# ------------------------------------------------------------------ reading a finished competitor request
def parse_reverse(text):
    """an older request's reverse.md (no format.json yet) -> the same numbers WITHOUT their sentences"""
    out = {"voiced": "## NO VOICE-OVER" not in text}
    m = re.search(r"## Their edit rhythm \((\d+) cuts in (\d+) s = a new shot every ([\d.]+) s\)", text)
    if m:
        out.update(cuts=int(m.group(1)), duration=float(m.group(2)), shot_s=float(m.group(3)))
    m = re.search(r"## Their story structure \((\d+) words, ([\d.]+) words/s, ([\d.]+) s\)", text)
    if m:
        out.update(words=int(m.group(1)), wps=float(m.group(2)), vo_s=float(m.group(3)))
    out["beats"] = [{"tag": t.strip().split(" ")[0].upper(), "a": float(a), "b": float(b), "words": len(txt.split())}
                    for a, b, t, txt in re.findall(r"^-\s+([\d.]+)-\s*([\d.]+) s\s+\*\*([^*]+)\*\*:\s*(.*)$", text, re.M)]
    m = re.search(r"## Length[^\n]*\n\*\*(\d+) s\*\* = (.+?)\. `voice`", text, re.S)
    if m:
        out["target"] = {"seconds": int(m.group(1)), "source": m.group(2).strip()}
    m = re.search(r"^Competitor: .*? - (https?://\S+) \(PRIVATE", text, re.M)
    if m:
        out["ref_url"] = m.group(1)
    return out


def _probe(p):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                    capture_output=True, text=True, timeout=60).stdout.strip() or 0)
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0.0


def _subs(slug):
    return sorted((d for d in glob.glob(_proj(slug + "_*")) if os.path.isdir(d) and re.fullmatch(re.escape(slug) + r"_\d+", os.path.basename(d))),
                  key=lambda d: int(d.rsplit("_", 1)[1]))


def _pick_sub(slug, j):
    """the sub-project of the delivered short (the first video's folder, else <slug>_1 .., else the request folder itself)"""
    cands = []
    for v in (j.get("videos") or []) + [j.get("video") or ""]:
        top = str(v).replace("\\", "/").split("/")[0]
        if top:
            cands.append(top)
    cands += [os.path.basename(d) for d in _subs(slug)] + [slug]
    for c in dict.fromkeys(cands):
        if os.path.exists(_proj(c, "shorts.json")) or os.path.exists(_proj(c, "scene.json")):
            return c
    return None


def _engine_of(sub):
    sc = _jl(_proj(sub, "scene.json"))
    if isinstance(sc, dict) and not os.path.exists(_proj(sub, "shorts.json")):
        return "3d" if (sc.get("actors") or sc.get("cams") or sc.get("acts")) else "stickman"
    sj = _jl(_proj(sub, "shorts.json"), {}) or {}
    if sj.get("style") == "curio":
        return "curio"
    return sj.get("format") or "commentary"


def _own_short(sub, j=None):
    for v in (j or {}).get("videos") or []:
        if str(v).replace("\\", "/").startswith(sub + "/") and os.path.isfile(_proj(v)):
            return _proj(v)
    for f in ("short_sd.mp4", "short.mp4", "video_sd.mp4", "video.mp4"):
        if os.path.isfile(_proj(sub, "out", f)):
            return _proj(sub, "out", f)
    return None


def _word_times(sub):
    wj = _jl(_proj(sub, "words.json"), {}) or {}
    ws = wj.get("words") if isinstance(wj, dict) else wj
    return [w for w in (ws or []) if isinstance(w, dict) and "s" in w]


def _at_time(at, words):
    """a shorts.json "t" / "at" (a number, "word", "word#2", "word+0.3") -> seconds, or None"""
    if isinstance(at, (int, float)):
        return float(at)
    m = re.match(r"^\s*([^#+\-]+?)(?:#(\d+))?\s*([+-][\d.]+)?\s*$", str(at or ""))
    if not m:
        return None
    key, n, off = re.sub(r"[^\w']", "", m.group(1).lower()), int(m.group(2) or 1), float(m.group(3) or 0)
    hits = [w for w in words if re.sub(r"[^\w']", "", str(w.get("w", "")).lower()) == key]
    return hits[n - 1]["s"] + off if len(hits) >= n else None


def _beat_at(share, beats):
    """the beat a moment (share of the runtime) sits in, else the nearest one"""
    if not beats:
        return None
    return min(beats, key=lambda b: 0 if b["a"] <= share <= b["b"] else min(abs(share - b["a"]), abs(share - b["b"])))["tag"]


def _sound_kinds(sub):
    """our own sound design of the delivered short (sound/cues.json: library files we chose) -> kinds + on-cut share"""
    cj = _jl(_proj(sub, "sound", "cues.json"), {}) or {}
    cues = cj.get("cues") if isinstance(cj, dict) else None
    if not cues:
        return {}
    kinds = {}
    for c in cues:
        k = re.split(r"[-_]", os.path.basename(str(c.get("file") or "sfx")))[0].lower() or "sfx"
        kinds[k] = kinds.get(k, 0) + 1
    cuts = _jl(_proj(sub, "sound", "cuts.json"), []) or []
    on = sum(1 for c in cues if any(abs(float(c.get("t") or 0) - float(x)) <= 0.12 for x in cuts if isinstance(x, (int, float))))
    return {"cues": len(cues), "kinds": dict(sorted(kinds.items(), key=lambda kv: -kv[1])), "on_cut": round(on / len(cues), 2)}


def _sound_map(sub, slug):
    for p in (_proj(sub, "soundreap", "sound_map.json"), _proj(sub, "ref", "soundreap", "sound_map.json"),
              _proj(slug, "soundreap", "sound_map.json"), _proj(slug, "ref", "soundreap", "sound_map.json")):
        if os.path.isfile(p):
            return p
    sc = _jl(_proj(sub, "scene.json"), {}) or {}
    st = ((sc.get("sound") or {}) if isinstance(sc.get("sound"), dict) else {}).get("style")
    if st and os.path.isfile(_proj(sub, st)):
        return _proj(sub, st)
    return None


def _clean_recipe(sj):
    rec = {k: sj[k] for k in RECIPE_KEYS if k in sj}
    m = rec.get("music")
    if m not in (None, "auto", "gen") and not str(m).replace("\\", "/").startswith("library/music/"):
        rec["music"] = "auto"                                 # a track inside the project / theirs is never kept: our own bed
    return rec


def _scene_style(sc):
    out = {k: sc[k] for k in SCENE_KEYS if k in sc}
    w = sc.get("world") if isinstance(sc.get("world"), dict) else {}
    if w.get("preset"):                                       # the grid studio and its colours = a look; sky / ground textures = topic
        out["world"] = {k: v for k, v in w.items() if k not in ("sky", "ground", "strips")}
    v = sc.get("voice") if isinstance(sc.get("voice"), dict) else {}
    pace = {k: v[k] for k in ("rate", "speed", "max_pause") if k in v}
    if pace:
        out["voice_pace"] = pace
    cams = sc.get("cams") or []
    out["whips"] = sum(1 for c in cams if isinstance(c, dict) and c.get("whip"))
    out["camera_keys"] = len(cams)
    fx = {}
    for f in sc.get("fx") or []:
        if isinstance(f, dict) and f.get("type"):
            fx[f["type"]] = fx.get(f["type"], 0) + 1
    if fx:
        out["fx_kinds"] = fx
    return out


def _measured_src(s):
    """a length source that is a real measurement (not the member's own number, not a saved style's length replayed)"""
    s = str(s or "")
    return "member" not in s and not s.startswith("your saved style")


def _refresh(old, new, slug, sub):
    """save-style --update from a request with NO breakdown of its own (made FROM a saved style, or no reverse ran): keep the FORMAT
    (beat map, their pace / rhythm / length, their sound map, the source) and refresh only what comes from our own short"""
    out = dict(old)
    for k in ("engine", "shorts_format", "shorts_style", "recipe", "scene", "devices", "voice", "language"):
        if k in new and (new[k] not in (None, "") or k in ("recipe", "scene", "devices")):
            out[k] = new[k]
    pc, rh, ln, sd = (dict(old.get(k) or {}) for k in ("pace", "rhythm", "length", "sound"))
    for d, src, keys in ((pc, new.get("pace") or {}, ("wps_ours", "words_ours")), (rh, new.get("rhythm") or {}, ("shot_s_ours", "shots_ours")),
                         (ln, new.get("length") or {}, ("ours_s",))):
        d.update({k: src[k] for k in keys if src.get(k)})
    ns = new.get("sound") or {}
    if ns.get("cues"):                                        # our own cue kinds; THEIR density / map stay as saved
        sd.update({k: ns[k] for k in ("cues", "kinds", "on_cut", "per_10s") if k in ns})
    if ns.get("map") and not sd.get("map"):
        sd.update({k: ns[k] for k in ("map", "theirs_per_10s", "theirs_on_cut", "music") if k in ns})
    out.update(pace=pc, rhythm=rh, length=ln, sound=sd, rules=new.get("rules") or old.get("rules") or "",
               notes=new.get("notes") or old.get("notes") or "",
               made_with=list(dict.fromkeys((old.get("made_with") or []) + (new.get("made_with") or []))),
               source=dict(old.get("source") or {}, refreshed_from={"request": slug, "short": sub, "at": time.time()}))
    return out


def build_recipe(slug, sub=None, engine=None, notes=None, prev=None):
    """a finished competitor request -> (recipe, files to copy {name: path}, private ref/ copies {name: path}, the member's own short
    or None, job.json, the sub-project). The recipe holds NO words of the competitor: beats = tag + timing + word count only.
    prev = the style's current recipe (save-style --update): a request with no breakdown of its own (made FROM a style) refreshes
    only our own short's parts and keeps prev's format (_refresh)"""
    j = _jl(_proj(slug, "job.json"), {}) or {}
    o = j.get("options") or {}
    sub = sub or _pick_sub(slug, j)
    if not sub:
        raise SystemExit(f"no finished short found for {slug}: projects/{slug}_1/shorts.json (or scene.json) is missing - make the short first")
    eng = engine or _engine_of(sub)
    fm = _jl(_proj(sub, "format.json")) or _jl(_proj(slug, "format.json"))
    rmd = next((p for p in (_proj(sub, "reverse.md"), _proj(slug, "reverse.md")) if os.path.isfile(p)), None)
    if not isinstance(fm, dict):
        fm = parse_reverse(open(rmd, encoding="utf-8").read()) if rmd else {}
    merge = isinstance(prev, dict) and bool(prev) and (bool(o.get("short_style")) or not (fm.get("beats") or fm.get("duration") or fm.get("wps")))
    if merge:                                                 # no breakdown here: the style's own beat map places our devices
        fm, rmd = {}, None
    words = _word_times(sub)
    sj = _jl(_proj(sub, "shorts.json"), {}) or {}
    sc = _jl(_proj(sub, "scene.json"), {}) or {}
    own = _own_short(sub, j)
    dur_ours = _probe(own) if own else 0.0
    if not dur_ours and words:
        dur_ours = float(words[-1]["e"]) + float(sj.get("end_pad") or 0.3)
    dur_theirs = float(fm.get("duration") or 0) or float(fm.get("vo_s") or 0)
    base = dur_theirs or dur_ours or 1.0
    beats = [dict(b) for b in ((prev.get("structure") or {}).get("beats") or [])] if merge else []
    for b in fm.get("beats") or []:
        a, e = float(b.get("a") or 0), float(b.get("b") or 0)
        beats.append({"tag": str(b.get("tag") or "BEAT").split(" ")[0].upper(), "a": round(min(1, a / base), 3), "b": round(min(1, e / base), 3),
                      "s": [round(a, 1), round(e, 1)], "words": int(b.get("words") or 0)})
    first = lambda tag: next((x["a"] for x in beats if x["tag"] == tag), None)
    last_txt = " ".join(w["w"] for w in words[-8:]) if words else str(o.get("script") or "")
    ending = ("question" if (beats and beats[-1]["tag"].startswith("QUESTION")) or last_txt.strip().endswith("?") else "payoff")
    structure = {"beats": beats, "hook_s": beats[0]["s"][1] if beats else None, "turn_pct": first("TURN"), "payoff_pct": first("PAYOFF"),
                 "vo_end_pct": round(min(1, float(fm.get("vo_s") or 0) / base), 2) if fm.get("vo_s") and dur_theirs else None,
                 "ending": ending}
    shots = sj.get("shots") or []
    devices = {}
    for d in sj.get("devices") or []:
        if not isinstance(d, dict) or not d.get("type") or d["type"] == "blurbox":
            continue
        t = _at_time(d.get("at", d.get("t")), words)
        beat = _beat_at(t / dur_ours, beats) if (t is not None and dur_ours and beats) else None
        k = (d["type"], beat)
        devices[k] = devices.get(k, 0) + 1
    L = _jl(_proj(slug, "length.json"), {}) or {}
    tgt = fm.get("target") or {}
    sec_src = None
    if L.get("seconds") and _measured_src(L.get("source")):
        sec_src = (float(L["seconds"]), L.get("source") or "measured for the first short")
    elif tgt.get("seconds"):
        sec_src = (float(tgt["seconds"]), tgt.get("source") or "the competitor channel's outlier shorts")
    elif sj.get("target_s") and _measured_src(sj.get("target_from")):
        sec_src = (float(sj["target_s"]), sj.get("target_from") or "measured")
    elif dur_theirs:
        sec_src = (round(dur_theirs), "the reference short's own length")
    elif dur_ours:
        sec_src = (round(dur_ours), "the first short made in this style")
    wps_ours = round(len(words) / max(0.5, float(words[-1]["e"]) - float(words[0]["s"])), 2) if len(words) > 3 else None
    smap = _sound_map(sub, slug)
    snd = dict(_sound_kinds(sub), map="sound_map.json" if smap else None)
    if snd.get("cues") and dur_ours:
        snd["per_10s"] = round(10 * snd["cues"] / dur_ours, 1)
    if smap:
        m = _jl(smap, {}) or {}
        ev = m.get("events") or []
        if ev and m.get("duration"):
            snd["theirs_per_10s"] = round(10 * len(ev) / float(m["duration"]), 1)
            snd["theirs_on_cut"] = round(sum(1 for e in ev if e.get("on_cut")) / len(ev), 2)
        if isinstance(m.get("music"), dict):
            snd["music"] = {k: m["music"].get(k) for k in ("tempo", "db_under_voice") if k in m["music"]}
    info = _jl(_proj(sub, "ref", "competitor.info.json"), {}) or _jl(_proj(slug, "ref", "competitor.info.json"), {}) or {}
    rec = {"v": 1, "engine": eng, "shorts_format": sj.get("format") if sj else None, "shorts_style": sj.get("style") if sj else None,
           "voiced": bool(fm.get("voiced", True)) and sj.get("format") not in ("textcomm", "montage", "duel", "twoacts", "beatcut", "choice"),
           "length": {"seconds": int(round(sec_src[0])) if sec_src else None, "source": sec_src[1] if sec_src else None,
                      "theirs_s": round(dur_theirs, 1) if dur_theirs else None, "ours_s": round(dur_ours, 1) if dur_ours else None},
           "pace": {"wps_theirs": fm.get("wps"), "wps_ours": wps_ours, "words_theirs": fm.get("words"), "words_ours": len(words) or None},
           "structure": structure,
           "rhythm": {"shot_s_theirs": fm.get("shot_s"), "cuts_theirs": fm.get("cuts"),
                      "shot_s_ours": round(dur_ours / len(shots), 2) if shots and dur_ours else None, "shots_ours": len(shots) or None},
           "recipe": _clean_recipe(sj) if sj else {}, "scene": _scene_style(sc) if sc and not sj else {},
           "devices": [{"type": k[0], "beat": k[1], "n": n} for k, n in devices.items()], "sound": snd,
           "rules": str(o.get("rules") or "").strip(), "notes": (notes or "").strip(), "voice": o.get("voice"), "language": o.get("language"),
           "source": {"request": slug, "title": j.get("title"), "short": sub, "ref_url": o.get("ref_link") or fm.get("ref_url") or info.get("webpage_url"),
                      "channel_url": fm.get("channel_url") or info.get("channel_url"), "ref_kind": "link" if o.get("ref_link") else "upload"},
           "made_with": [os.path.relpath(own, R.PROJ).replace("\\", "/")] if own else []}
    files = {"sound_map.json": smap} if smap else {}
    priv = {}
    if rmd:
        priv["reverse.md"] = rmd
    for base_ in (sub, slug):
        for f in ("competitor.info.json",):
            if os.path.isfile(_proj(base_, "ref", f)) and f not in priv:
                priv[f] = _proj(base_, "ref", f)
        vids = [p for p in glob.glob(_proj(base_, "ref", "*")) if os.path.basename(p).split(".")[0] in ("competitor", "ref")
                and p.lower().endswith((".mp4", ".mov", ".webm", ".mkv")) and os.path.getsize(p) < 300e6]
        if vids and "reference" not in priv:
            priv["reference"] = vids[0]
    if merge:
        rec = _refresh(prev, rec, slug, sub)
    return rec, files, priv, own, j, sub


HABITS = ("whips", "camera_keys", "fx_kinds")           # counts from the first 3D short (habits to copy), not scene.json keys


def _scene_split(sc):
    sc = dict(sc or {})
    hb = {k: sc.pop(k) for k in HABITS if k in sc}
    txt = ", ".join([f"{hb['whips']} whip pans" if "whips" in hb else "", f"{hb['camera_keys']} camera setups" if "camera_keys" in hb else ""]
                    + [f"{k} x{n}" for k, n in (hb.get("fx_kinds") or {}).items()])
    return sc, ", ".join(x for x in txt.split(", ") if x)


def summary(rec):
    """one line for the page card / lists"""
    if not rec:
        return ""
    st = rec.get("structure") or {}
    tags = [b["tag"].title() for b in st.get("beats") or []]
    seq = []
    for t in tags:
        if not seq or seq[-1] != t:
            seq.append(t)
    rcp = rec.get("recipe") or {}
    bits = [" -> ".join(seq[:6]) if seq else None,
            f"{rec['pace']['wps_theirs']} words/s" if (rec.get("pace") or {}).get("wps_theirs") else None,
            f"captions {rcp['caption']}" if rcp.get("caption") else None,
            "ends on a question" if st.get("ending") == "question" else None]
    return " · ".join(b for b in bits if b)


def style_md(name, rec, sid):
    """STYLE.md: the recipe in plain words (no words of the competitor's) + Claude's format notes"""
    st, L, pc, rh, rcp, snd = (rec.get(k) or {} for k in ("structure", "length", "pace", "rhythm", "recipe", "sound"))
    src = rec.get("source") or {}
    out = [f"# My short style: {name}", "",
           f"Saved {time.strftime('%Y-%m-%d', time.localtime(rec.get('created') or time.time()))} from the request \"{src.get('title') or src.get('request')}\" "
           f"(projects/{src.get('request')}), the short projects/{src.get('short')}. Id: {sid}.",
           "A competitor's FORMAT, broken down once: replay it on a new topic. Never their footage, voice or words (their reference stays "
           "private in ref/).", "",
           f"- Engine: {rec.get('engine')} ({ENGINE_NAMES.get(rec.get('engine'), rec.get('engine'))})" + (" - no voice-over" if not rec.get("voiced", True) else ""),
           f"- Length: {L.get('seconds') or '?'} s = {L.get('source') or 'not measured'}" + (f" (their short: {L['theirs_s']} s)" if L.get("theirs_s") else ""),
           f"- Pace: {pc.get('wps_theirs') or '?'} words/s in theirs" + (f", {pc['wps_ours']} in our first short" if pc.get("wps_ours") else "")]
    if rh.get("shot_s_ours") or rh.get("shot_s_theirs"):
        out.append(f"- Edit rhythm: a new shot every {rh.get('shot_s_ours') or '?'} s in ours" + (f" (theirs {rh['shot_s_theirs']} s, {rh.get('cuts_theirs')} cuts)" if rh.get("shot_s_theirs") else ""))
    if st.get("beats"):
        out += ["", "## Story structure (their beat map: share of the runtime + word counts, no words kept)"]
        out += [f"- {b['tag']:<9s} {round(100 * b['a']):>3d}-{round(100 * b['b']):>3d} %  (~{b['words']} words)" for b in st["beats"]]
        out.append(f"- Hook ends at {st.get('hook_s')} s; ending: {st.get('ending')}" + (f"; voice stops at {round(100 * st['vo_end_pct'])} % (the clip plays on)" if st.get("vo_end_pct") and st["vo_end_pct"] < 0.9 else ""))
    if rcp:
        out += ["", "## Look (shorts.json keys `apply-style` writes)", "- " + " · ".join(f"{k} {json.dumps(v, ensure_ascii=False)}" for k, v in rcp.items())]
    if rec.get("scene"):
        sk, hb = _scene_split(rec["scene"])
        if sk:
            out += ["", "## Look (scene.json keys `apply-style` merges)", "- " + " · ".join(f"{k} {json.dumps(v, ensure_ascii=False)}" for k, v in sk.items())]
        if hb:
            out += ["", "## Camera / effects habits of the first short", f"- {hb}"]
    if rec.get("devices"):
        out += ["", "## Devices (same kinds at the same beats, on the new topic's details)"]
        out += [f"- {d['type']} x{d['n']}" + (f" on the {d['beat']}" if d.get("beat") else "") for d in rec["devices"]]
    if snd.get("cues") or snd.get("map"):
        out += ["", "## Sound"]
        if snd.get("kinds"):
            out.append("- our first short: " + ", ".join(f"{k} x{n}" for k, n in snd["kinds"].items()) + f" ({snd.get('per_10s', '?')} per 10 s, {round(100 * (snd.get('on_cut') or 0))} % on cuts)")
        if snd.get("map"):
            out.append(f"- their density (sound_map.json, timing only): {snd.get('theirs_per_10s', '?')} effects per 10 s, {round(100 * (snd.get('theirs_on_cut') or 0))} % on cuts")
    if rec.get("rules"):
        out += ["", "## The member's rules saved with it"] + [f"- {ln.strip()}" for ln in rec["rules"].splitlines() if ln.strip()]
    out += ["", "## Format notes (Claude)", rec.get("notes") or "(not written yet: hook mechanics, what is shown / withheld, captions, pace, the turn, the ending - "
            "in plain words, no sentences of theirs)", ""]
    return "\n".join(out)


def _grab(src, out, t):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, t):.2f}", "-i", src, "-frames:v", "1",
                    "-vf", "scale=540:960:force_original_aspect_ratio=increase,crop=540:960", "-q:v", "4", out],
                   capture_output=True, timeout=120)
    return os.path.isfile(out)


def _preview(src, out, secs=10.0):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0", "-t", f"{secs:.1f}", "-i", src,
                    "-vf", "scale=360:640:force_original_aspect_ratio=increase,crop=360:640", "-an", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], capture_output=True, timeout=300)
    return os.path.isfile(out)


def save_from_request(slug, name=None, sub=None, notes=None, engine=None, update=None, media=True):
    """python -m app.shorts_req save-style: a finished competitor request -> user_styles/<id>/ (see the module docstring). Returns the id.
    A request that is already saved as a style refreshes THAT style (no duplicate card) unless --name gives another name; --update of
    a request with no breakdown of its own (made FROM a style) keeps the style's format and refreshes only our own short's parts."""
    jp = _proj(slug, "job.json")
    j = _jl(jp)
    if not isinstance(j, dict) or j.get("kind") != "shorts":
        raise SystemExit(f"projects/{slug} is not a Shorts Studio request")
    o = j.get("options") or {}
    if o.get("short_style") and not update:
        raise SystemExit(f"{slug} was MADE from the saved style '{o.get('short_style_name') or o['short_style']}' - it is already saved, nothing new to keep "
                         f"(a better short in it: save-style {slug} --update {o['short_style']})")
    if o.get("format") != "competitor" and not engine:
        raise SystemExit(f"{slug} is a '{o.get('format')}' request, not 'My competitor's format' - save-style keeps a competitor's format "
                         "(add --engine <engine> to save it anyway)")
    was = _read(o.get("saved_style")) if o.get("saved_style") else None
    if not update and was and (not name or name.strip().lower() == str(was.get("name") or "").strip().lower()):
        update = was["id"]                                    # saved before: refresh that style, never a second card of the same name
        print(f"[style] {slug} is already saved as \"{was.get('name')}\" ({update}) - refreshing that style "
              f"(a separate style needs --name \"<another name>\")")
    if update and not _read(update):
        raise SystemExit(f"no saved short style '{update}' to update")
    prev = _jl(_dir(update, "shortstyle.json")) if update else None
    rec, files, priv, own, j, sub = build_recipe(slug, sub, engine, notes, prev=prev if isinstance(prev, dict) else None)
    refreshed = bool((rec.get("source") or {}).get("refreshed_from")) and isinstance(prev, dict)
    sid = update or U.slug(name or o.get("save_style") or guess_name(o.get("idea"), o.get("ref_link")))
    name = (name or (_read(sid) or {}).get("name") or o.get("save_style") or guess_name(o.get("idea"), o.get("ref_link"))).strip()[:40]
    d = _dir(sid)
    os.makedirs(os.path.join(d, "ref"), exist_ok=True)
    old = _read(sid) or {}
    rec.update(id=sid, name=name, created=old.get("created") or time.time(), updated=time.time())
    for fn, p in files.items():
        shutil.copy2(p, os.path.join(d, fn))
    for fn, p in priv.items():                               # private: a later re-breakdown only, never footage
        dst = os.path.join(d, "ref", ("reference" + os.path.splitext(p)[1].lower()) if fn == "reference" else fn)
        if os.path.abspath(p) != os.path.abspath(dst):
            shutil.copy2(p, dst)
    prev_src = old.get("preview_src") or "own"               # --no-media keeps what the poster on disk really is
    if media:
        if own:
            dur = _probe(own)
            tt = _proj(sub, "out", "thumb_test.jpg")
            pp = os.path.join(d, "poster.jpg")
            if os.path.isfile(pp):
                os.remove(pp)                                 # never keep a reference frame labelled as ours
            if os.path.isfile(tt):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tt, "-vf", "scale=540:960:force_original_aspect_ratio=increase,crop=540:960",
                                "-q:v", "4", pp], capture_output=True, timeout=60)
            if not os.path.isfile(pp):
                _grab(own, pp, min(1.5, dur / 3 if dur else 1.0))
            _preview(own, os.path.join(d, "preview.mp4"), min(10.0, dur or 10.0))
            if os.path.isfile(pp):
                prev_src = "own"
        else:
            ref = next((os.path.join(d, "ref", f) for f in os.listdir(os.path.join(d, "ref")) if f.startswith("reference.")), None)
            if ref and _grab(ref, os.path.join(d, "poster.jpg"), 1.5):
                prev_src = "reference"                       # a frame of THEIR short: this PC's page only, replaced by ours later
    old_notes = _md_notes(sid) if not notes else ""          # an update keeps the notes Claude wrote before
    if old_notes:
        rec["notes"] = old_notes
    _w(os.path.join(d, "shortstyle.json"), rec)
    _wt(os.path.join(d, "STYLE.md"), style_md(name, rec, sid))
    oss = old.get(FMT) or {}
    keep = refreshed and oss.get("from_slug")                 # a refresh from a from-style short: the style still comes from its competitor request
    req = dict(old, id=sid, name=name, niche="Shorts", notes=old.get("notes") if keep else f"My short style - saved from \"{j.get('title')}\"",
               files=old.get("files") or [], status="ready", stage="done", pct=100,
               detail=old.get("detail") if keep else f"Saved from \"{(j.get('title') or slug)[:60]}\" - in Shorts Studio step 1",
               created=old.get("created") or time.time(), format=FMT, preview_src=prev_src,
               shortstyle=dict(oss, engine=rec["engine"], seconds=rec["length"]["seconds"], uses=oss.get("uses", 0),
                               **({"refreshed_from": slug} if keep else {"from_slug": slug, "from_title": j.get("title"),
                                                                          "short": rec["source"]["short"], "channel_url": rec["source"].get("channel_url")})))
    U.write(req)
    if not o.get("short_style"):                             # the competitor request that made it (a from-style request stays "made from")
        o.update(saved_style=sid, saved_style_name=name)     # the My videos card offers "make another short in this style"
        o.pop("save_style_error", None)
        j["options"] = o
        R._save(jp, j)
    R._log(slug, f"{'Refreshed' if refreshed else 'Saved as'} My short style \"{name}\" ({sid})")
    return sid


def rename(sid, name):
    r = _read(sid)
    name = re.sub(r"\s+", " ", str(name or "")).strip()[:40]
    if not r:
        raise SystemExit(problem(sid))
    if not name:
        raise SystemExit("Give the style a name")
    if is_pack(sid):
        raise SystemExit("This is a built-in style of the tool: it cannot be renamed")
    p = _dir(sid, "STYLE.md")
    md = None
    if os.path.isfile(p):                                     # the new text first (a function replacement: "\d" / "\g<0>" in a name stay literal)
        t = open(p, encoding="utf-8").read()
        md = re.sub(r"^# My short style: .*$", lambda m: f"# My short style: {name}", t, count=1, flags=re.M)
    r["name"] = name; U.write(r)
    rec = _jl(_dir(sid, "shortstyle.json"))
    if isinstance(rec, dict):
        rec["name"] = name; _w(_dir(sid, "shortstyle.json"), rec)
    if md is not None:
        _wt(p, md)
    _rename_refs(sid, name)
    return r


def _rename_refs(sid, name):
    """a rename reaches what points at the style: the names stored in requests (job.json: the My videos tag, the error a request
    gives if the style is deleted later) and the copies kept with them (projects/<slug>/style.json)"""
    for p in glob.glob(_proj("*", "job.json")):
        j = _jl(p)
        if not isinstance(j, dict) or j.get("kind") not in ("shorts", "stickman"):
            continue
        o, ch = j.get("options") or {}, False
        if o.get("short_style") == sid:
            o.update(short_style_name=name, style_name="My style · " + name); ch = True
        if o.get("saved_style") == sid:
            o["saved_style_name"] = name; ch = True
        if ch:
            j["options"] = o
            R._save(p, j)
    for p in glob.glob(_proj("*", COPY)):
        c = _jl(p)
        if isinstance(c, dict) and c.get("id") == sid and c.get("v") and c.get("name") != name:
            c["name"] = name
            _w(p, c)


def delete(sid):
    """removes user_styles/<id>/ (a saved SHORT style only - never another kind of style, never the shipped pack)"""
    r = _read(sid)
    if not r:
        raise SystemExit(problem(sid))
    if is_pack(sid):
        raise SystemExit("This is a built-in style of the tool: it cannot be deleted")
    shutil.rmtree(_dir(sid))
    return r


def mark_used(sid):
    r = _read(sid)
    if r:
        ss = r.get(FMT) or {}
        ss.update(uses=int(ss.get("uses") or 0) + 1, last_used=time.time()); r[FMT] = ss; U.write(r)


def target(rec, opts=None):
    """(seconds, source) for a short in this style: the member's own number wins, else the style's measured length"""
    o = opts or {}
    s = o.get("seconds")
    if s not in (None, "", "auto", "style"):
        try:
            return float(s), "the member's own number (options.seconds)"
        except (TypeError, ValueError):
            pass
    L = rec.get("length") or {}
    if L.get("seconds"):
        src = str(L.get("source") or "measured when it was saved")
        return float(L["seconds"]), (src if src.startswith("your saved style") else f"your saved style '{rec.get('name')}': {src}")
    return None, None


def word_target(rec, sec):
    """ONE word target for `sec` s in this style -> (words, voice seconds, w/s, note) or None: the first short's measured pace (else
    theirs), over the share of the runtime their voice covers when the format lets the clip play on (vo_end_pct < 90 %)"""
    if not sec or not rec.get("voiced", True):
        return None
    pc, st = rec.get("pace") or {}, rec.get("structure") or {}
    wps = pc.get("wps_ours") or pc.get("wps_theirs")
    if not wps:
        return None
    ve = st.get("vo_end_pct")
    part = bool(ve) and float(ve) < 0.9
    vs = float(sec) * float(ve) if part else float(sec)
    return (round(vs * float(wps)), round(vs, 1), round(float(wps), 2),
            f"the voice stops at {round(100 * float(ve))} % = ~{vs:.0f} s, the clip plays on" if part else "")


def engine_cmds(rec, slug, sub=None, tool="app.shorts_req"):
    """the exact replay commands for the style's engine (sub = the project folder: <slug>_1 for a Shorts Studio request, the request
    itself for a Stickman Studio request or a plain Autopilot project)"""
    eng, sub = rec.get("engine") or "commentary", sub or f"{slug}_1"
    sf, sst = rec.get("shorts_format") or eng, rec.get("shorts_style")
    if eng in ("commentary", "textcomm"):
        return [f"python -m studio.shorts auto {slug}" + (" --format textcomm" if eng == "textcomm" else "")
                + "   (finds a RAW viral clip on the member's topic, new + source + describe <slug>_1, and applies this style to its shorts.json)",
                f"  by hand: python -m studio.shorts new {sub} --format {sf} -> source {sub} c1=<raw clip> -> python -m app.shorts_req apply-style {sub}",
                "  then step 3 of \"Make a commentary short\" (the shorts-engine skill, .claude/skills/shorts-engine/SKILL.md): script.txt in OUR",
                "  words on THIS beat map, voice, shorts.json shots, make"]
    if eng == "curio":
        return [f"python -m studio.shorts new {sub} --format commentary --style curio -> python -m app.shorts_req apply-style {sub}",
                f"  -> source {sub} --broll c1=<url> c2=<url> ... (6-20 clips on the member's topic) -> script.txt on this beat map -> voice -> make"]
    if eng == "3d":
        return [f"the 3d-shorts skill (.claude/skills/3d-shorts/SKILL.md): write projects/{sub}/scene.json on the member's topic with this beat map, then",
                f"  python -m app.shorts_req apply-style {sub}   (merges the style's captions / grade / world / voice pace and the sound map into scene.json)",
                f"  -> python -m studio.threed render projects/{sub}"]
    if eng == "stickman":
        return [f"the stickman engine (studio/stickman): projects/{sub}/scene.json on this beat map; python -m app.shorts_req apply-style {sub} "
                "merges the style's theme / accent / captions into scene.json (before scene.json exists: style_scene.json to merge)"
                + (f"; finish with python -m {tool} done {slug}" if tool != "app.shorts_req" else "")]
    return [f"python -m studio.shorts new {sub} --format {sf}" + (f" --style {sst}" if sst else "") + f" -> python -m app.shorts_req apply-style {sub}",
            f"  -> script.txt on this beat map -> voice {sub} -> footage -> shorts.json shots -> make {sub}"]


def block(sid, slug=None, opts=None, sub=None, tool="app.shorts_req"):
    """the SAVED STYLE block of `app.shorts_req show` / `app.stickman_req show` (and `style <id>`). A style deleted after the request
    was sent replays the copy kept with the request (projects/<slug>/style.json)"""
    bar = "=" * 72
    o = opts or {}
    r, rec, where = load(sid, slug)
    if not rec:
        err = problem(sid, slug, o.get("short_style_name"))
        return (f"{bar}\nSAVED SHORT STYLE: {err}\n  Tell the member exactly that (`python -m {tool} error {slug or '<slug>'} \"...\"`) - never guess the "
                f"format, never fall back to another style by yourself.\n{bar}")
    rec = dict(rec, name=r.get("name") or rec.get("name"))
    slug = slug or "<slug>"
    st, pc, rh, rcp, snd = (rec.get(k) or {} for k in ("structure", "pace", "rhythm", "recipe", "sound"))
    sec, src = target(rec, o)
    home = f"projects/{where}/{COPY}" if where else f"user_styles/{sid}/"
    ls = [f"SAVED SHORT STYLE \"{rec['name']}\" ({home}, saved {time.strftime('%Y-%m-%d', time.localtime(r.get('created') or 0))} "
          f"from \"{(rec.get('source') or {}).get('title') or '?'}\")"]
    if where:
        ls.append(f"  The member deleted this style from My short styles AFTER sending this request: the request kept its own copy ({home}) - "
                  "make it in that format as planned (do not tell the member it is missing).")
    ls += ["  The member picked their saved style: the SAME FORMAT as the competitor short it was broken down from, on a NEW topic.",
           "  Do NOT re-run `studio.shorts reverse` on the reference and do NOT download it again: replay THIS recipe on the member's topic.",
           f"  engine: {rec.get('engine')} ({ENGINE_NAMES.get(rec.get('engine'), '')})" + ("" if rec.get("voiced", True) else " - NO voice-over")]
    ls += ["    " + c for c in engine_cmds(rec, slug, sub, tool)]
    if sec:
        wt = None if o.get("voice") == "own" else word_target(rec, sec)
        ls.append(f"  length: {sec:.0f} s = {src}" + (f" -> about {wt[0]} words at {wt[2]} w/s" + (f" ({wt[3]})" if wt[3] else "") if wt else "")
                  + (f"   (`python -m app.shorts_req length {slug}` writes it)" if tool == "app.shorts_req" else ""))
    if pc.get("wps_theirs"):
        ls.append(f"  pace: {pc['wps_theirs']} words/s in theirs" + (f", {pc['wps_ours']} in the first short" if pc.get("wps_ours") else ""))
    if st.get("beats"):
        ls.append("  structure (share of the runtime + their word count per beat - write NEW words for each beat, the same job per beat):")
        ls += [f"    {b['tag']:<9s} {round(100 * b['a']):>3d}-{round(100 * b['b']):>3d} %   ~{b['words']} words" for b in st["beats"]]
        ls.append(f"    hook ends by {st.get('hook_s')} s; ending: {st.get('ending')}"
                  + (f"; their voice stops at {round(100 * st['vo_end_pct'])} % and the clip plays on" if st.get("vo_end_pct") and st["vo_end_pct"] < 0.9 else ""))
    if rh.get("shot_s_ours") or rh.get("shot_s_theirs"):
        ls.append(f"  rhythm: a new shot every {rh.get('shot_s_ours') or rh.get('shot_s_theirs')} s" + (f" (theirs {rh['shot_s_theirs']} s)" if rh.get("shot_s_ours") and rh.get("shot_s_theirs") else ""))
    if rcp:
        ls.append("  look (apply-style writes these into shorts.json after `new`): " + " · ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in rcp.items() if k != "format"))
    if rec.get("scene"):
        sk, hb = _scene_split(rec["scene"])
        if sk:
            ls.append("  look (apply-style merges these into scene.json): " + " · ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in sk.items()))
        if hb:
            ls.append(f"  camera / effects habits of the first short (per ~{(rec.get('length') or {}).get('ours_s') or '?'} s): {hb}")
    if rec.get("devices"):
        ls.append("  devices: " + ", ".join(f"{d['type']} x{d['n']}" + (f" on the {d['beat']}" if d.get("beat") else "") for d in rec["devices"])
                  + " - the same kinds at the same beats, on the new topic's details")
    if snd.get("kinds") or snd.get("map"):
        sm = f"projects/{where}/{COPY_SOUND}" if where else f"user_styles/{sid}/sound_map.json"
        ls.append("  sound: " + (", ".join(f"{k} x{n}" for k, n in (snd.get("kinds") or {}).items()) or "-")
                  + (f"; their density {snd.get('theirs_per_10s')}/10 s in {sm} (3D: apply-style sets \"sound\": {{\"style\": ...}})" if snd.get("map") else ""))
    if rec.get("rules"):
        ls.append("  the member's rules saved with it (their rules on THIS request still win): " + " | ".join(x.strip() for x in rec["rules"].splitlines() if x.strip()))
    if rec.get("notes"):
        ls.append("  format notes: " + " ".join(rec["notes"].split())[:600])
    notes_at = f"projects/{where}/{COPY}" if where else f"user_styles/{sid}/STYLE.md"
    ls += [f"  full notes: {notes_at}   ·   Never the competitor's footage, voice or words (their reference stays private in ref/)."]
    return f"{bar}\n" + "\n".join(ls) + f"\n{bar}"


def save_cmd(slug):
    return (f"python -m app.shorts_req save-style {slug} --notes \"<3-6 lines: hook mechanics, what is shown / withheld, captions, pace, the turn, "
            f"the ending - plain words, no sentence of theirs>\"")


def save_block(slug, o):
    """the SAVE THIS FORMAT reminder of `show` (and of `add`) for a competitor request"""
    bar = "=" * 72
    if o.get("saved_style") and _read(o["saved_style"]):
        return (f"{bar}\nSAVED: this format is the member's short style \"{(_read(o['saved_style']) or {}).get('name') or o.get('saved_style_name')}\" "
                f"({o['saved_style']}). `save-style {slug}` again (or `--update {o['saved_style']}`) refreshes it (e.g. after a better short).\n{bar}")
    if o.get("save_style"):
        return (f"{bar}\nSAVE THIS FORMAT: the member ticked \"{SAVE_TAG}\" (name: \"{o['save_style']}\"). After `add`, BEFORE `done`, run:\n"
                f"  {save_cmd(slug)}\n"
                f"  then tell the member: \"Saved as your short style {o['save_style']} - next time pick it in Shorts Studio step 1: same format, "
                f"new topic, no upload.\"  (`done` saves it by itself if you forget - without your notes.)\n{bar}")
    if "save_style" in o:
        return f"{bar}\nSAVE THIS FORMAT: the member UNticked \"{SAVE_TAG}\" - do not save it (unless they ask later: `save-style {slug}`).\n{bar}"
    return (f"{bar}\nSAVE THIS FORMAT: an older request (before saved short styles) - `python -m app.shorts_req save-style {slug} --name \"...\"` "
            f"saves it when the member asks.\n{bar}")


def after_delivery(slug, cmd):
    """`app.shorts_req add` / `done` on a competitor request whose member ticked "Save this format" and that is not saved yet:
    `add` prints the SAVE THIS FORMAT reminder again (save-style comes before `done`); `done` saves it by itself (no notes) so a
    forgotten step 4 never silently drops the member's choice - a save that fails is printed loudly and shown on the page."""
    jp = _proj(slug, "job.json")
    j = _jl(jp)
    if not isinstance(j, dict) or j.get("kind") != "shorts":
        return
    o = j.get("options") or {}
    if o.get("format") != "competitor" or not o.get("save_style") or o.get("short_style") or o.get("saved_style"):
        return
    bar = "!" * 72
    if cmd == "add":
        print(save_block(slug, o))
        return
    try:
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            sid = save_from_request(slug)
        r = _read(sid) or {}
        print(f"{bar}\nSAVE THIS FORMAT: save-style was not run - `done` saved it now as the member's short style \"{r.get('name')}\" "
              f"(user_styles/{sid}/).\n  NEXT: write the format notes: python -m app.shorts_req save-style {slug} --update {sid} --notes \"...\"\n"
              f"  then tell the member: \"Saved as your short style {r.get('name')} - next time pick it in Shorts Studio step 1: same format, "
              f"new topic, no upload.\"\n{bar}")
    except (SystemExit, Exception) as e:
        why = str(e.code if isinstance(e, SystemExit) else e)[:300]
        j = _jl(jp, {}) or j
        j.setdefault("options", {})["save_style_error"] = why
        R._save(jp, j)
        R._log(slug, f"The format was NOT saved as a short style: {why}")
        print(f"{bar}\nSAVE THIS FORMAT FAILED: the member ticked \"{SAVE_TAG}\" but it could not be saved: {why}\n"
              f"  Fix it and run: {save_cmd(slug)}\n  (the page shows \"Format not saved yet - ask Claude: save-style {slug}\" until then)\n{bar}")


def _req_of(sub):
    """the Shorts Studio / Stickman Studio request a project belongs to (<slug>_N -> <slug>, or the request folder itself)"""
    for c in [sub] + ([re.sub(r"_\d+$", "", sub)] if re.search(r"_\d+$", sub) else []):
        if (_jl(_proj(c, "job.json"), {}) or {}).get("kind") in ("shorts", "stickman"):
            return c
    return None


def apply(sub, sid=None, quiet=False):
    """python -m app.shorts_req apply-style <slug>_N [<id>]: the saved recipe -> this short's shorts.json (after `new`; falsy values too)
    or scene.json (3D / stickman: merged; written to style_scene.json when scene.json does not exist yet) + the target length + the
    sound map. A Stickman Studio request (Autopilot) is its own project: apply-style <slug>. A style deleted after the request was
    sent applies the copy kept with the request."""
    sub = sub.replace("\\", "/").strip("/").removeprefix("projects/")
    rq = _req_of(sub)
    o = ((_jl(_proj(rq, "job.json"), {}) or {}).get("options") or {}) if rq else {}
    tj = _jl(_proj(sub, "target.json"), {}) or {}
    sid = sid or o.get("short_style") or tj.get("short_style")
    r, rec, where = load(sid, rq or sub)
    if not rec:
        raise SystemExit(problem(sid, rq or sub, o.get("short_style_name") or tj.get("short_style_name")))
    rec = dict(rec, name=r.get("name") or rec.get("name"))
    eng = rec.get("engine")
    os.makedirs(_proj(sub), exist_ok=True)
    own = o.get("voice") == "own" and o.get("own_audio")
    sec, src = (None, None) if own else target(rec, o if o else {"seconds": tj.get("seconds")} if tj.get("seconds") else {})
    if tj.get("seconds") and not o:                          # an Autopilot short: the Script Reaper target (already the style's length)
        sec, src = float(tj["seconds"]), tj.get("seconds_from") or src
    smap = _proj(where, COPY_SOUND) if where else _dir(sid, "sound_map.json")
    smap = smap if os.path.isfile(smap) else None
    if eng in ("3d", "stickman"):
        keys = _scene_split(rec.get("scene"))[0]
        pace = keys.pop("voice_pace", None)
        if smap and eng == "3d":
            os.makedirs(_proj(sub, "soundreap"), exist_ok=True)
            shutil.copy2(smap, _proj(sub, "soundreap", "sound_map.json"))
            keys["sound"] = dict(keys.get("sound") if isinstance(keys.get("sound"), dict) else {}, auto=True, style="soundreap/sound_map.json")
        sp = _proj(sub, "scene.json")
        sc = _jl(sp)
        if isinstance(sc, dict):
            sc.update(keys)
            if pace and isinstance(sc.get("voice"), dict) and not str(sc["voice"].get("voice") or "").startswith(("clone:", "voicebox:", "fish:", "ai33:")):
                sc["voice"].update({k: v for k, v in pace.items() if k == "rate" or k == "max_pause"})
            sc["_style"] = {"id": sid, "name": rec["name"]}
            _w(sp, sc)
            where_ = f"projects/{sub}/scene.json (merged)"
        else:
            _w(_proj(sub, "style_scene.json"), dict(keys, voice_pace=pace, _style={"id": sid, "name": rec["name"]}))
            where_ = f"projects/{sub}/style_scene.json (merge these keys into scene.json when you write it, or re-run apply-style after)"
    else:
        from studio import shorts as S
        sp = _proj(sub, "shorts.json")
        wt = word_target(rec, sec) if sec else None
        tkeys = dict(target_s=int(round(sec)), target_from=src) if sec else {}
        if wt:                                                # ONE word target: the SAVED STYLE block, `new` and script.txt agree
            tkeys.update(target_words=wt[0], target_wps=wt[2], target_note=wt[3] or None)
        if not os.path.isfile(sp):
            if tkeys:                                         # the target first, so `new` writes script.txt with the style's numbers
                _w(sp, tkeys)
            S.new(sub, rec.get("shorts_format") if rec.get("shorts_format") in S.DEFAULTS else "commentary",
                  str(o.get("idea") or o.get("topic") or ""), style=rec.get("shorts_style"))
        sj = _jl(sp, {}) or {}
        for k, v in (rec.get("recipe") or {}).items():
            sj[k] = v                                         # falsy values too ("caption": null, "loop": false): `new` would drop them
        sj.update(tkeys)
        sj["_style"] = {"id": sid, "name": rec["name"], "engine": eng, "notes": f"projects/{where}/{COPY}" if where else f"user_styles/{sid}/STYLE.md"}
        _w(sp, sj)
        where_ = f"projects/{sub}/shorts.json"
        scp = _proj(sub, "script.txt")                        # a script.txt that is still `new`'s template: its target line follows
        if tkeys and os.path.isfile(scp):
            t = open(scp, encoding="utf-8").read()
            if not any(ln.strip() and not ln.lstrip().startswith("#") for ln in t.splitlines()):
                tl = S.target_line(sub)
                t2 = re.sub(r"[Tt]arget \d+ s \(.*?\) = about \d+ words at [\d.]+ w/s(?: \[fallback\])?(?: \(the voice stops at [^)]*\))?",
                            lambda m: tl[0].upper() + tl[1:], t, count=1)
                if t2 != t:
                    _wt(scp, t2)
    _w(_proj(sub, COPY), dict(rec, id=sid))                   # the recipe beside the short (todo / review read it; it survives a delete)
    if not where:
        mark_used(sid)
    if not quiet:
        print(f"[style] {sub}: saved style \"{rec['name']}\" ({eng}{', the copy kept with the request - the style itself was deleted' if where else ''})"
              f" -> {where_}" + (f"; target {sec:.0f} s ({src})" if sec else "; the length comes from the member's own recording" if own else ""))
    return sid


# ------------------------------------------------------------------ Autopilot / Script Reaper helpers
def script_notes(sid, cap=900):
    """the style's structure for a script writer (Autopilot's Script Reaper request): shares, word counts, pace, ending - no text"""
    r, rec = get(sid)
    if not rec:
        return ""
    st, pc = rec.get("structure") or {}, rec.get("pace") or {}
    beats = "; ".join(f"{b['tag']} {round(100 * b['a'])}-{round(100 * b['b'])}% ~{b['words']}w" for b in st.get("beats") or [])
    t = (f"SAVED SHORT STYLE '{r.get('name')}' (the member's competitor format, write NEW words): "
         + (f"beats {beats}. " if beats else "") + (f"Pace ~{pc['wps_theirs']} words/s. " if pc.get("wps_theirs") else "")
         + (f"Hook done by {st['hook_s']} s. " if st.get("hook_s") else "") + f"Ending: {st.get('ending') or 'payoff'}. "
         + (f"Notes: {' '.join(rec['notes'].split())}" if rec.get("notes") else ""))
    return t[:cap]


def script_format(sid):
    _, rec = get(sid)
    return SCRIPT_FMT.get((rec or {}).get("engine") or "", "fact")
