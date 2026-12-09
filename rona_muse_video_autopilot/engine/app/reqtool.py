# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Shared request desk for the page -> Claude console flows (Shorts Studio, Head Cast Studio).
The page saves projects/<slug>/job.json (kind + options, status "waiting"); the member's Claude moves it with the console verbs below.
app/shorts_req.py and app/headcast.py are thin wrappers (their own kind, stages and `list` columns)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, os, re, sys, time, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
VIDEO_EXT = (".mp4", ".mov", ".mkv", ".webm", ".m4v")
DEFAULT_RULES = ("B-roll first: real footage of exactly what is said. Graphics only as accents (max one every ~8 s), "
                 "never a graphic every second. No filler stock.")


def rules_of(j):
    """the member's rules for a request (job.json options.rules, or a Video Reaper request.json); '' for old requests"""
    o = j.get("options") or {}
    return str(o.get("rules") or j.get("rules") or "").strip()


def is_default_rules(r):
    """True when the rules are just the page's pre-filled b-roll-first default (not the member's own words)"""
    return " ".join(str(r or "").split()).lower() == " ".join(DEFAULT_RULES.split()).lower()


def rules_block(j, style_first=False):
    """the RULES block every console `show` prints (the editing Claude reads it before planning, review and render).
    style_first=True (Style catalog / Video Reaper requests): the b-roll-first default belongs to the short-form tabs - a box that
    only holds that pre-filled default counts as no rules, and the style decides (a reaped style's graphics included)"""
    r, bar = rules_of(j), "=" * 72
    if style_first and (not r or is_default_rules(r)):
        why = "the box only held the page's old pre-filled b-roll-first default (that default is for the short-form tabs)" if r else "the box was left empty"
        return (f"{bar}\nMEMBER RULES: none of their own - {why}. FOLLOW THE STYLE: its graphics, their density and its pacing are the "
                f"point (a reaped style = what the reference channel does) - do not thin them out to b-roll first.\n{bar}")
    if not r and j.get("kind") == "shorts":             # Shorts Studio = faceless shorts: the page has no rules box (V3)
        return (f"{bar}\nMEMBER RULES: Shorts Studio has no rules box (a faceless short) - follow the format's own rules (3D / commentary /"
                f" competitor) + the member's notes; the b-roll-first default of the other tabs does not apply here\n{bar}")
    if not r:
        return (f"{bar}\nMEMBER RULES: none given (the box was left empty, or an old request) - use the style defaults + the house "
                f"rules (CLAUDE.md and the make-video skill)\n{bar}")
    body = "\n".join("  - " + ln.strip().lstrip("-*• ").strip() for ln in r.splitlines() if ln.strip())
    return (f"{bar}\nMEMBER RULES - they beat the style defaults. Read before planning, re-read before review and render,\n"
            f"name the ones applied in the final report.\n{body}\n{bar}")


def sfx_on(j):
    """the member's "Sound effects" choice (options.sfx): False only for "Without sound effects"; old requests (no key) = True"""
    from studio.sounddesign import sfx_value
    return sfx_value((j.get("options") or {}).get("sfx")) is not False


