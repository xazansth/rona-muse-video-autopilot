# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Where are we? One progress file per video, updated by every pipeline step by itself.

  python -m studio.progress <slug>                         the table: every step with its %, overall %, time left
  python -m studio.progress set <slug> <step> <pct> [detail] for the steps Claude does by hand (plan, line check)

Steps (weights = share of a typical 20-min video's total time):
  1 transcribe 5 | 2 plan 10 | 3 footage 35 | 4 linecheck 15 | 5 build 5 | 6 render 25 | 7 qc 5
Saved in projects/<slug>/progress.json; when the video came from the catalog page (job.json) the page's bar moves too - never from a
process started with RONA_PROGRESS_NO_JOB=1 (NO_JOB: the page's assembly line, studio/linejob.py - the studio that watches it writes
its cards; its writes put "running" back over a studio restart's "interrupted").
Every update prints ONE line, e.g.
  [progress] step 3/7 Footage 45% (14/31 shots) | overall 38% | ~1h20 left
Claude copies that line to the member after every step, so they always know where the video stands.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_LOCK = threading.Lock()     # one update at a time in this process: parallel download lanes call set() at once
STEPS = [("transcribe", "Transcribe", 5), ("plan", "Plan", 10), ("footage", "Footage", 35), ("linecheck", "Line check", 15),
         ("build", "Build", 5), ("render", "Render", 25), ("qc", "Final QC", 5)]
KEYS = [k for k, _, _ in STEPS]
PAGE = {"transcribe": "transcribe", "plan": "plan", "footage": "fetch", "linecheck": "review", "build": "build",
        "render": "render", "qc": "join"}                     # app/status.py stage names
NO_JOB = "RONA_PROGRESS_NO_JOB"   # "1" in this process's environment: progress.json only, never the page's job.json (see above)


def _page_ok():
    return os.environ.get(NO_JOB) != "1"


def _path(slug):
    return os.path.join(ROOT, "projects", slug, "progress.json")


def load(slug):
    try:
        return json.load(open(_path(slug), encoding="utf-8"))
    except Exception:
        return {"steps": {}}


def overall(d):
    tot = sum(w for _, _, w in STEPS)
    return round(sum(w * d["steps"].get(k, {}).get("pct", 0) for k, _, w in STEPS) / tot)


def _eta(d):
    """Time left from the real speed so far (seconds per overall % since tracking began), once there is enough to measure:
    steps that were already done (or skipped) when tracking started do not count as fast work."""
    t0, ov, base = d.get("started"), overall(d), d.get("base", 0)
    if not t0 or ov >= 100 or ov - base < 5 or time.time() - t0 < 120:
        return ""
    left = (time.time() - t0) / (ov - base) * (100 - ov)
    h, m = divmod(int(left // 60), 60)
    return f" | ~{h}h{m:02d} left" if h else f" | ~{max(m, 1)} min left"


def line(slug, d=None):
    d = d or load(slug)
    cur = d.get("current") or "transcribe"
    i = KEYS.index(cur); s = d["steps"].get(cur, {})
    det = f" ({s['detail']})" if s.get("detail") else ""
    return f"[progress] step {i + 1}/{len(STEPS)} {STEPS[i][1]} {s.get('pct', 0)}%{det} | overall {overall(d)}%{_eta(d)}"


def _keylog(start=False):
    """(bug mxcc6o42) an antivirus's TLS key-log path that this process can no longer open is set aside at its next look (every 15 s
    once a run started with live_output(), else at the next progress update) - a request in the seconds before can still fail
    once. start: the first line of a run (live_output) - a look now, and when a path is still there a look every 15 s for as
    long as the run goes on (the path can stop working in the middle of a long run). Else a progress update of a long step: a
    look at most once every 15 s, one clock read otherwise (for the runs that do not start with live_output). studio.tlsenv has
    the rule. Never raises"""
    try:
        from studio import tlsenv
        tlsenv.guard() if start else tlsenv.ensure()
    except Exception:                                    # noqa: BLE001
        pass


def set(slug, step, pct, detail="", quiet=False):
    """Never raises: progress must not break the pipeline. Thread-safe (rushes' download lanes call it from several threads):
    one update at a time, each file written through a tmp name of its own, and the page's job.json is updated without
    swapping sys.stdout (contextlib.redirect_stdout is process-wide - two lanes at once left a run's console on a StringIO)."""
    _keylog()
    try:
        if not os.path.isdir(os.path.join(ROOT, "projects", slug)):
            return
        with _LOCK:
            d = _set(slug, step, pct, detail)
        if not quiet:
            print(line(slug, d), flush=True)
    except Exception:
        pass


def note(slug, step, detail):
    """a step's detail only - its % and the video's current step stay (the graphics pass adds its count to the plan's line while
    the footage downloads: set() would move the bar and the page's request back to Plan). Never raises, prints nothing."""
    try:
        if not os.path.isdir(os.path.join(ROOT, "projects", slug)):
            return
        step = {"fetch": "footage", "review": "linecheck", "join": "qc", "rushes": "footage"}.get(step, step)

        def prog(d):
            d.setdefault("steps", {}).setdefault(step, {"pct": 0})["detail"] = detail
            return True

        def page(j):                                     # the page: that stage's detail, never its stage / status / %
            if PAGE[step] not in (j.get("stages") or {}):
                return False
            j["stages"][PAGE[step]]["detail"] = detail
            return True
        with _LOCK:
            _swap(_path(slug), prog, {"steps": {}})
        jp = os.path.join(ROOT, "projects", slug, "job.json")
        if _page_ok() and os.path.exists(jp):
            _swap(jp, page, None)
    except (Exception, SystemExit):
        pass


def _swap(path, edit, empty):
    """note()'s one edit of a file another PROCESS writes too (the fetch's footage bar, every few seconds): read its bytes, edit,
    write a tmp file and put it in place only while the file still holds the bytes read - compared again right before EVERY
    rename (Windows: a reader holding the file open blocks the rename, and the fetch's _set is often that reader - its newer
    state, written while this one waited, was put back by the retry) - else read again (3 tries). Only a write that lands
    between that last compare and the rename can still be put back (rarely: no lock is shared with the other process); a note
    that cannot get in is dropped - harmless, the next step's set() writes its own line"""
    for _ in range(3):
        try:
            raw = open(path, "rb").read()
        except OSError:
            raw = b""
        try:
            d = json.loads(raw.decode("utf-8")) if raw else None
        except (ValueError, UnicodeDecodeError):
            d = None
        if d is None:
            if empty is None or raw:                     # (a file caught mid-write: read again)
                continue
            d = json.loads(json.dumps(empty))
        if not edit(d):
            return
        tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.note.tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(d, fh, indent=1)
            for i in range(5):                           # Windows: a reader holding the file open blocks the rename briefly
                try:
                    now = open(path, "rb").read()
                except OSError:
                    now = b""
                if now != raw:
                    break                                # another writer came in between: its version, then this edit again
                try:
                    os.replace(tmp, path)
                    return
                except PermissionError:
                    time.sleep(0.05 * (i + 1))
            else:
                return                                   # still blocked: this note is dropped - never an older copy put back
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)


def _write(path, d):
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"     # never one shared tmp name (another process may write too)
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1)
        for i in range(5):                               # Windows: a reader holding the file open blocks the rename briefly
            try:
                os.replace(tmp, path)
                break
            except PermissionError:
                if i == 4:
                    raise
                time.sleep(0.05 * (i + 1))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _set(slug, step, pct, detail):
    """one update (the caller holds _LOCK) -> the new progress dict"""
    step = {"fetch": "footage", "review": "linecheck", "join": "qc", "rushes": "footage"}.get(step, step)
    d = load(slug); d.setdefault("started", time.time())
    pct = max(0, min(100, int(round(pct))))
    tot = sum(w for _, _, w in STEPS)
    for k, _, w in STEPS[:KEYS.index(step)]:              # an earlier step that was skipped / done by hand counts as done
        p0 = d["steps"].get(k, {}).get("pct", 0)
        if p0 < 100:
            d["steps"][k] = {"pct": 100, "detail": d["steps"].get(k, {}).get("detail", "")}
            if "base" in d:                                # ...but not as measured speed for the time-left estimate
                d["base"] += w * (100 - p0) / tot
    old = d["steps"].get(step, {})
    d["steps"][step] = {"pct": pct, "detail": detail or old.get("detail", ""), "at": time.strftime("%H:%M")}
    if d.get("current") != step:                           # (studio/effort.py: the chat's own count, step by step - when each began)
        d["trail"] = (d.get("trail") if isinstance(d.get("trail"), list) else [])[-199:] + [[round(time.time(), 1), step]]
    d["current"] = step
    if "base" not in d:                                    # what was already done when tracking began
        d["base"] = overall({"steps": {k: v for k, v in d["steps"].items() if k != step}})
    _write(_path(slug), d)
    if _page_ok() and os.path.exists(os.path.join(ROOT, "projects", slug, "job.json")):   # the catalog page's progress bar
        try:
            from app import status
            status.quiet_set(slug, PAGE[step], pct, detail)   # prints nothing: no sys.stdout swap
        except (Exception, SystemExit):
            pass
    return d


def live_output():
    """console runs (Claude runs the pipeline in the background / into a log): every line shows at once - a piped stdout is
    block-buffered, so a fetch looked silent for 10+ minutes - and a title with an emoji never crashes a cp1252 console. Call it
    first thing in a module's __main__ (the page's own jobs already run python -u). As most console runs and the page server
    start here, the antivirus's key-log path is looked at here too (_keylog)."""
    for st in (sys.stdout, sys.stderr):
        try:
            # 2026-11-16 (bug mwjt1kab review): stderr keeps Python's own "backslashreplace" - it never crashed, and "?" there only
            # hid an error's text (a title, a folder) that its \u escapes keep readable
            st.reconfigure(line_buffering=True, errors="replace" if st is sys.stdout else "backslashreplace")
        except Exception:
            pass
    _keylog(start=True)


class Counter:
    """for i, x in enumerate(items): ...; c.tick()  -> prints at most every `every` % so logs stay short."""

    def __init__(self, slug, step, total, unit="", lo=0, hi=100, every=10):
        self.slug, self.step, self.total, self.unit, self.lo, self.hi, self.every = slug, step, max(total, 1), unit, lo, hi, every
        self.n, self.last = 0, -999

    def tick(self, k=1, detail=None):
        self.n += k
        pct = self.lo + (self.hi - self.lo) * self.n / self.total
        if pct - self.last >= self.every or self.n >= self.total:
            self.last = pct
            set(self.slug, self.step, pct, detail or f"{self.n}/{self.total} {self.unit}".strip())


def table(slug):
    d = load(slug)
    for i, (k, name, w) in enumerate(STEPS, 1):
        s = d["steps"].get(k, {}); p = s.get("pct", 0)
        bar = "#" * (p // 5) + "." * (20 - p // 5)
        mark = "done" if p >= 100 else ("now " if d.get("current") == k else "    ")
        print(f" {i}. {name:11s} [{bar}] {p:3d}%  {mark} {s.get('detail', '')}")
    print(line(slug, d))


if __name__ == "__main__":
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "set":
        set(a[1], a[2], float(a[3]), " ".join(a[4:]))
    else:
        table(a[0])
