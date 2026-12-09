# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""GTA 6 Farm - this week's format numbers + the idea lab (page /gta6, Today: "Pick today's video" and "Your own idea").

FORMAT NUMBERS (`python -m studio.gta6lab heat [--refresh]`): the long-form formats re-measured on THIS PC from THIS WEEK's uploads -
one YouTube search per format (farm.json "q", videos uploaded this week), and only the uploads whose title uses the format count
(farm.json "rel" regexes, any one; none = every GTA 6 upload, daily news): YouTube pads a search with the week's biggest GTA 6 videos,
which would make every format look hot. Rockstar's own channel is left out. About 4 YouTube requests a format by Niche Finder's count,
through the shared lock (>= 4 s apart; a search is cached a day and re-read only when the last refresh is over 3 h old - 10 min for the
Refresh button); the first block stops it and the last numbers stay. The page runs it by itself when the numbers are 20 h old (never
while a YouTube download runs) for the formats of THIS phase only (14 / 8 / 5 / 8 = about 55 / 32 / 20 / 32 requests); the Refresh button
(and `--refresh`) measures every long-form format. Stars = the format's best matching upload THIS WEEK: 30K / 100K / 300K / 1M views =
2 / 3 / 4 / 5 stars (any = 1). -> library/gta6/heat.json (this PC only). Shorts formats keep their shipped proof: YouTube's search page
barely lists Shorts since 2025 and the #gta6 hashtag feed is all-time viral fan Shorts, so "nobody posted it this week" would be false.