def _sound_targets(j):
    """(what gets a sound pass, the rendered video, estimate kind, seconds, count, parallel) for this request's kind"""
    o, slug, kind = j.get("options") or {}, j.get("slug") or "<slug>", j.get("kind")
    if kind == "podcast":
        sts = o.get("clip_styles") or [o.get("clip_style") or "pop"]
        n = int(o.get("shorts") or 0)                   # the sound pass is per 9:16 clip (the 16:9 intro has none)
        return (f"{slug}:<clip id>", f"projects/{slug}/out/<clip id>.mp4", "clip", None, max(1, n), min(3, max(1, len(sts))))
    if kind == "shorts":
        sec = o.get("seconds") if isinstance(o.get("seconds"), (int, float)) else None
        return f"{slug}_N", f"projects/{slug}_N/out/short.mp4", "short", sec, max(1, int(o.get("count") or 1)), 1
    if kind == "stickman":
        wide = o.get("aspect") != "9:16"
        words = len(str(o.get("script") or "").split())
        sec = words / 2.5 if words > 40 else None
        return slug, f"projects/{slug}/out/{'video' if wide else 'short'}.mp4", "long" if wide else "short", sec, 1, 1
    if kind == "doc3d":                                 # 3D Doc Studio (BETA): one 16:9 video, out/video.mp4
        sec = None
        if o.get("own_audio"):                          # their recording sets the length
            import subprocess
            try:
                sec = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                            os.path.join(PROJ, slug, o["own_audio"])], capture_output=True, text=True, timeout=20).stdout or 0) or None
            except (OSError, ValueError, subprocess.SubprocessError):
                sec = None
        words = len(str(o.get("script") or "").split())
        sec = sec or (words / 2.5 if words > 40 else {"test": 60, "short": 240, "long": 600}.get(o.get("length")))
        if o.get("length") == "test":                   # "a 60 s test first": only the first ~60 s is made now
            sec = min(60.0, sec or 60.0)
        return slug, f"projects/{slug}/out/video.mp4", "long", sec, 1, 1
    if kind == "headcast":
        n = int(o.get("shorts") or 0) if o.get("output") in ("short", "both") else 0
        long_ = o.get("output") in ("long", "both")
        subs = ([f"{slug}_N"] if n else []) + ([f"{slug}_long"] if long_ else [])
        raw = 0.0
        if long_ and j.get("audio"):                    # the long video ~ the raw recording (minus silences and retakes)
            import subprocess
            try:
                raw = 0.85 * float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                                   os.path.join(PROJ, slug, j["audio"])], capture_output=True, text=True, timeout=20).stdout or 0)
            except (OSError, ValueError, subprocess.SubprocessError):
                raw = 0.0
        secs = [45] * n + ([raw] if long_ and raw > 0 else [])   # shorts only: "a typical 45-second short" (guess, as the page says)
        return ((" / ".join(subs) or f"{slug}_N"), "projects/<that sub-project>/out/short.mp4", "long" if long_ else "short",
                secs or None, 1, 1)
    return slug, f"projects/{slug}/out/<the final video>.mp4", "long", j.get("audio_seconds"), 1, 1


