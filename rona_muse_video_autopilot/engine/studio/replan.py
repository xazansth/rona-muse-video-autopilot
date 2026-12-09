# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""A WEAK Gemini plan planned again by the Claude planner agents in the page / Autopilot flow (video-time item 9, 2026-12-05; the
owner's spec of 2026-11-22: "Run them whenever headless claude is available. This is a quality fix, not a time saver").

Why: on 2026-11-22 Gemini's plan was 78 % generic (job.log:143) and the video went on with it - 126 of 191 shots ended as cards
(the main PC's test 10). The plan check exists (studio.plan_gemini plan_quality -> plan["quality"] verdict "ok" | "weak", the
"[plan] PLAN WEAK" line) and the console obeys it (studio.assembly refuses to start on a weak plan, the make-video skill has Claude plan it again);
the page's pipeline (app/jobs.py s_plan) fetched the weak plan. Now, after Gemini's plan: a weak verdict + headless Claude on this
PC = `python -m studio.plan_agents run <slug> --keep-subject` (one planner agent per part, all at once; Gemini's subject kept - the
one the plan check judged, item 5's subject-films memo is keyed by it) and the agents' plan is used when it is better (verdict ok,
or fewer generic searches than Gemini's). Else - the agents failed, their plan was no better or could not be read, no headless
Claude here, a sample, a GTA 6 video, another desk - Gemini's plan stays and the video goes on as today: A VIDEO IS NEVER LEFT
WITHOUT A PLAN. Gemini's plan is kept as plan_parts/plan.before_replan.json the whole time (a copy, never a move - plan.json stays
on disk through the run); an agents' plan that was no better goes to plan_parts/plan.replan-rejected.json for the owner's eyes.

LOCKED (the owner's rule "locked until tested"): this path never ran for real, and it spends 30-45 min of the member's Claude plan.
Its one switch, RONA_REPLAN_WEAK = 1 / true / yes / on, is read NOW through studio.netproxy._get like THE BALANCE's and the lane
test's (the RONA_NETPROXY_ENV file when the studio runs with one, else .env's last line - which beats the environment -, then the
environment); anything else - not set, a read error - = locked: the member's path is today's but for ONE job.log line on a weak
plan that says it is not turned on yet (and what turns it on). No headless call is made while locked (the lock comes before the headless check).

Where it sits: the plan step. The card's plan stage detail says it in plain words (Channel Autopilot's card and app.status check's
REQUEST line mirror that detail), the time table's Plan row holds it (plan_agents main's own marks sit inside the page's plan
stage), the agents' tokens count to step "plan" of effort.json (studio.headless counting). A re-plan cut off (a cancel, a restart,
a sleep - plan_gemini.finish's plan write is a plain json.dump, so a kill can leave a truncated plan.json) never leaves the video
without a plan: Gemini's copy goes back over a broken plan.json; a studio that starts again on a re-plan it left "running" runs it
once more (tries < 2) while the footage has not started, else closes it (the agents' plan landed before the cut: used; a 2nd cut, the
footage started, locked since, no headless Claude: cut) and the card says that end (card_closed) in place of the "Claude re-plans it"
saved before the agents started. A re-plan here comes BEFORE any footage review: it is "another plan" for the review's rounds only
on paper (review/rounds.json does not exist yet, sources.json neither). THE BALANCE (its switch off today): the agents' plan gets the
same pass as Gemini's already - plan_gemini.prepare puts the one recorded decision into the plan's "balance", plan_agents.split
writes it to plan_parts/meta.json, merge puts it back (brain.mix_on) and finish's balance_pass runs on it; brain_kept keeps that
one decision through s_plan's saves.

Never applies, no code here: the chat's console (`python -m studio.plan_gemini <slug>` prints the PLAN WEAK advice, the chat's Claude
plans it again), the Gemini-FAILED path (a plan the agents made from scratch is never re-planned again), Autopilot's "claude" renders /
Shorts / hookdoc (never this pipeline) and an Autopilot video in a drawn style (s_plan stops it before Gemini plans it - a PAGE video
in a drawn style is planned and checked like any other), Team mode (planned by the console on the worker PC), another desk's request
(j["kind"] - a guard). Faster effort is no exemption (the make-video skill: never lighter on the plan).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, time

