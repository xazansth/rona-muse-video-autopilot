# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The Editor window's Render button (2026-11-30, the owner: "a render button in the window ... it shouldn't be something hard to
guess"): ONE click renders the video the member looked at - on this PC, with no sentence to type - and finishes it, so the window
ends on "watch it, download it, post it".

  python -m app.editor_render <slug>      started as its own process by app.editor.render_start (the window's button);
                                          its output: projects/<slug>/editor_render.log

What it runs - each one the tool's own command, exactly as the make-video skill has Claude run it:
  1. python -m studio.render_parts <slug>                 build + render + join + the final check (black / frozen frames, codec)
  2. the sound, on the rendered video -> <video>_sd.mp4:
       a sound pass DESIGNED for this edit (sound/cues.json: cues Claude's sound designers placed, on this edit's cuts)
                                                          -> python -m studio.sounddesign apply <slug> <video>
       none                                               -> python -m studio.sounddesign auto <slug> <video>
                                                             (rule-based cues; "Without sound effects": voice + music)
     Which one it was is written down ("sound": designed | auto | off): the window says it before the click and on the
     finished video, and Claude reads it - a designed pass can still be mixed on a video that got the automatic one.
     A sound pass that does not finish never loses the render: the video is delivered as rendered, and the note says so.
  3. python -m app.status done <slug> <video>             the request is finished: its gates (the text-card check, a creator's
                                                          opt-out), its chapters, the member's library

Where it stands: projects/<slug>/editor_render.json ({"at", "pid", "step": starting | render | sound | finishing | done | stopped,
"error", "note", "qc", "sound", "video", "ended"}) - its OWN file, never job.json (the studio and the console write that one). A step
that fails stops THERE with its code ("error": render | check) and its words in the log; nothing is marked as an error and nothing
is thrown away: the window's button carries on from the parts that are rendered, or Claude does in the chat (`app.status show`
prints the EDITOR RENDER line). A video the last check refused (check) needs Claude: the window says so.
It never starts a paid Cloud render or a Fast export (the window's own CapCut / Premiere Pro box starts that one, by the member's
click: HOME's POST /api/fastexport), never posts, never asks YouTube for anything.
Check: python tools/editor_selftest.py"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
STATE = "editor_render.json"
LOG = "editor_render"                                     # projects/<slug>/editor_render.log (studio.detach)
STEPS = ("starting", "render", "sound", "finishing", "done", "stopped")
RUNNING = ("starting", "render", "sound", "finishing")


def state_path(slug, proj=None):
    return os.path.join(proj or PROJ, slug, STATE)


def read_state(slug, proj=None):
    """the render's own file -> a dict | None (never started, or a file that cannot be read)"""
    try:
        with open(state_path(slug, proj), encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


def write_state(slug, proj=None, **kw):
    """the file written whole (a temp file, then one swap): a reader never sees half of it. -> what it holds now"""
    p = state_path(slug, proj)
    d = read_state(slug, proj) or {}
    d.update(kw)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh)
    for _ in range(20):                                   # Windows: a reader holding it open blocks the swap for a moment
        try:
            os.replace(tmp, p)
            return d
        except PermissionError:
            time.sleep(0.05)
    try:
        os.remove(tmp)
    except OSError:
        pass
    return d


def _nums(xs):
    return sorted(float(x) for x in xs if isinstance(x, (int, float)) and not isinstance(x, bool))


def designed(slug, proj=None):
    """a sound pass DESIGNED for this edit: sound/cues.json holds cues Claude's sound designers placed - the automatic pass marks
    its own file with an "auto" block, and that one is simply made again - and the cut list their brief was written on
    (sound/cuts.json) is still the plan's: every shot starts where it did. Then those cues are mixed as they are (an automatic
    pass would write over a designer's work). The files' dates say nothing: on real projects the plan is written again an hour
    after the design - a footage redo, which moves no cut - and the cues stand on the voice-over's clock. No cut list (a pass
    placed by hand): it counts while the voice-over's words are not newer than it."""
    d = os.path.join(proj or PROJ, slug)
    p = os.path.join(d, "sound", "cues.json")
    try:
        with open(p, encoding="utf-8") as fh:
            cj = json.load(fh)
        cues = cj.get("cues") if isinstance(cj, dict) else None
        if not isinstance(cues, list) or not any(isinstance(c, dict) for c in cues) or "auto" in cj:
            return False
        try:
            with open(os.path.join(d, "sound", "cuts.json"), encoding="utf-8") as fh:
                cuts = json.load(fh)
        except (OSError, ValueError):
            cuts = None
        if not isinstance(cuts, list):
            return os.path.getmtime(p) >= os.path.getmtime(os.path.join(d, "words.json")) - 2
        with open(os.path.join(d, "plan.json"), encoding="utf-8") as fh:
            plan = json.load(fh)
        starts = _nums(s.get("start") for s in (plan.get("shots") or []) if isinstance(s, dict))[1:]   # (the cuts: every start but the first)
        cuts = _nums(cuts)
        return len(cuts) == len(starts) and all(abs(x - y) <= 0.06 for x, y in zip(cuts, starts))
    except (OSError, ValueError, AttributeError, TypeError):
        return False


def sound_kind(slug, proj=None, job=None):
    """the sound this video gets from the button: "off" (the member chose Without sound effects: voice + music), "designed" (the
    pass Claude's sound designers wrote for this edit, mixed as it is), "auto" (the tool's own rule-based pass)"""
    from studio.sounddesign import sfx_value
    if job is None:
        try:
            with open(os.path.join(proj or PROJ, slug, "job.json"), encoding="utf-8") as fh:
                job = json.load(fh)
        except (OSError, ValueError):
            job = {}
    o = job.get("options") if isinstance(job, dict) and isinstance(job.get("options"), dict) else {}
    if sfx_value(o.get("sfx")) is False:
        return "off"
    return "designed" if designed(slug, proj) else "auto"


def _run(args, env=None):
    """one of the tool's own commands; its lines go to this run's log -> its exit code"""
    print("[editor render] python " + " ".join(args[2:]), flush=True)
    try:
        return subprocess.run(args, cwd=ROOT, env=env).returncode
    except OSError as e:
        print(f"[editor render] could not start it: {e}", flush=True)
        return 1


def _tt(slug):
    """(video-time item 13) the video's time table (studio/timetable.py) written again once this run's own file says how it ended -
    the last step's end (app.status done, a child of this run) wrote it while this file still said the run was going on; never
    what stops the run"""
    try:
        from studio import timetable as TT
        TT.write_table(slug, os.path.join(PROJ, slug))
    except Exception:                                     # noqa: BLE001
        pass


def _stop(slug, code, why):
    """stopped: the file keeps the code (render = the render left no fresh video | check = the tool's last check refused the
    finished video), the log the words"""
    write_state(slug, step="stopped", error=code, ended=round(time.time(), 1))
    _tt(slug)
    print(f"[editor render] STOPPED ({code}): {why}", flush=True)
    return 1


def _qc_note(slug):
    """the final check's own words when it was not clean ('' = clean, or not known)"""
    try:
        with open(os.path.join(PROJ, slug, "progress.json"), encoding="utf-8") as fh:
            st = (json.load(fh).get("steps") or {}).get("qc") or {}
        return "" if int(st.get("pct") or 0) >= 100 else str(st.get("detail") or "")[:200]
    except (OSError, ValueError, TypeError, AttributeError):
        return ""


def run(slug, steps=_run):
    """the three steps for one video -> 0 (finished) | 1 (stopped: the state file says why). steps: the command runner (a test's)"""
    t0 = time.time()
    write_state(slug, pid=os.getpid(), step="render", error="", note="", qc="", sound="", video="", ended=None)
    from studio import detach
    final = os.path.join(PROJ, slug, "out", slug + ".mp4")
    steps([sys.executable, "-u", "-m", "studio.render_parts", slug], detach.marked_env("studio.render_parts"))
    try:                                                  # (render_parts ends with code 0 also when a part failed: its video decides)
        fresh = os.path.getsize(final) > 0 and os.path.getmtime(final) >= t0 - 2
    except OSError:
        fresh = False
    if not fresh:
        return _stop(slug, "render", "the render did not finish - its own lines say why (render.log, the lines above)")
    qc = _qc_note(slug)
    kind = sound_kind(slug)
    write_state(slug, step="sound", qc=qc, sound=kind)
    t1 = time.time()
    video, note = final, ""
    sd = final[:-4] + "_sd.mp4"
    code = steps([sys.executable, "-u", "-m", "studio.sounddesign", "apply" if designed(slug) else "auto", slug, final], None)
    try:
        mixed = code == 0 and os.path.getsize(sd) > 0 and os.path.getmtime(sd) >= t1 - 2
    except OSError:
        mixed = False
    if mixed:
        video = sd
    else:
        note, kind = "sound", ""                          # (the page says it in the member's language)
        print("[editor render] the sound pass did not finish - the video is delivered as rendered", flush=True)
    write_state(slug, step="finishing", note=note, sound=kind)
    rel = f"{slug}/out/{os.path.basename(video)}"
    code = steps([sys.executable, "-u", "-m", "app.status", "done", slug, rel], dict(os.environ, RONA_NO_SUGGEST="1"))
    if code != 0:
        return _stop(slug, "check", "the finished video was not accepted by the tool's last check - its reason is in the lines above")
    write_state(slug, step="done", video=rel, ended=round(time.time(), 1))
    _tt(slug)
    print(f"[editor render] finished: projects/{rel}", flush=True)
    return 0


def main(a):
    if len(a) != 1 or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    from app import editor as E
    slug = a[0].replace("\\", "/").strip("/").removeprefix("projects/")
    if not E.slug_ok(slug) or not os.path.isfile(os.path.join(PROJ, slug, "job.json")):
        print(f"no such request: {a[0]}")
        return 2
    return run(slug)


if __name__ == "__main__":
    try:
        from studio.progress import live_output
        live_output()
    except Exception:                                     # noqa: BLE001
        pass
    from studio import detach
    with detach.ending("app.editor_render"):
        main(sys.argv[1:])
