# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""HEAD CAST STUDIO console tool: requests saved by the page's "Head Cast Studio" tab (projects/<slug>/job.json, kind "headcast").
A member's raw talking-head video + a style (or their own reference) -> edited long-form 16:9 and / or 9:16 shorts (see the
facecam-headcast skill, .claude/skills/facecam-headcast/SKILL.md).

  python -m app.headcast list                               head cast requests (waiting first): style, output format
  python -m app.headcast show <slug>                        what the member asked for (style, format, script, instructions, uploads)
  python -m app.headcast rules <slug>                       only the member's rules (they beat the style defaults; re-read at every step)
  python -m app.headcast start <slug>
  python -m app.headcast set <slug> <stage> <pct> [detail]  stages: upload | transcribe | cut | broll | graphics | render | check
  python -m app.headcast add <slug> <video> [...]           one finished video shows on the page right away (path inside projects/)
  python -m app.headcast done <slug> [videos...]            all done (no paths = every out/*.mp4 of the request + its sub-projects <slug>_*)
  python -m app.headcast error <slug> <message>
  python -m app.headcast styles                             the style list the page shows (groups: your styles, Clipper styles, creator looks)

Files in the request folder: raw.<ext> (the recording), ref/ref.<ext> (when the member uploaded a reference), script.txt (optional).
Engine: studio.facecam (`new <slug>_N projects/<slug>/raw.<ext>`, facecam.json "style" = options.engine_style, ingest, cut, nouns/broll, beats, make).
"my reference" = the member's own reference (upload in ref/ or options.ref_link): break it down first (the video-reaper skill's flow, format "short"),
then edit in that look. Styles are "<Name>-style" = inspired by a creator's editing look; never use their name, face, logo or copy in the video.
Style groups (studio.facecam.styles()): "user" = the member's trained styles (Video Reaper "format": "headcast", user_styles/<id>/theme.py
HEADCAST; `facecam new ... --style <id>`), "clipper" = Clipper 1 ... Clipper 16 (9:16 ONLY: `--style clipperN`, no --aspect), "creator" =
the "<Name>-style" presets (16:9 + 9:16). options.long_style: output "both" with a 9:16-only style = the clipper style makes the shorts,
long_style (default LONG_DEFAULT) the 16:9 long video; `show` prints the plan.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, re, sys
from app import reqtool as R

STAGES = [("upload", "Video upload"), ("transcribe", "Transcribe + track the face"), ("cut", "Cut silences + retakes"),
          ("broll", "B-roll on the nouns"), ("graphics", "Captions + graphics"), ("render", "Render"), ("check", "Check + deliver")]

# The page shows studio.facecam.styles() (the member's trained styles, the 16 Clipper styles, every studio/headcast_styles.py preset,
# "<Name>-style") through _engine_styles() below; this static list is only the fallback when the engine cannot be imported.
_BOTH, _SHORT = ["16:9", "9:16"], ["9:16"]
FALLBACK = [
    {"id": "gadzhi", "name": "Iman Gadzhi-style", "engine": "gadzhi", "group": "creator", "aspects": _BOTH, "best": "16:9",
     "tagline": "Cinematic educator: moody grade, long takes with slow push-ins, caps lower-thirds, side cards."},
    {"id": "hormozi", "name": "Alex Hormozi-style", "engine": "hormozi", "group": "creator", "aspects": _BOTH, "best": "16:9",
     "tagline": "Bold value: hard punch-in cuts, note cards typing beside you, purple + yellow slams, big caps captions on shorts."},
    {"id": "denzel", "name": "Yomi Denzel-style", "engine": "denzel", "group": "creator", "aspects": _BOTH, "best": "16:9",
     "tagline": "Bright tutorial: warm high-key look, angle changes, white word captions, white + orange cards."},
    {"id": "louiskey", "name": "Louis Key-style", "engine": "louiskey", "group": "creator", "aspects": _BOTH, "best": "16:9",
     "tagline": "Minimal keynote: warm soft grade, side text with one red word, big red numbers, light keynote cards."},
    {"id": "notebook", "name": "Ali Abdaal-style", "engine": "notebook", "group": "creator", "aspects": _BOTH, "best": "9:16",
     "tagline": "Notebook (shorts): the key line writes itself at the top as you say it, karaoke pill captions, gold rolling numbers."},
    {"id": "essay", "name": "Dan Koe-style", "engine": "essay", "group": "creator", "aspects": _BOTH, "best": "9:16",
     "tagline": "Quiet Essay (shorts): one locked close-up, small serif captions, a black hook band on the first line."},
    {"id": "editorial", "name": "Codie Sanchez-style", "engine": "editorial", "group": "creator", "aspects": _BOTH, "best": "9:16",
     "tagline": "Editorial Teacher (shorts): serif captions, the key word on its own big line, a white title-box hook."},
    {"id": "diary", "name": "Diary of a CEO-style", "engine": "diary", "group": "creator", "aspects": _BOTH, "best": "9:16",
     "tagline": "Cinematic Interview (shorts): low-key dark grade, angle-change punches, small white captions, a promise banner."},
    {"id": "framed", "name": "Chris Williamson-style", "engine": "framed", "group": "creator", "aspects": _BOTH, "best": "9:16",
     "tagline": "Cinematic Essay (shorts): a rounded square window on black, b-roll on almost every phrase, teal cards."},
    {"id": "tierlist", "name": "Graham Stephan-style", "engine": "tierlist", "group": "creator", "aspects": _BOTH, "best": "9:16",
     "tagline": "Desk Ranker (shorts): a live tier-list board under you, items fly into their rows."},
    {"id": "techtest", "name": "Mrwhosetheboss-style", "engine": "techtest", "group": "creator", "aspects": _BOTH, "best": "9:16",
     "tagline": "Product Test (shorts): mint gradient keyword caps, price-ladder tags, contender badges."},
    {"id": "clipper1", "name": "Clipper 1", "engine": "clipper1", "group": "clipper", "aspects": _SHORT, "best": "9:16",
     "tagline": "Our pro short-form look: graphics act out every line, glowing accent word, captions behind you."},
]
NOTE = "Styles marked \"-style\" are inspired by an editing look. Not affiliated with or endorsed by those creators."
GROUPS = [{"id": "user", "name": "Your styles"}, {"id": "clipper", "name": "Clipper styles - pro short-form looks"},
          {"id": "creator", "name": "Creator-inspired looks"}]
LONG_DEFAULT = "hormozi"          # the 16:9 long video of an output "both" request whose style makes Shorts (9:16) only (a Clipper style)
KEYS = ("id", "name", "tagline", "engine", "group", "aspects", "best", "base", "preview", "poster", "user")


def _engine_styles():
    try:                                   # reloaded every call: the running page must see style updates without a restart
        import importlib
        try:
            for m in ("studio.clipstyles", "studio.headcast_styles", "studio.facecam"):
                if m in sys.modules:
                    importlib.reload(sys.modules[m])
            from studio import facecam as F
        finally:
            sys.path[:] = path0 + [p for p in dict.fromkeys(sys.path) if p not in path0]
    except Exception:
        return None
    for name in ("styles", "STYLES", "HEADCAST_STYLES"):
        v = getattr(F, name, None)
        try:
            v = v() if callable(v) else v
        except Exception:
            continue
        if isinstance(v, dict):
            v = [dict(s, id=k) if isinstance(s, dict) else {"id": k, "name": str(s)} for k, s in v.items()]
        if isinstance(v, (list, tuple)) and v:
            out = []
            for s in v:
                s = s if isinstance(s, dict) else {"id": str(s), "name": str(s)}
                if s.get("id") and not s.get("hidden"):
                    e = {k: s.get(k) for k in KEYS if k in s}
                    e.update(name=s.get("name") or s["id"], tagline=s.get("tagline") or s.get("desc") or "",
                             engine=s.get("engine") or s.get("module") or s["id"], group=s.get("group") or "creator",
                             aspects=s.get("aspects") or list(_BOTH), user=bool(s.get("user")))
                    e.setdefault("best", e["aspects"][0])
                    out.append(e)
            if out:
                return out
    return None


def styles():
    return _engine_styles() or [dict(s, user=False, preview=None, poster=None) for s in FALLBACK]


def shorts_only(style):
    """True when the style makes Shorts (9:16) only (the Clipper styles)"""
    return "16:9" not in (style.get("aspects") or _BOTH)


def new_request(title, filename, save, opts, ref=None):
    """save(path) streams the talking-head upload to disk; ref = (filename, save) of an uploaded reference, optional"""
    import os
    files = [("raw" + (os.path.splitext(filename)[1].lower() or ".mp4"), save)]
    if ref:
        files.append(("ref/ref" + (os.path.splitext(ref[0])[1].lower() or ".mp4"), ref[1]))
    return R.new_request("headcast", STAGES, title or os.path.splitext(filename)[0], opts, files, fallback="headcast")


def _row(j):
    o = j["options"]
    return (f'style={str(o.get("style")):10s} format={o.get("output")} shorts={o.get("shorts")} script={"yes" if o.get("script") else "no"}'
            + (f' long_style={o.get("long_style")}' if o.get("long_style") else ""))


def plan(o, slug="<slug>", raw="raw.<ext>"):
    """what to run for a request's options (show prints it): one facecam sub-project per short + one for the 16:9 long video"""
    st, out, n = o.get("style") or o.get("engine_style"), o.get("output"), o.get("shorts") or 0    # old pages said engine_style clipper1: options.style wins
    if o.get("style") == "reference":
        return ["reference: break the member's reference down first (the Video Reaper flow: the video-reaper skill, .claude/skills/video-reaper/SKILL.md), then edit in that look"]
    lines, clip = [], bool(re.fullmatch(r"clipper\d{1,2}", str(st or "")))
    if out in ("short", "both"):
        subs = f"{slug}_1" + (f" ... {slug}_{n}" if n > 1 else "")
        lines.append(f"{n} short(s) 9:16 ({subs}): python -m studio.facecam new {slug}_<N> projects/{slug}/{raw} --style {st}"
                     + ("" if clip else " --aspect 9:16"))
        if clip:
            lines.append(f"  {st} is a Clipper style: `facecam auto` does not draft its beats - write them by hand (nouns / broll --insert, "
                         f"then its devices: studio/{st}.py docstring)")
    if out in ("long", "both"):
        ls = o.get("long_engine") or o.get("long_style") or st
        lines.append(f"1 long video 16:9 ({slug}_long): python -m studio.facecam new {slug}_long projects/{slug}/{raw} --style {ls} --aspect 16:9"
                     + (f"   ({o.get('style_name')} makes Shorts (9:16) only: the long video uses {o.get('long_style_name') or ls})"
                        if o.get("long_style") else ""))
    if o.get("user_style"):
        lines.append(f"{o.get('style_name')} = the member's trained style (user_styles/{o.get('style')}/theme.py HEADCAST)")
    lines.append(f"the member's rules (RULES above) reach every sub-project: studio/density.py reads projects/{slug}/job.json for "
                 f"{slug}_<N> / {slug}_long")
    lines.append("talking-head effects (optional ACCENTS on the key word, max one every ~8 s, b-roll first stays): facecam.json beats "
                 "{\"type\": \"talkfx\", \"fx\": ..., \"at\": \"<word>\", \"dur\": 2} in every style (16:9 + 9:16; not in a window / framed "
                 "layout) - `python -m studio.talkfx list` / `info <fx>`; reels, numbers, names = the member's own (never invented)")
    return lines


def main(a):
    if a and a[0] == "styles":
        print(json.dumps(styles(), indent=1, ensure_ascii=False)); return
    R.main("headcast", a, _row, "app.headcast")
    if a and a[0] == "show" and len(a) > 1:
        try:
            j = R._load(a[1].replace("\\", "/").strip("/").removeprefix("projects/"))[1]
            print("plan:\n  " + "\n  ".join(plan(j.get("options") or {}, j.get("slug") or "<slug>", j.get("audio") or "raw.<ext>")))
        except SystemExit:
            pass


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
