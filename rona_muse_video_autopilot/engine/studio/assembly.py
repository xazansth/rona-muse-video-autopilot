# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The assembly line: footage, review, redo, cards and render of ONE video at the same time, part by part (2026-11-02).

Before, every step waited for the step before to finish the WHOLE video: fetch all -> review all -> redo all -> cards -> render all.
On a 20-min video that is four long waits one after another (test 4, 2.5 min: fetch 7, review 2, redo 9, render 6.4 min). Now the
video is cut into its render parts (about a minute each, studio.slice) and each part moves on as soon as it is ready:

  fetch (every lane, plan order: the first parts finish first)
    -> a part whose shots are all fetched: its review batches (review/p<K>/), the agents look while the lanes fetch the next parts
    -> a reviewed part's misses go into the RUNNING fetch at once (assembly/inbox.json, studio.fetch's _Inbox, 2026-11-03: test 10's
       part 1 was reviewed at +9 min and waited 80 for the fetch of every part to end): plan order, so its redo shots go before the
       next parts' first pass; a part whose redo shots are done moves on while the lanes still work on later parts: its 2nd look
       -> hard misses (fill + a card agent) -> FINAL. The fetch waits for more while parts are still to be reviewed (inbox open),
       the line closes the inbox when none is left. A part reviewed while no fetch runs: ONE redo fetch as before (it takes the
       next parts' misses through the inbox too). RONA_ASSEMBLY_INJECT=0: as before (the redo waits for the whole fetch)
    -> a final part renders at once (render_parts' own part render, `auto_jobs` at a time) while the other parts are still redone:
       beside a running fetch at low CPU priority (2026-11-04: the fetch keeps its speed - test 11's fell from 1.78 to 1.10 shots
       a minute beside a render, test 12's held 1.54; back to normal when the fetch ends; RONA_ASSEMBLY_LOW_RENDER=0 = normal
       priority), ONE at a time (one render already uses the whole CPU of a 12-thread PC: 2 at once = 1.05x);
       RONA_ASSEMBLY_RENDERS_BESIDE=2 lets a 2nd start beside it with RENDER_FREE_GB of disk, RENDER_RAM_GB of free memory
       (+ room before Windows grows its page file) once the other render's memory has settled. Each render's temp files go when it
       ends. A failed render is tried again once when its turn comes, and once more at the end
    -> the last part rendered: join + the final QC (render_parts.join_and_qc); the sound pass can start once every part is final
       (a failed render does not hold it back: the plan of that part is final all the same).

Writers never collide: one fetch at a time (the project lock), sources.json merged under a lock (studio.srcjson), plan.json written by
review steps only (a fetch never writes it - but for a GTA 6 video's gap tier, studio.gta6 place: the kind of the shots it fills, put
on the LATEST plan.json right before its write, 2026-11-15). The stop rule is kept: one review round + a 2nd look at the changed shots
per part.
Effort (studio/effort.py, the request's options.effort): Faster = the same line with its review's "near" soft misses kept (studio.review
redo) and each part's 2nd look as ONE batch, one agent (Full the same since 2026-11-28: one reviewer per 40 shots); Full = today's.
The line's span goes into projects/<slug>/effort.json.

  python -m studio.assembly <slug> [--parts N] [--force]    run it (after the plan; words.json + plan.json ready) - prints AGENTS
                                                  lines; a plan the planner marked WEAK (plan.json "quality": generic searches /
                                                  a small model's parts) is refused at the start unless --force
  python -m studio.assembly status <slug>         where each part is + the time log

  python -m studio.assembly agents <slug>         every agent request nobody has answered yet (the AGENTS lines again)

AGENTS lines (console): "[assembly] AGENTS review p3: <prompt files>" / "AGENTS look2 p3: ..." / "AGENTS cards p3: <file>" = launch
one Agent call per prompt file (model sonnet), "read <file> and follow it"; the line goes on by itself when their result files appear.
Since 2026-11-15 a review / look2 line names subagent_type review-batch (.claude/agents/review-batch.md: Sonnet without CLAUDE.md),
since 2026-11-28 a cards line card-picker and a sound line sound-designer (the same, .claude/agents/<name>.md).
"AGENTS sound (subagent_type sound-designer): <brief files>" = the sound designers (background Agent calls, "read <file> and follow
it"): `brief` runs
by itself the moment every part is FINAL, so they work while the parts render (test 9 started them after the join); a video over 6 min
has 3 range designers, merged here when all three have written. An answered request is never printed again; an UNANSWERED one is
printed again every REASK_S with "STILL WAITING" (test 9: part 13's line was missed and the part sat 75 min) - and assembly/
agents_open.json always lists the open ones. With this PC's claude logged in (studio.headless) it runs the review / look2 agents
itself (once more when one wrote nothing). Every step's time: projects/<slug>/assembly/times.log.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, glob, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

POLL = 4.0                    # s between looks at the files
RENDER_FREE_GB = 9            # free disk a part render needs (its temp frames); fewer = it waits for another render
MAX_ERRORS = 5                # a part step that crashes this many times in a row: the part is "stuck", the line goes on
REASK_S = 300                 # an agent request nobody answered: printed again this often (the console can miss one line)
# 2026-11-15: a footage-review request (a part's review or 2nd look) names the project's review agent on its AGENTS line - Sonnet
# without CLAUDE.md, its prompt file holds every rule (studio.review REVIEW_AGENT); since 2026-11-28 (the token audit's S11) cards and
# sound name theirs too (studio.review CARD_AGENT, studio.sounddesign SOUND_AGENT)
_AGENT_HOW = {"review": " (subagent_type review-batch)", "look2": " (subagent_type review-batch)",
              "cards": " (subagent_type card-picker)", "sound": " (subagent_type sound-designer)"}
JOIN_MIN = 6                  # shots still to do in a running redo fetch for a late part to join it (a restart costs ~1 min)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ENV = dict(os.environ, RONA_FETCH_NO_SHEETS="1",     # the fetches here: no end-of-run contact sheets (4 min on test 5) and
            RONA_NO_TWO_TAKE="1",                     # no two-take (2026-12-01): a part renders while the fetch still runs, and a
            #                                          two-take shot becomes two plan shots only at that fetch's end (studio/twotake.py)
            RONA_FETCH_ASSEMBLY="1")                  # nor THE BALANCE's clip top-up (2026-12-02 review: studio.fetch ASSEMBLY_ENV - it
#                                                      would swap a photo for a clip in a part reviewed / rendered already; INJECT off too)
INJECT = os.environ.get("RONA_ASSEMBLY_INJECT", "1") != "0"   # a reviewed part's redo goes into the RUNNING fetch (its inbox)
LOW_RENDER = os.environ.get("RONA_ASSEMBLY_LOW_RENDER", "1") != "0"   # a part renders at low CPU priority while a fetch runs
# renders at once beside a running fetch. Test 12 (2026-11-04) left 4 parts to render after the fetch (a 30-min tail), but on its
# 12-thread PC one render already uses the whole CPU: 2 at once = 1.05x the parts a minute of one (10.1 min for 2 vs 5.3 for 1),
# so the default stays ONE. RONA_ASSEMBLY_RENDERS_BESIDE=2 for a PC with more cores than one render can use - a 2nd one starts
# only at low priority and with the memory + disk for it (Line._wait_why)
BESIDE = max(1, int(os.environ.get("RONA_ASSEMBLY_RENDERS_BESIDE", "1") or 1)) if LOW_RENDER else 1
RENDER_RAM_GB = 4.5           # free memory another render needs (test 12: one render's Chrome workers took 3.5-3.9 GB)
RENDER_COMMIT_GB = 6          # Windows: memory left before the page file grows (test 12's first try: it grew 19 GB on C:)
RAMP_S = 120                  # a render's memory grows for its first ~2 min: the next one waits until it has settled
# every part's PLAN is final in these states - a failed render does not change it (test 11: part 5's render failed at +82 min,
# so the sound designers never started by themselves: they were started by hand during the join)
PLAN_FINAL = ("final", "rendering", "rendered", "render_failed")


def _kill(p):
    """stop a fetch and everything it started (the venv launcher + its python, ffmpeg); its redo shots get their old clip back at
    the next fetch's start (fetch._prev_back), its lanes / project lock are stale once it is gone"""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
    else:
        p.kill()
    with contextlib.suppress(Exception):
        p.wait(timeout=30)


def _p(slug, *a):
    return os.path.join("projects", slug, *a)


def _j(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


class Line:
    def __init__(self, slug, parts=None):
        from studio import render_parts as RP
        self.slug, self.RP = slug, RP
        self.plan = _j(_p(slug, "plan.json"))
        if not self.plan:
            sys.exit(f"[assembly] no projects/{slug}/plan.json - plan first")
        self.words = _j(_p(slug, "words.json"))
        self.parts = parts or RP.default_parts(self.plan)
        shots, total = self.plan["shots"], self.words["duration"] + 0.4
        per = len(shots) / self.parts                         # the same cuts as studio.slice: part K = [cuts[K-1], cuts[K])
        self.cuts = [0.0] + [shots[int(round(i * per))]["start"] for i in range(1, self.parts)] + [total]
        self.dir = _p(slug, "assembly"); os.makedirs(self.dir, exist_ok=True)
        self.t0 = time.time()
        self.st = {k: {"state": "fetching"} for k in range(1, self.parts + 1)}
        self.fetch = None                                     # (Popen, kind "main" | "redo", {part: (targets, before)})
        self.fwatch = None                                    # its watch (_popen_fetch: review.FetchWatch, 2026-11-15)
        self.render_q, self.render_lock = [], threading.Lock()   # parts waiting for a render slot, first FINAL first
        self.main_done = False
        self.asked = {}                                       # (part, kind) -> [first asked, last printed, headless thread]
        self.open = {}                                        # (part, kind) -> the prompt files still without a result
        self.sound = None                                     # the sound designers: {"files", "results", "ranges"} once briefed
        self.renders, self.pool = {}, None
        self.retried = set()                                  # parts whose failed render was queued again once during the run
        self.render_t0 = {}                                   # part -> when its render started (the next one waits RAMP_S)
        self.sound_said = False
        self.headless = False
        with contextlib.suppress(Exception):
            from studio import headless as H
            self.headless = H.available(ask=False)
        self.resumed = self._resume()
        self.errors = {}                                      # part -> errors in a row (a step that crashed: tried again)
        self.inbox = os.path.abspath(os.path.join(self.dir, "inbox.json"))   # a reviewed part's redo -> the running fetch
        self.inbox_open = False

    # A RESTART goes on where the line stopped (test 7, 2026-11-02: a full disk crashed it at part 7's 2nd look - parts 1-4
    # rendered, 5-6 failed renders, 8-10 mid-redo; a fresh start would have reviewed all 10 parts again)
    _KEEP = ("review", "reviewed", "redone", "look2", "looked", "cards", "rendered")

    def _resume(self):
        old = _j(os.path.join(self.dir, "state.json"))
        if not old or not old.get("cuts") or not (old.get("state") or {}):
            return False
        if os.environ.get("RONA_ASSEMBLY_FRESH") == "1":       # (a deliberate fresh start)
            return False
        # its OWN cuts: fill splits long shots, so cuts recomputed from today's plan move (the parts were made with these)
        self.parts, self.cuts = int(old.get("parts") or self.parts), [float(c) for c in old["cuts"]]
        self.st = {k: {"state": "fetching"} for k in range(1, self.parts + 1)}
        for k, v in (old.get("state") or {}).items():
            k, s = int(k), v.get("state")
            if k not in self.st:
                continue
            if s in self._KEEP:
                self.st[k] = v
            elif s == "redoing":                              # its redo fetch died with the line: it joins the next one (its
                self.st[k] = dict(v, state="reviewed", req=None, planned=bool(v.get("targets")))   # searches not rephrased twice)
            elif s in ("final", "rendering", "render_failed"):
                self.st[k] = dict(v, state="final")           # rendered (again) as soon as the loop starts
        self.t0 = old.get("started") or self.t0
        return True

    # ------------------------------------------------------------------ bookkeeping
    def log(self, msg):
        el = time.time() - self.t0
        line = f"{time.strftime('%H:%M:%S')} +{int(el // 60):02d}:{int(el % 60):02d}  {msg}"
        print(f"[assembly] {line}", flush=True)
        with open(os.path.join(self.dir, "times.log"), "a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    def save(self):
        json.dump({"parts": self.parts, "cuts": self.cuts, "state": self.st, "started": self.t0},
                  open(os.path.join(self.dir, "state.json"), "w", encoding="utf-8"), indent=1)

    def _ledger(self, do, **kw):
        """the whole line's span in projects/<slug>/effort.json (studio/effort.py: what each effort costs - the review / redo / 2nd
        look / cards / sound steps write their own events, per part) - never stops the line"""
        with contextlib.suppress(Exception):
            from studio import effort as EF
            EF.ledger(self.slug, "assembly", _p(self.slug), do=do, **kw)

    def effort_note(self):
        """the start line a Faster request adds to the log (studio/effort.py) - None on Full, whose lines stay today's"""
        with contextlib.suppress(Exception):
            from studio import review as RV
            if RV._fast(self.slug):
                from studio import effort as EF                  # (2026-12-01: the member's choice, or the brain's when they never chose)
                d_ = EF.decision(self.slug, _p(self.slug))
                who = "the member's choice" if d_.get("by") == "member" else f"by itself - {d_.get('why')}"
                return (f"effort FASTER ({who} - studio/effort.py): each part's near soft misses keep their clip "
                        "(review/p<K>/near.json), its 2nd look is ONE batch (as on Full since 2026-11-28); everything else as on Full")
        return None

    def set(self, k, state, **kw):
        self.st[k].update(state=state, **kw)
        self.save()

    def ids(self, k):
        """part K's shots NOW (by time: a fill that cut a long shot in two added an id inside its part)"""
        plan = _j(_p(self.slug, "plan.json")) or self.plan
        a, b = self.cuts[k - 1], self.cuts[k]
        return [s["id"] for s in plan["shots"] if a - 1e-6 <= s["start"] < b - 1e-6]

    def sub(self, k):
        from studio import review as RV
        RV.SUB = f"p{k}"
        return RV

    # ------------------------------------------------------------------ agents (console: AGENTS lines; headless: run here)
    def agents_done(self, k, kind, files, results=None, headless=True):
        """True when every prompt file of this request has its result file (written by the console's agents, or run here).
        Not yet: asked once; an unanswered request is printed AGAIN every REASK_S (only its missing files), and a headless run
        that ended without writing them runs those once more. k = 0: a request of the whole video (the sound designers)."""
        res = results or [f[:-len(".prompt.md")] + ".result.json" for f in files]
        key = (k, kind)
        miss = [f for f, r in zip(files, res) if not os.path.exists(r)]
        if not miss:
            if self.open.pop(key, None) is not None:
                self._save_open()
            return True
        now, tag, who = time.time(), (f" p{k}" if k else ""), (f"part {k}" if k else "video")
        a = self.asked.get(key)
        if self.open.get(key) != miss:
            self.open[key] = miss
            self._save_open()
        if a is None:
            self.asked[key] = a = [now, now, None]
            if self.headless and headless:
                a[2] = threading.Thread(target=self._run_headless, args=(miss, kind, k), daemon=True)
                a[2].start()
                self.log(f"{who}: {kind} - {len(miss)} headless agent(s) started")
            else:
                print(f"[assembly] AGENTS {kind}{tag}{_AGENT_HOW.get(kind, '')}: " + " | ".join(os.path.abspath(f) for f in miss),
                      flush=True)
                self.log(f"{who}: {kind} - waiting for {len(miss)} agent(s)")
        elif now - a[1] >= REASK_S:
            a[1] = now
            if a[2] is not None:                              # headless: one more run of what wrote nothing
                if not a[2].is_alive() and len(a) < 4:
                    a.append("again")
                    a[2] = threading.Thread(target=self._run_headless, args=(miss, kind, k), daemon=True)
                    a[2].start()
                    self.log(f"{who}: {kind} - {len(miss)} headless agent(s) wrote nothing - run once more")
            else:
                mins = int((now - a[0]) // 60)
                print(f"[assembly] AGENTS {kind}{tag}{_AGENT_HOW.get(kind, '')} (STILL WAITING {mins} min - nobody answered): "
                      + " | ".join(os.path.abspath(f) for f in miss), flush=True)
                self.log(f"{who}: {kind} - still waiting for {len(miss)} agent(s) after {mins} min - AGENTS line printed again")
        return False

    def _save_open(self):
        rows = [{"part": k, "kind": kind, "files": [os.path.abspath(f) for f in fs],
                 "asked": time.strftime("%H:%M:%S", time.localtime((self.asked.get((k, kind)) or [time.time()])[0]))}
                for (k, kind), fs in sorted(self.open.items())]
        with contextlib.suppress(OSError):
            with open(os.path.join(self.dir, "agents_open.json"), "w", encoding="utf-8") as fh:
                json.dump(rows, fh, indent=1)

    def _run_headless(self, files, kind=None, k=None):
        from studio import headless as H, review as RV
        jobs, tmps = [], []
        to = {"slug": self.slug, "step": kind, "root": _p(self.slug), "part": f"p{k}" if k else None} if kind else None
        try:
            for f in files:
                tmp = tempfile.mkdtemp(prefix="rona_asm_"); tmps.append(tmp)
                txt = open(f, encoding="utf-8").read()
                for img in re.findall(r"^(.+\.jpg)$", txt, re.M):     # its sheets copied next to it (claude -p reads only there)
                    if os.path.exists(img.strip()):
                        shutil.copy(img.strip(), tmp)
                        txt = txt.replace(img, os.path.basename(img.strip()))
                txt = re.sub(r"Write ONLY this file.*", RV.headless_out(txt), txt, flags=re.S) if "result.json" in txt else txt
                jobs.append({"name": f, "prompt": txt, "cwd": tmp, "tools": "Read", **({"count": to} if to else {})})   # (its tokens:
                #                                                                       that step of effort.json - the audit's S15)
            ans = H.run_many(jobs, parallel=H.PARALLEL, log=lambda m: print(m, flush=True))
            for f, a in ans.items():
                rows = None if isinstance(a, Exception) else RV._parse_rows(a)
                if rows is not None:
                    RV._write_json(f[:-len(".prompt.md")] + ".result.json", rows)
        finally:
            for t in tmps:
                shutil.rmtree(t, ignore_errors=True)

    # ------------------------------------------------------------------ the steps
    def fetched(self, k):
        reg = _j(_p(self.slug, "sources.json"), {}) or {}
        plan = _j(_p(self.slug, "plan.json")) or self.plan
        by = {s["id"]: s for s in plan["shots"]}
        return all(by[i].get("kind") == "card" or str(i) in reg for i in self.ids(k))

    def review(self, k):
        """part K's first look: its batches (review/pK/), the agents, merge -> misses"""
        RV = self.sub(k)
        st = self.st[k]
        if st["state"] == "fetching":
            made = RV.split(self.slug, self.ids(k), quiet=True)
            self.set(k, "review", files=[os.path.join(RV._rv(_p(self.slug)), f"{n}.prompt.md") for n, _ in made])
            self.log(f"part {k}: fetched - review of {sum(n for _, n in made)} shots in {len(made)} batch(es)")
        if st["files"] and not self.agents_done(k, "review", st["files"]):
            return
        bad = RV.merge(self.slug, quiet=True)
        # (footage round 3, gap 32 / critic C2-32(ii): a "hardmiss" row - a hard miss on an extinct animal's line - is left out ON
        # PURPOSE: no redo searches the same YouTube again; this part's hard step takes it - RV.hardmiss -> hard_misses reads every
        # hard row of misses.json, routes aside)
        redo_ = [r["id"] for r in bad if r["route"] == "redo"]
        # nothing to redo: on to its hard misses / cards and its render at once - even while the fetch still runs
        self.set(k, "reviewed" if redo_ else "redone", misses=redo_, new=[])
        self.log(f"part {k}: reviewed - {len(bad)} miss(es), {len(redo_)} to redo")

    # ------------------------------------------------------------------ a reviewed part's redo -> the RUNNING fetch (its inbox)
    def _fenv(self):
        """the environment of a fetch this line starts: no contact sheets; the inbox it takes a part's redo from (INJECT); its
        module's marker (2026-11-15, bug mwfjey50: it ends right after its work - studio.detach marked_env)"""
        from studio import detach
        return detach.marked_env("studio.fetch", dict(_ENV, RONA_FETCH_INBOX=self.inbox) if INJECT else _ENV)

    def _popen_fetch(self, args, log):
        """a fetch this line starts and waits on (its output into `log`) -> its Popen, with the line's environment (_fenv) and its
        watch: 2026-11-15 (bug mwfjey50) watch_fetch ends one whose run says it ended but whose process never closes
        (review.FetchWatch)"""
        from studio import review as RV
        p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, env=self._fenv())
        self.fwatch = RV.FetchWatch(p, self.slug, say=self.log)
        return p

    def _inbox_write(self, open_=True, add=None, reset=False):
        """assembly/inbox.json = {"pid", "open", "adds": [{"n", "ids", "part"}]} - swapped in whole (the fetch never reads half);
        reset = before a new fetch starts (the requests of the one before were taken or went back to their parts)"""
        d = {} if reset else (_j(self.inbox, {}) or {})
        adds = list(d.get("adds") or []) + ([add] if add else [])
        tmp = f"{self.inbox}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"pid": os.getpid(), "open": open_, "adds": adds, "at": time.time()}, fh)
        for i in range(50):                                   # (Windows: the fetch may have it open for a moment)
            try:
                os.replace(tmp, self.inbox)
                break
            except PermissionError:
                if i == 49:
                    raise
                time.sleep(0.1)
        self.inbox_open = open_

    def _taken(self):
        """the requests the fetch took (its answer, <inbox>.taken.json)"""
        return set((_j(self.inbox + ".taken.json", {}) or {}).get("taken") or [])

    def redo_targets(self, k):
        """part K's redo shots: its review's misses get new searches once (review.redo, beside a running fetch too); a part whose
        redo never ran (the fetch ended before it took them, a resumed line) keeps the targets it got then - never rephrased twice"""
        st = self.st[k]
        if st.get("planned") and st.get("targets"):
            return list(st["targets"])
        RV = self.sub(k)
        RV.BESIDE_FETCH = self.fetch is not None              # (the fetch re-reads these shots' plan entries when it takes them)
        try:
            t = RV.redo(self.slug, fetch=False) or []
        finally:
            RV.BESIDE_FETCH = False
        if t:
            self.set(k, st["state"], targets=t, planned=True)
        return t

    def inject_ready(self):
        """every part reviewed while a fetch runs: its redo goes into that fetch now - no waiting for the other parts"""
        if not (INJECT and self.fetch is not None and self.inbox_open):
            return
        for k in self.st:
            if self.st[k]["state"] != "reviewed":
                continue
            t = self.redo_targets(k) if self.st[k].get("misses") else []
            if not t:
                self.set(k, "redone", new=[])
                continue
            n = f"{int(time.time() * 1000)}-p{k}"            # (unique for the line's whole life: an answer is never mixed up)
            self.fetch[2][k] = (t, self.sub(k).redo_before(self.slug, t))   # (before the fetch can touch them)
            self._inbox_write(True, {"n": n, "ids": t, "part": k})
            self.set(k, "redoing", targets=t, req=n)
            self.log(f"part {k}: redo of {len(t)} shot(s) handed to the running fetch (no waiting for the other parts)")

    def close_inbox(self):
        """no part is left to review: the running fetch ends once its last redo shots are done"""
        if self.inbox_open and not any(v["state"] in ("fetching", "review", "reviewed") for v in self.st.values()):
            self._inbox_write(False)
            self.log("every part is reviewed - the fetch ends once its last redo shots are done")

    def join_redo(self):
        """(RONA_ASSEMBLY_INJECT=0) a part reviewed while the redo fetch runs joins it NOW (test 5: part 4 missed the big redo by a
        minute and waited 95 min for the next round): the fetch is stopped, the parts it finished are closed, and ONE new fetch takes
        what was left + the new parts' misses. Only while enough is left (JOIN_MIN shots): near its end the next round costs less
        than a restart."""
        from studio import review as RV
        late = [k for k in self.st if self.st[k]["state"] == "reviewed" and self.st[k].get("misses")]
        if not late or not (self.fetch and self.fetch[1] == "redo"):
            return
        p, _, per = self.fetch
        left = {k: [i for i in t if i not in set(self.sub(k).redo_done(self.slug, b))] for k, (t, b) in per.items()}
        if sum(len(v) for v in left.values()) < JOIN_MIN:
            return
        self.log(f"part(s) {','.join(map(str, late))} join the running redo fetch ({sum(len(v) for v in left.values())} shot(s) "
                 f"still to do in it) - restarting it with both")
        _kill(p)
        carry = {}
        for k, (t, b) in per.items():
            RV = self.sub(k)
            if not left[k]:                                    # (all its shots done: closed now)
                RV.redo_after(self.slug, t, b, 0)
                new = [int(m["id"]) for m in RV._lst(os.path.join(RV._rv(_p(self.slug)), "misses.json"))
                       if m.get("redone") == "new" and int(m["id"]) in t]
                self.set(k, "redone", new=new)
                self.log(f"part {k}: redo done - {len(new)} new clip(s)")
            else:
                carry[k] = (t, b)                              # (its old 'before': the shots it did count as done)
        self.fetch = None
        self.start_redo(carry, left)

    def start_redo(self, carry=None, left=None):
        """the fetch is free: ONE redo fetch for every reviewed part's misses (all lanes, plan order); carry = parts of a stopped
        redo fetch still in progress (their shots left = left[k])"""
        from studio import review as RV
        ready = [k for k in self.st if self.st[k]["state"] == "reviewed"]
        if not ready and not carry:
            return
        per, all_t = dict(carry or {}), [i for k in (carry or {}) for i in left[k]]
        for k in ready:
            if not self.st[k].get("misses"):
                self.set(k, "redone", new=[])
                continue
            RV = self.sub(k)
            t = self.redo_targets(k)
            if not t:
                self.set(k, "redone", new=[])
                continue
            per[k] = (t, RV.redo_before(self.slug, t))
            all_t += t
            self.set(k, "redoing", targets=t, req=None)
        if not all_t:
            return
        all_t = sorted(set(all_t), key=lambda i: next((n for n, s in enumerate((_j(_p(self.slug, "plan.json")) or self.plan)["shots"])
                                                        if s["id"] == i), 0))
        if INJECT:
            self._inbox_write(True, reset=True)               # (the parts reviewed from now on go into this fetch)
        log = open(os.path.join(self.dir, f"redo_{int(time.time())}.log"), "w", encoding="utf-8")
        p = self._popen_fetch([sys.executable, "-u", "-m", "studio.fetch", self.slug, ",".join(map(str, all_t))], log)
        self.fetch = (p, "redo", per)
        self.log(f"redo fetch: {len(all_t)} shot(s) of part(s) {','.join(map(str, per))} (every lane, plan order)")

    def watch_fetch(self):
        """the running fetch (the main one or a redo): each part whose redo shots it finished moves on; its end closes the rest - a
        part whose request it never took (it ended first) goes back to "reviewed" for the next redo fetch, its targets kept"""
        p, kind, per = self.fetch
        rc = p.poll()
        if rc is None and self.fwatch is not None and self.fwatch.p is p:   # 2026-11-15 (bug mwfjey50): its run ended, its process
            rc = self.fwatch.check()                          # never closed - ended after the grace, counted as that end says
        taken = self._taken() if rc is not None else set()
        for k, (t, before) in list(per.items()):
            RV = self.sub(k)
            done = set(RV.redo_done(self.slug, before))
            if rc is None and not set(t) <= done:
                continue
            req = self.st[k].get("req")
            if rc is not None and req and req not in taken and not done & set(t):
                per.pop(k)
                self.set(k, "reviewed", req=None)
                self.log(f"part {k}: the fetch ended before it took this part's redo - it goes into the next redo fetch")
                continue
            try:
                RV.redo_after(self.slug, t, before, rc or 0)
            except SystemExit:
                pass                                          # (the fetch stopped: what it left keeps its old clip - the stop rule)
            new = [int(m["id"]) for m in RV._lst(os.path.join(RV._rv(_p(self.slug)), "misses.json")) if m.get("redone") == "new"
                   and int(m["id"]) in t]
            self.set(k, "redone", new=new, req=None)
            self.log(f"part {k}: redo done - {len(new)} new clip(s)" + ("" if rc is None else " (the fetch has ended)"))
            per.pop(k)
        if rc is not None:
            if kind == "main":
                self.main_done = True
                self.log("fetch done" + (f" (exit {rc} - see assembly/fetch.log)" if rc else ""))
            self.fetch, self.inbox_open = None, False

    def look2(self, k):
        """the 2nd and last look: only the shots the redo changed (effort Faster - studio/effort.py: the same shots in ONE batch, one
        agent; Full the same since 2026-11-28 - one reviewer per 40 shots on every round, the token audit's S9)"""
        RV = self.sub(k)
        st = self.st[k]
        if st["state"] == "redone":
            if not st.get("new"):
                self.set(k, "looked")
                return
            made = RV.split(self.slug, st["new"], agents=1 if RV._fast(self.slug) else None, quiet=True)
            self.set(k, "look2", files=[os.path.join(RV._rv(_p(self.slug)), f"{n}.prompt.md") for n, _ in made])
            self.log(f"part {k}: 2nd look at {len(st['new'])} changed shot(s)")
        if st.get("files") and not self.agents_done(k, "look2", st["files"]):
            return
        RV.merge(self.slug, quiet=True)
        self.set(k, "looked")

    def hard(self, k):
        """hard misses left: fill from the job's own clips, then a card agent for the rest -> FINAL"""
        RV = self.sub(k)
        RV.BESIDE_FETCH = True
        st = self.st[k]
        try:
            if st["state"] == "looked":
                with contextlib.suppress(OSError):
                    os.remove(os.path.join(RV._rv(_p(self.slug)), "cards.todo.json"))
                left = RV.hardmiss(self.slug, only=set(self.ids(k)))
                if not left:
                    return self.final(k)
                self.set(k, "cards", files=[os.path.join(RV._rv(_p(self.slug)), "cards.prompt.md")], left=left)
            files = self.st[k]["files"]
            res = os.path.join(os.path.dirname(files[0]), "cards.result.json")
            if not os.path.exists(res):
                if self.headless:
                    self.log(f"part {k}: no headless card agent - the shots keep their clips")
                    return self.final(k)
                if (k, "cards") not in self.asked:
                    self.log(f"part {k}: {len(self.st[k]['left'])} card(s) for the card agent")
                self.agents_done(k, "cards", files, [res], headless=False)
                return
            if self.open.pop((k, "cards"), None) is not None:  # (answered: off the open list - test 10 kept p1's there)
                self._save_open()
            RV.cards(self.slug)
            self.final(k)
        finally:
            RV.BESIDE_FETCH = False

    def final(self, k):
        self.set(k, "final")
        self.log(f"part {k}: FINAL - rendering")
        self.pool.submit(self._render, k)

    def rendered_voice(self):
        """a RESUMED line keeps its rendered parts: one whose render played another moment of the voice-over - rendered before the
        2026-11-16 fix from a voice slice cut by a seek its WAV header steered - goes back to FINAL here, right after the parts were
        cut again (rightly), and renders again from its new slice. The join checks those new slices, never the voice an old render
        holds (2026-11-17 review, bug mwj48xrg: its parts 2-7 would have joined with the wrong words, the final QC passing them).
        render_parts.voice_bad reads the voice each render played (its page's copy: the line never builds a rendered part again).
        The check failing by itself keeps the parts as they are (the join checks them again)"""
        kept = [k for k, v in self.st.items() if v["state"] == "rendered"]
        bad = (self.RP.voice_bad(self.slug, self.parts) or {}) if kept else {}
        for k in kept:
            if bad.get(k):
                self.set(k, "final")
                self.log(f"part {k}: its render's voice is not its piece of the voice-over ({'; '.join(bad[k])[:300]}) - it renders "
                         "again")

    def _free_gb(self):
        return shutil.disk_usage(ROOT).free / 2 ** 30

    def _wait_why(self, k):
        """None = part k may start its render now, else what it waits for.
        Each render extracts several GB of frames to temp: 3 at once filled a 13 GB disk twice in test 7 (a render failed on "No
        space left", once the whole line) - a render starts beside another only with RENDER_FREE_GB free. Beside a running fetch
        it was ONE render at a time (test 7: 3 renders beside the redo took 13-30 min a part and fought the fetch for the CPU);
        since the renders run at low CPU priority (test 12: the fetch kept 1.54 shots a minute beside one) BESIDE of them may run
        - the next only when the PC has the memory for it (test 12's first try: the user's browsers + the line filled the
        memory and Windows grew its page file by 19 GB on C:) and once the other one's memory has settled (it grows for ~2 min).
        In the order the parts went FINAL (test 9's part 2 was FINAL at +102 min and still waiting at +169: every waiting part
        polled every 15 s and the first to look took each free slot, so later parts kept jumping it)."""
        free = self._free_gb()
        if self.fetch is None and free >= RENDER_FREE_GB:
            return None                                       # (no fetch, disk fine: the pool renders auto_jobs at a time)
        busy = [kk for kk, v in self.st.items() if kk != k and v["state"] == "rendering"]
        with self.render_lock:
            jumped = bool(self.render_q) and self.render_q[0] != k
        if not (busy or jumped):
            return None                                       # (alone: it starts, even on a tight disk)
        if jumped:
            return "an earlier final part (it renders first)"
        if free < RENDER_FREE_GB:
            return f"disk space ({free:.1f} GB free, a render needs ~{RENDER_FREE_GB} GB)"
        if self.fetch is None:
            return None
        if len(busy) >= BESIDE:
            return f"the fetch ({BESIDE} render(s) at most beside a fetch)"
        if any(time.time() - self.render_t0.get(kk, 0) < RAMP_S for kk in busy):
            return "the other render's memory to settle (it grows in its first ~2 min)"
        phys, commit = self.RP.mem_avail()
        if phys is not None and phys < RENDER_RAM_GB:
            return f"memory ({phys:.1f} GB free, another render needs ~{RENDER_RAM_GB} GB)"
        if commit is not None and commit < RENDER_COMMIT_GB:
            return f"memory (only {commit:.1f} GB left before Windows grows its page file on the disk)"
        return None

    def _render(self, k, retry=True):
        RP = self.RP
        t0 = time.time()
        said = None
        with self.render_lock:
            if k not in self.render_q:
                self.render_q.append(k)
        while True:
            why = self._wait_why(k)
            if why is None:
                break
            if why != said:                                   # (said once per reason, not every 15 s)
                self.log(f"part {k}: waits for {why} - starts when it can")
                said = why
            time.sleep(15)
        with self.render_lock:
            if k in self.render_q:
                self.render_q.remove(k)
        beside = [kk for kk, v in self.st.items() if kk != k and v["state"] == "rendering"]
        self.render_t0[k] = time.time()
        self.set(k, "rendering")
        # while a fetch runs the render yields the CPU (test 11: the fetch fell from 1.78 to 1.10 shots a minute beside a render,
        # 71 % of its 280 min - the fetch is the line's slowest step); back to normal the moment the fetch ends (studio.procprio)
        low = (lambda: self.fetch is not None) if LOW_RENDER else None
        if low and low():
            self.log(f"part {k}: renders at low CPU priority while the fetch runs (the fetch keeps its speed)"
                     + (f" - beside part {', '.join(map(str, beside))}" if beside else ""))

        def _switched(is_low):
            self.log(f"part {k}: " + ("low CPU priority again - a fetch started" if is_low else
                                      "back to normal CPU priority - the fetch is done"))
        try:
            if not RP._refresh_parts(self.slug, [k], self.parts, low=low):
                raise RuntimeError("the part's timing changed since the split")
            k_, ok, sec = RP._render(self.slug, k, RP._workers(min(self.jobs, self.parts)), low=low, say=_switched)
        except Exception as e:                                # noqa: BLE001 - said, and the part is tried again
            ok, sec = False, time.time() - t0
            self.log(f"part {k}: render error {e}")
        if not ok and retry and k not in self.retried:
            # tried again ONCE during the run, after the parts already waiting (test 11: part 5's render failed on a full disk at
            # +82 min and was only tried again after the last part - 6 min more at the end). Never "render_failed" in between:
            # the loop ends when every part is rendered / failed, so the part goes back to "final" before anyone looks
            self.retried.add(k)
            self.log(f"part {k}: render FAILED (projects/{self.slug}_p{k}/hf/render.log) - tried again when its turn comes")
            self.set(k, "final")
            self.pool.submit(self._render, k)
            return
        self.set(k, "rendered" if ok else "render_failed")
        self.log(f"part {k}: rendered in {sec / 60:.1f} min" if ok else f"part {k}: render FAILED")

    # ------------------------------------------------------------------ sound: the designers start when the last part is FINAL
    def sound_brief(self):
        """every part FINAL = the plan will not change: the sound brief (from plan.json + the words: no render needed) and its
        designers start NOW, while the parts render (test 9: they started after the join)"""
        try:
            from studio import sounddesign as S
            if not S.sfx_on(self.slug):
                self.log(f"SOUND: Without sound effects - after the join: python -m studio.sounddesign auto {self.slug} "
                         f"projects/{self.slug}/out/{self.slug}.mp4 --no-sfx")
                return
            sd = S.SD(self.slug)
            plan_t = os.path.getmtime(_p(self.slug, "plan.json"))
            briefed = [f for f in (os.path.join(sd, "ranges.json"), os.path.join(sd, "brief.md")) if os.path.exists(f)]
            if not (briefed and os.path.getmtime(briefed[0]) >= plan_t):   # (resumed: a brief of this plan is kept)
                with open(os.path.join(self.dir, "sound_brief.log"), "w", encoding="utf-8") as log:
                    rc = subprocess.run([sys.executable, "-u", "-m", "studio.sounddesign", "brief", self.slug], stdout=log,
                                        stderr=subprocess.STDOUT, cwd=ROOT).returncode
                if rc:
                    self.log(f"SOUND: brief failed (exit {rc}, assembly/sound_brief.log) - run python -m studio.sounddesign "
                             f"brief {self.slug} after the join")
                    return
            rj = os.path.join(sd, "ranges.json")
            R = _j(rj, {}) or {}
            n = len(R.get("ranges") or [])
            if n > 1 and os.path.getmtime(rj) >= plan_t:
                files = [os.path.join(sd, f"brief.r{i}.md") for i in range(1, n + 1)]
                results = [os.path.join(sd, f"cues.r{i}.json") for i in range(1, n + 1)]
            else:
                files, results, n = [os.path.join(sd, "brief.md")], [os.path.join(sd, "cues.json")], 1
            self.sound = {"files": files, "results": results, "ranges": n}
            self.log(f"SOUND: every part is final - {n} sound designer(s) start now, while the parts render (background "
                     f"Agent calls, subagent_type sound-designer - Sonnet without CLAUDE.md -, 'read <file> and follow it')")
        except Exception as e:                                # noqa: BLE001 - the video goes on; the sound pass by hand after
            self.log(f"SOUND: brief error {e.__class__.__name__}: {str(e)[:120]} - run it after the join")

    def sound_watch(self):
        snd = self.sound
        if not snd or snd.get("merged"):
            return
        if not self.agents_done(0, "sound", snd["files"], snd["results"], headless=False):
            return
        snd["merged"] = True
        if snd["ranges"] > 1:
            with open(os.path.join(self.dir, "sound_merge.log"), "w", encoding="utf-8") as log:
                rc = subprocess.run([sys.executable, "-u", "-m", "studio.sounddesign", "merge", self.slug], stdout=log,
                                    stderr=subprocess.STDOUT, cwd=ROOT).returncode
            self.log(f"SOUND: {snd['ranges']} designers done - merged" + (f" (exit {rc}: assembly/sound_merge.log)" if rc else "")
                     + f"; after the join: python -m studio.sounddesign gaps {self.slug} -> the gap filler -> check -> apply")
        else:
            self.log(f"SOUND: the designer is done; after the join: python -m studio.sounddesign gaps {self.slug} -> the gap "
                     f"filler -> check -> apply")

    # ------------------------------------------------------------------ the loop
    def run(self):
        from studio import slice as SL, render_parts as RP
        os.chdir(ROOT)
        if not os.path.exists(_p(self.slug, "sources.json")):
            open(_p(self.slug, "sources.json"), "w", encoding="utf-8").write("{}")
        if not self.resumed:
            with contextlib.suppress(OSError):
                os.remove(os.path.join(self.dir, "times.log"))
        self.log(f"start: {len(self.plan['shots'])} shots in {self.parts} parts" + (
            " - RESUMED: " + ", ".join(f"p{k} {v['state']}" for k, v in self.st.items()) if self.resumed else ""))
        self._ledger("start", shots=len(self.plan["shots"]), parts=self.parts, resumed=bool(self.resumed) or None)
        note = self.effort_note()                            # (Faster only - Full's lines stay today's: the console sees which runs)
        if note:
            self.log(note)
        mb, _ = RP.sweep_tmp(shared=True)                    # (killed renders' work folders, the old shared frame cache)
        if mb >= 50:
            self.log(f"cleared {mb / 1024:.1f} GB of old render temp files")
        free = shutil.disk_usage(ROOT).free / 2 ** 30
        if free < 2 * RENDER_FREE_GB:
            self.log(f"WARNING: only {free:.1f} GB free on this disk - each part render needs ~{RENDER_FREE_GB} GB while it runs "
                     f"(renders wait for space; free some: old projects' *_p* folders)")
        try:
            SL.slice_project(self.slug, self.parts, self.cuts)   # the part folders once (each is rebuilt from the project when final)
        except SL.VC.VoiceSliceError as e:                   # 2026-11-16 (bug mwj48xrg): a part's voice slice is not its piece of the
            self.log(f"STOPPED: {e}")                         # voice-over - said before anything is fetched or rendered
            return False
        if self.resumed:
            self.rendered_voice()                             # (its rendered parts: the voice each render played - 2026-11-17 review)
        self.jobs = RP.auto_jobs()
        self.pool = ThreadPoolExecutor(self.jobs)
        for k, v in self.st.items():                          # (resumed: its renders that failed or were cut short)
            if v["state"] == "final":
                self.log(f"part {k}: FINAL - rendering")
                self.pool.submit(self._render, k)
        if any(v["state"] == "fetching" for v in self.st.values()):
            if INJECT:
                self._inbox_write(True, reset=True)           # (a reviewed part's redo goes into this fetch)
            log = open(os.path.join(self.dir, "fetch.log"), "a" if self.resumed else "w", encoding="utf-8")
            self.fetch = (self._popen_fetch([sys.executable, "-u", "-m", "studio.fetch", self.slug], log), "main", {})
            self.log("fetch started (every lane, plan order" + (", reviewed parts' redo handed over as they come)" if INJECT else ")"))
        else:
            self.main_done = True                             # (resumed: every part was fetched before)
        with RP._RenderLock(self.slug):
            while True:
                if self.fetch:
                    self.watch_fetch()                        # (the main fetch's end, a part's redo shots done)
                for k in self.st:
                    s = self.st[k]["state"]
                    try:
                        if s == "fetching" and (self.main_done or self.fetched(k)):
                            self.review(k)
                        elif s == "review":
                            self.review(k)
                        elif s in ("redone", "look2"):
                            self.look2(k)
                        elif s in ("looked", "cards"):
                            self.hard(k)
                    except SystemExit as e:                   # a step that refused (a lock, a missing file): said, tried again
                        self.log(f"part {k}: {s} waits - {str(e).strip()[:160]}")
                    except Exception as e:                    # noqa: BLE001 - a step that CRASHED (test 7: a broken sheet image
                        n = self.errors[k] = self.errors.get(k, 0) + 1   # after a full disk) stops this part, never the line
                        self.log(f"part {k}: {s} error {n}/{MAX_ERRORS} - {e.__class__.__name__}: {str(e)[:160]}")
                        if n >= MAX_ERRORS:
                            self.set(k, "stuck")
                            self.log(f"part {k}: STUCK at {s} - fix it, then run the line again (it resumes)")
                    else:
                        self.errors.pop(k, None)
                if self.fetch:
                    self.watch_fetch()
                if INJECT:
                    self.inject_ready()                       # (a part reviewed just now: into the running fetch)
                elif self.fetch and self.fetch[1] == "redo":
                    self.join_redo()
                if self.fetch is None and self.main_done:
                    self.start_redo()
                if INJECT:
                    self.close_inbox()
                if not self.sound_said and all(v["state"] in PLAN_FINAL for v in self.st.values()):
                    self.sound_said = True
                    threading.Thread(target=self.sound_brief, daemon=True).start()
                self.sound_watch()
                if all(v["state"] in ("rendered", "render_failed", "stuck") for v in self.st.values()):
                    break
                time.sleep(POLL)
            self.pool.shutdown(wait=True)
            bad = [k for k, v in self.st.items() if v["state"] == "render_failed"]
            for k in bad:                                     # (alone: a part can fail when RAM is tight)
                self._render(k, retry=False)
            if any(v["state"] != "rendered" for v in self.st.values()):
                self.log("STOPPED: a part did not render - see projects/<slug>_pK/hf/render.log")
                return False
            self.log("every part rendered - joining + final QC")
            ok = RP.join_and_qc(self.slug, self.parts)
            self.sound_watch()
            if self.sound and not self.sound.get("merged"):
                self.log("sound designers still at work - AGENTS sound: " + " | ".join(
                    os.path.abspath(f) for f, r in zip(self.sound["files"], self.sound["results"]) if not os.path.exists(r)))
        if not ok:                                            # the join refused (a part's voice, another creator's clip): never a DONE
            self.log(f"STOPPED at the join: the STOPPED line above says why and what to do (projects/{self.slug}/render.log) - "
                     f"no new projects/{self.slug}/out/{self.slug}.mp4")           # line under it (2026-11-17 review)
            return False
        self.log(f"DONE in {(time.time() - self.t0) / 60:.1f} min: projects/{self.slug}/out/{self.slug}.mp4")
        self._ledger("done", line_minutes=round((time.time() - self.t0) / 60, 1))
        return ok


def status(slug):
    st = _j(_p(slug, "assembly", "state.json"))
    if not st:
        print(f"[assembly] {slug}: not started")
        return
    for k, v in sorted(st["state"].items(), key=lambda x: int(x[0])):
        print(f"  part {k}: {v['state']}")
    with contextlib.suppress(OSError):
        print(open(_p(slug, "assembly", "times.log"), encoding="utf-8").read())


if __name__ == "__main__":
    from studio import progress as _pg
    _pg.live_output()
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "status":
        status(a[1]); sys.exit(0)
    if a[0] == "agents":
        rows = _j(_p(a[1], "assembly", "agents_open.json"), []) or []
        for r in rows:
            print(f"[assembly] AGENTS {r['kind']}{' p' + str(r['part']) if r['part'] else ''}{_AGENT_HOW.get(r['kind'], '')} "
                  f"(asked {r['asked']}): "
                  + " | ".join(r["files"]))
        print(f"[assembly] {len(rows)} open agent request(s)" if rows else "[assembly] no open agent requests")
        sys.exit(0)
    parts = int(a[a.index("--parts") + 1]) if "--parts" in a else None
    q = (_j(_p(a[0], "plan.json"), {}) or {}).get("quality") or {}
    st = _j(_p(a[0], "assembly", "state.json"))           # (a resumed line already decided to go on)
    if q.get("verdict") == "weak" and "--force" not in a and os.environ.get("RONA_ASSEMBLY_FORCE") != "1" and not st:
        sys.exit(f"[assembly] PLAN WEAK - not started: {'; '.join(q.get('weak') or [])}\n"
                 f"  test 10 went on with a plan like this: 176 of 190 first-pass misses, 126 cards, 3 h 46. Re-plan with the Claude "
                 f"planner agents (python -m studio.plan_agents split {a[0]} --subject \"<1-4 words>\", the agents, merge) - or "
                 f"run again with --force to go on anyway.")
    sys.exit(0 if Line(a[0], parts).run() else 1)
