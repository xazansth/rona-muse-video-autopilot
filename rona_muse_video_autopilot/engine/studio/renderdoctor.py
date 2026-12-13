# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Render doctor: after every render_parts join, find each black / frozen moment in the final video, say WHY in plain words, and fix it.

  python -m studio.renderdoctor <slug>            diagnose only -> a table + projects/<slug>/out/doctor.md / doctor.json
  python -m studio.renderdoctor <slug> --fix      diagnose, fix, re-join, check again (max 2 rounds)

render_parts runs it by itself after every join (RONA_NO_DOCTOR=1 turns it off). Every black stretch (>= 0.05 s) and every freeze
(>= 0.5 s) of the final video is placed on the part joins and the shot timeline, then sorted into one of three causes:
  join   - on / across a join between two render parts: a part failed, came out short, or was encoded with other settings
           (size / fps / pixel format / codec) than its neighbours, so the stream-copy join breaks there
           -> fix: re-render the part(s) next to the join; parts with other settings -> re-join re-encoded
  shot   - inside one footage shot, and already in the shot's own clip (the doctor looks at the clip at that moment): the clip
           ran out and froze on its last frame (too short even slowed down 2.5x), or the source film has its own black cut /
           still frames there -> fix: clean_cuts --apply (re-cut the windows), review fill for clips that ran out, then render
           only the parts of the shots those two really changed. The same window rendered again shows the same frames (test 3:
           3 parts re-rendered for 12 min for nothing), so a shot neither could change is left as it is: doctor.md says so
           ("LEFT AS IT IS": another window or clip by hand)
  render - black frames inside graphics, spread over several shots and parts, or black / frozen frames in a footage shot whose
           clip plays fine at that moment: the PC ran short of memory while the frames were captured -> fix: re-render those
           parts one at a time with half the Chrome workers
A problem still there after its part was rendered again is never tried a second time (left as it is too) - the same problem by its
seconds in the video, never by its part number: a whole re-render may cut the parts anew (2026-11-22, bug mwq3d8sq: one freeze that
never moved got parts, the whole video, then parts again rendered - ~45 min).
A graphic / card / photo shot that fades in from black (<= 1 s at its start) or holds still - inside its own shot, or on over the
next drawn shots (a photo held over a no-footage shot, two stills of one photo on a hard cut: bug mwq3d8sq) - is design, not a
problem (measured on a Signal step_path video: 0.7 s fade-in + a 3 s still diagram), so it is ignored - and the final QC
(render_parts.qc) never reports such a hold either (design_freeze, the same rule): the doctor is not even started for it.
Footage = what hf_build plays as a clip: a plan card (kind "card") or a template is drawn, whatever sources.json still says about
the clip it replaced, so a card is never "frozen footage" and never filled (test 3: 26 cards made for hard misses were refilled with
reused clips).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOIN_TOL = 0.3                       # an event this close to a part boundary is a join problem
EDGE_TOL = 0.4                       # black this close to a shot's start / end = the source film's own cut
FADE_IN = 1.0                        # a graphic / card may fade in from black this long at its start
XFADE = 0.42                         # hf_build.T: a clip starts this long before its shot (the incoming transition)
SLOW_MAX = 2.5                       # hf_build.norm_video slows a short clip down this much at most instead of holding its last frame
LOG_RX = re.compile(r"out of memory|ENOMEM|heap|Target closed|crash|timed? ?out|Protocol error|frame extraction|failed to capture", re.I)


def _proj(slug, *p):
    return os.path.join(ROOT, "projects", slug, *p)


def _j(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return d


def probe(path):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=codec_name,pix_fmt,width,height,r_frame_rate,time_base:format=duration", "-of", "json", path],
                       capture_output=True, text=True, errors="replace").stdout
    d = json.loads(o or "{}")
    s = (d.get("streams") or [{}])[0]
    return {"codec": s.get("codec_name"), "pix_fmt": s.get("pix_fmt"), "size": f"{s.get('width')}x{s.get('height')}",
            "fps": s.get("r_frame_rate"), "tb": s.get("time_base"), "dur": float((d.get("format") or {}).get("duration") or 0)}


