# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""NICHE BLUEPRINT - "reverse-engineer my niche" (Builder 3, 2026-11-22; to-main/2026-11-21-owner-ideas-gta-niche-guide.md section 2).
ON for every member since 2026-11-27 (studio/flags.py reverse(); RONA_REVERSE=0 = off on one PC). Nine steps on public YouTube
pages, through the studio's own line (the Niche Finder's saturation check, the idea scorer, the Script Reaper's transcripts - every
one cached and under the shared YouTube lock; the first bot check stops the run), then ONE answer from the member's own Claude names
the formulas and writes 12-15 ideas,
each built from two real winners. The owner's picks (2026-11-22): a panel of the Niche Finder (11), named "Niche blueprint" (12),
the page never runs Claude by itself (13 - the member's Claude answers in the chat), brand-new breakouts are winners tagged "still
growing" (14), the scorer's "didn't want you to find" fix for every member (15, studio/nicheideas.py M_VILLAIN).

  python -m studio.nichereverse start "<niche words>" [--link <channel | video>] [--shorts|--long] [--fresh] [--here]
        a run in its own process (--here: in this console; one run on this PC at a time - the same niche while its runner is alive =
        that run, never a second runner) -> its id. A link always comes with niche words (a link alone found the wrong niche in the
        plan's review); a first run reads ~50-60 public pages (6:50 and 7:45 on the first real runs), a re-run of the same niche
        seconds (everything cached)
  python -m studio.nichereverse status <id> [--wait]       step k of 9, minutes left, why it stopped
  python -m studio.nichereverse prompt <id>                the ONE prompt for Claude (after step 8): every measured fact, the two
                                                           thumbnail sheets to LOOK at, the answer's shape
  python -m studio.nichereverse save <id> <answer.json>    Claude's answer, checked (12-15 ideas, two real parent winners each, no
                                                           near-copy of a winner's title, quotes of 10 words at most, this run's
                                                           videos as the evidence of every formula and DO / DON'T) -> the report
  python -m studio.nichereverse report <id> [--json]       the blueprint: the saturation verdict, the winning formula(s), DO vs DON'T,
                                                           their real examples, the ideas with their parents (report.md + .html)
  python -m studio.nichereverse pick <id> <n> write|no     per idea: Write the script (a Script Reaper request - a LONG-video
                                                           blueprint first makes the niche's script format from its best winner;
                                                           the idea's script request follows by itself once it is saved) / Not for me
  python -m studio.nichereverse list

The 9 steps (each saved in library/nichereverse/runs/<id>/facts/<step>.json - a stopped run goes on from where it stopped):
  1 map       the Niche Finder's saturation check of the words (+ the link as its seed): the verdict, the niche's channels and uploads
  2 winners   settled uploads (4+ days) at 3x+ their OWN channel's usual views (a one-hit or tiny channel counts 2x at most: the
              idea scorer's cap); brand-new breakouts (under 4 days, 5x+, the Niche Finder's breakout views) = "still growing"
  3 flops     uploads 7+ days old at half their channel's usual or less (younger ones are too early to call); TWINS = a winner and a
              flop on the same subject (2+ subject words in common)
  4 titles    the idea scorer's title shapes (median x, how often above the niche's usual) and magnet / anti-magnet words
  5 thumbs    the winners' and the flops' thumbnails as two contact sheets (i.ytimg.com, 1 image each) - Claude LOOKS at them
  6 hooks     the first words of the best winners and of 3 flops (their captions: the Script Reaper's cached transcripts; a new read
              waits for the shared YouTube lock, and a 429 / "not a bot" answer stops the run here - Go on later)
  7 formula   the winners' chapters as beat bars (share of the video per beat), their lengths vs the flops', "most replayed"
  8 avoid     anti-magnets, the shapes that sit below the niche's usual, the twins, the studio's own risk rules
  9 ideas     the ONE Claude answer (the member's Claude, in the chat: `prompt`, then `save`)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import difflib, html, io, json, math, os, re, statistics, subprocess, sys, time, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import jsonio as JIO                       # noqa: E402

D = os.path.join(ROOT, "library", "nichereverse")
STEPS = ("map", "winners", "flops", "titles", "thumbs", "hooks", "formula", "avoid", "ideas")
STEP_WORDS = {"map": "mapping the niche (the saturation check)", "winners": "finding the winners", "flops": "finding the flops and twins",
              "titles": "reading the title formulas", "thumbs": "making the thumbnail sheets", "hooks": "reading the hooks",
              "formula": "reading the video formula (chapters)", "avoid": "listing what to avoid", "ideas": "waiting for Claude's ideas"}
STEP_MIN = {"map": 5.5, "winners": 0.2, "flops": 0.1, "titles": 0.3, "thumbs": 0.5, "hooks": 1.5, "formula": 0.1, "avoid": 0.1, "ideas": 0}
#                                                        (the first real runs, 2026-11-23: 6:50 and 7:45 in all - the map 293 / 320 s)
RUNNING = "This blueprint's runner is already going"   # _lock's refusal of a second runner of the SAME run (run() records nothing then)
WIN_X, FLOP_X, GROW_X = 3.0, 0.5, 5.0                  # x = views / the video's own channel's median views
SETTLED_D, FLOP_D = 4, 7                               # winners count from 4 days (the scorer's rule), flops from 7 (younger = too early)
N_WIN, N_GROW, N_FLOP, N_TWIN, N_HOOK, N_HOOK_FLOP, N_SHEET = 20, 6, 12, 6, 6, 3, 12
IDEAS_MIN, IDEAS_MAX, QUOTE_MAX, COPY_SIM = 12, 15, 10, 0.8
GROW_VIEWS = {"long": 20_000, "shorts": 200_000}       # the Niche Finder's breakout floor (studio/nichestart.py MIN_VIEWS)
MIN_ON_WIN, MIN_ON_FLOP, MIN_ON_TITLES = 6, 3, 40     # winners / flops / uploads on the niche's own subject enough to leave the rest out
DEDICATED = 0.6                                        # a channel with this share of its titles on the subject: all its uploads count
#                                                        (the first real run, 2026-11-23: the niche's channels also upload about other
#                                                        games - a MAFIA cameo list and a Crimson Desert guide were "GTA 6 secrets" winners)
RISKS = ["Reused content: another channel's video re-uploaded or lightly cut, without your own narration and structure (YouTube's "
         "reused-content rule - demonetised).",
         "A title or thumbnail that promises what the video does not show (YouTube's misleading-metadata rule; viewers leave in the "
         "first 30 s and the video stops being shown).",
         "Another creator's face, logo, voice or footage as yours; copyrighted music or long clips beyond commentary.",
         "Facts you cannot source: every number and claim from a public source the script names.",
         "A near-copy of a winner's title: the same promise in new words, never its words."]


def _flag():
    from studio import flags
    return flags.reverse()


def _j(p, d=None):
    try:
        return JIO.read_json(p, d)
    except Exception:                                  # noqa: BLE001
        return d


def _w(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    JIO.write_json(p, o)


def rdir(rid, *p):
    return os.path.join(D, "runs", rid, *p)


def _ok_id(rid):
    return bool(re.fullmatch(r"[0-9]{8}-[0-9]{6}-[a-z0-9-]{1,40}", rid or ""))


def state(rid):
    s = _j(rdir(rid, "state.json"), None) if _ok_id(rid) else None
    if not isinstance(s, dict):
        raise SystemExit(f"no niche blueprint run {rid!r} (python -m studio.nichereverse list)")
    return s


def _put(rid, **kw):
    """one change of a run's state at a time (the runner and the page's poll both write it), read strictly under its lock: a refused
    or half-visible read never wipes the run's words, link, mode and done list (the review's NIT 7 - scripter.set_status's rule)"""
    p = rdir(rid, "state.json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with JIO.locked(p):
        s = JIO.read_json(p, None, strict=True)
        if not isinstance(s, dict):
            if os.path.exists(p):
                raise SystemExit(f"the run's state ({p}) could not be read just now - try again in a moment")
            s = {}
        s.update(kw, updated=time.time())
        _w(p, s)
    return s


def facts(rid, step):
    return _j(rdir(rid, "facts", step + ".json"), None)


def _log(rid, msg, cb=None):
    line = time.strftime("%H:%M:%S ") + msg
    try:
        with open(rdir(rid, "run.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass
    (cb or print)(msg)


# ------------------------------------------------------------------ start / the runner
def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:40] or "niche"


def start(words, link=None, mode=None, fresh=False, here=False, cb=None):
    """a new run (or the open one of the same words + link + mode) -> its id; runs in its own process unless here"""
    if not _flag():
        raise SystemExit("The niche blueprint is not on yet (it is being tested) - RONA_REVERSE=1 turns it on for tests on this PC")
    words = re.sub(r"\s+", " ", (words or "").strip())[:80]
    link = (link or "").strip() or None
    if not words:
        raise SystemExit("Give the niche in a few words (with or without a link): python -m studio.nichereverse start \"gta 6 secrets\" "
                         "[--link <a channel or video of the niche>]")
    if mode not in (None, "long", "shorts"):
        raise SystemExit("--long or --shorts")
    live = _live()                                     # one runner on this PC at a time (the review's SHOULD 4)
    if live:
        same = (live.get("words") or "").lower() == words.lower() and live.get("link") == link and live.get("mode") == mode
        if not same:
            raise SystemExit(f"Another niche blueprint runs on this PC ({live['id']}) - wait for it (status {live['id']})")
        if fresh:
            raise SystemExit(f"This niche's blueprint is running now ({live['id']}) - Refresh data once it ends (status {live['id']})")
        return live["id"]                              # its runner is alive: that run - never a second runner in its folder
    for r in runs():
        if (r.get("words") or "").lower() == words.lower() and r.get("link") == link and r.get("mode") == mode \
                and r.get("state") in ("new", "running", "stopped") and not fresh:
            rid = r["id"]
            break
    else:
        rid = time.strftime("%Y%m%d-%H%M%S-") + _slug(words)
        _w(rdir(rid, "state.json"), {"id": rid, "words": words, "link": link, "mode": mode, "fresh": bool(fresh), "created": time.time(),
                                      "state": "new", "done": [], "step": None, "error": None})
    if here:
        run(rid, cb=cb)
        return rid
    kw = {"creationflags": 0x08000000} if os.name == "nt" else {"start_new_session": True}
    with open(rdir(rid, "run.log"), "a", encoding="utf-8") as lf:
        p = subprocess.Popen([sys.executable, "-m", "studio.nichereverse", "_run", rid], cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, **kw)
    _put(rid, state="running", pid=p.pid)
    return rid


def _alive(pid):
    if not pid:
        return False
    try:
        if os.name == "nt":
            out = subprocess.run(["tasklist", "/FI", f"PID eq {int(pid)}", "/NH"], capture_output=True, text=True, timeout=20,
                                 creationflags=0x08000000).stdout
            return str(int(pid)) in out
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def _live():
    """the run whose runner is alive on this PC (state new / running with a live pid), or None"""
    for r in runs():
        if r.get("state") in ("new", "running") and r.get("pid") and _alive(r.get("pid")):
            return r
    return None


def _lock(rid):
    """one niche blueprint runner on this PC at a time - also for the same run (two runners in one folder both wrote its state.json
    and the first to end removed the other's lock: the review's SHOULD 4); a dead runner's lock is taken over"""
    p = os.path.join(D, ".lock")
    os.makedirs(D, exist_ok=True)
    with JIO.locked(p):
        cur = _j(p, {}) or {}
        pid = cur.get("pid")
        if cur.get("rid") and _alive(pid) and (cur.get("rid") != rid or str(pid) != str(os.getpid())):
            if cur.get("rid") == rid:
                raise SystemExit(f"{RUNNING} (process {pid}) - status {rid}")
            raise SystemExit(f"Another niche blueprint runs on this PC ({cur['rid']}) - wait for it (status {cur['rid']})")
        _w(p, {"rid": rid, "pid": os.getpid(), "at": time.time()})


def _unlock(rid):
    p = os.path.join(D, ".lock")
    cur = _j(p, {}) or {}
    if cur.get("rid") == rid and str(cur.get("pid")) == str(os.getpid()):     # its own only (never a live runner's)
        try:
            os.remove(p)
        except OSError:
            pass


def run(rid, cb=None):
    """the 9 steps in order - a step done before is skipped (its facts are on disk); the 9th waits for Claude"""
    s = state(rid)
    try:
        _lock(rid)
    except SystemExit as e:
        if str(e).startswith(RUNNING):
            raise                                      # the run's own live runner goes on: nothing to record
        _put(rid, state="stopped", error=str(e)[:600])   # the real reason ("the PC slept" was said later - the review's SHOULD 4)
        _log(rid, f"[blueprint] stopped: {e}", cb)
        raise
    _put(rid, state="running", pid=os.getpid(), error=None)
    try:
        for i, step in enumerate(STEPS, 1):
            if step in (s.get("done") or []) and facts(rid, step) is not None:
                continue
            left = sum(STEP_MIN[x] for x in STEPS[i - 1:])
            _put(rid, step=step, k=i, pct=round(100 * (i - 1) / len(STEPS)), eta_min=round(left, 1))
            _log(rid, f"[blueprint] step {i}/{len(STEPS)} {STEP_WORDS[step]}", cb)
            if step == "ideas":
                write_prompt(rid)
                _put(rid, state="claude", step="ideas", k=9, pct=89, eta_min=0)
                _log(rid, f"[blueprint] steps 1-8 done - the member's Claude writes the ideas now: python -m studio.nichereverse prompt {rid}", cb)
                return
            out = globals()["step_" + step](rid, s, lambda m: _log(rid, "  " + m, cb))
            _w(rdir(rid, "facts", step + ".json"), out)
            s = _put(rid, done=list(dict.fromkeys((s.get("done") or []) + [step])))
    except SystemExit as e:
        _put(rid, state="stopped", error=str(e)[:600])
        _log(rid, f"[blueprint] stopped: {e}", cb)
        raise
    except Exception as e:                             # noqa: BLE001 - a stopped run says why and goes on from there next time
        _put(rid, state="stopped", error=f"{type(e).__name__}: {str(e)[:500]}")
        _log(rid, f"[blueprint] stopped: {type(e).__name__}: {e}", cb)
        raise SystemExit(f"stopped at step {s.get('step')}: {type(e).__name__}: {e}") from None
    finally:
        _unlock(rid)


# ------------------------------------------------------------------ the steps
def _NF():
    from studio import nichefinder as NF
    return NF


def _NI():
    from studio import nicheideas as NI
    return NI


def _sat(rid):
    m = facts(rid, "map") or {}
    r = _j(os.path.join(_NF().D("saturation", m.get("key") or "-", "result.json")), None)
    if not r or not r.get("channels"):
        raise SystemExit("the niche's saturation check is gone from the cache - start the run again with --fresh")
    return r


def step_map(rid, s, log):
    NF = _NF()
    seed = s.get("link") or s["words"]
    res = NF.saturation(seed, fresh=bool(s.get("fresh")), mode=s.get("mode"), cb=log, words=s["words"] if s.get("link") else None)
    if not isinstance(res, dict) or res.get("verdict") in ("NO DATA", "INCOMPLETE") or not res.get("channels"):
        why = " ".join((res or {}).get("summary") or [])[:300] if isinstance(res, dict) else ""
        raise SystemExit(f"YouTube gave too little to map this niche ({(res or {}).get('verdict') if isinstance(res, dict) else '?'}) "
                         f"{why} - try other words, or again in an hour")
    return {"key": res["key"], "verdict": res["verdict"], "score": res.get("score"), "head": res.get("head"), "confidence": res.get("confidence"),
            "mode": res.get("mode"), "niche": res.get("niche") or {}, "channels": len(res.get("channels") or []),
            "sample": res.get("sample"), "banner": res.get("banner"), "youtube_calls": res.get("youtube_calls"),
            "criteria": [{"rule": c.get("rule"), "status": c.get("status"), "measured": c.get("measured")} for c in (res.get("criteria") or [])][:10]}


def _corpus(rid):
    NI = _NI()
    cp = NI._niche_corpus(_sat(rid), time.time())
    weak = {cid for cid, ch in cp["channels"].items() if ch.get("one_hit") or (ch.get("med") or 0) < NI.WEAK_MED}
    return cp, weak


def _row(v, now, weak, NI):
    age = (now - v["ts"]) / 86400 if v.get("ts") else None
    x = v.get("x")
    xv = min(x, NI.XCAP_WEAK if v["cid"] in weak else NI.XCAP) if x is not None else None
    return {"id": v["id"], "title": v.get("title") or "", "channel": v.get("channel") or "", "cid": v["cid"], "views": v.get("views") or 0,
            "x": round(x, 2) if x is not None else None, "xv": round(xv, 2) if xv is not None else None,
            "age_d": round(age, 1) if age is not None else None, "url": f"https://youtu.be/{v['id']}"}


def _anchors(cp, words):
    """the niche's own subject words: the member's words + the scorer's core words, each kept only when it is in at least half as
    many of the sample's titles as the most common of them ("gta" stays, the format word "secret" - in every game's secrets videos -
    goes)"""
    NF = _NF()
    toks = list(dict.fromkeys(NF._ctoks(words or "") + list(cp.get("core") or [])))
    titles = [set(NF._ctoks(v.get("title") or "")) for v in cp["videos"]]
    share = {t: sum(1 for tt in titles if t in tt) for t in toks}
    top = max(share.values(), default=0)
    return sorted(t for t, n in share.items() if top and n * 2 >= top)


def _named_ids(cp, anchors):
    """the uploads whose title names the niche's subject (an anchor word)"""
    NF, a = _NF(), set(anchors or [])
    return {v["id"] for v in cp["videos"] if not a or a & set(NF._ctoks(v.get("title") or ""))}


def _on_ids(cp, anchors, named=None):
    """the uploads that may be on the niche's own subject: the title names it, or the channel is DEDICATED to it (most of its titles
    do - "The Secret Room Under Vice City" on a GTA channel is GTA; such a title is marked for Claude to judge). A MIXED channel's
    uploads that do not name it are another topic (its other games)"""
    named = _named_ids(cp, anchors) if named is None else named
    by = {}
    for v in cp["videos"]:
        by.setdefault(v["cid"], []).append(v["id"] in named)
    ded = {c for c, xs in by.items() if xs and sum(xs) / len(xs) >= DEDICATED}
    return {v["id"] for v in cp["videos"] if v["id"] in named or v["cid"] in ded}


def _on(rows, cp, anchors):
    """each row marked: "named" (its title names the subject), "on" (named, or from a channel dedicated to it)"""
    named = _named_ids(cp, anchors)
    on = _on_ids(cp, anchors, named)
    for r in rows:
        r["named"], r["on"] = r["id"] in named, r["id"] in on
    return rows


def _prefer_on(rows, need):
    """the rows on the niche's own subject when there are `need` of them, else every row (each still marked)"""
    on = [r for r in rows if r.get("on")]
    return on if len(on) >= need else rows


def step_winners(rid, s, log):
    NI = _NI()
    cp, weak = _corpus(rid)
    now = time.time()
    anchors = _anchors(cp, s.get("words"))
    rows = _on([_row(v, now, weak, NI) for v in cp["videos"]], cp, anchors)
    win_all = sorted((r for r in rows if r["xv"] is not None and r["age_d"] is not None and r["age_d"] >= SETTLED_D and r["xv"] >= WIN_X),
                     key=lambda r: -r["xv"])
    win = _prefer_on(win_all, MIN_ON_WIN)[:N_WIN]
    floor = GROW_VIEWS.get(cp.get("mode") or "long", GROW_VIEWS["long"])
    grow_all = sorted((r for r in rows if r["x"] is not None and r["age_d"] is not None and r["age_d"] < SETTLED_D and r["x"] >= GROW_X
                       and r["views"] >= floor), key=lambda r: -r["x"])
    grow = _prefer_on(grow_all, 1)[:N_GROW]
    n_on = sum(1 for r in win_all if r["on"])
    log(f"{len(win)} winner(s) at {WIN_X:g}x+ their channel's usual ({n_on} of {len(win_all)} on the niche's own subject: "
        f"{', '.join(anchors) or '-'}), {len(grow)} still growing (under {SETTLED_D} days), from {len(rows)} uploads on "
        f"{len(cp['channels'])} channels")
    if len(win) < 4:
        raise SystemExit(f"only {len(win)} settled winner(s) in this niche's sample - too few to learn from (a wider niche in other words?)")
    return {"winners": win, "growing": grow, "n_uploads": len(rows), "n_channels": len(cp["channels"]), "mode": cp.get("mode"),
            "weak": sorted(weak), "core": cp.get("core") or [], "label": cp.get("label"), "anchors": anchors,
            "on_niche": {"winners": n_on, "of": len(win_all), "only": all(r["on"] for r in win),
                         "named": sum(1 for r in win if r["named"])}}


def _subj(title, core):
    NF = _NF()
    return {w for w in NF._ctoks(title or "") if w not in core and len(w) > 2}


def step_flops(rid, s, log):
    NI = _NI()
    cp, weak = _corpus(rid)
    now = time.time()
    win = (facts(rid, "winners") or {}).get("winners") or []
    anchors = (facts(rid, "winners") or {}).get("anchors")
    rows = _on([_row(v, now, weak, NI) for v in cp["videos"] if v["cid"] not in weak],   # (a tiny / one-hit channel's median says nothing)
               cp, anchors if anchors is not None else _anchors(cp, s.get("words")))
    flops = _prefer_on(sorted((r for r in rows if r["x"] is not None and r["age_d"] is not None and r["age_d"] >= FLOP_D and r["x"] <= FLOP_X),
                              key=lambda r: r["x"]), MIN_ON_FLOP)[:N_FLOP]
    young = sum(1 for r in rows if r["x"] is not None and r["x"] <= FLOP_X and r["age_d"] is not None and r["age_d"] < FLOP_D)
    core = set(cp.get("core") or [])
    twins = []
    for w in (x for x in win if x.get("named", True)):  # (twins only between titles that name the subject: never two other games)
        sw = _subj(w["title"], core)
        best = max(((len(sw & _subj(f["title"], core)), f) for f in flops if f.get("named", True)), key=lambda t: t[0], default=(0, None))
        if best[0] >= 2:
            twins.append({"winner": w, "flop": best[1], "shared": sorted(sw & _subj(best[1]["title"], core))})
    twins = twins[:N_TWIN]
    log(f"{len(flops)} flop(s) (7+ days, at most {FLOP_X:g}x their channel's usual), {young} too young to call, {len(twins)} twin pair(s)")
    return {"flops": flops, "too_young": young, "twins": twins}


def step_titles(rid, s, log):
    NI = _NI()
    cp, _weak = _corpus(rid)
    a = (facts(rid, "winners") or {}).get("anchors") or []
    allv = {v["id"] for v in cp["videos"]}
    named = _named_ids(cp, a)                          # (the titles that name the subject first; else the dedicated channels' too)
    off = allv - (named if len(named) >= MIN_ON_TITLES else _on_ids(cp, a, named))
    only = bool(a) and len(allv) - len(off) >= MIN_ON_TITLES
    try:                                               # (the shapes of the niche's own subject when there are enough of its uploads)
        M = NI.model(cp, exclude=off if only else ())
    except SystemExit:
        M, only = NI.model(cp), False
    T = NI.tables(M, top=8)
    win = (facts(rid, "winners") or {}).get("winners") or []
    shape = {v["id"]: v.get("_shape") for v in M["vids"]}
    vill = [v for v in M["vids"] if "[VILLAIN]" in (v.get("_feats") or [])]
    log(f"{len(T['shapes'])} title shape(s), {len(T['magnets'])} magnet and {len(T['anti_magnets'])} anti-magnet word(s)"
        + (f" from the {T['n']} settled uploads on the niche's own subject" if only else ""))
    return {"on_niche_only": only, "n_off": len(off),
            "shapes": T["shapes"][:12], "magnets": T["magnets"], "anti": T["anti_magnets"], "families": T["families"][:8],
            "top_phrases": (M.get("top_phrases") or [])[:10], "median_x": T["median_x"], "n": T["n"],
            "winner_shapes": {w["id"]: shape.get(w["id"]) for w in win},
            "villain": {"n": len(vill), "median_x": round(statistics.median([v["x"] for v in vill]), 2) if vill else None,
                        "examples": [v["title"] for v in sorted(vill, key=lambda v: -v["x"])[:3]]}}


def _thumb(vid):
    """one thumbnail (320 x 180) -> bytes or None (i.ytimg.com: an image, not a YouTube page)"""
    import urllib.request
    try:
        import truststore
        truststore.inject_into_ssl()
    except Exception:                                  # noqa: BLE001
        pass
    try:                                               # (bug mxcc6o42, round 4) a look before each picture: a key-log path this
        from studio import tlsenv                      #  process can no longer open (an antivirus web shield's) failed every read
        tlsenv.ensure(every=0)                         #  below, and the blueprint kept its thumbnail step done without them
    except Exception:                                  # noqa: BLE001
        pass
    try:
        req = urllib.request.Request(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read()
    except Exception:                                  # noqa: BLE001
        return None


def _sheet(rows, path, label):
    from PIL import Image, ImageDraw
    W, H, cols = 320, 180, 4
    n = len(rows)
    if not n:
        return 0
    lines = (n + cols - 1) // cols
    img = Image.new("RGB", (W * cols, (H + 26) * lines), (16, 16, 16))
    dr = ImageDraw.Draw(img)
    got = 0
    for i, r in enumerate(rows):
        x0, y0 = (i % cols) * W, (i // cols) * (H + 26)
        b = _thumb(r["id"])
        if b:
            try:
                im = Image.open(io.BytesIO(b)).convert("RGB").resize((W, H))
                img.paste(im, (x0, y0))
                got += 1
            except Exception:                          # noqa: BLE001
                pass
        dr.text((x0 + 6, y0 + H + 6), f"{label}{i + 1}  {r.get('x') if r.get('x') is not None else '?'}x  {r['id']}", fill=(235, 235, 235))
    img.save(path, quality=86)
    return got


def step_thumbs(rid, s, log):
    win = (facts(rid, "winners") or {}).get("winners") or []
    flops = (facts(rid, "flops") or {}).get("flops") or []
    out = {}
    for name, rows, lab in (("winners", win[:N_SHEET], "W"), ("flops", flops[:N_SHEET // 2], "F")):
        p = rdir(rid, f"thumbs_{name}.jpg")
        got = _sheet(rows, p, lab)
        out[name] = {"path": p if got else None, "n": got, "ids": [r["id"] for r in rows]}
    log(f"thumbnail sheets: {out['winners']['n']} winner(s), {out['flops']['n']} flop(s)")
    return out


def _source(vid):
    """the Script Reaper's source of one video (its captions + meta) -> (meta, transcript) or (None, None). A cached one is read as it
    is; a new read asks YouTube like every studio call (the review's SHOULD 3): the PC-wide pause first (cache/blocked.json), then
    under the shared YouTube lock (research/.yt.lock, as scripter._url_seconds) on ONE download lane (netproxy.light: wait=0, never one
    resting after a bot check), the pause read again after the queue wait - the first 429 / "not a bot" answer (NF.BLOCK_RX, the Niche
    Finder's own rule) is written the Niche Finder's way on the lane the read went through (GitHub issue #14) and STOPS the run at this
    step (Go on later), never 'no captions'. An age gate ("Sign in to confirm your age"), a private or removed video: 'no captions',
    nothing written (the review's round 2 MUST: the age gate was read as a bot check - a false 1 h pause of the PC's other YouTube
    jobs, and the run never got past this step)"""
    from studio import netproxy, scripter as SC
    NF = _NF()
    d = SC.D("sources", vid)
    if not os.path.exists(os.path.join(d, "transcript.txt")):
        try:
            NF._check_block()                          # (a pause: not even the queue)
            with SC._yt_lock(), netproxy.light(f"Niche blueprint captions ({vid})", wait=0, pick=NF.lane_free):
                NF._check_block()                      # a pause written while we waited in the queue: not one request into it
                try:
                    d = SC.fetch(f"https://www.youtube.com/watch?v={vid}", with_channel=False)   # (its own light() rides this lane)
                except (SystemExit, Exception) as e:   # noqa: BLE001 - a video without captions: skipped, said so
                    if re.search(NF.BLOCK_RX, str(e), re.I):
                        raise NF._blocked(str(e)) from None   # (still on the lane: _via() = the lane YouTube refused)
                    return None, None
        except NF.YtBlocked as e:
            raise SystemExit(str(e)) from None
    meta = _j(os.path.join(d, "meta.json"), {}) or {}
    try:
        tr = open(os.path.join(d, "transcript.txt"), encoding="utf-8").read()
    except OSError:
        tr = ""
    return meta, tr


def step_hooks(rid, s, log):
    win = (facts(rid, "winners") or {}).get("winners") or []
    flops = (facts(rid, "flops") or {}).get("flops") or []
    short = ((facts(rid, "winners") or {}).get("mode") == "shorts")
    n_words = 25 if short else 60
    out, metas = [], {}
    for kind, rows in (("winner", win[:N_HOOK]), ("flop", flops[:N_HOOK_FLOP])):
        for r in rows:
            meta, tr = _source(r["id"])
            if meta is None:
                out.append({"id": r["id"], "kind": kind, "title": r["title"], "x": r.get("x"), "hook": None, "why": "no captions"})
                continue
            ws = html.unescape(html.unescape(tr or "")).replace("\xa0", " ").split()
            metas[r["id"]] = {"duration": meta.get("duration"), "chapters": meta.get("chapters") or [], "heatmap": meta.get("heatmap")}
            out.append({"id": r["id"], "kind": kind, "title": r["title"], "x": r.get("x"), "hook": " ".join(ws[:n_words]) or None,
                        "why": None if ws else "no captions"})
    log(f"hooks: {sum(1 for h in out if h['hook'])} of {len(out)} read")
    return {"hooks": out, "metas": metas}


def step_formula(rid, s, log):
    h = facts(rid, "hooks") or {}
    metas = h.get("metas") or {}
    kinds = {x["id"]: x["kind"] for x in h.get("hooks") or []}
    bars, lens = [], {"winner": [], "flop": []}
    for vid, m in metas.items():
        dur = float(m.get("duration") or 0)
        if dur > 0:
            lens[kinds.get(vid, "winner")].append(dur)
        ch = [c for c in m.get("chapters") or [] if isinstance(c, dict)]
        if dur > 0 and len(ch) >= 3 and kinds.get(vid) == "winner":
            beats = []
            for i, c in enumerate(ch):
                end = float(ch[i + 1]["t"]) if i + 1 < len(ch) else dur
                beats.append({"title": str(c.get("title") or "")[:60], "share": round(100 * max(0.0, end - float(c.get("t") or 0)) / dur)})
            bars.append({"id": vid, "beats": beats})
        hm = m.get("heatmap") or {}
        if hm.get("v") and kinds.get(vid) == "winner":
            v = hm["v"]
            k = max(range(len(v)), key=lambda i: v[i])
            for b in bars:
                if b["id"] == vid:
                    b["replayed_at_pct"] = round(100 * k / max(1, len(v)))
    med = {k: round(statistics.median(v) / 60, 1) if v else None for k, v in lens.items()}
    log(f"video formula: {len(bars)} winner(s) with chapters, median length {med['winner']} min (flops {med['flop']} min)")
    return {"bars": bars, "minutes": med}


def step_avoid(rid, s, log):
    t = facts(rid, "titles") or {}
    f = facts(rid, "flops") or {}
    low = [x for x in t.get("shapes") or [] if x.get("n", 0) >= 4 and (x.get("share_above") or 0) < 0.35]
    out = {"anti": t.get("anti") or [], "low_shapes": low[:6], "twins": f.get("twins") or [], "too_young": f.get("too_young") or 0,
           "risks": RISKS}
    log(f"to avoid: {len(out['anti'])} anti-magnet word(s), {len(low)} weak title shape(s), {len(out['twins'])} twin(s)")
    return out


# ------------------------------------------------------------------ step 9: the ONE Claude answer
def _fmt(n):
    try:
        n = float(n)
    except (TypeError, ValueError):
        return "?"
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else str(int(n))


def write_prompt(rid):
    s = state(rid)
    m, w, fl, ti, th, ho, fo, av = (facts(rid, x) or {} for x in STEPS[:8])
    L = [f"# Niche blueprint - \"{s['words']}\"" + (f" (seed: {s['link']})" if s.get("link") else ""),
         "", "You are the member's own Claude. Every number below was measured on public YouTube pages by the studio (no guess). Your ONE",
         "answer names the formulas and writes the ideas. Rules: each idea is built from TWO real parent videos of the WINNERS (or",
         "STILL GROWING) list below - by their ids; never a near-copy of a winner's title (a new promise in the winners' mould, never",
         "their words); quotes of 10 words at most; no fact you cannot source. Look at the two thumbnail sheets before you name the",
         "thumbnail formula.", "",
         f"## 1. The niche: {m.get('verdict')} ({m.get('score')}/100, confidence {m.get('confidence')}) - {m.get('head') or ''}",
         f"{w.get('n_uploads')} uploads on {w.get('n_channels')} channels; mode {w.get('mode')}; core words: {', '.join(w.get('core') or [])}"]
    for c in m.get("criteria") or []:
        L.append(f"- {c.get('status')}: {c.get('rule')} - {c.get('measured')}")
    on_ = w.get("on_niche") or {}
    L += ["", f"## 2. WINNERS (settled 4+ days, x = views / the video's own channel's usual; {WIN_X:g}x+)"
          + (f" - only the ones on the niche's own subject ({', '.join(w.get('anchors') or [])}; {on_.get('winners')} of {on_.get('of')})"
             if on_.get("only") else "")]
    for r in w.get("winners") or []:
        L.append(f"- {r['id']} | {_x(r)} | {_fmt(r['views'])} views | {r['age_d']} d | {r['channel']} | {_t(r['title'])}"
                 + _tag(r, w.get("anchors"))
                 + (f" | shape: {(ti.get('winner_shapes') or {}).get(r['id'])}" if (ti.get('winner_shapes') or {}).get(r['id']) else ""))
    if w.get("growing"):
        L += ["", f"## 2b. STILL GROWING (under {SETTLED_D} days, {GROW_X:g}x+ already - too young to call; ideas from them go in the lane \"growing\")"]
        L += [f"- {r['id']} | {r['x']}x | {_fmt(r['views'])} views | {r['age_d']} d | {r['channel']} | {_t(r['title'])}" + _tag(r, w.get("anchors"))
              for r in w["growing"]]
    L += ["", f"## 3. FLOPS (7+ days, {FLOP_X:g}x or less; {fl.get('too_young', 0)} more are too young to call)"]
    L += [f"- {r['id']} | {r['x']}x | {_fmt(r['views'])} views | {r['age_d']} d | {r['channel']} | {_t(r['title'])}"
          + _tag(r, w.get("anchors")) for r in fl.get("flops") or []]
    if fl.get("twins"):
        L += ["", "TWINS (the same subject: one won, one flopped - what differs?)"]
        L += [f"- WON {t['winner']['id']} {t['winner']['x']}x \"{t['winner']['title']}\" vs FLOPPED {t['flop']['id']} {t['flop']['x']}x "
              f"\"{t['flop']['title']}\" (shared: {', '.join(t['shared'])})" for t in fl["twins"]]
    L += ["", f"## 4. Title formulas (the idea scorer: {ti.get('n')} settled uploads" + (" on the niche's own subject" if ti.get("on_niche_only") else "")
          + f", the niche's usual = {ti.get('median_x')}x)"]
    L += [f"- \"{x['shape']}\" n={x['n']} median {x['median_x']}x, {round(100 * (x.get('share_above') or 0))}% above the usual"
          + (" (beats chance)" if x.get("beats_chance") else "") + f" - e.g. {x.get('example')}" for x in ti.get("shapes") or []]
    if ti.get("magnets"):
        L.append("Magnet words (lift): " + ", ".join(f"{x['token']} {x['lift']}x" for x in ti["magnets"]))
    if ti.get("anti"):
        L.append("Anti-magnets (lift): " + ", ".join(f"{x['token']} {x['lift']}x" for x in ti["anti"]))
    if (ti.get("villain") or {}).get("n"):
        L.append(f"\"They hid it\" titles (banned / buried / didn't want you to find): {ti['villain']['n']}, median {ti['villain']['median_x']}x")
    L += ["", "## 5. Thumbnails - LOOK at both sheets (W1.. = the winners in the order above, F1.. = the flops)"]
    for k in ("winners", "flops"):
        x = th.get(k) or {}
        L.append(f"- {k}: {x.get('path') or '(no sheet: the images could not be read)'}")
    L += ["", "## 6. Hooks (the first words of each video, from its captions)"]
    for h in ho.get("hooks") or []:
        L.append(f"- {h['kind'].upper()} {h['id']} {h.get('x')}x: " + (f"\"{h['hook']}\"" if h.get("hook") else f"({h.get('why')})"))
    L += ["", f"## 7. Video formula (the winners' chapters: share of the video per beat; length: winners {(fo.get('minutes') or {}).get('winner')} "
          f"min, flops {(fo.get('minutes') or {}).get('flop')} min)"]
    for b in fo.get("bars") or []:
        L.append(f"- {b['id']}: " + " > ".join(f"{x['title']} {x['share']}%" for x in b["beats"])
                 + (f" (most replayed at {b['replayed_at_pct']}%)" if b.get("replayed_at_pct") is not None else ""))
    L += ["", "## 8. To avoid", *[f"- shape \"{x['shape']}\": {round(100 * (x.get('share_above') or 0))}% above the usual (n={x['n']})" for x in av.get("low_shapes") or []],
          *[f"- risk: {x}" for x in av.get("risks") or []]]
    L += ["", "## Your answer - one JSON file, then: python -m studio.nichereverse save " + rid + " <that file>",
          "{",
          '  "formulas": [ {"name": "<2-5 words>", "title": "<the title formula>", "thumbnail": "<what the winners\' thumbnails share>",',
          '                 "hook": "<what the first 15 seconds do>", "video": "<the beats, with shares>", "evidence": ["<winner ids>"]} ],',
          '               (one formula, two at most when the winners split into two kinds)',
          '  "do_dont": [ {"do": "...", "dont": "...", "evidence": ["<ids: a winner for the DO, a settled flop for the DON\'T>"]} ],',
          f'  "ideas": [ {{"title": "...", "parents": ["<id>", "<id>"], "lane": "proven" | "growing", "why": "<one line: what it takes',
          '              from each parent>", "hook": "<its first sentence>", "thumbnail": "<one line>"} ]',
          f"               ({IDEAS_MIN}-{IDEAS_MAX} ideas; \"growing\" = at least one parent from STILL GROWING)",
          "}"]
    p = rdir(rid, "prompt.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return p


def _t(title):
    """a title as the prompt prints it: its own ' | ' (YouTube series names) never reads as the prompt's column separator"""
    return str(title or "").replace(" | ", " / ")


def _x(r):
    """x as the prompt prints it: the raw ratio, and what it counts as when the cap holds it (a 615x outlier counts 20x)"""
    xv = r.get("xv")
    return f"{r['x']}x" + (f" (counted {xv}x)" if xv is not None and r.get("x") is not None and xv < r["x"] else "")


def _tag(r, anchors):
    """the prompt's mark on a row that may not be the niche's subject"""
    if not r.get("on", True):
        return " | ANOTHER TOPIC of the niche's channels"
    if not r.get("named", True) and anchors:
        return f" | its title does not say \"{'/'.join(anchors)}\" - use it only if it is this niche's subject"
    return ""


_QUOTE = re.compile(r"\"([^\"]{3,})\"|“([^”]{3,})”")


def _norm(t):
    """a title's words in any script (Arabic, Cyrillic, Hindi... - as nichefinder._phrase_ok): [a-z0-9] alone made every non-Latin
    title '' - 'the same title twice' from idea 2 on, and a copied winner's title passed (the review's SHOULD 6)"""
    return " ".join(re.findall(r"[^\W_]+", (t or "").lower()))


def _copy(a, b):
    """near-copy: the same words in the same order (difflib) or 80 %+ of the idea's words are the winner's"""
    na, nb = _norm(a), _norm(b)
    if not na or not nb:
        return False
    if difflib.SequenceMatcher(None, na, nb).ratio() >= COPY_SIM:
        return True
    wa, wb = set(na.split()), set(nb.split())
    return len(wa) >= 4 and len(wa & wb) / len(wa) >= COPY_SIM


def _ev_ok(ev, known):
    """evidence = a list of ids, one at least, every one a video of this run (known) - the review's SHOULD 5: a pair or a formula
    with no evidence, or with ids from nowhere, was saved and shown as proven"""
    return isinstance(ev, list) and bool(ev) and all(isinstance(e, str) and e in known for e in ev)


def check(rid, ans):
    """Claude's answer -> the list of problems (empty = fine)"""
    w = facts(rid, "winners") or {}
    fl = facts(rid, "flops") or {}
    win = {r["id"]: r for r in w.get("winners") or []}
    grow = {r["id"]: r for r in w.get("growing") or []}
    flops = {r["id"]: r for r in fl.get("flops") or []}
    bad = []
    if not isinstance(ans, dict):
        return ["the answer is not a JSON object"]
    fs = ans.get("formulas")
    if not isinstance(fs, list) or not 1 <= len(fs) <= 2:
        bad.append("formulas: one, two at most")
    else:
        for i, x in enumerate(fs, 1):
            if not isinstance(x, dict) or not all(str(x.get(k) or "").strip() for k in ("name", "title", "thumbnail", "hook", "video")):
                bad.append(f"formula {i}: name, title, thumbnail, hook and video are all needed")
            elif not _ev_ok(x.get("evidence"), {**win, **grow}):
                bad.append(f"formula {i}: evidence = a list of the WINNERS / STILL GROWING ids of this run that show it (one at least)")
    dd = ans.get("do_dont")
    if not isinstance(dd, list) or not 2 <= len(dd) <= 10:
        bad.append("do_dont: 2-10 pairs")
    else:
        for i, x in enumerate(dd, 1):
            if not isinstance(x, dict) or not str(x.get("do") or "").strip() or not str(x.get("dont") or "").strip():
                bad.append(f"do_dont {i}: a DO and a DON'T")
            elif not _ev_ok(x.get("evidence"), {**win, **grow, **flops}):
                bad.append(f"do_dont {i}: evidence = a list of this run's ids (a winner for the DO, a settled flop for the DON'T) - one "
                           "at least, every one from the WINNERS / STILL GROWING / FLOPS lists")
    ideas = ans.get("ideas")
    if not isinstance(ideas, list) or not IDEAS_MIN <= len(ideas) <= IDEAS_MAX:
        bad.append(f"ideas: {IDEAS_MIN}-{IDEAS_MAX} of them (got {len(ideas) if isinstance(ideas, list) else 0})")
        ideas = ideas if isinstance(ideas, list) else []
    seen = set()
    for i, x in enumerate(ideas, 1):
        if not isinstance(x, dict) or not str(x.get("title") or "").strip():
            bad.append(f"idea {i}: no title")
            continue
        t = str(x["title"]).strip()
        if len(t) > 100:
            bad.append(f"idea {i}: the title is over YouTube's 100 characters")
        key = _norm(t) or t.lower()
        if key in seen:
            bad.append(f"idea {i}: the same title twice")
        seen.add(key)
        ps = x.get("parents")
        if not isinstance(ps, list) or len(ps) != 2 or len(set(ps)) != 2:
            bad.append(f"idea {i}: two different parent ids")
            ps = [p for p in ps or [] if isinstance(p, str)] if isinstance(ps, list) else []
        unknown = [p for p in ps if p not in win and p not in grow]
        if unknown:
            bad.append(f"idea {i}: {', '.join(map(str, unknown))} is not a winner (or still growing) of this run")
        lane = x.get("lane") or "proven"
        if lane not in ("proven", "growing"):
            bad.append(f"idea {i}: lane is \"proven\" or \"growing\"")
        elif lane == "growing" and not any(p in grow for p in ps):
            bad.append(f"idea {i}: a \"growing\" idea needs a parent from STILL GROWING")
        elif lane == "proven" and any(p in grow for p in ps):
            bad.append(f"idea {i}: a parent is still growing - lane \"growing\"")
        for v in list(win.values()) + list(grow.values()):
            if _copy(t, v["title"]):
                bad.append(f"idea {i}: a near-copy of the winner {v['id']} (\"{v['title'][:60]}\") - a new promise, never its words")
                break
    for path, text in _texts(ans):
        for q in _QUOTE.finditer(text):
            if len((q.group(1) or q.group(2) or "").split()) > QUOTE_MAX:
                bad.append(f"{path}: a quote of more than {QUOTE_MAX} words")
                break
    return bad


def _texts(o, path="answer"):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _texts(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o, 1):
            yield from _texts(v, f"{path}[{i}]")


def save(rid, path):
    s = state(rid)
    try:
        raw = open(path, encoding="utf-8").read()
    except OSError as e:
        raise SystemExit(f"cannot read {path}: {e}")
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", raw, re.S)
    try:
        ans = json.loads(m.group(1) if m else raw)
    except ValueError as e:
        raise SystemExit(f"the answer is not JSON: {e}")
    bad = check(rid, ans)
    if bad:
        raise SystemExit("NOT SAVED - fix these, then save again:\n  - " + "\n  - ".join(bad))
    _w(rdir(rid, "answer.json"), ans)
    rep = report(rid, ans)
    _put(rid, state="done", step=None, k=9, pct=100, eta_min=0, done=list(dict.fromkeys((s.get("done") or []) + ["ideas"])))
    return rep


# ------------------------------------------------------------------ the report
def report(rid, ans=None):
    s = state(rid)
    ans = ans if ans is not None else _j(rdir(rid, "answer.json"), None)
    m, w = facts(rid, "map") or {}, facts(rid, "winners") or {}
    byid = {r["id"]: r for r in (w.get("winners") or []) + (w.get("growing") or [])}
    flop = {r["id"]: r for r in (facts(rid, "flops") or {}).get("flops") or []}
    vids = dict(flop, **byid)
    ex = lambda ids: [{"id": i, "title": vids[i].get("title"), "x": vids[i].get("x"), "url": vids[i].get("url"), "won": i not in flop}   # noqa: E731
                      for i in (ids if isinstance(ids, list) else []) if isinstance(i, str) and i in vids]   # the real examples (SHOULD 5)
    picks = s.get("picks") or {}
    rep = {"id": rid, "words": s["words"], "link": s.get("link"), "made": s.get("created"), "verdict": m.get("verdict"), "score": m.get("score"),
           "head": m.get("head"),
           "formulas": [dict(f, examples=ex(f.get("evidence"))) for f in (ans or {}).get("formulas") or [] if isinstance(f, dict)],
           "do_dont": [dict(x, examples=ex(x.get("evidence"))) for x in (ans or {}).get("do_dont") or [] if isinstance(x, dict)],
           "ideas": [dict(x, n=i, parents=[byid.get(p, {"id": p}) for p in x.get("parents") or []], pick=picks.get(str(i)))
                     for i, x in enumerate((ans or {}).get("ideas") or [], 1)],
           "thumbs": {k: ((facts(rid, "thumbs") or {}).get(k) or {}).get("path") for k in ("winners", "flops")}, "risks": RISKS}
    _w(rdir(rid, "report.json"), rep)
    md = _md(rep)
    with open(rdir(rid, "report.md"), "w", encoding="utf-8") as f:
        f.write(md)
    with open(rdir(rid, "report.html"), "w", encoding="utf-8") as f:
        f.write(_html(rep))
    return rep


def _md(rep):
    L = [f"# Niche blueprint - {rep['words']}", "", f"**Saturation:** {rep.get('verdict')} ({rep.get('score')}/100) - {rep.get('head') or ''}", ""]
    real = lambda x, pre: [pre + "real examples: " + "; ".join(   # noqa: E731
        f"\"{v.get('title')}\" ({v.get('x')}x{'' if v.get('won', True) else ', flopped'}, {v.get('url')})" for v in x["examples"])] \
        if x.get("examples") else []
    for i, f in enumerate(rep["formulas"], 1):
        L += [f"## Winning formula {i}: {f.get('name')}", f"- Title: {f.get('title')}", f"- Thumbnail: {f.get('thumbnail')}",
              f"- Hook: {f.get('hook')}", f"- Video: {f.get('video')}", *real(f, "- "), ""]
    if rep["do_dont"]:
        L.append("## DO vs DON'T")
        for x in rep["do_dont"]:
            L += [f"- DO {x.get('do')} / DON'T {x.get('dont')}", *real(x, "  - ")]
        L.append("")
    L += ["## The studio's own risk rules"] + [f"- {x}" for x in RISKS] + [""]
    for lane, head in (("proven", "Ideas"), ("growing", "Still growing (from breakouts under 4 days old)")):
        xs = [x for x in rep["ideas"] if (x.get("lane") or "proven") == lane]
        if xs:
            L.append(f"## {head}")
            for x in xs:
                par = " + ".join(f"\"{p.get('title', p.get('id'))}\" ({p.get('x', '?')}x)" for p in x["parents"])
                L += [f"{x['n']}. **{x['title']}**" + (f" - {x['pick']}" if x.get("pick") else ""), f"   - from {par}",
                      f"   - why: {x.get('why') or ''}", f"   - hook: {x.get('hook') or ''}", f"   - thumbnail: {x.get('thumbnail') or ''}"]
            L.append("")
    return "\n".join(L)


def _html(rep):
    e = lambda s: html.escape(str(s or ""))           # noqa: E731
    card = lambda x: (f"<li value={e(x['n'])}><b>{e(x['title'])}</b>" + (f" <i>- {e(x['pick'])}</i>" if x.get("pick") else "")   # noqa: E731
                      + "<div class=p>from " + " + ".join(f"<a href='{e(p.get('url'))}'>{e(p.get('title', p.get('id')))}</a> ({e(p.get('x'))}x)"
                                                         for p in x["parents"])
                      + f"</div><div>{e(x.get('why'))}</div><div class=h>{e(x.get('hook'))}</div></li>")
    cards = "".join(f"<h2>{head}</h2><ol>" + "".join(card(x) for x in xs) + "</ol>"
                    for lane, head in (("proven", "Ideas"), ("growing", "Still growing (from breakouts under 4 days old)"))
                    for xs in [[x for x in rep["ideas"] if (x.get("lane") or "proven") == lane]] if xs)
    risks = "".join(f"<li>{e(x)}</li>" for x in RISKS)
    real = lambda x: ("<p class=p>Real examples: " + " · ".join(   # noqa: E731
        f"<a href='{e(v.get('url'))}'>{e(v.get('title'))}</a> ({e(v.get('x'))}x" + ("" if v.get("won", True) else ", flopped") + ")"
        for v in x["examples"]) + "</p>") if x.get("examples") else ""
    forms = "".join(f"<section><h2>{e(f.get('name'))}</h2><p><b>Title</b> {e(f.get('title'))}</p><p><b>Thumbnail</b> {e(f.get('thumbnail'))}</p>"
                    f"<p><b>Hook</b> {e(f.get('hook'))}</p><p><b>Video</b> {e(f.get('video'))}</p>{real(f)}</section>" for f in rep["formulas"])
    dd = "".join(f"<tr><td>{e(x.get('do'))}</td><td>{e(x.get('dont'))}</td></tr>"
                 + (f"<tr><td colspan=2>{real(x)}</td></tr>" if x.get("examples") else "") for x in rep["do_dont"])
    return (f"<!doctype html><meta charset=utf-8><title>Niche blueprint - {e(rep['words'])}</title><style>body{{font:15px/1.5 system-ui;"
            f"max-width:900px;margin:24px auto;padding:0 16px;background:#111;color:#eee}}a{{color:#8cf}}.p,.h{{color:#aaa;font-size:13px}}"
            f"td{{border-top:1px solid #333;padding:6px;vertical-align:top}}li{{margin:10px 0}}</style><h1>Niche blueprint - {e(rep['words'])}</h1>"
            f"<p>{e(rep.get('verdict'))} ({e(rep.get('score'))}/100) - {e(rep.get('head'))}</p>{forms}"
            f"<h2>DO vs DON'T</h2><table><tr><th>DO</th><th>DON'T</th></tr>{dd}</table><h2>The studio's own risk rules</h2><ul>{risks}</ul>"
            f"{cards}")


def pick(rid, n, what):
    """per idea: Write the script (a Script Reaper request from the idea, its parents and the formula) / Not for me. One pick of a run
    at a time, read strictly and written under its state.json lock: the page's click and the Claude tab's after_save (another
    process) wrote picks / write_after from an older read and erased each other's (the review's NIT); pressed twice = one request"""
    state(rid)                                         # (no such run: said before any lock file is made)
    if what == "write":
        from studio import scripter                    # noqa: F401 - imported before the lock (it is held for milliseconds)
    with JIO.locked(rdir(rid, "state.json")):
        return _pick_locked(rid, n, what)


def _pick_locked(rid, n, what):
    s = JIO.read_json(rdir(rid, "state.json"), None, strict=True)   # (under the lock: strict, as _put)
    if not isinstance(s, dict):
        raise SystemExit("the run's state could not be read just now - try again in a moment")
    ans = _j(rdir(rid, "answer.json"), None)
    if not ans:
        raise SystemExit("no ideas yet - the member's Claude answers first (prompt, then save)")
    ideas = ans.get("ideas") or []
    if not 1 <= n <= len(ideas):
        raise SystemExit(f"idea 1-{len(ideas)}")
    x = ideas[n - 1]
    picks = dict(s.get("picks") or {})
    if what == "no":
        picks[str(n)] = "not for me"                   # an idea that waited for the format leaves its queue (its script was made
        _put(rid, picks=picks, write_after=[k for k in s.get("write_after") or [] if k != n])   # anyway - the review's NIT)
        report(rid)
        return None
    if what != "write":
        raise SystemExit("write or no")
    had = str(picks.get(str(n)) or "")
    if had.startswith("script request "):
        return had.split()[2]                          # pressed twice / said twice: the request made the first time (the review's NIT 8)
    from studio import scripter as SC
    w = facts(rid, "winners") or {}
    byid = {r["id"]: r for r in (w.get("winners") or []) + (w.get("growing") or [])}
    f = (ans.get("formulas") or [{}])[0]
    par = [byid.get(p, {}) for p in x.get("parents") or []]
    notes = (f"From the niche blueprint of \"{s['words']}\": built from two winners - "
             + "; ".join(f"\"{p.get('title')}\" ({p.get('x')}x its channel's usual, {p.get('url')})" for p in par)
             + f". Why: {x.get('why') or ''}. Its hook: {x.get('hook') or ''}. The niche's formula - title: {f.get('title')}; hook: "
             f"{f.get('hook')}; video: {f.get('video')}. Our own video: a new title, our own structure and words, never a parent's.")[:3800]
    wait = [k for k in s.get("write_after") or [] if k != n]
    if w.get("mode") == "shorts":                      # a SHORT: ref= = its parent winner (the Shorts playbook measures its length)
        r = SC.new("write", topic=x["title"], notes=notes, ref=(par[0] or {}).get("url"))
    else:                                              # LONG videos: any ref= made it a Short (the review's MUST 0) - the niche's
        cid, crid = _format(rid, s)                    # own script format first (a catalogue of its best winner), then catalog=
        if not cid:
            picks[str(n)] = f"format request {crid}"
            _put(rid, picks=picks, write_after=wait + [n])
            report(rid)
            return crid
        r = SC.new("write", catalog=cid, topic=x["title"], minutes=_minutes(rid), notes=notes,
                   short="0")                          # long, whatever the format says (one made a Shorts format before short=0)
    picks[str(n)] = f"script request {r['id']}"
    _put(rid, picks=picks, write_after=wait)
    report(rid)
    return r["id"]


def _req(crid):
    """a Script Reaper request as its file says (status, result)"""
    from studio import scripter as SC
    return SC._j(SC.D("requests", crid + ".json"), {}) or {}


def _captioned(vid):
    """step 6 read this video's captions: the Script Reaper's cached transcript, not empty"""
    from studio import scripter as SC
    try:
        return os.path.getsize(SC.D("sources", str(vid), "transcript.txt")) > 0
    except OSError:
        return False


def _format(rid, s):
    """a LONG-video blueprint's script format - a Script Reaper catalogue of the niche's best winner whose captions step 6 read, else
    its best winner (nichefinder.to_script_reaper's long-form hand-off) - long-form whatever its length (short=0: a best winner of 3
    minutes or less made it a SHORTS format, so every idea's script was a Short - the review's SHOULD): (its id, None) once saved,
    (None, the request id) while it is made. One per blueprint; a failed or cancelled one is asked again by the next Write the script
    (the page keeps that button), never from a video YouTube would not read (every retry failed on it - the review's SHOULD)"""
    from studio import scripter as SC
    cid = s.get("catalog")
    if cid and os.path.exists(SC._catalog_path(cid)):
        return cid, None
    crid = s.get("catalog_rid")
    if crid:
        rq = _req(crid)
        cat = (rq.get("result") or {}).get("catalog")
        if rq.get("status") == "done" and cat and os.path.exists(SC._catalog_path(cat)):
            _put(rid, catalog=cat, catalog_rid=None)
            return cat, None
        if rq.get("status") in ("waiting", "running"):
            return None, crid
    win = (facts(rid, "winners") or {}).get("winners") or [{}]
    best = next((w for w in win if w.get("id") and _captioned(w["id"])), win[0])   # (read already: no YouTube call for its words)
    if not best.get("url"):
        raise SystemExit("this blueprint has no winner to learn the niche's script format from")
    notes = (f"From the niche blueprint of \"{s['words']}\": the niche's best winner ({best.get('x')}x its channel's usual) - the format "
             "its ideas are written in; their script requests follow by themselves once this format is saved.")
    r = SC.new_tagged("catalog", {"blueprint": rid}, url=best["url"], niche=s["words"], notes=notes, channel="3", short="0")
    _put(rid, catalog_rid=r["id"])
    return None, r["id"]


def _minutes(rid):
    """a long script's target: the winners' median length (step 7), 6-30 min - else the Script Reaper's 10"""
    m = ((facts(rid, "formula") or {}).get("minutes") or {}).get("winner")
    try:
        return str(int(round(min(30.0, max(6.0, float(m))))))
    except (TypeError, ValueError):
        return "10"


def after_save(rq):
    """scripter.save -> scripter._blueprint_after -> here: a saved FORMAT request of a blueprint (its "blueprint" tag) -> the script
    requests of the ideas that waited for it (write_after) -> their ids"""
    rq = rq or {}
    rid, cat = rq.get("blueprint"), (rq.get("result") or {}).get("catalog")
    if rq.get("kind") != "catalog" or rq.get("status") != "done" or not cat or not _ok_id(rid) or not os.path.exists(rdir(rid, "state.json")):
        return []
    made = []
    with JIO.locked(rdir(rid, "state.json")):          # the format + the ideas that waited for it as ONE change: a Not for me clicked
        s = _put(rid, catalog=cat, catalog_rid=None)   # meanwhile lands before it (out of the queue) or after it, never in between
        for n in list(s.get("write_after") or []):
            try:
                made.append(pick(rid, int(n), "write"))
            except (SystemExit, ValueError) as e:
                print(f"Niche blueprint {rid}: idea {n} could not be queued ({e})", flush=True)
    return made


# ------------------------------------------------------------------ console
def runs():
    out = []
    p = os.path.join(D, "runs")
    for rid in sorted(os.listdir(p)) if os.path.isdir(p) else []:
        s = _j(os.path.join(p, rid, "state.json"), None)
        if isinstance(s, dict):
            out.append(s)
    return out


def status(rid):
    s = state(rid)
    if s.get("state") == "running" and s.get("pid") and not _alive(s["pid"]):
        s = _put(rid, state="stopped", error=s.get("error") or "the runner stopped (the PC slept or the task was killed) - start it again")
    return s


def _print_status(s):
    st = s.get("state")
    k = s.get("k") or 0
    print(f"NICHE BLUEPRINT {s['id']} - \"{s['words']}\"" + (f" (seed {s['link']})" if s.get("link") else ""))
    if st == "running":
        print(f"  step {k}/9: {STEP_WORDS.get(s.get('step'), s.get('step'))} - about {s.get('eta_min')} min left")
    elif st == "claude":
        print(f"  steps 1-8 done - Claude writes the ideas now: python -m studio.nichereverse prompt {s['id']}, then save")
    elif st == "done":
        print(f"  done: {rdir(s['id'], 'report.md')}")
    elif st == "stopped":
        print(f"  STOPPED at step {k}/9: {s.get('error')}  (start it again: it goes on from there)")
    else:
        print(f"  {st}")


def main(a):
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd, rest = a[0], a[1:]
    opt = lambda f: rest[rest.index(f) + 1] if f in rest and rest.index(f) + 1 < len(rest) else None   # noqa: E731
    if cmd != "_run" and not _flag():
        raise SystemExit("The niche blueprint is not on yet (it is being tested) - RONA_REVERSE=1 turns it on for tests on this PC")
    if cmd == "start" and rest:
        words = " ".join(x for i, x in enumerate(rest) if not x.startswith("--") and (i == 0 or rest[i - 1] not in ("--link",)))
        mode = "shorts" if "--shorts" in rest else "long" if "--long" in rest else None
        live = _live()
        rid = start(words, link=opt("--link"), mode=mode, fresh="--fresh" in rest, here="--here" in rest)
        print(f"niche blueprint {rid}" + (" is running already (its own process) - python -m studio.nichereverse status " + rid
                                          if live and live.get("id") == rid else
                                          "" if "--here" in rest else " started (its own process) - python -m studio.nichereverse status " + rid))
        return 0
    if cmd == "_run" and rest:
        try:
            run(rest[0])
        except SystemExit:
            return 1
        return 0
    if cmd == "status" and rest:
        s = status(rest[0])
        if "--wait" in rest:
            t0 = time.time()
            while s.get("state") == "running" and time.time() - t0 < 480:
                time.sleep(10)
                s = status(rest[0])
        _print_status(s)
        return {"done": 0, "claude": 0, "running": 3}.get(s.get("state"), 1)
    if cmd == "prompt" and rest:
        s = state(rest[0])
        if s.get("state") not in ("claude", "done"):
            raise SystemExit("steps 1-8 are not done yet - status " + rest[0])
        p = rdir(rest[0], "prompt.md")
        print(open(p, encoding="utf-8").read())
        print(f"(this prompt: {p})")
        return 0
    if cmd == "save" and len(rest) >= 2:
        rep = save(rest[0], rest[1])
        print(f"saved: {len(rep['ideas'])} ideas -> {rdir(rest[0], 'report.md')}")
        try:                                    # (2026-11-30) the NEXT STEP block: one question with what to do next (studio/suggest.py)
            from studio import suggest as _SG
            _SG.emit("niche_found")
        except Exception:                       # noqa: BLE001 - a suggestion never stops this
            pass
        return 0
    if cmd == "report" and rest:
        rep = report(rest[0])
        print(json.dumps(rep, ensure_ascii=False, indent=1) if "--json" in rest else _md(rep))
        return 0
    if cmd == "pick" and len(rest) >= 3:
        r = pick(rest[0], int(rest[1]), rest[2])
        pk = str((state(rest[0]).get("picks") or {}).get(str(int(rest[1]))) or "")
        print(f"idea {rest[1]}: " + ("not for me" if not r else
                                     f"the niche's script format comes first (Script Reaper request {r}, from its best winner) - say: process "
                                     f"my script requests; this idea's script request follows by itself once the format is saved"
                                     if pk.startswith("format request") else f"Script Reaper request {r} - say: process my script requests"))
        return 0
    if cmd == "list":
        for s in runs():
            print(f"{s['id']}  {s.get('state'):8s} \"{s['words']}\"" + (f"  {s['link']}" if s.get("link") else ""))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    sys.exit(main(sys.argv[1:]))
