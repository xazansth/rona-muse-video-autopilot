# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""STICKMAN STUDIO console tool (V3.5): requests saved by the page's "Stickman Studio" tab (projects/<slug>/job.json, kind "stickman").
The member picks Short (9:16) or Long-form (16:9), a look (a built-in stickman theme or one of their cloned looks), a FORMAT (explainer
story / compilation list / ...), gives an idea or a script and a voice-over; Claude builds the scene.json and renders it with
studio.stickman (see the stickman skill, .claude/skills/stickman/SKILL.md: "Stickman Studio" + "Stickman").

  python -m app.stickman_req formatref <slug>                   format "From a YouTube link": fetch that video's transcript -> format_ref.md
  python -m app.stickman_req list                               stickman requests (waiting first): aspect, look, format, voice
  python -m app.stickman_req show <slug>                        everything the member asked for + RULES + VOICE-OVER + the exact BUILD commands
  python -m app.stickman_req rules <slug>                       only the member's rules (empty box = the look decides)
  python -m app.stickman_req start <slug>
  python -m app.stickman_req set <slug> <stage> <pct> [detail]  stages: request script voice animate render sound check
  python -m app.stickman_req add <slug> <video> [...]           a finished video shows on the page right away (path inside projects/)
  python -m app.stickman_req done <slug> [videos...]            all done (no paths = every out/*.mp4 of the request, the _sd copy preferred)
  python -m app.stickman_req error <slug> <message>

Old Shorts Studio stickman requests (kind "shorts", format "stickman") and old Style catalog "Stickman · <look>" requests keep loading in
app.shorts_req / app.status; new ones come from this tab.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, sys
from app import reqtool as R

STAGES = [("request", "Request saved"), ("script", "Write the script"), ("voice", "Voice-over"), ("animate", "Animate the stickman"),
          ("render", "Render"), ("sound", "Sound pass"), ("check", "Check + deliver")]
ASPECTS = {"9:16": "Short (9:16)", "16:9": "Long-form (16:9)"}
# the page's format picker -> the recipe in research/stick_learn/FORMATS.md (and the docstring of studio/stickman)
FORMATS = {
    "explainer": ("Explainer story", "hook question -> the belief -> the hidden mechanism -> the truth -> a line that makes people take sides; one beat "
                  "per sentence, a white card / number every ~8 s (FORMATS.md 'A. Explainer story')"),
    "compilation": ("Compilation / top-N list", "'N worst ways to ...', 'N strange ...': a 5-10 s cold-open hook (the most shocking entry, cut "
                    "before the payoff) -> a contents grid -> numbered entries, each = title strip / number card -> establishing place + date "
                    "title -> setup -> escalation -> a giant-face reaction -> the payoff -> a 1-beat hand-off to the next number; the best entry "
                    "last (FORMATS.md 'B. Compilation / top-N')"),
    "storytime": ("Storytime (first person)", "'That time I ...': a presenter beat with the topic on a whiteboard -> flashback scenes -> the "
                  "twist -> back to the presenter for the lesson / joke (FORMATS.md 'C. Storytime')"),
    "link": ("From a YouTube link", "any video's format: paste its link, Claude copies the STRUCTURE (hook, sections, pacing, ending) "
             "in the member's own words and look (python -m app.stickman_req formatref <slug>)"),
    "pov": ("POV loop (shorts)", "8-12 s, no voice: a fixed header with the line, one beat whose camera reveals and returns to the first "
            "framing (studio/stickman docstring 'Formats', FORMATS.md 'D. POV loop')"),
}


def new_request(title, opts, files=()):
    fmt = opts.get("format") or "explainer"
    o = dict(opts, format=fmt, format_name=FORMATS.get(fmt, (fmt,))[0], style_name=f"Stickman · {opts.get('look_name') or opts.get('look')}")
    return R.new_request("stickman", STAGES, title, o, files, fallback="stickman",
                         first_detail=f'{ASPECTS.get(o.get("aspect"), o.get("aspect"))}, look {o.get("look")}, {o["format_name"]}')


def _row(j):
    o = j["options"]
    return f'aspect={o.get("aspect"):5s} look={str(o.get("look")):18s} format={str(o.get("format")):11s} voice={o.get("voice")}'


def look_info(look):
    """(theme dict or None, 'built-in' | 'cloned' | 'unknown')"""
    from studio.stickman import themes as T
    if look in T.THEMES:
        return T.THEMES[look], "built-in"
    th = T.load_user(look)
    return (th, "cloned") if th else (None, "unknown")


def build_block(slug):
    """the exact build commands for this request (printed by `show`)"""
    from studio.clipper import P, jl
    j = jl(P(slug, "job.json"), {}) or {}
    o = j.get("options") or {}
    look, aspect, fmt, bar = o.get("look") or "classic", o.get("aspect") or "16:9", o.get("format") or "explainer", "=" * 72
    th, kind = look_info(look)
    v = str(o.get("voice") or "auto")
    if v == "own" and o.get("own_audio"):
        voice = f'{{"audio": "projects/{slug}/{o["own_audio"]}"' + (', "text": "<their script = caption spelling only>"' if o.get("script") else "") + "}"
    elif v == "auto":
        from studio.shorts import LANG_VOICE
        ev = (th or {}).get("voice", {}).get("voice") if (o.get("language") or "English").lower() == "english" else None
        ev = ev or LANG_VOICE.get(str(o.get("language") or "English").strip().lower(), "en-US-AndrewNeural")
        voice = f'{{"text": "<the script>", "voice": "{ev}"}}   (the look\'s free voice for {o.get("language") or "English"})'
    else:
        voice = f'{{"text": "<the script>", "voice": "{v}"' + (', "max_pause": .6' if aspect == "16:9" else "") + "}   (never swap the member's voice)"
    out = "out/video.mp4" if aspect == "16:9" else "out/short.mp4"
    fl = []
    if fmt == "link":
        fl = [f"  FORMAT FROM A LINK: {o.get('format_link')}",
              f"  0. python -m app.stickman_req formatref {slug}   (transcript + numbers of that video under the YouTube lock -> projects/{slug}/format_ref.md)",
              "     READ it and write projects/{0}/format_map.md: the hook (first 2-3 lines: what it promises / withholds), every section with its % of".format(slug),
              "     the runtime and what happens in it (setup, list entries, turns, reveals, callbacks), words per second, the ending (payoff / question /",
              "     CTA), recurring devices (count-downs, date titles, 'but here's the thing' turns). Then write the member's script on THEIR idea with",
              "     the SAME structure, proportions and pacing (scaled to their length). Never copy sentences, jokes, names or facts from the reference;",
              "     the drawing comes from the chosen LOOK, not from the reference. Tell the member the format you found in 3-4 lines."]
    ls = [f"BUILD (stickman, {ASPECTS.get(aspect, aspect)}, look '{look}' = " + (f"{th['name']}, {kind}" if th else "NOT FOUND on this PC - ask the member") + ")",
          f"  FORMAT {fmt}: {FORMATS.get(fmt, (fmt, 'see research/stick_learn/FORMATS.md'))[1]}", *fl,
          "  1. read the stickman skill (.claude/skills/stickman/SKILL.md), the studio/stickman/__init__.py docstring, research/stick_learn/FORMATS.md",
          f"  2. write projects/{slug}/scene.json: {{\"theme\": \"{look}\", \"aspect\": \"{aspect}\", \"voice\": {voice}, \"beats\": [...]}}"
          + ("  (+ \"part_s\": 60)" if aspect == "16:9" else ""),
          f"     length: " + ("the member's recording sets it" if v == "own" else
                              ("8-15 min long-form unless the member's notes say otherwise; measured outliers of the niche win" if aspect == "16:9"
                               else "measured from the niche's outlier shorts (python -m app.shorts_req length logic; stickman fallback 25 s)")),
          f"  3. python -m studio.stickman check projects/{slug}       (fix EVERY warning)",
          f"     cd projects/{slug}/hf && npx hyperframes snapshot --at <key words> --no-end -o ../out/snaps   (npx.cmd on Windows) -> LOOK",
          f"  4. RONA_NO_AUTO_SFX=1 RONA_WORKERS=2 python -m studio.stickman render projects/{slug}" + (" [--part-s 60] [--only 2,3]" if aspect == "16:9" else "")
          + f"   -> projects/{slug}/{out}",
          f"     (PowerShell: $env:RONA_NO_AUTO_SFX='1'; $env:RONA_WORKERS='2'; python -m studio.stickman render projects/{slug})",
          f"  5. LOOK at a sheet: ffmpeg -i projects/{slug}/{out} -vf \"fps=1,scale=320:-2,tile=8x6\" -frames:v 1 projects/{slug}/out/sheet.jpg",
          (f"  6. sound pass: python -m studio.sounddesign brief {slug} projects/{slug}/{out} -> the agent(s) brief prints (a video over"
           f" 6 min: 3 at once, then python -m studio.sounddesign merge {slug}) -> gaps + the gap filler -> check -> apply"
           f" -> {out[:-4]}_sd.mp4   (no agent tool: python -m studio.sounddesign auto {slug} projects/{slug}/{out})" if R.sfx_on(j) else
           f"  6. NO sound effects (the member's choice, SOUND block): no \"sfx\" cues in scene.json, no agents -> "
           f"python -m studio.sounddesign auto {slug} projects/{slug}/{out} --no-sfx -> {out[:-4]}_sd.mp4 (voice + music, -14 LUFS)"),
          f"  7. python -m app.stickman_req done {slug}"]
    if th:
        ls.append(f"  LOOK RULES ({look}): {th.get('accept', '')}")
        if th.get("sets"):
            ls.append(f"  SETS: {th['sets']}")
    if kind == "cloned":
        ls.append(f"  cloned look: user_styles/{look}/theme.json (research/STICK_NOTES.md, the reference sheets) - rebuild the look, never the reference's characters / text")
    return f"{bar}\n" + "\n".join(ls) + f"\n{bar}"


def formatref(slug):
    """the reference video of a "From a YouTube link" request: transcript + meta + its channel's top uploads (Script Reaper fetch, YouTube
    lock, cached) -> projects/<slug>/format_ref.md for Claude to map the format"""
    from studio.clipper import P, jl
    from studio import scripter as SC
    o = (jl(P(slug, "job.json"), {}) or {}).get("options") or {}
    url = o.get("format_link")
    if not url:
        sys.exit(f"{slug}: no format_link (the request's format is {o.get('format')})")
    src = SC.fetch(url)
    md = ("# Format reference (structure only - never copy its sentences, names, jokes or facts)" + chr(10) * 2 + SC._source_block(src, 12000))
    open(P(slug, "format_ref.md"), "w", encoding="utf-8").write(md)
    print(f"format reference -> projects/{slug}/format_ref.md ({len(md.split())} words): read it, write format_map.md, then the script")


def main(a):
    if a and a[0] == "formatref" and len(a) > 1:
        return formatref(a[1].replace("\\", "/").strip("/").removeprefix("projects/"))
    R.main("stickman", a, _row, "app.stickman_req")
    if a and a[0] == "show" and len(a) > 1:
        slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/")
        from app.shorts_req import voice_block            # the member's voice: who it is, warnings, measured speed (engine lines: BUILD)
        print(chr(10).join(ln for ln in voice_block(slug).splitlines() if not ln.lstrip().startswith(("fact /", "3d:", "(copies", "prints the"))))
        o = (R._load(slug)[1].get("options") or {})
        if o.get("short_style"):                         # an Autopilot Short in one of the member's saved short styles (stickman engine)
            from app import short_saved as SV
            print(SV.block(o["short_style"], slug, o, sub=slug, tool="app.stickman_req"))
        print(build_block(slug))


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