SCANNERS = 1                         # pieces read at once: 2 was NOT faster (22-min video: 135 s vs 143 s - ffmpeg already uses every
                                     # core); the speed comes from re-checking only the re-rendered parts after a fix (diagnose(ranges=))


def scan_parallel(path, cuts, n=SCANNERS):
    """scan() in n pieces at once, split on part joins (cuts = the joins' times) so no event is cut in two; events in video time"""
    dur = probe(path)["dur"]
    if n < 2 or dur < 120 or not cuts:
        return scan(path)
    marks = [0.0] + [min(cuts, key=lambda c: abs(c - dur * k / n)) for k in range(1, n)] + [dur]
    marks = sorted(set(marks))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(len(marks) - 1) as ex:
        res = list(ex.map(lambda ab: scan(path, ab[0], ab[1]), zip(marks, marks[1:])))
    return sorted((e for r in res for e in r), key=lambda x: x["t0"])


def scan(path, t0=None, t1=None):
    """every black stretch (>= 0.05 s) and freeze (>= 0.5 s): [{"kind", "t0", "t1"}] - one decode (t0 / t1 = only that piece)"""
    seek = (["-ss", f"{t0:.3f}"] if t0 else []) + (["-to", f"{t1:.3f}"] if t1 else [])
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *seek, "-i", path, "-copyts", "-an", "-vf",
                        "blackdetect=d=0.05:pix_th=0.06,freezedetect=n=0.003:d=0.5", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace").stderr
    ev = [{"kind": "black", "t0": float(a), "t1": float(b)} for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e)]
    st = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", e)]
    en = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", e)]
    dur = probe(path)["dur"]
    blk = [(x["t0"], x["t1"]) for x in ev]
    for k, a in enumerate(st):
        b = en[k] if k < len(en) else (t1 or dur)
        if any(min(b, y) - max(a, x) >= 0.8 * (b - a) for x, y in blk):
            continue                                     # a black stretch is also "frozen": report it once, as black
        ev.append({"kind": "frozen", "t0": a, "t1": b})
    return sorted(ev, key=lambda x: x["t0"])


def _parts(slug):
    n = (_j(_proj(slug, "parts.json"), {}) or {}).get("parts") or 0
    if not n:
        while os.path.isdir(_proj(f"{slug}_p{n + 1}")):
            n += 1
    out, t = [], 0.0
    for k in range(1, n + 1):
        f = _proj(f"{slug}_p{k}", "out", "part.mp4")
        info = probe(f) if os.path.exists(f) else {"dur": 0.0, "missing": True}
        shots = [s["id"] for s in (_j(_proj(f"{slug}_p{k}", "plan.json"), {}) or {}).get("shots", [])]
        log = ""
        try:
            log = open(_proj(f"{slug}_p{k}", "hf", "render.log"), encoding="utf-8", errors="replace").read()
        except OSError:
            pass
        out.append(dict(info, k=k, start=round(t, 3), end=round(t + info["dur"], 3), shots=shots,
                        log_hits=sorted(set(m.group(0).lower() for m in LOG_RX.finditer(log)))[:5]))
        t += info["dur"]
    return out


def footage(shot, entry):
    """True when hf_build plays this shot as a clip. A plan card, a template or a shot with no file is drawn, whatever sources.json
    still says about the clip it replaced (test 3: 26 plan cards over hard-miss clips read as frozen footage and were refilled)."""
    e = entry or {}
    return e.get("kind") == "video" and bool(e.get("file")) and shot.get("kind") != "card" and not shot.get("template")