THE IDEA LAB - a member's own idea, or Claude's trending ideas, always with the uploads that prove them:
  search "<idea>"                    the evidence, no Claude: YouTube this week + this month for the idea's words -> the uploads that
                                     match (links, views) + a verdict: proven / crowded / open lane / weak (2 requests, cached a day)
  trend ["angle"] [--lang fr]        a request for Claude: this week's GTA 6 uploads that pull views (the format numbers + this week's
                                     most viewed GTA 6 videos) -> 6 ideas, each citing the uploads that prove it, why it should work,
                                     the risk, its format, style and opening line
  check "<idea>" [--title "..."] [--idea <id>] [--lang fr]   a request for Claude on the member's own words (or their tweak of an
                                     idea card): the evidence search first, then Claude sharpens it - keeping the member's subject -
                                     and says why it should work (or not) from those uploads -> a new card, or a new version of that card
  next [<rid>] | save <rid> <answer.md>   the console flow ("process my GTA 6 idea requests"): next marks the oldest waiting request
                                     running and prints its prompt file; the answer is ONE ```json block in its layout; save drops an
                                     idea that cites no upload of the request's evidence (none left = refused)
  write <idea id> [--lang Spanish] [--minutes N]   the idea -> a Script Reaper write request in its format (the idea, the opening line,
                                     why it should work and its evidence links in the notes) -> "process my script requests"
  list | dismiss <idea id>
When this PC's `claude` is logged in (studio.scripter.auto_ok) the page runs the requests itself: headless Sonnet (studio.headless)
with WebSearch only (a few lookups to check the news behind an idea). Data: library/gta6/lab/ (this PC only).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, sys, threading, time
from urllib.parse import quote_plus

from studio import gta6 as G

ROOT = G.ROOT
LAB_D = os.path.join(G.LIB, "lab")                      # git-ignored: requests/, ideas.json, search.json
SP_WEEK = "EgQIAxAB"                                     # YouTube search filters: uploaded this week + videos (studio.nichestart.WEEK)
SP_MONTH = "EgQIBBAB"                                    # uploaded this month + videos
SP_WEEK_TOP = "CAMSBAgDEAE%3D"                           # this week + videos, sorted by view count
HEAT_AUTO = 20 * 3600                                    # the page refreshes the numbers by itself when they are older (like My feeds)
HEAT_FRESH = 3 * 3600                                    # an automatic refresh re-reads YouTube only when the last one is older
HEAT_FRESH_BUTTON = 600                                  # the Refresh button: when the last one is over 10 min old
STARS = {"long": (1_000_000, 300_000, 100_000, 30_000)}
HIT = {"long": 20_000}                                   # an upload that took off this week
BIG = 100_000                                            # the evidence's "proven" line
N_TREND = 6
_HEAT_LOCK, _REQ_LOCK, _AUTO_LOCK = threading.Lock(), threading.RLock(), threading.Lock()
_AUTO = {"ok": None, "t": 0.0}


def _p(*a):
    return os.path.join(LAB_D, *a)


# ------------------------------------------------------------------------------------------------ format numbers (heat)
def heat():
    """this PC's latest format numbers: {"checked": ts of the last FULL refresh, "calls", "formats": {key: {"kind", "top": [video],
    "n", "hits", "stars", "at"}}} - {} before the first refresh"""
    return G._j(G.HEAT_P, {}) or {}


def stars(kind, views):
    t, v = STARS["long"], views or 0
    return 0 if v <= 0 else 5 if v >= t[0] else 4 if v >= t[1] else 3 if v >= t[2] else 2 if v >= t[3] else 1


def _is_gta(title):
    return bool(re.search(r"\bgta\b|grand theft auto", title or "", re.I))


def _vid(e, when=None):
    return {"id": e["id"], "title": (e.get("title") or "")[:140], "channel": e.get("channel"), "cid": e.get("cid"),
            "views": int(e.get("views") or 0), **({"when": when} if when else {})}


def _long_ok(e, off):
    """a long-form upload that counts: views read, a GTA title, not Rockstar's own channel, not a Short or a live"""
    return ((e.get("views") or 0) > 0 and _is_gta(e.get("title")) and (not off or e.get("cid") != off)
            and not e.get("short") and (e.get("dur") or 0) > 75)


def _uses(f, title):
    """does this upload's title use the format? (farm.json "rel": any one regex; none = every GTA 6 upload counts)"""
    rel = f.get("rel") or []
    return not rel or any(re.search(r, title or "", re.I) for r in rel)


def _top(ents, k=3):
    best = {}
    for e in sorted(ents, key=lambda e: -(e.get("views") or 0)):
        best.setdefault(e.get("cid") or e.get("channel") or e["id"], e)   # one upload per channel
    return list(best.values())[:k]


def heat_running():
    return G.job("heat").get("status") == "running" or _HEAT_LOCK.locked()


def heat_due():
    """should the page refresh the numbers by itself now? 20 h old, nothing refreshing, no YouTube download running, no block or
    failure in the last hour"""
    H, j = heat(), G.job("heat")
    if heat_running() or time.time() - (H.get("checked") or 0) < HEAT_AUTO:
        return False
    if j.get("status") in ("blocked", "error") and time.time() - (j.get("t") or 0) < 3600:
        return False
    try:
        from studio import ytlock
        if ytlock.downloads():
            return False
    except Exception:                                    # noqa: BLE001
        pass
    return True


def heat_refresh(force=False, cb=None):
    """this week's numbers of every format (one at a time: SystemExit when a refresh runs) -> the heat dict"""
    if G.job("heat").get("status") == "running" or not _HEAT_LOCK.acquire(blocking=False):
        raise SystemExit("the format numbers are already being refreshed")
    try:
        return _heat_refresh(force, cb)
    finally:
        _HEAT_LOCK.release()


def _heat_refresh(force, cb):
    from studio import nichefinder as NF
    H = heat()
    fresh = time.time() - (H.get("checked") or 0) > (HEAT_FRESH_BUTTON if force else HEAT_FRESH)
    F = G.farm()
    off = F.get("official_channel")
    now = set(G.phase().get("long", []))
    todo = [f for f in F["formats"] if f["kind"] == "long" and f.get("q") and (force or f["key"] in now)]
    total = len(todo)
    G._job("heat", status="running", pid=os.getpid(), done=0, total=total, error=None)
    out, c0, failed = {k: v for k, v in (H.get("formats") or {}).items() if v.get("kind") == "long"}, NF._CALLS[0], 0
    try:
        for i, f in enumerate(todo):
            f0 = NF._FAILS[0]
            url = f"https://www.youtube.com/results?search_query={quote_plus(f['q'])}&sp={SP_WEEK}"
            raw = NF._search_flat(url, 15, cb, fresh=fresh)
            if not raw and NF._FAILS[0] > f0:            # the search failed (not "nobody posted"): the last numbers stay
                failed += 1
            else:
                ents = [e for e in raw if _long_ok(e, off) and _uses(f, e.get("title"))]
                top = _top(ents)
                out[f["key"]] = {"kind": "long", "top": [_vid(e) for e in top], "n": len(ents),
                                 "hits": sum(1 for e in ents if e["views"] >= HIT["long"]),
                                 "stars": stars("long", top[0]["views"] if top else 0), "at": time.time()}
            G._job("heat", done=i + 1)
    except NF.YtBlocked as e:
        G._w(G.HEAT_P, dict(H, formats=out))             # what was measured before the block stays
        G._job("heat", status="blocked", error=str(e)[:200])
        raise SystemExit(f"YouTube is blocking this PC for now - the numbers refresh again later ({str(e)[:120]})")
    except BaseException as e:                           # noqa: BLE001
        G._job("heat", status="error", error=(str(e) or e.__class__.__name__)[:200])
        raise
    res = {"checked": time.time() if failed < max(2, total // 3) else H.get("checked"), "calls": NF._CALLS[0] - c0,
           "failed": failed, "formats": out}
    G._w(G.HEAT_P, res)
    G._job("heat", status="done" if failed < max(2, total // 3) else "error", done=total,
           error=f"{failed} of {total} searches failed" if failed else None)
    return res


# ------------------------------------------------------------------------------------------------ the evidence for an idea (no Claude)
DROP = {"video", "videos", "new", "every", "everything", "explained", "explain", "best", "top", "vi", "gta", "6"}


def _keys(text):
    return [w for w in dict.fromkeys(G._toks(text)) if w not in DROP and not w.isdigit()]


def _rel(title, keys):
    if not keys:
        return True
    tt = set(G._toks(title))
    return sum(1 for k in keys if k in tt) >= (1 if len(keys) <= 2 else 2)


def query_of(text):
    """the YouTube search words of an idea: its first ~12 words, with GTA 6 in front when it does not name GTA"""
    w = " ".join(str(text or "").split()[:12])[:120]
    return w if _is_gta(w) else ("GTA 6 " + w).strip()


def verdict(rel_week, rel_month, big):
    """proven: 2+ matching uploads over 100K this month; crowded: proven and 10+ matching uploads this week (the angle must differ);
    open: almost nobody covered it this month; weak: covered, nothing took off"""
    if big >= 2:
        return "crowded" if rel_week >= 10 else "proven"
    return "open" if rel_month <= 2 else "weak"


def search(text, cb=None, fresh=False):
    """-> {"text", "q", "week": [video + rel], "month": [...], "rel_week", "rel_month", "big", "verdict", "at"}: this week's and this
    month's uploads for the idea's words (Rockstar's own channel left out), matching ones flagged "rel" - 2 YouTube requests"""
    from studio import nichefinder as NF
    text = " ".join(str(text or "").split())[:600]
    if len(text) < 3:
        raise SystemExit("type a few words first")
    q, off = query_of(text), G.farm().get("official_channel")
    keys = _keys(q)
    res, seen = {"text": text, "q": q, "at": time.time()}, set()
    for when, sp in (("week", SP_WEEK), ("month", SP_MONTH)):
        url = f"https://www.youtube.com/results?search_query={quote_plus(q)}&sp={sp}"
        rows = []
        for e in sorted(NF._search_flat(url, 20, cb, fresh=fresh), key=lambda e: -(e.get("views") or 0)):
            if not e.get("id") or e["id"] in seen or not (e.get("views") or 0) or (off and e.get("cid") == off):
                continue
            seen.add(e["id"])
            rows.append(dict(_vid(e, when), rel=_rel(e.get("title"), keys), short=bool(e.get("short") or (e.get("dur") or 999) <= 75)))
        res[when] = rows
    rw = [e for e in res["week"] if e["rel"]]
    rm = rw + [e for e in res["month"] if e["rel"]]
    big = sum(1 for e in rm if e["views"] >= BIG)
    res.update(rel_week=len(rw), rel_month=len(rm), big=big, verdict=verdict(len(rw), len(rm), big))
    return res


def evidence_rows(s, n=8):
    """the uploads to SHOW / give Claude for a search: the matching ones first (most viewed first), then the rest"""
    rows = s.get("week", []) + s.get("month", [])
    return (sorted([e for e in rows if e["rel"]], key=lambda e: -e["views"]) + sorted([e for e in rows if not e["rel"]], key=lambda e: -e["views"]))[:n]


def search_bg(text):
    """the page's "Check it": the evidence in the background -> lab/search.json (polled through job "lab_search")"""
    if G.job("lab_search").get("status") == "running":
        raise SystemExit("a search is already running")
    G._job("lab_search", status="running", pid=os.getpid(), text=str(text)[:200], error=None)

    def run():
        try:
            s = search(text)
            G._w(_p("search.json"), dict(s, rows=evidence_rows(s)))
            G._job("lab_search", status="done")
        except BaseException as e:                       # noqa: BLE001
            G._job("lab_search", status="error", error=(str(e) or e.__class__.__name__)[:200])
    threading.Thread(target=run, daemon=True).start()


def last_search():
    return G._j(_p("search.json"), {}) or {}


# ------------------------------------------------------------------------------------------------ requests for Claude
def _lang(code):
    c = str(code or "").strip().lower()
    return G.LANG_CODES.get(c) or G.LANGS.get(c) or ("English" if not c else str(code)[:30])


def _req_p(rid, ext=".json"):
    return _p("requests", rid + ext)


def _save_req(r):
    with _REQ_LOCK:
        G._w(_req_p(r["id"]), r)


def request(rid):
    return G._j(_req_p(rid))


def requests(status=None):
    d, out = _p("requests"), []
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            if f.endswith(".json") and f.count(".") == 1:
                r = G._j(os.path.join(d, f))
                if r and (not status or r.get("status") in ((status,) if isinstance(status, str) else status)):
                    out.append(r)
    return out


def _new(kind, **kv):
    rid = time.strftime("%m%d-%H%M%S") + "-" + os.urandom(2).hex()
    r = {"id": rid, "kind": kind, "status": "preparing", "created": time.time(), **{k: v for k, v in kv.items() if v is not None}}
    _save_req(r)
    return r


def _set(rid, **kv):
    with _REQ_LOCK:
        r = request(rid) or {"id": rid}
        r.update(kv)
        G._w(_req_p(rid), r)
        return r


def _trend_evidence(cb=None):
    """this week's GTA 6 uploads that pull views: the most viewed GTA 6 videos of this week (1 search) + every format's top uploads
    (the format numbers, refreshed first when they are over 20 h old) - max 40, most viewed first, refs v1.. for Claude"""
    from studio import nichefinder as NF
    H = heat()
    if time.time() - (H.get("checked") or 0) > HEAT_AUTO:
        try:
            H = heat_refresh(cb=cb)
        except SystemExit:                               # another refresh runs / YouTube blocks: what is there
            H = heat()
    off, vids, seen = G.farm().get("official_channel"), [], set()
    url = f"https://www.youtube.com/results?search_query={quote_plus('GTA 6')}&sp={SP_WEEK_TOP}"
    try:
        for e in NF._search_flat(url, 20, cb):
            if _long_ok(e, off) and e["id"] not in seen:
                seen.add(e["id"])
                vids.append(dict(_vid(e, "week"), fmt=None))
    except NF.YtBlocked:
        pass
    for key, h in (H.get("formats") or {}).items():
        for v in h.get("top", []):
            if v["id"] not in seen:
                seen.add(v["id"])
                vids.append(dict(v, when="week", fmt=key))
    vids = sorted(vids, key=lambda v: -v["views"])[:40]
    if not vids:
        raise SystemExit("no GTA 6 upload of this week could be read from YouTube right now - try again later")
    for i, v in enumerate(vids, 1):
        v["ref"] = f"v{i}"
    return vids


def _check_evidence(text, title=None, cb=None):
    s = search(title or text, cb)
    rows = evidence_rows(s, 12)
    for i, v in enumerate(rows, 1):
        v["ref"] = f"v{i}"
    return rows, {k: s[k] for k in ("q", "rel_week", "rel_month", "big", "verdict")}


def prepare(rid, cb=None):
    """the evidence of a request (YouTube), then status waiting - and the auto runner when this PC's claude is logged in"""
    r = request(rid)
    try:
        if r["kind"] == "trend":
            _set(rid, evidence=_trend_evidence(cb), status="waiting")
        else:
            ev, num = _check_evidence(r["text"], r.get("title"), cb)
            _set(rid, evidence=ev, numbers=num, status="waiting")
    except BaseException as e:                           # noqa: BLE001
        _set(rid, status="error", error=(str(e) or e.__class__.__name__)[:300])
        raise
    return request(rid)


def trend(angle=None, lang=None, bg=False, cb=None):
    """a trending-ideas request (bg: the evidence in a background thread, then auto) -> the request"""
    if any(x["kind"] == "trend" for x in requests(("preparing", "waiting", "running"))):
        raise SystemExit("Claude is already looking for trending ideas - wait for them")
    r = _new("trend", angle=(str(angle).strip()[:300] or None) if angle else None, lang=_lang(lang))
    return _go(r, bg, cb)


def check(text, title=None, idea=None, lang=None, bg=False, cb=None):
    """the member's own idea (or a tweak of card `idea`) -> a request: the evidence, then Claude"""
    text = " ".join(str(text or "").split())[:800]
    title = " ".join(str(title or "").split())[:160] or None
    if len(text) < 3 and not title:
        raise SystemExit("type your idea first")
    if idea and not card(idea):
        raise SystemExit(f"no idea card {idea}")
    r = _new("check", text=text or title, title=title, idea=idea, lang=_lang(lang))
    if idea:
        _card_set(idea, pending=r["id"])
    return _go(r, bg, cb)


def _go(r, bg, cb):
    if not bg:
        prepare(r["id"], cb)
        return request(r["id"])

    def run():
        try:
            prepare(r["id"])
            kick()
        except BaseException as e:                       # noqa: BLE001 - marked error by prepare()
            print("[gta6lab] prepare failed:", str(e)[:200])
    threading.Thread(target=run, daemon=True).start()
    return r


# ------------------------------------------------------------------------------------------------ the prompt + the answer
def _formats_block():
    out = []
    for f in G.formats():
        ln = f"{f['minutes']} min" if f["kind"] == "long" else f"{f['seconds']} s Short"
        out.append(f"- {f['key']}: {f['name']} ({ln}, best style {f.get('style') or ('gamehype' if f['kind'] == 'long' else 'Shorts engine')})"
                   f" - {f.get('promise') or ''}")
    return "\n".join(out)


def _styles_block():
    return "\n".join(f"- {s['id']}: {s['name']} - {(s.get('tagline') or '')[:110]}" for s in G.styles())


def _ev_block(ev):
    return "\n".join(f"{v['ref']}: \"{v['title']}\" - {v.get('channel') or '?'} - {v['views']:,} views - "
                     f"{'this month' if v.get('when') == 'month' else 'this week'}{' (a Short)' if v.get('short') else ''}"
                     f"{' - found by the ' + v['fmt'] + ' format search' if v.get('fmt') else ''}"
                     f"{'' if v.get('rel', True) else ' (does not match the idea words)'} - https://youtu.be/{v['id']}" for v in ev)


RULES = ("RULES: never a leak shown (datamined / stolen footage) and never a leak or an insider claim said as fact; never a rumour said "
         "as fact - a rumour fans argue about is said once, with who claims it in the flow (\"an insider claims...\"), never a "
         "CONFIRMED / REPORTED / RUMOUR label (HYPE FIRST, Rona 2026-11-10: viewers come to be hyped, not audited); never the "
         "'other videos' angle (2026-11-15): no idea or opening line about what other videos / creators exaggerate or get wrong, "
         "no 'claims checked' video - the research makes a video right, it is never its subject; "
         "spoilers flagged; no violence in a video's first 7 seconds or its thumbnail (YouTube's 2026 rule); faceless channel: the "
         "footage is Rockstar's official trailers and, after launch day, the member's own gameplay; GTA 6 launches on November 19, 2026 "
         "(PS5, Xbox Series X|S; preload from November 10).")

IDEA_KEYS = ('"title": "<the video\'s working title>", "idea": "<2-3 sentences: what the video shows, its angle>", "format": "<a format '
             'key from the list>", "style": "<a style id from the list>", "hook": "<the first line the narrator says>", "why": "<why it '
             'should work, with the numbers of the uploads you cite>", "risk": "<one honest line>", "evidence": ["v3", "v7"], '
             '"confidence": "high|medium|low"')


def build_prompt(r):
    """the request's prompt file (requests/<rid>.prompt.md) -> its path"""
    d, ph = G.today(), G.phase()
    head = (f"You are the GTA 6 Farm's idea scout for a FACELESS YouTube channel. Today is {d.isoformat()}: {G.days_left(d)} days to "
            f"GTA 6 (phase: {ph['id']}).\n{RULES}\nWrite everything in {r.get('lang') or 'English'} (the member reads it in that "
            f"language). You may use WebSearch - at most 5 lookups - only to check the news behind an idea (is it confirmed, when, by "
            f"whom); the view numbers below are real YouTube numbers read on this PC: never invent other numbers or videos.\n")
    tail = (f"\nTHE FORMATS (an idea must fit one - pick the closest key):\n{_formats_block()}\n\nTHE STYLES (pick the one that fits the "
            f"idea; a format's best style is the default):\n{_styles_block()}\n")
    if r["kind"] == "trend":
        task = (f"TASK: propose {N_TREND} video ideas this channel can make THIS WEEK, each backed by the uploads below.\n"
                "- An idea is a specific video (a subject + an angle), never just a format name, and never a copy of a title below.\n"
                "- Each idea cites 2-4 evidence refs that prove viewers want it right now (big views this week, several channels on the "
                "subject, a small channel that broke out). Prefer subjects that pull views where the big channels have not used your "
                "angle yet.\n"
                "- WHY: 1-2 sentences with the numbers (\"v3 has 1.2M views this week; v7 and v9 show two more channels taking off with "
                "it\"). RISK: one honest line (crowded, rumour-based, needs gameplay after launch...).\n"
                "- Mix the formats (no more than 2 ideas in one format) and include at least one Shorts idea when Shorts are "
                "in the evidence.\n" + (f"- The member's wish for these ideas: \"{r['angle']}\" - follow it.\n" if r.get("angle") else "") +
                f"\nEVIDENCE - this week's GTA 6 uploads that pull views (Rockstar's own channel left out):\n{_ev_block(r['evidence'])}\n")
        layout = f"ANSWER: ONE ```json block and nothing else:\n```json\n{{\"ideas\": [{{{IDEA_KEYS}}}]}}\n```"
    else:
        n = r.get("numbers") or {}
        base = card(r["idea"]) if r.get("idea") else None
        prev = base["versions"][-1] if base and base.get("versions") else None
        task = (f"THE MEMBER'S IDEA (their own words{' - a tweak of the earlier version below' if prev else ''}):\n"
                f"{('TITLE: ' + r['title'] + chr(10)) if r.get('title') else ''}{r['text']}\n" +
                (f"\nEARLIER VERSION (what they changed it from): {prev['title']} - {prev['idea']}\n" if prev else "") +
                f"\nYOUTUBE SAYS (search \"{n.get('q')}\"): {n.get('rel_week', 0)} matching uploads this week, {n.get('rel_month', 0)} "
                f"this month, {n.get('big', 0)} of them over 100K views -> {str(n.get('verdict') or '').upper()} (proven: 2+ over 100K; "
                f"crowded: proven and 10+ this week; open: almost nobody covered it; weak: covered, nothing took off).\n"
                f"EVIDENCE:\n{_ev_block(r['evidence']) or '(no upload found for these words)'}\n\n"
                "TASK: keep the member's subject and angle - sharpen it, never swap it for another idea - and make it a specific video:\n"
                "- title, 2-3 sentences, its format and style, the opening line;\n"
                "- WHY it should work - or why it might not - from the evidence, citing refs with their numbers; when the evidence is "
                "thin, say so plainly (an open lane is fresh but unproven);\n"
                "- RISK in one line, and TWEAK: one line with a better angle when the evidence says the plain version is crowded or "
                "weak (else \"\").\n"
                "- evidence: the refs that back your WHY (may be empty only when nothing matches - then confidence is low).\n")
        layout = f"ANSWER: ONE ```json block and nothing else:\n```json\n{{\"idea\": {{{IDEA_KEYS}, \"tweak\": \"<one line or empty>\"}}}}\n```"
    nb = G.notes_block()                       # the member's own notes (Today: Your notes for Claude) - their results, lessons, wishes
    p = _req_p(r["id"], ".prompt.md")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(head + "\n" + task + (f"\n{nb}\n" if nb else "") + tail + "\n" + layout + "\n")
    return p


