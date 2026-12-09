# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""3D DOC STUDIO console tool (BETA, 2026-10-25): requests saved by the page's "3D Doc Studio" tab (projects/<slug>/job.json, kind
"doc3d"). The member picks a LOOK (a built-in 3D documentary look - Case File, Miniature History - or one of their reaped 3D looks),
gives an idea / topic or a script and a voice-over; Claude writes doc.json and renders it with studio.doc3d (the 3d-documentary skill
.claude/skills/3d-documentary/SKILL.md, the studio/doc3d/__init__.py docstring).

  python -m app.doc3d_req list                               3D documentary requests (waiting first): look, voice, length
  python -m app.doc3d_req show <slug>                        everything the member asked for + RULES + VOICE-OVER + the exact BUILD commands
  python -m app.doc3d_req rules <slug>                       only the member's rules (empty box = the look decides)
  python -m app.doc3d_req start <slug>
  python -m app.doc3d_req set <slug> <stage> <pct> [detail]  stages: request script voice build render sound check
  python -m app.doc3d_req add <slug> <video> [...]           a finished video shows on the page right away (path inside projects/)
  python -m app.doc3d_req done <slug> [videos...]            all done (no paths = every out/*.mp4 of the request, the _sd copy preferred)
  python -m app.doc3d_req error <slug> <message>
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, sys
from app import reqtool as R

STAGES = [("request", "Request saved"), ("script", "Write the script"), ("voice", "Voice-over"), ("build", "Build the 3D scenes"),
          ("render", "Render"), ("sound", "Sound pass"), ("check", "Check + deliver")]
LENGTHS = {"test": "a 60 s test first (recommended for a new look)", "short": "about 3-5 min", "long": "about 8-12 min", "auto": "the script / the member's notes decide"}


def new_request(title, opts, files=()):
    o = dict(opts, style_name=f"3D documentary · {opts.get('look_name') or opts.get('look')}")
    return R.new_request("doc3d", STAGES, title, o, files, fallback="doc3d",
                         first_detail=f'look {o.get("look_name") or o.get("look")}, {LENGTHS.get(o.get("length"), o.get("length") or "")}')


def _row(j):
    o = j["options"]
    return f'look={str(o.get("look")):18s} length={str(o.get("length") or "auto"):5s} voice={o.get("voice")}'


def build_block(slug):
    """the exact build commands for this request (printed by `show`)"""
    from studio.clipper import P, jl
    from studio.doc3d import looks as LK
    j = jl(P(slug, "job.json"), {}) or {}
    o = j.get("options") or {}
    look, bar = o.get("look") or "casefile", "=" * 72
    th = LK.get(look)
    kind = "built-in" if th and th.get("builtin") else "reaped" if th else "NOT FOUND on this PC - ask the member"
    v = str(o.get("voice") or "auto")
    lang = str(o.get("language") or "English")
    if v == "own" and o.get("own_audio"):
        vcmd = f"python -m studio.doc3d voice {slug} --audio projects/{slug}/{o['own_audio']}   (their recording IS the narration: WhisperX words; never re-voice it)"
    elif v == "auto":
        from studio.shorts import LANG_VOICE
        lv = (th or {}).get("voice") or {}
        ev = lv.get("voice") if lang.lower() == "english" else None
        rt = f" --rate {lv['rate']}" if ev and lv.get("rate") else ""          # the look's pace too (doc.json's skeleton has no voice)
        ev = ev or LANG_VOICE.get(lang.strip().lower(), "en-GB-RyanNeural")
        vcmd = f"python -m studio.doc3d voice {slug} --voice {ev}{rt}   (the look's free voice for {lang})"
    else:
        cl = v.startswith(("clone:", "fish:", "ai33:", "voicebox:"))
        lg = ""                                         # a cloned voice reads the request's language (never its own English model)
        if cl and lang.strip().lower() not in ("english", "en"):
            lg = f' --language "{lang.strip()}"' if " " in lang.strip() else f" --language {lang.strip()}"
        vcmd = (f"python -m studio.doc3d voice {slug} --voice {v}{lg}   (the member's choice - never swap it"
                + ("; a cloned voice keeps pauses up to .9 s" if cl else "") + ")")
    sample = (th or {}).get("sample") or "research/doc3d/samples/dbcooper_1971"
    ln = o.get("length") or "auto"
    own = v == "own" and o.get("own_audio")
    sfx = R.sfx_on(j)                                   # the member's "Sound effects" choice (options.sfx; no key = with)
    ls = [f"BUILD (3D documentary, 16:9, look '{look}' = " + (f"{th['name']}, {kind})" if th else f"{kind})"),
          "  1. read the 3d-documentary skill (.claude/skills/3d-documentary/SKILL.md), the studio/doc3d/__init__.py docstring (every doc.json key), the",
          f"     studio/doc3d/casefile.py docstring (the 2D layer) and the look's sample: {sample}/doc.json + script.txt",
          f"  2. python -m studio.doc3d new {slug} --title \"<title>\"   (doc.json skeleton; a script.txt the member sent is kept)",
          f"     script.txt: {'THEIR script (keep their words; fix nothing but obvious typos)' if o.get('script') else 'write it from the idea - calm, one idea per sentence, facts you can check (SOURCES in a # line at the top), never a competitor script'}",
          (f"     length: THEIR RECORDING sets it - the whole recording is the video, never cut it"
           + (" (the page's '60 s test' does not apply to an uploaded recording)" if ln == "test" else "")) if own else
          f"     length: {LENGTHS.get(ln, ln)}" + (" - say so to the member, the full video after they like it" if ln == "test" else ""),
          f"  3. {vcmd}",
          f"  4. projects/{slug}/doc.json: {{\"theme\": \"{look}\", \"sets\": {{...}}, \"shots\": [...], \"texts\": [...]}} - every shot on its word",
          "     (\"@word\"), showing EXACTLY what the line says; sets from the look's templates ({\"like\": \"<template>\", \"add\": [items]}); people",
          "     faceless and dressed for the era; the 2D devices of the look at its pacing; never a real person's likeness, logo or livery;",
          "     lived-in rooms + acting people (the docstring's ROUND 2 block): a room's \"clutter\": {\"type\": office | lobby | counter |",
          "     interrogation, \"density\"}, a person's \"talk\" (hands on the voice) / \"gestures\" / \"hold\" (briefcase, folder, papers, cup),",
          "     act \"stairs\" (steps down an airstair), act \"jump\" (leaves the frame); ROUND 3: \"hide\" / \"show\" fade any object (a person",
          "     never pops out), daylight rooms \"sun\" + day windows, a street's \"sun\"",
          "     BUILD AROUND THE LIMITS (Rona's rule in the 3d-documentary skill): people in medium / wide shots or from behind (never a tight face / hair",
          "     close-up), no hand close-ups or typing (show the screen: a monitor or the 2D terminal), cars at night / wide / in detail, airstair",
          "     leaps wide, lamp-lit night rooms + streets or sunlit rooms / golden-hour streets (no daylight forest / industry / open country:",
          "     rooms, streets, hero objects, maps, the 2D layer), every room its own clutter + ONE hero object, archive moments = the 2D layer",
          f"  5. python -m studio.doc3d preview {slug}   -> LOOK at out/preview.jpg (the middle of every shot): fix cameras / sets yourself",
          f"  6. python -m studio.doc3d render {slug} --workers 2   -> out/video.mp4 (~5-6 min of render per minute of video on a 4 GB NVIDIA GPU,",
          "     ~1.8 GB of video memory per worker: keep 2 workers on a 4 GB card; without an NVIDIA GPU it is MUCH slower - say so and render a",
          "     60 s test first; run it in the background: it prints `[progress] render NN% (frames, ~min left)` every 2 % and moves the",
          "     page's render bar - give the member that line now and then)",
          f"  7. python -m studio.doc3d sheet {slug}   -> LOOK at out/sheet.jpg (every shot); fix + re-render only what is wrong (max 2 rounds in all)",
          (f"  8. sound pass (WITH sound effects, the SOUND block): python -m studio.sounddesign brief {slug} projects/{slug}/out/video.mp4 -> the"
           f" agent(s) brief prints (a video over 6 min: 3 at once, then python -m studio.sounddesign merge {slug}) -> gaps + the gap filler"
           f" -> check -> apply -> out/video_sd.mp4   (no agent tool: python -m studio.sounddesign auto {slug}"
           f" projects/{slug}/out/video.mp4)") if sfx else
          (f"  8. NO sound effects (the member chose Without, the SOUND block): no brief, no agents, no gaps; the render already has no"
           f" automatic effects (voice + the look's ambient bed; RONA_NO_AUTO_SFX=1 changes nothing here) -> ONE command: python -m"
           f" studio.sounddesign auto {slug} projects/{slug}/out/video.mp4 --no-sfx -> out/video_sd.mp4 (voice + the bed, -14 LUFS) = deliver that"),
          f"  9. python -m app.doc3d_req done {slug}   (set {slug} <stage> <pct> \"<detail>\" after every step: request script voice build render sound check)",
          "     then a SHORT, CONFIDENT report: what was made, its length, the file (out/video_sd.mp4), the rules applied, With / Without sound -",
          "     never a list of weak points or a question about them (+ once: offer to reap their niche's competitor 3D channel's style)"]
    if th:
        ls.append(LK.summary(th))
        if not th.get("builtin"):
            ls.append(f"  reaped look: user_styles/{look}/theme.json (research/DOC3D_NOTES.md + BREAKDOWN.md, the reference sheets) - rebuild the look, "
                      "never the reference's characters, names, logos, text or footage")
    return f"{bar}\n" + "\n".join(ls) + f"\n{bar}"


def main(a):
    R.main("doc3d", a, _row, "app.doc3d_req")
    if a and a[0] == "show" and len(a) > 1:
        slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/")
        print(voice_info(slug))
        print(build_block(slug))


def voice_info(slug):
    """the VOICE-OVER block: what the member chose (a cloned voice: the shared check - who it is, warnings, its measured speed)"""
    import subprocess
    from studio.clipper import P, jl
    o = (jl(P(slug, "job.json"), {}) or {}).get("options") or {}
    v, bar = str(o.get("voice") or "auto"), "=" * 72
    if v.startswith(("clone:", "voicebox:", "fish:", "ai33:")):
        from app.shorts_req import voice_block
        return "\n".join(ln for ln in voice_block(slug).splitlines() if not ln.lstrip().startswith(("fact /", "3d:", "(copies", "prints the", "python -m studio.shorts")))
    if v == "own":
        f = o.get("own_audio")
        if not f or not os.path.exists(P(slug, f)):
            return f"{bar}\nVOICE-OVER: 'my own recording' but no file is in the request - ask the member for the audio\n{bar}"
        try:
            secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", P(slug, f)],
                                        capture_output=True, text=True).stdout.strip())
        except ValueError:
            secs = 0.0
        return (f"{bar}\nVOICE-OVER: the member UPLOADED their own recording projects/{slug}/{f} ({secs:.0f} s). It IS the narration and sets the "
                f"length: no AI voice, never cut it to a target." + (" Their script.txt = only the spelling of names / numbers." if o.get("script") else "") + f"\n{bar}")
    return f"{bar}\nVOICE-OVER: {'the look' + chr(39) + 's free voice (auto)' if v == 'auto' else 'the free voice ' + v} in {o.get('language') or 'English'} - the BUILD block has the command\n{bar}"


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
