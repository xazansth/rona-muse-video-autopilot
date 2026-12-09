# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE BRAIN (2026-12-01): the one place that decides, per video and at the moment each step starts, what runs by itself - and says
each decision in ONE plain line. The owner, word for word: "full edit or light edit should be interswitchable between videos / the
tool should know when to go full during a video and when to go light if there is a slowdown or something blocking the video's process
time / basically all of the useful features should be in an orchestration brain, because at the end of the video they are useful
but behind the scenes we don't see them - we just see good results and faster videos"; and "whatever is useful for the sourcing and
fast video should be automatic". Those words are his yes to the two decisions below. A member's own explicit choice always wins, and
nothing here is ever asked as a question.

EFFORT (studio/effort.py asks it when the member saved no choice - HOME's box left as it was (Full shown, never clicked: it sends
nothing), a request made in chat, one saved before 2026-11-12; never a project with no request at all). Full by default. Faster - it
lightens ONLY the review: the near soft misses keep their clips; the 2nd look is one batch, Full's too since 2026-11-28
(studio/effort.py) - when THIS video's footage step ran slow or was blocked:
  - its first fetch (with the runs that carried it on) worked SLOW_MIN minutes or more AND SLOW_X x the ESTIMATE's footage minutes
    (app.status footage_est, this video's own runs left out of the pace; THE BALANCE's clip top-up left out of its minutes - it
    spends the unused footage budget on purpose, 2026-12-02). No pace measured on this PC yet (an NVIDIA PC before its
    first measured video, or only this video's own runs): never slow from the clock alone - its shots at a minute a shot
    (app.status NO_GPU_MIN, the ESTIMATE's pace without an NVIDIA card) stand in for the ESTIMATE; no shot count known: no time rule;
  - a footage run of it was cut off (any end but "done" - never a first fetch stopped in THE BALANCE's clip top-up, which starts
    only once every shot is done: _in_topup), waited WAIT_MIN minutes or more for the internet or for YouTube (a held-back
    HD, a proxy's login: the journal's "waited" - studio.fetch -, a wait going on now from its start), or YouTube blocked a download
    lane (fetch_run.json lanes_out: blocked / bot / stale) or was skipped for some of its shots (skipped_yt: the lanes', a held-back
    HD's, an old yt-dlp's stand-ins - never the open library's after a search that came back empty or failed, fetch.CUT_SKIP);
  - a long video (LONG_SHOTS shots or more) on a PC with no NVIDIA card and no download proxy.
  The review reads its effort when each of its steps starts (studio.review._fast -> studio.effort.for_project): that IS the switch in
  the middle of a video. Decided once per step and recorded (projects/<slug>/effort.json "brain"): a step decides again only when the
  video's footage facts changed - a footage run started, ended, or worked LIVE_STEP more minutes - so every step of one phase reads the
  same answer; a Faster decision is never taken back by itself (no flapping). The member's `python -m studio.effort <slug> full|fast`
  wins from the next step.

MORE PHOTOS (image-first) - OFF since 2026-12-05 (BY_ITSELF below: more photos on the member's own word only until the image engine
is rebuilt). With it on: the member never chose (options.image_first absent: HOME's tick unticked, no yes, no no), the footage would
take LONG_MIN minutes or more on this PC (app.status footage_est), the style allows it (studio.styles.image_first_ok) and it is no
commentary, GTA 6, no-style or Reaper-composed request (options.compose / composed_style: the composer puts its own style into
options.style BEFORE the plan - that style keeps its measured rhythm): ON by itself. Channel Autopilot's own videos too (2026-12-02, the
owner: "switch it on for autopilot too" - an unattended video on a slow PC gains the most): its page job plans like any request
(app/jobs.py s_plan -> studio.plan_gemini.make_plan -> image_first here), app/jobs.py keeps this record when it saves the job from
memory, and the plan stage's card says it (card_words - the console's planners say the same: studio.plan_gemini card_detail).
Autopilot's setup holds no more-photos choice yet: a video the studio makes (queued / running in the page runner) is decided by
itself - python -m app.status image-first <slug> on|off answers only a request that still waits for the Claude console (an Autopilot
video the console makes, before its plan); check's BRAIN line says which. A 60-second sample takes the
answer of the full request it previews (app.status new --like <full> --sample 60; no full request linked: off), and a full request
whose sample was planned keeps that sample's look (its plan.json) - the look the member approves is the look the full video gets.
The planner asks (studio.plan_gemini.image_first - the planner agents through its prepare) and an ON is recorded in job.json:
options image_first true + image_first_by "brain" + image_first_why. The member's no (python -m app.status image-first <slug> off) is
kept as false and always wins.

NEVER: fewer tries or a smaller budget a shot, the footage matching, the licence. The owner's measured lesson (2026-11-30): 8 -> 4
tries saved 16 of 61 minutes and left 14 shots empty instead of 7 - a time-saver here must keep the shots.

THE BALANCE (2026-12-02; since 2026-12-08 it runs when the mix runs it: the studio's default Auto, a level, or RONA_BALANCE=1 -
with none of them every line and decision is exactly as today).
The owner: "image and visual animation doesn't take time, different from sourcing, so depending on member it can reason to balance
images + other motion animations, clips etc" and "switch it on for autopilot too". The evidence: 7 VidRush videos mapped shot by
shot (research/vidrush_map_1201: pooled by runtime clips 34.6 %, stills 40.7 %, graphics 24.2 %), and this PC's own run - a planned
clip shot costs about 82-92 s with no download proxy, a found photo 4-15 s, a motion graphic 0 s. Read through studio.netproxy._get
like the other PC switches (balance_on: the RONA_NETPROXY_ENV file when the studio runs with one, else .env, then the environment).
  - MEASURE: every footage run records the wall seconds of its planned clip shots (all outcomes), planned photos and screenshots
    and their empties (studio.fetch: fetch_times.jsonl "kinds", per lane - the lanes that ran at once taken out, the run's wait for
    the internet and its clip top-up left out: kind_secs; a first fetch's own shots only, never a redo shot the assembly line hands
    it). c (s a clip shot) and p (s a photo shot) = the median of the member's last KIND_RUNS first fetches per kind (costs) ON
    TODAY'S INTERNET (same_net, 2026-12-02: a run's "proxies" > 0 on a PC with a download proxy saved now, 0 on one without; a line
    without "proxies" counts - the A/B's no-proxy test on this PC, 4 proxies saved, had set c to 62.4 s instead of 35) - p only
    from runs whose planned photos searched photos only (the run's "photo_only": with the switch off a photo that missed spends the
    clip tries, no photo's cost); none left: c = C_SLOW (90 s) with no download proxy, C_PROXY (35 s) with one, p = P_PHOTO (15 s).
    Always recorded (bookkeeping only).
  - THE DECISION (balance - once per video, before the plan; studio.plan_gemini.prepare asks it for Gemini's plan and the planner
    agents): K clip shots = (B - (N - G) x p) / (c - p), clamped to [F, M] (clips_for). N = the planned rows (the voice-over's
    length / the style's shot length - app.status's ESTIMATE), G = the graphic rows (0 before the plan: the post-pass counts the
    real ones), B = the footage budget (Full: max(BUDGET_MIN, BUDGET_PER min a voice minute); Faster: half; the request's own
    options.footage_budget minutes win: app.status new --footage-budget <min>, carried over by --like), M = the style's own clip
    share (its "clip_share" when known, else - a reaped style - what the Video Reaper measured: reaped_share = its non-graphic
    shots x their time on filmed footage; else CEIL - the planner's own 55 %), F = never under FLOOR of the shots (FLOOR_EVENT for
    a named news event / a sport video: its event footage is protected; a clip-led reference - a measured share of 50 % or more,
    clip_led - never under CEIL_CLIPLED and clip-led whatever K is: no Rule 0, no hook rule, runs of RUN_CLIP). The member's own
    more-photos word wins: yes -> F, no -> M (the budget's count: THE LOOK GUARD below adds its clips over a yes's F too). A
    60-second sample takes the clip share of the full request it previews.
    Commentary, GTA 6, stickman, Viet Documentary (hookdoc), a no-style / Reaper-composed request and another desk's request stay
    out (as more photos). Recorded in job.json options.balance {clips, profile, led, why, ...} and said in ONE plain [brain] line
    (under the page runner's 300 characters: "clips on 72 of 265 shots - the hook, action lines and real event footage; photos and
    motion graphics elsewhere - footage about 2 h instead of 5 h 40 on this PC"). It replaces more photos while the switch is on -
    the brain's own more-photos ON is not asked then. Channel Autopilot's videos too (the owner's word): app/jobs.py keeps the
    record through the page runner's save, and the plan card says it ("by itself" only when the brain decided it).
  - THE PLANNER (studio.plan_gemini: the BALANCE block of the prompt + "clip_need" on every shot; plan_agents the same) and the
    DETERMINISTIC post-pass of the plan's repair step (plan_gemini.balance_pass - the planner ignores ratios: a plan came out 90 %
    video against the 55 % asked): K recomputed on the real rows, the top-K rows by clip_need become video (the protected slots
    first: the action / process and real event footage lines THE PLANNER tagged - a line the code read as one only scores -, the
    hook window), the rest a photo (of what its line names; a line that names nothing: its scene - a beat tag) or the style's
    graphic (a card shot with its own-page device - no footage, 0 s). At the image-led end (K under IMAGE_LED x M, never a
    clip-led style): Rule 0 - a number / document / place / list / call-to-action line never searches a clip -, the hook window
    first (about twice the body's share), up to RUN_IMG stills in a row, the clip blocks spread over the body (the [plan] line says
    their rhythm - the references' median is about one every BLOCK_S; not enforced). A clip-led balance: no Rule 0, the number
    stays a tag on its clip. Literal footage stays the house rule. The fetch's every-Nth subject photo is off for such a plan (the
    balance decided its photos - it would take the clip slots, the protected and hook ones too).
    THE LOOK GUARD (2026-12-03, the timed A/B on a 12-minute video: the budget alone left 38 % of the first minute on clips and 10
    stretches over 30 s without one - the switch off: 79 %, 13.5 s at the longest), part of the post-pass with no switch of its
    own, at both ends: clips on HOOK_CLIP of the first HOOK_S' seconds (the best-scored lines first), then no stretch without a
    clip longer than GAP_S seconds of the voice-over (the longest first, one clip in it). It adds clips, up to M: the look wins
    over the budget, so K may rise above it - the plan's record says both ("budget_clips", "guard") and its est_min / why are
    made from the final count ("(N added by the look guard)"). At M the first minute still comes first: a line there takes the
    slot of the weakest clip after it - never a protected one, nor one whose slot would leave a run over the run rule or a
    stretch over GAP_S (K kept; the record's "moved"). A Rule 0 line, a graphic and a screenshot keep their kind: a stretch of
    those alone, or one M stops, stays and is said (the record's "gap_left" / "gap_s", the [plan] line).
  - THE FOOTAGE STEP (studio.fetch, the switch on, a plan the balance made - its "balance" record; one planned before it keeps
    today's path): a planned photo searches PHOTOS only - the subject pool, the exact thing (Commons / Openverse / a web image as
    the fetch already does), a second wording and Commons without its subject filter, a library clip (local: no search, stage
    5.4's names rule) - never the 8 clip tries in that search (a planned photo that missed spent 48-302 s on them). EVERY photo it
    can end with shows its line at the POOL_MIN picture floor (gate.MIN_MATCH) - its first search too (2026-12-02: B2's first
    search took any pick - its line check's hard misses scored 0.000, its ok photos a median 0.158; 0.01 kept 64 of 70 ok photos
    and dropped 50 of 64 hard ones): a refused pick gives way to its source's NEXT result (fetch PHOTO_NEXT a search,
    PHOTO_SHOT_MAX a shot) and, every one refused, the video's own subject (the word most of its searches share: "yacht") in a
    generic search - at the floor too - comes before 'nothing found'. A library clip shown in its place is held to the floor too
    (2026-12-02 review: it is matched by shared words only - B2's keyword matches put business stock on yacht lines). A community
    clip may still come first (up to its TRIES_SHOT window downloads, no search), a clip of its own subject from the member's
    library (FLOOR and the first fetch's checks) before the video's subject. With nothing it ends 'nothing found'
    marked "photo_only", and when it is searched again - the review's redo (the page's AI check, the console's review),
    --retry-missing, the assembly line - it gets its full search, its clip tries too: a shot is never left empty to save time (the
    owner's rule above; a page / Autopilot run has no hard-miss step). Protected clip slots - every video shot - keep the 8 tries
    and every check.
  - THE CLIP TOP-UP (studio.fetch _topup, 2026-12-02 - B2: 50 planned clips gave 32, the longest stretch without a clip went from
    the plan's 37 s to 139 s, and the run ended 49 minutes under its 129-minute budget): at the end of a balanced FIRST fetch only
    (never a redo, --retry-missing / --retry-skipped, the assembly line, a stopped run, a 60-second sample - its budget is
    BUDGET_MIN for one minute of voice - nor once the review has dealt a round: review/rounds.json, split.json or misses.json,
    the builder's review 2026-12-02), while this video's first-fetch working time is under its footage budget (job.json
    options.balance "budget"), the stretches with no clip longer than TOPUP_S (45 s) -
    longest first - get one clip try per 45 s of their length, on the planned PHOTO rows nearest evenly spaced points inside them
    (never a screenshot, a graphic / template row - plan.json read again: a device the graphics merge put there meanwhile -, a
    named thing with no film of its own, a Rule-0 line at the image-led end): the row's planned clip words (queries_planned), its
    8 tries and every check of the search; a clip replaces the photo only when it shows the line at least as well (gate.soft_worse,
    both scored for the try's words - 2026-12-02 review), sources.json then plan.json (kind "video"); a try that finds none keeps
    it. Round after round (the review: B2's 139-s stretch kept 48.7 s even if its three tries all found a clip): a stretch still
    over 45 s - a miss's, or one its clips cut down to more - gets its next try on a row not tried yet. It stops as soon as the
    next try would pass the budget (its tries' measured seconds, else the run's seconds a planned clip shot, else c) or no such
    row is left; each try is written in plan.json "balance" "topup" before it runs (a run stopped in the middle carries on with
    the rows not tried - until the review deals a round -, never twice), the run's line keeps its own "topup" {n, s, got} -
    never in "kinds", never a shot's pace (app.status), never a slow video (studio.suggest); FOOTAGE SOURCES says its minutes
    apart.
  - THE ESTIMATE (app.status footage_est: the ESTIMATE line, BEFORE YOU PLAN, the brain's own input): N_clip x c + N_photo x p
    (graphics 0) while the switch is on - the plan's own kinds once it exists. Before the plan it is the budget's K alone: THE
    LOOK GUARD's clips are not in it yet (the A/B's plan: 27 -> 39 clips, 73 -> 88 min).
  - THE TIMED A/B before it ships (the owner's rule: a time-saver ships only after a timed run shows minutes AND empty shots): the
    line RONA_BALANCE=1 goes into the env file the studio reads (the make-video skill says how), the same voice-over planned and
    fetched both ways. Say which end each run exercises (plan.json "balance" "led", the [brain] line's "image-led" / "clip-led"):
    B = max(60 min, 6 min a voice minute) gives a short slice twice its per-minute budget - it lands at the clip-led cap unless it
    runs at the full video's ratio (app.status new --footage-budget <6 x its minutes>, --like carries it); python -m studio.brain
    balance <B> before arm B's plan (its c and p). Compare the footage minutes (FOOTAGE SOURCES - the redo's too), the shots with
    nothing found (the [photo only] misses apart), the photos' match scores (python -m studio.gate lines <slug> for both arms ->
    gate_scores.json: the planned photos' rows - lines that name a thing and lines that do not apart), the planner-tagged count and
    the clip-block rhythm (the [plan] line), the render minutes and a look at every sheet. The full 22-min run decides.

  python -m studio.brain <slug>      what is on by itself for this video now, and why (app.status check prints the same BRAIN line -
                                     a Channel Autopilot video's too: its more photos)
  python -m studio.brain balance [<slug>]   THE BALANCE: this PC's c and p (measured or the defaults) and, for a video, its decision
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import datetime, glob, json, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FULL, FAST = "full", "fast"
SLOW_MIN = 60.0              # minutes: a first fetch that worked less is never slow ...
SLOW_X = 1.5                 # ... and one that worked this many times the ESTIMATE's footage minutes or more is
WAIT_MIN = 10.0              # minutes a footage step waited for the internet / for YouTube: blocked
LONG_SHOTS = 150             # a long video - on a PC with no NVIDIA card and no download proxy: Faster
BY_ITSELF = False            # (2026-12-05) more photos by itself for a long video (image_first, since 2026-12-01): OFF - the owner after
#                              the test video: "the clips and photo release etc balance feature member should choose to turn it on by
#                              themselve since rnow its basic". The member's own word, the mix, a planned sample's look and a decision
#                              recorded before still count; True = the 2026-12-01 rule back (the image engine rebuilt first).
#                              (2026-12-08) stays off with the auto default: the automatic mix sets the photos; where the mix is "today"
#                              (the kill switch, RONA_BALANCE=0, the member's word, a request made before Auto) videos stay as before
LIVE_STEP = 10.0             # working minutes of a footage run that goes on: the next step decides again (the assembly line's parts)
BLOCKED = ("blocked", "bot", "stale")                 # a download lane YouTube set aside (studio.fetch lanes_out "why")
TIMES_FILE, RUN_FILE = "fetch_times.jsonl", "fetch_run.json"   # (studio.fetch: one line a run / the last run's heartbeat)
# THE BALANCE (the module text) - every number from research/vidrush_map_1201 (its checker's corrections where they disagree)
SWITCH = "RONA_BALANCE"       # the one switch (balance_on): OFF unless 1 / true / yes / on
C_SLOW = 90.0                # s a planned clip shot (all outcomes) until measured: no download proxy (this PC measured 82-92 s)
C_PROXY = 35.0               # ... with download proxies (the 11-17 test: 0.51 min a shot on 4 proxies)
P_PHOTO = 15.0               # s a planned photo shot until measured (a found photo: 4-15 s)
KIND_RUNS = 5                # the member's last first fetches whose per-kind seconds make c and p (their median)
KIND_MIN = {"clip": 8, "photo": 3}   # shots of a kind a run must have done before its seconds count
FLOOR, FLOOR_EVENT = 0.15, 0.20      # F: never under 15 % of the shots; a named news event / a sport video: 20 % (the one news-event
#                                      reference, the Learjet crash video: 19.5 % of its rows are clips, 16 % of its time)
CEIL, CEIL_CLIPLED = 0.55, 0.50      # M: the planner's own "about 55 % video"; a clip-led reference never under 50 %
BUDGET_MIN, BUDGET_PER = 60.0, 6.0   # B (Full): max(60 min, 6 min a voice minute) - Faster: half
HOOK_S = 60.0                # the hook window (the first minute)
HOOK_CLIP = 0.70             # THE LOOK GUARD: clips on at least this share of the hook window's seconds (the switch off: 79 %)
GAP_S = 30.0                 # THE LOOK GUARD: no stretch without a clip longer than this (seconds of the voice-over)
RUN_IMG, RUN_CLIP = 8, 3     # non-clip rows in a row: the image-led end (the references run 8-15) / otherwise
BLOCK_S = 25.0               # a clip block about every 25 s at the image-led end (the references' median)
IMAGE_LED = 0.75             # K under this share of M = the image-led end (Rule 0, the hook rule, runs of RUN_IMG)
NEEDS = ("hook", "action", "event_footage_exists", "named_no_footage", "stat", "document", "place", "list", "explanation",
         "transition", "section_start", "cta")   # a planned line's clip_need (studio.plan_gemini BALANCE block)
RULE0 = ("stat", "document", "place", "list", "cta")   # the image-led end: never a clip (a photo / screenshot / the style's graphic)
PROTECT = ("action", "event_footage_exists")           # protected clip slots (with the hook window's): kept first, never demoted


def _print(msg):
    print(msg, flush=True)


def _j(path):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _dir(slug, root=None):
    """a project's folder, studio.effort's way: root, else projects/<slug> of the folder this runs in, else the repo's"""
    from studio import effort as EF
    return EF._pdir(slug, root)


def _opts(j):
    o = j.get("options") if isinstance(j, dict) else None
    return o if isinstance(o, dict) else {}


def _dur(minutes):
    from studio import footage as FP
    return FP.dur(minutes)


def _hm(minutes):
    from app import status as STA
    return STA._hm(minutes)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


# ---------------------------------------------------------------- this PC
def _proxy():
    """a download proxy saved on this PC (studio.netproxy's lanes - no network); cannot tell = yes (never the long-video rule then)"""
    try:
        from studio import netproxy
        return any(isinstance(ln, dict) and ln.get("proxy") for ln in netproxy.lanes())
    except Exception:                                     # noqa: BLE001
        return True


def _nvidia():
    """an NVIDIA card in this PC (app.status's own check, which the ESTIMATE uses); cannot tell = yes"""
    try:
        from app import status as STA
        return bool(STA._nvidia())
    except Exception:                                     # noqa: BLE001
        return True


def _estimate(slug, j):
    """the ESTIMATE's footage for this video on this PC (app.status footage_est: its voice-over / the style's shot length x this PC's
    pace), this video's OWN runs left out of the pace -> (shots, minutes | None)"""
    try:
        from app import status as STA
        shots, mins = STA.footage_est(slug, j if isinstance(j, dict) else {}, skip=(slug,))
        return int(shots or 0), (float(mins) if mins is not None else None)
    except Exception:                                     # noqa: BLE001 - no estimate: the rules that need none still hold
        return 0, None


def _no_gpu_min():
    """the ESTIMATE's minutes a shot on a PC with nothing measured and no NVIDIA card (app.status NO_GPU_MIN) - the stand-in pace
    when this PC has no measured one (2026-12-01 review: a long first video is never slow from the clock alone)"""
    try:
        from app import status as STA
        return float(STA.NO_GPU_MIN)
    except Exception:                                     # noqa: BLE001
        return 1.0


def _plan_shots(d):
    p = _j(os.path.join(d, "plan.json"))
    sh = p.get("shots") if isinstance(p, dict) else None
    return len(sh) if isinstance(sh, list) else 0


# ---------------------------------------------------------------- this video's footage runs
def _rows(d):
    out = []
    try:
        with open(os.path.join(d, TIMES_FILE), encoding="utf-8") as fh:
            for ln in fh:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    out.append(r)
    except OSError:
        pass
    return out


def _run(d):
    r = _j(os.path.join(d, RUN_FILE))
    return r if isinstance(r, dict) else {}


def _alive(pid):
    try:
        from studio import joblock
        return bool(pid) and bool(joblock._alive(int(pid)))
    except Exception:                                     # noqa: BLE001
        return False


def _secs(r):
    """a run's WORKING seconds (its own count; a run from before it: its end minus its start) - None when it has none"""
    act = r.get("active")
    if _num(act) and act > 0:
        return float(act)
    try:
        s = float(r.get("ended") or 0) - float(r.get("started") or 0)
    except (TypeError, ValueError):
        return None
    return s if 0 < s < 30 * 86400 else None


def _runs(d):
    """this video's footage runs, oldest first: fetch_times.jsonl's lines + fetch_run.json's run while it has no line yet ("live":
    its process runs now; else it was cut off and no run came after it)"""
    rows, run = _rows(d), _run(d)
    if run.get("started") is not None and not any(r.get("started") == run.get("started") for r in rows):
        x = dict(run)
        if not x.get("ended"):
            if _alive(x.get("pid")):
                x["live"] = True
            else:
                x["how"] = "cut off - no end written"
        rows = rows + [x]
    return rows


def _topup_s(r):
    """the working seconds THE BALANCE's clip top-up spent in this run (its own "topup" field - studio.fetch _topup), 0 without one"""
    s = (r.get("topup") or {}).get("s") if isinstance(r, dict) and isinstance(r.get("topup"), dict) else None
    return float(s) if _num(s) and s > 0 else 0.0


def _in_topup(r):
    """(2026-12-02 review) a first fetch that was stopped in THE BALANCE's clip top-up (its "topup" field - studio.fetch _topup
    starts only after every shot is done): what was cut off was the unused budget it spent on purpose - no slowdown, no block"""
    return isinstance(r, dict) and str(r.get("what") or "fetch") == "fetch" and isinstance(r.get("topup"), dict)


def _basis(runs):
    """this video's footage facts in one string: a new run, a run that ended, or LIVE_STEP more working minutes of the run that goes
    on change it - a step decides again only then"""
    if not runs:
        return "0"
    last = runs[-1]
    live = int((_secs(last) or 0) / 60.0 // LIVE_STEP) if last.get("live") else "-"
    return f"{len(runs)}|{last.get('started')}|{last.get('how') or ''}|{live}"


def _since_min(hhmm, now):
    """minutes since a wait's "HH:MM" start (the journal's net_down / login_wait / fmt_wait), at the run's last heartbeat"""
    try:
        h, m = (int(x) for x in str(hhmm).split(":")[:2])
        t = datetime.datetime.fromtimestamp(now).replace(hour=h, minute=m, second=0, microsecond=0).timestamp()
        if t > now + 60:
            t -= 86400
        return max(0.0, (now - t) / 60.0)
    except (TypeError, ValueError, OverflowError, OSError):
        return 0.0


def _waited(runs):
    """the working minutes this video's footage runs waited -> {"net": for the internet, "yt": for YouTube (a held-back HD, a proxy's
    login)}: the journal's "waited" seconds; a wait going on now in a journal without them: from its start"""
    w = {"net": 0.0, "yt": 0.0}
    for r in runs:
        x = r.get("waited") if isinstance(r.get("waited"), dict) else {}
        for k in w:
            if _num(x.get(k)) and x[k] > 0:
                w[k] += x[k] / 60.0
    last = runs[-1] if runs else {}
    if last.get("live"):
        now = float(last.get("beat") or time.time())
        x = last.get("waited") if isinstance(last.get("waited"), dict) else {}
        if last.get("net_down") and not x.get("net"):
            w["net"] = max(w["net"], _since_min(last["net_down"], now))
        for k in ("login_wait", "fmt_wait"):
            v = last.get(k)
            if isinstance(v, dict) and v.get("since") and not x.get("yt"):
                w["yt"] = max(w["yt"], _since_min(v["since"], now))
    return w


def _how(h):
    h = " ".join(str(h or "").split())
    return h if len(h) <= 70 else h[:67] + "..."


def _cut_why(how):
    """a footage run's end that was not "done", in plain words"""
    h = str(how or "")
    if h.startswith("cut off"):
        return "a footage run of this video was cut off (its process ended with no end written)"
    if h.startswith("stopped"):
        return f"a footage run of this video was {_how(h)}"
    if h.startswith("error"):
        return f"a footage run of this video ended in an error ({_how(h[5:].lstrip(': '))})"
    return f"a footage run of this video did not finish ({_how(h)})"


# ---------------------------------------------------------------- EFFORT
def _decide(slug, d, j, runs):
    """the brain's effort from this video's footage facts -> ("full" | "fast", its why in plain words)"""
    for r in runs:
        if not r.get("live") and str(r.get("how") or "") not in ("", "done") and not _in_topup(r):
            return FAST, _cut_why(r.get("how"))
    w = _waited(runs)
    if w["net"] >= WAIT_MIN:
        return FAST, f"its footage step waited {_dur(w['net'])} for the internet"
    if w["yt"] >= WAIT_MIN:
        return FAST, f"its footage step waited {_dur(w['yt'])} for YouTube (a held-back HD or a proxy's login)"
    run = _run(d)
    lo = [o for o in run.get("lanes_out") or [] if isinstance(o, dict) and o.get("why") in BLOCKED]
    if lo:
        return FAST, (f"YouTube blocked {len(lo)} of its download lanes" if len(lo) > 1 else "YouTube blocked one of its download lanes")
    sk = run.get("skipped_yt")
    if _num(sk) and sk > 0:
        return FAST, f"YouTube was skipped for {int(sk)} of its shots (they got a stand-in)"
    est = []

    def estimate():
        if not est:
            est.append(_estimate(slug, j))
        return est[0]
    first = [r for r in runs if str(r.get("what") or "fetch") == "fetch"]
    mins = sum(max(0.0, (_secs(r) or 0.0) - _topup_s(r)) for r in first) / 60.0 if first else 0.0   # (2026-12-02: THE
    #                                     BALANCE's clip top-up spends the unused footage budget on purpose - never a slowdown)
    lim = None
    if mins > 0:
        shots, em = estimate()
        bare = not em                                     # (2026-12-01 review) no pace on this PC yet: never slow from the clock
        if bare:                                          #  alone - its shots (the plan's, the ESTIMATE's, the run's own) at a
            shots = (_plan_shots(d) or shots or         #  minute a shot stand in for the ESTIMATE (a 188-shot first fetch of
                     max([int(r["n"]) for r in first if _num(r.get("n")) and r["n"] > 0] or [0]))   # 70 min is no slow one)
            em = shots * _no_gpu_min() if shots else None
        if em:
            lim = max(SLOW_MIN, SLOW_X * em)
            if mins >= lim:
                if SLOW_X * em <= SLOW_MIN:
                    return FAST, f"its first footage run worked {_dur(mins)} - an hour or more"
                if bare:
                    return FAST, (f"its first footage run worked {_dur(mins)} - more than {SLOW_X:g} x the {_dur(em)} its {shots} shots "
                                  f"take at a minute a shot (no pace measured on this PC yet)")
                return FAST, (f"its first footage run worked {_dur(mins)} - more than {SLOW_X:g} x the {_dur(em)} this PC needs for "
                              f"about {shots} shots")
    shots = _plan_shots(d) or estimate()[0]
    if shots >= LONG_SHOTS and not _proxy() and not _nvidia():
        return FAST, f"a long video ({shots} shots) on a PC with no NVIDIA card and no download proxy"
    if mins > 0:
        if lim:
            return FULL, f"nothing slowed it - its footage step worked {_dur(mins)}, under {_dur(lim)}"
        return FULL, (f"nothing slowed it - its footage step worked {_dur(mins)} (no length or pace known to measure it against: never "
                      f"slow from the clock alone)")
    return FULL, "nothing slowed it so far (no footage run yet)"


def effort(slug, root=None, job=None, record=False, say=None, last=False):
    """the brain's effort for a video whose member saved no choice (studio.effort.decision checks the member's choice first and
    asks this) -> {"effort": "full" | "fast", "why", "by": "brain", "at", "basis"}. record = a step starts (studio.review reads its
    effort through studio.effort.for_project): a new decision goes into effort.json "brain", and a Faster one says its one line.
    last = the decision the steps ran with (the ledger's events): the recorded one when there is one, whatever came since"""
    from studio import effort as EF
    d, j0 = EF.project_home(slug, root)
    j = job if isinstance(job, dict) and job else j0
    rec = EF.brain_get(d).get("effort")
    rec = rec if isinstance(rec, dict) and rec.get("effort") in (FULL, FAST) else {}
    if rec and last:
        return dict(rec, by="brain")
    runs = _runs(d)
    basis = _basis(runs)
    if rec.get("effort") == FAST or (rec and rec.get("basis") == basis):
        return dict(rec, by="brain")                      # (this step's facts were decided already; Faster is never taken back)
    hs = os.path.basename(os.path.normpath(os.path.abspath(d)))
    eff, why = _decide(hs, d, j, runs)
    out = {"effort": eff, "why": why, "at": round(time.time(), 1), "basis": basis}
    if record and os.path.isdir(d):
        EF.brain_put(d, out)
        if eff == FAST:
            (say or _print)(f"[brain] {hs}: Faster effort from here, by itself - {why}. Its review keeps the near soft misses' clips "
                            f"(the 2nd look is one batch, as on Full since 2026-11-28); the footage search stays full. The member "
                            f"never chose - their own word wins: python -m studio.effort {hs} full")
    return dict(out, by="brain")


# ---------------------------------------------------------------- MORE PHOTOS (image-first)
def _commentary(slug, style):
    """a commentary video (its footage is the work): a style built on the work, or the decision plan.json / the request holds"""
    try:
        from studio import commentary as CM
        return style in CM.STYLES or CM.decided(slug)[0] is True
    except Exception:                                     # noqa: BLE001 - cannot tell = not on by itself
        return True


def _gta(slug, j):
    """a GTA 6 video (its footage is the game): studio.gta6's own test - cannot tell = yes (not on by itself)"""
    try:
        from studio import gta6 as G6
        return bool(G6.is_request(slug, str((j or {}).get("title") or "")))
    except Exception:                                     # noqa: BLE001
        return True


def _linked(d, j, sample):
    """the requests linked to this one by --like (app.status new: a 60-second sample made --like the full request it previews, or a
    full one made --like its sample - never by title) -> [(slug, folder, job.json)], never another desk's or a failed / cancelled
    one. sample=False: its full requests (a waiting one first, else the newest); True: its samples whose shots are planned (the
    newest plan first)"""
    from studio import effort as EF
    here = os.path.abspath(d)
    me, like, out = os.path.basename(os.path.normpath(here)), str(_opts(j).get("like") or ""), []
    for p in glob.glob(os.path.join(os.path.dirname(os.path.normpath(here)), "*", "job.json")):
        fd = os.path.dirname(p)
        s = os.path.basename(fd)
        if s == me:
            continue
        x = _j(p)
        if not isinstance(x, dict) or x.get("kind") in EF.TOOLS or x.get("status") in ("error", "cancelled"):
            continue
        if (s != like and str(_opts(x).get("like") or "") != me) or bool(_opts(x).get("sample")) != sample:
            continue
        if sample:
            try:
                key = -os.path.getmtime(os.path.join(fd, "plan.json"))
            except OSError:
                continue                                  # (not planned yet: no look to keep)
        else:
            c = x.get("created")
            key = (x.get("status") != "waiting", -(c if _num(c) else 0))
        out.append((key, s, fd, x))
    return [(s, fd, x) for _k, s, fd, x in sorted(out, key=lambda r: r[0])]


def _sample_look(d, j):
    """the look of this full request's newest PLANNED 60-second sample -> True (planned with more photos), False (with clips),
    None (no planned sample linked to it)"""
    for _s, fd, _x in _linked(d, j, sample=True):
        p = _j(os.path.join(fd, "plan.json"))
        if isinstance(p, dict):
            return p.get("image_first") is True
    return None


def _put_photos(d, why):
    """the brain's ON into job.json (options image_first true + image_first_by "brain" + image_first_why), one locked read-modify-
    write - never over a choice made meanwhile -> written?"""
    p = os.path.join(d, "job.json")
    if not os.path.isfile(p):
        return False
    try:
        from studio import jsonio as JIO
        with JIO.locked(p):
            j = JIO.read_json(p, strict=True)
            if not isinstance(j, dict):
                return False
            o = j.get("options")
            if not isinstance(o, dict):
                o = j["options"] = {}
            if "image_first" in o:
                return False
            o.update(image_first=True, image_first_by="brain", image_first_why=why)
            JIO.write_json(p, j, indent=1, ensure_ascii=True)
        return True
    except Exception:                                     # noqa: BLE001 - the plan still runs with it on
        return False


def image_first(slug, job=None, com=None, record=False, say=None, root=None):
    """more photos for this video? -> {"on", "by": "member" | "brain", "why"} - the member's own choice first (true / false), a
    decision recorded before, else the brain's: a 60-second sample answers as the full request it previews, a full request whose
    sample was planned keeps that sample's look, any other a long video on this PC. com: the caller's commentary decision (the
    planner's, show's - None: the one plan.json / the request holds). record = the planner asks (studio.plan_gemini.image_first): an
    ON is written into job.json and said in one line"""
    d = _dir(slug, root)
    j = job if isinstance(job, dict) and job else (_j(os.path.join(d, "job.json")) or {})
    o = _opts(j)
    v = o.get("image_first")
    if v is False:
        return {"on": False, "by": "member", "why": "the member said no"}
    if v is True and o.get("image_first_by") != "brain":
        return {"on": True, "by": "member", "why": "the member asked"}
    from studio import mix as MX                          # (2026-12-04) THE MIX on footage for this video (its own, the member's
    ms = MX.state(_with_slug(j, d), MX.proj_of(d))        #  saved one, the studio's default): nothing swapped for photos - never
    if ms["footage"]:                                     #  more photos by itself (studio/mix.py)
        return {"on": False, "by": "member" if ms["source"] in ("request", "setting") else "brain",
                "why": "the mix is footage for this video: nothing swapped for photos"}
    if v is True:
        return {"on": True, "by": "brain", "why": str(o.get("image_first_why") or "a long video on this PC")}

    def off(why):
        return {"on": False, "by": "brain", "why": why}
    from studio import effort as EF
    if j.get("kind") in EF.TOOLS:
        return off("another desk's request")
    # (2026-12-02, the owner: "switch it on for autopilot too") a Channel Autopilot video (options.autopilot / runner "autopilot") is
    # decided like any other request from here - it was left out until today
    st = str(o.get("style") or "")
    if not st:
        return off("no style picked (Rona Studio builds the style)")
    if o.get("composed_style") or o.get("compose"):      # (2026-12-01 review) the composer puts its style into options.style before
        return off("a style Rona Studio builds for this video (its own measured rhythm)")   # the plan: `not st` never sees it there
    if st.startswith("stickman_"):
        return off("a stickman video (drawn - studio.stickman builds it)")
    from studio import styles as S
    if not S.image_first_ok(st):
        return off("its style keeps its own footage")
    if _commentary(slug, st) if com is None else com:
        return off("a commentary video (its footage is the work)")
    why = None
    if o.get("sample"):                                   # (2026-12-01 review) a sample previews its full video: the full request's
        full = _linked(d, j, sample=False)                #  answer, so the look the member approves is the look the full video gets
        if not full:
            return off("a 60-second sample (no full request linked to it)")
        fs, fd, fj = full[0]
        r = image_first(fs, fj, com=com, root=fd)
        if not r["on"]:
            return off(f"a 60-second sample - like the full video it previews ({fs}): {r['why']}")
        why = f"like the full video it previews ({fs}): {r['why']}"
    else:
        look = _sample_look(d, j)                         # (its planned 60-second sample's look: the member saw it - kept)
        if look is False:
            return off("its 60-second sample was planned with clips - the full video keeps the look the member saw")
        if look is True:
            why = "like its 60-second sample, planned with more photos"
    if why is None and not BY_ITSELF:                     # (2026-12-05) never by itself: more photos on the member's word only
        return off("more photos only when the member asks for them - the studio adds none by itself")
    if why is None:
        shots, mins = _estimate(slug, j)
        if mins is None:
            return off("no footage time known for this PC yet")
        from app import status as STA
        if mins < STA.LONG_MIN:
            return off(f"its footage would take about {_hm(mins)} on this PC")
        why = f"its footage would take about {_hm(mins)} on this PC"
    if _gta(slug, j):
        return off("a GTA 6 video (its footage is the game)")
    if record and _put_photos(d, why):
        (say or _print)(f"[brain] more photos ON by itself for this video ({why}): about half its shots become real photos with a slow "
                        f"move where a clip is not needed - the member never chose")
    return {"on": True, "by": "brain", "why": why}


def _with_slug(j, d):
    """(2026-12-08, the Balance on) the request with its slug for studio/mix.py's "before" source: a hand-made job.json may have
    none - its folder's name"""
    if isinstance(j, dict) and not j.get("slug") and d:
        return dict(j, slug=os.path.basename(os.path.normpath(os.path.abspath(d))))
    return j


def photos(slug, job=None, com=None, root=None):
    """more photos as it stands, for show / check: after the plan, what its plan.json says (and who turned it on); before it, the
    decision the planner will make (image_first, nothing recorded) -> {"on", "by", "why", "planned"}"""
    d = _dir(slug, root)
    j = job if isinstance(job, dict) and job else (_j(os.path.join(d, "job.json")) or {})
    o = _opts(j)
    plan = _j(os.path.join(d, "plan.json"))
    if isinstance(plan, dict):
        if plan.get("image_first") is True:
            by = ("brain" if o.get("image_first") is True and o.get("image_first_by") == "brain" else
                  "member" if o.get("image_first") is True else "plan")
            why = {"brain": str(o.get("image_first_why") or "a long video on this PC"), "member": "the member asked",
                   "plan": "its plan says so"}[by]
            return {"on": True, "by": by, "why": why, "planned": True}
        by = "member" if o.get("image_first") is False else "plan"
        return {"on": False, "by": by, "why": "the member said no" if by == "member" else "planned with the usual mix of clips and photos",
                "planned": True}
    return dict(image_first(slug, j, com=com, record=False, root=d), planned=False)


def card_words(j, plan=None):
    """the plan card's plain words for what the brain turned on for this video ("" = nothing): "more photos, by itself (<why>)" - the
    page runner (app/jobs.py brain_kept) and the console's planners (studio.plan_gemini card_detail) say the same, so an Autopilot
    video's card says it whoever makes it. plan: its plan.json - THE BALANCE's record there (what its post-pass made) first: "by
    itself" only when the brain decided it, never when the member's own more-photos word did (its "by", else options.balance's)"""
    o = _opts(j)
    pb = plan.get("balance") if isinstance(plan, dict) else None
    if isinstance(pb, dict) and pb.get("clips") is not None and pb.get("shots") and isinstance(pb.get("mix"), dict):
        from studio import mix as MX                      # (2026-12-04) THE MIX's plan: the member's level or the studio's default
        return (f"the mix ({MX.label(pb['mix'].get('value'))}): moving clips on {pb['clips']} of {pb['shots']} shots, photos and "
                f"motion graphics elsewhere")
    if isinstance(pb, dict) and pb.get("clips") is not None and pb.get("shots"):
        ob = o.get("balance") if isinstance(o.get("balance"), dict) else {}
        who = ", by itself" if (pb.get("by") or ob.get("by") or "brain") == "brain" else " (the member's own word on more photos)"
        return f"the balance{who}: clips on {pb['clips']} of {pb['shots']} shots, photos and motion graphics elsewhere"
    if o.get("image_first") is True and o.get("image_first_by") == "brain":
        return f"more photos, by itself ({o.get('image_first_why') or 'a long video on this PC'})"
    return ""


def photos_line(slug, job=None, com=None, root=None):
    """app.status show's MORE PHOTOS line when the brain turns them on for this video ("" otherwise - the member's own tick has its
    IMAGE-FIRST line)"""
    p = photos(slug, job, com=com, root=root)
    if not (p["on"] and p["by"] == "brain"):
        return ""
    line = f"MORE PHOTOS: on by itself for this video ({p['why']}) - stills with a slow move where the line allows"
    if not p["planned"] and str((job or {}).get("status") or "waiting") == "waiting":
        line += f"; back to clips: python -m app.status image-first {slug} off"
    return line


# ---------------------------------------------------------------- THE BALANCE (the module text; it runs when the mix runs it - 2026-12-08)
def balance_on():
    """THE BALANCE's one switch, read NOW through studio.netproxy._get (the RONA_NETPROXY_ENV file when the studio runs with one, else
    .env's last line, then the environment): 1 / true / yes / on = on; anything else - not set - = OFF: every line and decision as
    today"""
    try:
        from studio import netproxy
        v = netproxy._get(SWITCH)
    except Exception:                                     # noqa: BLE001 - a settings read never turns it on by accident
        v = os.environ.get(SWITCH) or ""
    return str(v or "").strip().lower() in ("1", "true", "yes", "on")


def mix_on(job=None, root=None):
    """THE BALANCE runs for this request (studio/mix.py state: its mix sets the clips - the member's own or saved level, the studio's
    default - or, as before the mix, the switch is on). root: its project folder (its projects folder holds the saved choice)"""
    from studio import mix as MX
    return bool(MX.state(_with_slug(job, root) if root else job, MX.proj_of(root) if root else None)["runs"])   # (2026-12-08: slug)


def kind_secs(r):
    """one footage run's line (fetch_times.jsonl) -> {"clip": WORKING s a planned clip shot (all outcomes), "photo": a planned photo
    shot (images + screenshots)} for the kinds it did KIND_MIN of; {} = nothing measured. Its "kinds" (studio.fetch) hold each
    shot's wall seconds on its own lane: the lanes that ran side by side are taken out (the kinds' seconds added up / the run's
    working seconds - its wait for the internet, when every lane stops, left out -, never under 1), so a run on 4 proxies counts
    what the PC really spent. A first fetch only (what "fetch"): a redo searches the hard shots again. "photo" only from a run whose
    planned photos searched photos only (its "photo_only" - THE BALANCE's footage path, 2026-12-02 review): with the switch off a
    photo that missed spends the clip tries, which is no photo's cost - p stays P_PHOTO until a balanced run measured it; "clip"
    from every first fetch (a clip shot keeps its 8 tries either way). The run's clip top-up (its own "topup" field - studio.fetch
    _topup, 2026-12-02) is never a kind: its working seconds leave the run's too (one lane after the others: no lane ran beside it)"""
    k = r.get("kinds") if isinstance(r, dict) else None
    if not isinstance(k, dict) or str(r.get("what") or "fetch") != "fetch":
        return {}

    def got(name):
        x = k.get(name) if isinstance(k.get(name), dict) else {}
        n, s = x.get("n"), x.get("s")
        return (int(n), float(s)) if _num(n) and _num(s) and n > 0 and s >= 0 else (0, 0.0)
    (nv, sv), (ni, si), (nsc, ssc) = got("video"), got("image"), got("screenshot")
    act = float(r["active"]) if _num(r.get("active")) else 0.0
    wn = (r.get("waited") or {}).get("net") if isinstance(r.get("waited"), dict) else None
    act -= float(wn) if _num(wn) and wn > 0 else 0.0     # (waiting for the internet: every lane stopped - no lane's work)
    act -= _topup_s(r)                                    # (THE BALANCE's clip top-up: after the shots, on one lane - no kind's work)
    conc = max(1.0, (sv + si + ssc) / act) if act > 0 else 1.0
    out = {}
    if nv >= KIND_MIN["clip"]:
        out["clip"] = sv / nv / conc
    if ni + nsc >= KIND_MIN["photo"] and r.get("photo_only") is True:
        out["photo"] = (si + ssc) / (ni + nsc) / conc
    return out


def _proj(proj=None):
    """the projects folder the PC's runs are read from (app.status's - a self-test points it at its own)"""
    if proj:
        return proj
    try:
        from app import status as STA
        return STA.PROJ
    except Exception:                                     # noqa: BLE001
        return os.path.join(ROOT, "projects")


def same_net(r, px):
    """(2026-12-02, the timed A/B) a footage run measured on the internet this PC has NOW: its line's "proxies" (the download
    proxies it had - studio.fetch's journal) > 0 on a PC with a download proxy saved (px), 0 on one without; a line without
    "proxies" (an older run) counts as before. The A/B's no-proxy test on this PC - 4 proxies saved - made it plan with c 62.4 s
    instead of the proxies' 35 s"""
    n = r.get("proxies") if isinstance(r, dict) else None
    return (n > 0) == bool(px) if _num(n) else True


def costs(skip=(), proj=None):
    """THE BALANCE's c and p on THIS PC -> {"c", "p": seconds, "c_runs", "p_runs": the runs they come from (0 = the default),
    "proxy": a download proxy is saved}: the median of the member's last KIND_RUNS first fetches that measured each kind (kind_secs;
    never the tool's own probe projects, never the videos in skip - a video measured against this PC leaves its own runs out) ON
    TODAY'S INTERNET (same_net: runs with download proxies on a PC that has one saved now, runs without on one that has none -
    2026-12-02), else - none left - today's defaults: C_SLOW (C_PROXY with a download proxy) and P_PHOTO"""
    import statistics
    rows = []
    px = _proxy()
    for p in glob.glob(os.path.join(_proj(proj), "*", TIMES_FILE)):
        slug = os.path.basename(os.path.dirname(p))
        if slug.startswith(("_", ".", "zz_", "zz-")) or slug in skip:
            continue
        for r in _rows(os.path.dirname(p)):
            if not same_net(r, px):
                continue                                  # (another internet's run: its c / p are no measure of today's)
            ks = kind_secs(r)
            if ks:
                t = r.get("ended") or r.get("started") or 0
                rows.append((float(t) if _num(t) else 0.0, ks))
    rows.sort(key=lambda x: -x[0])
    out = {"proxy": px}
    for name, key, dflt in (("clip", "c", C_PROXY if px else C_SLOW), ("photo", "p", P_PHOTO)):
        v = [ks[name] for _t, ks in rows if name in ks][:KIND_RUNS]
        out[key], out[key + "_runs"] = (round(statistics.median(v), 1), len(v)) if v else (dflt, 0)
    return out


def clips_for(n, g, c, p, budget_min, floor_n, ceil_n):
    """THE BALANCE's formula: K clip shots = (B - (N - G) x p) / (c - p), clamped to [F, M] (N / G / F / M in rows, B in minutes,
    c / p in seconds); M never above the rows that are no graphic, F never above M. A PC where a clip costs no more than a photo: M"""
    import math
    n, g = max(0, int(n)), max(0, int(g))
    ceil_n = max(0, min(int(ceil_n), n - g))
    floor_n = max(0, min(int(floor_n), ceil_n))
    if float(c) <= float(p):
        return ceil_n
    k = (float(budget_min) * 60.0 - (n - g) * float(p)) / (float(c) - float(p))
    return int(max(floor_n, min(ceil_n, math.floor(k + 0.5))))


def mix_k(value, n, g, c, p, budget, floor_n, ceil_n):
    """THE MIX's clip count (studio/mix.py) -> (K, the count the level asks for - None for auto): auto = clips_for (this PC's speed),
    a fixed level (designed, mixed, a percent) = its share of the N rows, kept between F and M (M never above the rows that are no
    graphic)"""
    if value == "auto":
        return clips_for(n, g, c, p, budget, floor_n, ceil_n), None
    from studio import mix as MX
    hi = max(0, min(int(ceil_n), int(n) - int(g)))
    lo = max(0, min(int(floor_n), hi))
    raw = int(MX.target(value) * n + 0.5)
    return max(lo, min(hi, raw)), raw


def mix_limit(raw, k, ev, cled):
    """the limit that changed a fixed level's count ("" = none): "clipled" / "event" / "floor" (raised to F), "ceil" (cut to M)"""
    if raw is None or k == raw:
        return ""
    if k > raw:
        return "clipled" if cled else "event" if ev else "floor"
    return "ceil"


def profile(c):
    """this PC as the balance names it: "fast" (a clip shot in 45 s or less - download proxies), "slow" (75 s or more - the home
    internet only), else "middle\""""
    return "fast" if c <= 45 else "slow" if c >= 75 else "middle"


def _hhmm(minutes):
    """minutes as the balance line says them: "40 min", "2 h", "5 h 40\""""
    m = max(1, int(float(minutes) + 0.5))
    return f"{m} min" if m < 60 else (f"{m // 60} h" if m % 60 == 0 else f"{m // 60} h {m % 60:02d}")


def balance_est(rec):
    """a balance's footage minutes on this PC: N_clip x c + N_photo x p (graphics 0)"""
    k, n, g = int(rec.get("clips") or 0), int(rec.get("shots") or 0), int(rec.get("graphics") or 0)
    return (k * float(rec.get("c") or C_SLOW) + max(0, n - g - k) * float(rec.get("p") or P_PHOTO)) / 60.0


def balance_line(rec):
    """THE BALANCE in one plain line ("clips on 72 of 265 shots - the hook, action lines and real event footage; photos and motion
    graphics elsewhere - footage about 2 h instead of 5 h 40 on this PC")"""
    where = ("the hook, action lines and real event footage; photos and motion graphics elsewhere" if rec.get("led") == "image" else
             "the style's own clip share; photos and motion graphics on the rest")
    est, today = rec.get("est_min"), rec.get("today_min")
    t = f" - footage about {_hhmm(est)}" if _num(est) else ""
    if t and _num(today) and today >= est + 1:
        t += f" instead of {_hhmm(today)}"
    g = rec.get("guard")                               # (the plan's record alone: the clips THE LOOK GUARD added over the budget)
    add = f" ({g} added by the look guard)" if _num(g) and g > 0 else ""
    return f"clips on {rec.get('clips')} of {rec.get('shots')} shots{add} - {where}" + (t + " on this PC" if t else "")


_SPORT = re.compile(r"\b(sports?|football|soccer|nba|nfl|nhl|mlb|f1|formula 1|motorsport|racing|boxing|ufc|mma|tennis|cricket|rugby|"
                    r"golf|olympics?|basketball|baseball|hockey|wrestling|cycling|athletics)\b", re.I)


def _event(d, j, stl):
    """a named news event (studio.subjectpool.news_event on the voice-over's words) or a sport video (its style's niche, its
    title): its event footage is protected - F rises to FLOOR_EVENT"""
    if _SPORT.search(" ".join(str(x or "") for x in ((stl or {}).get("niche"), (stl or {}).get("id"), (j or {}).get("title")))):
        return "a sport video"
    w = _j(os.path.join(d, "words.json"))
    words = w.get("words") if isinstance(w, dict) else w if isinstance(w, list) else None
    if words:
        try:
            from studio.subjectpool import news_event
            if news_event(words):
                return "a named news event"
        except Exception:                                 # noqa: BLE001 - (cannot tell: the usual floor)
            pass
    return ""


def reaped_share(cs):
    """a reaped style's clip share from what the Video Reaper measured (its research/channel_style.json, studio.reapchannel) -> 0..1,
    or None when it holds no such measure: its shots that are no graphic (1 - graphic_shots / shots) x the time of those shots on
    filmed footage (base_layer "real footage" + "archive" - never an illustrated scene or a screen recording). Rona Studio does not
    tell a still photo from a moving clip there: an upper bound - right for M, the most clips a balance gives the style
    (2026-12-02 review: Teal Dossier 0.81, Red Protocol 0.67, Flight Probe 0.57 - all clip-led, as their channels are)"""
    if not isinstance(cs, dict):
        return None
    bl, n, g = cs.get("base_layer"), cs.get("shots"), cs.get("graphic_shots")
    if not (isinstance(bl, dict) and _num(n) and n > 0 and _num(g) and 0 <= g <= n):
        return None
    foot = sum(float(bl[k]) for k in ("real footage", "archive") if _num(bl.get(k)) and bl[k] > 0)
    if foot <= 0:
        return None
    return round(min(1.0, foot) * (1.0 - float(g) / float(n)), 3)


def _style_share(stl):
    """the style's own clip share (M) -> (share, measured?): its "clip_share" (the style's own, else its research/channel_style.json),
    else - a reaped style - what the Video Reaper measured there (reaped_share: its non-graphic shots on filmed footage); else CEIL
    (the planner's own 55 %). Any style with a research folder (a member's reap, a pack copy with one) - a catalog style has none"""
    v = (stl or {}).get("clip_share")
    if not _num(v) and (stl or {}).get("id"):
        try:
            from studio import user_styles as US
            cs = _j(US.path(stl["id"], "research", "channel_style.json")) or {}
            v = cs.get("clip_share") if isinstance(cs, dict) else None
            if not _num(v):
                v = reaped_share(cs)
        except Exception:                                 # noqa: BLE001
            v = None
    if _num(v) and 0.05 <= float(v) <= 1.0:
        return float(v), True
    return CEIL, False


def clip_led(share, measured):
    """a clip-led style (2026-12-02 review): a MEASURED clip share of CEIL_CLIPLED or more - whatever K the formula gives, it keeps its
    clips' look: no Rule 0, no image-led hook rule, runs of RUN_CLIP (the references keep 61 % of a stat line's time on clips; no
    clip-led reaped style is pushed under about 50 %). The catalog's default share (CEIL, not measured) is no such style"""
    return bool(measured) and _num(share) and float(share) >= CEIL_CLIPLED


def _member_photos(o):
    """the member's own more-photos word (True / False), None when they never said it (the brain's own ON is not theirs)"""
    v = o.get("image_first")
    if v is False or (v is True and o.get("image_first_by") != "brain"):
        return v
    return None


def _bounds(n, share_m, measured, ev):
    """THE BALANCE's limits for N rows -> (F's share, clip-led?, F, M - in rows): F = FLOOR, FLOOR_EVENT for a named news event / a
    sport video, never under CEIL_CLIPLED for a clip-led style; M = the style's own share; F never above M"""
    fl = FLOOR_EVENT if ev else FLOOR
    cled = clip_led(share_m, measured)                    # (a clip-led reference: never pushed under ~50 % - the research's risk 5 -
    if cled:                                              #  and clip-led whatever K is: clip_led)
        fl = max(fl, CEIL_CLIPLED)
    ceil_n = max(1, int(share_m * n + 0.5))
    floor_n = min(ceil_n, max(1, int(fl * n + 0.5)))
    return fl, cled, floor_n, ceil_n


def _put_balance(d, rec):
    """the decision into job.json options.balance - one locked read-modify-write -> written?"""
    p = os.path.join(d, "job.json")
    if not os.path.isfile(p):
        return False
    try:
        from studio import jsonio as JIO
        with JIO.locked(p):
            j = JIO.read_json(p, strict=True)
            if not isinstance(j, dict):
                return False
            o = j.get("options")
            if not isinstance(o, dict):
                o = j["options"] = {}
            o["balance"] = {k: v for k, v in rec.items() if k != "on"}
            JIO.write_json(p, j, indent=1, ensure_ascii=True)
        return True
    except Exception:                                     # noqa: BLE001 - the plan still runs with it
        return False


import threading as _threading
_INNER = _threading.local()   # (a decision that asks the effort: its ESTIMATE never asks the balance again - app.status balance_kinds)


def balance(slug, job=None, com=None, record=False, say=None, root=None, force=None):
    """THE BALANCE for this video (the module text) -> {"on": False, "why"} when it does not apply (the switch off, another desk's,
    no style / a Reaper-composed one, stickman, a style that keeps its own footage - GTA 6, Viet Documentary, the commentary styles -,
    a commentary or a GTA 6 video, no voice-over length yet), else {"on": True, "clips" K, "shots" N, "graphics" G, "photos", "share",
    "c", "p", "budget", "effort", "floor" / "ceil" (rows), "profile", "led" ("image" | "clip"), "by", "member", "est_min",
    "today_min", "why"}. Once per video: a decision job.json holds (options.balance) is read back while the member's more-photos
    word is the one it was made with. record = the planner asks (studio.plan_gemini.prepare): written into job.json and said in ONE
    line. com: the caller's commentary decision (None: the one plan.json / the request holds). THE MIX (studio/mix.py, 2026-12-04):
    this video's level - its own, the member's saved one, the studio's default - makes K (mix_k: auto = the formula, a fixed level
    its share of the rows, between F and M; its "mix" record says which and the limit that changed it); footage = off; as before the
    mix = the switch decides, as today. force = a level the mix's table asks for (every level with its time): never read back or
    recorded"""
    d = _dir(slug, root)
    j = job if isinstance(job, dict) and job else (_j(os.path.join(d, "job.json")) or {})
    o = _opts(j)

    def off(why):
        return {"on": False, "why": why}
    from studio import mix as MX
    if force is None:
        ms = MX.state(_with_slug(j, d), MX.proj_of(d))
        if ms["footage"]:
            return off("off (the mix is footage for this video: nothing swapped for photos, as before the mix)")
        if not ms["runs"]:
            return off(f"off ({MX._src(ms['source']) if ms['source'] != 'switch' else SWITCH + ' is off on this PC'} - every line "
                       f"and decision as today)")        # (2026-12-08: the mix's own reason - RONA_BALANCE only when it is the one)
        mv, msrc = (ms["value"], ms["source"]) if ms["engaged"] else (None, None)
    else:
        mv, msrc = force, "table"
    mixed = mv is not None
    if getattr(_INNER, "depth", 0):                       # (asked from inside a decision's own effort / estimate: today's numbers
        return off("being decided (its own estimate)")    #  there - never a loop: balance -> effort -> ESTIMATE -> balance)
    from studio import effort as EF
    if j.get("kind") in EF.TOOLS:
        return off("another desk's request")
    st = str(o.get("style") or "")
    if not st:
        return off("no style picked (Rona Studio builds the style)")
    if o.get("composed_style") or o.get("compose"):
        return off("a style Rona Studio builds for this video (its own measured rhythm)")
    if st.startswith("stickman_"):
        return off("a stickman video (drawn - studio.stickman builds it)")
    from studio import styles as S
    if not S.image_first_ok(st):
        return off("its style keeps its own footage")
    if _commentary(slug, st) if com is None else com:
        return off("a commentary video (its footage is the work)")
    member = None if mixed else _member_photos(o)         # (THE MIX replaces the more-photos word: one control)
    rec = o.get("balance")
    rm = rec.get("mix") if isinstance(rec, dict) and isinstance(rec.get("mix"), dict) else {}
    if (force is None and isinstance(rec, dict) and _num(rec.get("clips")) and _num(rec.get("shots"))
            and rec.get("member", None) == member and (rm.get("value"), rm.get("source")) == (mv, msrc)):
        return dict(rec, on=True)                         # (decided before the plan: the video's own - once per video)
    if _gta(slug, j):
        return off("a GTA 6 video (its footage is the game)")
    from app import status as STA
    secs, _how = STA._secs_of(slug, j)
    if not secs:
        return off("the voice-over's length is not known yet")
    n = max(1, round(secs / STA._shot_s(st)[0]))          # (the ESTIMATE's own count: app.status footage_est)
    g = 0                                                 # (the graphic rows: the plan's post-pass counts the real ones)
    stl = S.get(st) or {}
    share_m, measured = _style_share(stl)
    ev = _event(d, j, stl)
    fl, cled, floor_n, ceil_n = _bounds(n, share_m, measured, ev)
    cs = costs(skip=(slug,))
    c, p = cs["c"], cs["p"]
    hs = os.path.basename(os.path.normpath(os.path.abspath(d)))
    _INNER.depth = getattr(_INNER, "depth", 0) + 1
    try:
        eff = EF.decision(hs, d, j, record=False)["effort"]
    except Exception:                                     # noqa: BLE001 - (no effort known: Full, today's process)
        eff = FULL
    finally:
        _INNER.depth -= 1
    budget = max(BUDGET_MIN, BUDGET_PER * secs / 60.0)
    b_by = "Full"
    if eff == FAST:
        budget, b_by = budget / 2.0, "Faster"
    ob = o.get("footage_budget")
    if _num(ob) and ob > 0 and (not mixed or mv == "auto"):   # (THE MIX: the request's own budget counts only with auto)
        budget, b_by = float(ob), "the member's own budget"
    by, why_by, from_full, limit, raw = "brain", "", "", "", None
    if mixed:                                             # (THE MIX: the member's when they chose it - their own or saved level)
        by = "member" if msrc in ("request", "setting") else "brain"
    if member is True:
        k, by, why_by = floor_n, "member", "the member asked for more photos"
    elif member is False:
        k, by, why_by = ceil_n, "member", "the member said no to more photos"
    else:
        k = None
        smp = o.get("sample") and (not mixed or mv == "auto")   # (THE MIX: auto's sample - its table's auto row too - as before)
        if smp:                                           # a 60-second sample previews its full video: the full one's clip share
            full = _linked(d, j, sample=False)            #  (the look the member approves is the look the full video gets)
            fr = balance(full[0][0], full[0][2], com=com, root=full[0][1]) if full else {}
            if fr.get("on") and _num(fr.get("shots")) and fr["shots"] > 0:
                k = max(floor_n, min(ceil_n, int(fr["clips"] / fr["shots"] * n + 0.5)))
                from_full = full[0][0]
                why_by = f"like the full video it previews ({from_full})"
        if k is None:
            k, raw = mix_k(mv, n, g, c, p, budget, floor_n, ceil_n) if mixed else (clips_for(n, g, c, p, budget, floor_n, ceil_n), None)
            limit = mix_limit(raw, k, ev, cled)
    try:
        today = STA.footage_est(slug, j, skip=(slug,), plain=True)[1]
    except Exception:                                     # noqa: BLE001 - (no "instead of" then)
        today = None
    rec = {"clips": int(k), "shots": n, "graphics": g, "photos": max(0, n - g - int(k)), "share": round(k / n, 3), "c": c, "p": p,
           "c_runs": cs["c_runs"], "p_runs": cs["p_runs"], "budget": round(budget, 1), "effort": eff, "budget_by": b_by,
           "floor": floor_n, "ceil": ceil_n, "floor_share": round(fl, 3), "ceil_share": round(share_m, 3), "event": ev,
           "profile": profile(c), "led": "clip" if cled or k >= IMAGE_LED * ceil_n else "image", "by": by, "member": member,
           "measured": measured,
           "today_min": round(today, 1) if _num(today) else None, "at": round(time.time(), 1),
           **({"from_full": from_full} if from_full else {})}
    if mixed:                                             # (THE MIX: the level, who chose it, its share, the limit that changed it)
        rec["mix"] = {"value": mv, "source": msrc, "target": MX.target(mv), "limit": limit}
    rec["est_min"] = round(balance_est(rec), 1)
    rec["why"] = balance_line(rec) + (f" ({why_by})" if why_by else "")
    if record and force is None and _put_balance(d, rec):   # (ONE line, under the page runner's 300 characters a log line - the
        mc = (f"c {c:.0f} s, p {p:.0f} s - " + (         #  details are in job.json options.balance; the member's word: show /
            "measured here" if cs["c_runs"] and cs["p_runs"] else   # check, while the request waits - 2026-12-02 review)
            "the defaults" if not (cs["c_runs"] or cs["p_runs"]) else
            "c measured here, p the default" if cs["c_runs"] else "p measured here, c the default"))
        (say or _print)(f"[brain] the mix: {MX.label(mv)} ({MX.SOURCE_WORDS[msrc]}) - {rec['why']} ({rec['led']}-led)" if mixed else
                        f"[brain] the balance{', by itself' if by == 'brain' else ''}: {rec['why']} ({mc}; budget {_hhmm(budget)}, "
                        f"{b_by}; {rec['led']}-led)")
    return dict(rec, on=True)


def balance_now(slug, job=None, com=None, root=None):
    """THE BALANCE as it stands, for show / check -> {"on", "why", "planned", "mix"}: after the plan its plan.json "balance" (what the
    post-pass made), before it the decision the planner will make (nothing recorded); {"on": False} when it does not run for this
    video (studio/mix.py: no mix and the switch off, the mix on footage, or a plan made before the mix's level) - a plan THE MIX
    made says so whatever the switch"""
    d = _dir(slug, root)
    plan = _j(os.path.join(d, "plan.json"))
    pb = plan["balance"] if isinstance(plan, dict) and isinstance(plan.get("balance"), dict) else None
    if pb and isinstance(pb.get("mix"), dict) and pb.get("why"):
        return {"on": True, "why": str(pb["why"]), "planned": True, "mix": pb["mix"]}
    from studio import mix as MX
    j = job if isinstance(job, dict) and job else (_j(os.path.join(d, "job.json")) or {})
    ms = MX.state(_with_slug(j, d), MX.proj_of(d))
    if not ms["runs"]:
        return {"on": False, "why": "", "planned": False, "mix": None}
    if pb and pb.get("why"):
        return {"on": True, "why": str(pb["why"]), "planned": True, "mix": None}
    if ms["engaged"] and isinstance(plan, dict) and plan.get("shots"):   # (a plan made before this level stays as it was: the mix
        return {"on": False, "why": "", "planned": False, "mix": None}    #  never claims a plan it did not make)
    b = balance(slug, job, com=com, root=root)
    return {"on": bool(b.get("on")), "why": str(b.get("why") or ""), "planned": False, "mix": b.get("mix") if b.get("on") else None}


def balance_show_line(slug, job=None, com=None, root=None):
    """app.status show's BALANCE line while the switch is on and the balance applies ("" otherwise - then the MORE PHOTOS line)"""
    b = balance_now(slug, job, com=com, root=root)
    if not b["on"]:
        return ""
    line = f"BALANCE: {b['why']}"                         # (2026-12-04: THE MIX may run it with the switch off - no switch words then)
    if balance_on():
        line += f" - {SWITCH} is on on this PC (studio/brain.py THE BALANCE)"
    if not b["planned"] and str((job or {}).get("status") or "waiting") == "waiting":
        line += (f"; the member's own word wins: python -m app.status mix {slug} <value>" if b.get("mix") else   # (2026-12-08: the
                 f"; the member's own word wins: python -m app.status image-first {slug} on|off")               #  mix's own command)
    return line


# ---------------------------------------------------------------- what Claude reads
def _autopilot(j):
    """a Channel Autopilot video (its request: options.autopilot = the run, or the page runner "autopilot")"""
    o = _opts(j)
    return bool(o.get("autopilot") or o.get("runner") == "autopilot")


def lines(slug, job=None, root=None):
    """app.status check's BRAIN line: what is on by itself for this video right now - its effort and more photos, each with its why -
    so Claude can tell the member in one plain line ([] = a request the brain decides nothing for: another desk's, the Script Reaper's
    own video ...). A Channel Autopilot video (2026-12-02): its more photos - Autopilot has no effort choice yet (Full, today's process)"""
    from studio import effort as EF
    d, j0 = EF.project_home(slug, root)
    j = job if isinstance(job, dict) and job else j0
    if not j or j.get("kind") in EF.TOOLS:
        return []
    ap = not EF.video_scope(j) and _autopilot(j)
    if not (EF.video_scope(j) or ap):
        return []
    hs = os.path.basename(os.path.normpath(os.path.abspath(d)))
    bn = balance_now(hs, j, root=d)                       # (THE BALANCE, its switch on: it replaces more photos - the module text)
    from studio import mix as MX                          # (2026-12-04) THE MIX: its level and its command instead of more photos'
    m = bn.get("mix") if isinstance(bn.get("mix"), dict) else None
    mixl = bool(m) or MX.active(_with_slug(j, d), MX.proj_of(d))
    wc = (f"python -m app.status mix {hs} auto|designed|mixed|footage|<percent>" if mixl else
          f"python -m app.status image-first {hs} on|off")
    if bn["on"]:
        ph = (f"the mix ({MX.label(m['value'])}, {MX.SOURCE_WORDS.get(m['source'], m['source'])}) - {bn['why']}" if m else
              f"the balance ({SWITCH}) - {bn['why']}")
    else:
        p = photos(hs, j, root=d)
        ph = (f"more photos {'on' if p['on'] else 'off'} - "
              + (p["why"] if p.get("by") == "member" else f"by itself: {p['why']}" if p.get("by") == "brain" and (p["on"] or BY_ITSELF)
                 else p["why"]))                         # (2026-12-05: off by the rule, not by itself - its why says it)
    if ap:                                                # (the member's word: only a request that still waits for the console -
        #                                                    app.status image-first; one the studio makes has no choice yet)
        own = (f"the member's own choice always wins: {wc} before the plan"
               if str(j.get("status") or "waiting") == "waiting" else
               "Autopilot follows the member's saved mix, else the studio's default (Auto): python -m studio.mix set <value>" if mixl else
               "Autopilot has no more-photos choice of its own yet: while the studio makes this video, more photos is decided by "
               "itself (app.status image-first answers only a request that still waits for the Claude console, before its plan)"
               if BY_ITSELF else                         # (2026-12-05) never by itself: only the member's saved mix
               "Autopilot gets more photos only from the member's saved mix (none saved): python -m studio.mix set <value>")
        return [f"BRAIN: {ph}; a Channel Autopilot video - its effort is Full, today's process (Autopilot has no effort choice yet) (what "
                f"runs by itself for this video now - say it in one plain line if it helps, never as a question; {own})"]
    e = EF.decision(hs, d, j, record=False)
    ef = (f"effort {'Faster' if e['effort'] == FAST else 'Full'} - "
          + ("the member's choice" if e.get("by") == "member" else f"by itself: {e.get('why')}"))
    return [f"BRAIN: {ef}; {ph} (what runs by itself for this video now - say it in one plain line if it helps, never as a question; "
            f"the member's own choice always wins: python -m studio.effort {hs} full|fast, {wc} "
            f"before the plan)"]


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "balance":                              # THE BALANCE: this PC's c and p, and a video's decision (nothing written)
        cs = costs()
        net = "with download proxies" if cs["proxy"] else "with no download proxy"   # (2026-12-02: runs on today's internet only)
        from studio import mix as MX                      # (2026-12-04) THE MIX of this PC, when a level sets the clips
        print(f"THE BALANCE ({SWITCH}): " + ("ON on this PC - it runs with the studio's default Auto, a level or RONA_BALANCE=1"
                                              if MX.state(None)["runs"] else "OFF on this PC - every line and decision as today"))
        mv_, ms_ = MX.resolve(None)
        if ms_ in MX.MIX_SOURCES and mv_ != "today":
            print(f"THE MIX on this PC: {MX.label(mv_)} - {MX.SOURCE_WORDS[ms_]} (python -m studio.mix)")
        print(f"  c = {cs['c']:.0f} s a planned clip shot ("
              + (f"the median of {cs['c_runs']} measured run{'s' if cs['c_runs'] != 1 else ''} {net}, as this PC is now"
                 if cs["c_runs"] else f"the default {net}, nothing measured on that internet yet")
              + f"), p = {cs['p']:.0f} s a planned photo ("
              + (f"the median of {cs['p_runs']} measured run{'s' if cs['p_runs'] != 1 else ''} {net}" if cs["p_runs"] else
                 "the default, nothing measured yet") + f"), this PC: {profile(cs['c'])}")
        if len(argv) > 1:
            if not os.path.isfile(os.path.join(_dir(argv[1]), "job.json")):
                sys.exit(f"no request {argv[1]} (python -m app.status list)")
            b = balance(argv[1])
            print(f"  {argv[1]}: " + (b["why"] if b.get("on") else f"no balance - {b['why']}"))
        return 0
    slug = argv[0]
    if not os.path.isfile(os.path.join(_dir(slug), "job.json")):
        sys.exit(f"no request {slug} (python -m app.status list)")
    ls = lines(slug)
    print("\n".join(ls) if ls else f"{slug}: nothing for the brain to decide on this kind of request (another desk's, the Script "
                                   f"Reaper's own video: Full, as today)")
    return 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    sys.exit(main(sys.argv[1:]))