def _json_of(text):
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text or "", re.S)
    raw = m.group(1) if m else (text or "").strip()
    try:
        return json.loads(raw)
    except Exception:
        i, j = raw.find("{"), raw.rfind("}")
        if i >= 0 and j > i:
            return json.loads(raw[i:j + 1])
        raise


def _clean(x, ev, need_ev=True, asked=False, mine=False):
    """one idea of an answer, checked: known format / style, refs only from the request's evidence (an idea with none is dropped
    when need_ev). The 'other videos' angle: an opening line with it is blanked (2026-11-15), and an idea Claude wrote with it in
    its title or idea ("GTA 6 Rumours: Fact or Fiction?" - the RULES forbid it) is dropped (2026-11-15 review 2) - unless the
    member's own words asked for a fact-check video (asked); the member's own idea (mine: a check request) is never dropped"""
    if not isinstance(x, dict) or not str(x.get("title") or "").strip():
        return None
    refs = {v["ref"]: v for v in ev}
    said = re.findall(r"\bv\d+\b", " ".join(str(x.get(k) or "") for k in ("why", "risk", "tweak", "idea")))
    cited = [dict(refs[e]) for e in dict.fromkeys(list(x.get("evidence") or []) + said)   # every upload the text names is shown
             if isinstance(e, str) and e in refs][:8]
    if need_ev and not cited:
        return None
    fmts = {f["key"]: f for f in G.farm()["formats"]}
    fmt = x.get("format") if x.get("format") in fmts else None
    if not fmt:
        fs = [v.get("fmt") for v in cited if v.get("fmt") in fmts]
        fmt = max(set(fs), key=fs.count) if fs else "overanalyze"
    st_ids = {s["id"] for s in G.styles()}
    style = x.get("style") if x.get("style") in st_ids else (fmts[fmt].get("style") if fmts[fmt]["kind"] == "long" else None)
    conf = x.get("confidence") if x.get("confidence") in ("high", "medium", "low") else "medium"
    s = lambda k, n: " ".join(str(x.get(k) or "").split())[:n]
    for v in cited:
        v.pop("rel", None)
    from studio import scripter as SC                  # (2026-11-15: an opening line with the "other videos" angle - "Most GTA 6
    hook = s("hook", 300)                              # videos exaggerate from here on" - is never handed to the writer)
    hook = "" if hook and not asked and SC.angle_lines(hook) else hook
    if not mine and not asked and (SC.angle_lines(s("title", 160)) or SC.angle_lines(s("idea", 700))):
        return None
    return {"title": s("title", 160), "idea": s("idea", 700), "format": fmt, "style": style, "hook": hook, "why": s("why", 700),
            "risk": s("risk", 300), "tweak": s("tweak", 300), "evidence": cited, "confidence": conf}


