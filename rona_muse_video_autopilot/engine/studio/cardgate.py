# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The final card gate: a finished long b-roll video never ships a dark text card where footage should be (2026-11-23 - the owner:
"these text cards, i have no clues why they are still an issue on V5. many users complain abt it ... get it sorted out definitely";
his 21-minute yacht video showed 34 shots as a dark full-screen card with the planner's note of what to look for on it -
"Wikipedia page for recreational trawler design", "steel hull plating"). hf_build never draws such a card any more
(_no_empty_cards: the picture next to it is held); this gate catches what that fix cannot reach - render parts made before the
update, stale files, a regression - on every finish and post path: the render's own join (render_parts: the console, the batch
queue, the assembly line, --only, retime, the Cloud join), the page pipeline (app/jobs.py), app.status done, the Post box and its
upload plan (studio/videopost.py) and Autopilot's ready card. No model, no network: it reads the render parts' pages (about 0.3 s
for 16 parts); only a video whose part pages are gone is looked at on its frames.

    python -m studio.cardgate <slug> [video] [--frames] [--json]     exit 0 = deliverable, 1 = not: the shots, their words, the fix

HARD (never delivered):
- a full-screen card (<div id="sN" class="clip card"> - only hf_build.card_html writes that class) on a footage shot (video, image,
  screenshot), unless its words are that shot's own "card" or a plan card's on the same page (fb24989: a page's first shot that
  borrows the card after it)
- any card whose words are one of its shot's searches (queries / queries_planned, 3+ words)
- 10 s or more of the style's backdrop loop alone (hf/holds.json: no picture at all there)
- a stale file: a sound pass made on an older render; a part rendered again after the join
WARN lines: each held shot (whose picture it shows, how long), a shorter backdrop stretch, a video made before this check whose
part pages are gone (unchecked: --frames looks at its frames).
Every refusal names the shots, their words and their parts, then the fix in order (message())."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import functools, html, json, math, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = os.path.join(ROOT, "projects")
FOOT = ("video", "image", "screenshot")
BACKDROP_HARD = 10.0          # this long or longer with only the backdrop loop (no picture): never delivered
CARD_SHARE = 0.75             # a frame is a card when this share of its pixels sits within CARD_NEAR RGB steps of the plan's card
CARD_NEAR = 60                # background AND its mid-tones never outnumber its bright text by more than CARD_MID (a flat dark stage
CARD_TEXT = 0.002             # ... and a card HAS text: at least this share of bright pixels (2026-11-24 review: the branch's own
#                               dark grid backdrops - bg1-grid-warp / bg3-grid-dots: 0 % bright - read as cards on the frame paths)
CARD_MID = 0.02               # with a little crisp white text, not a dark picture). Calibrated on this PC's finished videos: the yacht's
#                               34 card frames - 32 (the other 2 lie under a full-screen map, its pages say them) -, 0 of 22 of its
#                               footage frames (2 dark ones the share alone took), the learjet's callout template over a dark jet: none
_CARD_EL = re.compile(r'\s*<div id="s(\d+)" class="clip card"')
_CACHE = {}