def shot_windows(plan, reg, held=None):
    """every shot of the WHOLE video -> [{"id", "start", "end", "video"}], in video time: the full plan holds the shots of every render
    part, so a shot's window runs to the next shot's start across the part joins (the last one: open). video = footage(): hf_build
    plays it as a clip - else it is drawn (a still and its still move, a plan card, a template)."""
    S = sorted((plan or {}).get("shots", []), key=lambda s: s["start"])
    out = [{"id": s["id"], "start": s["start"], "end": S[i + 1]["start"] if i + 1 < len(S) else 1e9,
            "video": footage(s, (reg or {}).get(str(s["id"]))), "pic": _pic_of(s, (reg or {}).get(str(s["id"])))}
           for i, s in enumerate(S)]
    by = {str(w["id"]): w for w in out}
    for w in out:                                       # (War Tech round 2: a held shot shows its OWNER's picture - hf/holds.json;
        k = str(w["id"])                                #  a backdrop span: ONE loop over its shots - round 3)
        if held and k in held:
            o = held[k]
            if o is None or str(o).startswith("backdrop "):
                w["pic"] = {"shot": o or f"backdrop {k}"}
            elif str(o) in by:
                w["pic"], w["video"] = by[str(o)]["pic"], w["video"] or by[str(o)]["video"]   # (its owner's clip: footage)
    return out


def held_map(slug):
    """{held shot id: the shot whose picture it shows | None} from the page(s) built for this video (hf/holds.json of the project
    and of its render parts) - {} when none says"""
    try:                                                # (round 3: the parts the video really has - parts.json's count, else
        n = int((_j(_proj(slug, "parts.json"), {}) or {}).get("parts") or 0)   # the _pK folders from 1 on; the project's
    except (TypeError, ValueError):                     # own page only with no parts: never a leftover folder's note)
        n = 0
    if not n:
        while os.path.isdir(_proj(f"{slug}_p{n + 1}")):
            n += 1
    out = {}
    for f in ([_proj(f"{slug}_p{k}", "hf", "holds.json") for k in range(1, n + 1)] if n else [_proj(slug, "hf", "holds.json")]):
        d = _j(f, {}) or {}
        if not isinstance(d, dict):
            continue
        if isinstance(d.get("held"), dict):
            out.update({str(k): v for k, v in d["held"].items()})
        for i, sp in enumerate(d.get("backdrop") or []):   # (one backdrop loop over a span: one picture for its shots)
            if isinstance(sp, (list, tuple)) and len(sp) >= 3 and isinstance(sp[2], (list, tuple)):
                out.update({str(x): f"backdrop {os.path.basename(os.path.dirname(os.path.dirname(f)))}:{i}" for x in sp[2]})
    return out


def _pic_of(s, e):
    """the picture a drawn shot shows as its own: its sources.json picture {"file", "url", "title"} - None when it has none (a
    no-footage shot holds the picture next to it, a plan card)"""
    e = e if isinstance(e, dict) else {}
    if s.get("kind") != "card" and e.get("kind") == "image" and e.get("file"):
        named = e.get("platform") in ("wikimedia", "openverse")   # (a web picture is titled by its PAGE: two photos of one article)
        return {"file": e.get("file"), "url": e.get("url"), "title": e.get("title") if named else None}
    if s.get("template") or (s.get("kind") == "card" and (e.get("file") or s.get("text"))):
        return {"shot": s.get("id")}                     # (its own drawing - a card, a template over a clip: never another's)
    return None                                         # (no picture of its own and no holds note: it holds one)


def _same_pic(p, q):
    """two drawn shots show ONE picture: either holds one (no picture of its own), or the same file, url or named title (3+ words -
    review._same_picture's cheap half: no file is read here)"""
    if not p or not q:
        return True
    if "shot" in p or "shot" in q:                     # (a drawing of its own is only ever itself)
        return p.get("shot") is not None and p.get("shot") == q.get("shot")
    if (p.get("file") and p["file"] == q.get("file")) or (p.get("url") and p["url"] == q.get("url")):
        return True
    from studio import review as RV
    a, b = RV._norm_title(p.get("title")), RV._norm_title(q.get("title"))
    return len(a.split()) >= 3 and a == b