def save(rid, answer):
    """store Claude's answer (a file path or the text): trend -> new idea cards, check -> a new card / a new version of its card"""
    r = request(rid)
    if not r:
        raise SystemExit(f"no idea request {rid}")
    text = open(answer, encoding="utf-8").read() if os.path.exists(str(answer)) else str(answer)
    try:
        data = _json_of(text)
    except Exception:
        _set(rid, status="error", error="the answer has no readable ```json block")
        raise SystemExit("the answer has no readable ```json block - write it in the layout of the prompt")
    now = time.time()
    from studio import scripter as SC                  # (2026-11-15 review 2: only the member's own words ask for a fact-check video -
    if r["kind"] == "trend":                           # their wish for these ideas, or their own idea / tweak)
        asked = SC.factcheck_asked({"notes": r.get("angle")})
        ideas = [i for i in (_clean(x, r.get("evidence") or [], asked=asked) for x in (data.get("ideas") or [])) if i][:8]
        if not ideas:
            _set(rid, status="error", error="no idea cites an upload of the evidence (or each took the 'other videos' angle)")
            raise SystemExit("refused: no idea cites an upload of the evidence (refs v1.. from the prompt) - or each took the 'other "
                             "videos' angle the RULES forbid")
        ids = [_card_add(dict(v, by="claude", at=now), source=rid) for v in ideas]
    else:
        v = _clean(data.get("idea") or data, r.get("evidence") or [], need_ev=False, mine=True,
                   asked=SC.factcheck_asked({"topic": r.get("title"), "notes": r.get("text")}))
        if not v:
            _set(rid, status="error", error="the answer has no idea")
            raise SystemExit("refused: the answer has no idea (title, idea, why ...)")
        v.update(by="claude", at=now, verdict=(r.get("numbers") or {}).get("verdict"), numbers=r.get("numbers"), mine=r.get("text"),
                 mine_title=r.get("title"))
        if r.get("idea") and card(r["idea"]):
            _card_version(r["idea"], v)
            ids = [r["idea"]]
        else:
            ids = [_card_add(v, source=rid)]
    _set(rid, status="done", done=now, ideas=ids, error=None)
    return ids