def _j(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _w(t):
    return re.findall(r"[^\W_]+", str(t or "").lower())


def _mt(p):
    try:
        return os.path.getmtime(p)
    except OSError:
        return None


def applies(slug):
    """a long b-roll video (a plan with shots, built by hf_build): True. A Shorts / hookdoc / stickman / 3D project, or no plan: False"""
    pd = os.path.join(PROJ, slug)
    if os.path.isfile(os.path.join(pd, "shorts.json")):
        return False
    plan = _j(os.path.join(pd, "plan.json"))
    longf = isinstance(plan, dict) and isinstance(plan.get("shots"), list) and any(
        isinstance(s, dict) and s.get("kind") in FOOT for s in plan["shots"])
    ed = os.path.join(pd, "edit.json")
    if os.path.isfile(ed):                               # a hook doc's edit.json - unless a long-form plan.json NEWER than it
        try:                                             # made this render (studio.sounddesign's rule: a request re-made in
            newer = os.path.getmtime(os.path.join(pd, "plan.json")) > os.path.getmtime(ed)   # another style after a hook doc
        except OSError:                                  # try keeps its old edit.json - the gate skipped that video on every
            newer = False                                # path; 2026-11-24, Papi's finishing round)
        if not (newer and longf):
            return False
    return longf


def parts_of(slug, parts=None):
    """the video's render parts -> [(k, the part's project folder)]: parts (a count) / parts.json's count, else the _pK folders there;
    no part: [(0, the project itself)] when it has a page of its own"""
    proj = os.path.join(PROJ, slug)
    n = parts if isinstance(parts, int) and parts > 0 else 0
    if not n:
        try:
            n = int((_j(os.path.join(proj, "parts.json"), {}) or {}).get("parts") or 0)
        except (TypeError, ValueError):
            n = 0
    if not n:
        while os.path.isdir(f"{proj}_p{n + 1}"):
            n += 1
    if n:
        return [(k, f"{proj}_p{k}") for k in range(1, n + 1)]
    return [(0, proj)] if os.path.isfile(os.path.join(proj, "hf", "index.html")) else []


def _card_words(c):
    """the words card_html shows for a card dict"""
    c = c if isinstance(c, dict) else {}
    out = [str(c.get("kicker") or "")]
    typ = c.get("type", "statement")
    if typ == "list":
        out += [str((it.get("text") if isinstance(it, dict) else it) or "")
                for it in (c.get("items") if isinstance(c.get("items"), list) else [])]   # (round 5: a hand-made odd card)
    elif typ == "stat":
        out += ["0", str(c.get("unit") or ""), str(c.get("label") or "")]
    else:
        out += str(c.get("text") or "").split("\n")
    return _w(" ".join(out))


def _shot_ends(shots, total):
    S = sorted((s for s in shots if isinstance(s, dict) and isinstance(s.get("start"), (int, float))
                and not isinstance(s.get("start"), bool)), key=lambda s: float(s["start"]))   # ("start": null - never a crash)
    return {s.get("id"): (float(S[i + 1]["start"]) if i + 1 < len(S) else float(total)) for i, s in enumerate(S)}


def _page(k, pd):
    """one page as built -> (HARD rows, WARN lines); None = no page there"""
    page_p = os.path.join(pd, "hf", "index.html")
    try:
        page = open(page_p, encoding="utf-8").read()
    except OSError:
        return None
    plan = _j(os.path.join(pd, "plan.json"), {}) or {}
    shots = {s.get("id"): s for s in (plan.get("shots") or []) if isinstance(s, dict)}
    plan_cards = [set(_card_words(s.get("card"))) for s in shots.values() if s.get("kind") == "card" and isinstance(s.get("card"), dict)]
    hard, warn = [], []
    for ln in page.splitlines():
        m = _CARD_EL.match(ln)
        if not m:
            continue
        sid = int(m.group(1))
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", ln)).split())
        ws = _w(text)
        s = shots.get(sid) or shots.get(str(sid)) or {}
        qs = [q for q in list(s.get("queries") or []) + list(s.get("queries_planned") or []) if isinstance(q, str) and len(_w(q)) >= 3]
        if ws and any(_w(q) == ws for q in qs):
            hard.append({"part": k, "id": sid, "words": text[:90], "why": "search"})
        elif s.get("kind") in FOOT:
            own = set(_card_words(s["card"])) if isinstance(s.get("card"), dict) else None
            if ws and ((own is not None and set(ws) <= own) or any(set(ws) <= pc for pc in plan_cards)):
                continue                                 # (its own card, as designed / the card after it, borrowed: fb24989)
            hard.append({"part": k, "id": sid, "words": text[:90], "why": "placeholder"})
    hj = _j(os.path.join(pd, "hf", "holds.json"), {}) or {}
    tm = hj.get("t") if isinstance(hj.get("t"), dict) else {}
    for t0, t1, ids in hj.get("backdrop") or []:
        try:
            ln_ = float(t1) - float(t0)
        except (TypeError, ValueError):
            continue
        if ln_ >= BACKDROP_HARD:
            hard.append({"part": k, "id": ids[0] if ids else None, "ids": list(ids), "words": f"{ln_:.1f} s with no picture (shots "
                         f"{', '.join(map(str, ids))})", "why": "backdrop"})
        else:
            warn.append(f"part {k}: shots {', '.join(map(str, ids))} - the style's backdrop loop, no footage ({ln_:.1f} s)")
    for sid, who in (hj.get("held") or {}).items():
        if who is None:
            continue
        t = tm.get(str(sid)) or [0, 0]
        try:
            sec = float(t[1]) - float(t[0])
        except (TypeError, ValueError, IndexError):
            sec = 0.0
        warn.append(f"part {k}: shot {sid} has no footage - it holds shot {who}'s picture ({sec:.1f} s)")
    return hard, warn


def _hex(c, default=(10, 18, 32)):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", str(c or "").strip())
    return tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)) if m else default