def design_freeze(shots, a, b):
    """a freeze [a, b] of the final video that lies on shots hf_build draws (shot_windows: video False) - a still holding is the
    design, not a frozen frame: studio/stillmotion.py's calm moves hold on purpose (still_hold: text on the still / too small for a
    creep, still_settle's callout at amp 0, a creep too slow for freezedetect), a card / template / diagram holds its words. The same
    rule here and in render_parts.qc (the final QC of every render: local, assembly line, cloud) - before, the QC flagged those holds
    as "frozen", the member's card said "issues found" and the doctor re-checked design (2026-11-14: 4 still moves of a cloud render).
    It starts in a drawn shot and may run on over the next drawn ones (2026-11-22, bug mwq3d8sq - an 8-min War Tech video: a photo
    held on over a no-footage shot, a still and the next still of the same photo on a hard cut read "frames lost while rendering"
    and were rendered again, the freeze at the same seconds every time) - only into shots that show THE SAME PICTURE (one holding
    a picture, the same file, url or named title: _same_pic - the War Tech review, 2026-11-24: photo A -> photo B frozen across
    the cut is lost frames). A freeze inside a footage shot (a clip that stopped) or one running on into a footage shot (moving
    footage that froze) or into another picture stays a problem."""
    sh = next((s for s in shots if s["start"] - 0.05 <= a < s["end"]), None)
    on = [s for s in shots if s is not sh and s["start"] < b - 0.5 and s["end"] > a + 0.05]
    return bool(sh) and not sh["video"] and not any(s["video"] or not _same_pic(sh.get("pic"), s.get("pic")) for s in on)
    #                                                                     (every shot it lies on - its last 0.5 s: the cross-fade out)


def _shots(slug):
    plan = _j(_proj(slug, "plan.json"), {}) or {}
    reg = _j(_proj(slug, "sources.json"), {}) or {}
    total = ((_j(_proj(slug, "words.json"), {}) or {}).get("duration") or 0) + 0.4
    out = shot_windows(plan, reg, held_map(slug))
    from studio import stylekeys as SK
    cutg = SK.cut_grammar(plan, plan.get("shots") or [], log=None)   # a style's own cuts: a longer dissolve starts its clip earlier
    pos = {s.get("id"): (i, s) for i, s in enumerate(plan.get("shots") or [])}
    for i, w in enumerate(out):
        e = reg.get(str(w["id"])) or {}
        own_ = footage(pos.get(w["id"], (i, {}))[1], e) and e.get("file")              # (War Tech round 4: only a shot's OWN played
        w.update(clip=_proj(slug, e["file"]) if w["video"] and own_ else None,         #  file - a held one: no clip, the old rules) -
                 #                                                                       what _in_film looks at
                 stop=out[i + 1]["start"] if i + 1 < len(out) else total)              # where the shot really ends
        if cutg is not None:                                                           # (hf_build's lead before its cut)
            k, s = pos.get(w["id"], (i, {}))
            w["lead"] = SK.lead(plan, cutg, s, k)
    return out


def _in_film(sh, a, b, kind):
    """what the shot's own clip shows at a black / frozen moment [a, b] of the final video: "ran out" (past its last frame: hf_build
    plays a clip from 0.3 s over the shot + the incoming transition and slows a short one down to 2.5x - it holds a frame only when
    even that is too short), "in clip" (the clip itself is black / still there: rendered again, it shows the same frames), "clean"
    (the clip plays fine there: the render lost those frames) or None (no clip to look at - the old rules decide)."""
    clip, stop = sh.get("clip"), sh.get("stop")
    if not clip or not stop or not os.path.exists(clip):
        return None
    d = probe(clip)["dur"]
    if not d:
        return None
    cs = max(sh["start"] - sh.get("lead", XFADE), 0.0)   # (a style's longer dissolve starts its clip earlier: _shots' "lead")
    need = 0.3 + stop - cs + 0.1
    slow = min(need / d, SLOW_MAX) if d < need else 1.0
    s0, s1 = (0.3 + a - cs) / slow, (0.3 + min(b, stop) - cs) / slow
    if s0 >= d - 0.1:
        return "ran out"
    vf = "blackdetect=d=0.05:pix_th=0.06" if kind == "black" else f"freezedetect=n=0.003:d={max(0.2, 0.6 * (s1 - s0)):.2f}"
    try:
        e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{max(0.0, s0 - 0.1):.3f}", "-t", f"{max(0.3, s1 - s0 + 0.2):.3f}",
                            "-i", clip, "-an", "-vf", vf, "-f", "null", "-"], capture_output=True, text=True, errors="replace", timeout=120).stderr
    except Exception:                                    # noqa: BLE001 - no answer = the old rules
        return None
    return "in clip" if ("black_start" if kind == "black" else "freeze_start") in e else "clean"


