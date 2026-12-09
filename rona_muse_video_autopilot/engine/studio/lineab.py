# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The assembly line's A/B (video-time item 8, 2026-12-06) - what unlocks the page's assembly line (studio/linejob.py UNLOCK), with the
owner's yes: ONE voice-over made twice on this PC from the same plan - today's flow first, then the assembly line -, each in a copy of
its own, and the two time tables side by side.

  python -m studio.lineab <slug>                   what it would make (the checks, the two copies) - nothing is made
  python -m studio.lineab <slug> --yes             make both, one after the other, then the report
  python -m studio.lineab <slug> --yes --detach    the same as a process of its own (its output: projects/zz-ab-<slug>.ab.log)
  python -m studio.lineab <slug> --report          the report again from the two copies as they are
  python -m studio.lineab <slug> --arm today|line  one arm (the A/B runs each one in a process of its own)

It refuses: a request with no voice-over, words.json or plan.json; while another video is being made on this PC (the footage queue, a
request running / queued / in review, a live render lock); a video the assembly line would not make (the line's own ladder in its own
words - but for its footage having begun: the copies start fresh); a copy folder that is there already (an earlier A/B: nothing is ever
deleted here).
The copies: projects/zz-ab-<slug>-today and projects/zz-ab-<slug>-line, each made right before its arm runs - the voice-over,
words.json, plan.json and the request's options unchanged; its voice-over, transcript and plan done, so both start at the footage.
Each arm runs app/jobs.py pipeline() in a process of its own with linejob.FORCE = its arm ("today" never asks the line; "line" makes it
whatever the switch says), the footage auto approved (the line has no Approve step) and RONA_NO_SMARTLIB=1 (two test videos never feed
the member's Smart finder).
The report: projects/zz-ab-<slug>.ab.md + .ab.json - both time tables (studio.timetable build) side by side and whole, each one's wall
time, the difference, the minutes the line's parts rendered while its footage was still being found (each "part k: rendered in X min"
span of its times.log before the last "fetch done" / "redo done"), the render quality of each (today's page render: -q draft; the line:
render_parts' -q standard) with each one's part renders alone (today: its Render video stage; the line: its "part k: rendered in X min"
added up - the qualities differ, so the wall-time difference holds the overlap AND the render's own speed: these two minutes tell them
apart), the tokens of the studio's own Claude runs (effort.json) and both finals (duration, size, parts, the final
QC). An assembly line arm that did not make its video (it fell back, it was not made by the line, it stopped) makes the A/B NOT valid:
"the A/B is not valid: <why>", exit 1.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, os, re, shutil, subprocess, sys, time, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
ARMS = ("today", "line")             # (in this order: today's flow first)
LIVE = {"running": "being made", "queued": "waiting in the queue", "review": "waiting for its footage review"}
QUALITY = {"today": "-q draft (the page's own render, app/jobs.py s_render)",
           "line": "-q standard (render_parts' part render, with the GPU when this PC has one)"}
USAGE = ("usage: python -m studio.lineab <slug> [--yes [--detach]]   |   python -m studio.lineab <slug> --report   |   "
         "python -m studio.lineab <slug> --arm today|line")
_TL = re.compile(r"^\d\d:\d\d:\d\d \+(\d+):(\d\d)\s+(.*)$")


def arm_slug(slug, arm):
    return f"zz-ab-{slug}-{arm}"


def report_paths(slug):
    base = os.path.join(PROJ, f"zz-ab-{slug}")
    return base + ".ab.md", base + ".ab.json"