def _frame(video, at):
    """the frame of video at `at` s, 160x90 RGB bytes (b"" when it cannot be read)"""
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(at, 0.0):.3f}", "-i", video, "-frames:v", "1", "-vf", "scale=160:90",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=120)
        return r.stdout if len(r.stdout) >= 160 * 90 * 3 else b""
    except (OSError, subprocess.SubprocessError):
        return b""


FRAME = _frame                # (the frame reader - the selftest stubs it)


def card_like(px, bg):
    """a frame (RGB bytes) that is a dark text card: CARD_SHARE of its pixels within CARD_NEAR steps of the card background, and its
    mid-tones (luminance 70-169) at most its bright pixels (170+: the text) + CARD_MID - a dark night shot or a template drawn over a
    dark picture has its mid-tones, a card only the anti-aliased edges of its words"""
    n = len(px) // 3
    if not n:
        return False
    R, G, B = bg
    near = bright = mid = 0
    for i in range(0, n * 3, 3):
        r, g, b = px[i], px[i + 1], px[i + 2]
        if abs(r - R) <= CARD_NEAR and abs(g - G) <= CARD_NEAR and abs(b - B) <= CARD_NEAR:
            near += 1
        lum = (r * 299 + g * 587 + b * 114) / 1000
        if lum >= 170:
            bright += 1
        elif lum >= 70:
            mid += 1
    return near >= CARD_SHARE * n and mid <= bright + CARD_MID * n and bright >= CARD_TEXT * n


def _jd(p):
    x = _j(p)
    return x if isinstance(x, dict) else {}


def _fnum(x, d=0.0):
    """a finite number, else d (a hand-edited file never crashes the gate: it failed open at done)"""
    try:
        f = float(x) if not isinstance(x, bool) else d
    except (TypeError, ValueError, OverflowError):
        return d
    return f if math.isfinite(f) else d


def _todo(shots, reg, total, off=0.0, part=None, bg=(10, 18, 32)):
    """the footage shots with no file - never one with its OWN card, drawn on purpose (the page check passes it too: round 4) - each
    at its middle + off -> [(shot, time, part, background)]"""
    ends = _shot_ends(shots, total)
    out = []
    for s in shots:
        st = s.get("start")
        if (s.get("kind") in FOOT and isinstance(st, (int, float)) and not isinstance(st, bool) and math.isfinite(st)   # (no start time
                and not (isinstance(reg.get(str(s.get("id"))), dict) and reg[str(s.get("id"))].get("file"))           #  yet: nothing to
                and not (isinstance(s.get("card"), dict) and _card_words(s["card"]))):                                 #  look at)
            out.append((s, off + (float(st) + _fnum(ends.get(s.get("id")), float(st) + 1)) / 2, part, bg))
    return out


def _read(video, todo):
    """video's frames at those times -> (HARD rows: the card-like ones, how many frames could not be read)"""
    if not todo:
        return [], 0
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(lambda x: (x, FRAME(video, x[1])), todo))
    rows = [{"part": k, "id": s.get("id"), "words": str(s.get("must_show") or "")[:90], "why": "frame"}
            for (s, _, k, bg), px in got if px and card_like(px, bg)]
    return rows, sum(1 for _, px in got if not px)