DESIGN_YMAX = 90      # a "black" stretch whose middle frame has a pixel this bright holds text / lines: a dark card, not a lost frame


def _ymax(video, t):
    """the brightest pixel (0-255) of the frame at t: a frame lost while rendering is pure black (~16), a dark designed card shows its
    text / lines (test video 2026-10-31: four Signal timeline cards flagged "lost" read 153-215 and were re-rendered twice for nothing)"""
    try:
        p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf",
                            "signalstats,metadata=print:key=lavfi.signalstats.YMAX", "-f", "null", "-"],
                           capture_output=True, text=True, errors="replace", timeout=60)
        m = re.findall(r"YMAX=(\d+(?:\.\d+)?)", p.stderr)
        return float(m[-1]) if m else None
    except Exception:                                    # noqa: BLE001 - no answer = treated as before (a possible loss)
        return None


def diagnose(slug, video=None, only_parts=None):
    """only_parts = re-check just those parts (+ 1 s around them) - after a fix, the other parts were already clean"""
    video = video or _proj(slug, "out", f"{slug}.mp4")
    if not os.path.exists(video):
        raise SystemExit(f"no final video at {video} - render it first (python -m studio.render_parts {slug})")
    parts, shots = _parts(slug), _shots(slug)
    ref = next((p for p in parts if not p.get("missing")), {})
    mism = [p["k"] for p in parts if not p.get("missing") and any(p.get(x) != ref.get(x) for x in ("codec", "pix_fmt", "size", "fps"))]
    joins = [p["start"] for p in parts[1:]]
    issues = []
    if only_parts:
        rg = [(max(0.0, p["start"] - 1), p["end"] + 1) for p in parts if p["k"] in only_parts]
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(min(4, len(rg)) or 1) as ex:
            events = sorted((e for r in ex.map(lambda ab: scan(video, ab[0], ab[1]), rg) for e in r), key=lambda x: x["t0"])
    else:
        events = scan_parallel(video, joins)
    for ev in events:
        a, b = ev["t0"], ev["t1"]
        part = next((p["k"] for p in parts if p["start"] - 0.01 <= a < p["end"]), parts[-1]["k"] if parts else None)
        sh = next((s for s in shots if s["start"] - 0.05 <= a < s["end"]), None)
        if sh and not sh["video"]:                       # a graphic / card / photo: fading in from black and holding still is design
            if ev["kind"] == "black" and a - sh["start"] < FADE_IN and b - a <= FADE_IN:
                continue
            if ev["kind"] == "frozen" and design_freeze(shots, a, b):
                continue
        j = next((x for x in joins if a - JOIN_TOL <= x <= b + JOIN_TOL), None)
        if j is None and ev["kind"] == "black" and (_ymax(video, (a + b) / 2) or 0) >= DESIGN_YMAX:
            continue                                     # text / lines on a dark frame: the design (a dark card), nothing was lost
        film = _in_film(sh, a, b, ev["kind"]) if j is None and sh and sh["video"] else None
        ran = film == "ran out" or (film is None and sh and sh["video"] and ev["kind"] == "frozen")
        if j is not None:
            k2 = next(p["k"] for p in parts if abs(p["start"] - j) < 1e-6)
            cause, why, fix_parts = "join", f"at the join between parts {k2 - 1} and {k2}", [k2 - 1, k2]
        elif ran:
            cause, why, fix_parts = "shot", f"shot {sh['id']}: its clip ran out and froze on its last frame", [part]
        elif film == "in clip":
            cause, why, fix_parts = "shot", (f"shot {sh['id']}: the source film is {'black' if ev['kind'] == 'black' else 'still'} there "
                                             "itself (its own cut / freeze frame)"), [part]
        elif film is None and sh and sh["video"] and ev["kind"] == "black" and (a - sh["start"] < EDGE_TOL or sh["end"] - b < EDGE_TOL or b - a < 0.3):
            cause, why, fix_parts = "shot", f"shot {sh['id']}: the source film has its own black cut there", [part]
        else:
            cause, why, fix_parts = "render", "frames lost while rendering (the PC ran short of memory during the capture)" + (
                f" - shot {sh['id']}'s clip plays fine there" if film == "clean" else ""), [part]
        issues.append({"kind": ev["kind"], "t0": round(a, 2), "t1": round(b, 2), "len": round(b - a, 2), "part": part,
                       "shot": sh["id"] if sh else None, "cause": cause, "why": why, "fix_parts": sorted(set(x for x in fix_parts if x)),
                       **({"ran_out": True} if ran and cause == "shot" else {})})
    for p in parts:                                      # a missing / failed part, or one with other settings
        if p.get("missing"):
            issues.append({"kind": "missing part", "t0": p["start"], "t1": p["start"], "len": 0, "part": p["k"], "shot": None,
                           "cause": "join", "why": f"part {p['k']} has no rendered file", "fix_parts": [p["k"]]})
    try:
        from studio.render_parts import _ram_gb
        ram = round(_ram_gb(), 1)
    except Exception:
        ram = None
    free = round(shutil.disk_usage(_proj(slug)).free / 2 ** 30, 1)
    rep = {"video": video, "duration": probe(video)["dur"], "issues": issues, "mismatched_parts": mism,
           "parts": [{k: p.get(k) for k in ("k", "start", "end", "dur", "codec", "pix_fmt", "size", "fps", "log_hits")} for p in parts],
           "ram_gb": ram, "free_gb": free, "counts": _counts(issues)}
    _write(slug, rep)
    return rep


