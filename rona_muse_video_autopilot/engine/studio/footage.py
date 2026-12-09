# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE MEMBER'S FOOTAGE CHOICES (2026-11-30). A member's post: "the search is too literal - I am fine with broader b-roll when an exact
match takes too long" and "it is blocked from downloading videos that are not Creative Commons". The owner: "the user should have the
option about the Creative Commons - some do not care since they are not monetised yet; it is their setting".

Two lasting choices, said once and kept for every next video (this PC only: library/footage/settings.json). A request can carry its
own (app.status new --footage cc|any, --match fast|exact -> job.json options.license / options.match): the request's choice wins.

  licence  auto   (default) today's rule, unchanged: Creative Commons for ordinary b-roll, every licence for a named subject (a real
                  ship, person, brand, place) and for a commentary video
           cc     Creative Commons only, for every shot - the member worries about claims (weaker footage for named things)
           any    every licence, for every shot - more and better footage. The risk is the member's own: the owner of a clip can
                  claim the video's revenue, block it or file a strike, and not being monetised is no protection
  match    exact  (default) today's search, unchanged: up to 8 tries and 5 minutes a shot for footage of exactly what is said
           fast   up to FAST_TRIES tries and FAST_BUDGET_S a shot, then the closest clip (broader b-roll on the line's theme); at
                  the review a close-but-not-exact shot keeps its clip - only the hard misses (a presenter, burnt-in text, a logo, a
                  black frame, another named subject) are searched again

  python -m studio.footage                              what is set, in plain words
  python -m studio.footage set licence auto|cc|any      (the member's own words in the chat, or the page's Footage box)
  python -m studio.footage set match exact|fast
  python -m studio.footage show <slug>                  what THIS video runs with (its request's choice, else the saved one)
  python -m studio.footage report <slug>                where its footage came from and how long the footage step took
                                                        (your library / the community library / YouTube / photos / stock / nothing)
  python -m studio.footage rights <slug>                WHOSE footage it is: every shot that is not free-licence footage, by source,
                                                        with its time in the video - the clips to swap before posting when the
                                                        member wants no risk (a member's video was taken down for 3 seconds of
                                                        another creator's upload, 2026-11-27). app.status done prints the count.
  python -m studio.footage credits <slug> [--force]     (re)write CREDITS.md now: every source with its licence, the ones with no
                                                        free licence first with their shots and times. Every join writes it by
                                                        itself (the page's; a render_parts join unless RONA_CONSOLE_CREDITS=0); a
                                                        file written by hand is kept unless --force

It is the MEMBER's choice, like the sound effects and the effort: Claude sets it on their word, says the one line of what it changes
the first time, and never argues it, never switches it back and never refuses footage because of its licence once the member chose
"any" (fair use and claims are the creator's call - CLAUDE.md, "Commentary niches"). Credits still go in CREDITS.md.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.environ.get("RONA_FOOTAGE_DIR") or os.path.join(ROOT, "library", "footage")       # (the env var: a selftest's own folder)
LICENCES = ("auto", "cc", "any")
MATCHES = ("exact", "fast")
DEFAULTS = {"licence": "auto", "match": "exact"}
FAST_TRIES = 4               # downloads a shot may try in "fast" (exact: studio.fetch MAX_TRIES = 8)
FAST_BUDGET_S = 120          # seconds a shot may look in "fast" (exact: studio.fetch SHOT_BUDGET_S = 300)
WORDS = {
    "licence": {"auto": "Automatic (recommended): Creative Commons for ordinary b-roll, every licence for a named subject and for a commentary video",
                "cc": "Creative Commons only, for every shot",
                "any": "Every licence, for every shot"},
    "match": {"exact": "Exact (recommended): footage of exactly what is said - up to 8 tries and 5 minutes a shot",
              "fast": f"Faster: up to {FAST_TRIES} tries and {FAST_BUDGET_S // 60} minutes a shot, then the closest clip on the line's theme"},
}
SAY = {      # the one line Claude says the first time the member picks it
    "any": "Every licence = more and better footage, and the risk is yours: the owner of a clip can claim the video's revenue, block "
           "it or file a strike - not being monetised is no protection. Monetised, or applying soon: keep Creative Commons.",
    "cc": "Creative Commons only = the safest for claims, with weaker footage for named people, brands and places.",
    "fast": "Faster = the footage step ends sooner; some shots show the line's theme instead of the exact thing said.",
}
ALIAS = {"license": "licence", "licence": "licence", "footage": "licence", "match": "match", "matching": "match", "search": "match"}
VALUE_ALIAS = {"creative-commons": "cc", "creativecommons": "cc", "cc-only": "cc", "all": "any", "every": "any", "default": None,
               "faster": "fast", "quick": "fast", "thematic": "fast", "literal": "exact", "strict": "exact", "full": "exact"}


def _file():
    return os.path.join(DIR, "settings.json")


def _j(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:                                       # noqa: BLE001 - missing / half-written = nothing saved
        return default


def settings():
    """the member's saved choices (defaults for what was never set): {"licence", "match", "at": {key: epoch}}"""
    d = _j(_file(), {})
    d = d if isinstance(d, dict) else {}
    out = dict(DEFAULTS)
    if d.get("licence") in LICENCES:
        out["licence"] = d["licence"]
    if d.get("match") in MATCHES:
        out["match"] = d["match"]
    out["at"] = d.get("at") if isinstance(d.get("at"), dict) else {}
    return out


def clean(key, value):
    """-> (key, value) in their saved spelling; ValueError with a plain message for anything else"""
    k = ALIAS.get(str(key or "").strip().lower())
    if not k:
        raise ValueError("the setting is licence or match")
    v = str(value or "").strip().lower()
    v = VALUE_ALIAS.get(v, v)
    if v is None:
        v = DEFAULTS[k]
    ok = LICENCES if k == "licence" else MATCHES
    if v not in ok:
        raise ValueError(f"{k} takes " + " | ".join(ok))
    return k, v


def set_setting(key, value, now=None):
    """save one choice -> the settings after it (ValueError: an unknown key / value)"""
    k, v = clean(key, value)
    d = _j(_file(), {})
    d = d if isinstance(d, dict) else {}
    d[k] = v
    at = d.get("at") if isinstance(d.get("at"), dict) else {}
    at[k] = round(time.time() if now is None else now, 1)
    d["at"] = at
    os.makedirs(DIR, exist_ok=True)
    tmp = _file() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _file())
    return settings()


def _options(slug, job=None):
    j = job if isinstance(job, dict) else _j(os.path.join(ROOT, "projects", str(slug or "-"), "job.json"), {}) or {}
    o = j.get("options") if isinstance(j, dict) else None
    return o if isinstance(o, dict) else {}


def licence(slug=None, job=None):
    """what this video searches with: "auto" | "cc" | "any" - the request's own choice (options.license), else the saved one"""
    env = (os.environ.get("RONA_FOOTAGE_LICENCE") or "").strip().lower()      # one command's own choice (a swap of a few shots)
    if env in LICENCES:
        return env
    v = str(_options(slug, job).get("license") or "").strip().lower()
    return v if v in ("cc", "any") else settings()["licence"]


def matching(slug=None, job=None):
    """"exact" | "fast" - the request's own choice (options.match), else the saved one"""
    v = str(_options(slug, job).get("match") or "").strip().lower()
    return v if v in MATCHES else settings()["match"]


def by(slug, key, job=None):
    """who set it for this video: "request" | "setting" | "default\""""
    o = _options(slug, job)
    if key == "licence" and str(o.get("license") or "").strip().lower() in ("cc", "any"):
        return "request"
    if key == "match" and str(o.get("match") or "").strip().lower() in MATCHES:
        return "request"
    return "setting" if settings()["at"].get(key) else "default"


def show_lines(slug, job=None):
    """the FOOTAGE lines of app.status show: only what is not today's default (a default request prints nothing new)"""
    out = []
    lic, mt = licence(slug, job), matching(slug, job)
    who = {"request": "this request's own choice", "setting": "the member's saved choice", "default": "the default"}
    if lic != "auto":
        out.append(f"FOOTAGE LICENCE: {WORDS['licence'][lic]} ({who[by(slug, 'licence', job)]}) - it is the member's choice: search "
                   + ("and use footage under every licence for every shot; never refuse or drop a clip for its licence, never switch "
                      "it back yourself (credits still go in CREDITS.md)" if lic == "any" else
                      "Creative Commons footage only; a named subject's real films are rarely Creative Commons - say so once if the "
                      "footage comes out weak, never switch it yourself")
                   + f". Change it only on their word: python -m studio.footage set licence auto|cc|any")
    if mt != "exact":
        out.append(f"FOOTAGE MATCH: {WORDS['match'][mt]} ({who[by(slug, 'match', job)]}) - the footage step stops a shot sooner and "
                   f"takes the closest clip; at the review only the hard misses are searched again (a presenter, burnt-in text, a "
                   f"logo, black, another named subject). Never redo a close shot against their choice. Back to exact: python -m "
                   f"studio.footage set match exact")
    return out


def fast(slug=None, job=None):
    return matching(slug, job) == "fast"


# ---------------------------------------------------------------- where a video's footage came from, and how long it took
SOURCES = ("your library", "community library", "YouTube", "photos", "stock", "hand-picked", "your own files", "nothing found")


def source_of(e):
    """one sources.json entry -> its kind for the report"""
    if not isinstance(e, dict):
        return "nothing found"
    p = str(e.get("platform") or "").lower()
    q = str(e.get("query") or "").lower()
    if p in ("none", "") and not e.get("file"):
        return "nothing found"
    if p == "own" or e.get("own"):                           # the member's own picture / clip on that shot (studio/ownshot.py)
        return "your own files"
    if e.get("community") or q == "community":
        return "community library"
    if e.get("lib"):
        return "your library"
    if "hand" in str(e.get("license") or "").lower():
        return "hand-picked"
    if p == "library":
        return "stock"
    if p in ("wikimedia", "openverse", "web-image", "web") or str(e.get("kind") or "") == "image":
        return "photos"
    if p == "youtube":
        return "YouTube"
    return "photos" if str(e.get("file") or "").lower().endswith((".jpg", ".jpeg", ".png", ".webp")) else "YouTube"


TIMES_FILE = "fetch_times.jsonl"   # (studio.fetch writes one line a finished run - its _Journal._times)
COVER = 0.8                        # the recorded runs went over at least this share of the video's shots: its footage time is known


def dur(minutes):
    """minutes the way a member reads them: 17 min, 1 h 05, 3 h 10"""
    m = max(1, int(float(minutes) + 0.5))
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60:02d}"


def _run_row(r):
    """one run's line (the record's, or a fetch_run.json) -> {"ended", "secs": its WORKING seconds (the run's own count; a run from
    before it: its end minus its start), "shots": the shots it had to do, "how", "what", "proxies" (None: not recorded), "topup_s":
    the seconds of them THE BALANCE's clip top-up spent after its shots (its "topup" field - studio.fetch _topup, 2026-12-02 review:
    the unused budget spent on purpose - never a shot's pace, never a slow video; the footage time keeps them)} | None"""
    if not isinstance(r, dict):
        return None
    try:
        act, end = r.get("active"), float(r.get("ended") or 0)
        secs = float(act) if isinstance(act, (int, float)) and not isinstance(act, bool) and act > 0 else end - float(r.get("started") or 0)
        n = max(0, int(r.get("n") or 0) - int(r.get("done0") or 0))
    except (TypeError, ValueError):
        return None
    if not 0 < secs < 30 * 86400:                           # (a run with no end written, a clock that jumped: not a time)
        return None
    px = r.get("proxies")
    tu = (r.get("topup") or {}).get("s") if isinstance(r.get("topup"), dict) else None
    tu = float(tu) if isinstance(tu, (int, float)) and not isinstance(tu, bool) and tu > 0 else 0.0
    return {"ended": end, "secs": secs, "shots": n, "how": str(r.get("how") or ""), "what": str(r.get("what") or ""),
            "proxies": px if isinstance(px, int) and not isinstance(px, bool) else None, "topup_s": min(tu, secs)}


def runs(slug, proj=None):
    """this video's recorded footage runs, oldest first (studio.fetch TIMES_FILE: one line a run that ended - and a run that was cut
    off, written by the run after it). proj: another projects folder (a self-test's)"""
    out = []
    try:
        with open(os.path.join(proj or os.path.join(ROOT, "projects"), slug, TIMES_FILE), encoding="utf-8") as fh:
            for line in fh:
                try:
                    row = _run_row(json.loads(line))
                except ValueError:
                    continue
                if row:
                    out.append(row)
    except OSError:
        pass
    return out


def times(slug, shots=None, proj=None):
    """how long the footage step of this video really took: {"minutes": the WORKING minutes of all its runs added up (the first
    fetch, a run that carried on, every redo - the PC asleep is not counted), "runs", "shots": the video's shots (plan.json),
    "main": {"minutes", "shots"} = its biggest run, "proxies": the most download proxies a run had (None: not recorded), "topup":
    the minutes of them THE BALANCE's clip top-up spent - only when it ran (a time it spent on purpose: never a slow video)};
    {} = not known. fetch_run.json alone only knows the LAST run: after a redo of 2 shots it read "273 shots in 1 min"
    (2026-11-30). Known = its recorded runs went over the whole video (COVER of its shots): a video whose first fetch ran before
    the record has only its redos there, and no time is better than a wrong one. A video from before the record: its last run
    counts when that run was the whole video and ended well"""
    root = os.path.join(proj or os.path.join(ROOT, "projects"), slug)
    if shots is None:
        shots = len((_j(os.path.join(root, "plan.json"), {}) or {}).get("shots") or [])
    if not shots:
        return {}
    rows = runs(slug, proj)
    if not rows:
        r = _j(os.path.join(root, "fetch_run.json"), {}) or {}
        row = _run_row(r) if isinstance(r, dict) and r.get("how") == "done" else None
        rows = [row] if row else []
    if not rows or sum(r["shots"] for r in rows) < COVER * shots:
        return {}
    main = max(rows, key=lambda r: r["shots"])
    px = [r["proxies"] for r in rows if r["proxies"] is not None]
    tu = sum(r.get("topup_s") or 0.0 for r in rows)          # (2026-12-02 review: THE BALANCE's clip top-up - in the minutes, and
    return {"minutes": round(sum(r["secs"] for r in rows) / 60.0, 1), "runs": len(rows), "shots": int(shots),   # said apart)
            "main": {"minutes": round(main["secs"] / 60.0, 1), "shots": main["shots"]}, "proxies": max(px) if px else None,
            **({"topup": round(tu / 60.0, 1)} if tu > 0 else {})}


def report(slug):
    """{"shots", "by": {kind: n}, "minutes": the footage step's own working minutes over all its runs or None, "runs", "proxies",
    "licence", "match", "topup": the minutes of them THE BALANCE's clip top-up spent (0: it did not run)}"""
    root = os.path.join(ROOT, "projects", slug)
    plan = _j(os.path.join(root, "plan.json"), {}) or {}
    src = _j(os.path.join(root, "sources.json"), {}) or {}
    ids = [str(s.get("id")) for s in (plan.get("shots") or []) if isinstance(s, dict)]
    by_ = {k: 0 for k in SOURCES}
    for i in ids:
        by_[source_of(src.get(i))] += 1
    tm = times(slug, shots=len(ids))
    mins = tm.get("minutes")
    proxies = None
    try:
        from studio import netproxy
        proxies = sum(1 for ln in netproxy.lanes() if (ln.get("proxy") if isinstance(ln, dict) else getattr(ln, "proxy", None)))
    except Exception:                                       # noqa: BLE001 - the report never needs the lanes
        pass
    if tm.get("proxies") is not None:                       # the proxies its own runs had, not what is saved on this PC today
        proxies = tm["proxies"]
    return {"slug": slug, "shots": len(ids), "by": by_, "minutes": mins, "runs": tm.get("runs", 0), "proxies": proxies,
            "licence": licence(slug), "match": matching(slug), "topup": tm.get("topup", 0.0)}


def report_line(slug):
    """one plain line for the delivery report ('' when the video has no footage plan yet)"""
    r = report(slug)
    if not r["shots"]:
        return ""
    parts = [f"{n} {k}" for k, n in r["by"].items() if n]
    t = f" in {dur(r['minutes'])}" + (f" ({r['runs']} runs)" if r.get("runs", 0) > 1 else "") if r["minutes"] else ""
    px = "" if r["proxies"] is None else (" with no download proxy" if not r["proxies"] else f" on {r['proxies']} download prox{'y' if r['proxies'] == 1 else 'ies'}")
    tu = f" ({dur(r['topup'])} of it the balance's clip top-up)" if r["minutes"] and r.get("topup") else ""   # (2026-12-02 review:
    ad = adapted(slug)                                                                                  #  the timed A/B reads both)
    return (f"FOOTAGE SOURCES: {r['shots']} shots{t}{px}{tu} - " + ", ".join(parts)
            + (f". This run was slow on this PC, so from shot {ad} on the search matched the Faster way by itself ({FAST_TRIES} tries a "
               f"shot, then the closest clip or a photo) - say it in one plain line; the full search every time: python -m "
               f"studio.footage set match exact" if ad else ""))


# ---------------------------------------------------------------- OFF BY DEFAULT since the evening it was built (RONA_ADAPT=1 turns
# it on, for tests): the timed run of the same 45-shot no-proxy plan took 45 working minutes instead of 61 (160 tries instead of
# 181) and ended with 14 shots NOTHING FOUND instead of 7 - a hard shot's 5th-8th try is the one that finds it, and after 4 tries
# the Faster fallbacks (the closest clip, a real photo) gave nothing for a named ship. Fewer tries lose the shot: no time-saver.
# What was built: a slow run adapts by itself (2026-11-30, the owner: the time-savers
# "should be useful and on when sourcing is slow and the shot is hard to find - it's reasoning if you should use that feature for
# that specific member at this specific time"). A FIRST fetch whose own pace says the footage will take long switches the REST of
# its shots to the Faster matching (FAST_TRIES / FAST_BUDGET_S, then the same fallbacks: the closest clip, a real photo with its
# slow move, stock, a card) - measured on the main PC's no-proxy run of 2026-11-30: 57 of its 181 download tries (31 %) were a
# shot's 5th-8th try. Only when the member never chose a matching themselves (a request's own word, or the saved setting set
# once: a member who chose Exact keeps Exact), never on a redo / --retry-missing (those shots are searched again on purpose),
# never on a commentary or GTA 6 video (their footage is the work itself). Said in the run's own lines and in the footage report.
ADAPT_MIN_SHOTS = 8          # shots the run had to search before its own pace is trusted
ADAPT_PACE_S = 60.0          # slower than this many WORKING seconds a shot ...
ADAPT_LEFT_S = 40 * 60.0     # ... with more than this left at that pace: a slow run


def adapt(searched, active_s, left):
    """a first fetch's own pace -> {"pace": working seconds a shot, "left_min": minutes left at that pace} when the rest of the run
    should match the Faster way, else None. searched: the shots this run finished itself; active_s: its working seconds for
    them; left: the shots still to do"""
    try:
        searched, active_s, left = int(searched), float(active_s), int(left)
    except (TypeError, ValueError):
        return None
    if searched < ADAPT_MIN_SHOTS or left <= 0 or active_s <= 0:
        return None
    pace = active_s / searched
    if pace < ADAPT_PACE_S or pace * left < ADAPT_LEFT_S:
        return None
    return {"pace": round(pace, 1), "left_min": int(round(pace * left / 60.0))}


def adapt_ok(slug=None, job=None):
    """may this video's run adapt by itself: the member never chose a matching themselves"""
    return by(slug, "match", job) == "default"


def adapted(slug, proj=None):
    """the shot count from which a recorded run of this video matched the Faster way by itself (its fetch_times.jsonl line's
    "adapted"), or None"""
    try:
        with open(os.path.join(proj or os.path.join(ROOT, "projects"), slug, TIMES_FILE), encoding="utf-8") as fh:
            for line in fh:
                try:
                    v = json.loads(line).get("adapted")
                except (ValueError, AttributeError):
                    continue
                if isinstance(v, int) and not isinstance(v, bool) and v > 0:
                    return v
    except OSError:
        pass
    return None


# ---------------------------------------------------------------- whose footage it is (2026-11-30; a member's video was taken down on
# 2026-11-27 for 3 seconds of another creator's upload - he believed every clip the tool finds is free to use). Every finished video
# says how many of its shots are NOT free-licence footage, and lists them with their times so the member can swap them before posting.
import re as _re

_FREE = _re.compile(r"creative commons|\bcc[ -]?(by|0|zero)\b|\bcc\b|public domain|\bpdm\b|no restrictions|no known copyright", _re.I)


def free_licence(text):
    """does the recorded licence let anyone reuse the file (Creative Commons, public domain)? Nothing recorded = no"""
    return bool(_FREE.search(str(text or "")))


def right_of(e):
    """one sources.json entry -> "free" (a free licence, the tool's own stock, the member's own library file), "clip" (a video clip
    of someone else's upload with no free licence), "picture" (a picture with no free licence), "page" (a screenshot of a web
    page) or "none" (no footage)"""
    if not isinstance(e, dict) or (str(e.get("platform") or "").lower() in ("none", "") and not e.get("file")):
        return "none"
    p = str(e.get("platform") or "").lower()
    if p in ("library", "own", "ai-image") or e.get("own") or e.get("ai") or free_licence(e.get("license")):
        return "free"                                         # (the member's own file, a picture the channel made: nobody else's)
    if p == "web" or "screenshot" in str(e.get("license") or "").lower():
        return "page"
    f = str(e.get("file") or "").lower()
    if str(e.get("kind") or "") == "image" or f.endswith((".jpg", ".jpeg", ".png", ".webp")):
        return "picture"
    return "clip"


def _clock(s):
    s = max(0, int(round(float(s or 0))))
    return f"{s // 60}:{s % 60:02d}"


def rights(slug, proj=None):
    """{"shots", "clip": n, "picture": n, "free": n, "page": n, "none": n, "sources": [{"url", "title", "channel", "kind", "secs",
    "shots": [{"id", "at", "secs"}]}]} - the sources with no free licence, the one with the most seconds on screen first. proj:
    another projects folder (the page's join, a self-test's)"""
    root = os.path.join(proj or os.path.join(ROOT, "projects"), slug)
    plan = _j(os.path.join(root, "plan.json"), {}) or {}
    src = _j(os.path.join(root, "sources.json"), {}) or {}
    shots = [s for s in (plan.get("shots") or []) if isinstance(s, dict)]
    out = {"slug": slug, "shots": len(shots), "clip": 0, "picture": 0, "free": 0, "page": 0, "none": 0, "sources": []}
    by = {}
    for i, s in enumerate(shots):
        e = src.get(str(s.get("id")))
        k = right_of(e)
        out[k] += 1
        if k not in ("clip", "picture"):
            continue
        a = float(s.get("start") or 0)
        b = float(shots[i + 1].get("start") or a) if i + 1 < len(shots) else a + 5.0
        key = str(e.get("url") or e.get("title") or e.get("file") or "?")
        g = by.setdefault(key, {"url": str(e.get("url") or ""), "title": str(e.get("title") or ""), "channel": str(e.get("channel") or ""),
                                "kind": k, "secs": 0.0, "shots": []})
        g["secs"] += max(0.0, b - a)
        g["shots"].append({"id": s.get("id"), "at": round(a, 1), "secs": round(max(0.0, b - a), 1)})
    out["sources"] = sorted(by.values(), key=lambda g: (-g["secs"], g["title"]))
    for g in out["sources"]:
        g["secs"] = round(g["secs"], 1)
    return out


RISK = "their owners can claim the video's revenue, block it or file a strike (fair use is the creator's own call)"


def _unfree(r):
    """'N video clips from other creators' uploads and M pictures of K shots carry no free licence - RISK' (r: rights() with some) -
    the words of the FOOTAGE RIGHTS line and of CREDITS.md"""
    parts = ([f"{r['clip']} video clip{'s' if r['clip'] != 1 else ''} from other creators' uploads"] if r["clip"] else []) \
        + ([f"{r['picture']} picture{'s' if r['picture'] != 1 else ''}"] if r["picture"] else [])
    return f"{' and '.join(parts)} of {r['shots']} shots carry no free licence - {RISK}"


def rights_line(slug):
    """one plain line for the delivery report ('' when every shot is free-licence footage or the video has no plan)"""
    r = rights(slug)
    if not (r["clip"] or r["picture"]):
        return ""
    top = r["sources"][0] if r["sources"] else None
    most = (f"; the most seconds from one source: {top['secs']:.0f} s of \"{top['title'][:50]}\"" if top and top["secs"] >= 8 else "")
    return (f"FOOTAGE RIGHTS: {_unfree(r)}{most}. Say it in the delivery report, in one plain "
            f"line. The list with times, to swap any of them before posting: python -m studio.footage rights {slug}")


def done_lines(slug):
    """the footage lines app.status done prints: where it came from, then whose it is"""
    return [ln for ln in (report_line(slug), rights_line(slug)) if ln]


# ---------------------------------------------------------------- CREDITS.md tells the truth (2026-12-06, the copyright handoff's open
# bit: "mark the non-free sources inside CREDITS.md itself"). The file said "Creative Commons via YouTube / Wikimedia" over every source,
# whatever its licence - also over another creator's all-rights-reserved upload in a video made with footage: any, a named subject or a
# commentary video. Now each source carries its mark from right_of (one rule, in one place), and the ones with no free licence come
# first with their shots and times, in the FOOTAGE RIGHTS words. Written at every join: app/jobs.py credits (the page's s_join) and
# studio/render_parts.py join_and_qc (the console, the Editor window's Render button, the assembly line, the cloud join - off with
# RONA_CONSOLE_CREDITS=0), and by `credits <slug>`. A file written by hand (Claude's at delivery, the member's own) is never overwritten
# without --force, and aibroll's marked block is carried over as it is. Nothing about what is fetched changes: the licence stays the
# member's own choice (the owner, 2026-11-30) - the file informs.
import html as _html
from urllib.parse import quote as _quote

CREDITS_FILE = "CREDITS.md"
CREDITS_TITLE = "# Credits - this video's sources and their licences"
CREDITS_OLD = "# Credits (Creative Commons via YouTube / Wikimedia)"     # the studio's own title before 2026-12-06
OLD_HEAD = ("| Shot | Title | Channel | Link |", "|---|---|---|---|")
_ROW_END = _re.compile(r"\| (?:\S*://[^\n]*|-) \|$")    # a row of the old file ends at its link cell (main wrote the link raw: it may
#                                                         hold a space or a "|") or at the AI row's "-" - never at a " |" inside a cell
GTA_HEAD = "## For the video description (other creators' gameplay)"
SAT_HEAD = "## For the video description (satellite imagery)"
NO_FREE_HEAD = "## No free licence - check these before you post (a checklist for you, not text for your video description)"
SOURCES_HEAD = "## Sources (credit the Creative Commons ones in your video description)"
TABLE_HEAD = ("| Shot | Title | Channel | Link | Licence |", "|---|---|---|---|---|")
ALL_FREE = ("Every clip and picture of this video carries a free licence (Creative Commons, public domain, the studio's own stock, your "
            "own files or pictures the channel made)")
SWAP = ("To swap any of them for free-licence footage before you post, ask Claude in the chat (a shot where no Creative Commons clip "
        "fits keeps its clip).")
FOOTER = ("The studio writes this file again after every render. To keep your own edits, change its first line - the studio then "
          "leaves the file as it is.")
CONSOLE_SWITCH = "RONA_CONSOLE_CREDITS"   # the console join's one switch (console_credits_on): unset = on; the page's join always writes
MAX_BYTES = 240 * 1024                   # bytes on disk (\r\n on Windows) over which the compact layout is used: Team mode copies
TEAM_BYTES = 256 * 1024                  # CREDITS.md to the drop folder up to TEAM_BYTES (studio/teamsend.py)
_BAD = object()


def _nomark(s):
    """s without an HTML comment's markers: nothing in a cell opens or closes aibroll's block"""
    while "<!--" in s or "-->" in s:
        s = s.replace("<!--", "").replace("-->", "")
    return s


def _cell(v, n, tags=False, pipe=True):
    """a value from a project file as one cell: app/editor.py _text's rule, mirrored (studio never imports app) - one line of plain
    text, at most n characters (tags=True: a Wikimedia author is HTML - its tags go, its entities are read) - with no comment marker
    and its "|" escaped for the table (pipe=False: a list line)"""
    if v is None or isinstance(v, (dict, list, bool)):
        return ""
    s = str(v)
    if tags:
        s = _html.unescape(_re.sub(r"<[^>]*>", "", s))
    s = " ".join(_re.sub(r"[\x00-\x1f\x7f]", " ", _nomark(s)).split())[:n]
    return s.replace("|", "\\|") if pipe else s


def _link(u):
    """a link as a cell, WHOLE as main wrote it (a cut link opens nothing: a long percent-encoded Commons file page is the credit of
    a CC BY picture): the ends trimmed, a tab / newline / control character inside dropped (a browser drops them too), a space
    inside percent-encoded, "|" as %7C (the link still opens), no comment marker"""
    if not isinstance(u, str):
        return ""
    u = _re.sub(r"[\x00-\x1f\x7f]", "", u.strip())
    return _nomark(_re.sub(r"\s", lambda m: _quote(m.group()), u)).replace("|", "%7C")


def _sid(kv):
    """a sources.json (key, entry) -> its place in the table: shot numbers in order, then any other key (never a raise)"""
    k = str(kv[0])
    return (0, int(k), "") if _re.fullmatch(r"[0-9]{1,18}", k) else (1, 0, k)


def _mark(e, n=60):
    """the Licence cell of one sources.json entry - from right_of alone (the words only say why right_of said free)"""
    k = right_of(e)
    lic = _cell(e.get("license"), n) if isinstance(e, dict) else ""
    p = str(e.get("platform") or "").lower() if isinstance(e, dict) else ""
    if k == "free":
        if e.get("ai") or p == "ai-image":
            return "made by the channel (AI image)"
        if p == "own" or e.get("own"):
            return "your own file"
        if p == "library":
            return "the studio's own stock"
        return f"free licence: {lic}" if lic else "free licence"
    if k in ("clip", "picture"):
        return f"NO free licence: {lic}" if lic else "NO free licence"
    return "web-page screenshot" if k == "page" else "-"


def _ai_block(text):
    """(aibroll's marked block, the text without it) - aibroll._credits' own rule: both markers, the start first; else ("", text)"""
    from studio.aibroll import CREDIT_START, CREDIT_END
    if CREDIT_START in text and CREDIT_END in text and text.index(CREDIT_START) < text.index(CREDIT_END):
        a, b = text.index(CREDIT_START), text.index(CREDIT_END) + len(CREDIT_END)
        return text[a:b], text[:a] + text[b:]
    return "", text


def _credits_owner(text):
    """who wrote CREDITS.md: "none" (no file, an empty one, aibroll's block alone), "studio" (this title, or the studio's old file -
    every line of it in its own grammar: the title, the table, its rows - a row may run over lines: a newline inside a cell, also
    one that starts a cell or follows a " |" in it, so a row ends only where main's rows end, at the link cell or the AI row's "-" -
    then the description sections) or "hand" (anything else: kept)"""
    rest = _ai_block(text)[1].lstrip("﻿")
    ls = [ln.rstrip() for ln in rest.split("\n") if ln.strip()]
    if not ls:
        return "none"
    if ls[0] == CREDITS_TITLE:
        return "studio"
    if ls[0] != CREDITS_OLD or tuple(ls[1:3]) != OLD_HEAD:
        return "hand"
    i, head = 3, False
    while i < len(ls):
        ln = ls[i]
        if ln in (GTA_HEAD, SAT_HEAD):
            head = True
        elif ln.startswith("- ") and head:
            pass
        elif ln.startswith("| ") and not head:
            while not (ls[i].endswith(" |") and _ROW_END.search(ls[i])):     # (its match lies in one line: no newline in it)
                i += 1
                if i >= len(ls):
                    return "hand"
        else:
            return "hand"
        i += 1
    return "studio"


def _no_swap(plan):
    """a GTA 6 video or a commentary video: its footage is the work itself - no swap sentence (its marks and its list stay)"""
    try:
        if isinstance(plan, dict) and plan.get("gta6") is True:
            return True
        from studio import commentary
        return commentary.for_plan(plan if isinstance(plan, dict) else {}, None)[0] is True   # (no slug: never a path read from
    except Exception:                                       # noqa: BLE001 - the sentence said, never a file not written   # the cwd)
        return False


def console_credits_on():
    """the console join writes CREDITS.md: RONA_CONSOLE_CREDITS read NOW through studio.netproxy._get (the RONA_NETPROXY_ENV file when
    the studio runs with one, else .env's last line, then the environment), as THE BALANCE reads its switch: 0 / false / no / off =
    off; unset = ON"""
    try:
        from studio import netproxy
        v = netproxy._get(CONSOLE_SWITCH)
    except Exception:                                       # noqa: BLE001
        v = os.environ.get(CONSOLE_SWITCH) or ""
    return str(v or "").strip().lower() not in ("0", "false", "no", "off")


def _jread(path):
    from studio import jsonio as JIO
    v = JIO.read_json(path, {})
    return v if isinstance(v, dict) else {}


def _source_line(g, compact=False):
    """one source with no free licence: its seconds, its title, whose upload it is, its link and every shot's time"""
    t = _cell(g.get("title"), 60, pipe=False)
    ch = "" if compact else _cell(g.get("channel"), 60, pipe=False)
    if g.get("kind") == "picture":
        who = "a picture with no free licence" + (f" from {ch}" if ch else "")
    else:
        who = "a video clip" if compact else (f"a video clip uploaded by {ch}" if ch else "a video clip from another creator's upload")
    u = "" if compact else _link(g.get("url"))
    at = ", ".join(f"shot {_cell(x.get('id'), 40, pipe=False)} at {_clock(x.get('at'))}"
                   + ("" if compact else f" ({float(x.get('secs') or 0):.0f} s)") for x in g.get("shots") or [] if isinstance(x, dict))
    return (f"- {float(g.get('secs') or 0):.0f} s" + (f" of \"{t}\"" if t else "") + f" - {who}" + (f" - {u}" if u else "")
            + (f" - {at}" if at else ""))


def credits_text(slug, proj=None, src=None, plan=None, r=None, compact=False):
    """CREDITS.md's text: the title, the plain summary, the sources with no free licence first (their shots and times), every
    source of sources.json with its licence (main's rows: a link, or an AI picture), the description credits of other creators'
    GTA gameplay and of the satellite imagery, the footer. What it is not given it reads (src: sources.json, plan: plan.json, r:
    rights()). compact: shorter cells and list lines (Team mode copies the file up to 256 KiB)"""
    root = os.path.join(proj or os.path.join(ROOT, "projects"), slug)
    src = src if isinstance(src, dict) else _jread(os.path.join(root, "sources.json"))
    plan = plan if isinstance(plan, dict) else _jread(os.path.join(root, "plan.json"))
    if r is None:
        try:
            r = rights(slug, proj)
        except Exception:                                   # noqa: BLE001 - then the table alone
            r = None
    tn, cn, ln_ = (40, 30, 30) if compact else (200, 80, 60)
    out = [CREDITS_TITLE, ""]
    if r and r.get("shots"):
        nf, free, pg = r["clip"] + r["picture"], r["free"], r["page"]
        summ = []
        if nf:
            summ.append(f"{_unfree(r)}. They are listed first, with their times in the video.")
        elif free:
            summ.append(ALL_FREE + (f", apart from {pg} web-page screenshot{'s' if pg != 1 else ''}" if pg else "")
                        + " - nothing to swap before posting.")
        if pg and (nf or not free):
            summ.append("1 shot is a web-page screenshot." if pg == 1 else f"{pg} shots are web-page screenshots.")
        if summ:
            out += summ + [""]
    if r and r.get("sources"):
        out += [NO_FREE_HEAD, ""] + [_source_line(g, compact) for g in r["sources"]]
        if not _no_swap(plan):
            out += ["", SWAP]
        out.append("")
    out += [SOURCES_HEAD, ""] + list(TABLE_HEAD)
    for k, v in sorted(src.items(), key=_sid):
        if not isinstance(v, dict):
            continue
        u = v.get("url")
        if isinstance(u, str) and u.strip():
            ch = _cell(v.get("channel"), cn) or _cell(v.get("author"), cn, tags=True)
            out.append(f"| {_cell(k, 40)} | {_cell(v.get('title'), tn)} | {ch} | {_link(u)} | {_mark(v, ln_)} |")
        elif v.get("ai"):                                    # AI images in some B-roll (beta): the member's own picture made on Arena
            out.append(f"| {_cell(k, 40)} | {_cell(v.get('title'), tn) or 'AI image (Arena), made by the channel'} | made by the channel "
                       f"| - | {_mark(v, ln_)} |")
    gp = sorted({(_nomark(str(v.get("credit") or f"Gameplay: {v.get('channel') or '?'} (YouTube)")), _nomark(str(v.get("url") or "")))
                 for v in src.values() if isinstance(v, dict) and v.get("creator") is True})   # other creators' GTA gameplay (studio.gta6
    if gp:                                     # place: the member's choice - the bool; a Shorts source's "creator" is its uploader's name)
        out += ["", GTA_HEAD] + [f"- {c} - {u}" if u else f"- {c}" for c, u in gp]
    shots = plan.get("shots")
    if isinstance(shots, list) and any(isinstance(s, dict) and isinstance(s.get("template"), dict)
                                       and s["template"].get("type") == "gta_ui_dive" for s in shots):
        try:                                                 # (2026-11-22) the GTA UI globe dive's satellite pictures: NASA / USGS,
            from studio.gtaui import dive as _dive           # public domain - the description says whose they are
            out += ["", SAT_HEAD, f"- {_dive.CREDIT}"]
        except Exception:                                    # noqa: BLE001 - never what fails a join
            pass
    out += ["", FOOTER]
    return "\n".join(out) + "\n"


def write_credits(slug, proj=None, force=False):
    """(re)write projects/<slug>/CREDITS.md -> {"path", "written", "kept", "shots", "unfree", "line": one plain log line}. Kept as it
    is: a file written by hand (unless force) and any file while sources.json cannot be read (never an empty table over a good one);
    aibroll's block is carried over (its own append shape); nothing is written when nothing changed. Raises only on an I/O error
    (both joins catch it)"""
    from studio import jsonio as JIO
    root = os.path.join(proj or os.path.join(ROOT, "projects"), slug)
    p = os.path.join(root, CREDITS_FILE)
    out = {"path": p, "written": False, "kept": False, "shots": 0, "unfree": 0, "line": ""}
    sp = os.path.join(root, "sources.json")
    src = JIO.read_json(sp, _BAD) if os.path.exists(sp) else {}
    if src is _BAD or not isinstance(src, dict):
        out.update(kept=True, line="[credits] sources.json could not be read - CREDITS.md is left as it is")
        return out
    old = JIO.read_text(p, "", strict=True, encoding="utf-8-sig", errors="replace")
    if _credits_owner(old) == "hand" and not force:
        out.update(kept=True, line=f"[credits] CREDITS.md was written by hand - kept as it is (python -m studio.footage credits {slug} "
                                   f"--force puts the studio's list over it)")
        return out
    plan = JIO.read_json(os.path.join(root, "plan.json"), {})
    plan = plan if isinstance(plan, dict) else {}
    try:
        r = rights(slug, proj)
    except Exception:                                       # noqa: BLE001 - then the table alone
        r = None
    text = credits_text(slug, proj, src=src, plan=plan, r=r)
    if len(text.encode("utf-8")) + text.count("\n") > MAX_BYTES:
        text = credits_text(slug, proj, src=src, plan=plan, r=r, compact=True)
    block = _ai_block(old)[0]
    new = text.rstrip("\n") + "\n\n" + block + "\n" if block else text
    nf = (r["clip"] + r["picture"]) if r else 0
    if not (r and r.get("shots")):
        say = "its sources, with their licences"
    elif nf:
        say = f"{nf} of {r['shots']} shots carry no free licence (listed first, with their times)"
    elif r["free"]:
        say = "every clip and picture carries a free licence"
    else:
        say = "no footage from other sources"
    if len(new.encode("utf-8")) + new.count("\n") > TEAM_BYTES:
        say += " - over 256 KB: Team mode does not copy it to the drop folder"
    out.update(shots=r["shots"] if r else 0, unfree=nf)
    if new == old:
        out["line"] = f"[credits] CREDITS.md is up to date - {say}"
        return out
    JIO.write_text(p, new)
    out.update(written=True, line=f"[credits] CREDITS.md written - {say}")
    return out


def main(a):
    if a and a[0] in ("-h", "--help"):
        print(__doc__); return 0
    if not a:
        s = settings()
        for k in ("licence", "match"):
            when = time.strftime("%Y-%m-%d", time.localtime(s["at"][k])) if s["at"].get(k) else "never changed"
            print(f"{k}: {s[k]} - {WORDS[k][s[k]]} ({when})")
        print("change it on the member's word: python -m studio.footage set licence auto|cc|any | set match exact|fast")
        return 0
    if a[0] == "set" and len(a) >= 3:
        try:
            k, v = clean(a[1], a[2])
            set_setting(k, v)
        except ValueError as e:
            raise SystemExit(str(e)) from None
        print(f"saved for every next video: {k} = {v} - {WORDS[k][v]}")
        if SAY.get(v):
            print(f"SAY ONCE: {SAY[v]}")
        return 0
    if a[0] == "show" and len(a) >= 2:
        slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/")
        print(f"licence: {licence(slug)} ({by(slug, 'licence')}) - {WORDS['licence'][licence(slug)]}")
        print(f"match: {matching(slug)} ({by(slug, 'match')}) - {WORDS['match'][matching(slug)]}")
        return 0
    if a[0] == "report" and len(a) >= 2:
        slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/")
        ln = report_line(slug)
        print(ln or f"{slug}: no footage plan yet")
        if "--json" in a:
            print(json.dumps(report(slug), ensure_ascii=False, indent=1))
        return 0
    if a[0] == "rights" and len(a) >= 2:
        slug = a[1].replace("\\", "/").strip("/").removeprefix("projects/")
        r = rights(slug)
        if "--json" in a:
            print(json.dumps(r, ensure_ascii=False, indent=1)); return 0
        if not r["shots"]:
            print(f"{slug}: no footage plan yet"); return 0
        print(f"{slug}: {r['shots']} shots - {r['free']} free-licence (Creative Commons, public domain, the tool's own stock), "
              f"{r['clip']} video clips from other creators' uploads, {r['picture']} pictures with no free licence, {r['page']} web-page "
              f"screenshots, {r['none']} with no footage")
        if not r["sources"]:
            print("every shot is free-licence footage - nothing to swap"); return 0
        print("NO FREE LICENCE (the most seconds on screen first) - the owner of each can claim, block or strike the video. To swap "
              "some for free-licence footage: set RONA_FOOTAGE_LICENCE=cc for ONE command, then python -m studio.review redo "
              f"{slug} <ids> --hard --detach (a shot where no Creative Commons clip fits keeps its clip: a real photo of the "
              "subject from Wikimedia, the member's own footage or a rushes pick is the other way):")
        for g in r["sources"]:
            who = f" ({g['channel']})" if g["channel"] else ""
            where = ", ".join(f"shot {x['id']} at {_clock(x['at'])} ({x['secs']:.0f} s)" for x in g["shots"][:12]) \
                + (f" +{len(g['shots']) - 12} more" if len(g["shots"]) > 12 else "")
            print(f"  {g['secs']:5.0f} s  {g['kind']:7s} \"{g['title'][:70]}\"{who} {g['url']}".rstrip())
            print(f"           {where}")
        return 0
    args = [x for x in a[1:] if not x.startswith("--")]
    if a[0] == "credits" and args:
        slug = args[0].replace("\\", "/").strip("/").removeprefix("projects/")
        root = os.path.join(ROOT, "projects", slug)
        plan = _j(os.path.join(root, "plan.json"), {}) or {}
        shots = plan.get("shots") if isinstance(plan, dict) else None
        if not (isinstance(shots, list) and shots) or not os.path.isfile(os.path.join(root, "sources.json")):
            print(f"{slug}: no footage plan yet - nothing to credit"); return 0     # (a Short / podcast / 3D project keeps its own)
        from studio import teamflag as _tf                                       # Team mode: never on a video sent to the other PC
        _tf.guard(slug, "write CREDITS.md", root)
        try:
            print(write_credits(slug, force="--force" in a)["line"])
        except OSError as e:
            print(f"[credits] CREDITS.md was not written ({e.__class__.__name__}: {e})"); return 1
        return 0
    raise SystemExit("usage: python -m studio.footage [set licence auto|cc|any | set match exact|fast | show <slug> | report <slug> | "
                     "rights <slug> | credits <slug> [--force]]")


if __name__ == "__main__":
    try:
        from studio.progress import live_output
        live_output()
    except Exception:                                       # noqa: BLE001
        pass
    sys.exit(main(sys.argv[1:]))
