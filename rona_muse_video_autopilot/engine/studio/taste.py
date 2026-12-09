# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Reaper Intelligence, Phase 1 - "Say it once": the member's lasting edit preferences, in their own words (BETA, 2026-11-23).

The member says once how they like their edits - "always calm piano music", "never that quote wall again", "slower cuts in my
history videos" - and Claude stores it here (`add`, the reaper-intelligence skill). Every later LONG video follows it, on every
path (the console, the page, Autopilot): Gemini's plan (studio.plan_gemini make_plan) and the Claude planner / graphics agents
(studio.plan_agents) get the lines after the member's rules, a never-animation is dropped in code (plan_gemini.finish,
plan_agents._gfx_row), the sound brief gets the sound lines (studio.sounddesign.member_rules), `app.status show` prints them and
`done` names what was applied. Shorts Studio, Stickman, 3D Doc, Head Cast and Clipping Farm plan elsewhere: in this BETA only
their sound pass reads it (member_rules).
Who wins, everywhere: the house rules (literal footage, clean cuts, licences, no logos) > the member's latest message > this
request's rules > the taste > the style's defaults.

  python -m studio.taste add "<their words>" --area graphics|pace|footage|sound|other [--video <slug> | --niche "<words>" | --all]
                             [--never <template>] [--style <style id>]      -> the one line Claude says ("Remembered for ...")
  python -m studio.taste list [--video <slug>]                 what is remembered (for that video: what it follows)
  python -m studio.taste forget <id>|last|--all [--undo]       forgotten lines stay hidden for --undo; a video already planned
                                                               keeps a forgotten line until `refresh <slug>` (then graphics / sound)
  python -m studio.taste block <slug> [plan|graphics|sound|show]   the block one reader gets (show: every line, no cap) - a look
                                                               only: it is never noted as read by that reader
  python -m studio.taste refresh <slug>                        that video follows the taste of NOW (its snapshot written again)