# ------------------------------------------------------------------------------------------------ the idea cards
def board():
    return G._j(_p("ideas.json"), {}) or {"ideas": []}


def card(iid):
    return next((i for i in board().get("ideas", []) if i["id"] == iid), None)


def _put(b):
    G._w(_p("ideas.json"), b)


def _card_add(v, source=None):
    with _REQ_LOCK:
        b = board()
        iid = "i" + time.strftime("%m%d%H%M%S") + os.urandom(2).hex()
        b.setdefault("ideas", []).insert(0, {"id": iid, "created": time.time(), "status": "new", "source": source, "versions": [v]})
        b["ideas"] = b["ideas"][:60]
        _put(b)
        return iid


def _card_set(iid, **kv):
    with _REQ_LOCK:
        b = board()
        for i in b.get("ideas", []):
            if i["id"] == iid:
                i.update(kv)
        _put(b)


def _card_version(iid, v):
    with _REQ_LOCK:
        b = board()
        for i in b.get("ideas", []):
            if i["id"] == iid:
                i["versions"] = (i.get("versions") or [])[-5:] + [v]
                i["pending"] = None
                i["status"] = "new" if i.get("status") == "dismissed" else i.get("status", "new")
        _put(b)


def dismiss(iid):
    if not card(iid):
        raise SystemExit(f"no idea card {iid}")
    _card_set(iid, status="dismissed")