SWITCH = "RONA_REPLAN_WEAK"          # the one switch (studio.netproxy._get: the env file the studio reads, then the environment)
UNLOCK = f"not turned on yet (the owner turns it on after its first real run: {SWITCH})"   # (a member's job.log: plain words only)
PARTS = "plan_parts"                # the planner's own folder (make_plan's gemini/ cache, the agents' c*.json / meta.json)
COPY = "plan.before_replan.json"    # Gemini's plan, kept there the whole run (the precedent: plan_parts/plan.before_graphics.json;
#                                     plan_agents.split deletes only c* and raw.json there, so the copy survives the agents' split)
REJECTED = "plan.replan-rejected.json"   # the agents' plan when it was no better - for the owner's eyes, never used
MAX_TRIES = 2                       # a re-plan cut off by a restart / sleep runs once more, never a 3rd time


def locked():
    """the re-plan is LOCKED (see the module text) -> True unless its one switch is on, read NOW through studio.netproxy._get like
    THE BALANCE's (studio.brain balance_on) and the lane test's (studio.lanecheck locked): RONA_REPLAN_WEAK = 1 / true / yes / on.
    A read error = locked (never unlocked by accident)"""
    try:
        from studio import netproxy as NP
        v = NP._get(SWITCH)
    except Exception:                                                   # noqa: BLE001
        return True
    return str(v or "").strip().lower() not in ("1", "true", "yes", "on")


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _read(p):
    """the file's JSON when it is a plan - a dict with a non-empty "shots" list -, else None (missing, broken, cut mid-write;
    studio.jsonio returns the default on a broken file)"""
    try:
        from studio import jsonio as JIO
        v = JIO.read_json(p, None)
    except Exception:                                                   # noqa: BLE001
        return None
    return v if isinstance(v, dict) and isinstance(v.get("shots"), list) and v["shots"] else None