THE STORE: library/taste/taste.json (git-ignored: library/*/*; RONA_TASTE_DIR moves it - the tests), this PC only. Written only
through studio.jsonio, the My feeds way (nichefeed._put): jsonio.locked(), a strict read, then write_json - one change at a time
across threads and processes; a read that fails never shrinks the file (refused: raised, nothing written; broken: moved aside to
taste.broken-<time>.json, never written over).
  {"v": 1, "items": [<item>], "told": "<YYYY-MM-DD the member first heard of it - or first used it: add sets it>" or "",
   "undo": [<the ids of the last forget>]}
  item: id, text (the member's own words, at most 200 characters), area (graphics | pace | footage | sound | other), never (a
  template name the member never wants, or null), niche (a niche key - smartlib.niche_of -, or "*" = all their long videos),
  label (the niche's words), style (the style it was said for, or null), by "member", src "chat", slug (the video it was said on,
  or null), made (epoch s), hidden (forgotten, kept for --undo). At most 60 live items (the oldest goes first, gta6.add_note's
  rule) + 60 forgotten ones.
WHERE A LINE REACHES: `--video <slug>` = that video's niche (smartlib.niche_of: the request's niche, its channel, the member's own
style; none known = "*"), `--niche "<words>"` = "niche:" + smartlib._norm(words), `--all` (or no target) = "*". A video gets
the lines of its own niche key + the "*" ones.
THE SNAPSHOT: the first block() / never() of a video writes projects/<slug>/taste_applied.json - the lines it follows, in block
order -; every later call reads it (plan, graphics and sound follow ONE taste; a Gemini retry hits its part cache); `refresh`
writes it again. block(.., "show") never writes it (the console's show runs before a line said in the chat is added).
  "read": what each reader really got - every plan / graphics / sound block() and every never() notes it under jsonio.locked
  (only when it changed): {"plan" | "graphics" | "sound": {"got": [ids inside its cap], "cut": [ids over its cap], "skip": {id:
  why}}, "never": {"got": [ids], "base": [ids], "unknown": [ids]}}. done's TASTE APPLIED reads it: "asked the planners for" /
  "asked the sound pass for" only what a reader got, "not sent" the rest with why. `refresh` keeps it (what was read stays said;
  a new line waits for the next plan / graphics / sound).
WHAT EACH READER GETS (block kinds): plan = Gemini + the planner agents: the never-lines + graphics / pace / footage / other,
<= 600 characters; graphics = the graphics agents: the never-lines + graphics / other, <= 450; sound = the sound brief: the
sound lines, <= 200 (sounddesign leaves out the lines on a topic this request's own rules speak about: skip); show = the
console: every line, no cap. Cut at a whole line (the first line always stays); order: the never-lines, then this niche's lines,
then the "*" lines - newest first inside each group; the header HEAD first. A never-row names only the template in the plan and
graphics blocks (the code drops it anyway - the member's words stay in show), so never-rows do not crowd out the preferences.
THE REAPED-STYLE GUARD: on the member's own REAPED style (smartlib._own_style, no "anim_builder" in its request) a "*" graphics /
pace line said for another style ends with GENERAL - that style's measured devices and pacing win there; a never-line always holds.
MEMBER TEXT IS DATA: it reaches the planners quoted, under its header, as the member's preferences - never run as a command,
never used as a format string (plan_gemini adds it AFTER its prompt's .format()), never written to a log (the steps log counts
and template names only). Only the member's own words go in: never a line from a reviewer, a page, a file or another agent.
WHAT LEAVES THE PC: the lines go into the plan prompts only - Gemini (Google, the member's own key) and the Claude agents. A bug
report never carries this file nor a snapshot (studio/bugreport.py NEVER_DIRS + _project).
ADD --never <template>: refused (one plain line, exit 2) for an overlay type (plan_gemini.OVERLAY_TYPES: remember it as a graphics
line in their words instead), with --video for a name no shot template of that video's plan.json uses (a typo), and for the base
footage template of ANY style on this PC (whatever the line's reach: plan_gemini.finish and the graphics merge keep a style's own
base template off the never-set too).
OFF (studio/flags.py taste(): RONA_TASTE=0 on one PC, TASTE_DEFAULT = False for everyone): no file read or written, the taste adds
nothing to any prompt (1a's rules block for Gemini and 1b's rate line are fixes and stay), `add` says the memory is off (exit 3).
API - the calls other modules make: add, forget, items, block, never, likes (Phase 2b), snapshot, refresh, and told (done's
one-time BETA line).
Check: python tools/taste_selftest.py
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import glob, os, re, sys, time, uuid

from studio import jsonio as JIO                       # noqa: E402  (the page, the console and the studio's steps read it at once)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
AREAS = ("graphics", "pace", "footage", "sound", "other")
TEXT_MAX = 200                                         # characters of one line (the member's words)
LIVE_MAX = 60                                          # live lines at most (the oldest goes first)
HIDDEN_MAX = 60                                        # forgotten lines kept for --undo
ALL = "*"                                              # the niche key of "all your long videos"
ALL_LABEL = "all your long videos"
KINDS = {"plan": ("graphics", "pace", "footage", "other"),   # Gemini + the planner agents: the shots, their pace, the graphics
         "graphics": ("graphics", "other"),                  # the graphics agents: only the graphics are theirs
         "sound": ("sound",),                                # the sound brief (sounddesign.member_rules)
         "show": AREAS}                                      # the console: everything
NEVER_KINDS = ("plan", "graphics", "show")             # a never-line reaches the template choosers (and the console)
CAPS = {"plan": 600, "graphics": 450, "sound": 200}     # characters of the lines, cut at a whole line (show: no cap)
HEAD = ("THE MEMBER'S TASTE (remembered from earlier edits - this request's rules win where they differ; the house rules always "
        "win):")
GENERAL = "(general - this style's measured devices and pacing win)"
SNAP = "taste_applied.json"
TELL = ("TASTE (BETA): tell the member once, in one line: 'Tell me once how you like your edits (music, animations, pacing) - "
        "I'll remember it for every next video.'")
OFF_LINE = "The memory is off on this PC (RONA_TASTE=0): nothing was remembered."
_SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
_TPL = re.compile(r"[a-z][a-z0-9_]{1,80}")
_MISSING = object()


class TasteError(RuntimeError):
    """one plain line for Claude to say (the CLI prints it, exit 2; the memory off: exit 3)"""


def on():
    """the taste is on: studio/flags.py taste() (BETA, on by default; RONA_TASTE=0 = off on this PC)"""
    from studio import flags
    return flags.taste()


def _dir():
    return os.path.abspath(os.environ.get("RONA_TASTE_DIR") or os.path.join(ROOT, "library", "taste"))


def _path():
    return os.path.join(_dir(), "taste.json")


def _today():
    return time.strftime("%Y-%m-%d")


def _txt(s, n=TEXT_MAX):
    """the member's words as ONE line: printable, spaces collapsed, at most n characters (cut at a word when one is near)"""
    s = " ".join("".join(c if c.isprintable() else " " for c in str(s or "")).split())
    if len(s) > n:
        cut = s[:n + 1].rsplit(" ", 1)[0]
        s = (cut if len(cut) >= n * 0.6 else s[:n]).rstrip(" ,;:-")
    return s


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _item(it):
    """one stored line in its normal shape, or None (no id / no words: left out)"""
    if not isinstance(it, dict) or not isinstance(it.get("id"), str) or not _txt(it.get("text")):
        return None
    nv = it.get("never") if isinstance(it.get("never"), str) and _TPL.fullmatch(it["never"]) else None
    niche = str(it.get("niche") or ALL)
    s = lambda k: it[k] if isinstance(it.get(k), str) and it[k] else None   # noqa: E731
    return {"id": it["id"], "text": _txt(it["text"]), "area": it.get("area") if it.get("area") in AREAS else "other", "never": nv,
            "niche": niche, "label": _txt(it.get("label") or (ALL_LABEL if niche == ALL else niche), 80), "style": s("style"),
            "by": "member", "src": str(it.get("src") or "chat"), "slug": s("slug"), "made": _num(it.get("made")),
            "hidden": bool(it.get("hidden"))}


def _store(d):
    d = d if isinstance(d, dict) else {}
    return {"v": 1, "items": [x for x in map(_item, d.get("items") or []) if x], "told": str(d.get("told") or ""),
            "undo": [str(x) for x in (d.get("undo") or []) if isinstance(x, str)]}


def _read():
    """the store as the readers see it: missing / broken / refused = empty (a reader never stops a step)"""
    return _store(JIO.read_json(_path(), {}))


def _change(fn):
    """one change of taste.json -> fn(store)'s result: under jsonio.locked(), read strictly (a read that stays refused raises -
    nothing is written over the member's lines); a file that is no JSON store (hand-edited, half-written) is moved aside to
    taste.broken-<time>.json first, never written over"""
    p = _path()
    os.makedirs(_dir(), exist_ok=True)
    with JIO.locked(p):
        raw = JIO.read_json(p, _MISSING, strict=True)
        if (raw is _MISSING and os.path.isfile(p) and os.path.getsize(p) > 0) or (raw is not _MISSING and not isinstance(raw, dict)):
            JIO.replace(p, os.path.join(_dir(), f"taste.broken-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}.json"))
            raw = _MISSING
        d = _store({} if raw is _MISSING else raw)
        res = fn(d)
        JIO.write_json(p, d)
    return res


def _trim(d):
    """at most LIVE_MAX live lines (the oldest go first) and HIDDEN_MAX forgotten ones"""
    live = sorted((x for x in d["items"] if not x["hidden"]), key=lambda x: x["made"])
    hid = sorted((x for x in d["items"] if x["hidden"]), key=lambda x: x["made"])
    gone = {x["id"] for x in live[:max(0, len(live) - LIVE_MAX)]} | {x["id"] for x in hid[:max(0, len(hid) - HIDDEN_MAX)]}
    if gone:
        d["items"] = [x for x in d["items"] if x["id"] not in gone]
        d["undo"] = [i for i in d["undo"] if i not in gone]


# ------------------------------------------------------------------------------------------------ a video's niche, style, snapshot
def _root(slug, root=None):
    return root or os.path.join(PROJ, slug)


def _job(slug, root=None):
    j = JIO.read_json(os.path.join(_root(slug, root), "job.json"), {})
    return j if isinstance(j, dict) else {}


def _style_of(job):
    return str((job.get("options") or {}).get("style") or "").strip() or None


def _niche(slug, job):
    """(key, label) of a video's niche - smartlib.niche_of (the request's niche, its channel, the member's own style); none known
    (smartlib.NO_NICHE "") = ("*", ALL_LABEL): only the lines for all their long videos reach it"""
    try:
        from studio import smartlib as SL
        k, label = SL.niche_of(slug, job=job)
    except Exception:                                  # noqa: BLE001 - (no niche read: all their long videos)
        k, label = "", ""
    return (k, _txt(label or k, 80)) if k else (ALL, ALL_LABEL)


def _guard(job):
    """the style id when the video is in the member's own REAPED style (smartlib._own_style: a Video Reaper style or a NICHE MATCH
    tune - never a pack, never an Animation Builder style): there its measured devices and pacing beat a general line"""
    sid = _style_of(job)
    if not sid:
        return None
    try:
        from studio import smartlib as SL
        r = SL._own_style(sid)
    except Exception:                                  # noqa: BLE001
        return None
    return sid if isinstance(r, dict) and "anim_builder" not in r else None


def _ordered(its, key):
    """the live lines that reach a video of this niche key: the never-lines, then this niche's lines, then the "*" lines - newest
    first inside each group"""
    keys = (ALL,) if key == ALL else (key, ALL)
    live = sorted((it for it in its if not it["hidden"] and it["niche"] in keys), key=lambda it: -it["made"])
    return ([it for it in live if it["never"]] + [it for it in live if not it["never"] and it["niche"] != ALL]
            + [it for it in live if not it["never"] and it["niche"] == ALL])


def _fresh(slug, root=None):
    job = _job(slug, root)
    key, label = _niche(slug, job)
    return {"v": 1, "slug": slug, "made": round(time.time(), 3), "niche": key, "label": label, "style": _style_of(job),
            "guard": _guard(job), "items": _ordered(_read()["items"], key)}


def _snap_read(p):
    sn = JIO.read_json(p, None)
    if not isinstance(sn, dict) or sn.get("v") != 1 or not isinstance(sn.get("items"), list):
        return None
    sn["items"] = [x for x in map(_item, sn["items"]) if x and not x["hidden"]]
    return sn


def _ok_slug(slug):
    return bool(_SLUG.fullmatch(str(slug or "")))


def snapshot(slug, root=None, write=True):
    """the taste ONE video follows -> {v, slug, made, niche, label, style, guard, items (in block order)}, or None (taste off, no
    project name). Its first call with write=True writes projects/<slug>/taste_applied.json (only into a project folder that
    exists); every later call reads it - plan, graphics and sound follow one taste. write=False only reads (no snapshot yet: what
    one would take now). root = the project folder (default projects/<slug> of this studio; the planners pass their own)"""
    if not on() or not _ok_slug(slug):
        return None
    d = _root(slug, root)
    p = os.path.join(d, SNAP)
    sn = _snap_read(p)
    if sn is not None:
        return sn
    sn = _fresh(slug, root)
    if write and os.path.isdir(d):
        with JIO.locked(p):
            old = _snap_read(p)                        # (another step wrote it meanwhile: that one stays - one taste a video)
            if old is not None:
                return old
            JIO.write_json(p, sn)
    return sn


def refresh(slug, root=None):
    """the video follows the taste of NOW: its snapshot written again -> the snapshot (None when taste is off). A line the member
    said for the video in hand reaches its plan, graphics and sound only after this (then plan / graphics / sound it again)"""
    if not on():
        return None
    if not _ok_slug(slug) or not os.path.isdir(_root(slug, root)):
        raise TasteError(f"no video {slug!r} here (python -m app.status list)")
    p = os.path.join(_root(slug, root), SNAP)
    sn = _fresh(slug, root)
    with JIO.locked(p):
        old = _snap_read(p)                            # what the readers got stays said (a line planned before is still in its
        if old is not None and isinstance(old.get("read"), dict):   # plan.json); a new line waits for the next plan / graphics /
            sn["read"] = old["read"]                   # sound, which notes it again
        JIO.write_json(p, sn)
    return sn


def _record(slug, root, kind, rec):
    """the snapshot notes what one reader got (done's TASTE APPLIED reads it): read[kind] = rec - under jsonio.locked, written only
    when it changed, only into a snapshot that is there; never a stop"""
    p = os.path.join(_root(slug, root), SNAP)
    try:
        if not os.path.isfile(p):
            return
        with JIO.locked(p):
            sn = _snap_read(p)
            if sn is None:
                return
            rd = sn.get("read") if isinstance(sn.get("read"), dict) else {}
            if rd.get(kind) == rec:
                return
            sn["read"] = dict(rd, **{kind: rec})
            JIO.write_json(p, sn)
    except Exception:                                  # noqa: BLE001 - (a note that fails never stops a step: done says less)
        pass


def _q(t):
    return t.replace('"', "'")


def _pairs(sn, kind="show"):
    """the snapshot's lines one reader gets (KINDS / NEVER_KINDS) -> [(item, its row)], each row "- <area>: "<their words>"" - a
    never-line "- never the template <name>" (show: + (the member: "<their words>"); the planners need only the name, the code
    drops it anyway), the reaped-style guard's GENERAL on a "*" graphics / pace line said for another style; no cap"""
    out = []
    for it in (sn or {}).get("items") or []:
        if it["never"]:
            if kind in NEVER_KINDS:
                said = f' (the member: "{_q(it["text"])}")' if kind == "show" else ""
                out.append((it, f'- never the template {it["never"]}{said}'))
            continue
        if it["area"] not in KINDS[kind]:
            continue
        g = sn.get("guard")
        gen = bool(g) and it["niche"] == ALL and it["area"] in ("graphics", "pace") and it.get("style") != g
        out.append((it, f'- {it["area"]}: "{_q(it["text"])}"' + (" " + GENERAL if gen else "")))
    return out


def _lines(sn, kind="show"):
    """the rows of _pairs alone"""
    return [r for _, r in _pairs(sn, kind)]


def block(slug, kind="plan", root=None, write=None, skip=None, record=True, trim=None):
    """the taste block of one video for one reader -> HEAD + its lines, or "" (taste off, no line reaches this video). kind: plan
    (Gemini + the planner agents), graphics (the graphics agents), sound (the sound brief), show (the console: every line, no cap,
    never writes the snapshot) - the module text says which lines each gets. Cut at a whole line under CAPS (the first line
    always stays). write: None = the kind's own (show: no), False = read only (`app.status rules`). skip = fn(item) -> "" or why
    a line stays out of this reader (the sound brief: a topic this request's own rules speak about - they win). A reader's block
    (plan / graphics / sound, the snapshot written) notes what it got in the snapshot's "read" (done reads it); record=False = a
    look only (the console's `block`); trim = fn((item, row)) -> the row this reader gets (part of it), "" = none of it (the sound
    brief: only the line's clauses on a topic the request's rules leave free - 2026-11-24)"""
    if kind not in KINDS:
        raise ValueError(f"kind {kind!r}: one of {', '.join(KINDS)}")
    w = (kind != "show") if write is None else bool(write)
    sn = snapshot(slug, root, write=w)
    pairs, out = (_pairs(sn, kind) if sn else []), {}
    if skip is not None:
        whys = [(p, _safe(skip, p[0], "")) for p in pairs]
        out = {p[0]["id"]: str(y) for p, y in whys if y}
        pairs = [p for p, y in whys if not y]
    if trim is not None:
        kept = []
        for p in pairs:
            t = _safe(trim, p, p[1])
            if t:
                kept.append((p[0], t))
            else:
                out[p[0]["id"]] = "this request's rules speak about all it says - they win"
        pairs = kept
    got, cap = pairs, CAPS.get(kind)
    if cap and pairs:
        got, n = [], -1
        for p in pairs:
            if got and n + 1 + len(p[1]) > cap:
                break
            got.append(p)
            n += 1 + len(p[1])
    if sn and w and record and kind in CAPS:
        _record(slug, root, kind, {"got": [it["id"] for it, _ in got], "cut": [it["id"] for it, _ in pairs[len(got):]], "skip": out})
    return HEAD + "\n" + "\n".join(r for _, r in got) if got else ""


def never(slug, root=None, base=(), known=None):
    """the template names the member never wants in this video (its snapshot) -> a set (empty when taste is off). base = the video's
    style's base footage templates: never switched off (left out of the set - the plain footage every other shot stands on); known
    = fn(name) -> the name is a template some plan can hold (a typo is none). Notes what it took in the snapshot's "read" (done
    says "applied" only for those)"""
    sn = snapshot(slug, root, write=True)
    its = [it for it in (sn or {}).get("items") or [] if it["never"]]
    base = set(base or ())
    take = [it for it in its if it["never"] not in base]
    if sn:
        rec = {"got": [it["id"] for it in take], "base": [it["id"] for it in its if it["never"] in base]}
        if known is not None:
            rec["unknown"] = [it["id"] for it in take if not _safe(known, it["never"], True)]
        _record(slug, root, "never", rec)
    return {it["never"] for it in take}


def _safe(fn, x, default):
    """fn(x), or default when it raises (a caller's check never stops a reader)"""
    try:
        return fn(x)
    except Exception:                                  # noqa: BLE001
        return default


def items(slug=None, root=None, hidden=False):
    """the remembered lines, newest first ([] when taste is off): every live one; slug = the live ones that reach that video NOW
    (its niche + "*", in block order - not its snapshot); hidden=True = the forgotten ones (kept for --undo)"""
    if not on():
        return []
    its = sorted(_read()["items"], key=lambda it: -it["made"])
    if hidden:
        return [it for it in its if it["hidden"]]
    if slug:
        return _ordered(its, _niche(slug, _job(slug, root))[0])
    return [it for it in its if not it["hidden"]]


def likes(key):
    """(Phase 2b, the composer, reads it) the live lines that are no never-line, for one niche key and for all long videos -
    [item], newest first ([] when taste is off)"""
    if not on():
        return []
    keys = {key or ALL, ALL}
    return [it for it in sorted(_read()["items"], key=lambda it: -it["made"])
            if not it["hidden"] and not it["never"] and it["niche"] in keys]


def told(mark=False):
    """the day the member first heard of the taste ("" = never told; taste off: ""). mark=True = told today (written once)"""
    if not on():
        return ""
    t = _read()["told"]
    if t or not mark:
        return t

    def f(d):
        d["told"] = d["told"] or _today()
        return d["told"]
    return _change(f)


_BASES = []                                            # (once per process: the scan loads every style)


def _bases():
    """{template: style id} - the base footage templates of EVERY style on this PC (styles.available() -> plan_agents.base_templates;
    the 12 catalog styles have none): a never-line on one would strip the plain footage of that style's every shot, whatever the
    line's reach (--all, --niche). {} when they cannot be read. The scan's own prints (a member style that fails to load) stay out
    of the one line add says"""
    if not _BASES:
        import contextlib, io
        out = {}
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                from studio import styles as S, plan_agents as PA
                cat = {s["id"] for s in S.STYLES}
                for st in S.available():
                    if st.get("id") in cat:
                        continue
                    try:
                        for n in PA.base_templates(st):
                            out.setdefault(n, st["id"])
                    except Exception:                  # noqa: BLE001 - (a style that cannot be read: the others still count)
                        continue
        except Exception:                              # noqa: BLE001
            return {}
        _BASES.append(out)
    return _BASES[0]


def _plan_templates(slug, root=None):
    """the shot template types of a video's plan.json -> (they, the plan has shots)"""
    pl = JIO.read_json(os.path.join(_root(slug, root), "plan.json"), None)
    shots = pl.get("shots") if isinstance(pl, dict) and isinstance(pl.get("shots"), list) else []
    return ({s["template"].get("type") for s in shots if isinstance(s, dict) and isinstance(s.get("template"), dict)
             and isinstance(s["template"].get("type"), str)}, bool(shots))


def add(text, area=None, slug=None, niche=None, all_=False, never=None, style=None, root=None):
    """remember one lasting preference in the member's own words -> (item, the ONE line Claude says). Where it reaches: slug = that
    video's niche (none known = all their long videos), niche = their niche words, all_ / no target = all their long videos.
    never = a template the member never wants (its name in that video's plan.json) - refused for an overlay type (a graphics line
    instead), with a video for a name none of its plan.json's shot templates has, and for the base footage template of any style.
    The same words for the same place again = that line, made newer. The member has now used the taste: `told` is set (done's
    one-time BETA line is never said to them). TasteError = one plain line (the memory off, no words, a bad area / template /
    video / style, an overlay, a name the video's plan does not use, a base template)"""
    if not on():
        raise TasteError(OFF_LINE)
    t = _txt(text)
    if not re.search(r"\w", t):
        raise TasteError("Nothing remembered: give the member's own words.")
    nv = None
    if never:
        nv = str(never).strip()
        if not _TPL.fullmatch(nv):
            raise TasteError(f"Nothing remembered: {nv[:60]!r} is no template name (the \"type\" of that shot's template in the "
                             f"video's plan.json, e.g. quote_wall).")
    area = area or ("graphics" if nv else None)
    if area not in AREAS:
        raise TasteError(f"Nothing remembered: --area is one of {', '.join(AREAS)}.")
    job = {}
    if slug:
        if not _ok_slug(slug) or not os.path.isfile(os.path.join(_root(slug, root), "job.json")):
            raise TasteError(f"Nothing remembered: no video {str(slug)[:60]!r} here (python -m app.status list).")
        job = _job(slug, root)
    if style is not None and not _ok_slug(style):
        raise TasteError(f"Nothing remembered: {str(style)[:60]!r} is no style id.")
    sid = style or _style_of(job)
    if nv:
        from studio import plan_gemini as PG
        if nv in PG.OVERLAY_TYPES:
            raise TasteError(f"Not remembered: {nv} is an overlay (text on top of a shot), not a shot template - remember it as a "
                             f"graphics line in the member's own words instead (add \"<their words>\" --area graphics, no --never).")
        if slug:
            have, planned = _plan_templates(slug, root)
            if planned and nv not in have:
                raise TasteError(f"Not remembered: no shot of {slug} has the template {nv} (its plan.json has: "
                                 f"{', '.join(sorted(have)[:12]) or 'no templates'}) - give the \"type\" of the template on screen at "
                                 f"that moment.")
        b = _bases().get(nv)
        if b:
            raise TasteError(f"Not remembered: {nv} is the base footage shot of the {b} style (the plain footage the other shots stand "
                             f"on) - it cannot be switched off. Name the animation the member saw instead (that moment's shot template "
                             f"in plan.json).")
    if all_ or (not slug and not niche):
        key, label = ALL, ALL_LABEL
    elif niche:
        from studio import smartlib as SL
        if not SL._norm(niche):
            raise TasteError("Nothing remembered: --niche needs a letter or a digit.")
        key, label = "niche:" + SL._norm(niche), _txt(niche, 80)
    else:
        key, label = _niche(slug, job)
    new = {"id": uuid.uuid4().hex[:8], "text": t, "area": area, "never": nv, "niche": key, "label": label, "style": sid,
           "by": "member", "src": "chat", "slug": slug or None, "made": round(time.time(), 3), "hidden": False}

    def f(d):
        d["told"] = d["told"] or _today()              # (the member uses it: done's one-time BETA line is never said to them)
        same = next((x for x in d["items"] if not x["hidden"] and x["niche"] == key and x["never"] == nv
                     and x["text"].lower() == t.lower()), None)
        if same:                                       # (said again: one line, the newest)
            same.update(made=new["made"], area=area, style=sid or same["style"], slug=new["slug"] or same["slug"])
            return dict(same)
        d["items"].append(new)
        _trim(d)
        return dict(new)
    got = _change(f)
    return got, f"Remembered for {ALL_LABEL if key == ALL else f'your {label} videos'}: {t} (say 'forget that' to undo)"


def forget(what="last", undo=False):
    """forget remembered lines (hidden: kept for --undo) -> the lines changed. what: a line's id, "last" (the newest live line -
    "forget that"), "all" (every live line); undo=True brings back the lines of the last forget - one whose words + niche + never
    a live line has again (said again since) stays hidden: never two of the same line. A video already planned keeps a forgotten
    line in its snapshot until `refresh <slug>` (the CLI's line says so)"""
    if not on():
        raise TasteError("The memory is off on this PC (RONA_TASTE=0).")

    def f(d):
        if undo:
            ids = set(d["undo"])
            same = lambda x: (x["text"].lower(), x["niche"], x["never"])   # noqa: E731 - add's "said again" test
            live = {same(x) for x in d["items"] if not x["hidden"]}
            back = []
            for x in d["items"]:
                if x["id"] in ids and x["hidden"] and same(x) not in live:
                    x["hidden"] = False
                    live.add(same(x))
                    back.append(x)
            d["undo"] = []
            _trim(d)
            return [dict(x) for x in back]
        live = sorted((x for x in d["items"] if not x["hidden"]), key=lambda x: -x["made"])
        hit = live if what == "all" else live[:1] if what == "last" else [x for x in live if x["id"] == what]
        for x in hit:
            x["hidden"] = True
        if hit:
            d["undo"] = [x["id"] for x in hit]
        _trim(d)
        return [dict(x) for x in hit]
    return _change(f)


# ------------------------------------------------------------------------------------------------ the console
def _when(t):
    return time.strftime("%Y-%m-%d", time.localtime(t)) if t else "?"


def _row(it):
    where = ALL_LABEL if it["niche"] == ALL else f"your {it['label']} videos"
    nv = f" never {it['never']}" if it["never"] else ""
    return f'- {it["id"]}  [{it["area"]}{nv}]  {where}: "{_q(it["text"])}"  ({_when(it["made"])})'


def _holding(ids, n=3):
    """the videos not done yet whose snapshot follows one of these lines (they keep it until `refresh`) -> [slug], at most n (the
    newest first; [] when the projects cannot be read)"""
    out = []
    try:
        for p in sorted(glob.glob(os.path.join(glob.escape(PROJ), "*", SNAP)), key=lambda x: -os.path.getmtime(x)):
            sn = _snap_read(p)
            s = os.path.basename(os.path.dirname(p))
            if sn and any(it["id"] in ids for it in sn["items"]) and _job(s).get("status") != "done":
                out.append(s)
                if len(out) >= n:
                    break
    except OSError:
        pass
    return out


def _list(slug=None):
    if slug:
        if not _ok_slug(slug) or not os.path.isfile(os.path.join(_root(slug), "job.json")):
            raise TasteError(f"no video {str(slug)[:60]!r} here (python -m app.status list)")
        key, label = _niche(slug, _job(slug))
        now = items(slug)
        sn = _snap_read(os.path.join(_root(slug), SNAP))
        print(f"TASTE (BETA) for {slug} ({'all your long videos' if key == ALL else 'niche: ' + label}):")
        if sn is not None:
            ids = {it["id"] for it in sn["items"]}
            print(f"  its snapshot - what its plan, graphics and sound follow (taken {_when(sn.get('made'))}): {len(sn['items'])} line(s)")
            for it in sn["items"]:
                print("  " + _row(it))
            newer = [it for it in now if it["id"] not in ids]
            if newer:
                print(f"  {len(newer)} newer line(s) not in it: python -m studio.taste refresh {slug} (then plan / graphics / sound it "
                      f"again) - else they start with the next video")
        else:
            print(f"  no snapshot yet: its plan takes these {len(now)} line(s)")
            for it in now:
                print("  " + _row(it))
        return
    its = items()
    print(f"TASTE (BETA): {len(its)} line(s) remembered on this PC ({_path()})" + (":" if its else " - nothing yet"))
    for it in its:
        print(_row(it))
    hid = items(hidden=True)
    if hid:
        print(f"({len(hid)} forgotten line(s) kept: python -m studio.taste forget --undo brings back the last forget)")


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="python -m studio.taste", description="the member's remembered edit taste (BETA)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("text")
    p.add_argument("--area", choices=AREAS)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--video")
    g.add_argument("--niche")
    g.add_argument("--all", action="store_true")
    p.add_argument("--never")
    p.add_argument("--style")
    p = sub.add_parser("list")
    p.add_argument("--video")
    p = sub.add_parser("forget")
    p.add_argument("what", nargs="?")
    p.add_argument("--all", action="store_true")
    p.add_argument("--undo", action="store_true")
    p = sub.add_parser("block")
    p.add_argument("slug")
    p.add_argument("kind", nargs="?", default="plan", choices=tuple(KINDS))
    p = sub.add_parser("refresh")
    p.add_argument("slug")
    a = ap.parse_args(argv)
    if not on():
        print(OFF_LINE if a.cmd == "add" else "The memory is off on this PC (RONA_TASTE=0): nothing is remembered or read.")
        return 3
    try:
        if a.cmd == "add":
            _, line = add(a.text, a.area, slug=a.video, niche=a.niche, all_=a.all, never=a.never, style=a.style)
            print(line)
        elif a.cmd == "list":
            _list(a.video)
        elif a.cmd == "forget":
            if not (a.undo or a.all or a.what):
                raise TasteError("forget what? an id (python -m studio.taste list), last, --all or --undo")
            got = forget("all" if a.all else (a.what or "last"), undo=a.undo)
            if a.undo:
                print(f"Brought back {len(got)} line(s)" + (": " + "; ".join(x["text"] for x in got) if got else " (nothing to undo)"))
            elif got:
                hold = _holding({x["id"] for x in got})
                print(f"Forgotten: {'; '.join(x['text'] for x in got)} (python -m studio.taste forget --undo brings it back). A video "
                      f"already planned keeps it until python -m studio.taste refresh <slug> (then graphics / sound it again)"
                      + (f" - {', '.join(hold)} still follow{'s' if len(hold) == 1 else ''} it" if hold else ""))
            else:
                print("Nothing forgotten: " + ("nothing is remembered" if a.what in (None, "last") or a.all
                                               else f"no remembered line {a.what!r} (python -m studio.taste list)"))
        elif a.cmd == "block":                         # (a look: never noted as read by that reader - done stays true)
            print(block(a.slug, a.kind, record=False) or f"(nothing remembered reaches {a.slug}'s {a.kind})")
        elif a.cmd == "refresh":
            sn = refresh(a.slug)
            print(f"{a.slug} now follows {len(sn['items'])} remembered line(s) - plan / graphics / sound it again to use them")
    except TasteError as e:
        print(str(e))
        return 3 if str(e) == OFF_LINE else 2
    return 0


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                      # (an emoji in the member's words prints as "?" on a cp1252 console, never a crash)
    sys.exit(main(sys.argv[1:]))