def _frames(k, pd, video, main_plan=None):
    """the no-footage shots of a page (pd's plan + sources.json: a footage shot whose row has no file) looked at on video's frames, at
    each shot's middle -> (HARD rows: the card-like ones, how many frames could not be read - round 5: a card it saw is kept, an
    unread frame never passes as footage)"""
    plan, reg = _jd(os.path.join(pd, "plan.json")), _jd(os.path.join(pd, "sources.json"))
    total = _fnum(_jd(os.path.join(pd, "words.json")).get("duration")) + 0.4
    mp_ = main_plan if isinstance(main_plan, dict) and main_plan else plan
    bg = _hex((mp_.get("da") if isinstance(mp_.get("da"), dict) else {}).get("background"), (10, 18, 32))
    return _read(video, _todo([s for s in plan.get("shots") or [] if isinstance(s, dict)], reg, total, 0.0, k, bg))


def _new():
    return {"hard": [], "warn": [], "unchecked": [], "parts": []}


def _kept1(pd, since):
    """ONE render part as rendered, from what its folder keeps (free_space clears its hf/ and media, never out/part.mp4 nor its *.json)
    -> (its plan, its sources, its words.json) - None unless all three are there and trusted: no newer than its part.mp4 (when kept)
    nor than `since` (the final / its stamp), with its voice_cut start (slice.py: where it sits in the final). A re-slice or an
    --only run rewrites them before it renders - one that stopped left files its render never used (2026-11-24 review, round 4)"""
    if pd is None:
        return None
    fs = [os.path.join(pd, f) for f in ("plan.json", "sources.json", "words.json")]
    mts = [_mt(f) for f in fs]
    lims = [x for x in (_mt(os.path.join(pd, "out", "part.mp4")), since) if x is not None]
    if None in mts or (lims and max(mts) > min(lims) + 1):
        return None
    p, r, w = (_j(f) for f in fs)
    vc = w.get("voice_cut") if isinstance(w, dict) else None
    if not (isinstance(p, dict) and isinstance(p.get("shots"), list) and isinstance(r, dict) and isinstance(vc, list) and vc
            and isinstance(vc[0], (int, float)) and not isinstance(vc[0], bool) and math.isfinite(vc[0])):
        return None
    return p, r, w


def _final_frames(v, slug, proj, vp, since, ks, frames):
    """render parts ks no page could check: the final's own frames at their no-footage shots AS RENDERED, each part on its own (round
    5). A part whose kept files are there and trusted (_kept1) is read on them - its plan's kinds, its own times + its voice_cut start,
    its sources - never the project's (a redo, a `review cards`, a retime after the final changed those). The others (not kept or not
    trusted - a re-slice, an --only run that stopped, a folder gone; a project with no parts, ks empty) are read on the project's
    plan + sources, at the shots no checked or trusted part holds - only when neither changed after the OLDEST of their renders
    (their part.mp4) and `since`, else stale_final. A frame that cannot be read: unchecked. frames=False: "unchecked" (the caller's
    WARN says why)"""
    if not frames:
        v["unchecked"] = True
        return
    pl, todo, rest = dict(parts_of(slug)), [], []
    for k in sorted({x for x in ks or [] if isinstance(x, int) and not isinstance(x, bool)}):
        got = _kept1(pl.get(k), since)
        if got is None:
            rest.append(k)
            continue
        p, r, w = got
        bg = _hex((p.get("da") if isinstance(p.get("da"), dict) else {}).get("background"), (10, 18, 32))
        todo += _todo([s for s in p["shots"] if isinstance(s, dict)], r, _fnum(w.get("duration")) + 0.4, float(w["voice_cut"][0]), k, bg)
    if rest or not ks:
        lim = min([since] + [m for m in (_mt(os.path.join(pl[k], "out", "part.mp4")) for k in rest if k in pl) if m is not None])
        if max(_mt(os.path.join(proj, f)) or 0 for f in ("plan.json", "sources.json")) > lim + 1:   # (a redo / re-fetch / retime
            v["hard"].append({"part": None, "id": None, "why": "stale_final",      #  since that render: its frames would be read at
                              "words": f"{os.path.basename(vp)} was made before this video's plan or footage changed (plan.json / "   # the
                                       f"sources.json are newer) - the check cannot tell which of its shots were cards",   # wrong shots)
                              "fix": f"render again: python -m studio.render_parts {slug} --detach, then the sound pass"})
            return
        other = set()                                    # (the shots a checked or trusted part holds: never read on these files)
        if all(k in pl for k in rest):
            for k, pd in pl.items():
                if k not in rest:
                    other |= {str(s.get("id")) for s in _jd(os.path.join(pd, "plan.json")).get("shots") or [] if isinstance(s, dict)}
        plan = _jd(os.path.join(proj, "plan.json"))
        todo += _todo([s for s in plan.get("shots") or [] if isinstance(s, dict) and str(s.get("id")) not in other],
                      _jd(os.path.join(proj, "sources.json")), _fnum(_jd(os.path.join(proj, "words.json")).get("duration")) + 0.4, 0.0,
                      rest[0] if len(rest) == 1 else None, _hex((plan.get("da") if isinstance(plan.get("da"), dict) else {}).get(
                          "background"), (10, 18, 32)))
    rows, unread = _read(vp, todo)
    if unread:
        v["unchecked"] = True
        v["warn"].append(f"{unread} of its no-footage shots' frames could not be read - not checked")
    seen = {str(r.get("id")) for r in v["hard"] if r.get("id") is not None}   # (one row a shot: its page's, else its frame's)
    v["hard"] += [r for r in rows if str(r.get("id")) not in seen]