def sound_block(j):
    """the SOUND block every console `show` prints: the member's "Sound effects" choice on the request form (options.sfx) and exactly
    what to run - WITH = the SOUND DESIGN AGENT pass (the sound-design skill), WITHOUT = no agents, one `auto --no-sfx` final"""
    from studio import sounddesign as SDN
    bar, (who, vid, ek, sec, cnt, par) = "=" * 72, _sound_targets(j)
    o = j.get("options") or {}
    stream = j.get("kind") == "podcast" and (o.get("source_type") == "stream" or o.get("mode") == "stream")
    raw = ["  Crew Colors (stream_crew) clips keep their exception either way: the stream's own sound, NO pass at all."] if stream and any(
        str(s).startswith("stream_crew") for s in (o.get("clip_styles") or [o.get("clip_style") or ""])) else []
    if j.get("kind") == "podcast" and o.get("intro") and not sfx_on(j):
        raw.append("  The 16:9 intro: built without its whooshes / impact (studio.clipper reads the choice) - deliver out/intro.mp4 as rendered.")
    if not sfx_on(j):
        ls = [f"SOUND: WITHOUT sound effects - the member chose \"Without - voice + music only, faster\" on the page (options.sfx false)",
              "  1. render with the engines' automatic sounds OFF: env RONA_NO_AUTO_SFX=1 (PowerShell: $env:RONA_NO_AUTO_SFX=\"1\")",
              "  2. NO `sounddesign brief`, NO sound agents, NO `gaps` / `check`; 3D / stickman: write no \"sfx\" cues in scene.json",
              f"  3. the final, per video: python -m studio.sounddesign auto {who} {vid} --no-sfx",
              "     -> <video>_sd.mp4 = voice + the style's own music (or ONE quiet bed when the render has none), no effects, -14 LUFS:",
              "     deliver that file (never the raw render). Takes about as long as the mix - no agent time.",
              "  Notes / rules asking for a sound effect anyway? Ask the member first; with effects after all = the normal pass with --sfx."]
    else:
        single = j.get("kind") == "headcast"                     # a talking-head video: ONE designer whatever its length (as brief does)
        e = SDN.estimate(ek, sec, cnt, par, guess=j.get("kind") == "headcast" and o.get("output") == "short", single=single)
        known = j.get("kind") not in ("podcast", "shorts", "stickman", "doc3d", "headcast") and bool(j.get("audio_seconds"))
        n = SDN.ranges_for(ek, sec if isinstance(sec, (int, float)) else None, single=single)   # over 6 min: one designer per range, at once
        ls = [f"SOUND: WITH sound effects - the SOUND DESIGN AGENT pass (the sound-design skill, .claude/skills/sound-design/SKILL.md; the page's default"
              + (", an old request" if "sfx" not in o else "") + ")"]
        if ek == "long" and not single and not known:          # the real length is not known yet: brief decides 1 or N - follow its line
            ls += [f"  render with RONA_NO_AUTO_SFX=1 -> python -m studio.sounddesign brief {who} {vid} -> follow the launch line it prints:",
                   f"  ONE agent on brief.md, or (a video over {SDN.RANGES_MIN_S // 60} min) {SDN.RANGES} agents AT ONCE on brief.r<k>.md",
                   f"  (subagent_type {SDN.SOUND_AGENT}: Sonnet without CLAUDE.md; ONE message, NOT in the background: all back in one turn) +",
                   f"  `python -m studio.sounddesign merge {who}` when all are done -> gaps + the GAP FILLER agent (NOT in the background)",
                   "  -> check ->"]
        elif n > 1:
            ls += [f"  render with RONA_NO_AUTO_SFX=1 -> python -m studio.sounddesign brief {who} {vid} -> {n} agents AT ONCE",
                   f"  (subagent_type {SDN.SOUND_AGENT}: Sonnet without CLAUDE.md; ONE message, NOT in the background: all back in one turn), one",
                   f"  per time range, each with the prompt brief prints (\"read projects/.../sound/brief.r<k>.md and follow it\") -> when all {n}",
                   f"  are done: python -m studio.sounddesign merge {who} -> gaps + the GAP FILLER agent (NOT in the background) -> check ->"]
        else:
            ls += [f"  render with RONA_NO_AUTO_SFX=1 -> python -m studio.sounddesign brief {who} {vid} -> ONE agent",
                   f"  (subagent_type {SDN.SOUND_AGENT}: Sonnet without CLAUDE.md, NOT in the background: back in one turn) with the prompt",
                   "  brief prints (\"read projects/.../sound/brief.md and follow it\") -> gaps + the GAP FILLER agent (NOT in the background) ->",
                   "  check ->"]
        ls += [f"  apply {who} {vid} -> <video>_sd.mp4 (-14 LUFS) = deliver that",
               f"  (no agent tool: python -m studio.sounddesign auto {who} {vid})"]
        k = SDN.videos_of(j)                                       # (2026-11-29 review: several videos' designers start together -
        if k > 1 and n == 1:                                       # one after another, N videos take ~N x as long)
            noun = {"podcast": "clips", "shorts": "shorts"}.get(j.get("kind"), "videos")
            ls += [f"  {k} {noun} in this request: brief EVERY finished one first, then ONE message with all their designers, then gaps",
                   "  for each + ONE message with all their GAP FILLERs - side by side, each group back in one turn (never one after another)"]
        ls += ["  what the page told the member: " + e["text"]]
    return f"{bar}\n" + "\n".join(ls + raw) + f"\n{bar}"


def slugify(title, fallback):
    jid = uuid.uuid4().hex[:8]
    base = re.sub(r"[^a-z0-9]+", "-", (title or "").lower()).strip("-")[:28] or fallback
    return jid, f"{base}-{jid[:4]}"


def new_request(kind, stages, title, opts, files=(), fallback="request", first_detail=""):
    """files = [(name_in_project, save_fn)]: save_fn(path) writes the upload (streamed to disk, files can be several GB)"""
    jid, slug = slugify(title, fallback)
    pd = os.path.join(PROJ, slug); os.makedirs(pd, exist_ok=True)
    saved = []
    from studio import voicecheck                         # 2026-11-16 (bug mwj48xrg): the member's own recording (Shorts / Stickman /
    for name, save in files:                              # 3D Doc), a WAV whose header is not its sound, is made clean once here
        p = os.path.join(pd, name); os.makedirs(os.path.dirname(p), exist_ok=True); save(p)
        voicecheck.make_clean(p, say=lambda m: _log(slug, m),   # (anything else - a video, an MP3 - is never touched)
                              after="the desk still reads it right (it decodes it from its start)")
        saved.append({"file": name.replace("\\", "/"), "mb": round(os.path.getsize(p) / 1e6, 1)})
    j = {"id": jid, "slug": slug, "title": title or fallback.capitalize(), "created": time.time(), "kind": kind,
         "status": "waiting", "stage": stages[0][0], "options": dict(opts, runner="claude"), "files": saved,
         "stages": {k: {"label": l, "status": "pending", "pct": 0, "detail": ""} for k, l in stages}}
    j["stages"][stages[0][0]].update(status="done", pct=100, detail=first_detail or (f"{sum(f['mb'] for f in saved):.0f} MB uploaded" if saved else "saved"))
    if saved and saved[0]["file"].startswith("raw.") and saved[0]["file"].lower().endswith(VIDEO_EXT):   # the recording to edit
        j["audio"] = saved[0]["file"]
    _save(os.path.join(pd, "job.json"), j)
    _log(slug, "Waiting for the Claude console")
    return j