def _bytes(p):
    try:
        with open(p, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def _put(dst, data):
    """bytes -> dst through a tmp name + os.replace, the rename tried again for 5 s on PermissionError (plan_agents._write: a reader
    holding the file open on Windows - the page, the fetch - blocks it for a moment)"""
    tmp = f"{dst}.{os.getpid()}.tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    for i in range(20):
        try:
            os.replace(tmp, dst)
            return
        except PermissionError:
            if i == 19:
                os.remove(tmp)
                raise
            time.sleep(0.25)


def _copy(src, dst):
    """src's bytes -> dst (src stays)"""
    data = _bytes(src)
    if data is None:
        raise OSError(f"cannot read {src}")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    _put(dst, data)


def _rec(j):
    """the job's re-plan record (job.json "replan"), made when missing"""
    if not isinstance(j.get("replan"), dict):
        j["replan"] = {}
    return j["replan"]


def reason(q):
    """plan["quality"] in plain words: "54 % of its searches name nothing" (the share the plan check printed, over GENERIC_MAX) -
    else the first reason the check wrote, verbatim ("part 2 was written by gemini-3.1-flash-lite (a small model: the big ones were
    out of quota)", "part 3: 60% generic searches") - never a percentage when the reason is a small model"""
    q = q if isinstance(q, dict) else {}
    try:
        from studio import plan_gemini as PG
        gmax = PG.GENERIC_MAX
    except Exception:                                                   # noqa: BLE001
        gmax = 0.35
    g = q.get("generic")
    if _num(g) and g > gmax:
        return f"{round(g * 100):d} % of its searches name nothing"
    weak = q.get("weak") if isinstance(q.get("weak"), list) else []
    return str(weak[0]) if weak else "the plan check called it weak"


def _gta(j):
    """a GTA 6 video: studio.gta6's own test (cannot tell = GTA, as studio.brain._gta does) - its gameplay shots come from the
    official pack and Claude's picks (app/jobs.py s_fetch), not from a plan's searches"""
    try:
        from studio import gta6 as G6
        return bool(G6.is_request(str(j.get("slug") or ""), str(j.get("title") or "")))
    except Exception:                                                   # noqa: BLE001
        return True


def decide(j, plan, pd, headless_ok=None):
    """after Gemini's plan: -> (code, why), the codes in THIS order - "ok" (no weak verdict: nothing to do, no line), "skip"
    (another desk's request, a 60-second sample - the agents' fixed cost against a 4-min preview, as gemkeys.plan_nudge and
    app.status's fresh_chat_line skip samples -, a GTA 6 video), "locked" (the switch - BEFORE any headless call: zero cost while
    locked), "no_headless" (studio.headless.available() False: no claude, not logged in, RONA_HEADLESS=0), "run". why = the plain
    words of the weak verdict (reason), a skip's cause after it. headless_ok: the answer when the caller has it already"""
    q = plan.get("quality") if isinstance(plan, dict) else None
    if not isinstance(q, dict) or q.get("verdict") != "weak":
        return "ok", ""
    why = reason(q)
    o = j.get("options") if isinstance(j.get("options"), dict) else {}
    if j.get("kind"):
        return "skip", f"{why} - another desk's request keeps its own plan"
    if o.get("sample"):
        return "skip", f"{why} - a 60-second sample is never planned again (Claude's planner agents cost the same as for the whole video)"
    if _gta(j):
        return "skip", f"{why} - a GTA 6 video: its gameplay shots come from the official pack and Claude's picks, not from the plan's searches"
    if locked():
        return "locked", why
    if headless_ok is None:
        try:
            from studio import headless
            headless_ok = bool(headless.available())
        except Exception:                                               # noqa: BLE001
            headless_ok = False
    return ("run" if headless_ok else "no_headless"), why


def begin(j, pd, why, q, log=print):
    """the re-plan starts: job.json "replan" = running (tries + 1, when, why, Gemini's generic share) and Gemini's plan copied to
    plan_parts/COPY (a copy, never a move: plan.json stays on disk the whole run) -> True. A run resumed after a cut (state "running"
    already) keeps the copy it has - Gemini's, whatever plan.json holds now. The copy cannot be written (a disk / permission error):
    False, state "no_copy", one line - NO re-plan without its safety copy (the caller goes on with Gemini's plan, the card as today)"""
    rec = _rec(j)
    resumed = rec.get("state") == "running"
    rec.update({"state": "running", "tries": int(rec.get("tries") or 0) + 1, "started": time.time(), "why": str(why or "")[:160],
                "generic": {"gemini": (q or {}).get("generic") if isinstance(q, dict) else None}})
    rec.pop("ended", None); rec.pop("kept_why", None)
    cp = os.path.join(pd, PARTS, COPY)
    if resumed and _read(cp) is not None:
        return True
    try:
        _copy(os.path.join(pd, "plan.json"), cp)
    except OSError as e:
        rec.update(state="no_copy", ended=time.time())
        log(f"[plan] Gemini's plan could not be copied aside ({PARTS}/{COPY}: {type(e).__name__}: {str(e)[:80]}) - no re-plan "
            f"without that copy: it goes on with Gemini's plan")
        return False
    return True


def settle(j, pd, rc, gem_plan, log=print):
    """`plan_agents run` ended with exit code rc -> the card's words. USED when rc == 0 and plan.json reads as a plan whose quality
    verdict is "ok" or whose generic share is below Gemini's; ELSE Gemini's copy goes back over plan.json (an agents' plan that
    landed moves to plan_parts/REJECTED first) and the video goes on with it - kept_why "failed" (rc != 0: the merge wrote nothing),
    "unreadable" (no plan read: a cut write) or "no better". A merge that landed and is rolled back here left nothing else behind:
    at plan time sources.json does not exist (merge sets it aside only when it does) and review/rounds.json neither (finish's
    rounds_reset finds nothing); the agents' c*.json / meta.json stay in plan_parts (the next split deletes c*)"""
    rec = _rec(j)
    why = rec.get("why") or ""
    pj, cp, rj = os.path.join(pd, "plan.json"), os.path.join(pd, PARTS, COPY), os.path.join(pd, PARTS, REJECTED)
    A = _read(pj) if rc == 0 else None
    qa = A.get("quality") if A and isinstance(A.get("quality"), dict) else {}
    qg = gem_plan.get("quality") if isinstance(gem_plan, dict) and isinstance(gem_plan.get("quality"), dict) else {}
    ga, gg = qa.get("generic"), qg.get("generic")
    rec["generic"] = dict(rec.get("generic") or {}, agents=ga if A else None)
    rec["ended"] = time.time()
    if A and qa and (qa.get("verdict") == "ok" or (_num(ga) and _num(gg) and ga < gg)):
        rec["state"] = "used"
        log("[plan] " + line("used", why, ga=ga, gg=gg))
        return card_done("used", why)
    kept = "failed" if rc != 0 else ("no better" if A else "unreadable")
    gem = _bytes(cp)
    if gem is None:                                    # (no copy to go back to: never - begin wrote it; plan.json stays as it is)
        rec.update(state="kept_gemini", kept_why=kept)
        log("[plan] " + line("kept_gemini", why, kept=kept, ga=ga, gg=gg, nocopy=True))
        return card_done("kept_gemini", why, kept=kept)
    cur = _bytes(pj)
    if A and cur != gem:                               # the agents' plan landed: aside, for the owner's eyes
        try:
            _put(rj, cur or b"")
        except OSError:
            pass
    if cur != gem:
        try:
            _put(pj, gem)
        except OSError as e:                           # (plan.json could not be written back: the plan on disk stays - said so)
            rec.update(state="restore_failed", kept_why=kept)
            log("[plan] " + line("restore_failed", why, kept=kept, ga=ga, gg=gg, err=f"{type(e).__name__}: {str(e)[:80]}"))
            return card_done("restore_failed", why, kept=kept)
    rec.update(state="kept_gemini", kept_why=kept)
    log("[plan] " + line("kept_gemini", why, kept=kept, ga=ga, gg=gg))
    return card_done("kept_gemini", why, kept=kept)


def cancelled(j, pd, log=print):
    """the member cancelled during the re-plan (their choice: never run again by the resume rule): state "cancelled"; a plan.json the
    kill cut mid-write (unreadable, no shots) gets Gemini's copy back"""
    rec = _rec(j)
    rec.update(state="cancelled", ended=time.time())
    pj, cp = os.path.join(pd, "plan.json"), os.path.join(pd, PARTS, COPY)
    back = False
    if _read(pj) is None and _read(cp) is not None:
        try:
            _copy(cp, pj); back = True
        except OSError:
            pass
    log("[plan] the re-plan was cancelled" + (" - Gemini's plan is back in plan.json (the cut write)" if back else
                                             " - Gemini's plan stays"))


def restore_if_broken(j, pd, log=print):
    """s_plan's first act: a re-plan this studio left "running" (a restart, a sleep, a studio stop) may have cut the plan write -
    plan.json EXISTS but does not read as a plan, and Gemini's copy does -> the copy goes back, one line -> True. A MISSING plan.json
    is never touched (a member who removed it to re-plan in the chat gets no resurrected plan)"""
    rec = j.get("replan") if isinstance(j.get("replan"), dict) else {}
    pj, cp = os.path.join(pd, "plan.json"), os.path.join(pd, PARTS, COPY)
    if rec.get("state") != "running" or not os.path.exists(pj) or _read(pj) is not None or _read(cp) is None:
        return False
    try:
        _copy(cp, pj)
    except OSError:
        return False
    log(f"[plan] the re-plan was cut off while Claude's plan was being written: Gemini's plan is back in plan.json "
        f"(from {PARTS}/{COPY})")
    return True


def resume_due(j, pd, log=print):
    """a plan.json exists and the job's re-plan is still "running" (cut off by a restart / sleep): "run" = s_plan runs the re-plan
    once more (Gemini is not run again: plan.json is its plan) - only when tries < MAX_TRIES, the plan reads with shots and a weak
    verdict, the footage never started (no sources.json / fetch_run.json), the switch is on and headless Claude is here. Otherwise
    the state becomes "cut" (why: a 2nd cut | the footage step started | locked | no headless Claude) - or "used" when the plan on
    disk is no longer weak (the agents' merge landed before the cut) - one line, and "closed": s_plan puts that end on the card
    (card_closed - the detail saved before the agents started still says "Claude re-plans it"). No record, or one that is not
    "running": None, no line (as today)"""
    rec = j.get("replan") if isinstance(j.get("replan"), dict) else None
    if not rec or rec.get("state") != "running":
        return None
    plan = _read(os.path.join(pd, "plan.json"))
    q = plan.get("quality") if plan and isinstance(plan.get("quality"), dict) else {}
    if plan and q.get("verdict") and q.get("verdict") != "weak":
        rec.update(state="used", ended=time.time(), generic=dict(rec.get("generic") or {}, agents=q.get("generic")))
        log("[plan] the re-plan was cut off after Claude's plan landed: it is the plan (its check is ok)")
        return "closed"
    why = (None if plan and q.get("verdict") == "weak" else "no plan that reads as weak")
    footage = any(os.path.exists(os.path.join(pd, f)) for f in ("sources.json", "fetch_run.json"))
    if why is None:
        why = ("a 2nd cut" if int(rec.get("tries") or 0) >= MAX_TRIES else "the footage step started" if footage else
               "locked" if locked() else None)
    if why is None:
        try:
            from studio import headless
            ok = bool(headless.available())
        except Exception:                                               # noqa: BLE001
            ok = False
        why = None if ok else "no headless Claude"
    if why:
        rec.update(state="cut", ended=time.time(), cut_why=why)
        log(f"[plan] the re-plan was cut off (a restart / sleep) and is not run again: {why} - it goes on with Gemini's plan")
        return "closed"
    log("[plan] the re-plan was cut off (a restart / sleep): Claude plans it once more")
    return "run"


def close(j, code):
    """resume_due said "run" and the ladder (decide) then said otherwise - a skip (another desk / a sample / a GTA 6 video: the same
    answer as before the cut, so never in practice), locked / no headless Claude (resume_due tested both a moment ago): the record is
    closed (state "cut", why), never left "running" to say "once more" at every later start of this job"""
    _rec(j).update(state="cut", ended=time.time(),
                   cut_why={"skip": "not for this video", "locked": "locked", "no_headless": "no headless Claude"}.get(code, str(code)))


# ------------------------------------------------------------------ the words, in one place (job.log lines + the card's detail)
def _pct(v):
    return f"{round(v * 100):d} %" if _num(v) else "?"


def card_running(why):
    """the card's plan stage detail while the agents plan (saved before they start)"""
    return f"the plan is weak: {why} - Claude re-plans it"


def card_done(code, why, kept=None):
    """the card's words after the decision: "" = the card as today (locked, skip, ok); "cut" = a cut-off re-plan a restart closed
    (kept: why it is not run again)"""
    if code == "used":
        return f"the plan was weak: {why} - Claude re-planned it"
    if code == "no_headless":
        return f"the plan is weak: {why} - no headless Claude here: it goes on with Gemini's plan"
    if code == "cut":
        return f"the plan is weak: {why} - Claude's re-plan was cut off and is not run again ({kept or 'a restart'}): it goes on with Gemini's plan"
    how = {"failed": "failed", "no better": "was no better", "unreadable": "could not be read"}.get(kept or "", "failed")
    if code == "kept_gemini":
        return f"the plan is weak: {why} - Claude's re-plan {how}: it goes on with Gemini's plan"
    if code == "restore_failed":
        return f"the plan is weak: {why} - Claude's re-plan {how} and Gemini's plan could not be written back: it goes on with the plan on disk"
    return ""


def card_closed(j):
    """the card's words when a restart closed the re-plan it had cut off (resume_due -> "closed"): state "used" (the agents' plan
    landed before the cut) or "cut" (not run again: cut_why) - in place of the "Claude re-plans it" saved before the agents started"""
    rec = j.get("replan") if isinstance(j.get("replan"), dict) else {}
    why = str(rec.get("why") or "the plan check called it weak")
    if rec.get("state") == "used":
        return card_done("used", why)
    return card_done("cut", why, kept=str(rec.get("cut_why") or "a restart"))


def line(code, why, kept=None, ga=None, gg=None, nocopy=False, err=None):
    """the job.log line of a decision / an end (without its "[plan] " prefix)"""
    if code == "locked":
        return f"the plan is weak: {why} - a re-plan by Claude's planner agents is {UNLOCK}; it goes on with Gemini's plan"
    if code == "no_headless":
        return (f"the plan is weak: {why} - no headless Claude here (claude not installed or not logged in, or RONA_HEADLESS=0): "
                f"it goes on with Gemini's plan")
    if code == "skip":
        return f"the plan is weak: {why}; it goes on with Gemini's plan"
    if code == "run":
        return (f"the plan is weak: {why} - Claude re-plans it: one planner agent per part, all at once (headless claude), Gemini's "
                f"subject kept; Gemini's plan stays in {PARTS}/{COPY} (used again if the agents' plan is no better)")
    if code == "used":
        return (f"Claude's plan replaces Gemini's weak one ({why}): {_pct(ga)} of its searches name nothing now (Gemini's: {_pct(gg)}) "
                f"- Gemini's plan stays in {PARTS}/{COPY}")
    if code == "kept_gemini":
        how = {"failed": "failed (its parts did not all come back)", "unreadable": "left no plan that reads",
               "no better": f"was no better ({_pct(ga)} of its searches name nothing, Gemini's {_pct(gg)}) - kept as {PARTS}/{REJECTED}"
               }.get(kept or "", "failed")
        back = "plan.json stays Gemini's" if nocopy else f"Gemini's plan is back in plan.json (from {PARTS}/{COPY})"
        return f"Claude's re-plan {how}: it goes on with Gemini's plan ({why}) - {back}"
    if code == "restore_failed":
        how = {"failed": "failed", "unreadable": "left no plan that reads", "no better": "was no better"}.get(kept or "", "failed")
        return (f"Claude's re-plan {how}, and Gemini's plan could not be written back over plan.json ({err}): it goes on with the plan "
                f"on disk ({why}) - Gemini's plan stays in {PARTS}/{COPY}")
    return ""