def write_idea(iid, lang=None, minutes=None, seconds=None):
    """the idea's latest version -> a Script Reaper write request in its format (the evidence links ride in the notes)"""
    i = card(iid)
    if not i or not i.get("versions"):
        raise SystemExit(f"no idea card {iid}")
    v = i["versions"][-1]
    ev = "; ".join(f"{e.get('ref') + ' ' if e.get('ref') else ''}\"{e['title']}\" ({e.get('channel') or 'a channel'}, {e['views']:,} views) "
                   f"https://youtu.be/{e['id']}" for e in v.get("evidence", [])[:8])
    notes = (f"GTA 6 FARM IDEA (the idea lab, {G.today().isoformat()}): {v['title']}. {v['idea']}" +
             (f" OPENING LINE: {v['hook']}" if v.get("hook") else "") + (f" WHY IT SHOULD WORK: {v['why']}" if v.get("why") else "") +
             (f" RISK: {v['risk']}" if v.get("risk") else "") + (f" BETTER ANGLE: {v['tweak']}" if v.get("tweak") else "") +
             (f" PROOF - uploads that pull views on this subject (study their angle and their hype, never copy their words; a detail "
              f"one of them SHOWS or reads from an official source can be used, credited to them; a claim only they make is a rumour - "
              f"said once, with who claims it - Rona 2026-11-10): {ev}"
              if ev else ""))
    # (2026-11-15 review 2) the line above is Claude's (scripter._NOT_THE_ASK drops it, the title too): only the member's own words -
    # their idea or tweak (a check), else their wish for the trend ideas - can ask for a fact-check video, on a line of their own
    src = (request(i["source"]) or {}) if i.get("source") else {}
    own = (" - ".join(dict.fromkeys(x for x in (v.get("mine_title"), v.get("mine")) if x))
           or (src.get("angle") if src.get("kind") == "trend" else ""))
    notes += f"\nTHE MEMBER'S OWN WORDS FOR THIS IDEA: {own}" if own else ""
    r = G.write(v["format"], v["title"], minutes, seconds, lang, notes, moments_q=f"{v['title']} {v.get('idea') or ''}")
    _card_set(iid, status="written", script=r.get("id"))
    return r


