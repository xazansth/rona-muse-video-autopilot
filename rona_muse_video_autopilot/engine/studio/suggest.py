# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE NEXT STEP, AS ONE QUESTION (the owner, 2026-11-30: "everything has to be suggested ... it should be a question, a suggestion,
not them thinking ... a suggestion every time they finish something").

Every finish of the tool - a video, a Short, clips, a script, a style, a thumbnail, an upload, a linked channel, a saved niche, a new
voice, an update - ends with a NEXT STEP block: ONE question for the member with up to 3 answers. The first answers are the natural
next steps for what was just made (post it, its thumbnail, a Short from it); the last one is something this member has NEVER used
(the market analysis of their niche, Autopilot, their own voice ...). Claude asks it with reply buttons and records the answer; a no
is remembered, so nothing is asked twice in a row and nothing already used is offered.

  python -m studio.suggest next <moment> [--slug <slug>] [--video <file>]   the block for this moment (the finish commands print it
                                                                            by themselves: app.status done, the desks' done,
                                                                            scripter, thumbnail yt, videopost done, whatsnew ...)
  python -m studio.suggest said <key> yes | no | later                      the member's answer to one of the block's answers
  python -m studio.suggest said none                                        "Nothing now"
  python -m studio.suggest list                                             everything this member has not used yet ("what am I
                                                                            missing?", "what else can you do?") + the question
  python -m studio.suggest off | on                                         the member wants no suggestions / wants them back
  python -m studio.suggest moments                                          the moments and what each can suggest

Moments: video_done, sample_done, short_done, clip_done, headcast_done, stickman_done, doc3d_done, script_done, style_reaped,
thumbnail_done, video_posted, update_done, channel_linked, niche_found, voice_added, edit_ready (before the render of a long video:
Render here / Fast export / a rented GPU), idle.

The map: library/suggest.json (the texts, the moments, the order - edit the words there, never here). What was asked and answered:
projects/.suggest.json (this PC only, never sent anywhere). "Used" is read from what the features leave on disk (CHECKS below) - a
check that cannot tell says "not used" and the ledger alone decides.

A SLOW VIDEO (the owner, 2026-11-30: the suggestions "should be cutting slow video finish with everything we built"): every footage
run records its working time (studio.fetch -> studio.footage.times). When the footage step of the video just finished was slow
(SLOW_MIN, SLOW_SHOT_MIN below), the "something never used" answer is one that cuts that time - a free Gemini key, Faster matching,
more photos, more download lanes - with the time it really took in its line. A map entry opts in with "slow" (its places in line
after a slow video) and "why_slow" (its line then; {footage} = "3 h 05 for 273 shots").

ONE ADVICE, ONCE A VIDEO (2026-12-02): an answer whose advice a video's own start already gives names that request's mark in the map
("told": a job.json field) and is not asked again for the same video. more_lanes = the no-proxy line of a video's start
(studio/lanecheck.py LANES TIP, the card's line - job.json "lanes_tip"): one advice, one memory - a no to more_lanes ends that line
too (refused), and a request whose own BEFORE YOU PLAN question offered it gets no such console line at its start (put_since - its
log and card still carry the numbers). The QUESTION is asked once in all (the map's "once"); the plain line comes once a video until
they have a proxy or say no.

Rules the block keeps by itself: nothing for a video Autopilot made; nothing when the member turned suggestions off; a feature that
was started (a yes) is not suggested again; one no = quiet for 10 finishes AND 14 days, a second no = never again; an answer not
picked steps back for longer each time (2, 4, 6 ... finishes) so the others get their turn; a one-time choice (Link my channel) is
never asked twice. A line outside the block that makes the same offer reads the member's answers here too (declined(): the GEMINI
KEY line before a long video, studio/gemkeys.py - and a video that line told is never offered the key again: the map's "told"
(job.json gemini_nudge - ONE ADVICE, ONCE A VIDEO)).
A yes here only STARTS something: posting still needs the yes that names the title and the slot, a Cloud render
the yes to the quoted price (their skills say so).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, json, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.environ.get("RONA_SUGGEST_PROJECTS") or os.path.join(ROOT, "projects")     # (the env vars: a selftest's own folders)
MAP = os.environ.get("RONA_SUGGEST_MAP") or os.path.join(ROOT, "library", "suggest.json")
MAX = 3                      # answers in one question ("Nothing now" comes on top of them)
STEPS = 2                    # at most this many next steps for the thing just made - the last place is for something never used
NO_EVENTS, NO_DAYS = 10, 14  # one no: quiet for both
NO_EVER = 2                  # a second no: never again (python -m studio.suggest list still shows it)
SKIP_EVER = 6                # shown this often and never picked: never again
LATER_EVENTS, LATER_DAYS = 2, 2
STEP_NO, STEP_MUTE = 3, 10   # 3 no in a row to the same next step (they do it by hand): quiet for 10 finishes
KINDS = {"shorts": "short_done", "headcast": "headcast_done", "doc3d": "doc3d_done", "stickman": "stickman_done", "podcast": "clip_done"}
NO_FAST = ("flighttest", "navalpower")       # styles whose finish is always the normal render (the make-video skill, step 5)
QUIET = ("idle", "edit_ready", "long_video", "video_start")   # moments that are no finish: they do not move the count of finishes
START = "video_start"        # (2026-11-30, the owner: "it asks the user before starting the video that he wants the editor opened")
#                              at the START of a video made in the chat, for a member who never opened the Editor window: app.status
#                              show prints the block when no BEFORE YOU PLAN one is due. Asked once - the ledger remembers the answer
LONG = "long_video"          # (2026-11-30) BEFORE a video is planned, when its footage would take long on this PC (app.status show
#                              prints the block under the ESTIMATE): the time-savers that fit THIS member and THIS video - the map's
#                              "long_video" places, "why_long" lines ({estimate}) and "yes_long" steps. Only what the member alone can
#                              do (proxies, a free key): more photos was on by itself for a long video 2026-12-01 .. 05 (studio/brain.py
#                              BY_ITSELF - off since 2026-12-05: the member's word only, never suggested here; the tip after a slow
#                              video only where the default is "today" since 2026-12-08 - photo_nudge)
OWN = {"long_video": "long", "video_start": "start"}   # a quiet moment's own words in the map: "say_<x>" / "why_<x>" / "yes_<x>"
SCRATCH = ("_", ".", "zz_", "zz-")           # the tool's own scratch projects and its self-tests': never a suggestion, never counted
# A SLOW VIDEO (the owner, 2026-11-30: the suggestions "should be cutting slow video finish with everything we built"): when the
# footage step of the video just finished worked for SLOW_MIN minutes or more - or SLOW_SHOTS shots or more at SLOW_SHOT_MIN minutes
# a shot or more (a PC with download lanes does about half a minute) - the answer for "something never used" is what cuts that
# time: an answer's "slow" places (the map) are used instead of its "after" ones, and its "why_slow" line says the time it took.
SLOW_MIN = 60
SLOW_SHOT_MIN, SLOW_SHOTS = 1.0, 20


# ---------------------------------------------------------------- files
def _j(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:                                       # noqa: BLE001 - a missing / half-written file is "nothing there"
        return default


def load_map():
    m = _j(MAP, {}) or {}
    return m if isinstance(m, dict) and isinstance(m.get("features"), list) else {"features": [], "ask": {}}


def _ledger_path():
    return os.path.join(PROJ, ".suggest.json")


def ledger():
    d = _j(_ledger_path(), {})
    d = d if isinstance(d, dict) else {}
    d.setdefault("n", 0); d.setdefault("f", {}); d.setdefault("i", {})
    return d


def _save(d):
    try:
        os.makedirs(PROJ, exist_ok=True)
        tmp = _ledger_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
        os.replace(tmp, _ledger_path())
    except OSError:                                         # a read-only disk: the suggestion still shows, it is only not remembered
        pass


# ---------------------------------------------------------------- what this member already uses (cheap, read-only)
_CACHE = {}


def _jobs():
    """[(slug, job.json)] of the newest 600 projects - read once per process"""
    if "jobs" not in _CACHE:
        rows = []
        try:
            names = [n for n in os.listdir(PROJ) if not n.startswith(SCRATCH)]
        except OSError:
            names = []
        ps = []
        for n in names:
            p = os.path.join(PROJ, n, "job.json")
            try:
                ps.append((os.path.getmtime(p), n, p))
            except OSError:
                pass
        for _, n, p in sorted(ps, reverse=True)[:600]:
            j = _j(p)
            if isinstance(j, dict):
                rows.append((n, j))
        _CACHE["jobs"] = rows
    return _CACHE["jobs"]


def _job(slug):
    return next((j for n, j in _jobs() if n == slug), None) or _j(os.path.join(PROJ, slug or "-", "job.json"), {}) or {}


def _any(*parts):
    return bool(glob.glob(os.path.join(ROOT, *parts)))


def _ap(*parts):
    return os.path.join(os.environ.get("RONA_AUTOPILOT_DIR") or os.path.join(ROOT, "library", "autopilot"), *parts)


def _post_mark(c):
    """this video's entry of projects/<slug>/out/post.json (studio/videopost.py): scheduled, posted, on the queue or taken off"""
    pj = _j(os.path.join(PROJ, c.get("slug") or "-", "out", "post.json"), {})
    if not isinstance(pj, dict):
        return False
    f = os.path.basename((c.get("video") or "").replace("\\", "/"))
    rows = [pj.get(f)] if f and f in pj else list(pj.values()) if not f else []
    return any(isinstance(e, dict) and any(e.get(k) for k in ("slot", "link", "want", "up", "nope")) for e in rows)


def _c_long(c):
    j = c.get("job") or _job(c.get("slug"))
    o = j.get("options") or {}
    return bool(j) and j.get("kind") not in KINDS and not o.get("sample") and str(o.get("style") or "") not in NO_FAST


def _c_no_gemini(c):
    from studio import gemkeys                              # (what studio.preflight's GEMINI KEY line reads - no network, no key shown)
    return not gemkeys.keys()


def _footage(c):
    """the footage time of the video just finished - a moment with no video (an update, "what am I missing?"): the last finished
    one - as studio.footage.times gives it: {"minutes", "shots", "runs", "proxies", ...}; {} = not recorded. Read once a question"""
    if "_foot" not in c:
        c["_foot"] = {}
        try:
            slug = c.get("slug") or next((n for n, j in _jobs() if j.get("status") == "done" and j.get("kind") not in KINDS), None)
            if slug:
                from studio import footage as FP
                c["_foot"] = FP.times(slug, proj=PROJ) or {}
        except Exception:                                   # noqa: BLE001 - cannot tell = not slow
            pass
    return c["_foot"]


def _c_fits_image_first(c):
    """may THIS request still take image-first: its style allows it and it is not on yet (no request in hand: yes)"""
    j = c.get("job") or (_job(c["slug"]) if c.get("slug") else {})
    o = j.get("options") if isinstance(j, dict) and isinstance(j.get("options"), dict) else {}
    if not o.get("style"):
        return c.get("event") != LONG                       # (before a plan the style is known: none = Rona Studio's own style)
    if o.get("image_first") or "mix" in o:             # (2026-12-04: its own mix - studio/mix.py - is its clips-and-photos choice)
        return False
    try:
        from studio import styles as S
        return bool(S.image_first_ok(o.get("style")))
    except Exception:                                       # noqa: BLE001 - cannot tell = do not offer it
        return False


def _c_image_first_any(c):
    """the member chose their clips and photos before - their own more-photos yes on a request (the brain's: no), a request's own mix,
    a saved one (studio/mix.py, 2026-12-04) or the CLIPS AND PHOTOS question answered, "keep" too (2026-12-05): the more-photos tip
    (it offers the Designed mix) is never offered again then"""
    if any((j.get("options") or {}).get("image_first") is True and (j.get("options") or {}).get("image_first_by") != "brain"
           or "mix" in (j.get("options") or {}) for _, j in _jobs()):
        return True
    from studio import mix as MX
    return MX.saved(PROJ) is not None or MX.asked(PROJ) is not None


def _c_photo_nudge(c):
    """the studio may suggest more photos (studio/mix.py ASK - off 2026-12-05..08, the owner then: "member should choose to turn it
    on by themselve since rnow its basic") - (2026-12-08) only where a request with no choice follows "today" (the kill switch
    RONA_MIX_DEFAULT=today, RONA_BALANCE=0): on the auto default the mix already sets the photos and Designed may be more clips"""
    try:
        from studio import mix as MX
        return bool(MX.ASK) and MX.resolve(None, PROJ)[0] == "today"
    except Exception:                                       # noqa: BLE001 - cannot tell = do not offer it
        return False


def _c_slow(c):
    if c.get("event") == LONG:                              # (the estimate says THIS video is the long one)
        return True
    f = _footage(c)
    m, n = float(f.get("minutes") or 0) - float(f.get("topup") or 0), int(f.get("shots") or 0)   # (2026-12-02 review: THE BALANCE's
    return m >= SLOW_MIN or (n >= SLOW_SHOTS and m / n >= SLOW_SHOT_MIN)   # clip top-up spent the unused budget on purpose - never slow)


def _c_no_proxy(c):
    from studio import netproxy                             # (the saved download lanes - no network, nothing shown)
    return not any(ln.get("proxy") for ln in netproxy.lanes())


def footage_words(c):
    """"3 h 05 for 273 shots" - the {footage} of a why_slow line ('' when the time is not known)"""
    f = _footage(c)
    if not f.get("minutes"):
        return ""
    from studio import footage as FP
    return f"{FP.dur(f['minutes'])} for {f['shots']} shots"


CHECKS = {
    "posted": _post_mark,
    "thumb_ai": lambda c: bool(glob.glob(os.path.join(PROJ, c.get("slug") or "-", "out", "thumbnail", "*_yt*.jpg"))),
    "editor_any": lambda c: bool(glob.glob(os.path.join(PROJ, "*", "out", "premiere"))),
    "linked": lambda c: bool((_j(_ap("link.json"), {}) or {}).get("linked")),
    "link_asked": lambda c: any((_j(_ap("link.json"), {}) or {}).get(k) for k in ("linked", "later")),
    "autopilot_on": lambda c: bool((_j(_ap("state.json"), {}) or {}).get("on")) or bool(glob.glob(_ap("runs", "*.json"))),
    "blueprint": lambda c: _any("library", "nichereverse", "*", "report.md"),
    "niche_runs": lambda c: _any("library", "nichefinder", "runs", "*") or _any("library", "nichefinder", "start", "*")
    or _any("library", "nichereverse", "*", "report.md"),
    "voice": lambda c: _any("user_voices", "*", "meta.json"),
    "scripts": lambda c: _any("script_lab", "scripts", "*", "meta.json"),
    "own_style": lambda c: _any("user_styles", "*", "theme.py"),
    "anim_style": lambda c: _any("user_styles", "ab_*"),
    "ai_images": lambda c: bool(glob.glob(os.path.join(PROJ, "*", "ai_broll"))),
    "waiting2": lambda c: sum(1 for n, j in _jobs() if j.get("status") == "waiting" and n != c.get("slug")) >= 2,
    "no_videos": lambda c: not any(j.get("status") == "done" for _, j in _jobs()),
    "long": _c_long,
    "editor_used": lambda c: os.path.exists(os.path.join(PROJ, ".editor_seen")) or bool(glob.glob(os.path.join(PROJ, "*", "_editor")))
    or bool(glob.glob(os.path.join(PROJ, "*", "editor_notes.json"))),          # (.editor_seen: they opened the window - app/editor.py seen)
    "nichewin_used": lambda c: os.path.exists(os.path.join(PROJ, ".nicheapp_seen")),   # (.nicheapp_seen: they opened the Niche window - app/nicheapp.py seen)
    "shortcut_made": lambda c: "editor" in (_j(os.path.join(PROJ, ".shortcuts.json"), {}) or {}),      # (app/shortcut.py: its icon was made here)
    "shortcut_can": lambda c: os.name == "nt" or sys.platform == "darwin",
    "match_fast": lambda c: __import__("studio.footage", fromlist=["x"]).settings()["match"] == "fast",
    "no_gemini": _c_no_gemini,
    "slow_video": _c_slow,
    "no_proxy": _c_no_proxy,
    "image_first_any": _c_image_first_any,                                    # (the member's own choice - the brain's: no)
    "image_first_fits": _c_fits_image_first,
    "photo_nudge": _c_photo_nudge,                                            # (2026-12-08: only where the default is "today")
    "appeal_any": lambda c: _any("appeals", "*", "appeal.json"),
}


def check(name, c):
    """one named check; "kind:<k>" = a request of that desk exists. A check that fails to run answers False (cannot tell)"""
    try:
        if name.startswith("kind:"):
            return any(j.get("kind") == name[5:] for _, j in _jobs())
        fn = CHECKS.get(name)
        return bool(fn(c)) if fn else False
    except Exception:                                       # noqa: BLE001
        return False


# ---------------------------------------------------------------- who is in line
def _item(c):
    return str(c.get("video") or c.get("slug") or c.get("item") or "").replace("\\", "/").strip("/") or None


def _quiet_reason(f, c, led, now):
    """why this answer is NOT in line right now (None = it is)"""
    key = f["key"]
    if any(not check(n, c) for n in f.get("needs") or []):
        return "needs"
    if f.get("used") and check(f["used"], c):
        return "used"
    if f.get("plain"):
        return None
    e = led["f"].get(key) or {}
    it = _item(c)
    if f.get("item") and it and (led["i"].get(f"{key}@{it}") or {}).get("said"):
        return "answered for this one"
    if f.get("told") and (c.get("job") or (_job(c["slug"]) if c.get("slug") else None) or {}).get(f["told"]):
        return "told for this one"                          # (2026-12-02) its own start gave this advice already (the map's "told")
    if (f.get("kind") == "try" or f.get("once")) and e.get("yes"):
        return "started before"
    return _said_reason(f, e, int(led.get("n") or 0), now)


def _said_reason(f, e, n, now):
    """the member's own answers that keep this answer quiet now - a no, "later", passed over (e: its ledger entry; n: the finishes
    counted) -> the reason, None = none does. A yes is the caller's ("started before"). One place for the numbers: the question
    (_quiet_reason) and declined() both read them here"""
    if f.get("kind") == "try" or f.get("once"):
        if f.get("once") and e.get("said") in ("no", "none"):
            return "asked once"
        if int(e.get("no") or 0) >= NO_EVER:
            return "no twice"
    if e.get("said") == "no":
        if f.get("kind") == "try":
            if n - int(e.get("said_ev") or 0) < NO_EVENTS or now - float(e.get("said_at") or 0) < NO_DAYS * 86400:
                return "no, not long ago"
        elif int(e.get("no_row") or 0) >= STEP_NO and n - int(e.get("said_ev") or 0) < STEP_MUTE:
            return "no several times"
    if e.get("said") == "later" and n - int(e.get("said_ev") or 0) < LATER_EVENTS and now - float(e.get("said_at") or 0) < LATER_DAYS * 86400:
        return "later"
    if f.get("kind") == "try":
        sk = int(e.get("skip") or 0)
        if sk >= SKIP_EVER:
            return "never picked"
        if sk and n - int(e.get("ev") or 0) < 2 * sk:
            return "not picked, its turn comes back"
    return None


def declined(key, now=None):
    """(2026-12-02, the token audit's S6) the member's own word against this answer right now, for a line outside the question that
    makes the same offer (studio/gemkeys.py: the GEMINI KEY line before a long video): suggestions turned off, or their answers keep
    it quiet - a no, "later", passed over (the question's own numbers: _said_reason). Their last word a yes = no decline (they
    wanted it: a reminder helps). An answer not on the map: False. Main's refused() (the LANES TIP of studio/lanecheck.py) is the
    other such reader and differs on purpose: it counts only their no (for good), a "later" inside its days and suggestions off -
    a pass-over is no no there (more_lanes is asked once); here a pass-over counts too, with the question's own numbers, because
    the gemini_key question itself comes back"""
    led = ledger()
    if led.get("off"):
        return True
    f = next((x for x in load_map()["features"] if x.get("key") == key), None)
    e = led["f"].get(key) if isinstance(led["f"].get(key), dict) else {}
    if not f or e.get("said") == "yes":
        return False
    return _said_reason(f, e, int(led.get("n") or 0), time.time() if now is None else now) is not None


def is_slow(c):
    """was the footage step of this video a slow one (SLOW_MIN / SLOW_SHOT_MIN)? Asked once a question"""
    if "_slow" not in c:
        c["_slow"] = check("slow_video", c)
    return c["_slow"]


def place(f, event, slow=False):
    """this answer's place in line at this moment (None = it does not fit it): its "slow" place when the video's footage step was a
    slow one and the map gives it one, else its "after" place"""
    s = f.get("slow") if slow else None
    if isinstance(s, dict) and event in s:
        return s[event]
    a = f.get("after")
    return a.get(event) if isinstance(a, dict) else None


def pick(event, c, led=None, now=None, limit=MAX):
    """the answers for this moment, in order: up to STEPS next steps for the thing just made, then what this member never used -
    after a slow video, what cuts its time first (place)"""
    led = led if led is not None else ledger()
    now = time.time() if now is None else now
    slow = is_slow(c)
    at = lambda f: place(f, event, slow)
    rows = [f for f in load_map()["features"] if at(f) is not None]
    rows = sorted((f for f in rows if _quiet_reason(f, c, led, now) is None), key=lambda f: (at(f), f["key"]))
    steps = [f for f in rows if f.get("kind") != "try"]
    tries = [f for f in rows if f.get("kind") == "try"]
    out = steps[:STEPS if tries else limit]
    out += tries[:limit - len(out)]
    out += [f for f in steps if f not in out][:limit - len(out)]
    if all(f.get("plain") for f in out):                    # only "Render on this PC" is left: there is nothing to ask
        return []
    return sorted(out, key=lambda f: (f.get("kind") == "try", at(f), f["key"]))


def why_of(f, c):
    """the one line under the button: after a slow video its "why_slow" line with the time the footage really took ({footage})"""
    own = OWN.get(c.get("event"))
    if own and f.get("why_" + own):
        return f["why_" + own]
    w = f.get("why_slow")
    if w and is_slow(c):
        t = footage_words(c)
        if t or "{footage}" not in w:
            return w.replace("{footage}", t)
    return f["why"]


def wants(key):
    """did this member say yes to this answer, and not no since? (app.status show: a member who said yes to the Editor window gets
    it opened at every next video's start)"""
    e = ledger()["f"].get(key) or {}
    return bool(e.get("yes")) and e.get("said") == "yes" and not ledger().get("off")


def refused(key, now=None):
    """did this member turn this answer down themselves: their no to it (said <key> no), a "later" that still holds - or all
    suggestions off? Not "asked once and not picked": picking another answer of a question is no no to this one (the question
    itself is still never asked twice - _quiet_reason). (studio.lanecheck: the no-proxy line of a video's start is the advice
    of more_lanes - their no to one is their no to both, so it is never met by the same advice in other words)"""
    led = ledger()
    if led.get("off"):
        return True
    e = led["f"].get(key) or {}
    if e.get("said") == "no" or int(e.get("no") or 0) >= NO_EVER:
        return True
    return e.get("said") == "later" and (time.time() if now is None else now) - float(e.get("said_at") or 0) < LATER_DAYS * 86400


def put_since(key, since):
    """was this answer put to the member - shown in a question, or answered - at or after that time? (studio.lanecheck: since =
    when a request was made - its own BEFORE YOU PLAN question offered more lanes: no LANES TIP console line at its start)"""
    e = ledger()["f"].get(key) or {}
    try:
        return float(since) > 0 and max(float(e.get("at") or 0), float(e.get("said_at") or 0)) >= float(since)
    except (TypeError, ValueError):
        return False


def _fill(text, c):
    slug, video = c.get("slug"), (c.get("video") or "").replace("\\", "/")
    if slug:
        text = text.replace("<slug>", slug)
    if video:
        text = text.replace("<video>", video)
    if c.get("item"):
        text = text.replace("<id>", str(c["item"]))
    return text


def block(event, slug=None, video=None, job=None, record=True, now=None, item=None, extra=None):
    """the NEXT STEP block of this moment as lines ([] = nothing to ask). record: count it and remember what was shown. item: what
    was just made when it is no project (a style, a script, a voice id). extra: this moment's own words ({"estimate": "3.5 h"}
    for LONG - the footage time the ESTIMATE gave)"""
    if os.environ.get("RONA_NO_SUGGEST") or str(slug or "").startswith(SCRATCH):
        return []
    led = ledger()
    if led.get("off"):
        return []
    c = {"slug": slug, "video": video, "job": job if isinstance(job, dict) else None, "item": item, "event": event}
    c.update(extra or {})
    j = c["job"] or (_job(slug) if slug else {})
    if (j.get("options") or {}).get("autopilot"):           # Autopilot's own video: its ready card speaks for it
        return []
    now = time.time() if now is None else now
    if record and event not in QUIET:
        led["n"] = int(led.get("n") or 0) + 1
    rows = pick(event, c, led, now)
    if not rows:
        if record:
            _save(led)
        return []
    m = load_map()
    q = ((m.get("ask") or {}).get(event) or "What should I do next?").replace("{estimate}", str(c.get("estimate") or "a long time"))
    head = ("BEFORE YOU PLAN - this video is a long one on this PC: ask this now, BEFORE the plan, as ONE question with reply buttons "
            "(the member's language; the first answer is the recommended one; the last button is \"No, make it as it is\"). What is on "
            "by itself needs no question: the community library first, a real photo before any empty shot, "
            + ("more photos for a long video, " if __import__("studio.brain", fromlist=["x"]).BY_ITSELF else "")
            + "two clean takes from one clip when a source cuts inside:" if event == LONG else
            "BEFORE YOU START - they have never opened the Editor window: ask this ONCE now, with your first message about this "
            "video, as ONE question with reply buttons (the member's language; the last button is \"No, just make it\"). Whatever "
            "they answer, make the video as usual, right away:" if event == START else
            "NEXT STEP - ask this now, in the same message as your report, as ONE question with reply buttons (the member's language; "
            "the first answer is the recommended one; the last button is \"Nothing now\"):")
    out = [head, f"  \"{q}\""]
    for i, f in enumerate(rows, 1):
        new = " (they have never used it)" if f.get("kind") == "try" else ""
        own = OWN.get(event)
        out.append(f"   {i}. {f.get('say_' + own) if own and f.get('say_' + own) else f['say']}{new} - {why_of(f, c)}")
        out.append(f"      on yes [{f['key']}]: {_fill(f.get('yes_' + own) if own and f.get('yes_' + own) else f['yes'], c)}")
    out.append("  Their answer: python -m studio.suggest said <key> yes   |   Nothing now: python -m studio.suggest said none   "
               "(a no is remembered: never ask it again yourself)")
    waiting = sum(1 for n, jj in _jobs() if jj.get("status") == "waiting" and n != slug)
    if waiting and event.endswith("_done"):
        out.append(f"  ({waiting} more request(s) wait: in a batch queue ask this once, after the last one)")
    if record:
        for f in rows:
            if f.get("plain"):
                continue
            e = led["f"].setdefault(f["key"], {})
            e["shown"] = int(e.get("shown") or 0) + 1
            e["ev"], e["at"] = led["n"], now
        led["last"] = {"event": event, "item": _item(c), "keys": [f["key"] for f in rows], "at": now}
        _save(led)
    return out


def emit(event, slug=None, video=None, job=None, item=None):
    """print the block (the finish commands call this inside a try: a suggestion never stops a delivery)"""
    lines = block(event, slug=slug, video=video, job=job, item=item)
    for ln in lines:
        print(ln)
    return bool(lines)


def event_of(job):
    """the moment a finished request is: its desk's own, a 60-second sample, else a finished video"""
    j = job if isinstance(job, dict) else {}
    if j.get("kind") in KINDS:
        return KINDS[j["kind"]]
    return "sample_done" if (j.get("options") or {}).get("sample") else "video_done"


# ---------------------------------------------------------------- the member's answer
def said(key, answer="yes", now=None):
    """remember the answer: yes | no | later to one answer of the last block; key "none" = Nothing now (every answer of the block
    steps back). -> a line for Claude"""
    led = ledger()
    now = time.time() if now is None else now
    feats = {f["key"]: f for f in load_map()["features"]}
    last = led.get("last") or {}
    shown = [k for k in last.get("keys") or [] if k in feats and not feats[k].get("plain")]
    it = last.get("item")
    n = int(led.get("n") or 0)

    def mark(k, a):
        f, e = feats[k], led["f"].setdefault(k, {})
        if a in ("yes", "no", "later"):
            e["said"], e["said_ev"], e["said_at"] = a, n, now
        if a == "yes":
            e["yes"] = int(e.get("yes") or 0) + 1; e["no_row"] = 0; e["skip"] = 0
        elif a == "no":
            e["no"] = int(e.get("no") or 0) + 1; e["no_row"] = int(e.get("no_row") or 0) + 1
        elif a == "skip":
            e["skip"] = int(e.get("skip") or 0) + 1
            if f.get("once"):
                e["said"], e["said_ev"], e["said_at"] = "none", n, now
        if f.get("item") and it and a in ("yes", "no", "skip"):
            led["i"][f"{k}@{it}"] = {"said": "no" if a == "skip" else a, "at": now}
            for old in sorted(led["i"], key=lambda x: led["i"][x].get("at") or 0)[:-400]:     # (the newest 400 are enough)
                led["i"].pop(old, None)

    if key in ("none", "nothing", "-"):
        for k in shown:
            mark(k, "skip")
        _save(led)
        return "noted: nothing now" + (f" ({', '.join(shown)} step back)" if shown else "")
    if key not in feats:
        raise SystemExit(f"no such answer: {key} (python -m studio.suggest moments lists them)")
    if answer not in ("yes", "no", "later"):
        raise SystemExit("the answer is yes, no or later")
    mark(key, answer)
    if answer == "yes" and key in shown:                    # (2026-12-02) a yes said outside the block (an offer made in a line: the
        for k in shown:                                     # LANES TIP, the footage step's) leaves the block's other answers as they are
            if k != key:
                mark(k, "skip")
    _save(led)
    f = feats[key]
    return (f"noted: {key} = {answer}" + (f" - now: {f['yes']}" if answer == "yes" else
                                           " - it is not asked again soon" if answer == "no" else " - it comes back in a few days"))


# ---------------------------------------------------------------- "what am I missing?"
def missing(c=None):
    """every try-feature this member has not used and not started, in the idle order: [(feature, why it is quiet or None)]"""
    c = {} if c is None else c
    led, now = ledger(), time.time()
    out = []
    for f in sorted(load_map()["features"], key=lambda f: ((f.get("after") or {}).get("idle", 500), f["key"])):
        if f.get("kind") != "try":
            continue
        why = _quiet_reason(f, c, led, now)
        if why in ("used", "started before", "needs"):
            continue
        out.append((f, why))
    return out


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return 0
    cmd, rest = a[0], a[1:]
    opt = lambda k: rest[rest.index(k) + 1] if k in rest and rest.index(k) + 1 < len(rest) else None
    if cmd == "next":
        if not rest or rest[0].startswith("-"):
            raise SystemExit("usage: python -m studio.suggest next <moment> [--slug <slug>] [--video <file>]")
        slug = (opt("--slug") or "").replace("\\", "/").strip("/").removeprefix("projects/") or None
        lines = block(rest[0], slug=slug, video=opt("--video"))
        print("\n".join(lines) if lines else "nothing to suggest at this moment (python -m studio.suggest list shows what is left)")
        return 0
    if cmd == "said":
        if not rest:
            raise SystemExit("usage: python -m studio.suggest said <key> yes|no|later   |   said none")
        print(said(rest[0], rest[1] if len(rest) > 1 else "yes")); return 0
    if cmd in ("off", "on"):
        led = ledger(); led["off"] = cmd == "off"; _save(led)
        print("suggestions are OFF (python -m studio.suggest on brings them back)" if cmd == "off" else "suggestions are ON"); return 0
    if cmd == "list":
        c = {}
        rows = missing(c)
        if not rows:
            print("this member has used or answered everything on the map"); return 0
        print(f"NOT USED YET ({len(rows)}) - say them in plain words, the first ones first; never read the whole list out unasked:")
        for f, why in rows:
            print(f"  - {f['say']}: {why_of(f, c)}" + (f"   [{f['key']}{' - ' + why if why else ''}]"))
        lines = block("idle", record=True)
        if lines:
            print(); print("\n".join(lines))
        return 0
    if cmd == "moments":
        m = load_map()
        evs = sorted({e for f in m["features"] for e in (f.get("after") or {})})
        for ev in evs:
            fs = sorted((f for f in m["features"] if ev in (f.get("after") or {})), key=lambda f: f["after"][ev])
            print(f"{ev}: " + ", ".join(f"{f['key']}{'' if f.get('kind') == 'try' else '*'}" for f in fs))
        print("(* = a next step for the thing just made; the others = something never used)")
        return 0
    raise SystemExit(f"unknown command {cmd} (next | said | list | off | on | moments)")


if __name__ == "__main__":
    try:
        from studio.progress import live_output
        live_output()
    except Exception:                                       # noqa: BLE001
        pass
    sys.exit(main(sys.argv[1:]))