def check_parts(slug, parts=None, rebuilt=()):
    """the parts AS RENDERED: a part rebuilt for this render (rebuilt), one with no render yet, or one whose page is not newer than its
    out/part.mp4 is read on its page; one whose page was built again after its render is read on the render's own frames (the page
    is not what it shows) -> {"hard": [rows], "warn": [lines], "unchecked": [parts], "parts": [k]}"""
    v = _new()
    for k, pd in parts_of(slug, parts):
        page, mp4 = os.path.join(pd, "hf", "index.html"), os.path.join(pd, "out", "part.mp4")
        v["parts"].append(k)
        mp, mr = _mt(page), _mt(mp4)
        if mp is None:                                   # no page: read on the final's frames - also a part whose folder is
            v["unchecked"].append(k)                     # gone entirely (no part.mp4 either: it passed silently before -
            continue                                     # 2026-11-24, Papi's finishing round)
        if k in rebuilt or mr is None or mp <= mr:
            hw = _page(k, pd)
            if hw:
                v["hard"] += hw[0]; v["warn"] += hw[1]
            continue
        if max(_mt(os.path.join(pd, f)) or 0 for f in ("plan.json", "sources.json")) > mr + 1:   # (its files were rewritten with
            v["unchecked"].append(k)                     # that page - a re-slice / an --only run: what its render used is gone;
            continue                                     # the final's frames decide - 2026-11-24 review, round 4)
        rows, unread = _frames(k, pd, mp4, _j(os.path.join(PROJ, slug, "plan.json"), {}))
        v["hard"] += rows
        if unread:                                       # (round 5: the cards it saw stay HARD - an --only render stops on
            v["unchecked"].append(k)                     #  them; the frames it could not read: unchecked)
    return v


def scan(slug):
    """every render part's page as built now (the page pipeline, right after its build) -> check_parts' answer; None = not a long
    b-roll video (a Shorts / hookdoc project, no plan)"""
    if not applies(slug):
        return None
    return check_parts(slug, rebuilt=tuple(k for k, _ in parts_of(slug)))