# ------------------------------------------------------------------------------------------------ console + auto
def next_request(rid=None, say=print):
    """the console flow: the oldest waiting request (or `rid`) -> running, its prompt file printed; None when there is none"""
    with _REQ_LOCK:
        for x in requests("running"):                    # a console run nobody saved for 45 min goes back to the queue
            if x.get("by") == "console" and time.time() - (x.get("started") or 0) > 2700:
                _set(x["id"], status="waiting")
        w = [x for x in requests("waiting") if not rid or x["id"] == rid]
        if not w:
            say("no waiting GTA 6 idea requests")
            return None
        r = _set(w[0]["id"], status="running", by="console", started=time.time())
    p = build_prompt(r)
    ans = _req_p(r["id"], ".answer.md")
    say(f"request {r['id']} ({r['kind']}{', on idea ' + r['idea'] if r.get('idea') else ''}): read {p}\n"
        f"  write the answer (ONE ```json block) to {ans}\n  then: python -m studio.gta6lab save {r['id']} {ans}")
    return r


def auto_ok(fresh=False):
    """is headless Claude logged in on this PC (cached 6 h; the first call takes up to 90 s)"""
    if fresh or _AUTO["ok"] is None or time.time() - _AUTO["t"] > 6 * 3600:
        try:
            from studio import scripter as SC
            ok = bool(SC.auto_ok())
        except Exception:                                # noqa: BLE001
            ok = False
        _AUTO.update(ok=ok, t=time.time())
    return _AUTO["ok"]


def run(rid):
    """one request with headless Sonnet (WebSearch only) -> saved; marked error when it fails"""
    r = _set(rid, status="running", by="auto", started=time.time())
    try:
        from studio import headless
        out = headless.run(open(build_prompt(r), encoding="utf-8").read(), tools="WebSearch", timeout=600,
                           system="You are a sharp, honest YouTube idea scout for GTA 6 videos. Follow the answer layout exactly.")
        ans = _req_p(rid, ".answer.md")
        open(ans, "w", encoding="utf-8").write(out)
        return save(rid, ans)
    except BaseException as e:                           # noqa: BLE001 - SystemExit from save too: never left running
        cur = request(rid) or {}
        if cur.get("status") == "running":
            _set(rid, status="error", error=(str(e) or e.__class__.__name__)[:300])
        if r.get("idea"):
            _card_set(r["idea"], pending=None)
        raise


