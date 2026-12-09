# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""EFFORT MODES (2026-11-12): how much Claude checks before it delivers - the member's choice on the request form.
"Full effort (recommended)" = today's process, exactly as the skills say: the default, and what every request without a choice gets.
"Faster" = the same process and every floor, with fewer checking agents - a bit quicker, lighter on the member's Claude plan; a few
shots may show the right subject at a slightly different moment (a video), an animation may come out close instead of exact (a reap).
Rona, after a member's post about reaping: "user could be able to choose what they want, full effort recommended or low with less
reviewers ... they will still have result and faster video but not compared to the normal edit like we do"; then "go but it should
ask the user fast and recommand the one we used".

SAVED on the request: job.json options.effort (the Style catalog form) / user_styles/<id>/request.json options.effort (the Video
Reaper tab; a top-level "effort" is read too): "full" | "fast". No key = no choice saved (HOME's box never clicked - it shows Full
and sends nothing until the member clicks a choice -, a request made in chat, one saved before this update): a VIDEO's effort is
decided by THE BRAIN (studio/brain.py, 2026-12-01 - the owner's yes; never a question to the member): Full, and Faster by itself
only when THIS video's footage step ran slow or was blocked - the review reads it when each step starts, the decision is recorded in
effort.json "brain", the EFFORT block of `app.status show` says which runs and why. A project with no request at all (hand-made: no
job.json) stays Full, nothing decided. A reap without a choice is still asked once (`app.reaper show`'s EFFORT block). Missing /
unknown = full everywhere (value()).

WHAT FASTER CHANGES - nothing else:
  a b-roll video (studio.review):
    1. round 1 still reviews EVERY shot with the same reviewers; Faster's prompt adds one field: "near": true when the named subject
       IS on screen and only the moment / part / angle is off (a SOFT miss). `review redo` keeps those clips (no new search) and lists
       them in review/near.json - the final report and `app.status show` name them. Redone exactly as on Full: a row with no
       severity, a hard miss, an empty shot, a wrong or similar subject, a presenter / text / logo / ad / slide problem, any soft miss
       without near: true (near on a hard row is ignored), and every near miss when the member's rules ask for exact footage.
    2. the 2nd look keeps Full's coverage (every changed shot - the same selection) as ONE batch, one agent (the assembly line too) -
       Full the same since 2026-11-28 (one reviewer per 40 shots on every round, the token audit's S9): no difference left there.
    3. sound: unchanged (3 range designers over 6 min - one designer is slower on the clock).
  a reap (app.reaper): pick / fetch / analyze unchanged (3 videos); the shot-by-shot study covers the top 2 videos' windows (a single
    reference: whole up to 5 min, else its opening + middle); a plain-footage SHOTLIST row takes one line; seq at 4 fps unless an
    entrance spans 2 frames or fewer there (then 10 fps); ONE compare round + one more compare of the fixed devices; a device still
    OFF becomes "CLOSE - <why>" in MATCH.md - never removed (done still refuses OFF / MISSING) - and the member message adds ONE plain
    line that the graphics kept CLOSE get a second compare on Full effort, never a list of them (the video-reaper skill, step 6).
  NICHE MATCH reaps (app.reaper from-style) ALWAYS run Full: the tuned style is saved and reused for every later video.
  Not yet (no box, no EFFORT block = Full): Channel Autopilot, the Script Reaper's "Make the video", GTA 6 Farm, Head Cast, Clipping
  Farm, Shorts / Stickman / 3D.

  python -m studio.effort <slug | reaper id>               which effort runs, what it changes, the near shots, the ledger
  python -m studio.effort <slug | reaper id> full|fast     set it - ONLY on the member's own words in chat (or "show" / "set" first)
  python -m studio.effort report <slug> [<slug> ...]       the ledgers side by side (a Full and a Faster copy of one video: the clock,
                                                           the agent runs, the misses, the near shots kept)

LEDGER: projects/<slug>/effort.json - the effort used and, per step, the agent runs and the minutes, written by the steps that start
agents (review split / merge, the 2nd look, review redo, hardmiss / cards, sounddesign brief / merge / gaps / apply, the assembly
line) so a Full and a Faster run of the same video can be compared; `show` here and `app.status show` print its totals. Every write
is best-effort: it never stops a step.
TOKENS (2026-11-28, the token audit's S15 - what the next savers are measured with):
  - the background Claude runs the page / Autopilot start (studio/headless.py: the planners and the subject call = "plan", the
    footage check = "review", the assembly line's agents = their step) add a "tokens" event per run: its tokens split into input /
    cache read / cache write / output (tok_*), tok_unread when its claude reported no count;
  - the chat's own count where it can be read: `app.status start` / `done` mark the chat's time on the video ("chat" start / done);
    at done, Claude Code's own record of the studio folder's chats (its session files - only each call's time and token counts,
    never a word) is summed over that time, step by step (the progress trail: transcribe / plan / footage / linecheck / build /
    render / qc; the ledger's own review / redo / look2 / cards / sound / gaps while one is open) -> effort.json "chat". Every chat
    of that folder counts in that time (a second chat open then, the night shift's own run): its CHAT line says so.
  python -m studio.effort chat <slug>                      count the chat again now (and print the ledger)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, datetime, glob, json, os, re, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL, FAST = "full", "fast"
_FAST_WORDS = {"fast", "faster", "low", "lite", "light", "lighter", "quick", "quicker"}
TOOLS = ("podcast", "shorts", "headcast", "stickman", "doc3d")       # requests with their own desk (app.status TOOLS)
LEDGER = "effort.json"
BAR = "=" * 72
ASK = ('"Full effort (recommended - the full checks, like always) or Faster (fewer checks: a bit quicker, uses less of your Claude '
       'plan)?"')


def value(v):
    """the effort a stored / posted value means: "fast" for fast / faster / low / lite / light / quick (any case), else "full" - None,
    "", "full", junk all mean Full (today's process)"""
    return FAST if str(v if v is not None else "").strip().lower() in _FAST_WORDS else FULL


def saved(j):
    """the member's saved choice on a job.json / request.json dict -> "full" | "fast" | None (no choice saved: an old request, one
    made in chat). options.effort first, a top-level "effort" too"""
    if not isinstance(j, dict):
        return None
    o = j.get("options") if isinstance(j.get("options"), dict) else {}
    v = o.get("effort") if o.get("effort") not in (None, "") else j.get("effort")
    return None if v in (None, "") else value(v)


def is_niche(r):
    """a NICHE MATCH reap request (app.reaper from-style: the catalog style it starts from + the member's niche links)"""
    return isinstance(r, dict) and bool(r.get("for_request") or (r.get("base_style") and r.get("niche_refs") is not None))


def of(j):
    """the effort a job.json / request.json runs: its saved choice, else Full; a NICHE MATCH reap always Full"""
    if is_niche(j):
        return FULL
    return saved(j) or FULL


def _j(p):
    try:
        with open(p, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _pdir(slug, root=None):
    """a project's folder: root (the caller's own projects/<slug>), else projects/<slug> of the folder this runs in (studio.review's
    way), else the repo's"""
    if root:
        return root
    rel = os.path.join("projects", slug)
    return rel if os.path.isdir(rel) else os.path.join(ROOT, "projects", slug)


def project_home(slug, root=None):
    """(the folder whose job.json holds a project's choice, that job.json): its OWN first (projects/<slug>/job.json); only when it has
    none, a render part <slug>_pK / a sub-project <slug>_N / <slug>_long reads its parent's (at most 2 levels up, as studio/density.py
    does) - so a hand-made project named x_2 with a job.json of its own never takes x's choice -> (its own folder, {}) when there is
    none"""
    d = _pdir(slug, root)
    j = _j(os.path.join(d, "job.json"))
    if isinstance(j, dict):
        return d, j
    base, name = os.path.dirname(os.path.abspath(d)), os.path.basename(os.path.abspath(d))
    for _ in range(2):
        if "_" not in name.strip("_"):
            break
        name = name.rsplit("_", 1)[0]
        pj = _j(os.path.join(base, name, "job.json"))
        if name and isinstance(pj, dict):
            return os.path.join(base, name), pj
    return d, {}


def project_job(slug, root=None):
    """the job.json that holds a project's choice (project_home: its own, else a render part's / sub-project's parent's) -> {} when
    there is none"""
    return project_home(slug, root)[1]


def decision(slug, root=None, job=None, record=False, last=False):
    """who decides a video's effort, and what -> {"effort": "full" | "fast", "by", "why"}: the member's saved choice ("member"; a
    NICHE MATCH reap: always Full - "niche"), a request that has no choice yet ("none": Full, today's process), else THE BRAIN
    (studio/brain.py, 2026-12-01 - "brain": Full, Faster by itself when this video's footage step ran slow or was blocked).
    No request at all (a hand-made project: no job.json of its own or of a parent - the owner's counter videos, launch films):
    "none", Full as before the brain - nothing decided, nothing recorded (2026-12-01 review).
    record = a step starts (for_project): the brain's decision is recorded (effort.json "brain"); last = the one the steps ran with
    (the ledger: the recorded decision, when there is one)"""
    d, j0 = project_home(slug, root)
    j = job if isinstance(job, dict) and job else j0
    if not j:                                                     # (no request here: the brain decides only for a member's request)
        return {"effort": FULL, "by": "none", "why": "no request here - Full, today's process"}
    if is_niche(j):
        return {"effort": FULL, "by": "niche", "why": "a NICHE MATCH reap always runs Full"}
    v = saved(j)
    if v:
        return {"effort": v, "by": "member", "why": "the member's own choice"}
    if not video_scope(j):
        return {"effort": FULL, "by": "none", "why": "this kind of request has no effort choice yet - Full, today's process"}
    from studio import brain as B
    return B.effort(slug, d, j, record=record, last=last)


def for_project(slug, root=None, record=True, last=False):
    """the effort a project's steps run (studio.review, studio.assembly): "full" | "fast" - the member's saved choice, else the brain's
    (decided when a step starts: record; last = the recorded one) - anything it cannot read = full"""
    try:
        return decision(slug, root, record=record, last=last)["effort"]
    except Exception:                                             # noqa: BLE001 - never stops a step: Full = today's process
        return FULL


def brain_get(d):
    """the brain's record in a project's effort.json ("brain": {"effort": its last decision, "log": the decisions before}) -> {}"""
    L = _j(os.path.join(d, LEDGER))
    b = L.get("brain") if isinstance(L, dict) else None
    return b if isinstance(b, dict) else {}


def brain_put(d, rec):
    """the brain's effort decision into the project's effort.json ("brain"; its last 20 in "log") - best-effort, under the ledger's
    lock: it never stops a step"""
    try:
        if not os.path.isdir(d):
            return
        p = os.path.join(d, LEDGER)
        with _LOCK:
            L = _j(p)
            L = L if isinstance(L, dict) else {}
            b = L.get("brain") if isinstance(L.get("brain"), dict) else {}
            log = [x for x in b.get("log") or [] if isinstance(x, dict)] + [dict(rec)]
            L["brain"] = {"effort": dict(rec), "log": log[-20:]}
            tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
            try:
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(L, fh, indent=1)
                for k in range(5):                                # Windows: a reader holding it open blocks the rename briefly
                    try:
                        os.replace(tmp, p)
                        break
                    except PermissionError:
                        time.sleep(0.05 * (k + 1))
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
    except Exception:                                             # noqa: BLE001 - the record never stops a step
        pass


def _request(sid):
    try:
        from studio import user_styles as U
        return U.read(sid)
    except Exception:                                             # noqa: BLE001
        return {}


def for_style(r):
    """the effort a Video Reaper request runs (a request dict or its id): its saved choice, else Full; NICHE MATCH always Full"""
    try:
        return of(r if isinstance(r, dict) else _request(r))
    except Exception:                                             # noqa: BLE001
        return FULL


# ------------------------------------------------------------------ which requests get the choice now
def video_scope(j):
    """True = this request has the choice now: a Style catalog b-roll request (the page's box), or one made in chat / saved before
    this update. Not yet (= Full, no EFFORT block): another desk's request (podcast, shorts, Head Cast, stickman, 3D), a stickman
    long-form catalog request, Channel Autopilot, the Script Reaper's "Make the video", a video the studio page runs itself"""
    if not isinstance(j, dict) or j.get("kind") in TOOLS:
        return False
    o = j.get("options") if isinstance(j.get("options"), dict) else {}
    if str(o.get("style") or "").startswith("stickman_"):
        return False
    if saved(j) is not None:
        return True
    return not (o.get("autopilot") or o.get("script_id") or o.get("runner") not in (None, "", "claude"))


def reap_scope(r):
    """True = this Video Reaper request has the choice now: a catalog / clip style from the Video Reaper tab or from chat (a NICHE
    MATCH reap too - always Full). Not yet (= Full, no EFFORT block): Head Cast / stickman / 3D looks, an Animation Builder style, a
    saved short style, a built-in style pack, the GTA 6 Farm's "Add my style" (niche GTA ...), the Podcast Reaper's "Train my own
    style" card"""
    if not isinstance(r, dict):
        return False
    if (r.get("format") in ("headcast", "stickman", "doc3d", "shortstyle") or r.get("headcast") or r.get("stickman")
            or isinstance(r.get("doc3d"), dict) or isinstance(r.get("shortstyle"), dict) or r.get("anim_builder") or r.get("pack")):
        return False
    if is_niche(r) or saved(r) is not None:
        return True
    niche = " ".join(str(r.get("niche") or "").lower().split())
    if "gta" in niche or (r.get("format") == "short" and niche == "podcast clips"):
        return False
    return True


# ------------------------------------------------------------------ the member's rules that keep Full's redo
_EXACT = re.compile(r"\b(exact\w*|exakt\w*|genau\w*|precis\w*|précis\w*|precies\w*|literal\w*|littéral\w*|wörtlich\w*|"
                    r"exat\w*)\b|بالضبط|دقيق", re.I)


def exact_rule(rules):
    """a member rule asking for exact footage in their own words ("exact footage on every line", "show exactly what is said",
    "genau", "précis", ...) -> the line that asks it, else "". The page's old pre-filled b-roll-first default is no rule of theirs."""
    try:
        from app.reqtool import is_default_rules
    except Exception:                                             # noqa: BLE001
        is_default_rules = lambda _r: False                       # noqa: E731
    r = str(rules or "").strip()
    if not r or is_default_rules(r):
        return ""
    for ln in r.splitlines():
        if _EXACT.search(ln):
            return " ".join(ln.split())[:160]
    return ""


def rules_of(j):
    o = (j or {}).get("options") if isinstance((j or {}).get("options"), dict) else {}
    return str(o.get("rules") or (j or {}).get("rules") or "").strip()


# ------------------------------------------------------------------ near shots (a Faster video's soft misses kept as they are)
def _clip(e):
    """a sources.json entry's clip as studio.review's _seen records it (its first 4 fields: platform, video / title, window) - the
    file name and its stats are left out: a review-fill copy has its own name, a render step may touch the file"""
    e = e if isinstance(e, dict) else {}
    return [e.get("platform"), e.get("id") or e.get("title") or e.get("url"), e.get("from"), e.get("to")]


def near_ids(slug, root=None):
    """the shots a Faster redo kept because their reviewer marked them near: review/near.json + every assembly part's
    review/p<K>/near.json -> sorted ids. A shot whose CURRENT clip is no longer the one its near row recorded ("seen": fixed by hand,
    rushes, fill since) is left out - the final report must not call a new clip "close, not exact" (review 2); a row without "seen",
    or no sources.json to read, keeps the id (the list as written)"""
    d = _pdir(slug, root)
    reg = _j(os.path.join(d, "sources.json"))
    reg = reg if isinstance(reg, dict) else None
    out = set()
    for p in [os.path.join(d, "review", "near.json")] + glob.glob(os.path.join(d, "review", "p*", "near.json")):
        nj = _j(p)
        if not isinstance(nj, dict):
            continue
        seen = {}
        for r in nj.get("rows") or []:
            if isinstance(r, dict) and isinstance(r.get("seen"), list) and len(r["seen"]) >= 4:
                with contextlib.suppress(TypeError, ValueError):
                    seen[int(r.get("id"))] = list(r["seen"][:4])
        for i in nj.get("ids") or []:
            try:
                i = int(i)
            except (TypeError, ValueError):
                continue
            if reg is not None and i in seen and _clip(reg.get(str(i))) != seen[i]:
                continue                                          # (another clip now: not the one kept close)
            out.add(i)
    return sorted(out)


def near_line(slug, root=None):
    """the final report's one plain line for a Faster video's near shots ("" when there are none)"""
    ids = near_ids(slug, root)
    if not ids:
        return ""
    return (f"FASTER: {len(ids)} shot(s) kept close, not exact (the right subject, another moment / part / angle - review/near.json): "
            f"{', '.join(map(str, ids))} - say so in the final report, in one plain line (\"close, not exact: shots "
            f"{', '.join(map(str, ids[:6]))}{' ...' if len(ids) > 6 else ''}\")")


# ------------------------------------------------------------------ the EFFORT blocks (console text, English like every block)
_FASTER = ("the make-video skill's \"Effort: Full vs Faster\": the TEAM REVIEW of every shot asks one more field, \"near\" (the named "
           "subject IS on screen, only the moment / part / angle is off); review redo keeps those soft misses' clips (review/near.json) "
           "and redoes every other miss as on Full; the 2nd look of every changed shot is ONE batch, one agent (Full too since "
           "2026-11-28: one reviewer per 40 shots); everything else as on "
           "Full (plan, graphics + quota, mapping, fetch, hardmiss / cards, render, QC, sound, the stop rule); the final report names "
           "the near shots in one plain line (\"close, not exact: shots 12, 47\").")


def _fast_facts(slug, j, root=None):
    """a Faster video's facts under its EFFORT line: the member's rules asking for exact footage, the near shots kept so far"""
    out = []
    ex = exact_rule(rules_of(j))
    if ex:
        out.append(f"  The member's RULES ask for exact footage (\"{ex}\"): the near misses are redone too - review redo does it by "
                   "itself.")
    n = near_ids(slug, root)
    if n:
        out.append(f"  Near shots kept so far: {', '.join(map(str, n))}.")
    return out


def video_block(slug, j, root=None):
    """the EFFORT block `app.status show` prints for a Style catalog request ("" for one that has no choice yet - another desk,
    Autopilot, the Script Reaper): the member's choice, else the brain's decision with its why (2026-12-01: never a question) - and
    the member's override command"""
    if not video_scope(j):
        return ""
    v, o = saved(j), (j.get("options") or {}) if isinstance(j.get("options"), dict) else {}
    niche = bool(o.get("niche_refs") or o.get("niche_style")) and not (o.get("niche_style") and o.get("style") == o.get("niche_style"))
    nm = ("  NICHE MATCH: its tuning reap ALWAYS runs on Full effort, whatever this video's effort (the tuned style is saved and reused "
          "for every later video) - only this video's edit follows this choice.") if niche else ""
    # ONE line for whichever runs (DECISIONS E: a saved choice = one line saying which runs and what it changes, no question); the
    # commands print their own Faster lines (split deals the one batch, redo keeps the near clips and prints the 2nd look --agents 1),
    # the make-video skill's "Effort: Full vs Faster" has the rest. The lines after it are this request's facts, not steps
    if v == FULL:
        ls = [f"EFFORT: FULL - the member chose \"Full effort (recommended)\" on the page: the make-video skill exactly as written, "
              f"nothing lighter (every miss redone, the 2nd look with its usual agents). Faster only on the member's own words: "
              f"python -m studio.effort {slug} fast"]
    elif v == FAST:
        ls = ["EFFORT: FASTER - the member chose \"Faster\" (a bit quicker, lighter on their Claude plan) - " + _FASTER]
        ls += _fast_facts(slug, j, root)
    else:                                                         # (2026-12-01) no choice saved: THE BRAIN decides - never asked;
        b = decision(slug, root, job=j)                           #  nothing is recorded here (the review records it when it starts)
        tail = (f" Never ask the member and never change it yourself - their own word wins: python -m studio.effort {slug} "
                f"full|fast")
        if b["effort"] == FAST:
            ls = [f"EFFORT: FASTER - decided by itself (the member never chose; studio/brain.py): {b['why']} - " + _FASTER + tail]
            ls += _fast_facts(slug, j, root)
        else:
            ls = [f"EFFORT: FULL - decided by itself (the member never chose; studio/brain.py): {b['why']} - the make-video skill "
                  f"exactly as written, nothing lighter; it turns Faster by itself only when this video's footage step runs slow or "
                  f"is blocked (the review reads it when each of its steps starts)." + tail]
    if nm:
        ls.append(nm)
    lg = ledger_lines(slug, root)
    return f"{BAR}\n" + "\n".join(ls + lg) + f"\n{BAR}"


def reap_block(r):
    """the EFFORT block `app.reaper show` prints right after the PRECISION PROTOCOL ("" for a look with its own flow, the GTA 6
    Farm's and the Podcast Reaper card's reaps - Full, no choice yet)"""
    if not reap_scope(r):
        return ""
    sid, v = r.get("id") or "<id>", saved(r)
    if is_niche(r):
        ls = ["EFFORT: FULL - a NICHE MATCH reap ALWAYS runs on Full effort, whatever the video's effort: the tuned style is saved under "
              "the member's styles and every later video uses it. The PRECISION PROTOCOL above exactly as written."]
    elif v == FULL:
        ls = [f"EFFORT: FULL - the member chose \"Full effort (recommended)\": the PRECISION PROTOCOL above exactly as written. Faster "
              f"only on the member's own words: python -m studio.effort {sid} fast"]
    elif v == FAST:
        # (2026-11-15 review 2: it said "tell the member at the end which devices are CLOSE" - step 6 forbids that list)
        ls = [f"EFFORT: FASTER - the member chose \"Faster\" (a lighter reap, ready sooner): the PRECISION PROTOCOL above is the Faster "
              "one, its changes marked FASTER (2 videos studied shot by shot, one compare round); pick / fetch / analyze, the two "
              "sightings + measured numbers of every device, MATCH.md and done's checks stay; a device still OFF = CLOSE - why (never "
              "removed), and the member message adds ONE plain line that the graphics kept CLOSE get a second compare on Full effort - "
              f"never a list of them. Full after all, on their words: python -m studio.effort {sid} full (it prints the next step)."]
    else:
        ls = ["EFFORT: NOT CHOSEN (a request made in chat, or saved before this update) - Full effort until the member answers.",
              "  ASK THE MEMBER - one short line, before you start: \"Full effort (recommended - the full checks, like always) or Faster "
              "(fewer checks: a bit quicker, uses less of your Claude plan)?\"",
              f"  Their answer -> python -m studio.effort {sid} full|fast. No answer / unsure = Full: python -m studio.effort {sid} full "
              "(saved: never ask twice)."]
    return f"{BAR}\n" + "\n".join(ls) + f"\n{BAR}"


def block(j, slug=None, root=None):
    """the EFFORT block of a job.json (a video: video_block - give its slug) or of a Video Reaper request.json (reap_block)"""
    is_reap = isinstance(j, dict) and ("files" in j and "niche" in j and "slug" not in j)
    return reap_block(j) if is_reap else video_block(slug or (j or {}).get("slug") or "<slug>", j, root)


# ------------------------------------------------------------------ the ledger: what each effort costs, measured
_LOCK = threading.Lock()
_START = {"split", "start", "prompt", "brief", "gaps"}
_END = {"merge", "done", "apply"}
TOK = ("tokens", "tok_in", "tok_read", "tok_write", "tok_out")  # a headless run's tokens (studio/headless.py: its "tokens" event)
_SUM = ("agents", "shots", "near", "new", "kept", "cards") + TOK + ("tok_runs", "tok_unread")   # summed over a step's events
#                                                                (agents: its start events only)
_LAST = ("misses", "hard", "marked_near")                      # a merge's own counts: the LAST merge of a step / part counts - a merge
#                                                                run again after a NOT DONE batch never counts its misses twice


def _edit(slug, root, fn):
    """one change of projects/<slug>/effort.json under the lock: fn(L) edits the dict in place; written through a tmp file of its
    own. Nothing when the project is not there"""
    d = _pdir(slug, root)
    if not slug or not os.path.isdir(d):
        return
    p = os.path.join(d, LEDGER)
    with _LOCK:
        L = _j(p)
        L = L if isinstance(L, dict) else {}
        fn(L, d)
        tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(L, fh, indent=1)
            for k in range(5):                                # Windows: a reader holding it open blocks the rename briefly
                try:
                    os.replace(tmp, p)
                    break
                except PermissionError:
                    time.sleep(0.05 * (k + 1))
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)


def ledger(slug, step, root=None, **kw):
    """append one event to projects/<slug>/effort.json: {"step", "do", "at", ...} (agents = the agent runs it starts) and the effort
    in use. Best-effort: anything that fails is ignored - it never stops a step (Full's commands write it too)"""
    def add(L, d):
        ev = L.get("events") if isinstance(L.get("events"), list) else []
        e = {"step": step, "at": round(time.time(), 1), "effort": eff}             # (each event: a switch mid-video stays visible)
        e.update({k: v for k, v in kw.items() if v not in (None, "", [])})
        ev.append(e)
        L.update(v=1, effort=eff, events=ev[-800:])
    try:
        d0 = _pdir(slug, root)
        if not slug or not os.path.isdir(d0):
            return
        eff = for_project(slug, d0, record=False, last=True)      # (before the lock - brain_put takes it too: the brain's
        _edit(slug, root, add)                                    #  record is read here, never written)
        from studio import timetable as TT                        # (video-time item 13) the video's time table reads this ledger for
        TT.tick(slug, d0, write=kw.get("do") in _END)              # the agent steps' times: the PC's awake clock beside the event (a
        #                                                           step the PC slept through is told so), the table written again
        #                                                           when a step ended
    except Exception:                                             # noqa: BLE001 - the ledger never stops a step
        pass


def totals(slug, root=None):
    """the ledger summed per step -> {"effort", "steps": {step: {"agents", "minutes", "runs", ...}}, "agents", "span"} or None (no
    ledger). A step's minutes = from its start event (split / start / prompt / brief / gaps) to its end (merge / done / apply), part
    by part; one sound designer has no merge: its span ends at the gaps step. "span" = minutes from the ledger's first step event
    to its last (the clock of the steps it saw - the plan and the first fetch write none; the chat's own start / done and a
    headless run's token count are no step: the chat's clock is its own "chat" minutes - a project copied after its footage for
    a Full / Faster comparison carries the chat's start, and the span stays the steps' own)"""
    L = _j(os.path.join(_pdir(slug, root), LEDGER))
    if not isinstance(L, dict) or not isinstance(L.get("events"), list):
        return None
    steps, open_, last, ats = {}, {}, {}, []
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    for e in L["events"]:
        if not isinstance(e, dict) or not e.get("step"):
            continue
        st, do, part = e["step"], e.get("do"), e.get("part") or ""
        s = steps.setdefault(st, {"agents": 0, "minutes": 0.0, "runs": 0})
        try:
            at = float(e.get("at") or 0)
        except (TypeError, ValueError):
            continue
        if at > 0 and st != "chat" and do != "tokens":
            ats.append(at)
        for k in _SUM:
            if num(e.get(k)):
                s[k] = s.get(k, 0) + e[k] if k != "agents" or do in _START else s.get(k, 0)
        for k in _LAST:
            if num(e.get(k)):
                last[(st, part, k)] = e[k]
        if st == "gaps" and ("sound", part) in open_:             # one designer: its span ends where the gap step starts
            s0 = steps["sound"]
            s0["minutes"] += max(0.0, at - open_.pop(("sound", part))) / 60
        if do in _START:
            open_[(st, part)] = at
            s["runs"] += 1
        elif do in _END and (st, part) in open_:
            s["minutes"] += max(0.0, at - open_.pop((st, part))) / 60
    for (st, _part, k), v in last.items():                        # (each part's last merge, summed over the parts)
        steps[st][k] = steps[st].get(k, 0) + v
    for s in steps.values():
        s["minutes"] = round(s["minutes"], 1)
    ch = L.get("chat") if isinstance(L.get("chat"), dict) else None
    return {"effort": L.get("effort") or FULL, "steps": steps, "agents": sum(int(s.get("agents") or 0) for s in steps.values()),
            "span": round((max(ats) - min(ats)) / 60, 1) if ats else 0.0,
            "tokens": sum(int(s.get("tokens") or 0) for s in steps.values()), "chat": ch}


ORDER = ["chat", "start", "transcribe", "plan", "footage", "review", "linecheck", "redo", "look2", "cards", "build", "render", "qc",
         "sound", "gaps", "assembly"]                              # (the ledger's lines in the video's order)


NO_LINE = ("chat",)                                                # (the chat's own start / done: a line once it has its minutes)


def _k(n):
    """a token count in a few characters: 950, 12.3k, 4.56M"""
    n = int(n or 0)
    return f"{n / 1e6:.2f}M" if n >= 1e6 else f"{n / 1e3:.1f}k" if n >= 1e4 else f"{n:,}"


def ledger_lines(slug, root=None):
    """the ledger's totals in a few console lines ([] when there is none yet)"""
    T = totals(slug, root)
    if not T or not (T["steps"] or T.get("chat")):
        return []
    ch = T.get("chat") or {}
    cs = ch.get("steps") if isinstance(ch.get("steps"), dict) else {}
    ls = [f"  LEDGER (projects/{slug}/{LEDGER} - measured on this run): effort {T['effort'].upper()}, {T['agents']} agent run(s) in all"
          + (f", {_k(T['tokens'])} tokens in the studio's own Claude runs" if T.get("tokens") else "")]
    if ch:
        ls.append(f"  CHAT (Claude Code's own record, app.status start -> done): {ch.get('calls', 0)} call(s), {_k(ch.get('tokens'))} "
                  f"tokens" + (f"; its sub-agents {ch.get('side_calls', 0)} call(s), {_k(ch.get('side_tokens'))} tokens"
                               if ch.get("side_calls") else "") + " - every chat of this studio folder counts in that time (a "
                  "second chat open then, the night shift's own run)")
    head = len(ls)
    for st in sorted(set(T["steps"]) | set(cs), key=lambda x: (ORDER.index(x) if x in ORDER else 99, x)):
        s, c = T["steps"].get(st) or {}, cs.get(st) or {}
        bits = [f"{s['agents']} agent run(s)" if s.get("agents") else "", f"{s['shots']} shot(s)" if s.get("shots") else "",
                f"{s['near']} near kept" if s.get("near") else "", f"{s['minutes']:g} min" if s.get("minutes") else "",
                f"{_k(s.get('tokens'))} tokens ({s.get('tok_runs', 0)} run(s))" if s.get("tok_runs") else "",
                f"{s['tok_unread']} run(s) reported no count" if s.get("tok_unread") else "",
                f"chat {c.get('calls', 0)} call(s) {_k(c.get('tokens'))} tokens" if c.get("calls") else "",
                f"sub-agents {c.get('side_calls', 0)} call(s) {_k(c.get('side_tokens'))} tokens" if c.get("side_calls") else ""]
        if any(bits) or (st in T["steps"] and st not in NO_LINE):
            ls.append(f"    {st:<10} " + ", ".join(b for b in bits if b))
    return ls if len(ls) > head or ch else []                      # (only the chat's own start so far: nothing to say yet)


# what `report` puts side by side, step by step (a metric no column has is left out): the counts Rona's 2-video test compares
_REPORT = (("plan", ("tokens", "tok_runs")),
           ("review", ("agents", "shots", "misses", "hard", "marked_near", "minutes", "tokens", "tok_runs")),
           ("redo", ("shots", "near", "new", "kept", "cards", "minutes")),
           ("look2", ("agents", "shots", "misses", "hard", "minutes", "tokens", "tok_runs")),
           ("cards", ("agents", "shots", "minutes", "tokens")),
           ("sound", ("agents", "minutes")), ("gaps", ("agents", "minutes")), ("assembly", ("minutes",)), ("chat", ("minutes",)))


def _num(v):
    """a report cell: a whole count in full (a token count has more digits than :g keeps), minutes as :g"""
    return str(v) if isinstance(v, int) and not isinstance(v, bool) else f"{v:g}"


def report(slugs):
    """python -m studio.effort report <slug> [<slug> ...]: the projects' ledgers side by side - what each effort cost on this PC.
    Made for Rona's test (2026-11-12): one voice-over, plan + fetch ONCE, the project copied into a Full one and a Faster one from
    the review step on -> the clock (each step's start -> end, and the ledger's whole span), the agent runs (Claude usage), the
    misses, the near shots kept. A project with no ledger (its steps ran before the ledger existed) shows '-'."""
    cols = []
    for s in slugs:
        d = _pdir(s)
        if not os.path.isdir(d):
            sys.exit(f"no project {s!r} (python -m app.status list)")
        T = totals(s, d)
        cols.append((s, T, near_ids(s, d), (T or {}).get("effort") or for_project(s, d, record=False)))
    rows = [("effort", [e.upper() + ("" if T else " (no ledger)") for _s, T, _n, e in cols]),
            ("clock, ledger span (min)", [f"{T['span']:g}" if T else "-" for _s, T, _n, _e in cols]),
            ("agent runs, all steps", [str(T["agents"]) if T else "-" for _s, T, _n, _e in cols])]
    if any((T or {}).get("tokens") for _s, T, _n, _e in cols):
        rows.append(("tokens, the studio's Claude runs", [_num(T["tokens"]) if T and T.get("tokens") else "-" for _s, T, _n, _e in cols]))
    for st, keys in _REPORT:
        for k in keys:
            vals = [((T or {}).get("steps") or {}).get(st, {}).get(k) for _s, T, _n, _e in cols]
            if any(v for v in vals):
                rows.append((f"{st} {k}", [_num(v) if isinstance(v, (int, float)) and v else "-" for v in vals]))
    chats = [(T or {}).get("chat") or {} for _s, T, _n, _e in cols]
    for k, lab in (("calls", "chat calls"), ("tokens", "chat tokens"), ("side_calls", "chat sub-agent calls"),
                   ("side_tokens", "chat sub-agent tokens")):
        if any(c.get(k) for c in chats):
            rows.append((lab, [_num(c[k]) if c.get(k) else "-" for c in chats]))
    for st in sorted({s for c in chats for s in (c.get("steps") or {})}, key=lambda x: (ORDER.index(x) if x in ORDER else 99, x)):
        vals = [((c.get("steps") or {}).get(st) or {}).get("tokens") for c in chats]
        if any(vals):
            rows.append((f"{st} chat tokens", [_num(v) if v else "-" for v in vals]))
    rows.append(("near shots kept now", [f"{len(n)}" + (f" ({','.join(map(str, n[:10]))}{',...' if len(n) > 10 else ''})" if n else "")
                                         for _s, _T, n, _e in cols]))
    w0 = max(len(r[0]) for r in rows) + 2
    ws = [max(len(s), *(len(r[1][i]) for r in rows)) + 2 for i, (s, *_x) in enumerate(cols)]
    print("EFFORT REPORT - the ledgers (projects/<slug>/effort.json) side by side; minutes = each step's start -> end on the clock")
    print((" " * w0 + "".join(s.ljust(w) for (s, *_x), w in zip(cols, ws))).rstrip())
    for lab, vals in rows:
        print((lab.ljust(w0) + "".join(v.ljust(w) for v, w in zip(vals, ws))).rstrip())
    print("(agent runs = the Claude usage the steps started - the console's own work is not in it; tokens = the studio's own "
          "headless Claude runs; chat = Claude Code's own record of the studio folder's chats from app.status start to done - "
          "every chat there in that time - where it can be read; the QC of each video: the make-video skill's Final QC on both)")


# ------------------------------------------------------------------ the chat's own count (Claude Code's record of its sessions)
CHAT_MAX_S = 60                    # reading the record gives up after this long: nothing written - never a half count
CHAT_DONE_S = 15                   # ... and `app.status done` after this long (a delivery never waits a minute for a count; measured
#                                    2026-12-02 on the builder PC's own record: 218 MB written in 2 days = 0.8 s, 4.6 GB in 20 days =
#                                    13.5 s) - `python -m studio.effort chat <slug>` counts it with the full CHAT_MAX_S
CHAT_SKIP = ("chat", "assembly")   # ledger steps that are no step of the chat's own (its time; the whole assembly line)


def claude_home():
    """Claude Code's own folder: CLAUDE_CONFIG_DIR, else ~/.claude"""
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def sessions_dir(folder=None):
    """the folder where Claude Code keeps its records of the chats opened in `folder` (the studio's by default): projects/<that
    path with every character that is no letter or digit as '-'> (Windows: the drive letter's case may differ) - None if none"""
    base = os.path.join(claude_home(), "projects")
    want = re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(folder or ROOT))
    if os.path.isdir(os.path.join(base, want)):
        return os.path.join(base, want)
    with contextlib.suppress(OSError):
        for n in os.listdir(base):
            if n.lower() == want.lower() and os.path.isdir(os.path.join(base, n)):
                return os.path.join(base, n)
    return None


def _ts(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return None


def _long(p):
    """a path Windows opens and lists past 260 characters too (a sub-agent's record sits deep: a walk from a plain path skips
    those folders without a word)"""
    return "\\\\?\\" + os.path.abspath(p) if os.name == "nt" and not p.startswith("\\\\?\\") else p


def chat_calls(windows, folder=None, max_s=CHAT_MAX_S):
    """every Claude call of the chats in the studio folder inside `windows` ([(t0, t1)]) -> [(at, {"tok_in", "tok_read",
    "tok_write", "tok_out", "tokens"}, sub-agent?)], or None: no record to read / reading took longer than max_s. Only each call's
    time, its token counts and whether a sub-agent made it are read - never a word of the chat. A call is written once per
    content block: counted once (its message id). Every chat of the folder in that time counts - a second chat open then, the
    night shift's own run (its `claude -p` keeps a record too): the record does not say which chat made the video"""
    d = sessions_dir(folder)
    if not d or not windows:
        return None
    lo, t_start, seen, n = min(a for a, _b in windows), time.perf_counter(), {}, 0
    for top, _dirs, files in os.walk(_long(d)):
        for fn in files:
            if not fn.endswith(".jsonl"):
                continue
            p = os.path.join(top, fn)
            try:
                if os.path.getmtime(p) < lo:
                    continue                                      # (last written before the video's time: none of its calls)
                fh = open(p, "rb")                                # (bytes: only a call's own line is ever decoded)
            except OSError:
                continue
            with fh:
                for ln in fh:
                    n += 1
                    if not n % 2000 and time.perf_counter() - t_start >= max_s:   # (>=, a fine clock: max_s=0 gives up at
                        return None                                               #  once - time.time() moves in 15 ms steps)
                    if b'"assistant"' not in ln or b'"usage"' not in ln:
                        continue
                    try:
                        r = json.loads(ln.decode("utf-8", "replace"))
                    except ValueError:
                        continue
                    m = r.get("message") if isinstance(r, dict) else None
                    if r.get("type") != "assistant" or not isinstance(m, dict) or not isinstance(m.get("usage"), dict):
                        continue
                    at = _ts(r.get("timestamp"))
                    if at is None or not any(a <= at <= b for a, b in windows):
                        continue
                    u = m["usage"]
                    num = lambda v: int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else 0   # noqa: E731
                    c = {"tok_in": num(u.get("input_tokens")), "tok_read": num(u.get("cache_read_input_tokens")),
                         "tok_write": num(u.get("cache_creation_input_tokens")), "tok_out": num(u.get("output_tokens"))}
                    c["tokens"] = sum(c.values())
                    seen[m.get("id") or r.get("requestId") or r.get("uuid") or f"{p}:{n}"] = (at, c, bool(r.get("isSidechain")))
    return sorted(seen.values(), key=lambda x: x[0])


def chat_windows(L, now=None):
    """the chat's time on the video from the ledger's "chat" events: each `app.status start` to the next `done` (a start while
    one is open keeps the first; still open = to now) -> [(t0, t1)]"""
    out, t0 = [], None
    for e in (L or {}).get("events") or []:
        if not isinstance(e, dict) or e.get("step") != "chat" or not isinstance(e.get("at"), (int, float)):
            continue
        if e.get("do") == "start" and t0 is None:
            t0 = float(e["at"])
        elif e.get("do") == "done" and t0 is not None:
            out.append((t0, float(e["at"])))
            t0 = None
    if t0 is not None:
        out.append((t0, now or time.time()))
    return out


def step_at(L, trail):
    """-> a function: a moment -> the video's step then. The ledger's own steps (review, redo, look2, cards, sound, gaps) while one
    is open (the latest one started), else the progress trail's step (progress.json: when each step began), else "start" """
    wins, open_ = [], {}
    for e in (L or {}).get("events") or []:
        if not isinstance(e, dict) or e.get("step") in CHAT_SKIP or not isinstance(e.get("at"), (int, float)):
            continue
        key = (e.get("step"), e.get("part") or "")
        if e.get("do") in _START:
            open_.setdefault(key, float(e["at"]))
        elif e.get("do") in _END and key in open_:
            wins.append((open_.pop(key), float(e["at"]), e["step"]))
    tr = sorted((float(t), str(s)) for t, s in (trail or []) if isinstance(t, (int, float)) and s)

    def at(t):
        inside = [w for w in wins if w[0] <= t <= w[1]]
        if inside:
            return max(inside)[2]
        before = [s for t_, s in tr if t_ <= t]
        return before[-1] if before else "start"
    return at


def chat_count(slug, root=None, folder=None, now=None, max_s=CHAT_MAX_S):
    """the chat's own count of this video, step by step -> effort.json "chat" {"at", "windows", "calls", "tokens", tok_*,
    "side_calls", "side_tokens", "steps": {step: {...}}} (also returned), or None: the chat never started it (no `app.status
    start`), or Claude Code's record cannot be read here (not there, or not within max_s seconds - `app.status done` gives it
    CHAT_DONE_S). Best-effort: it never stops a step"""
    try:
        d = _pdir(slug, root)
        L = _j(os.path.join(d, LEDGER))
        wins = chat_windows(L, now)
        calls = chat_calls(wins, folder, max_s) if wins else None
        if calls is None:
            return None
        pr = _j(os.path.join(d, "progress.json"))
        at = step_at(L, (pr or {}).get("trail") if isinstance(pr, dict) else None)
        ch = {"at": round(time.time(), 1), "windows": [[round(a, 1), round(b, 1)] for a, b in wins], "calls": 0, "side_calls": 0,
              "side_tokens": 0, "steps": {}, **{k: 0 for k in TOK}}
        for t, c, side in calls:
            s = ch["steps"].setdefault(at(t), {"calls": 0, "tokens": 0, "side_calls": 0, "side_tokens": 0})
            if side:
                ch["side_calls"] += 1; ch["side_tokens"] += c["tokens"]
                s["side_calls"] += 1; s["side_tokens"] += c["tokens"]
            else:
                ch["calls"] += 1; s["calls"] += 1; s["tokens"] += c["tokens"]
                for k in TOK:
                    ch[k] += c[k]
        _edit(slug, root, lambda L_, _d: L_.update(chat=ch))
        return ch
    except Exception:                                             # noqa: BLE001 - the count never stops a step
        return None


# ------------------------------------------------------------------ the command line
def _save_job(p, j):
    tmp = f"{p}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(j, fh, indent=1)
    for k in range(10):                                           # Windows: a reader holding job.json open blocks the rename briefly
        try:
            os.replace(tmp, p)
            return
        except PermissionError:
            if k == 9:
                raise
            time.sleep(0.05 * (k + 1))


def _find(target):
    """(kind "video" | "reap", path, dict) of a slug / reaper id"""
    for d in (os.path.join("projects", target), os.path.join(ROOT, "projects", target)):
        p = os.path.join(d, "job.json")
        j = _j(p)
        if isinstance(j, dict):
            return "video", p, j
    try:                                                          # (the member's own user_styles/<id> only - never a built-in pack's
        from studio import user_styles as U                       # or an add-on's request.json under library/)
        p = os.path.join(U.DIR, target, "request.json")
        r = _j(p)
        if isinstance(r, dict):
            return "reap", p, r
    except Exception:                                             # noqa: BLE001
        pass
    sys.exit(f"no request {target!r} (a video's slug: python -m app.status list; a Video Reaper id: python -m app.reaper list)")


def show(target):
    kind, p, j = _find(target)
    if kind == "video":
        b = video_block(target, j, os.path.dirname(p))
        print(b or f"{target}: no effort choice on this kind of request yet - it runs Full effort (today's process).")
        if not b:                                                 # (an Autopilot / page video: its ledger - the tokens - all the same)
            for ln in ledger_lines(target, os.path.dirname(p)):
                print(ln)
        nl = near_line(target, os.path.dirname(p))
        if nl:
            print(nl)
    else:
        print(reap_block(j) or f"{target}: no effort choice on this kind of reap yet - it runs Full effort (today's process).")


def chat_cmd(target):
    """python -m studio.effort chat <slug>: the chat's own count again now (app.status done counts it by itself) + the ledger"""
    kind, p, _j0 = _find(target)
    if kind != "video":
        sys.exit(f"{target}: the chat's count is kept for a video (a slug: python -m app.status list)")
    ch = chat_count(target, os.path.dirname(p))
    if ch is None:
        print(f"{target}: no chat count - the chat never started it (python -m app.status start {target}), or Claude Code's own "
              "record of this folder's chats is not on this PC")
    for ln in ledger_lines(target, os.path.dirname(p)):
        print(ln)


def set_(target, v):
    """save the member's choice (ONLY on their own words in chat) and print the block again"""
    if str(v).strip().lower() not in _FAST_WORDS | {"full"}:
        sys.exit("python -m studio.effort <slug | reaper id> full|fast")
    v = value(v)
    kind, p, j = _find(target)
    if kind == "video":
        if not video_scope(j):
            sys.exit(f"{target}: this kind of request has no effort choice yet (another desk, Channel Autopilot, the Script Reaper) - it "
                     "runs Full effort, today's process")
        old = saved(j)
        j.setdefault("options", {})["effort"] = v
        _save_job(p, j)
        print(f"{target}: effort {v.upper()} saved (the member's words){'' if old in (None, v) else f' - was {old}'}; it applies from "
              "the next step (what ran already stays as it is)")
        n = near_ids(target, os.path.dirname(p))
        if v == FULL and n:
            print(f"  the Faster redo kept {len(n)} near shot(s): {','.join(map(str, n))} - to redo them as Full does: python -m "
                  f"studio.review redo {target} {','.join(map(str, n))} --detach, then their 2nd look (review split {target} <the new "
                  f"ids> -> the agents -> merge)")
        print(video_block(target, j, os.path.dirname(p)))
        return
    if is_niche(j):
        sys.exit(f"{target} is a NICHE MATCH reap: it always runs on Full effort (the tuned style is saved and reused for every later "
                 "video) - nothing to set")
    if not reap_scope(j):
        sys.exit(f"{target}: this kind of reap has no effort choice yet (a Head Cast / stickman / 3D look, the GTA 6 Farm's or the "
                 "Podcast Reaper card's) - it runs Full effort, today's process")
    old = saved(j)
    j["options"] = dict(j.get("options") or {}, effort=v)
    from studio import user_styles as U
    U.write(j)
    print(f"{target}: effort {v.upper()} saved (the member's words){'' if old in (None, v) else f' - was {old}'}; it applies from the "
          "next step" + (f" - python -m app.reaper study {target} adds the 3rd video's windows to the study" if v == FULL and old == FAST
                         else ""))
    print(reap_block(j))


def main(a):
    a = [x for x in a if x]
    if a and a[0] == "report":                                   # (before the show / set guess: "report x" is no set)
        if len(a) < 2:
            sys.exit("python -m studio.effort report <slug> [<slug> ...]")
        return report(a[1:])
    if a and a[0] == "chat":                                     # (the same: "chat x" is no set)
        if len(a) != 2:
            sys.exit("python -m studio.effort chat <slug>")
        return chat_cmd(a[1])
    if a and a[0] in ("show", "set"):
        verb, a = a[0], a[1:]
    else:
        verb = "set" if len(a) >= 2 else "show"
    if not a:
        sys.exit(__doc__)
    if verb == "set":
        if len(a) < 2:
            sys.exit("python -m studio.effort set <slug | reaper id> full|fast")
        return set_(a[0], a[1])
    return show(a[0])


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