def message(slug, v, video=None):
    """a refusal in plain words: the shots, their words and their parts, then the fix in order (a row of a hand-edited stamp - a part
    written as text, no "why" - never crashes it: the gate failed open at app.status done, 2026-11-24 review round 4)"""
    why = lambda r: str(r.get("why") or "")
    part = lambda r: r.get("part") if isinstance(r.get("part"), int) and not isinstance(r.get("part"), bool) else None
    rows = [r for r in v.get("hard") or [] if isinstance(r, dict)]
    stale = [r for r in rows if why(r).startswith("stale")]
    cards = [r for r in rows if not why(r).startswith("stale")]
    out = []
    if stale:
        out += [str(r.get("words") or "") for r in stale]
    if cards:
        ids = []
        for r in cards:
            for i in (r.get("ids") if isinstance(r.get("ids"), list) else None) or [r.get("id")]:
                if i is not None and i not in ids:
                    ids.append(i)
        parts = sorted({part(r) for r in cards if part(r)})
        n = len([r for r in cards if why(r) != "backdrop"])
        bd = [r for r in cards if why(r) == "backdrop"]
        head = (f"{n} shot{'s' if n != 1 else ''} of {slug} show{'s' if n == 1 else ''} a dark text card where footage should be"
                if n else "")
        if bd:
            head += ("; " if head else f"{slug}: ") + "; ".join(f"part {r.get('part')}: {r.get('words')}" for r in bd)
        out.append(head + ":")
        by = {}
        for r in cards:
            if why(r) != "backdrop":
                by.setdefault(part(r), []).append(f"shot {r.get('id')} \"{r.get('words')}\"")
        out += [(f"  part {p}: " if p is not None else "  on the final's frames: ") + ", ".join(x)   # (a part None next to a number
                for p, x in sorted(by.items(), key=lambda kv: (kv[0] is None, kv[0] or 0))]   # crashed this sort: None last)
        ids_s = ",".join(map(str, ids))
        only = f" --only {','.join(map(str, parts))}" if parts and all(part(r) for r in cards) else ""   # (a shot whose part is
        out += ["The fix, in this order (Claude):",                                                       #  unknown: every part)
                f"  1. python -m studio.review redo {slug} {ids_s} --hard --detach   (new searches - watch it with python -m app.status "
                f"check {slug} until it has ended)",
                f"  2. python -m studio.review hardmiss {slug}   (the video's own clips first, then the card prompt for the rest)",
                f"  3. python -m studio.review lines {slug} {ids_s}   (LOOK at every new pick against its line)",
                f"  4. python -m studio.render_parts {slug}{only} --detach   (watch it with python -m app.status check {slug} until it has "
                f"ended)",
                f"  5. the sound pass on projects/{slug}/out/{slug}.mp4 (the sound-design skill)",
                f"  6. python -m app.status done {slug} {slug}/out/{slug}_sd.mp4",
                "A video the studio page is still making (not done yet): press Resume on its card (an Autopilot video: Try again "
                "on its card in Autopilot)."]
    elif stale:
        out.append("The fix: " + "; ".join(dict.fromkeys(str(r.get("fix")) for r in stale if r.get("fix"))))
    return "\n".join(out)


def stamp(slug, final):
    """after a clean join, QC and doctor: out/cardgate.json - the final as checked (its size and time), ok, the WARN lines - so the
    gate still knows it once the part folders are cleared (free_space keeps out/ and *.json) -> the parts' answer (its WARN lines
    go to render.log)"""
    v = check_parts(slug) if applies(slug) else _new()
    try:
        st = os.stat(final)
        with open(os.path.join(os.path.dirname(final), "cardgate.json"), "w", encoding="utf-8") as f:
            json.dump({"video": os.path.basename(final), "size": st.st_size, "mtime": st.st_mtime,
                       "ok": not v["hard"] and not v.get("unchecked"), "hard": v["hard"], "warn": v["warn"],
                       "unchecked": list(v.get("unchecked") or []), "at": round(time.time(), 1)}, f, indent=1)
    except OSError as e:
        print(f"[cards] the gate's stamp was not written ({type(e).__name__}: {e})", flush=True)
    return v


def _video_path(slug, video):
    if not video:
        return None
    v = str(video).replace("\\", "/")
    if os.path.isabs(v):
        return os.path.normpath(v)
    v = v[len("projects/"):] if v.startswith("projects/") else v
    return os.path.normpath(os.path.join(PROJ, *v.split("/")))