def _counts(issues):
    return {c: sum(1 for i in issues if i["cause"] == c) for c in ("join", "shot", "render")}


def _write(slug, rep):
    os.makedirs(_proj(slug, "out"), exist_ok=True)
    json.dump(rep, open(_proj(slug, "out", "doctor.json"), "w", encoding="utf-8"), indent=1)
    L = [f"# Render doctor - {os.path.basename(rep['video'])} ({rep['duration']:.0f} s)", "",
         f"PC: {rep['ram_gb']} GB RAM, {rep['free_gb']} GB free disk. Parts with other settings: {rep['mismatched_parts'] or 'none'}.", ""]
    if not rep["issues"]:
        L.append("Clean: no black stretch, no frozen footage.")
    else:
        L += ["| time | what | part | shot | cause |", "|---|---|---|---|---|"]
        L += [f"| {i['t0']:.1f}-{i['t1']:.1f} s | {i['kind']} {i['len']:.1f} s | {i['part']} | {i['shot'] or '-'} | {i['cause']}: {i['why']}"
              + (f" - LEFT AS IT IS: {i['left']}" if i.get("left") else "") + " |" for i in rep["issues"]]
    hits = [f"part {p['k']}: {', '.join(p['log_hits'])}" for p in rep["parts"] if p.get("log_hits")]
    if hits:
        L += ["", "Render log warnings: " + "; ".join(hits)]
    open(_proj(slug, "out", "doctor.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


def summary(rep):
    mm = f" + parts {rep['mismatched_parts']} encoded with other settings (re-joined re-encoded)" if rep.get("mismatched_parts") else ""
    if not rep["issues"]:
        return "[doctor] clean - no black stretch, no frozen footage" + mm
    c = rep["counts"]
    nl = sum(1 for i in rep["issues"] if i.get("left"))
    return (f"[doctor] {len(rep['issues'])} problem(s): {c['join']} at part joins, {c['shot']} inside shots (clip ran out / source cut), "
            f"{c['render']} lost while rendering{mm}"
            + (f"; {nl} left as they are (rendering again cannot change them: another window or clip by hand)" if nl else "")
            + " - details: projects/<slug>/out/doctor.md").replace("<slug>", os.path.basename(os.path.dirname(os.path.dirname(rep["video"]))))


def rejoin(slug, reencode=False):
    """join the parts again; reencode=True when a part has other settings (a stream copy breaks at that join)"""
    parts = _parts(slug)
    lst = _proj(slug, "out", "concat.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in parts:
            f.write(f"file '{_proj(f'{slug}_p{p['k']}', 'out', 'part.mp4').replace(os.sep, '/')}'\n")
    final = _proj(slug, "out", f"{slug}.mp4")
    from studio.render_parts import join_parts                   # the sound sample-accurate (a stream copy drifted 20-40 ms per join)
    join_parts(lst, final, video=["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30"] if reencode
               else ["-c:v", "copy"])
    return final


def _same(a, b):
    """the same problem in two reports: the same kind, starting within half a second - in the video's seconds, never by its part
    number: a whole re-render may cut the parts anew (a low-RAM PC's smaller parts, a part cut in two after it ran out of memory, the
    assembly line's split), and the same freeze in another part was rendered again (2026-11-22, bug mwq3d8sq)"""
    return a["kind"] == b["kind"] and abs(a["t0"] - b["t0"]) <= 0.5


def fix(slug, rounds=None):
    """diagnose -> fix every cause -> re-join -> check again, at most `rounds` times. -> the last report.
    A part is rendered again only when that can change it: for a "shot" problem only after clean_cuts / review fill really changed
    that shot, and never twice for the same problem - the rest is marked "left" (doctor.md: LEFT AS IT IS)."""
    from studio import render_parts as RP
    if rounds is None:                                   # (Muse autopilot, 2026-12-14) RONA_DOCTOR_ROUNDS: 1 on a slow CPU, where a
        v = (os.environ.get("RONA_DOCTOR_ROUNDS") or "").strip()   # round re-renders parts for an hour or two (default 2)
        rounds = int(v) if v.isdigit() and 0 < int(v) <= 5 else 2
    rep = diagnose(slug)
    tried, left, checked = [], [], None                  # checked = the parts the last diagnose looked at (None = all of them)

    def leave(i, why):
        left.append(dict(i, left=why))
        print(f"[doctor] left as it is: {i['kind']} at {i['t0']:.1f} s (part {i['part']}, shot {i['shot'] or '-'}) - {why}", flush=True)
    for rnd in range(1, rounds + 1):
        for i in rep["issues"]:
            if any(_same(i, t) for t in tried) and not any(_same(i, x) for x in left):
                leave(i, "still there, at the same seconds, after its part was rendered again - once more would not change it")
        issues = [i for i in rep["issues"] if not any(_same(i, x) for x in left)]
        if not issues and not rep["mismatched_parts"]:
            break
        print(f"[doctor] round {rnd}: {summary(dict(rep, issues=issues, counts=_counts(issues)))}", flush=True)
        shot_ids = sorted({i["shot"] for i in issues if i["cause"] == "shot" and i["shot"] is not None}, key=str)
        changed = set()
        if shot_ids:
            before = {str(x): json.dumps((_j(_proj(slug, "sources.json"), {}) or {}).get(str(x)), sort_keys=True) for x in shot_ids}
            recut, cwd = set(), os.getcwd()
            try:
                os.chdir(ROOT)                           # (clean_cuts and review read projects/<slug> from the repo folder)
                try:
                    from studio import clean_cuts
                    recut = {str(f[0]) for f in clean_cuts.run(slug, True)[0]}   # re-cut windows that hold a source cut / black flash
                except SystemExit:
                    pass
                ran_out = sorted({i["shot"] for i in issues if i["cause"] == "shot" and i.get("ran_out") and i["shot"] is not None}, key=str)
                if ran_out:
                    from studio import review
                    review.fill(slug, [int(x) for x in ran_out])   # (plan ids are ints: "12" raised KeyError; a plan card is never one)
            finally:
                os.chdir(cwd)
            reg = _j(_proj(slug, "sources.json"), {}) or {}
            changed = {x for x in shot_ids if str(x) in recut or json.dumps(reg.get(str(x)), sort_keys=True) != before[str(x)]}
        todo, slow = set(), set()
        for i in issues:
            if i["cause"] == "shot" and i["shot"] not in changed:       # the same window rendered again shows the same frames
                leave(i, "it is in the shot's own clip and neither a re-cut nor a fill could change it: give the shot another window or clip")
                continue
            (slow if i["cause"] == "render" else todo).update(i["fix_parts"])
            tried.append(i)
        todo |= set(k for p in rep["parts"] if p.get("dur", 0) == 0 for k in [p["k"]])
        ok, whole, normal = True, False, sorted(todo - slow)
        if normal:
            print(f"[doctor] re-rendering part(s) {normal}", flush=True)
            ok = RP.run(slug, only=normal, doctor=False)
        if slow and ok is not False:
            print(f"[doctor] re-rendering part(s) {sorted(slow)} one at a time with half the Chrome workers (memory)", flush=True)
            # (its own count, not RONA_RENDER_WORKERS in os.environ: that switch is read from .env first since overheat Ship A,
            # 2026-11-12 - a member's .env line would have beaten the doctor's half)
            RP.DOCTOR_WORKERS.append(max(2, RP._workers(1) // 2))
            try:
                ok = RP.run(slug, jobs=1, only=sorted(slow), doctor=False)
            finally:
                RP.DOCTOR_WORKERS.pop()
        if ok is False:                                  # the shot timings changed (review fill split a shot): a full render
            print("[doctor] the shot timings changed - rendering the whole video again", flush=True)
            ok, whole = RP.run(slug, doctor=False), True
        redone = todo | slow
        if not redone and not rep["mismatched_parts"]:
            break                                        # nothing that rendering again could change
        checked = None if whole or changed or not redone else set(redone)     # review fill may move shots: check it all
        rep = diagnose(slug) if checked is None else diagnose(slug, only_parts=redone)
        if rep["mismatched_parts"]:
            print(f"[doctor] parts {rep['mismatched_parts']} were encoded with other settings - joining again re-encoded", flush=True)
            rejoin(slug, reencode=True)
            rep, checked = diagnose(slug), None
    for x in left:                                       # every problem once; the ones left as they are say why
        same = next((i for i in rep["issues"] if _same(i, x)), None)
        if same is not None:
            same.setdefault("left", x["left"])
        elif checked is not None and not any(p["k"] in checked and p["start"] - 1 <= x["t0"] and x["t1"] <= p["end"] + 1
                                             for p in rep["parts"]):
            rep["issues"].append(x)                      # the last check did not read ALL its seconds: it is still there (by the last
            # check's parts - a whole re-render may have numbered them anew; ALL: that check reads a part + 1 s and needs 0.5 s of a
            # freeze inside it - one starting 0.6 s past the part's end was dropped by its start alone and the video called clean)
    if left:
        rep["issues"].sort(key=lambda i: i["t0"])
        rep["counts"] = _counts(rep["issues"])
        _write(slug, rep)
    print(summary(rep), flush=True)
    return rep


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    v = a[a.index("--video") + 1] if "--video" in a else None
    r = fix(a[0]) if "--fix" in a else diagnose(a[0], v)
    if "--fix" not in a:
        print(summary(r))
        print(open(_proj(a[0], "out", "doctor.md"), encoding="utf-8").read())
