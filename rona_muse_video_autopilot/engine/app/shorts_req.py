# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""SHORTS STUDIO console tool: requests saved by the page's "Shorts Studio" tab (projects/<slug>/job.json, kind "shorts").
The member picks a format; Claude writes / finds the material, runs the engine and reports progress (see the shorts-studio skill,
.claude/skills/shorts-studio/SKILL.md).

  python -m app.shorts_req list                               shorts requests (waiting first): format, how many, language, voice
  python -m app.shorts_req show <slug>                        everything the member asked for (idea, script, links, notes, uploads)
  python -m app.shorts_req rules <slug>                       only the member's rules (they beat the style defaults; re-read at every step)
  python -m app.shorts_req start <slug>
  python -m app.shorts_req set <slug> <stage> <pct> [detail]  stages depend on the format (show prints them; e.g. "short 2/5: rendering")
  python -m app.shorts_req add <slug> <video> [...]           one finished short shows on the page right away (path inside projects/)
  python -m app.shorts_req done <slug> [videos...]            all done (no paths = every out/*.mp4 of the request + its sub-projects <slug>_*)
  python -m app.shorts_req error <slug> <message>
  python -m app.shorts_req length <slug>                      the target length of the request's shorts: options.seconds when the member
                                                              typed one, else ("auto", the page default) MEASURED - the median length of
                                                              the outlier shorts of the reference (ref_link / links / ref/ upload: its
                                                              channel's Shorts) or of a `studio.shorts find` on the topic -> projects/
                                                              <slug>/length.json (studio.shorts reads it for every <slug>_N); nothing
                                                              measured = the PLAYBOOK 3 "Length" fallback for the format
MY SHORT STYLES (app/short_saved.py: a competitor's format broken down ONCE, reused with one click - no upload):
  python -m app.shorts_req save-style <slug> [--name "..."] [--from <slug>_N] [--notes "..."] [--engine E] [--update <id>] [--no-media]
                                                              a finished competitor request -> user_styles/<id>/ (shortstyle.json recipe,
                                                              STYLE.md, sound_map.json, poster / preview from the member's own short, the
                                                              reference kept private in ref/); older finished competitor requests too
  python -m app.shorts_req apply-style <slug>_N [<id>]        the saved recipe -> that short's shorts.json (after `new`) / scene.json + target
  python -m app.shorts_req styles                             the member's saved short styles
  python -m app.shorts_req style <id>                         one style's SAVED STYLE block (the recipe Claude replays)
  python -m app.shorts_req rename-style <id> "<name>" | delete-style <id>

Formats (options.format) and the engine to run for each:
  3d          3D explainer (Zack D. Films / Nolas-Studio-like): projects/<slug>_<n>/scene.json -> python -m studio.threed render projects/<slug>_<n>
              (the 3d-shorts skill, .claude/skills/3d-shorts/SKILL.md). options: idea, script (optional), seconds (15-60).
  commentary  commentary shorts on viral clips: python -m studio.shorts new <slug>_<n> --format commentary -> source / describe / voice / make
              (the shorts-engine skill: "Make a commentary short"). options: topic, links (empty = Claude finds viral clips with `studio.shorts find`), angle.
  stickman    stickman animation shorts: studio/stickman (engine built in parallel; see its docstring). options: idea, script.
  competitor  "my competitor's format": a reference short (ref/ upload or options.link) + what the member wants. Claude breaks the
              format down (sheets / cuts / sound: app.reaper-style analysis, studio.soundreap), names the closest engine (3d / commentary /
              stickman / fact shorts / facecam) and runs that workflow on the member's topic. Never copy the reference's footage, voice or text.
              options.save_style = "<name>" (the page's "Save this format as my short style", on by default; "" = unticked): after
              the short is delivered, `save-style <slug>` keeps the format (`show` prints the SAVE THIS FORMAT reminder).
              options.short_style = "<id>" = made FROM a saved style: no upload, no `reverse` - `show` prints the SAVED STYLE block
              (engine, length, beat map, look, devices, sound), `length` takes the style's length, `studio.shorts auto` / `apply-style`
              replay the recipe on the member's topic.
  fact        fact shorts (studio.shorts new <slug>_<n> --format fact): script, voice, literal footage per line.
  football    football / list formats of the shorts engine: --format topn (top-N countdown, withheld #1) | replay (one moment replayed)
              (research/football_shorts/LESSONS.md); `new` prints the FOOTAGE RIGHTS reminder - no broadcast footage without a licence.
  visual      silent visual formats: --format duel | twoacts | beatcut | choice (research/visual_shorts/LESSONS.md): no voice, music only.
  curio       curiosity explainer over many borrowed clips: --format commentary --style curio (research/commentary_formats/zver.md);
              `source <slug>_<n> --broll c1=<url> ...`; credit every clip.
LENGTH: options.seconds is "auto" by default (a number only when the member unticks Auto = their own choice, it wins). "auto" =
`python -m app.shorts_req length <slug>` first (measures the niche once for the whole request -> length.json), or per short
`studio.shorts find "<niche>" --slug <slug>_<n>` / `length <slug>_<n> --auto | --ref <competitor>`; the per-format fallback of
PLAYBOOK 3 "Length" (fact 30, story 45, commentary 30, list 35, explainer 30, 3D 25, stickman 25 s; silent loops 8-14 s) only when
nothing was measured. The script's word target = target seconds x the voice's words/s.
Common options: count (1-10 shorts), language, voice, notes. One sub-project per short (projects/<slug>_1, _2 ...) keeps the
request folder clean; `done` collects their out/*.mp4.
VOICE-OVER (the page's "Your voice-over" step, like the Style catalog; `show` prints a VOICE-OVER block with the exact commands):
  voice "auto" = the free edge-tts voice for the language | an edge-tts name | "clone:<id>" = the member's CLONED voice (My voices)
  | "voicebox:<id>" (one of My voices' Voicebox copy is stored as its clone:<id>) | "own" = they uploaded their recording:
  options.own_audio = "audio/own_voice.<ext>" in the request folder (+ options.script = their script, ONLY the caption spelling;
  `length` takes the recording's duration). A clone that cannot read options.language here (no multilingual model and no
  Voicebox) is refused by the page at once.
  Engines: `python -m studio.shorts voice <slug>_N` reads options.voice + language (clone / voicebox / edge through
  studio.voices.shorts_voice; "own" copies the recording in as voice.mp3 and transcribes it); 3D: scene.json "voice":
  {"text", "voice": "clone:<id>", "language": "<code>"} or {"audio": "projects/<slug>/audio/own_voice.<ext>", "text"?}.
  Never swap the member's voice for another one; if it fails, tell them why.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import sys
from app import reqtool as R

FORMATS = {
    "3d": ("3D explainer", [("request", "Request saved"), ("script", "Write the script"), ("scene", "Build the 3D scenes"),
                            ("render", "Render"), ("check", "Check + deliver")]),
    "commentary": ("Commentary shorts", [("request", "Request saved"), ("find", "Find viral clips"), ("script", "Script + voice"),
                                         ("edit", "Edit the shorts"), ("render", "Render"), ("check", "Check + deliver")]),
    "stickman": ("Stickman animation", [("request", "Request saved"), ("script", "Write the script"), ("animate", "Animate the stickman"),
                                        ("render", "Render"), ("check", "Check + deliver")]),
    "fact": ("Fact shorts", [("request", "Request saved"), ("script", "Script + voice"), ("footage", "Find the footage"),
                             ("edit", "Edit the shorts"), ("render", "Render"), ("check", "Check + deliver")]),
    "football": ("Football / list shorts", [("request", "Request saved"), ("script", "Script + voice"), ("footage", "Licensed / own footage"),
                                            ("edit", "Edit the shorts"), ("render", "Render"), ("check", "Check + deliver")]),
    "visual": ("Silent visual shorts", [("request", "Request saved"), ("footage", "Find the footage"), ("edit", "Build the story on screen"),
                                        ("render", "Render"), ("check", "Check + deliver")]),
    "curio": ("Curiosity explainer", [("request", "Request saved"), ("script", "Research + script"), ("find", "Collect the clips"),
                                      ("edit", "Edit the shorts"), ("render", "Render"), ("check", "Check + deliver")]),
    "competitor": ("My competitor's format", [("request", "Reference saved"), ("breakdown", "Break down the format"), ("script", "Script + voice"),
                                              ("edit", "Build the shorts"), ("render", "Render"), ("check", "Check + deliver")]),
}


STYLE_STAGES = [("request", "Your saved style"), ("script", "Script + voice"), ("edit", "Build the short"), ("render", "Render"),
                ("check", "Check + deliver")]          # a competitor request made FROM a saved short style: no breakdown step


def new_request(fmt, title, opts, files=()):
    name, stages = FORMATS[fmt]
    o = dict(opts, format=fmt, format_name=name, style_name=name)
    if fmt == "competitor" and o.get("short_style"):
        stages = STYLE_STAGES
        o["style_name"] = "My style · " + str(o.get("short_style_name") or o["short_style"])
    return R.new_request("shorts", stages, title, o, files, fallback="shorts",
                         first_detail=f'{o.get("count", 1)} short(s), {o.get("language") or "English"}')


def _row(j):
    o = j["options"]
    return f'format={o.get("format"):10s} count={o.get("count")} lang={o.get("language")} voice={o.get("voice")}'


ENGINE_FMT = {"commentary": "commentary", "competitor": "commentary", "3d": "3d", "stickman": "stickman", "fact": "fact",
              "football": "list", "visual": "silent", "curio": "commentary"}      # page format -> studio.shortslint / scripter format


def length(slug):
    """measure the request's target length once (seconds "auto") -> projects/<slug>/length.json"""
    import json, os, re
    from studio.clipper import P, jl
    j = jl(P(slug, "job.json"), {}) or {}
    if j.get("kind") != "shorts":
        sys.exit(f"projects/{slug} is not a Shorts Studio request")
    o = j.get("options") or {}
    fmt = ENGINE_FMT.get(o.get("format"), "fact")
    rec = None
    if o.get("short_style"):                               # made from a saved short style: its engine + its measured length
        from app import short_saved as SV
        r_, rec, _kept = SV.load(o["short_style"], slug)    # a style deleted after the request was sent: the copy kept with it
        if not rec:
            sys.exit(f"[length] {slug}: {SV.problem(o['short_style'], slug, o.get('short_style_name'))}")
        rec = dict(rec, name=r_.get("name") or rec.get("name"))
        fmt = SV.SCRIPT_FMT.get(rec.get("engine"), fmt)
    sec = o.get("seconds")
    own = P(slug, o["own_audio"]) if o.get("voice") == "own" and o.get("own_audio") else None
    if own and os.path.exists(own):                        # their uploaded recording IS the narration: it sets the length
        import subprocess
        try:
            d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", own],
                                     capture_output=True, text=True).stdout.strip())
        except ValueError:
            d = 0.0
        if d > 1:
            v = round(d + 0.4, 1)                          # + the end pad after the last word (the lead silence is cut later)
            json.dump({"seconds": v, "source": f"the member's own recording ({o['own_audio']}, {d:.1f} s) - it is never cut to a target",
                       "format": fmt, "own_audio": True}, open(P(slug, "length.json"), "w", encoding="utf-8"), indent=1)
            print(f"[length] {slug}: {v:.0f} s = the member's own recording ({d:.1f} s) - no niche measuring"); return v
    if sec not in (None, "", "auto"):
        try:
            v = float(sec)
            json.dump({"seconds": v, "source": "the member's own number (options.seconds)", "format": fmt},
                      open(P(slug, "length.json"), "w", encoding="utf-8"), indent=1)
            print(f"[length] {slug}: {v:.0f} s = the member's own number (options.seconds)"); return v
        except (TypeError, ValueError):
            pass
    if rec:
        v, src = SV.target(rec, {})
        if v:
            json.dump({"seconds": v, "source": src, "format": fmt, "short_style": o["short_style"]},
                      open(P(slug, "length.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
            print(f"[length] {slug}: {v:.0f} s = {src} - no re-measuring, no reference download"); return v
    links = o.get("links") or []
    if isinstance(links, str):
        links = [u for u in re.split(r"[\s,]+", links) if u.startswith("http")]
    ref = o.get("ref_link") or o.get("link") or next((u for u in links if "youtu" in u), None)
    if not ref and rec and (rec.get("source") or {}).get("channel_url"):   # a style saved without a length: its channel's outliers
        ref = rec["source"]["channel_url"]
    if not ref and os.path.isdir(P(slug, "ref")) and any(f.lower().endswith((".mp4", ".mov", ".webm", ".mkv")) for f in os.listdir(P(slug, "ref"))):
        ref = slug
    res = None
    if ref:
        from studio import scripter
        L = scripter.shorts_length({"ref": ref}, fmt)
        for n in L.get("notes") or []:
            print("   note:", n)
        if L.get("measured"):
            res = {"seconds": L["seconds"], "source": L["source"], "format": fmt,
                   "samples": [[x["s"], x.get("views"), x["what"][:60]] for x in (L.get("single") or []) + (L.get("outliers") or [])][:10]}
    topic = o.get("topic") or o.get("idea") or j.get("title")
    if not res and topic:
        from studio import shorts as S
        rows = S.find(str(topic)[:80], quiet=True)
        L = S.niche_length(rows, {"silent": "duel", "list": "topn"}.get(fmt, fmt if fmt in S.DEFAULTS else "fact"), str(topic))
        if L:
            res = {"seconds": L["seconds"], "format": fmt, "samples": L["samples"],
                   "source": f"the median length of {L['n']} outlier shorts seen by find '{str(topic)[:60]}' ({L['min']:.0f}-{L['max']:.0f} s)"}
    if not res:
        from studio import shortslint as SL
        fb = SL.DEFAULT_SECONDS.get(fmt, 30)
        print(f"[length] {slug}: nothing measured - the {fmt} fallback {fb} s applies (PLAYBOOK 3 'Length')"); return fb
    json.dump(res, open(P(slug, "length.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"[length] {slug}: target {res['seconds']:.0f} s - {res['source']} -> projects/{slug}/length.json")
    return res["seconds"]


AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".opus", ".flac", ".webm")


def voice_choice(v, own_name=None, language=None):
    """the page's voice-over choice -> (options.voice, None) or (None, the error to show): an uploaded recording = "own";
    clone:<id> = the member's cloned voice (must be saved on this PC, and able to read `language` here: a non-English script
    needs the multilingual model or Voicebox - studio.voices.clone_problem); voicebox:<id> of one of My voices = that voice
    (stored as clone:<id>, so the local engine speaks it when Voicebox is closed); fish:<id> = Fish Audio, a voice of the
    member's OWN Fish account (studio/voice_fish.py: refused without FISH_API_KEY or when it is not in that account);
    another voicebox:<id> (Voicebox must run);
    an edge-tts name; "auto" = the free voice for the language; "own" without a file = an older page (audio comes later)"""
    import os
    from studio import voices as V
    if own_name:
        if os.path.splitext(own_name)[1].lower() not in AUDIO_EXT:
            return None, "Upload your voice-over as an audio file (mp3, wav, m4a)"
        return "own", None
    v = (v or "auto").strip()
    if v in ("auto", "own"):
        return v, None
    if v == "__add__":
        return None, "Pick a voice for the script (one of My voices, a free voice or a Voicebox voice)"
    if v.startswith("voicebox:") and V.voice_for_profile(v[9:]):          # the Voicebox copy of one of My voices
        v = "clone:" + V.voice_for_profile(v[9:])["id"]
    if v.startswith("clone:"):
        try:
            m = V.get(v)
        except V.VoiceError:
            return None, "Your cloned voice is not on this PC any more - pick it again in the list (or + Add my voice...)"
        bad = V.clone_problem(m, language)
        if bad and bad[0] in ("lang", "mtl"):                             # it could not read this script at all: say it now
            return None, bad[1]
        return v, None
    if v.startswith("fish:"):                                             # Fish Audio: a voice of the member's own Fish account
        from studio import voice_fish as FISH
        bad = FISH.problem(v, language)
        return (None, bad) if bad else (v, None)
    if v.startswith("ai33:"):                                             # ai33: a ready-made library voice (online)
        from studio import voice_ai33 as AI33
        bad = AI33.problem(v, language)
        return (None, bad) if bad else (v, None)
    if v.startswith("voicebox:"):
        if V.vb_status():
            return v, None
        return None, "Voicebox is not running. Open the Voicebox app, pick one of My voices / a free voice, or upload your audio instead."
    if V.EDGE_RE.match(v):
        return v, None
    return None, f"Unknown voice '{v[:40]}' - pick one from the list"


def voice_block(slug):
    """the VOICE-OVER block of `show`: what the member chose and the exact command / scene.json key for each engine"""
    import os, subprocess
    from studio.clipper import P, jl
    j = jl(P(slug, "job.json"), {}) or {}
    o = j.get("options") or {}
    v, bar = str(o.get("voice") or "auto"), "=" * 72
    run_ = f"  fact / commentary / curio / competitor: python -m studio.shorts voice {slug}_N"
    if v == "own":
        f = o.get("own_audio")
        if f and os.path.exists(P(slug, f)):
            try:
                secs = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", P(slug, f)],
                                            capture_output=True, text=True).stdout.strip())
            except ValueError:
                secs = 0.0
            sp = bool(str(o.get("script") or "").strip())
            ls = [f"VOICE-OVER: the member UPLOADED their own recording projects/{slug}/{f} ({secs:.0f} s). It IS the narration: no new",
                  "  script, no AI voice - build the short on it (its transcript gives the words, its length the short's length:",
                  f"  `python -m app.shorts_req length {slug}` writes it).",
                  run_ + "   (copies it in as voice.mp3 + WhisperX word times + the shorts checks"
                  + ("; their script = the caption spelling)" if sp else ")"),
                  f'  3d: scene.json "voice": {{"audio": "projects/{slug}/{f}"' + (', "text": "<their script, as pasted>"' if sp else "")
                  + '}   (transcribed at build -> voice_words.json)']
            if sp:
                ls.append(f"  their script (projects/{slug}/script.txt) is ONLY the caption spelling (names, numbers): never voice it")
        else:
            ls = ["VOICE-OVER: 'my own recording' but no file was uploaded (an older page): ask the member for the audio and put it in",
                  f"  projects/{slug}_N/voice.mp3, then: python -m studio.shorts voice {slug}_N (transcribes it)"]
    elif v.startswith(("clone:", "voicebox:")):
        from studio import voices as V
        m, err = None, None
        try:
            m = V.get(v) if v.startswith("clone:") else V.voice_for_profile(v[9:])
        except V.VoiceError as e:
            err = str(e)
        what = (f"the member's CLONED voice '{m['name']}' (My voices)" if m else
                "a Voicebox voice" if v.startswith("voicebox:") else "the member's cloned voice - NOT on this PC")
        ls = [f"VOICE-OVER: {v} = {what}. Never swap it for another voice; if it fails, tell the member the error."]
        if err:
            ls.append(f"  WARNING: {err} - tell the member (never swap the voice)")
        try:                                               # the script's language (the request's), as studio.shorts voice reads it
            lc = V.lang_code(o.get("language")) if o.get("language") else (m or {}).get("language")
        except V.VoiceError:
            lc = None
        if m:
            bad = V.clone_problem(m, lc or m["language"])
            vb = V.vb_status()
            if bad:
                ls.append(f"  WARNING: {bad[1]} - tell the member and wait for their choice (never swap the voice)")
            else:
                ls.append("  speed: " + ("Voicebox is running and speaks it" if vb and vb["clone"] and vb["generate"] else
                                         f"about {V.minutes_for(80, lc or m['language']):.0f} min for a 30 s short (~80 words) on this "
                                         "PC, measured - start it early; one voice job per PC"))
            if lc and lc != m["language"]:
                ls.append(f"  language: the script is {V.LANGS.get(lc, lc)}, the voice was recorded in "
                          f"{V.LANGS.get(m['language'], m['language'])} - it reads the {V.LANGS.get(lc, lc)} script")
        lang_key = f', "language": "{lc}"' if lc else ""
        ls += [run_ + "   (reads options.voice + language; pace = the voice's own, --speed 1.05 to change it;",
               "      prints the measured words/s + the shorts checks: first word <= 0.15 s, hook <= 3 s, pace band)",
               f'  3d: scene.json "voice": {{"text": "...", "voice": "{v}"{lang_key}}}   (+ "speed": 1.1 for the fast formula - no edge-tts "rate")']
    elif v.startswith("fish:"):                            # Fish Audio (online): studio/voice_fish.py through shorts_voice
        from studio import voice_fish as FISH
        mv = FISH.voice_for(v[5:])
        ls = [f"VOICE-OVER: {v} = Fish Audio (online), " + (f"the member's voice '{mv['name']}' (My voices, uploaded with their opt-in)"
              if mv else "a voice of the member's own Fish account") + ". Never swap it for another voice; if it fails, tell the member the error."]
        bad = FISH.problem(v, o.get("language"))
        if bad:
            ls.append(f"  WARNING: {bad} - tell the member and wait for their choice (never swap the voice)")
        mins = FISH.minutes_for(80)
        ls += ["  speed: " + (f"about {max(1, round(mins))} min for a 30 s short (~80 words), measured on this account" if mins else
                              "not measured yet on this account (parts are made at the same time: usually fast)"),
               run_ + "   (reads options.voice + language; --speed 1.05 to change the pace, no edge-tts rate)",
               f'  3d: scene.json "voice": {{"text": "...", "voice": "{v}"}}   (+ "speed": 1.1 for the fast formula)']
    elif v.startswith("ai33:"):                            # ai33 (online): studio/voice_ai33.py through shorts_voice
        from studio import voice_ai33 as AI33
        ls = [f"VOICE-OVER: {v} = ai33 (online), a ready-made library voice. Never swap it for another voice; if it fails, tell the member the error."]
        bad = AI33.problem(v, o.get("language"))
        if bad:
            ls.append(f"  WARNING: {bad} - tell the member and wait for their choice (never swap the voice)")
        ls += [run_ + "   (reads options.voice + language; --speed 1.05 to change the pace, no edge-tts rate)",
               f'  3d: scene.json "voice": {{"text": "...", "voice": "{v}"}}   (+ "speed": 1.1 for the fast formula)']
    else:
        from studio.shorts import LANG_VOICE
        ev = v if v != "auto" else LANG_VOICE.get(str(o.get("language") or "English").strip().lower(), "en-US-AndrewNeural")
        ls = [f"VOICE-OVER: {v}" + (f" = the free voice for {o.get('language') or 'English'}: {ev}" if v == "auto" else " (a free neural voice)"),
              run_ + "   (reads options.voice)", f'  3d: scene.json "voice": {{"text": "...", "voice": "{ev}", "rate": "+6%"}}']
    return f"{bar}\n" + "\n".join(ls) + f"\n{bar}"


def style_block(slug):
    """`show`: the SAVED STYLE block (a request made from a saved short style) or the SAVE THIS FORMAT reminder (a competitor request)"""
    from studio.clipper import P, jl
    from app import short_saved as SV
    o = (jl(P(slug, "job.json"), {}) or {}).get("options") or {}
    if o.get("short_style"):
        return SV.block(o["short_style"], slug, o)
    if o.get("format") == "competitor":
        return SV.save_block(slug, o)
    return ""


def _opt(a, k, d=None):
    return a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d


def style_cmd(a):
    """save-style / apply-style / styles / style / rename-style / delete-style (app/short_saved.py)"""
    from app import short_saved as SV
    cmd, rest = a[0], a[1:]
    pos, skip = [], False
    for x in rest:                                     # positional words (options with a value: --name --from --notes ...)
        if skip:
            skip = False
        elif x in ("--name", "--from", "--notes", "--notes-file", "--engine", "--update"):
            skip = True
        elif not x.startswith("--"):
            pos.append(x)
    clean = lambda s: s.replace("\\", "/").strip("/").removeprefix("projects/")
    if cmd == "styles":
        rs = SV.requests()
        for r in rs:
            c = SV.card(r)
            print(f'{r["id"]:30s} {r.get("status"):6s} {c["engine"]:10s} {c["seconds"] or "?":>4} s  used {c["uses"]}x  "{c["name"]}"  '
                  f'from {c.get("from_slug") or "?"}')
        for x in SV.learning():
            print(f'{"(learning)":30s} {x["status"]:6s} "{x["name"]}" - ' + (f'NOT SAVED: run save-style {x["slug"]}' if x["status"] == "not_saved"
                                                                         else f'saved when {x["slug"]} is finished'))
        if not rs:
            print("no saved short styles yet (a competitor request with 'Save this format' ticked makes one)")
        return
    if not pos:
        sys.exit(f"usage: python -m app.shorts_req {cmd} <{'slug' if cmd in ('save-style', 'apply-style') else 'id'}> ...")
    if cmd == "save-style":
        nf = _opt(rest, "--notes-file")
        notes = open(nf, encoding="utf-8").read() if nf else _opt(rest, "--notes")
        sid = SV.save_from_request(clean(pos[0]), _opt(rest, "--name"), _opt(rest, "--from") and clean(_opt(rest, "--from")), notes,
                                   _opt(rest, "--engine"), _opt(rest, "--update"), media="--no-media" not in rest)
        r, rec = SV.get(sid)
        print(f"[style] {'refreshed' if (rec.get('source') or {}).get('refreshed_from', {}).get('request') == clean(pos[0]) else 'saved'} \"{r['name']}\" -> user_styles/{sid}/ ({rec['engine']}, {(rec.get('length') or {}).get('seconds') or '?'} s, "
              f"{len((rec.get('structure') or {}).get('beats') or [])} beats, poster: {'yes' if SV._media(sid, 'poster.jpg') else 'NO'}"
              f"{' (a frame of the reference - this PC only)' if r.get('preview_src') == 'reference' else ''})")
        if not rec.get("notes"):
            print(f"[style] NEXT: write the format notes (hook mechanics, captions, pace, ending - no sentence of theirs) under "
                  f"\"## Format notes (Claude)\" in user_styles/{sid}/STYLE.md, or re-run with --notes \"...\" --update {sid}")
        print(f"Tell the member: \"Saved as your short style {r['name']} - next time pick it in Shorts Studio step 1 (My short styles): "
              "same format, new topic, no upload.\"")
        return
    if cmd == "apply-style":
        SV.apply(clean(pos[0]), pos[1] if len(pos) > 1 else None); return
    if cmd == "style":
        print(SV.block(pos[0])); return
    if cmd == "rename-style":
        if len(pos) < 2:
            sys.exit('usage: python -m app.shorts_req rename-style <id> "<new name>"')
        r = SV.rename(pos[0], " ".join(pos[1:])); print(f"{r['id']} renamed to \"{r['name']}\""); return
    if cmd == "delete-style":
        u = SV.users(pos[0]) if SV._read(pos[0]) else {}
        r = SV.delete(pos[0]); print(f"deleted the saved short style \"{r.get('name')}\" ({r['id']})")
        if u.get("requests"):
            print(f"  {len(u['requests'])} request(s) still being made in it finish on their own copy: " + ", ".join(x["slug"] for x in u["requests"]))
        if u.get("autopilot"):
            print("  Autopilot Shorts used it: Autopilot pauses until the member picks another Shorts format (Change settings)")
        return


def main(a):
    if a and a[0] == "length":
        if len(a) < 2:
            sys.exit("usage: python -m app.shorts_req length <slug>")
        length(a[1].replace("\\", "/").strip("/").removeprefix("projects/")); return
    if a and a[0] in ("save-style", "apply-style", "styles", "style", "rename-style", "delete-style"):
        style_cmd(a); return
    R.main("shorts", a, _row, "app.shorts_req")
    if a and a[0] in ("add", "done") and len(a) > 1:       # a ticked "Save this format" never lapses silently (app/short_saved.py)
        from app import short_saved as SV
        SV.after_delivery(a[1].replace("\\", "/").strip("/").removeprefix("projects/"), a[0])
    if a and a[0] == "show" and len(a) > 1:
        slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/")
        sb = style_block(slug)
        if sb:
            print(sb)
        print(voice_block(slug))


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