def kick():
    """auto mode: every waiting request with headless Claude, one at a time (nothing when this PC's claude is not logged in)"""
    def go():
        if not auto_ok() or not _AUTO_LOCK.acquire(blocking=False):
            return
        tried = set()
        try:
            while True:
                w = [x for x in requests("waiting") if x["id"] not in tried]
                if not w:
                    break
                tried.add(w[0]["id"])
                try:
                    run(w[0]["id"])
                except BaseException as e:               # noqa: BLE001
                    print("[gta6lab] request", w[0]["id"], "failed:", str(e)[:200])
        finally:
            _AUTO_LOCK.release()
    t = threading.Thread(target=go, daemon=True)
    t.start()
    return t


def view():
    """what the page shows: the cards (newest first, no dismissed ones), the open requests, auto mode, the last search"""
    open_ = [x for x in requests(("preparing", "waiting", "running", "error")) if x.get("status") != "error" or time.time() - x.get("created", 0) < 86400]
    for x in open_:
        x.pop("evidence", None)
    live = {x["id"] for x in requests(("preparing", "waiting", "running"))}
    ideas = [i for i in board().get("ideas", []) if i.get("status") != "dismissed"][:30]
    for i in ideas:
        if i.get("pending") and i["pending"] not in live:   # its check failed or was never saved: the card is editable again
            i["pending"] = None
    return {"ideas": ideas,
            "requests": sorted(open_, key=lambda x: -x.get("created", 0))[:6], "auto": _AUTO["ok"], "search": last_search(),
            "searching": G.job("lab_search")}


# ------------------------------------------------------------------------------------------------ CLI
def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__); return
    cmd, rest = argv[0], argv[1:]
    VAL = ("--lang", "--idea", "--title", "--minutes", "--seconds")
    opt = lambda k, d=None: rest[rest.index(k) + 1] if k in rest and rest.index(k) + 1 < len(rest) else d
    pos = [x for i, x in enumerate(rest) if not x.startswith("--") and not (i and rest[i - 1] in VAL)]
    if cmd == "heat":
        H = heat_refresh(force=True, cb=print) if "--refresh" in rest else heat()
        if not H:
            print("no numbers yet - python -m studio.gta6lab heat --refresh"); return
        print(f"format numbers checked {time.strftime('%Y-%m-%d %H:%M', time.localtime(H.get('checked') or 0))}"
              f" ({H.get('calls', 0)} YouTube requests)")
        for k, h in sorted((H.get("formats") or {}).items(), key=lambda kv: -kv[1].get("stars", 0)):
            t = (h.get("top") or [{}])[0]
            print(f"  {'*' * h.get('stars', 0):<5} {k:<16} {h.get('kind'):<5} top {t.get('views', 0):>10,}  {h.get('hits', 0):>2} hits  "
                  f"{(t.get('title') or 'nobody posted it this week')[:70]}")
    elif cmd == "search":
        s = search(" ".join(pos), cb=print)
        print(f"\"{s['q']}\": {s['rel_week']} matching uploads this week, {s['rel_month']} this month, {s['big']} over 100K -> "
              f"{s['verdict'].upper()}")
        for e in evidence_rows(s):
            print(f"  {'+' if e['rel'] else ' '} {e['views']:>10,}  {e['when']:<5}  {e['title'][:70]}  ({e.get('channel')})  https://youtu.be/{e['id']}")
    elif cmd == "trend":
        r = trend(" ".join(pos) or None, opt("--lang"), cb=print)
        print(f"request {r['id']}: {len(r.get('evidence') or [])} uploads of this week as evidence -> say 'process my GTA 6 idea requests'")
    elif cmd == "check":
        r = check(" ".join(pos), opt("--title"), opt("--idea"), opt("--lang"), cb=print)
        n = r.get("numbers") or {}
        print(f"request {r['id']}: {str(n.get('verdict', '')).upper()} ({n.get('rel_month', 0)} matching uploads this month, "
              f"{n.get('big', 0)} over 100K) -> say 'process my GTA 6 idea requests'")
    elif cmd == "next":
        next_request(pos[0] if pos else None)
    elif cmd == "prompt":
        print(build_prompt(request(pos[0])))
    elif cmd == "save":
        ids = save(pos[0], pos[1])
        print(f"saved: {len(ids)} idea card(s) {', '.join(ids)} - they show on the page (GTA 6 Farm, Today)")
    elif cmd == "list":
        for i in board().get("ideas", []):
            v = i["versions"][-1]
            print(f"  {i['id']}  {i.get('status'):<9} v{len(i['versions'])}  {v.get('format'):<15} {v.get('confidence'):<6} {v['title'][:80]}")
        for x in requests(("preparing", "waiting", "running")):
            print(f"  request {x['id']} {x['kind']} {x['status']}")
    elif cmd == "dismiss":
        dismiss(pos[0]); print("dismissed", pos[0])
    elif cmd == "write":
        r = write_idea(pos[0], opt("--lang"), opt("--minutes"), opt("--seconds"))
        print(f"script request {r['id']} waiting -> say 'process my script requests'")
    else:
        print(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