def verdict(slug, video=None, frames=False):
    """a delivered file -> {"hard": [rows], "warn": [lines], "unchecked": bool, "video": its path}; None = not a long b-roll video.
    video None: the newest of out/<slug>_sd.mp4 / out/<slug>.mp4 (none: the parts). The stamp of out/<slug>.mp4 when its size and
    time match; a derived file (the sound pass's _sd.mp4) must be newer than out/<slug>.mp4, and out/<slug>.mp4 newer than every
    part.mp4 still there. No stamp (joined before this check): the parts as rendered while their pages are there; pages gone:
    frames=True looks at the final's frames (each footage shot with no file, at its middle), frames=False says "unchecked"."""
    if not applies(slug):
        return None
    proj = os.path.join(PROJ, slug)
    out_d = os.path.join(proj, "out")
    final = os.path.join(out_d, f"{slug}.mp4")
    vp = _video_path(slug, video)
    if vp is None:
        vp = next((p for p in (os.path.join(out_d, f"{slug}_sd.mp4"), final) if os.path.isfile(p)), None)
    plist = parts_of(slug)
    key = (slug, vp, bool(frames), _mt(vp) if vp else None, _mt(final), _mt(os.path.join(out_d, "cardgate.json")),
           _mt(os.path.join(proj, "plan.json")), _mt(os.path.join(proj, "sources.json")), _mt(os.path.join(proj, "words.json")),
           tuple((_mt(os.path.join(pd, "hf", "index.html")), _mt(os.path.join(pd, "out", "part.mp4")),   # (what the frame paths read:
                  _mt(os.path.join(pd, "plan.json")), _mt(os.path.join(pd, "sources.json")), _mt(os.path.join(pd, "words.json")))
                 for _, pd in plist))                    #  a re-fetch never meets an old answer - rounds 3, 4)
    if key in _CACHE:
        return json.loads(json.dumps(_CACHE[key]))
    v = dict(_new(), unchecked=False, video=vp)
    if vp is None or not os.path.isfile(vp):
        c = check_parts(slug)
        v.update(hard=c["hard"], warn=c["warn"], unchecked=bool(c["unchecked"]))
    else:
        base = final if os.path.isfile(final) else vp
        if os.path.normcase(vp) != os.path.normcase(base) and _mt(vp) < _mt(base):
            v["hard"].append({"part": None, "id": None, "why": "stale_sound",
                              "words": f"{os.path.basename(vp)} is older than the render {os.path.basename(base)}: the sound pass ran on "
                                       f"an older render",
                              "fix": f"run the sound pass again on projects/{slug}/out/{slug}.mp4, then deliver its new _sd.mp4"})
        newer = [k for k, pd in plist if (_mt(os.path.join(pd, "out", "part.mp4")) or 0) > _mt(base) + 1]
        if newer:
            v["hard"].append({"part": None, "id": None, "why": "stale_join",
                              "words": f"part{'s' if len(newer) > 1 else ''} {', '.join(map(str, newer))} {'were' if len(newer) > 1 else 'was'} "
                                       f"rendered again after the join: {os.path.basename(base)} does not hold {'them' if len(newer) > 1 else 'it'}",
                              "fix": f"join again: python -m studio.render_parts {slug} --only {','.join(map(str, newer))} --detach, then the "
                                     f"sound pass"})
        s = _j(os.path.join(out_d, "cardgate.json"))
        st = os.stat(base)
        if (isinstance(s, dict) and s.get("size") == st.st_size and isinstance(s.get("mtime"), (int, float))
                and abs(float(s["mtime"]) - st.st_mtime) < 0.01):
            v["hard"] += [r for r in (s.get("hard") if isinstance(s.get("hard"), list) else []) if isinstance(r, dict)]
            v["warn"] += [str(x) for x in (s.get("warn") if isinstance(s.get("warn"), list) else [])]   # (round 5: a hand-edited
            #                                                                                            stamp never crashes it)
            if s.get("unchecked"):                       # (parts the join could not read: never a silent pass - 2026-11-24;
                ks = [k for k in (s["unchecked"] if isinstance(s["unchecked"], list) else []) if isinstance(k, int)]   # round 3:
                v["warn"].append(f"parts {', '.join(map(str, ks)) or '?'} were not checked at the join (their pages were gone)")
                at = s.get("at") if isinstance(s.get("at"), (int, float)) else 0   # their frames, at their shots)
                _final_frames(v, slug, proj, vp, max(_mt(base) or 0, float(at)), ks, frames)
        elif any(os.path.isfile(os.path.join(pd, "hf", "index.html")) for _, pd in plist):
            c = check_parts(slug)
            v["hard"] += c["hard"]; v["warn"] += c["warn"]
            if c["unchecked"]:                           # (2026-11-24 review: an unchecked part never passes unseen - the
                v["warn"].append(f"parts {', '.join(map(str, c['unchecked']))}: their pages are gone - not checked on them")
                _final_frames(v, slug, proj, vp, _mt(base) or 0, c["unchecked"], frames)   # final's frames at THEIR shots)
        else:
            if not frames:
                v["warn"].append(f"made before the text-card check and its part pages are gone: not checked (python -m "
                                 f"studio.cardgate {slug} <video> --frames looks at its frames)")
            _final_frames(v, slug, proj, vp, _mt(base) or 0, [k for k, _ in plist], frames)
    if len(_CACHE) > 400:                                # (the page asks often: one answer per video and file state)
        _CACHE.clear()
    _CACHE[key] = json.loads(json.dumps(v))
    return v