def _load(slug):
    p = os.path.join(PROJ, slug, "job.json")
    if not os.path.exists(p):
        sys.exit(f"no request {slug}")
    j = _read(p)
    if not isinstance(j, dict):
        sys.exit(f"{p} is broken (not valid JSON) - fix it before using this request")
    return p, j


def _save(p, j):
    tmp = p + ".tmp"; json.dump(j, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False); os.replace(tmp, p)


def _log(slug, msg):
    with open(os.path.join(PROJ, slug, "job.log"), "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')}  {msg}\n")


def _rel(f):
    """a video path -> relative to projects/ (what /media/<path> serves)"""
    f = os.path.abspath(f if os.path.isabs(f) or os.path.exists(f) else os.path.join(PROJ, f))
    if not os.path.exists(f):
        sys.exit(f"no such video: {f}")
    rel = os.path.relpath(f, PROJ)
    if rel.startswith(".."):
        sys.exit(f"the video must be inside projects/ (copy it to projects/<slug>/out/): {f}")
    return rel.replace("\\", "/")


def _outs(slug):
    """projects/<slug>/out/*.mp4 + projects/<slug>/**/out/*.mp4 + sub-projects projects/<slug>_*/out/*.mp4 (one per short)"""
    pats = [os.path.join(PROJ, slug, "out", "*.mp4"), os.path.join(PROJ, slug, "**", "out", "*.mp4"), os.path.join(PROJ, slug + "_*", "out", "*.mp4")]
    seen = []
    for pat in pats:
        for f in sorted(glob.glob(pat, recursive=True)):
            r = _rel(f)
            if r not in seen and not os.path.basename(f).startswith(("part", "_")):
                seen.append(r)
    # the sound-designed copy (<video>_sd.mp4, studio.sounddesign apply) is the one to deliver: drop its raw twin
    return _prefer_sd(seen)


def _prefer_sd(vids):
    return [r for r in vids if not (r.endswith(".mp4") and r[:-4] + "_sd.mp4" in vids)]


def _creator_refusal(vids):
    """[gta6] a video to deliver that still holds another creator's GTA clip it may not use, or a render made before the member
    took those clips out (studio.gtacue creator_problem / stale_render, each video by its own project: <slug>_N/out/short.mp4 ->
    the Short <slug>_N's choice) -> "<video>: <reason>", else None. The opt-out wins at delivery on these desks as in app.status
    done (2026-11-12 verify: `app.shorts_req done` delivered a GTA 6 Short rendered before its opt-out). Never a stop for any other
    reason (a broken file reads as nothing)"""
    try:
        from studio import gtacue as GC
        for r in vids:
            sub = str(r).split("/")[0]
            why = GC.creator_problem(sub) or GC.stale_render(sub, os.path.join(PROJ, *str(r).split("/")))
            if why:
                return f"{r}: {why}"
    except Exception:                                    # noqa: BLE001
        return None
    return None


