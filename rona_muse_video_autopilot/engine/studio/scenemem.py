# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""RI3 M1 - THE LOCAL SCENE MEMORY: which of the studio's own scenes (Reaper scenes) a member KEEPS, REPLACES or REMOVES, counted
on this PC as shapes only - a cell is topic | line kind | shape (enums: never a word, number, name, place, picture or video name).

  - The first `app.status done` of a video (the studio's own render; never Autopilot, a run the app started, a sample under 2
    minutes, an editor's export - scenes.ledger_done's rules) keeps what it drew, per shot, as the video's BASELINE; every later
    done of the same plan notes what each of those shots shows now (record). A video idle IDLE_S is FINALIZED once into the week's
    counts (sweep): the scene still planned and drawn in the same shape = kept; another shape, or another template in its place (a
    shipped animation) = replaced; no template = removed; a scene still planned but not drawn (its draw failed) or a shot gone from
    the plan = not counted. A video with a single done counts as kept (the design: an edit made without the studio counts as kept).
  - The topic of a video (topic_for, RI3 M1-2a): the niche the MEMBER named for it - its request's niche or the niche they
    named for this past video (the Smart finder's niches.json) - and nothing else is read: never a channel's, a style's or an
    Autopilot channel's name; read by topics.topic_of as ONE enum (topics.KEYS; "other" when none is known or it is unclear),
    at the video's first done only. The niche's words are never kept anywhere.
  - Privacy (the ledger lens, M1b - before anything travels): a plan's nonce is never stored, only an HMAC of it with this PC's own
    salt (scenes._salt: library/scenemem/salt.txt, never sent); no slug, title, words or day - one epoch time per pending video
    (local, gone at finalize), ISO weeks in the counts, integers per cell, no sequence, no shot ids in the counts. M2 (later, dark)
    may read counts.json's "weeks" ONLY - never "closed" (the private keys), pending.json or state.json.
  - Off (`python -m studio.scenemem off`, RONA_SCENEMEM=0, or a switch file that cannot be read - fail closed: the member's own off
    always wins, RONA_SCENEMEM=1 only turns the default on): nothing read, written or counted, scenes_drawn.json included; prompts
    byte-identical. `forget` deletes what was recorded (never salt.txt: it is also the scenes' variation seed).
  - The member is told once (done_line, called from after_done only), with the first video the memory really records - never for
    a done that recorded nothing (a test's, a sample, an Autopilot video, an app's run).
  - A damaged pending / counts file is set aside as <name>.bad (kept in this never-sent folder) - never overwritten blind.
Files (git-ignored with library/*/*, never in a bug report): library/scenemem/state.json, pending.json, counts.json.

  python -m studio.scenemem status | on | off | forget | sweep
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import datetime, hashlib, hmac, math, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE, PENDING, COUNTS, OLD_LEDGER = "state.json", "pending.json", "counts.json", "ledger.jsonl"
IDLE_S = 24 * 3600            # a video untouched this long is finalized (its counts in, its pending state gone)
WEEKS_KEEP, CLOSED_KEEP = 26, 52   # weeks of counts kept; weeks a finalized video's tombstone is kept (a late done: "already counted")
CAP = 10 ** 6                 # an integer of a cell at most (a hand-edited file never feeds anything more)
MAX_SHOTS, MAX_PENDING = 5000, 500   # a video's shots / the videos waiting at most (more: not recorded - the memory never grows wild)
TELL = ("SCENE MEMORY (BETA): tell the member once, in one line: 'Rona Studio now remembers which of its scene graphics you keep, "
        "replace or remove - shapes and counts only, on this PC: never words, numbers, names, places or video names. Say \"turn the "
        "scene memory off\" to stop it.'")
OFF_LINE = "The scene memory is off on this PC: nothing was recorded."
SHARE_UNLOCKED = True         # (RI3 M2b) the SHARED memory (studio/shapeshare.py): ON for every member since 2026-11-26 (the owner's
#                               release after the Worker deploy); each member's share_shapes switch still decides - off: nothing sent
_HEX16, _WEEK = re.compile(r"[0-9a-f]{16}"), re.compile(r"[0-9]{4}-W[0-9]{2}")
_BAD = object()


class SceneMemError(RuntimeError):
    """one plain line (the CLI prints it, exit 2)"""


def _dir():
    d = os.environ.get("RONA_SCENEMEM_DIR")
    if d:
        return os.path.abspath(d if os.path.isabs(d) else os.path.join(ROOT, d))
    return os.path.join(ROOT, "library", "scenemem")


def _p(name):
    return os.path.join(_dir(), name)


def _state():
    """the switch file -> its dict ({} when there is none), or None when it exists but cannot be read (fail closed)"""
    from studio import jsonio
    p = _p(STATE)
    if not os.path.exists(p):
        return {}
    try:
        d = jsonio.read_json(p, _BAD, strict=True)
    except Exception:                                    # noqa: BLE001
        return None
    return d if isinstance(d, dict) else None


def on():
    """the scene memory is on: never while the member turned it off here (`scenemem off`) or its switch file cannot be read (fail
    closed); else RONA_SCENEMEM in the environment (0 / false / off / no = off; 1 / true / on / yes = on); else studio/flags.py
    SCENEMEM_DEFAULT (on - the owner's decision 1)"""
    st = _state()
    if st is None or st.get("off"):
        return False
    v = os.environ.get("RONA_SCENEMEM")
    if v is not None:
        return v.strip().lower() in ("1", "true", "on", "yes")
    from studio import flags
    return bool(flags.scenemem())


def _set_state(**kw):
    """the switch file changed under its lock (a value None: the key goes) -> the new state"""
    from studio import jsonio
    p = _p(STATE)
    try:
        os.makedirs(_dir(), exist_ok=True)
        with jsonio.locked(p) as lk:
            if not lk.held:
                raise SceneMemError("the scene memory's switch file is busy - try again in a moment")
            st = dict(_state() or {})
            st.update(kw)
            st = {k: v for k, v in st.items() if v is not None}
            jsonio.write_json(p, st)
    except OSError as e:
        raise SceneMemError(f"the scene memory's switch file could not be written ({type(e).__name__}) - try again") from e
    return st


def _tell_once():
    """True only for the first caller (told set under the lock: two dones at once tell once)"""
    from studio import jsonio
    os.makedirs(_dir(), exist_ok=True)
    p = _p(STATE)
    with jsonio.locked(p) as lk:
        if not lk.held:
            return False
        st = _state()
        if st is None or st.get("told"):
            return False
        jsonio.write_json(p, dict(st, told=True, told_at=int(time.time())))   # (M2a: WHEN - a share's 24 h settle counts from it;
        #                                                                          a member told before M2a keeps none: unknown -
        #                                                                          never invented, M2b settles from its own first_told)
    return True


def done_line(j=None):
    """done's one-time line (TELL): the member is told once that the scene memory exists. Called ONLY from after_done, once a done
    really recorded a video; its own checks here (off, an Autopilot video, a run the app started - nobody reads those) are a second
    layer: ledger_done's stay -> the line or "" (never raises)"""
    try:
        j = j if isinstance(j, dict) else {}
        if not on() or (j.get("options") or {}).get("autopilot") or os.environ.get("RONA_APP_RUNS_PIPELINE") == "1":
            return ""
        return TELL if _tell_once() else ""
    except Exception:                                    # noqa: BLE001
        return ""


def _key(nonce):
    """a video's private key: HMAC-SHA256 of its plan's nonce with this PC's salt (scenes._salt - never sent), 16 hex; None when no
    salt could be kept or the nonce is no plan nonce (then nothing is recorded)"""
    if not (isinstance(nonce, str) and _HEX16.fullmatch(nonce)):
        return None                                      # (M1-1c: no plan nonce - the salt is never even read)
    from studio import scenes as SC
    salt = SC._salt()
    if not (isinstance(salt, str) and re.fullmatch(r"[0-9a-f]{32}", salt)):
        return None
    return hmac.new(bytes.fromhex(salt), b"m1|" + nonce.encode("ascii"), hashlib.sha256).hexdigest()[:16]


def _topic_ok(t):
    if t == "other":
        return True
    try:
        from studio import topics as TP
        return t in TP.KEYS
    except Exception:                                    # noqa: BLE001 - (no topics module yet: "other" only)
        return False


def topic_for(slug, j):
    """the topic of a video's cells (RI3 M1-2a): the niche the MEMBER named for it - its request's niche (options.niche) or the
    niche they named for this past video (smartlib.niches - the two "niche:" sources of smartlib.niche_of) - and NOTHING else is
    read (the design: never a yt: / channel: / style: key - no channel, style or Autopilot file is opened) - read by
    topics.topic_of -> a key of topics.KEYS, "other" when none is known (only the enum is ever kept - never the words; never
    raises)"""
    try:
        j = j if isinstance(j, dict) else {}
        o = j.get("options") if isinstance(j.get("options"), dict) else {}
        if o.get("autopilot"):
            return "other"                               # (an Autopilot video: nothing read)
        from studio import smartlib, topics as TP
        n = o.get("niche")
        label = n[:smartlib.NICHE_MAX] if isinstance(n, str) and smartlib._norm(n[:smartlib.NICHE_MAX]) else None
        if label is None:
            s = str(slug or j.get("slug") or "")
            named = smartlib.niches().get(s) if s else None
            label = named[:smartlib.NICHE_MAX] if isinstance(named, str) and smartlib._norm(named[:smartlib.NICHE_MAX]) else None
        if not label:
            return "other"
        t = TP.topic_of(label)
        return t if t in TP.KEYS else "other"
    except Exception:                                    # noqa: BLE001
        return "other"


def _cell_ok(cell):
    from studio import scenes as SC
    parts = str(cell).split("|", 2)
    return len(parts) == 3 and _topic_ok(parts[0]) and SC._kind_ok(parts[1]) and SC._shape_ok(parts[2])


def _int_ok(x):
    return isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= CAP


def _week(t):
    return time.strftime("%G-W%V", time.gmtime(t))


def _week_start(wk):
    """an ISO week 'YYYY-Www' -> its Monday, or None (no such week: W00, W99, W53 of a 52-week year)"""
    if not (isinstance(wk, str) and _WEEK.fullmatch(wk)):
        return None
    try:
        return datetime.date.fromisocalendar(int(wk[:4]), int(wk[6:]), 1)
    except (ValueError, TypeError):
        return None


def _base_ok(b):
    from studio import scenes as SC
    return isinstance(b, list) and len(b) == 2 and SC._kind_ok(b[0]) and SC._shape_ok(b[1])


def states(plan, drawn):
    """each shot of the plan as it is now -> {id: ["s", kind, shape] | ["o"] | ["n"] | ["x"]}: the scene still planned AND drawn
    (scenes_drawn.json - hf_build's own note - only while the plan still holds the scene: a stale note never counts); another
    template in its place - a shipped animation ("o"); no template - the scene removed ("n"); the scene planned but not drawn - its
    draw failed and rolled back ("x", never counted as removed)"""
    from studio import scenes as SC
    out = {}
    shots = plan.get("shots") if isinstance(plan, dict) else None
    ds = drawn.get("shots") if isinstance(drawn, dict) and isinstance(drawn.get("shots"), dict) else {}
    for s in (shots if isinstance(shots, list) else [])[:MAX_SHOTS]:
        if not (isinstance(s, dict) and "id" in s):
            continue
        i, tp, d = str(s["id"]), s.get("template"), ds.get(str(s["id"]))
        if isinstance(tp, dict) and tp.get("type") == SC.TYPE:
            out[i] = ["s", d["kind"], d["shape"]] if isinstance(d, dict) and SC._shape_ok(d.get("shape")) and SC._kind_ok(d.get("kind")) \
                else ["x"]
        elif isinstance(tp, dict) and tp.get("type"):
            out[i] = ["o"]
        else:
            out[i] = ["n"]
    return out


def _read(name, setaside=True):
    """a memory file -> its dict ({} when there is none). Raises when it exists but cannot be read NOW (another program holds it:
    never overwritten blind); a file that reads but is no JSON object is set aside as <name>.bad (setaside: only a writer under its
    lock does that) - kept, never overwritten blind - and {} goes on"""
    from studio import jsonio
    p = _p(name)
    if not os.path.exists(p):
        return {}
    d = jsonio.read_json(p, _BAD, strict=True)
    if isinstance(d, dict):
        return d
    if setaside:
        os.replace(p, p + ".bad")
    return {}


def _pending(d):
    """pending.json as read - each video only with a finite time, a baseline of its own form, its state a dict or none, a topic from
    its list (a malformed entry is dropped alone - it never stops the sweep of the others)"""
    vids = d.get("videos") if isinstance(d.get("videos"), dict) else {}
    out = {}
    for k, v in vids.items():
        if not (_HEX16.fullmatch(str(k)) and isinstance(v, dict) and isinstance(v.get("base"), dict)):
            continue
        t = v.get("t")
        if not (isinstance(t, (int, float)) and not isinstance(t, bool) and math.isfinite(t)):
            continue
        base = {str(i): b for i, b in list(v["base"].items())[:MAX_SHOTS] if _base_ok(b)}
        if not base:
            continue
        cur = v.get("cur") if isinstance(v.get("cur"), dict) or v.get("cur") is None else None
        out[str(k)] = {"t": t, "topic": v.get("topic") if _topic_ok(v.get("topic")) else "other", "base": base, "cur": cur}
    return {"v": 2, "videos": out}


def clean_counts(d):
    """counts.json as read - only what its own rules allow (a damaged or hand-edited file never feeds anything): real ISO weeks
    'YYYY-Www', cells topic|kind|shape from their own lists, three integers 0..CAP; tombstones 16 hex -> a real week"""
    out = {"v": 2, "weeks": {}, "closed": {}}
    for wk, cells in (d.get("weeks") or {}).items() if isinstance(d.get("weeks"), dict) else ():
        if not (_week_start(wk) and isinstance(cells, dict)):
            continue
        for cell, n in cells.items():
            if _cell_ok(cell) and isinstance(n, dict) and all(_int_ok(n.get(x)) for x in ("kept", "replaced", "removed")):
                out["weeks"].setdefault(wk, {})[str(cell)] = {x: n[x] for x in ("kept", "replaced", "removed")}
    for k, wk in (d.get("closed") or {}).items() if isinstance(d.get("closed"), dict) else ():
        if _HEX16.fullmatch(str(k)) and _week_start(wk):
            out["closed"][str(k)] = wk
    return out


def _closed_only():
    """the finalized videos' keys alone (record's question) - never the whole counts cleaned"""
    d = _read(COUNTS, setaside=False)
    c = d.get("closed") if isinstance(d.get("closed"), dict) else {}
    return {str(k) for k, wk in c.items() if _HEX16.fullmatch(str(k)) and _week_start(wk)}


def _prune(ct, now):
    """weeks past WEEKS_KEEP and tombstones past CLOSED_KEEP go (UTC dates, as the weeks) -> True when anything went"""
    today = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date()
    w0 = {w: c for w, c in ct["weeks"].items() if _week_start(w) > today - datetime.timedelta(weeks=WEEKS_KEEP)}
    c0 = {k: w for k, w in ct["closed"].items() if _week_start(w) > today - datetime.timedelta(weeks=CLOSED_KEEP)}
    gone = len(w0) != len(ct["weeks"]) or len(c0) != len(ct["closed"])
    ct["weeks"], ct["closed"] = w0, c0
    return gone


def counts():
    """this PC's counts (clean_counts, pruned) - an empty shape when off, none, or the file cannot be read now"""
    if not on():
        return {"v": 2, "weeks": {}, "closed": {}}
    try:
        ct = clean_counts(_read(COUNTS, setaside=False))
        _prune(ct, time.time())
        return ct
    except Exception:                                    # noqa: BLE001
        return {"v": 2, "weeks": {}, "closed": {}}


def diff(v):
    """one pending video -> {cell: [kept, replaced, removed]} from its BASELINE's shots (what the studio offered); a single done (no
    later state) = all kept; a failed draw / a shot gone = not counted; a shot that was no baseline shot = never counted"""
    topic = v.get("topic") if _topic_ok(v.get("topic")) else "other"
    cur = v.get("cur") if isinstance(v.get("cur"), dict) else None
    out = {}
    for i, b in (v.get("base") or {}).items():
        if not _base_ok(b):
            continue
        c = ["s", b[0], b[1]] if cur is None else cur.get(i)
        if not (isinstance(c, list) and c):
            continue
        if c[0] == "s":
            k = 0 if len(c) == 3 and c[2] == b[1] else 1
        elif c[0] == "o":
            k = 1
        elif c[0] == "n":
            k = 2
        else:
            continue
        out.setdefault(f"{topic}|{b[0]}|{b[1]}", [0, 0, 0])[k] += 1
    return out


def _migrate(ct):
    """M1a's v1 ledger.jsonl (a plan's nonce in clear, a day, a sequence - what the ledger lens objected to): each line's video is
    closed under its private key, NEVER counted (a v1 line is no baseline: it would count every video as kept) -> (ct changed, the
    file may go: only when EVERY v1 line got its key - else it stays for the next sweep, its videos never re-baselined)"""
    from studio import jsonio
    import json
    lp = _p(OLD_LEDGER)
    if not os.path.exists(lp):
        return False, False
    try:
        txt = jsonio.read_text(lp, "", strict=True) or ""
    except Exception:                                    # noqa: BLE001 - (held / unreadable now: next time - never a stop)
        return False, False
    wk, changed, all_keyed = _week(time.time()), False, True
    for ln in txt.splitlines():
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if not (isinstance(r, dict) and r.get("v") == 1 and isinstance(r.get("nonce"), str)):
            continue
        k = _key(r["nonce"])
        if not k:
            all_keyed = False
            continue
        if k not in ct["closed"]:
            ct["closed"][k] = wk
            changed = True
    return changed, all_keyed


def record(plan, drawn, nonce, topic="other"):
    """scenes.ledger_done's write (its rules passed): the first done of this plan keeps each drawn shot (kind + shape) as the
    BASELINE; a later done notes what each baseline shot shows now -> "" or why nothing was written. Never a nonce, slug, title,
    word or day on disk: the video's private key and one epoch time only. topic: a key of topics.KEYS, or a function giving one -
    called only at the video's first done, for its baseline (M1-2a)"""
    if not on():
        return "memory off"
    st = states(plan, drawn)
    if not any(s[0] == "s" for s in st.values()) and not os.path.exists(_p(PENDING)):
        return "no scene drawn"                          # (M1-1c: nothing to keep and no video waiting - no folder, no salt, no file.
        #                                                  Once a video waits, a done with no scene reads the salt to look its own
        #                                                  video up - and writes nothing: M1-1d)
    k = _key(nonce)
    if not k:
        return "no private key here (no salt could be kept)"
    from studio import jsonio
    try:
        os.makedirs(_dir(), exist_ok=True)
        if k in _closed_only():
            return "already counted"
    except Exception:                                    # noqa: BLE001
        return "the memory is busy"
    now = time.time()
    if callable(topic):
        try:                                             # (M1-2a3: imported before the lock - only the niche's read runs under it)
            from studio import smartlib, topics          # noqa: F401
        except Exception:                                # noqa: BLE001
            pass
    p = _p(PENDING)
    with jsonio.locked(p) as lk:
        if not lk.held:
            return "the memory is busy"
        try:
            pd = _pending(_read(PENDING))
        except Exception:                                # noqa: BLE001
            return "the memory is busy"
        v = pd["videos"].get(k)
        if v is None:
            base = {i: s[1:] for i, s in st.items() if s[0] == "s"}
            if not base:
                return "no scene drawn"
            if len(pd["videos"]) >= MAX_PENDING:
                return "the memory is full (its oldest videos are counted first)"
            try:
                tp = topic() if callable(topic) else topic   # (M1-2a: the topic read only here - a video's first done)
            except Exception:                            # noqa: BLE001
                tp = "other"
            pd["videos"][k] = {"t": int(now), "topic": tp if _topic_ok(tp) else "other", "base": base, "cur": None}
        else:
            v["cur"] = {i: st.get(i, ["x"]) for i in v["base"]}
            v["t"] = int(now)
        jsonio.write_json(p, pd)
    return ""


def sweep(now=None):
    """every video idle IDLE_S+ finalized into counts.json EXACTLY ONCE: under both locks (counts, then pending - always this order),
    counts.json is written first with each video's tombstone in the same write, then pending.json without them (a stop between the
    two: the next sweep finds the tombstone and only drops it). M1a's v1 ledger is migrated here; weeks / tombstones past their
    keep go -> how many finalized (never raises: a done never stops on it)"""
    try:
        return _sweep(now)
    except Exception:                                    # noqa: BLE001
        return 0


def _sweep(now=None):
    if not on() or not os.path.isdir(_dir()):
        return 0
    from studio import jsonio
    now = time.time() if now is None else float(now)
    cp, pp = _p(COUNTS), _p(PENDING)
    with jsonio.locked(cp) as lc:
        if not lc.held:
            return 0
        with jsonio.locked(pp) as lp:
            if not lp.held:
                return 0
            ct, pd = clean_counts(_read(COUNTS)), _pending(_read(PENDING))
            moved, drop_old = _migrate(ct)
            due = {k: v for k, v in pd["videos"].items() if now - v["t"] >= IDLE_S}
            wk = _week(now)
            for k, v in due.items():
                if k in ct["closed"]:
                    continue
                try:
                    cells = diff(v)
                except Exception:                        # noqa: BLE001 - (one video never stops the others)
                    cells = {}
                for cell, n in cells.items():
                    c = ct["weeks"].setdefault(wk, {}).setdefault(cell, {"kept": 0, "replaced": 0, "removed": 0})
                    for x, y in zip(("kept", "replaced", "removed"), n):
                        c[x] = min(CAP, c[x] + y)
                ct["closed"][k] = wk
            pruned = _prune(ct, now)
            if due or moved or pruned:
                jsonio.write_json(cp, ct)
            if drop_old:
                try:
                    os.remove(_p(OLD_LEDGER))
                except OSError:
                    pass
            if due:
                for k in due:
                    pd["videos"].pop(k, None)
                jsonio.write_json(pp, pd)
    return len(due)


def after_done(slug, j, root=None):
    """app.status done, AFTER the done is saved (its one call): the video's scenes into the memory (scenes.ledger_done's rules), the
    member told once - with the first video the memory really records, never a done that recorded nothing (a test's, a sample, an
    Autopilot video) -, then the videos idle 24 h counted -> the lines to print (never raises)"""
    out = []
    try:
        from studio import scenes as SC
        if SC.ledger_done(slug, j if isinstance(j, dict) else {}, root=root) == "":
            t = done_line(j)
            if t:
                out.append(t)
            else:                                        # (RI3 M2b-2: sharing's own notice - only once sharing is unlocked, and
                try:                                     #  never in the same done as the memory's: it comes with the next video)
                    from studio import shapeshare as SS
                    t2 = SS.share_tell_line(j)
                    if t2:
                        out.append(t2)
                except Exception:                        # noqa: BLE001
                    pass
    except Exception:                                    # noqa: BLE001
        pass
    sweep()
    return out


def status():
    """the memory in a few plain lines (enums and integers only)"""
    st = _state()
    if not on():
        why = ("its switch file cannot be read" if st is None else "turned off here" if st.get("off")
               else "turned off in the environment (RONA_SCENEMEM)")
        return [f"scene memory: OFF ({why}) - nothing is read, written or counted"]
    from studio import scenes as SC
    ct = counts()
    try:
        pend = len(_pending(_read(PENDING, setaside=False))["videos"])
    except Exception:                                    # noqa: BLE001
        pend = 0
    tot = {}
    for cells in ct["weeks"].values():
        for cell, n in cells.items():
            t = tot.setdefault(cell.split("|", 2)[1], [0, 0, 0])
            for i, x in enumerate(("kept", "replaced", "removed")):
                t[i] += n[x]
    lines = [f"scene memory: ON - {pend} video(s) waiting to be counted, {len(ct['closed'])} counted, told: "
             f"{'yes' if (st or {}).get('told') else 'not yet'}"
             + ("" if re.fullmatch(r"[0-9a-f]{32}", SC._salt() or "") else " - NO private key can be kept here: nothing is recorded")]
    for kind, (a, b, c) in sorted(tot.items()):
        lines.append(f"  {kind}: kept {a}, replaced {b}, removed {c}")
    return lines


def forget():
    """what was recorded goes (pending, counts, M1a's ledger, M2's share.json / shared.json, set-aside .bad files and leftover
    temp files) - never salt.txt (the scenes' variation seed) nor the switch. The projects' own scenes_drawn.json notes stay (`off`
    is what stops the memory). What was already SHARED (M2, once unlocked) stays on the community server: anonymous per-licence
    counts of enums - there is no delete route yet. The empty *.lock files stay: they hold no data, and removing a lock another
    process holds would break that lock (on a Mac it would)"""
    gone = [PENDING, COUNTS, OLD_LEDGER, "share.json", "shared.json"] + [f for f in (os.listdir(_dir()) if os.path.isdir(_dir()) else [])
                                            if f.endswith((".bad", ".tmp"))]
    for f in gone:
        try:
            os.remove(_p(f))
        except FileNotFoundError:
            pass
        except OSError as e:
            raise SceneMemError(f"{f} could not be removed now ({type(e).__name__}) - try again")
    _forget_frozen()

# ------------------------------------------------------------------ the planner line (2026-11-27): the memory is READ back
LINE_MIN = 3                  # scenes of one graphic (kept + replaced + removed) before a line names it
LINE_KINDS = 3                # kinds of line a line names at most
LINE_FILE = "scene_memory.json"   # projects/<slug>/scene_memory.json: the lines as frozen for that video by its first plan
PROJ = os.path.join(ROOT, "projects")   # (the projects whose frozen lines forget() removes - a test points it at its own folder)
BEAT_WORDS = {"number": "number", "quote": "quote", "place": "place", "list": "list", "timeline": "date", "versus": "comparison",
              "explain": "explanation"}   # (2026-11-27 review: a small diagram - the explain beat - is read back too, not only counted)
#                               (the scene's OWN beat names its kind of line - never the line kinds' alphabetical first: a number
#                                scene on a line that also says a year is a number scene - the review, 2026-11-27)
HEAD_TOPIC = ("YOUR EDITS (this computer's scene memory, this niche - a hint: the member's rules and taste win, never a scene "
              "more): ")
HEAD_ALL = ("YOUR EDITS (this computer's scene memory, all their videos - a hint: the member's rules and taste win, never a scene "
            "more): ")
HEAD_SHARED = "MEMBERS KEEP (the community's anonymous counts, 5+ members - a weaker hint): "


def _beat(shape):
    """a shape's beat - its 1st part ("number", "timeline") - or "" """
    p = str(shape).split("|")
    return p[0] if len(p) == 6 else ""


def _els(shape):
    """a shape's graphic(s) - its 2nd part ("stat", "map+pin") - or "" (a rolled-up / unknown one)"""
    p = str(shape).split("|")
    return p[1] if len(p) == 6 and p[1] and "?" not in p[1].split("+") else ""


def local_table(topic):
    """this PC's counts read back for the planner -> ({kind: {graphic: [kept, changed]}}, "topic" | "all"): the video's topic when it
    holds 2 x LINE_MIN scenes, else every topic's (the member's own edits anywhere). counts() = clean cells only (enums and
    integers); {} while the memory is off"""
    by_t, by_all = {}, {}
    for cells in counts()["weeks"].values():
        for cell, n in cells.items():
            t, _k, s = cell.split("|", 2)
            els, w = _els(s), BEAT_WORDS.get(_beat(s))
            if not els or not w:
                continue
            for agg in ((by_t, by_all) if t == topic else (by_all,)):
                a = agg.setdefault(w, {}).setdefault(els, [0, 0])
                a[0] += n["kept"]
                a[1] += n["replaced"] + n["removed"]
    tot = sum(sum(x) for d in by_t.values() for x in d.values())
    return (by_t, "topic") if tot >= 2 * LINE_MIN else (by_all, "all")


def your_edits(topic):
    """(2026-11-27, the owner's V6 post: "it learns from what you like") this PC's line for Rona Studio's planners -> "YOUR EDITS
    (...): number lines - kept stat 5 of 6, replaced or removed gauge 2 of 3; ..." or "" (the memory off, nothing reached LINE_MIN).
    Per kind of line (the ones with the most scenes, LINE_KINDS at most): its most kept graphic (60%+) and its least kept (50% or
    less), each of LINE_MIN+ scenes. A hint only - the member's rules and taste win, and it never adds a scene"""
    tab, where = local_table(topic)
    out = []
    for k in sorted(tab, key=lambda k_: (-sum(sum(x) for x in tab[k_].values()), k_)):
        rows = sorted(((e, kp, kp + ch) for e, (kp, ch) in tab[k].items() if kp + ch >= LINE_MIN),
                      key=lambda r: (-r[1] / r[2], -r[2], r[0]))
        if not rows:
            continue
        bits, best, worst = [], rows[0], rows[-1]
        if best[1] / best[2] >= 0.6:
            bits.append(f"kept {best[0]} {best[1]} of {best[2]}")
        if worst[1] / worst[2] <= 0.5 and (worst is not best or not bits):   # (one graphic only - a quote scene's is always
            bits.append(f"replaced or removed {worst[0]} {worst[2] - worst[1]} of {worst[2]}")   # "quote" -: its removals count too)
        if bits:
            out.append(k + " lines - " + ", ".join(bits))
        if len(out) >= LINE_KINDS:
            break
    return ((HEAD_TOPIC if where == "topic" else HEAD_ALL) + "; ".join(out) + ".") if out else ""


def _line_ok(x):
    """a planner line exactly as your_edits / shapeshare.members_keep write it: a fixed header, then '<kind> lines - <bits>' joined
    by '; ', each bit 'kept <graphic> <n> of <m>' / 'replaced or removed <graphic> <n> of <m>' / 'kept <graphic> <p>%' with the
    scenes' own graphic names - nothing else ever reaches a prompt (a damaged or hand-edited frozen file feeds nothing)"""
    from studio import scenes as SC
    if not (isinstance(x, str) and len(x) <= 1200 and x.endswith(".")):
        return False
    head = next((h for h in (HEAD_TOPIC, HEAD_ALL, HEAD_SHARED) if x.startswith(h)), None)
    if not head:
        return False
    g = "(?:" + "|".join(re.escape(k) for k in sorted(SC._SHAPE_KINDS, key=len, reverse=True)) + r")(?:\+(?:" + \
        "|".join(re.escape(k) for k in sorted(SC._SHAPE_KINDS, key=len, reverse=True)) + "))*"
    if head == HEAD_SHARED:
        bit = rf"kept {g} (?:100|[1-9]?[05])%"
    else:
        bit = rf"(?:kept|replaced or removed) {g} [0-9]{{1,7}} of [0-9]{{1,7}}"
    kind = "(?:" + "|".join(sorted(set(BEAT_WORDS.values()))) + ")"
    phrase = rf"{kind} lines - {bit}(?:, {bit})*"
    return re.fullmatch(rf"{phrase}(?:; {phrase})*\.", x[len(head):]) is not None


def planner_block(slug, root=None):
    """(2026-11-27) what Rona Studio's planners get from the edits for ONE video: your_edits + shapeshare.members_keep for its topic,
    FROZEN in projects/<slug>/scene_memory.json by its first plan (a re-plan reads the same lines: the same prompt, the part cache
    valid). "" while the memory is off, with nothing counted, or on any failure; every line re-parsed (_line_ok) before it is fed"""
    if not on():
        return ""
    try:
        from studio import jsonio
        root = root or os.path.join(PROJ, slug)
        p = os.path.join(root, LINE_FILE)
        d = jsonio.read_json(p, None) if os.path.isfile(p) else None
        if isinstance(d, dict) and d.get("v") == 1 and isinstance(d.get("lines"), list):
            try:                                         # (the review: a frozen community line follows the member's sharing switch
                from studio import shapeshare as SS      #  of NOW - off = no collective influence, also on a re-plan)
                sh = bool(SS.share_unlocked() and SS.share_shapes_on())
            except Exception:                            # noqa: BLE001
                sh = False
            return "\n".join([x for x in d["lines"] if _line_ok(x) and (sh or not x.startswith(HEAD_SHARED))][:2])
        jp = os.path.join(root, "job.json")
        j = jsonio.read_json(jp, {}) if os.path.isfile(jp) else {}
        topic = topic_for(slug, j if isinstance(j, dict) else {})
        lines = [your_edits(topic)]
        try:
            from studio import shapeshare as SS
            lines.append(SS.members_keep(topic))
        except Exception:                                # noqa: BLE001 - the shared line never stops the plan
            pass
        lines = [x for x in lines if x and _line_ok(x)]
        if os.path.isdir(root):
            try:
                jsonio.write_json(p, {"v": 1, "topic": topic, "lines": lines}, indent=1, ensure_ascii=True)
            except Exception:                            # noqa: BLE001 - (not frozen: the next plan builds it again)
                pass
        return "\n".join(lines)
    except Exception:                                    # noqa: BLE001 - the memory never stops a plan
        return ""


def _forget_frozen():
    """forget() also removes every project's frozen lines (projects/*/scene_memory.json): a re-plan never carries what was
    forgotten (the review, 2026-11-27)"""
    for name in (os.listdir(PROJ) if os.path.isdir(PROJ) else []):
        try:
            os.remove(os.path.join(PROJ, name, LINE_FILE))
        except OSError:
            pass


def main(a):
    cmd = a[0] if a else "status"
    try:
        if cmd == "status":
            print("\n".join(status()))
        elif cmd == "off":
            _set_state(off=True)
            print("scene memory: OFF on this PC - nothing is read, written or counted from now on (what was counted stays: "
                  "`python -m studio.scenemem forget` deletes it)")
        elif cmd == "on":
            _set_state(off=None)
            print("scene memory: ON" + ("" if on() else " - but RONA_SCENEMEM in the environment keeps it off"))
        elif cmd == "forget":
            forget()
            print("scene memory: what was recorded on this PC is deleted (the switch and the scenes' variation seed stay)")
        elif cmd == "sweep":
            print(f"scene memory: {sweep()} video(s) counted")
        else:
            sys.exit("python -m studio.scenemem status | on | off | forget | sweep")
    except SceneMemError as e:
        print(str(e))
        sys.exit(2)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    main(sys.argv[1:])