def problem(slug, video=None, frames=False):
    """the refusal for a delivered file (message()) or None: deliverable - also 'unchecked' (frames=False) and any video that is not a
    long b-roll video"""
    v = verdict(slug, video, frames)
    return message(slug, v, video) if v and v["hard"] else None


def parts_problem(slug, parts=None, rebuilt=()):
    """the render parts as rendered (check_parts) -> the refusal, or None (none HARD; not a long b-roll video)"""
    if not applies(slug):
        return None
    v = check_parts(slug, parts, rebuilt)
    return message(slug, v) if v["hard"] else None


def main(a):
    if not a or a[0].startswith("-"):
        sys.exit(__doc__)
    slug, rest = a[0], [x for x in a[1:] if not x.startswith("--")]
    v = verdict(slug, rest[0] if rest else None, frames="--frames" in a)
    if "--json" in a:
        print(json.dumps(v, indent=1, ensure_ascii=False))
    elif v is None:
        print(f"[cards] {slug}: not a long b-roll video (a Shorts / hookdoc / stickman / 3D project, or no plan) - nothing to check")
    else:
        what = os.path.relpath(v["video"], PROJ).replace(os.sep, "/") if v.get("video") else "its render parts"
        if v["hard"]:
            print(f"[cards] NOT DELIVERED - {what}\n" + message(slug, v))
        else:
            print(f"[cards] {'UNCHECKED' if v['unchecked'] else 'OK'} - {what}: no dark text card where footage should be")
        for x in v["warn"]:
            print(f"  WARN {x}")
    sys.exit(1 if v and v["hard"] else 0)


def _loud(fn):
    """a gate call that fails says so (2026-11-24 review: every hook catches the error and goes on - the page build, its join,
    Autopilot, the Post box, app.status done: a crash on an odd plan switched the gate off on every path without a line)"""
    @functools.wraps(fn)
    def run(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as e:                           # noqa: BLE001 - said, then raised as before
            if not getattr(e, "_cards_said", False):
                print(f"[cards] the text-card check did not run ({fn.__name__}: {type(e).__name__}: {str(e)[:160]}) - the video was "
                      f"NOT checked", flush=True)
                try:
                    e._cards_said = True
                except Exception:                        # noqa: BLE001
                    pass
            raise
    return run


scan, check_parts, verdict, problem, parts_problem, stamp, message = map(_loud, (scan, check_parts, verdict, problem, parts_problem,
                                                                               stamp, message))


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    main(sys.argv[1:])