def _read(p, default=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# ------------------------------------------------------------------ the checks
def source_problem(slug):
    """-> (the request's job.json, why it cannot be made twice - or None)"""
    pd = os.path.join(PROJ, slug)
    j = _read(os.path.join(pd, "job.json"))
    if not isinstance(j, dict):
        return None, f"there is no request projects/{slug}/job.json"
    a = j.get("audio")
    if not a or not os.path.isfile(os.path.join(pd, str(a))):
        return j, "it has no voice-over"
    if not os.path.isfile(os.path.join(pd, "words.json")):
        return j, "it has no words.json (its voice-over is not transcribed)"
    if not os.path.isfile(os.path.join(pd, "plan.json")):
        return j, "it has no plan.json (it is not planned)"
    return j, None


def busy():
    """another video being made on this PC -> why, or None: the footage queue, a request running / queued / in review, a live render
    lock"""
    try:
        from studio import joblock
        q = joblock.queue()
    except Exception:                                                   # noqa: BLE001
        q = []
    if q:
        return f"{(q[0] if isinstance(q[0], dict) else {}).get('slug') or 'a video'} is in this PC's footage queue"
    for p in sorted(glob.glob(os.path.join(glob.escape(PROJ), "*", "job.json"))):
        d = _read(p)
        if isinstance(d, dict) and d.get("status") in LIVE:
            return f"the request {d.get('slug') or os.path.basename(os.path.dirname(p))} is {LIVE[d['status']]}"
    from studio import render_parts as RP
    from studio.joblock import _alive
    for p in glob.glob(os.path.join(glob.escape(PROJ), "*", ".render.*.lock")):
        pid = os.path.basename(p)[len(".render."):-len(".lock")]
        try:
            fresh = time.time() - os.path.getmtime(p) < RP.LOCK_STALE
        except OSError:
            fresh = False
        if fresh and pid.isdigit() and int(pid) != os.getpid() and _alive(int(pid)):
            return f"a render of {os.path.basename(os.path.dirname(p))} runs (pid {pid})"
    return None


def ladder_why(slug, j):
    """the assembly line's own ladder on the request as its copies start (auto approved; its footage not begun) -> why not, or None"""
    from studio import linejob as LJ
    from app import jobs as J
    jj = json.loads(json.dumps(j))
    jj.setdefault("options", {})["auto_approve"] = True
    jj["slug"] = slug
    jj.pop(LJ.KEY, None)
    return LJ.refusal(jj, J, fresh=True)


def refusal(slug):
    """why the A/B is not made now (its first no), or None"""
    j, why = source_problem(slug)
    if why:
        return why
    why = busy()
    if why:
        return f"another video is being made on this PC: {why}"
    why = ladder_why(slug, j)
    if why:
        return f"the assembly line would not make it: {why}"
    for arm in ARMS:
        if os.path.exists(os.path.join(PROJ, arm_slug(slug, arm))):
            return (f"projects/{arm_slug(slug, arm)} is there already (an earlier A/B - nothing is deleted here: move it away "
                    "first)")
    return None


# ------------------------------------------------------------------ the two arms
def make_copy(slug, j, arm):
    """projects/zz-ab-<slug>-<arm>: the voice-over, words.json, plan.json and the options unchanged; voice / transcript / plan done"""
    from app import jobs as J
    s = arm_slug(slug, arm)
    src, dst = os.path.join(PROJ, slug), os.path.join(PROJ, s)
    os.makedirs(dst)
    for f in (str(j["audio"]), "words.json", "plan.json"):
        shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
    done = ("upload", "transcribe", "plan")
    nj = {"id": uuid.uuid4().hex[:8], "slug": s, "title": f"A/B {arm}: {j.get('title') or slug}", "created": time.time(),
          "status": "queued", "stage": "fetch", "options": json.loads(json.dumps(j.get("options") or {})),
          "stages": {k: {"label": lab, "status": "done" if k in done else "pending", "pct": 100 if k in done else 0, "detail": ""}
                     for k, lab in J.STAGES},
          "audio": j["audio"], "audio_seconds": j.get("audio_seconds"), "ab": {"of": slug, "arm": arm}}
    with open(os.path.join(dst, "job.json"), "w", encoding="utf-8") as fh:
        json.dump(nj, fh, indent=1, ensure_ascii=True)
    return nj


def run_arm(slug, arm):
    """one arm, in this process: linejob.FORCE = the arm, RONA_NO_SMARTLIB=1, the footage auto approved, app/jobs.py pipeline() -> exit
    code (0 = its video was made)"""
    import threading
    from studio import linejob as LJ
    from app import jobs as J
    LJ.FORCE = arm
    os.environ["RONA_NO_SMARTLIB"] = "1"
    s = arm_slug(slug, arm)
    j = _read(os.path.join(J.PROJ, s, "job.json"))
    if not isinstance(j, dict) or not j.get("id"):
        print(f"[lineab] there is no projects/{s}/job.json - python -m studio.lineab {slug} --yes makes it", flush=True)
        return 2
    j.setdefault("options", {})["auto_approve"] = True
    J.JOBS[j["id"]] = j
    J.RT[j["id"]] = {"review": threading.Event()}
    J.save(j)
    J.pipeline(j)
    print(f"[lineab] {arm}: {j.get('status')}" + (f" - {j.get('error')}" if j.get("error") else ""), flush=True)
    return 0 if j.get("status") == "done" else 1


def _child(args, env):
    return subprocess.run(args, cwd=ROOT, env=env).returncode


def make_both(slug, j, say=print):
    """today's arm, then the line's - each copy made right before its arm, each arm a process of its own -> {arm: exit code}"""
    rcs = {}
    for arm in ARMS:
        make_copy(slug, j, arm)
        env = dict(os.environ, RONA_NO_SMARTLIB="1", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        say(f"[lineab] {arm}: projects/{arm_slug(slug, arm)} - started {time.strftime('%H:%M:%S')}")
        rcs[arm] = _child([sys.executable, "-u", "-m", "studio.lineab", slug, "--arm", arm], env)
        say(f"[lineab] {arm}: ended {time.strftime('%H:%M:%S')} (exit {rcs[arm]})")
    return rcs


# ------------------------------------------------------------------ the report
def overlap_min(text):
    """the minutes the line's parts rendered while its footage was still being found: each "part k: rendered in X min" span (its
    line's time minus X) up to the last "fetch done" / "part k: redo done" of its times.log"""
    rows = []
    for ln in (text or "").splitlines():
        m = _TL.match(ln.strip())
        if m:
            rows.append((int(m.group(1)) * 60 + int(m.group(2)), m.group(3)))
    ends = [t for t, msg in rows if msg.startswith("fetch done") or re.match(r"part \d+: redo done", msg)]
    if not ends:
        return 0.0
    last, tot = max(ends), 0.0
    for t, msg in rows:
        m = re.match(r"part \d+: rendered in ([\d.]+) min", msg)
        if m:
            tot += max(0.0, min(t, last) - (t - float(m.group(1)) * 60))
    return round(tot / 60, 1)


def render_min(j, times_text):
    """the minutes of a copy's part renders alone (not its build, not its join): the line's "part k: rendered in X min" added up when
    the line made it, else the page's own Render video stage (its start to its end) - None when not known"""
    rec = j.get("line") if isinstance(j.get("line"), dict) else {}
    if rec.get("state") == "done":
        xs = [float(m) for m in re.findall(r"part \d+: rendered in ([\d.]+) min", times_text or "")]
        return round(sum(xs), 1) if xs else None
    st = (j.get("stages") or {}).get("render") or {}
    a, b = st.get("started"), st.get("ended")
    return round((b - a) / 60, 1) if _num(a) and _num(b) and b >= a else None


def _probe(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True,
                             text=True, errors="replace", timeout=60).stdout.strip()
        return round(float(out), 1)
    except Exception:                                                   # noqa: BLE001
        return None


def arm_facts(s):
    """one copy's facts for the report: its state, its time table, its tokens, its final"""
    from studio import timetable as TT
    pd = os.path.join(PROJ, s)
    j = _read(os.path.join(pd, "job.json"), {})
    j = j if isinstance(j, dict) else {}
    try:
        tab = TT.build(s, pd)
    except Exception:                                                   # noqa: BLE001
        tab = None
    v = j.get("video")
    final = os.path.join(PROJ, *str(v).split("/")) if v else os.path.join(pd, "out", f"{s}.mp4")
    there = os.path.isfile(final)
    pj = _read(os.path.join(pd, "progress.json"), {})
    qc = (((pj.get("steps") or {}).get("qc") or {}).get("detail")) if isinstance(pj, dict) else None
    try:
        from studio import effort as EF
        tok = int((EF.totals(s, pd) or {}).get("tokens") or 0)
    except Exception:                                                   # noqa: BLE001
        tok = 0
    rows = [{"key": r["key"], "label": r["label"], "words": TT._row_words(r)} for r in (tab or {}).get("steps") or []]
    try:
        with open(os.path.join(pd, "assembly", "times.log"), encoding="utf-8", errors="replace") as fh:
            tl = fh.read()
    except OSError:
        tl = ""
    return {"slug": s, "status": j.get("status"), "error": j.get("error"), "line": j.get("line"), "wall_s": (tab or {}).get("wall_s"),
            "busy_s": (tab or {}).get("busy_s"), "rows": rows, "table": TT.lines(tab) if tab else [], "tokens": tok,
            "render_min": render_min(j, tl),
            "final": {"path": final if there else None, "duration_s": _probe(final) if there else None,
                      "mb": round(os.path.getsize(final) / 2 ** 20, 1) if there else None, "parts": j.get("parts"), "qc": qc}}


def verdict(today, line):
    """-> (valid, why not): the assembly line arm made its video by the line, today's arm made its own"""
    rec = line.get("line") if isinstance(line.get("line"), dict) else {}
    if line.get("status") != "done" or rec.get("state") != "done":
        why = (rec.get("why") or line.get("error")
               or (f"its video ended {line.get('status') or 'without a state'}" if line.get("status") != "done" else
                   f"the assembly line did not make it ({rec.get('state') or 'no record'})"))
        return False, str(why)
    if today.get("status") != "done":
        return False, "today's flow did not finish" + (f" ({today.get('error')})" if today.get("error") else "")
    return True, ""


def _cell(s):
    return str(s).replace("|", "\\|")


def _mins(m):
    return f"{m} min" if _num(m) else "not known"


def _final(f):
    x = f["final"]
    if not x.get("path"):
        return "no final video"
    return (f"{x['duration_s'] if x['duration_s'] is not None else '?'} s, {x['mb']} MB, {x['parts'] or '?'} parts, final QC: "
            f"{x['qc'] or 'none recorded'}")


def markdown(d):
    from studio import timetable as TT
    t, ln = d["today"], d["line"]
    out = [f"# A/B of {d['slug']}: today's flow, then the assembly line ({time.strftime('%Y-%m-%d %H:%M', time.localtime(d['made']))})",
           "", ("VALID - the two runs compare" if d["valid"] else f"NOT VALID - the A/B is not valid: {d['why']}"), "",
           "| step | today's flow | the assembly line |", "|---|---|---|"]
    rt, rl = {r["key"]: r for r in t["rows"]}, {r["key"]: r for r in ln["rows"]}
    for k, lab in TT.STEPS:
        if k in rt or k in rl:
            out.append(f"| {lab} | {_cell((rt.get(k) or {}).get('words', '-'))} | {_cell((rl.get(k) or {}).get('words', '-'))} |")
    w = lambda s: TT.dur(s) if _num(s) else "-"                                     # noqa: E731
    out.append(f"| WALL TIME | {w(t['wall_s'])} | {w(ln['wall_s'])} |")
    diff = d.get("difference_s")
    pct = f" ({round(100 * abs(diff) / t['wall_s'])} % of today's)" if _num(diff) and _num(t["wall_s"]) and t["wall_s"] > 0 else ""
    out += ["", "- Difference: " + (f"the assembly line took {TT.dur(abs(diff))} {'less' if diff >= 0 else 'more'}{pct}" if _num(diff)
                                    else "not known (a wall time is missing)"),
            f"- Overlap: the line's parts rendered {d['overlap_min']} min while its footage was still being found",
            f"- Render quality: today {QUALITY['today']}; the line {QUALITY['line']}",
            f"- Part renders alone: today {_mins(t.get('render_min'))}; the line {_mins(ln.get('render_min'))} (its parts added up). The "
            "render qualities differ: the difference in wall time holds the overlap AND the render's own speed - these two numbers tell "
            "them apart",
            f"- Tokens of the studio's own Claude runs: today {t['tokens']}, the line {ln['tokens']}",
            f"- Finals: today {_final(t)}; the line {_final(ln)}", "",
            "## Today's flow - its time table", "```", *t["table"], "```", "",
            "## The assembly line - its time table", "```", *ln["table"], "```"]
    return "\n".join(out) + "\n"


def report(slug):
    """projects/zz-ab-<slug>.ab.md + .ab.json from the two copies as they are -> the report's data"""
    t, ln = arm_facts(arm_slug(slug, "today")), arm_facts(arm_slug(slug, "line"))
    ok, why = verdict(t, ln)
    try:
        with open(os.path.join(PROJ, arm_slug(slug, "line"), "assembly", "times.log"), encoding="utf-8", errors="replace") as fh:
            tl = fh.read()
    except OSError:
        tl = ""
    diff = (t["wall_s"] - ln["wall_s"]) if _num(t["wall_s"]) and _num(ln["wall_s"]) else None
    d = {"slug": slug, "made": round(time.time(), 1), "valid": ok, "why": why, "today": t, "line": ln, "difference_s": diff,
         "overlap_min": overlap_min(tl), "quality": QUALITY, "render_min": {"today": t["render_min"], "line": ln["render_min"]}}
    pm, pj = report_paths(slug)
    with open(pm, "w", encoding="utf-8") as fh:
        fh.write(markdown(d))
    with open(pj, "w", encoding="utf-8") as fh:
        json.dump(d, fh, indent=1)
    return d


def summary(d):
    pm, _ = report_paths(d["slug"])
    if not d["valid"]:
        return [f"[lineab] the A/B is not valid: {d['why']}", f"  the report: {pm}"]
    from studio import timetable as TT
    diff = d["difference_s"]
    rm = d.get("render_min") or {}
    return [f"[lineab] A/B done - today {TT.dur(d['today']['wall_s'])}, the assembly line {TT.dur(d['line']['wall_s'])}"
            + (f" ({TT.dur(abs(diff))} {'less' if diff >= 0 else 'more'})" if _num(diff) else "")
            + f"; its parts rendered {d['overlap_min']} min beside the footage search",
            f"  part renders alone: today {_mins(rm.get('today'))} (-q draft), the line {_mins(rm.get('line'))} (-q standard) - the "
            "qualities differ", f"  the report: {pm}"]


# ------------------------------------------------------------------ the command
def plan_lines(slug):
    return [f"[lineab] {slug}: the A/B makes this video twice on this PC, one after the other (nothing is made without --yes):",
            f"  1. today's flow: projects/{arm_slug(slug, 'today')}",
            f"  2. the assembly line: projects/{arm_slug(slug, 'line')}",
            "  each a copy of its voice-over, words.json, plan.json and options (its footage auto approved; RONA_NO_SMARTLIB=1: the "
            "member's Smart finder never gets the test videos' shots)",
            f"  then the report: projects/zz-ab-{slug}.ab.md + .ab.json (nothing is ever deleted)",
            f"  make it: python -m studio.lineab {slug} --yes --detach"]


def main(a):
    a = list(a)
    if not a or a[0].startswith("-"):
        print(USAGE)
        return 2
    slug = a[0]
    if "--arm" in a:
        i = a.index("--arm")
        arm = a[i + 1] if i + 1 < len(a) else ""
        if arm not in ARMS:
            print(USAGE)
            return 2
        return run_arm(slug, arm)
    if "--report" in a:
        d = report(slug)
        for ln in summary(d):
            print(ln)
        return 0 if d["valid"] else 1
    why = refusal(slug)
    if why:
        print(f"[lineab] REFUSED: {why}")
        return 1
    if "--yes" not in a:
        for ln in plan_lines(slug):
            print(ln)
        return 0
    if "--detach" in a:
        from studio import detach
        log = os.path.join(PROJ, f"zz-ab-{slug}.ab.log")
        p = detach.spawn([sys.executable, "-u", "-m", "studio.lineab", slug, "--yes"], log, cwd=ROOT,
                         env=dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8"))
        print(f"[lineab] the A/B runs on its own now (pid {p.pid}) - its output: {log}")
        return 0
    j, _ = source_problem(slug)
    make_both(slug, j)
    d = report(slug)
    for ln in summary(d):
        print(ln)
    return 0 if d["valid"] else 1


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    sys.exit(main(sys.argv[1:]))
