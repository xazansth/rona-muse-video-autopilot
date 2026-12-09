# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""FAST EXPORT: a long-form catalog video whose edit is ready goes to Premiere Pro or CapCut WITHOUT the full render - the member
exports it there.

  python -m studio.fastexport <slug> [--premiere | --capcut] [--zip] [--parts N] [--jobs J] [--png] [--auto-sound] [--force]
  python -m studio.fastexport <slug> --check        is the edit ready? what would it cost? (nothing is built)

The normal finish (studio.render_parts -> sounddesign apply -> studio.premiere / studio.capcut) stays the default. Fast export is the
other finish, offered on long-form catalog videos when the member wants the video fast or edits in Premiere anyway:
  1. the parts are built exactly like a render (render_parts.build_parts, engine sounds off - the sound pass places every sound);
  2. only the GRAPHICS are rendered, transparent, and only where something moves (studio/fastx.py: a still stretch is one picture);
  3. the sound pass mixes and masters the voice + music + sound effects without a video (sounddesign.apply audio_only, -14 LUFS);
  4. the Premiere project: V1 the clean clips with the renderer's camera (Scale / Center keyframes), V2 the light leaks / film burns
     (Screen blend, opacity keyframes), V3 the graphics (ProRes 4444 .mov with transparency where the footage shows through,
     H.264 where the frame is whole, a PNG where nothing moves), V4 the vignette (one PNG), A1 the mastered mix, then the stems
     (voice, music, effects - switched off),
     captions.srt, READ_ME.txt (how to export: File > Export > Media, H.264, Match Source - High bitrate), CREDITS.txt.
  -> projects/<slug>/out/fast/<slug>_fast_premiere/ (+ .zip with --zip; the page streams the zip).
  --capcut: the same model as a real CapCut desktop project on this computer (studio/capcut.py export_model): CapCut -> Projects ->
     "<title> (fast)", V1 the clean clips + camera (Scale / Position keyframes), V2 the leaks with CapCut's Screen blend and their fades
     as Opacity keyframes, V3 the ProRes 4444 graphics, V4 the vignette PNG, A1 the mastered mix, the stems under it muted; its kit in
     projects/<slug>/out/capcut/<name>/ (like every CapCut kit), the record in out/fast/capcut.json. Checked in CapCut 9.6.0 for Windows
     before it was built (2026-10-27, tools/capcut_fx_probe.py): ProRes 4444 transparency (also half-transparent pixels) over a clip,
     the Screen entry (CapCut keeps it and its ids when it saves), a transparent PNG. CapCut's checks (found, closed, a project of the
     member's own to copy the format from, not encrypted) run BEFORE the render; when CapCut is open at the end, the export waits for it
     to be closed (the card says so) instead of throwing the render away.
Refused in plain words: the edit is not ready (plan, footage, line check), a style whose colour grade is drawn on the footage itself
(Flight Test / Naval Power) or another engine (shorts, 3D, stickman, facecam ...), not enough free disk, a render or another export
of this video running, CapCut not usable (see above).
--png        transparent pieces as PNG-in-MOV instead of ProRes 4444 (about 3x smaller, no encode) - Premiere Pro 2022 shows
             their transparency as BLACK (seen on Rona's PC 2026-10-27), so only for an editor known to read it (ProRes = the default;
             refused with --capcut: CapCut was checked with ProRes 4444 only)
