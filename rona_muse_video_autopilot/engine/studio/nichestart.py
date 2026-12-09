# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Don't know where to start (Ideation, /start): niches breaking out THIS WEEK, found for a beginner who has no niche yet - 5 a
request, nothing to type. A niche the member likes goes into My feeds; when all the feed sections are taken, its best channel goes
into the "Saved channels" box instead (from there it becomes a feed once a section is free).

  python -m studio.nichestart find [--long | --shorts] [--more]   5 niches breaking out this week (--more: 5 others)
  python -m studio.nichestart show                     the last list
  python -m studio.nichestart save <n>                 niche n of the last list -> My feeds (or the box when the feeds are full)
  python -m studio.nichestart box                      the Saved channels box
  python -m studio.nichestart unbox <channel id>       /  feed <channel id>   (the box channel -> My feeds)

How it finds them (numbers, no AI - the member judges, the Niche Finder digs deeper):
  1. a rotating list of proven faceless niches (TOPICS: history, money, space, mysteries, engineering ...): each request takes the
     ones shown least recently, so "show 5 more" gives new niches;
  2. ONE YouTube search per niche, uploads of THIS WEEK only (YouTube's own upload-date filter), long-form or Shorts;
  3. the uploads with the most views pick the candidate channels; each is read once (Niche Finder's channel numbers, cached 3 days):
     subscribers, age, median views, faceless or not;
  4. a breakout = this week's video far above the channel's own median and its subscriber count, best from a YOUNG or SMALL
     channel (new channels getting views = room for a beginner - Rona's rule in the Niche Finder). Channels with a host are left
     out (members run faceless channels);
  5. the 5 niches with the strongest breakout, each with its channel, the video and the plain reason.
YouTube etiquette (the make-video skill's pitfalls): every request holds the shared YouTube lock (nichefinder._lock, >= 4 s apart), searches are cached
1 day and channels 3 days, ONE find at a time, the first block stops it. A cold find = ~10 searches + up to ~16 channel reads
(about 5-10 min: ~85 requests >= 4 s apart in the live tests of 2026-11-03 - a channel read is ~5 requests; channels are cached 3 days). Data: library/nichefinder/start/ (git-ignored, this PC only).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, sys, threading, time
from urllib.parse import quote_plus

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import nichefinder as NF                   # noqa: E402
from studio import jsonio as JIO                       # noqa: E402  (the find thread writes while app/start_api reads)

D = os.path.join(ROOT, "library", "nichefinder", "start")
STATE, BOX = os.path.join(D, "state.json"), os.path.join(D, "box.json")
PER_REQUEST = 5          # niches shown per request
SCAN = 8                 # niches searched per request (the 5 strongest are shown; a channel read is ~3 YouTube requests)
CANDS = 2                # channels tried per niche, the biggest upload first - the 2nd only when the 1st is no breakout
MAX_SUBS = 1_000_000     # a channel this big is a network / brand (test: Science Channel, 5.4M, 20 years) - nothing a beginner copies
MIN_VIEWS = {"long": 20_000, "shorts": 200_000}   # this week's video needs at least this many views to count as a breakout
WEEK = {"long": "EgQIAxAB", "shorts": "EgQIAxgB"}  # YouTube's filters: uploaded this week + videos / + under 4 minutes

from studio.topics import TOPICS                       # noqa: E402  (RI3 M1-2a: the proven faceless niches - ONE list, moved
#                                                         verbatim to studio/topics.py: the scene memory's topics read it too)
_LOCK, _RUN = threading.Lock(), {}      # _RUN: the running find (the page polls it): {"pct", "detail", "started", "mode"}


def _j(p, default=None, strict=False):
    """the file's JSON, or default (missing / broken). (2026-11-17) studio.jsonio: on Windows a read that meets a rewrite (the find
    thread writes while GET /api/start polls) is read again (~0.4 s); strict = the read of a read-modify-write: one that stays
    refused raises - never {} / [] written back over the last list or the box"""
    return JIO.read_json(p, default, strict=strict)


def _w(p, obj):
    """obj -> p through studio.jsonio (2026-11-17): its own temp file (it was ONE fixed <file>.tmp), the replace tried again for ~2 s
    while the page holds p (Windows), then the real error raised; the old file is kept"""
    JIO.write_json(p, obj)


def state(strict=False):
    return _j(STATE, {}, strict=strict) or {}


def box(strict=False):
    return _j(BOX, [], strict=strict) or []


def set_state(**kv):
    """one change of state.json (None = the key removed): under its lock, read strictly -> the state saved"""
    with JIO.locked(STATE):
        st = state(strict=True)
        for k, v in kv.items():
            if v is None:
                st.pop(k, None)
            else:
                st[k] = v
        _w(STATE, st)
        return st


def running():
    return dict(_RUN) if _RUN else None


def _pick_topics(n, more=False):
    """the n niches shown least recently (never seen first) - 'show 5 more' therefore always brings others"""
    seen = state().get("seen", {})
    order = sorted(TOPICS, key=lambda t: (seen.get(t[0], 0), TOPICS.index(t)))
    return order[:n]


def breakout(views, m, mode):
    """(score, reason) of one channel's video this week against its own numbers; None = not a breakout"""
    subs, med, age = m.get("subs") or 0, (m.get("median_short_views") if mode == "shorts" else m.get("median_views")) or 0, m.get("age_months")
    if (views or 0) < MIN_VIEWS[mode] or subs >= MAX_SUBS:
        return None
    x = views / max(med, 1)
    young, small = age is not None and age <= 12, subs < 100_000
    if x < 2 and not young:                            # an ordinary upload of an established channel: no news
        return None
    score = round(math.log10(views) + min(3.0, math.log10(max(x, 1))) + (1.0 if age is not None and age <= 6 else 0.5 if young else 0)
                  + (0.5 if small else 0), 2)
    bits = [f"{NF.fmt(views)} views this week"]
    if med:
        bits.append(f"{round(x, 1)}x the channel's usual {NF.fmt(med)}")
    bits.append(f"{NF.fmt(subs)} subscribers")
    if age is not None:
        bits.append(f"channel {age} month{'s' if age != 1 else ''} old")
    return score, ", ".join(bits)


def find(mode="long", more=False, cb=None):
    """-> the run: 5 niches breaking out this week, strongest first. One at a time (SystemExit when another runs)."""
    mode = mode if mode in ("long", "shorts") else "long"
    if not _LOCK.acquire(blocking=False):
        raise SystemExit("a search for niches is already running - wait for it")
    try:
        return _find(mode, more, cb)
    finally:
        _RUN.clear()
        _LOCK.release()


def _find(mode, more, cb):
    t0, c0 = time.time(), NF._CALLS[0]
    topics = _pick_topics(SCAN, more)
    _RUN.update(pct=1, detail="", started=t0, mode=mode)
    say = lambda m: NF._log(m, cb)
    niches, used = [], set()                             # used: a channel is listed for ONE niche (its strongest)
    for i, (key, label, q) in enumerate(topics):
        _RUN.update(pct=int(5 + 90 * i / len(topics)), detail=key)   # (the page shows the key's name in its language)
        url = f"https://www.youtube.com/results?search_query={quote_plus(q + (' #shorts' if mode == 'shorts' else ''))}&sp={WEEK[mode]}"
        try:
            ents = NF._search_flat(url, 30, cb)
        except NF.YtBlocked as e:
            raise SystemExit(str(e))
        ents = [e for e in ents if e.get("cid") and (e.get("views") or 0) >= MIN_VIEWS[mode]
                and (mode == "shorts") == bool(e.get("short") or (e.get("dur") or 999) <= 75)]
        best = {}
        for e in sorted(ents, key=lambda e: -(e.get("views") or 0)):
            best.setdefault(e["cid"], e)                 # each channel's biggest upload this week
        found = []
        for cid, e in [x for x in best.items() if x[0] not in used][:CANDS]:
            if found:                                    # one breakout per niche is enough (each read costs ~3 requests)
                break
            try:
                c = NF.fetch_channel(cid, cb=cb)
            except NF.YtBlocked as ex:
                raise SystemExit(str(ex))
            except (Exception, SystemExit) as ex:        # noqa: BLE001 - a channel that cannot be read is skipped
                say(f"  [skip] {cid}: {str(ex)[:100]}"); continue
            m = NF.metrics(c)
            if (m.get("faceless") or {}).get("verdict") == "has a host":
                continue
            b = breakout(e["views"], m, mode)
            if not b:
                continue
            med = (m.get("median_short_views") if mode == "shorts" else m.get("median_views")) or 0
            found.append({"cid": c.get("id") or cid, "name": (c.get("name") or "").strip(), "url": c.get("url"), "handle": c.get("handle"),
                          "subs": m.get("subs"), "age_months": m.get("age_months"), "median": med,
                          "x": round(e["views"] / med, 1) if med else None, "score": b[0], "why": b[1],   # why: console only
                          "video": {"id": e["id"], "title": e.get("title"), "views": e.get("views")}})
        if found:
            used.add(found[0]["cid"])
            niches.append({"key": key, "label": label, "query": q, "score": found[0]["score"], "channels": found})
            say(f"[start] {label}: {found[0]['name']} - {found[0]['why']}")
        else:
            say(f"[start] {label}: nothing breaking out this week")
    niches.sort(key=lambda n: -n["score"])
    shown = niches[:PER_REQUEST]
    run = {"id": time.strftime("%Y%m%d-%H%M%S"), "mode": mode, "created": time.time(), "seconds": round(time.time() - t0),
           "youtube_calls": NF._CALLS[0] - c0, "searched": [t[1] for t in topics], "niches": shown}
    with JIO.locked(STATE):                              # (2026-11-17: read strictly under its lock - never "seen" lost to a refused read)
        st = state(strict=True)
        seen = st.get("seen", {})
        for key, *_ in topics:                           # every niche searched counts as seen (the next request rotates on)
            seen[key] = time.time()
        _w(STATE, {**st, "seen": seen, "last": run})
    say(f"[start] {len(shown)} niche(s) breaking out this week ({run['seconds']} s, {run['youtube_calls']} YouTube requests)")
    return run


def find_bg(mode="long", more=False):
    """the page's button: the find in the background (GET /api/start polls running())"""
    if _LOCK.locked():
        raise SystemExit("a search for niches is already running - wait for it")
    _RUN.update(pct=0, detail="", started=time.time(), mode=mode)
    def go():
        try:
            find(mode, more)
        except (Exception, SystemExit) as e:             # noqa: BLE001 - said on the page
            try:                                         # (read strictly: a refused read never puts the error over the last list)
                set_state(error={"at": time.time(), "message": str(e)[:300]})
            except OSError as e2:
                print(f"[start] the search failed ({str(e)[:200]}) and its error could not be saved ({e2})", file=sys.stderr, flush=True)
    threading.Thread(target=go, daemon=True).start()


def save(n, cb=None, name=None):
    """niche n (1-based) of the last list -> My feeds (its best channel = the seed), or the box when the feed sections are full
    -> ("feed", section) | ("box", entry). name = the niche's name in the member's language (the page sends it)"""
    from studio import nichefeed as NFD
    last = (state().get("last") or {})
    ns = last.get("niches") or []
    if not 1 <= n <= len(ns):
        raise SystemExit(f"no niche {n} in the last list ({len(ns)} niches)")
    nc = ns[n - 1]
    ch = nc["channels"][0]
    kind = "shorts" if last.get("mode") == "shorts" else "long"
    if len(NFD.sections()) < NFD.MAX_SECTIONS:
        sec = NFD.add(ch["url"] or ch["cid"], name=(name or nc["label"])[:60], kind=kind, cb=cb)
        return "feed", sec
    return "box", to_box(nc, ch, kind, name)


def to_box(nc, ch, kind, name=None):
    e = {"cid": ch["cid"], "name": ch.get("name"), "url": ch.get("url"), "subs": ch.get("subs"), "age_months": ch.get("age_months"),
         "median": ch.get("median"), "x": ch.get("x"), "niche": (name or nc["label"])[:60], "key": nc.get("key"), "kind": kind, "why": ch.get("why"),
         "video": ch.get("video"), "added": time.time()}
    with JIO.locked(BOX):                                # (the box read strictly under its lock: never emptied by a refused read)
        _w(BOX, [e] + [x for x in box(strict=True) if x.get("cid") != ch["cid"]])
    return e


def unbox(cid):
    with JIO.locked(BOX):
        _w(BOX, [x for x in box(strict=True) if x.get("cid") != cid])


def box_to_feed(cid, cb=None):
    """a box channel -> My feeds (once a section is free), then off the box"""
    from studio import nichefeed as NFD
    e = next((x for x in box() if x.get("cid") == cid), None)
    if not e:
        raise SystemExit("that channel is not in the box")
    if len(NFD.sections()) >= NFD.MAX_SECTIONS:
        raise SystemExit(f"all {NFD.MAX_SECTIONS} feed sections are taken - remove one first")
    sec = NFD.add(e.get("url") or cid, name=e.get("niche"), kind=e.get("kind") or "long", cb=cb)
    unbox(cid)
    return sec


def _print_run(run):
    if not run:
        print("[start] no list yet - python -m studio.nichestart find"); return
    print(f"[start] {run['mode']} niches breaking out this week ({time.strftime('%Y-%m-%d %H:%M', time.localtime(run['created']))}):")
    for i, n in enumerate(run["niches"], 1):
        c = n["channels"][0]
        print(f"  {i}. {n['label']}: {c['name']} ({c['url']}) - {c['why']}\n     this week: \"{(c['video']['title'] or '')[:80]}\" "
              f"https://youtu.be/{c['video']['id']}")


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "find":
        _print_run(find("shorts" if "--shorts" in a else "long", "--more" in a))
    elif cmd == "show":
        _print_run(state().get("last"))
    elif cmd == "save":
        where, x = save(int(a[1]))
        print(f"[start] saved to My feeds as '{x['name']}'" if where == "feed" else
              f"[start] your feed sections are full - {x['name']} ({x['niche']}) went into the Saved channels box")
        try:                                    # (2026-11-30) the NEXT STEP block: one question with what to do next (studio/suggest.py)
            from studio import suggest as _SG
            _SG.emit("niche_found")
        except Exception:                       # noqa: BLE001 - a suggestion never stops this
            pass
    elif cmd == "box":
        for e in box():
            print(f"  {e['niche']}: {e['name']} {e['url']} ({e['cid']})")
        print(f"[start] {len(box())} channel(s) in the box")
    elif cmd == "unbox":
        unbox(a[1]); print("[start] removed from the box")
    elif cmd == "feed":
        s = box_to_feed(a[1]); print(f"[start] now a feed: '{s['name']}'")
    else:
        sys.exit(__doc__)