def _read(p):
    """a job.json, or None when it is broken (one bad file from another tool must not crash every `list`)"""
    try:
        return json.load(open(p, encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        print(f"[warn] skipped a broken {os.path.relpath(p, ROOT)}: {e}", file=sys.stderr)
        return None


def rows(kind):
    out = [j for j in (_read(p) for p in glob.glob(os.path.join(PROJ, "*", "job.json"))) if isinstance(j, dict) and "created" in j]
    return sorted([j for j in out if j.get("kind") == kind and j.get("status") != "done"], key=lambda x: x["created"])


def main(kind, a, fmt_row, tool):
    """console verbs (the stages live in each job.json, so every format keeps its own)"""
    cmd = a[0] if a else "list"
    if cmd == "list":
        rs = rows(kind)
        for j in rs:
            print(f'{j["slug"]:36s} {j["status"]:8s} {fmt_row(j)} "{j["title"]}"')
        if not rs:
            print(f"no {kind} requests waiting")
        return
    if len(a) < 2:
        sys.exit(f"usage: python -m {tool} {cmd} <slug> ...")
    slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/"); p, j = _load(slug)   # "projects/<slug>" works too
    keys = list(j["stages"])
    if cmd == "show":
        print(json.dumps({k: j.get(k) for k in ("slug", "title", "kind", "status", "options", "files", "videos")}, indent=1, ensure_ascii=False))
        print("folder:", os.path.join(PROJ, slug))
        print("stages (for `set`):", " | ".join(f"{k} ({j['stages'][k]['status']})" for k in keys))
        print(rules_block(j))
        print(sound_block(j)); return
    if cmd == "rules":
        print(rules_of(j) or "(no rules given - use the style defaults)"); return
    if cmd == "start":
        j["status"] = "running"; j.pop("error", None); _log(slug, "Claude started working on it")
        if len(keys) > 1:
            j["stage"] = keys[1]; j["stages"][keys[1]].update(status="running")
    elif cmd == "set":
        if len(a) < 4 or a[2] not in keys:
            sys.exit(f"usage: python -m {tool} set <slug> <stage> <pct> [detail]   stages: {' | '.join(keys)}")
        try:
            key, pct = a[2], max(0, min(100, int(float(a[3].rstrip("%")))))
        except ValueError:
            sys.exit(f"<pct> must be a number 0-100, got {a[3]!r}")
        detail = " ".join(a[4:])
        for k in keys[:keys.index(key)]:
            j["stages"][k].update(status="done", pct=100)
        st = j["stages"][key]; st.update(status="done" if pct >= 100 else "running", pct=pct)
        if detail:
            st["detail"] = detail; _log(slug, f"{st['label']}: {detail}")
        j["stage"] = key; j["status"] = "running"
    elif cmd == "add":                                  # one finished video shows on the page right away (the others still in progress)
        vids = j.get("videos") or []
        for f in a[2:]:
            r = _rel(f)
            if r not in vids:
                vids.append(r)
        cw = _creator_refusal(vids)                     # (nothing saved: the page never shows a video that may not go out)
        if cw:
            sys.exit(f"[gta6] {slug} is not delivered: {cw}")
        j["videos"] = vids; j["video"] = vids[0] if vids else None; _log(slug, f"{len(vids)} video(s) ready")
    elif cmd == "done":
        for k in keys:
            j["stages"][k].update(status="done", pct=100)
        vids = [_rel(f) for f in a[2:]] if len(a) > 2 else _prefer_sd((j.get("videos") or []) + [v for v in _outs(slug) if v not in (j.get("videos") or [])])
        cw = _creator_refusal(vids)                     # (before anything is saved: the request stays as it was)
        if cw:
            sys.exit(f"[gta6] {slug} is not delivered: {cw}")
        j["videos"] = vids; j["video"] = vids[0] if vids else None
        j["status"] = "done"; j["stage"] = keys[-1]; _log(slug, f"All done: {len(vids)} video(s).")
        if j.get("kind") == "doc3d":                    # (2026-11-15) a 3D Doc's YouTube chapters, like app.status done, when its script
            try:                                        # has chapter names. A voiced 3D Doc script.txt is the narration only, so this
                from studio import chapters as CH       # usually prints how to make them: a titles file + studio.chapters --titles
                CH.write(slug)
            except (Exception, SystemExit) as e:        # noqa: BLE001 - never a stop for the delivery
                print(f"chapters: not made ({e})")
    elif cmd == "error":
        j["status"] = "error"; j["error"] = " ".join(a[2:]); _log(slug, "ERROR: " + j["error"])
        st = j["stages"].get(j.get("stage"))
        if st:
            st["status"] = "error"
    else:
        sys.exit(f"unknown command {cmd} (list | show | rules | start | set | add | done | error)")
    _save(p, j); print(slug, j["status"], j["stage"], f"{len(j.get('videos') or [])} video(s)")
    if cmd == "done":                                    # (2026-11-30) the NEXT STEP block: one question with what to do next
        try:
            from studio import suggest as _SG
            _SG.emit(_SG.event_of(j), slug=slug, video=j.get("video"), job=j)
        except Exception:                               # noqa: BLE001 - a suggestion never stops a delivery
            pass
    if cmd in ("done", "error") and (j.get("options") or {}).get("autopilot"):
        from studio import autopilot as AP                 # an Autopilot video the console finished: its ready card now
        AP.kick_if_autopilot(j)