--auto-sound no sound design yet (sound/cues.json): the rule-based draft (sounddesign auto) instead of the sound-design agents
--force      the line check was done by hand (Claude checked every row) but the progress file does not say so
Progress: projects/<slug>/out/fast/state.json only (the page's card) - the request's job.json / progress.json are never touched.
A normal render of the same video (studio.render_parts: its lock from the build to the last QC step) and a Fast export refuse each other.
Check: python tools/fastexport_selftest.py (the studio's own check - a member's copy may not have it once releases leave the tests out:
an export that looks wrong goes to Rona with the bug button)"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, re, shutil, subprocess, sys, threading, time, traceback, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
from studio import fastx as FX                      # noqa: E402
from studio import premiere as PR                   # noqa: E402

VERSION = 1
CAPCUT_PNG = "CapCut gets its transparent graphics as ProRes 4444 (the only kind checked in CapCut): leave --png out for --capcut."
CAPCUT_WAIT_S = 1800                               # s: at the end, CapCut still open -> wait this long for the member to close it
# THE TIME ESTIMATE (both finishes to a Premiere project, on this PC) - seconds, measured on the owner's laptop (i5-12450H, 12 threads,
# 24 GB, RTX 3050 + NVENC) with tools/fastexport_selftest.py (2026-10-27: synthetic 45 s edits in 1 and 14 parts, _rc_dutch = 3 min of
# real footage in 3 parts) and a 23-minute real render (28 parts, 2 at a time: ~6 min a round). Every Fast export on a PC adds
# its own numbers (projects/.fastexport_speed.json: seconds per graphics frame, the reel's share per style) and the next estimate uses them.
BUILD_PART, BUILD_S = 1.5, 0.35                    # both finishes: slice + hf_build (per part, per second of video: clip normalising)
N_ROUND, N_FRAME = 15.0, 0.096                     # normal render: per round of parts at once + per frame (every Chrome worker busy;
                                                   # real footage: the 23-minute render, ~5 min a round of two 49 s parts)
N_AFTER_S = 0.25                                   # per second of video after the render: join + QC + the sound pass on the video
P_FIX = 10.0                                       # the Premiere export without its editing copy
EDIT_COPY_X = (0.33, 1.0)                          # its editing copy: x the video's length (NVENC, libx264 - every Mac)
F_ROUND, F_FRAME = 10.0, 0.17                      # graphics reel: per round + per captured frame (PNG with alpha: measured 0.17 s,
                                                   # ~2x a normal frame; 11 Chrome workers instead of 8 were no faster)
F_PIECE = 0.02                                     # per reel frame: its alpha read + the pieces written
F_CLIP = 1.2                                       # per footage clip the graphics page plays: its true-colour copy
F_PROJECT = 15.0                                   # the Premiere project (+ the sound pass's tail; it runs during the graphics)
SHARE_K = {"": 0.67, "deepdive": 0.67, "caprae": 1.0, "documentary": 0.9}   # the pages' reel / the plan's estimate (_share), measured
SHARE_K_DEFAULT = 0.9                              # a style not measured yet: assume most of its graphics move
SPEED_FILE = os.path.join(PROJ, ".fastexport_speed.json")   # this PC only (projects/ is never shipped)


class FastExportError(PR.ExportError):
    """a plain-words reason the fast export cannot be made"""


def _j(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8-sig"))
    except (OSError, ValueError):
        return d


def P(slug, *a):
    return os.path.join(PROJ, slug, *a)


def folder(slug):
    return P(slug, "out", "fast", f"{_name(slug)}_premiere")


def _name(slug):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", f"{slug}_fast").strip("-")[:90]


# ------------------------------------------------------------------ is the edit ready? (the refusals)
def theme_grade(plan):
    """the CSS lines that grade the footage itself in this plan's theme ([] = none: Fast export can carry it)"""
    if not plan.get("motion"):
        return []
    try:
        from studio import motion as M
        th = M.THEMES.get(plan.get("theme")) or M.THEMES.get(M.DEFAULT_THEME) or {}
        return FX.footage_rules(f"<style>{th.get('css', '')}</style>")["grade"]
    except Exception:                                # noqa: BLE001 - a broken user style: the page check catches it later
        return []


def readiness(slug, force=False, auto_sound=False, mode="fast"):
    """(ok, [plain reasons it is not ready], facts) - nothing is changed. mode "render" = the Cloud render's check (studio/cloud.py):
    the same edit-ready refusals, but a style whose colour grade is drawn on the footage is fine (the box renders the whole
    picture), no Fast-export disk rule (the cloud run has its own) and only a LIVE render counts as busy (its lock, the page's own
    pipeline, a finished render newer than the edit) - not the 5-minute progress.json / render.log signs, which a stopped cloud run
    leaves behind and which would refuse its own resume"""
    why, facts = [], {}
    what = "Fast export" if mode == "fast" else "Cloud render"
    if not slug or not re.fullmatch(r"[\w.-]+", slug) or not os.path.isdir(P(slug)):
        return False, [f"there is no project called {slug!r}"], facts
    plan = _j(P(slug, "plan.json")) or {}
    job = _j(P(slug, "job.json")) or {}
    if job.get("kind"):
        return False, [f"{what} is made for long-form catalog videos - this is a {job['kind']} request"], facts
    if not plan.get("shots"):
        other = [n for n in ("shorts.json", "scene.json", "doc.json", "facecam.json", "clips.json") if os.path.exists(P(slug, n))]
        return False, [f"{what} is made for long-form catalog videos - " + (f"this project is another kind ({other[0]})" if other else
                                                                                 "this project has no edit yet (no plan.json)")], facts
    wd = _j(P(slug, "words.json")) or {}
    if not wd.get("duration") or not wd.get("audio"):
        why.append("the voice-over is not transcribed yet (words.json)")
    reg = _j(P(slug, "sources.json"), {}) or {}
    shots = plan["shots"]
    need = [s for s in shots if s.get("kind") in ("video", "image", "screenshot")]
    missing = [s["id"] for s in need if not (reg.get(str(s["id"])) or {}).get("file")]           # no footage at all: drawn as a card
    gone = [s["id"] for s in need if (reg.get(str(s["id"])) or {}).get("file") and not os.path.isfile(P(slug, reg[str(s["id"])]["file"]))]
    if missing and len(missing) > max(2, len(need) // 10):
        why.append(f"the footage is not there yet ({len(missing)} of {len(need)} shots have no clip on this computer)")
    if gone:                                         # a registered clip whose file is gone: the build stops on it (hf_build.norm_video)
        why.append(f"the clip of shot{'s' if len(gone) > 1 else ''} {', '.join(map(str, gone[:12]))}{' ...' if len(gone) > 12 else ''} "
                   "is listed in sources.json but the file is not on this computer any more (deleted or moved) - fetch / place "
                   f"{'those shots' if len(gone) > 1 else 'that shot'} again first")
    facts["missing"], facts["gone"] = missing, gone
    try:                                             # another creator's GTA gameplay the video may not use (an opt-out after place)
        from studio import gtacue as GC
        cw = GC.creator_problem(slug)
    except Exception:                                # noqa: BLE001 - never a stop for any other reason
        cw = None
    if cw:
        why.append(cw)
    prog = (_j(P(slug, "progress.json")) or {}).get("steps") or {}
    lc = (prog.get("linecheck") or {}).get("pct", 0) >= 100 or ((job.get("stages") or {}).get("review") or {}).get("status") == "done"
    if not lc and not force:
        why.append("the line check is not done yet (every shot must show what is said over it) - finish it first")
    g = theme_grade(plan) if mode == "fast" else []
    if g:
        why.append(f"the {plan.get('theme')} look colours the footage itself ({g[0][:60]}) - Fast export cannot carry that yet: render "
                   "this video normally")
    from studio import sounddesign as S
    sfx = S.sfx_on(slug)
    facts["sfx"] = sfx
    cues = P(slug, "sound", "cues.json")
    if sfx and not os.path.isfile(cues) and not auto_sound:
        why.append("the sound design is not done yet (sound/cues.json): run the sound-design agents (sounddesign brief / gaps), or "
                   "use --auto-sound for the rule-based draft")
    elif sfx and os.path.isfile(cues) and not auto_sound:
        try:                                         # quiet=True prints nothing (never a sys.stdout swap: the page calls this from
            ok = S.check(slug, quiet=True)           # request threads, and redirect_stdout is process-wide)
        except (SystemExit, Exception):              # noqa: BLE001
            ok = False
        if not ok:
            why.append("sound/cues.json still has problems: python -m studio.sounddesign check " + slug)
    busy = render_busy(slug, job, signs=mode == "fast")
    facts["busy"] = busy                             # (2026-11-19, bug mwn1ggm8: the cloud card tells "busy" from "not edited yet")
    if busy:
        why.append(busy)
    facts["estimate"] = estimate(slug, plan, wd)
    free = shutil.disk_usage(PROJ).free
    facts["free_gb"] = round(free / 2**30, 1)
    if mode == "fast" and free < facts["estimate"]["disk_gb"] * 2**30:
        why.append(f"not enough free disk space: about {facts['estimate']['disk_gb']:.1f} GB is needed, {free / 2**30:.1f} GB is free "
                   "(Free up disk space, then try again)")
    return not why, why, facts


def _age(path):
    try:
        return time.time() - os.path.getmtime(path)
    except OSError:
        return 1e9


def render_busy(slug, job=None, signs=True):
    """a plain reason when the normal finish of this video is running or done (None = free): both rebuild projects/<slug>_pK and
    write the sound pass's files. A render (studio.render_parts) holds its lock from the build to its last QC step; older signs too:
    progress.json at build / render / QC (not finished, written in the last 5 min), render.log written in the last 5 min, the studio's
    own pipeline (a page request) running this request, and a finished render newer than the edit"""
    from studio import render_parts as RP
    if RP.render_locks(slug):
        return "a render of this video is running right now - wait for it (or use its finished video)"
    pr = (_j(P(slug, "progress.json")) or {}) if signs else {}
    st = (pr.get("steps") or {}).get(pr.get("current") or "", {})
    if pr.get("current") in ("build", "render", "qc") and st.get("pct", 0) < 100 and _age(P(slug, "progress.json")) < 300:
        return "a render of this video is running right now (its build / render / final check) - wait for it (or use its finished video)"
    if signs and _age(P(slug, "render.log")) < 300:
        return "a render of this video was busy a moment ago (render.log) - wait for it to finish (or use its finished video)"
    job = job if job is not None else (_j(P(slug, "job.json")) or {})
    page_run = (job.get("options") or {}).get("runner") not in (None, "claude")      # the studio's own pipeline (not the console)
    if job.get("status") in ("running", "queued") and page_run and _age(P(slug, "job.json")) < 12 * 3600:
        return "the studio's own pipeline is making this video right now - wait for it to finish"
    fin = P(slug, "out", f"{slug}.mp4")
    if os.path.isfile(fin) and _age(fin) < min(_age(P(slug, n)) for n in ("plan.json", "sources.json", "words.json")):
        return (f"this video is already rendered (out/{slug}.mp4, newer than the edit): finish it the normal way (the sound pass), then "
                "My videos -> Download for Premiere Pro")
    return None


# ------------------------------------------------------------------ how long (measured model, see NORMAL_* / FAST_*)
def _share(plan, wd):
    """the part of the video's frames the graphics reel captures (an estimate from the plan: graphics windows + transitions; the
    real number comes from the pages, studio/fastx.py)"""
    total = float(wd.get("duration") or 0) + 0.4
    shots = plan.get("shots") or []
    words = (wd.get("words") or [])
    wins = []
    from studio import stylekeys as SK
    cutg = SK.cut_grammar(plan, shots, log=None)       # a style's own cuts (studio/stylekeys.py): nothing before a hard cut
    from studio import flags as _FL                    # (2026-12-03) a photo treatment's window: only when it will be drawn
    fx_rec = plan.get("photofx")                       # (the switch on + the plan's record {"v": 1} - studio/photofx.py)
    fx_on = _FL.photofx() and isinstance(fx_rec, dict) and fx_rec.get("v") == 1 and not isinstance(fx_rec.get("v"), bool)
    fd_wins, fd_off = [], set()                        # (image engine 2a) design on the footage (studio/footdesign.py): its elements'
    if _FL.footdesign() and isinstance(plan.get("footdesign"), dict):   # moving windows; the planned overlays it drew again or left out
        try:                                           # have none of their own
            from studio import footdesign as _FD
            fd_wins, fd_off = _FD.share(plan)
        except Exception:                              # noqa: BLE001 - an estimate: the overlays as planned
            fd_wins, fd_off = [], set()
    wins += fd_wins
    for i, s in enumerate(shots):
        st = float(s.get("start", 0)) if i else 0.0
        en = float(shots[i + 1]["start"]) if i + 1 < len(shots) else total
        if s.get("template") or s.get("kind") == "card" or s.get("layout") == "inset" or (fx_on and isinstance(s.get("photofx"), dict)):
            wins.append((st - 0.5, en + 0.3))
        hard, ln = SK.entry(plan, cutg, s, i)
        if i and not hard:
            wins.append((st - max(0.5, ln + 0.08), st + 0.05))
        for k_, ov in enumerate(s.get("overlays") or []):
            if (str(s.get("id")), k_, str(ov.get("type"))) in fd_off:
                continue
            for a, b in PR._lf_ov_windows(ov, st, en, words, bool(plan.get("motion"))):
                wins.append((a - 0.1, min(a + 1.4, b)))          # entrance + count-up; the still rest is one picture
                wins.append((max(a, b - 0.6), b + 0.1))          # exit
    t, cov = 0.0, 0.0
    for a, b in sorted((max(0.0, a), min(total, b)) for a, b in wins):
        a = max(a, t)
        if b > a:
            cov += b - a; t = b
    return max(0.25, min(1.0, cov / max(total, 1e-6) + 0.08))


def _speed():
    """this PC's own measurements from its earlier Fast exports (projects/.fastexport_speed.json): {"frame": s per graphics frame,
    "k": {style: the pages' reel / the plan's estimate}} - {} when there are none"""
    d = _j(SPEED_FILE, {}) or {}
    return d if isinstance(d, dict) else {}


def remember_speed(theme, plan_share, reel_share, frame_s):
    """after a Fast export: keep what it measured on this PC (a running mean, so one odd run does not swing the next estimate)"""
    d = _speed()
    k = dict(d.get("k") or {})
    if plan_share and reel_share is not None:
        r = max(0.2, min(1.4, reel_share / plan_share))
        key = theme or ""
        k[key] = round(r if key not in k else 0.5 * k[key] + 0.5 * r, 3)
    out = {"k": k, "n": int(d.get("n") or 0) + 1, "at": time.strftime("%Y-%m-%d %H:%M")}
    if frame_s:
        out["frame"] = round(frame_s if not d.get("frame") else 0.5 * float(d["frame"]) + 0.5 * frame_s, 4)
    elif d.get("frame"):
        out["frame"] = d["frame"]
    try:
        tmp = SPEED_FILE + f".{os.getpid()}.tmp"
        json.dump(out, open(tmp, "w", encoding="utf-8"))
        os.replace(tmp, SPEED_FILE)
    except OSError:
        pass
    return out


def estimate(slug, plan=None, wd=None, parts=None):
    """{"fast_min", "normal_min", "parts", "jobs", "share", "disk_gb", "seconds"} - minutes on this PC for both finishes, each up to the
    Premiere project (the normal one: render + QC + sound pass + Premiere export with its editing copy). share = the part of the frames
    the graphics reel renders (the plan's windows x the measured ratio for this style; >= 85 % = every frame, like fastx IDENTITY)"""
    from studio import render_parts as RP
    plan = plan or _j(P(slug, "plan.json")) or {}
    wd = wd or _j(P(slug, "words.json")) or {}
    total = float(wd.get("duration") or 0) + 0.4
    parts = parts or (RP.default_parts(plan) if plan.get("shots") else 1)
    jobs = max(1, min(RP.auto_jobs(), parts))
    nf = total * 30
    me = _speed()
    theme = (plan.get("theme") or "") if plan.get("motion") else ""
    k = (me.get("k") or {}).get(theme) or SHARE_K.get(theme, SHARE_K_DEFAULT)
    share = min(1.0, k * _share(plan, wd))
    share = 1.0 if share >= FX.IDENTITY else share
    speed = 12.0 / max(4, os.cpu_count() or 4)                      # the per-frame costs were measured on 12 threads
    rounds = math.ceil(parts / jobs)
    try:
        from studio import enc
        nv = enc.nvenc()
    except Exception:                                # noqa: BLE001
        nv = False
    shots = plan.get("shots") or []
    played = ([s for s in shots if s.get("template")] if plan.get("cuts_only") else
              [s for s in shots if s.get("kind") == "video"])       # the footage the graphics page plays (transitions, template backdrops)
    clips = len(played)
    build = parts * BUILD_PART + total * BUILD_S
    normal = (build + rounds * N_ROUND + nf * N_FRAME * speed + total * N_AFTER_S + P_FIX + total * EDIT_COPY_X[0 if nv else 1])
    f_frame = float(me.get("frame") or F_FRAME * speed)
    reel = nf * share
    fast = build + clips * F_CLIP + rounds * F_ROUND + reel * f_frame + reel * F_PIECE + F_PROJECT
    tc = tc_bytes(slug, played)
    disk = (jobs * (reel / parts) * 0.45e6 * 2 + reel * 0.25e6 + tc) / 2**30 + 1.0
    return {"fast_min": round(fast / 60, 1), "normal_min": round(normal / 60, 1), "parts": parts, "jobs": jobs, "share": round(share, 2),
            "disk_gb": round(disk, 1), "tc_gb": round(tc / 2**30, 2), "seconds": round(total, 1), "measured_here": bool(me.get("frame"))}


TC_X = FX.TC_X                                      # a true-colour copy (fastx.true_colour: crf 12) / its clip, measured on real footage


def tc_bytes(slug, shots):
    """the disk the true-colour copies of these shots' clips take while the graphics render (fastx.true_colour; deleted part by part
    once a part's pieces are made): TC_X x each registered clip (the part's normalised copy when it is built already)"""
    reg = _j(P(slug, "sources.json"), {}) or {}
    n = 0
    for s in shots:
        f = (reg.get(str(s.get("id"))) or {}).get("file")
        if f and os.path.isfile(P(slug, f)) and (reg.get(str(s.get("id"))) or {}).get("kind", "video") == "video":
            n += os.path.getsize(P(slug, f))
    return TC_X * n


# ------------------------------------------------------------------ state for the page (projects/<slug>/out/fast/state.json)
def _state_path(slug):
    return P(slug, "out", "fast", "state.json")


def set_state(slug, **kw):
    p = _state_path(slug)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    d = dict(_j(p, {}) or {}, **kw, at=time.time())
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"))
    for i in range(10):
        try:
            os.replace(tmp, p); break
        except PermissionError:
            time.sleep(0.05 * (i + 1))
    return d


def capcut_path(slug):
    """the record of the last Fast export to CapCut (the project lives in CapCut, its kit in out/capcut/<name>/)"""
    return P(slug, "out", "fast", "capcut.json")


def _ready_premiere(slug):
    m = _j(os.path.join(folder(slug), "manifest.json"))
    if m and m.get("v") == VERSION and os.path.isfile(os.path.join(folder(slug), "timeline.xml")):
        return {"state": "ready", "editor": "premiere", "pct": 100, "mb": round(m.get("bytes", 0) / 2**20), "plain": m.get("plain", []),
                "folder": folder(slug), "seconds": m.get("seconds"), "stale": m.get("inputs") != inputs_sig(slug), "built": m.get("built", "")}
    return None


def _ready_capcut(slug):
    """the CapCut project of the last Fast export to CapCut - while it is still in CapCut (deleted there = none). On a Mac only one that
    carries its own copy of its clips (studio/capcut.py media_inside): one made before that reads the studio folder, every clip red in
    CapCut for Mac - the card offers Fast export to CapCut again"""
    m = _j(capcut_path(slug))
    if m and m.get("v") == VERSION and os.path.isdir(m.get("draft_folder") or "") and os.path.isdir(m.get("kit") or ""):
        from studio import capcut as CC
        if bool(m.get("inside")) != CC.media_inside():
            return None
        return {"state": "ready", "editor": "capcut", "pct": 100, "name": m.get("name"), "plain": m.get("plain", []), "folder": m.get("kit"),
                "seconds": m.get("seconds"), "stale": m.get("inputs") != inputs_sig(slug), "built": m.get("built", "")}
    return None


def state(slug):
    """what the page shows: none | building (pct, detail, editor) | ready (editor premiere: folder, mb / capcut: name, folder = its kit;
    plain, stale) | error - the editor of the last export (state.json), else the newest finished one"""
    d = _j(_state_path(slug), {}) or {}
    if d.get("state") == "building" and time.time() - d.get("at", 0) > (STATE_GRACE if d.get("pid") else 600) and not _alive(d.get("pid")):
        why = _log_tail(slug, d.get("at", 0))         # the page's run logs to out/fast/fast.log: its last line says why (a licence ...)
        d = {"state": "error", "editor": d.get("editor"),
             "error": (f"The fast export stopped: {why}" if why else
                       "The fast export stopped before the end (did the studio or the PC restart?) - click again.")}
    if d.get("state") in (None, "ready"):
        got = {"premiere": _ready_premiere(slug), "capcut": _ready_capcut(slug)}
        r = got.get(d.get("editor")) or max((x for x in got.values() if x), key=lambda x: x["built"], default=None)
        if r:
            d = r
        elif d.get("state") == "ready":
            d = {"state": "none"}
    return d or {"state": "none"}


STATE_GRACE = 8                                    # s: a "building" export whose process is gone shows as stopped after this


def _log_tail(slug, since):
    """the last line of the page's run log (out/fast/fast.log) when it was written by this run (None otherwise)"""
    p = P(slug, "out", "fast", "fast.log")
    try:
        if os.path.getmtime(p) < since - 60:
            return None
        lines = [x.strip() for x in open(p, encoding="utf-8", errors="replace").read().splitlines()[-40:] if x.strip()]
    except OSError:
        return None
    return lines[-1][:200] if lines else None


def fail_state(slug, error):
    """record an error for the page - unless another live process is building this export (a 2nd run refused at its lock must not
    hide the 1st one's progress); the process the page started may be our parent (Windows' venv launcher)"""
    d = _j(_state_path(slug), {}) or {}
    pid = d.get("pid")
    if d.get("state") == "building" and pid and int(pid) not in (os.getpid(), os.getppid()) and _alive(pid):
        return None
    return set_state(slug, state="error", error=error, pid=None)


def _alive(pid):
    if not pid:
        return False
    try:
        if os.name == "nt":
            r = subprocess.run(["tasklist", "/FI", f"PID eq {int(pid)}", "/NH"], capture_output=True, text=True)
            return str(pid) in r.stdout
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError):
        return False


def inputs_sig(slug):
    """what the export was made from: the edit, the footage list, the voice, the sound design"""
    out = []
    for n in ("plan.json", "sources.json", "words.json", os.path.join("sound", "cues.json")):
        try:
            st = os.stat(P(slug, n))
            out.append(f"{n}:{int(st.st_mtime)}:{st.st_size}")
        except OSError:
            out.append(f"{n}:-")
    return "|".join(out)


# ------------------------------------------------------------------ the Premiere model without a finished video
class FastJob:
    """premiere.Job for an edit that has no finished video"""

    def __init__(self, slug, carrier):
        self.slug, self.clip, self.video = slug, None, None
        self.rel = f"{slug}/out/fast"
        self.sslug = slug
        self.pre = carrier
        self.name = _name(slug)
        job = _j(P(slug, "job.json")) or {}
        self.title = job.get("title") or slug

    def P(self, *a):
        return P(self.slug, *a)

    def engine(self):
        return "long-form"


class FastCtx(PR.Ctx):
    """premiere.Ctx with the sound pass's master as the 'finished' sound and the plan's clock (no part lateness: nothing was rendered)"""

    def __init__(self, job, master, dur):
        from studio import sounddesign as S
        self.job, self.P = job, job.P
        self.final = master
        self.dur = self.fdur = dur
        self.w, self.h, self.fps = 1920, 1080, 30
        self.notes, self.plain = [], []
        self.S = S
        try:
            self.words = S._words(job.sslug)
        except (SystemExit, Exception):              # noqa: BLE001
            self.words = []
        self.cuts = self._cuts()
        self.tmap = None
        self.chrome, self.persist, self.edit_copy = [], [], None
        self.fast, self.engine = True, "long-form"

    def slice(self, t0, t1, name=None):              # no finished video: a hole on V1 (the graphics track draws that moment)
        return PR.vclip(self.final, t0, t1, t0, name=name or "hole", rendered=True)


def page_grid(slug, offs):
    """plan time -> the timeline frame where the graphics pages show it: part k's local time (studio.slice: round(t - off, 3)) from
    the part's first frame F0_k, on the first frame at or after it (HyperFrames shows an element while start <= time < end). The V3
    pieces lie on this grid; V1's cuts must too, or a cut whose time falls in the first half of a frame leaves one frame between
    the shot before (its clip ended on the rounded frame) and a card / web card / template drawn on V3 (from the page's frame):
    a black frame in the editor"""
    rows = sorted(offs, key=lambda r: r[1])
    end = rows[-1][2] + rows[-1][3]

    def F(t):
        k, off, F0, nf = next((r for r in reversed(rows) if r[1] <= t + 1e-6), rows[0])
        return max(0, min(end, F0 + FX.first_frame(max(0.0, round(t - off, 3)))))
    return F


def _page_media(slug, k):
    """{shot id: (data-start, data-media-start, data-duration, src, still)} of part k's picture elements (<video id="sN" class="clip
    media ..."> and, since 2026-11-23, <img id="sN" class="clip media">: still True)"""
    try:
        html = open(P(f"{slug}_p{k}", "hf", "index.html"), encoding="utf-8").read()
    except OSError:
        return {}
    out = {}
    for m in re.finditer(r'<(video|img)\b[^>]*\sid="s([\w-]+)"[^>]*>', html):
        tag = m.group(0)
        if "media" in (FX._attr(tag, "class") or "").split() and FX._attr(tag, "data-start") is not None:
            out[m.group(2)] = (float(FX._attr(tag, "data-start")), float(FX._attr(tag, "data-media-start") or 0),
                               float(FX._attr(tag, "data-duration") or 0), FX._attr(tag, "src") or "", m.group(1) == "img")
    return out


def held_pieces(slug, offs):
    """(2026-11-23) the stretches a page's picture element plays past its own shot: hf_build holds the picture next to a shot with no
    footage (_no_empty_cards - the shot before runs on, the shot after's picture comes in early, the style's backdrop loop) - an
    element whose window runs past its own shot's end in its part's plan (a holder), or one whose shot has no file in the part's
    sources.json (it plays another shot's picture, or the backdrop). pic_longform cuts V1 on the plan's shots, so a held shot was a
    hole on V1 (no file) and the graphics page leaves footage out: black where a card used to be drawn. -> V1 clips of the page's
    own normalised file (projects/<slug>_p<k>/hf/media/...) over each element's stretch - from its shot's cut to its end - on the
    page's frame grid at the frame the page shows (fastx.media_frame, as snap_v1); an <img> = a still. [] = nothing held"""
    if not offs:
        return []
    F = page_grid(slug, offs)
    out = []
    for k, off, F0, _nf in offs:
        pd = P(f"{slug}_p{k}")
        shots = [s for s in ((_j(os.path.join(pd, "plan.json")) or {}).get("shots") or []) if isinstance(s, dict) and "id" in s]
        if not shots:
            continue
        reg = _j(os.path.join(pd, "sources.json"), {}) or {}
        total = float((_j(os.path.join(pd, "words.json")) or {}).get("duration") or 0) + 0.4
        st = {str(s["id"]): (0.0 if i == 0 else float(s.get("start") or 0)) for i, s in enumerate(shots)}
        en = {str(s["id"]): (float(shots[i + 1].get("start") or 0) if i + 1 < len(shots) else total) for i, s in enumerate(shots)}
        for sid, (ds, ms, dd, src, still) in _page_media(slug, k).items():
            if sid not in st or not src:
                continue
            if not (ds + dd > en[sid] + 0.05 or not (reg.get(sid) or {}).get("file")):
                continue
            a0, a1 = F(off + st[sid]), F(off + ds + dd)
            path = os.path.join(pd, "hf", *src.split("/"))
            if a1 <= a0 or not os.path.isfile(path):
                continue
            out.append(PR.vclip(path, a0 / FX.FPS, a1 / FX.FPS, 0.0 if still else FX.media_frame(ms, ds, a0 - F0) / FX.FPS,
                                f"shot {sid} - the picture it holds over the shots with no footage",
                                **({"still": True} if still else {})))
    return out


def with_held(clips, pieces):
    """V1's clean clips with the held pieces in (held_pieces): a piece replaces what pic_longform put inside its stretch (the holder's
    own clip - its camera goes with it - and the held shots' holes), a clip reaching into it is trimmed at its edge. No piece: the
    same list, untouched"""
    if not pieces:
        return clips
    out = []
    for c in clips:
        for p in pieces:
            if c["t1"] <= p["t0"] + 1e-6 or c["t0"] >= p["t1"] - 1e-6:
                continue
            if abs(c["t0"] - p["t0"]) < 1e-6 and c.get("cam") and not p.get("cam"):
                p.update({k: c[k] for k in ("cam", "cam_steps", "cam_still") if k in c})   # (its own shot's camera on the piece)
            if c["t0"] < p["t0"] - 1e-6:                 # (it starts before the piece: it ends where the piece starts)
                c = dict(c, t1=p["t0"])
            else:                                        # (inside / reaching past its end: what is left after it)
                cut = p["t1"] - c["t0"]
                c = dict(c, t0=p["t1"], a=c["a"] + (0.0 if c.get("still") else cut * c.get("speed", 1.0)))
            if c["t1"] - c["t0"] < 0.5 / FX.FPS:
                break
        else:
            out.append(c)
    return out + list(pieces)


def snap_v1(slug, clips, offs):
    """V1's clean clips on the page's frame grid (page_grid): both edges, and a clip the page plays itself (the part's normalised
    clip, hf/media/sN.mp4) starts on the exact source frame the page shows there (fastx.media_frame) - the footage under a V3 piece
    is then the page's, frame for frame"""
    F = page_grid(slug, offs)
    F0 = {k: f0 for k, _, f0, _ in offs}
    media, out = {}, []
    pat = re.compile(r"[\\/]" + re.escape(slug) + r"_p(\d+)[\\/]hf[\\/]media[\\/]s([\w-]+)\.mp4$")
    for c in clips:
        c = dict(c)
        a0, a1 = F(c["t0"]), F(c["t1"])
        m = pat.search(c["src"])
        sp = c.get("speed", 1.0)
        el = None
        if m and not c.get("still") and abs(sp - 1.0) < 1e-6 and int(m.group(1)) in F0:
            k = int(m.group(1))
            if k not in media:
                media[k] = _page_media(slug, k)
            el = media[k].get(m.group(2))
            fdb = os.path.basename(el[3]) if el else ""
            if fdb and re.fullmatch("s" + re.escape(m.group(2)) + r"_fdb[0-9a-f]{8}\.mp4", fdb) and os.path.isfile(
                    os.path.join(os.path.dirname(c["src"]), fdb)):
                c["src"] = os.path.join(os.path.dirname(c["src"]), fdb)   # (image engine 2b: the page's baked copy - every frame kept)
            if el:
                c["a"] = FX.media_frame(el[1], el[0], a0 - F0[k]) / FX.FPS
        if el is None and not c.get("still"):
            c["a"] = max(0.0, c["a"] + (a0 / FX.FPS - c["t0"]) * sp)
        c["t0"], c["t1"] = a0 / FX.FPS, a1 / FX.FPS
        if a1 > a0:
            out.append(c)
    return out


def build_model(slug, master, carrier, gfx_rows, burn_rows, dur, vig=None, say=print, offs=None):
    job = FastJob(slug, carrier)
    ctx = FastCtx(job, master, dur)
    v1, _ = PR.pic_longform(ctx)
    ctx.notes, ctx.plain = [], []                    # pic_longform's notes speak of a finished video
    clean = [c for c in v1 if not c.get("rendered")]
    if offs:
        clean = snap_v1(slug, clean, offs)
        clean = with_held(clean, held_pieces(slug, offs))   # (2026-11-23: a held stretch plays the page's picture - never black)
    v1 = PR._camera(PR._fill(clean, ctx, holes=True), ctx)
    v2 = [PR.vclip(r["file"], r["t0"] / 30, r["t1"] / 30, r["in"] / 30, r["name"], blend="screen", okeys=r["okeys"]) for r in burn_rows]
    v3 = []
    for r in gfx_rows:
        a, b = r["t0"] / 30, r["t1"] / 30
        if r["kind"] == "still":
            v3.append(PR.vclip(r["file"], a, b, 0.0, "graphics (still)", still=True, alpha=True, scale=100.0))
        else:
            v3.append(PR.vclip(r["file"], a, b, r["in"] / 30, "graphics" if r["kind"] == "alpha" else "graphics (whole frame)",
                               alpha=r["kind"] == "alpha", scale=100.0))
    ctx.v1_kind, ctx.v1_share = "clean", 0.0
    vtracks = [{"name": "Footage: every shot as the clean clip with the renderer's camera (Scale / Center keyframes)", "clips": v1},
               {"name": "Light leaks / film burns (Screen blend mode)", "clips": v2},
               {"name": "Graphics: titles, labels, counters, cards, transitions, stickers (transparent)", "clips": v3}]
    if vig:                                          # the renderer's vignette, on top of everything for the whole video
        vtracks.append({"name": "Vignette (the darker corners, one picture)",
                        "clips": [PR.vclip(vig, 0.0, dur, 0.0, "vignette", still=True, alpha=True, scale=100.0)]})
    lanes = PR.sound(ctx)
    alanes = []
    master_lane = None
    for name, clips, _on in lanes:
        if name.startswith("Finished sound"):
            master_lane = {"name": "Mastered mix (voice + music + sound effects, -14 LUFS)", "clips": [dict(c, enabled=True, name="mastered mix")
                                                                                                   for c in clips]}
            continue
        alanes.append({"name": f"{name} (switched off - the mastered mix holds it)", "clips": [dict(c, enabled=False) for c in clips]})
    if master_lane is None:
        raise FastExportError("the mastered sound is missing")
    alanes.insert(0, master_lane)
    marks = PR.markers(ctx)
    return ctx, vtracks, alanes, marks


def readme(ctx, vtracks, alanes, name, plan, stats):
    caps = bool(plan.get("captions") or plan.get("word_captions"))
    a_rows = [f"  A{n}  {ln['name']}" + ("  (empty)" if not ln["clips"] else "") for n, ln in enumerate(alanes, 1)]
    v_rows = [f"  V{k}  {t['name']}" + ("  (empty)" if not t["clips"] else "") for k, t in enumerate(vtracks, 1)]
    cg = (["Your video's captions are part of the graphics (V3) - do NOT add captions.srt on top (they would show twice)."] if caps else
          ["Your video had no captions. captions.srt holds the spoken words if you want some: File > Import > captions.srt, then drag it",
           "onto the timeline above the video tracks (Premiere lets you restyle them)."])
    return f"""{ctx.job.title} - Premiere Pro project (Fast export)
{'=' * 60}

This project was made WITHOUT rendering the video: only the graphics were rendered (with transparency), the footage and the sound
are the real files. You make the final video in Premiere - it uses your graphics card and is much faster than the studio's render.

OPEN IT IN PREMIERE PRO
  Made for Premiere Pro on Windows and Mac (the timeline format was tested with Premiere Pro 2022 on Windows).
  1. Unzip this folder anywhere you like (keep timeline.xml next to the media and audio folders).
  2. Open Premiere Pro, start a new project (or open yours).
  3. File > Import... and pick timeline.xml.  A sequence called "{name}" appears in your project: double-click it.
  4. If Premiere shows a "Link Media" window: click Locate, open the media folder of this export and pick the file it asks for.
     Premiere then finds every other file by itself ("Relink others automatically" stays ticked).
  5. Sequence > Sequence Settings: if "Composite in Linear Color" is ticked, untick it - the shades and soft shadows of the graphics
     then look exactly like the studio's.

EXPORT YOUR VIDEO
  File > Export > Media (Ctrl+M, Mac: Cmd+M) -> Format: H.264 -> Preset: Match Source - High bitrate -> pick the file name ->
  Export. That is the finished video, ready for YouTube.
  The sound is ALREADY MASTERED (-14 LUFS, YouTube's level): leave Effects > Loudness Normalization off.

WHAT IS ON EACH TRACK
{chr(10).join(v_rows)}
{chr(10).join(a_rows)}
  Markers on the timeline: every text, number, graphic and chapter moment (hover a marker to read it).

CAPTIONS
{chr(10).join('  ' + x for x in cg)}

GOOD TO KNOW
  - The graphics are pictures (not editable text). Where nothing moves for a while, V3 holds one picture (a PNG) for that stretch.
  - A transition into a shot (a fade, push, whip, zoom, blur) is drawn on V3 WITH the footage in it, for those few frames - so
    is any graphic that blends with the footage under it, and a light leak that flashes over a card. If you swap a clip on V1,
    look at those moments.
  - The footage plays in its own true HD colours (Rec. 709), the way Premiere reads the clips. The studio's own render reads them
    with the older SD colour formula, so on strong colours this export can look noticeably different from a studio render or the
    studio's preview (reds a little more orange, greens and blues shifted; muted footage barely changes). Inside this export
    everything matches: the moments drawn with their footage on V3 use the same true colours.
  - V3's pieces with transparency are ProRes 4444 .mov files (Premiere reads their transparency); whole frames are H.264 (.mp4).
    If a graphic ever shows on a black box instead of over the footage, tell Claude (and which version of Premiere you use).
  - To remix the sound: switch A1 off and the stems under it on (each is at its level in the mix; the mix's final loudness step
    is not in them - turn Loudness Normalization on when you export then).
  - Graphics rendered: {stats.get('reel', 0)} of {stats.get('frames', 0)} frames ({stats.get('share', 0):.0%}) - the rest are still pictures or the footage alone.
{''.join(f'  - {x}{chr(10)}' for x in ctx.notes)}
OTHER EDITORS
  CapCut: My videos -> "Fast export to CapCut" makes the same project directly in CapCut on this computer.
  DaVinci Resolve: not tested yet (it may open timeline.xml through File > Import > Timeline, the blend modes may not come along).

LICENCES
  The footage, music and sounds in this folder are for YOUR videos only: do not share or sell them as files.
  CREDITS.txt lists what needs a credit in your video description.
"""


def write_project(slug, ctx, vtracks, alanes, marks, stats, zip_=False, say=print, prog=lambda p, w: None, t_start=None):
    t_start = t_start or time.time()
    dst = folder(slug)
    tmp = f"{dst}.building-{uuid.uuid4().hex[:8]}"
    try:
        for sub in ("media", "audio", os.path.join("audio", "sfx")):
            os.makedirs(os.path.join(tmp, sub), exist_ok=True)
        M = PR.Media(tmp, big=None)                  # never re-cut: a graphics .mov keeps its transparency
        for c in [c for t in vtracks for c in t["clips"]] + [c for ln in alanes for c in ln["clips"]]:
            M.want(c)
        sfx_dirs = tuple(os.path.abspath(os.path.join(ROOT, "library", d)) + os.sep for d in ("sfx", "sfx_web", "sfx_local"))
        vids = {os.path.abspath(c["src"]) for t in vtracks for c in t["clips"]}
        fx = {os.path.abspath(c["src"]) for ln in alanes if ln["name"].startswith("SFX") for c in ln["clips"]}

        def sub_of(src):
            if src in vids:
                return "media"
            return "audio/sfx" if src.startswith(sfx_dirs) or src in fx else "audio"
        M.collect(sub_of, lambda i, n: prog(40 + int(35 * (i + 1) / max(n, 1)), "copying the media"))
        for t in vtracks:
            t["clips"] = [M.place(c) for c in t["clips"]]
        for ln in alanes:
            ln["clips"] = [M.place(c) for c in ln["clips"]]
        loud = PR.loud_copies(tmp, alanes, M)
        PR.probe_all([os.path.join(tmp, *c["file"].split("/")) for t in vtracks for c in t["clips"]] +
                     [os.path.join(tmp, *c["file"].split("/")) for ln in alanes for c in ln["clips"]])
        prog(80, "writing the timeline")
        X = PR.XML(ctx, tmp)
        seq = re.sub(r"\s+", " ", ctx.job.title).strip()[:80] or slug
        open(os.path.join(tmp, "timeline.xml"), "w", encoding="utf-8", newline="\n").write(X.build(seq, vtracks, alanes, marks))
        plan = _j(P(slug, "plan.json")) or {}
        open(os.path.join(tmp, "READ_ME.txt"), "w", encoding="utf-8", newline="\r\n").write(readme(ctx, vtracks, alanes, seq, plan, stats))
        open(os.path.join(tmp, "CREDITS.txt"), "w", encoding="utf-8", newline="\r\n").write(PR.credits(ctx))
        if ctx.words:
            open(os.path.join(tmp, "captions.srt"), "w", encoding="utf-8-sig", newline="\r\n").write(PR.captions(ctx.words, ctx.dur, plan=plan))
        size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(tmp) for f in fs)
        man = {"v": VERSION, "kind": "fast", "slug": slug, "title": ctx.job.title, "sequence": seq, "size": [ctx.w, ctx.h], "fps": ctx.fps,
               "duration": round(ctx.dur, 3), "built": time.strftime("%Y-%m-%d %H:%M:%S"), "seconds": round(time.time() - t_start, 1),
               "bytes": size, "inputs": inputs_sig(slug), "stats": stats, "plain": ctx.plain, "notes": ctx.notes, "loud_copies": loud,
               "gain_db": ctx.gain, "sfx_gain_db": ctx.sfx_gain, "master_db": ctx.master, "markers": len(marks),
               "tracks": {"video": [{"name": t["name"], "clips": len(t["clips"])} for t in vtracks],
                          "audio": [{"name": ln["name"], "clips": len(ln["clips"])} for ln in alanes]},
               "files": sorted({c["file"] for t in vtracks for c in t["clips"]} | {c["file"] for ln in alanes for c in ln["clips"]})}
        json.dump(man, open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        old = f"{dst}.old-{uuid.uuid4().hex[:8]}"
        try:
            if os.path.exists(dst):
                os.replace(dst, old)
            os.replace(tmp, dst)
        except PermissionError:
            if os.path.exists(old) and not os.path.exists(dst):
                os.replace(old, dst)
            raise FastExportError(f"the previous Premiere project of this video is still open in another program - close it, then try again: {dst}")
        shutil.rmtree(old, ignore_errors=True)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    if os.path.exists(dst + ".zip"):
        os.remove(dst + ".zip")
    if zip_:
        prog(90, "packing the zip")
        PR.make_zip(dst, dst + ".zip")
    say(f"{dst}  ({size / 2**20:.0f} MB)")
    for t in man["tracks"]["video"]:
        say(f"  video  {t['clips']:4d} clips  {t['name']}")
    for t in man["tracks"]["audio"]:
        say(f"  audio  {t['clips']:4d} clips  {t['name']}")
    return man


CAPCUT_LABELS = ("V1 Footage", "V2 Light leaks (Screen)", "V3 Graphics", "V4 Vignette")


def readme_capcut(ctx, vtracks, vrows, arows, name, tpl, kf, extra, notes, plan=None, stats=None):
    """the kit's READ_ME.txt for a Fast export to CapCut (studio/capcut.py export_model's readme_fn; plan / stats bound by write_capcut)"""
    from studio import capcut as CC
    plan, stats = plan or {}, stats or {}
    caps = bool(plan.get("captions") or plan.get("word_captions"))
    cg = (["Your video's captions are part of the graphics (V3) - do NOT import captions.srt on top (they would show twice)."] if caps else
          ["Your video had no captions. captions.srt holds the spoken words if you want some: Text > Import captions (newer CapCut:",
           "Captions > Import captions) and pick captions.srt from this folder - CapCut lets you restyle them."])
    cam = ("The push-ins, punch-ins, zooms and pans are on the V1 clips as keyframes (Scale and Position)." if kf else
           "No zoom or pan keyframes are on the clips" + (": your template project's CapCut format has none (each clip shows the framing "
                                                          "it starts with)." if not tpl.has_kf else "."))
    return f"""{ctx.job.title} - CapCut project "{name}" (Fast export)
{'=' * 60}

This project was made WITHOUT rendering the video: only the graphics were rendered (with transparency), the footage and the sound
are the real files. You make the final video in CapCut - it uses your graphics card and is much faster than the studio's render.

OPEN IT IN CAPCUT
  1. Open CapCut (desktop). Your project is under Projects: "{name}". Open it.
{CC.open_steps()}
  Made in the file format of your own CapCut project "{tpl.name}". Checked in CapCut 9.6 for Windows: the transparent graphics
  (ProRes 4444, also their soft edges and shadows) and the Screen blend of the light leaks.

MAKE YOUR VIDEO
  Export (top right) -> Resolution 1080p, Frame rate 30 fps, Format MP4 -> Export. That is the finished video, ready for YouTube.
  The sound is ALREADY MASTERED (-14 LUFS, YouTube's level): do not turn on any loudness normalisation.

WHAT IS ON EACH TRACK (in CapCut: the video tracks, then the audio tracks)
{chr(10).join(f"  {k}  {n}" + ("" if c else "  (empty - not in the project)") for k, n, c in vrows)}
{chr(10).join(f"  {k}  {n}" for k, n in arows)}
  Muted tracks hold their clips at volume 0: select the clips and raise Volume to hear them.

CAPTIONS
{chr(10).join('  ' + x for x in cg)}

GOOD TO KNOW
  - The graphics are pictures (not editable text). Where nothing moves for a while, V3 holds one picture (a PNG) for that stretch.
  - A transition into a shot (a fade, push, whip, zoom, blur) is drawn on V3 WITH the footage in it, for those few frames - so
    is any graphic that blends with the footage under it, and a light leak that flashes over a card. If you swap a clip on V1,
    look at those moments.
  - The black pieces on V1 sit where a whole graphics frame (V3) draws the picture: they hold every clip at its time (CapCut's main
    track closes gaps by itself). Leave them; replace one with a clip of your own only when you also remove the graphics above it.
  - The light leaks / film burns on V2 use CapCut's Screen blend (Video > Basic > Blend > Mode: Screen); their fades are Opacity
    keyframes.
  - {cam}
  - The footage plays in its own true HD colours (Rec. 709). The studio's own render reads them with the older SD colour formula,
    so on strong colours this export can look noticeably different from a studio render or the studio's preview (reds a little
    more orange, greens and blues shifted; muted footage barely changes). Inside this export everything matches.
  - To remix the sound: mute A1 and raise the volume of the stems under it (each is at its level in the mix; the mix's final
    loudness step is not in them).
  - Every video clip is muted (volume 0): the sound is on the audio tracks. markers.txt lists every text, number, graphic and
    chapter moment with its time.
  - Graphics rendered: {stats.get('reel', 0)} of {stats.get('frames', 0)} frames ({stats.get('share', 0):.0%}) - the rest are still pictures or the footage alone.
{''.join(f'  - {x}{chr(10)}' for x in extra + notes)}
LICENCES
  The footage, music and sounds in this folder are for YOUR videos only: do not share or sell them as files.
  CREDITS.txt lists what needs a credit in your video description.
"""


GAP_NAME = "gap (black)"                           # V1's hole fillers in CapCut (gap_fill)


def gap_fill(slug, clips, dur):
    """V1 for CapCut: its holes (where a whole V3 frame draws the picture) filled with a black still. CapCut's lowest video track is its
    MAGNETIC main track: it closes every gap when it opens a project - seen in CapCut 9.6.0 for Windows (2026-10-27, a real Fast export:
    the clips at 16, 34, 37 and 42 s all slid to the start, black under the graphics). The fillers keep every clip at its time; they show
    only where Premiere's V1 is empty too (under a whole graphics frame)."""
    blk = P(slug, "out", "fast", "gap_black.png")
    if not os.path.isfile(blk):
        os.makedirs(os.path.dirname(blk), exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=1920x1080:d=1", "-frames:v", "1", blk], check=True)
    out, t = [], 0.0
    for c in sorted(clips, key=lambda c: c["t0"]):
        if c["t0"] - t >= 0.5 / 30:                  # a hole of half a frame or more (less = the same frame on CapCut's grid)
            out.append(PR.vclip(blk, t, c["t0"], 0.0, GAP_NAME, still=True, scale=100.0))
        out.append(c)
        t = max(t, c["t1"])
    if dur - t >= 0.5 / 30:
        out.append(PR.vclip(blk, t, dur, 0.0, GAP_NAME, still=True, scale=100.0))
    return out


def write_capcut(slug, ctx, vtracks, alanes, marks, stats, say=print, prog=lambda p, w: None, t_start=None):
    """the model as a CapCut project (studio/capcut.py export_model) + its record out/fast/capcut.json"""
    from studio import capcut as CC
    t_start = t_start or time.time()
    plan = _j(P(slug, "plan.json")) or {}
    vtracks = [dict(vtracks[0], clips=gap_fill(slug, vtracks[0]["clips"], ctx.dur))] + vtracks[1:]
    # Premiere's lane note "(switched off - ...)": in CapCut the stems are muted (capcut._short_lane adds "(muted)" by itself)
    # (copies: capcut._build rewrites a lane's clips in place - a retry after "CapCut opened again" starts from the model as it was)
    alanes = [dict(ln, name=ln["name"].replace(" (switched off - the mastered mix holds it)", ""), clips=[dict(c) for c in ln["clips"]])
              for ln in alanes]
    man = CC.export_model(ctx.job, ctx, vtracks, alanes, marks, list(CAPCUT_LABELS[:len(vtracks)]),
                          lambda *a: readme_capcut(*a, plan=plan, stats=stats),
                          kit_info={"kind": "fast", "slug": slug, "inputs": inputs_sig(slug)},
                          default_name=f"{ctx.job.title} (fast)", progress=prog, quiet=True)
    rec = {"v": VERSION, "kind": "fast", "editor": "capcut", "slug": slug, "title": ctx.job.title, "name": man["name"], "kit": man["kit"],
           "draft_folder": man["draft_folder"], "drafts_root": man["drafts_root"], "built": man["built"],
           "seconds": round(time.time() - t_start, 1), "inputs": inputs_sig(slug), "stats": stats, "plain": man.get("plain", []),
           "notes": man.get("notes", []), "bytes": man.get("bytes"), "keyframes": man.get("keyframes"), "tracks": man.get("tracks"),
           "template": man.get("template"), "template_app": man.get("template_app"), "duration": man.get("duration"),
           "gain_db": ctx.gain, "sfx_gain_db": ctx.sfx_gain, "master_db": ctx.master, "markers": len(marks),
           **({"inside": man["inside"]} if man.get("inside") else {})}     # CapCut for Mac: where the project's own copies are
    p = capcut_path(slug)
    tmp = f"{p}.{os.getpid()}.tmp"
    json.dump(rec, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    os.replace(tmp, p)
    say(f'CapCut -> Projects -> "{man["name"]}"  (kit {man["kit"]})')
    for t in (man.get("tracks") or {}).get("video", []) + (man.get("tracks") or {}).get("audio", []):
        say(f"  {t['clips']:4d} clips  {t['name']}")
    for x in rec["plain"]:
        say("  note:", x)
    return rec


# ------------------------------------------------------------------ the whole fast export
def run(slug, editor="premiere", zip_=False, parts=None, jobs=None, prores=True, auto_sound=False, force=False, quiet=False):
    say = (lambda *a: None) if quiet else (lambda *a: print("[fast]", *a, flush=True))
    from studio import render_parts as RP
    ok, why, facts = readiness(slug, force=force, auto_sound=auto_sound)
    if not ok:
        raise FastExportError("Fast export is not possible yet: " + "; ".join(why))
    CC = None
    if editor == "capcut":                           # every CapCut check BEFORE the render (CapCutError: plain words for the card)
        from studio import capcut as CC
        if not prores:
            raise FastExportError(CAPCUT_PNG)
        CC.preflight()
    plan = _j(P(slug, "plan.json")) or {}
    parts = parts or RP.default_parts(plan)
    t_start = time.time()
    hv = FX.hf_version()
    if hv and hv != FX.HF_VERSION:
        say(f"note: HyperFrames {hv} is installed - Fast export was checked on {FX.HF_VERSION}: if this export looks wrong, send it to "
            "Rona with the bug button")
    times = {}
    lock_dir = P(slug, "out", "fast")
    os.makedirs(lock_dir, exist_ok=True)

    _last = {}

    def st(pct, detail, step=None, spct=None):
        """the page's progress (out/fast/state.json) - never studio.progress: its job.json update marked the request 'running' for
        good (app.status), and progress.json is the normal render's (Fast export's own refusals read it)"""
        if (int(pct), detail) == _last.get("v") or (detail == _last.get("d") and time.time() - _last.get("t", 0) < 10):
            return
        _last.update(v=(int(pct), detail), d=detail, t=time.time())
        set_state(slug, state="building", pct=int(pct), detail=detail, pid=os.getpid(), editor=editor)
        say(f"{int(pct)}% {detail}")
    with PR._Lock(os.path.join(lock_dir, "export"), lambda p, w: None, wait=5, what="fast export"):
        try:
            if RP.render_locks(slug):                          # a render started between the check and our lock
                raise FastExportError("Fast export is not possible yet: a render of this video is running right now - wait for it")
            st(2, f"building the {parts} parts (engine sounds off)", "build", 5)
            t0 = time.time()
            os.chdir(ROOT)                                       # studio.slice works in projects/ (relative paths)
            from studio.voicecheck import VoiceSliceError
            try:
                parts = RP.build_parts(slug, parts, env=dict(os.environ, RONA_NO_AUTO_SFX="1"), report=False)   # (more: a page held too many clips)
            except VoiceSliceError as e:                         # 2026-11-16 (bug mwj48xrg): a part's voice slice is not its piece of the
                raise FastExportError(f"Fast export stopped: {e}") from e   # voice-over - said in plain words on the card, nothing rendered
            times["build"] = round(time.time() - t0, 1)
            st(15, "making the graphics pages", "build", 100)
            t0 = time.time()
            maps = {}
            for k in range(1, parts + 1):
                m, A = FX.gfx_page(slug, k)
                if A["rules"]["grade"]:
                    raise FastExportError("this style colours the footage itself (" + A["rules"]["grade"][0][:60] + ") - render it normally")
                maps[k] = m
            frames = sum(m["frames"] for m in maps.values())
            reel = sum(m["reel"] for m in maps.values())
            times["pages"] = round(time.time() - t0, 1)
            say(f"graphics reel: {reel} of {frames} frames ({reel / max(frames, 1):.0%}), "
                f"{sum(len(m['holds']) for m in maps.values())} still stretches, {sum(len(m['baked']) for m in maps.values())} moments drawn "
                f"with their footage, {sum(len(m['v2burns']) for m in maps.values())} light leaks on V2")
            need = (min(jobs or RP.auto_jobs(), parts) * max(m["reel"] for m in maps.values()) * 0.45e6 * 2 + reel * 0.25e6) / 2**30 + 0.7
            free = shutil.disk_usage(PROJ).free / 2**30
            if free < need:
                raise FastExportError(f"not enough free disk space for the graphics: about {need:.1f} GB is needed, {free:.1f} GB is free")
            # the sound pass runs next to the render (it is light on the CPU)
            snd = {}

            def sound():
                t1 = time.time()
                try:
                    snd["master"], snd["carrier"] = FX.sound_master(slug, no_sfx=not facts.get("sfx", True), auto_cues=auto_sound,
                                                                     say=say, parts=parts)
                    if any(m.get("vig") for m in maps.values()):
                        snd["vig"] = FX.vig_png(slug, next(k for k, m in maps.items() if m.get("vig")))
                except BaseException as e:               # noqa: BLE001 - reported after the render
                    snd["error"] = e
                snd["seconds"] = round(time.time() - t1, 1)
            th = threading.Thread(target=sound, daemon=True)
            th.start()
            offs = {k: (F0, nf) for k, off, F0, nf in FX.part_offsets(slug, parts)}
            rows, burns, redo = {}, {}, []

            def after(k):
                r = FX.pieces(slug, k, offs[k][0], prores=prores, say=say)
                if r is None:
                    redo.append(k)
                else:
                    rows[k] = r
                    burns[k] = FX.burns_v2(slug, k, offs[k][0])
                    shutil.rmtree(os.path.join(PROJ, f"{slug}_p{k}", "hf", "media709"), ignore_errors=True)   # its true-colour copies
            t0 = time.time()
            st(18, "rendering the graphics", "render", 0)
            failed = FX.render(slug, parts, jobs=jobs, say=say,
                               prog=lambda p, w: st(18 + 0.62 * p, f"rendering the graphics: {w}", "render", p), after=after)
            for k in redo:                                       # a still stretch moved: this part again, every frame captured
                part = FX.PartInfo(slug, k)
                A = FX.analyse(part)
                A["holds"], A["identity"] = [], True
                A["reel"] = list(range(part.nf)); A["segs"] = [{"kind": "run", "f0": 0, "f1": part.nf, "r": 0, "n": part.nf}]
                maps[k] = FX.write_gfx(part, A)
                if FX.render(slug, parts, todo=[k], jobs=1, say=say, after=after):
                    failed.append(k)
            if failed:
                raise FastExportError(f"the graphics of part(s) {failed} could not be rendered - see projects/{slug}_pK/hf/render_gfx.log")
            times["graphics"] = round(time.time() - t0, 1)
            st(82, "mixing and mastering the sound", "qc", 10)
            th.join()
            if snd.get("error"):
                e = snd["error"]
                raise FastExportError(f"the sound pass failed: {e}") from (e if isinstance(e, Exception) else None)
            times["sound"] = snd.get("seconds")
            # the timeline: part k's frame f sits at F0_k + f, never past the next part's first frame
            order = sorted(offs)
            g_rows, b_rows = [], []
            for i, k in enumerate(order):
                end = offs[order[i + 1]][0] if i + 1 < len(order) else offs[k][0] + offs[k][1]
                for r in rows[k] + burns[k]:
                    if r["t0"] >= end:
                        continue
                    r = dict(r, t1=min(r["t1"], end))
                    (b_rows if r["kind"] == "burn" else g_rows).append(r)
            last = order[-1]
            dur = (offs[last][0] + offs[last][1]) / 30
            t_w = time.time()

            def capcut_closed():                         # CapCut opened during the render: wait for it to be closed (the render is kept)
                while CC.capcut_running():
                    if time.time() - t_w > CAPCUT_WAIT_S:
                        raise FastExportError(CC.for_system(CC.RUNNING))
                    st(86, "close CapCut to finish: the project is written as soon as CapCut is closed", "qc", 40)
                    time.sleep(3)
            if CC:
                capcut_closed()
            st(86, f"writing the {'CapCut' if CC else 'Premiere'} project", "qc", 40)
            t0 = time.time()
            stats = {"frames": frames, "reel": reel, "share": round(reel / max(frames, 1), 3), "parts": parts, "times": times,
                     "holds": sum(len(m["holds"]) for m in maps.values()), "baked": sum(len(m["baked"]) for m in maps.values()),
                     "identity_parts": [k for k, m in maps.items() if m["identity"]]}
            ctx, vtracks, alanes, marks = build_model(slug, snd["master"], snd["carrier"], g_rows, b_rows, dur, vig=snd.get("vig"), say=say,
                                                      offs=FX.part_offsets(slug, parts))
            prog = lambda p, w: st(86 + 0.13 * p, w, "qc", 40 + 0.6 * p)
            if CC:
                while True:                              # CapCut opened again while the project was written: wait, write again
                    try:
                        man = write_capcut(slug, ctx, vtracks, alanes, marks, stats, say=say, prog=prog, t_start=t_start)
                        break
                    except CC.CapCutError as e:
                        if e.code != "running":
                            raise
                        capcut_closed()
            else:
                man = write_project(slug, ctx, vtracks, alanes, marks, stats, zip_=zip_, say=say, prog=prog, t_start=t_start)
            times["project"] = round(time.time() - t0, 1)
            times["total"] = round(time.time() - t_start, 1)
            man["stats"]["times"] = times
            jobs_ = max(1, min(jobs or RP.auto_jobs(), parts))      # this PC's own numbers for the next estimate (estimate / _speed)
            g_s = times.get("graphics", 0) - math.ceil(parts / jobs_) * F_ROUND - reel * F_PIECE
            remember_speed((plan.get("theme") or "") if plan.get("motion") else "", _share(plan, _j(P(slug, "words.json")) or {}),
                           reel / max(frames, 1), max(0.03, g_s / reel) if reel >= 300 and not redo else None)
            out = capcut_path(slug) if CC else os.path.join(folder(slug), "manifest.json")
            json.dump(man, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            set_state(slug, state="ready", pct=100, detail="ready", pid=None, editor=editor)
            try:                                         # Smart finder (stage 4.9): a Fast-export video is finished too - its kept
                from studio import smartlib              # shots go into the member's own library as a join's do (its own process)
                smartlib.after_join(slug)
            except Exception:                            # noqa: BLE001 - never what fails an export
                pass
            say(f"done in {times['total'] / 60:.1f} min: " + (f'CapCut -> Projects -> "{man["name"]}"' if CC else folder(slug)))
            return man
        except PR.ExportError as e:                      # ours + CapCut's (CapCutError: CapCut opened again, a name taken ...)
            set_state(slug, state="error", error=str(e), pid=None, editor=editor)
            raise
        except BaseException as e:
            set_state(slug, state="error", error=f"The fast export stopped: {str(e)[:200]}", pid=None, editor=editor)
            raise


def main(a):
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    slug = a[0].strip().strip("/").replace("projects/", "")
    get = lambda k: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else None
    if "--check" in a:
        ok, why, facts = readiness(slug, force="--force" in a, auto_sound="--auto-sound" in a)
        e = facts.get("estimate") or {}
        print(f"[fast] {slug}: " + ("READY for Fast export" if ok else "NOT READY: " + "; ".join(why)))
        if e:
            print(f"[fast] estimate on this PC: Fast export ~{e['fast_min']:.0f} min vs a normal render + Premiere export ~{e['normal_min']:.0f} min "
                  f"({e['parts']} part{'s' if e['parts'] != 1 else ''}, {e['jobs']} at a time, about {e['share']:.0%} of the frames to render, ~{e['disk_gb']:.1f} GB disk"
                  + ("; speeds measured on this PC" if e.get("measured_here") else "") + ")")
            v = verdict(e)
            if v == "slower":
                print(f"[fast] Fast export takes LONGER here than the normal render (~{e['fast_min']:.0f} vs ~{e['normal_min']:.0f} min): graphics "
                      "move on screen most of this video - render it normally, unless the member edits in Premiere anyway (say both numbers)")
            elif v == "same":
                print("[fast] graphics move on screen most of this video: Fast export takes about as long as the normal render here - offer it "
                      "only when the member edits in Premiere anyway (say both numbers)")
        return 0 if ok else 1
    try:
        run(slug, editor="capcut" if "--capcut" in a else "premiere", zip_="--zip" in a, parts=int(get("--parts")) if get("--parts") else None,
            jobs=int(get("--jobs")) if get("--jobs") else None, prores="--png" not in a, auto_sound="--auto-sound" in a, force="--force" in a)
    except PR.ExportError as e:                      # refused (not ready, CapCut, another export at the lock ...): the page shows why
        fail_state(slug, str(e))
        print(f"[fast] {e}", flush=True)
        return 2
    except SystemExit as e:
        fail_state(slug, f"The fast export stopped: {str(e)[:200] or 'exit'}")
        raise
    except BaseException as e:                       # run() records its own errors; this covers what fails before its try block
        if (_j(_state_path(slug), {}) or {}).get("state") == "building":
            fail_state(slug, f"The fast export stopped: {str(e)[:200]}")
        raise
    finally:
        _tt_table(slug)
    return 0


def _tt_table(slug):
    """(video-time item 13) the video's time table written again as the export ends - done or stopped, its lock given back: a
    Fast export finishes the video (no app.status done follows one). Never what fails an export"""
    try:
        from studio import timetable as TT
        TT.write_table(slug, P(slug))
    except Exception:                                # noqa: BLE001
        pass


def verdict(e):
    """faster | same | slower: what the estimate says about Fast export against the normal finish (the card's three texts)"""
    if not e or not e.get("fast_min") or not e.get("normal_min"):
        return None
    r = e["fast_min"] / e["normal_min"]
    return "faster" if r < 0.85 else "slower" if r > 1.15 else "same"


if __name__ == "__main__":
    from studio import progress as _pg
    _pg.live_output()
    sys.exit(main(sys.argv[1:]))
