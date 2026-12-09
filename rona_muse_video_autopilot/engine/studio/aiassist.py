# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE AI ASSISTANT TAB (BETA - ON for every member since the owner's release, 2026-11-25: studio/flags.py assistant(); no tab button:
the AI assistant card of the Reaper Intelligence tab opens it; built 2026-11-20 on the direction of the builder PC's owner, board
status/2026-11-20-autopilot-full-loop.md): one place for everything the member's Claude does for the channel.
This module is its brain - the numbers, the lessons, the proposal. The doing stays where it already is: Autopilot makes the videos,
studio/videopost.py posts them, studio/aplink.py links the channel.

  1 Your channel (/assistant/channel): the channel summed up in plain words (the week's views from the tracker's snapshots, the
    subscribers, the Studio export's watch hours and subscribers, each recent upload against the channel's OWN median), what Claude
    proposes (Autopilot's next pick + its reason + the ONE change from the last upload), the lessons of every upload and the member's
    YouTube data (the Content export + the extra tables of studio/studiotables.py, with what each one changes).
  2 Autopilot (/autopilot, unchanged).
  3 Posting (/assistant/posting): the Post on YouTube switch, the upload queue, each ready video's thumbnail (ChatGPT first while the
    tab is on: app/static/thumbs.js) and its Post on YouTube box.

LESSONS (lessons.json in the channel's Autopilot folder): at +24 h and at +7 d after each upload, one lesson - what worked and what didn't
(autopilot.why(): the items it marks good / bad, against the niche's winners and the channel's own numbers - never generic advice) and
what Claude doubles down on (it worked: keep its format / length / day; it didn't: the one change). Written once per upload and
checkpoint (its numbers are those of that moment) by autopilot.learn() - the studio's loop, after every track - only while the tab is
on; the first time, uploads up to LESSON_MAX_AGE_D days old get their +7 d lesson. The member's Claude may rewrite one in its own
words (`lesson <video id> --cp 24h|7d ...`: "by": "claude"); the member can take one away (hidden: it stops feeding the scripts). The
double-down lines of the newest lessons and the audience line of the extra tables go into every script's brief (autopilot._brief) and
into notes.md ("## Lessons from your uploads").

THE PICK (real-channel test 2026-11-20; the builder PC's owner: "you shouldn't ask me for a video, you are the one that is analysing ...
you shouldn't be guessing, you are the assistant"): the channel's OWN hits are the yardstick, not the niche's format. Its hits
(own_winners: OWN_WIN_X+ the usual views, OWN_MIN_HITS of them at least, once OWN_MIN_ROWS uploads are measured) decide: the niche's
idea is proposed only when it
looks like one of them (fit(): their subject words or title family) and is a niche winner itself; else the card says "a video like
your best ones" and the member's Claude finds that story (the autopilot-link skill's "Find my next video": `winners` here, its demand on
YouTube, both channels' lists, the facts), tells the member the one pick with its numbers and - with their yes - adds it
with `python -m studio.autopilot idea "<subject>" --why "<the numbers>"` - it is proposed and queued like any idea (queued first: in
tracker-only or a paused Autopilot that starts a video, so never without that yes). The lessons and the one change point at the
channel's own hits the same way. One pick, said with its numbers - never a list for the member to choose from. A young channel (no
hits yet) follows the niche's winners as before.

  python -m studio.aiassist status                     on / off, the data in, what is DUE for the member's Claude
  python -m studio.aiassist view                       the Your channel page as text (summary, proposal, lessons, data)
  python -m studio.aiassist import <file.zip | .csv>   one YouTube Studio export: the Content table (= autopilot studio) or another table
  python -m studio.aiassist import --latest [--dir <folder>]   every Studio export saved in Downloads (or that folder) in the last 2 h
                                                       (Claude's Export clicks): the newest file of each table - a file over 20 MB,
                                                       locked or broken is skipped, never the end of the scan
  python -m studio.aiassist forget <table>             remove one table (traffic, geo, age, gender, device, subscribed, returning)
  python -m studio.aiassist lessons                    every lesson, newest upload first
  python -m studio.aiassist lesson <video id> [--cp 24h|7d] [--worked "..."] [--didnt "..."] [--double "..."]
                                                       Claude's own lesson for that upload (" | " between two lines of one part)
  python -m studio.aiassist hide <video id> [--cp 24h|7d] [--undo]   take a lesson away (the page's x) / bring it back
  python -m studio.aiassist winners                    the channel's own hits (the pick's yardstick) with their Studio numbers, the
                                                       words they share, its flops, and whether a niche idea looks like them
  --channel <cid|@handle> = that tracked channel (default: the Autopilot channel)

Data: tables.json, lessons.json, history.json (the subscriber count once a day) in the channel's Autopilot folder (library/autopilot,
git-ignored, this PC only). Nothing leaves this PC; the studio never logs in anywhere for this.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, sys, time
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import autopilot as AP, jsonio as JIO, studiotables as STB  # noqa: E402

DAY = 86400.0
CPS = (("24h", 1.0), ("7d", 7.0))      # the two checkpoints of a lesson: age in days
LESSON_MAX_AGE_D = 60                  # the first time: +7 d lessons for uploads up to this old (older ones are history)
RECENT = 6                             # recent uploads in the summary
BRIEF_LESSONS = 3                      # the double-down lines of the newest lessons in every script's brief
MD_LESSONS = 6                         # lessons in notes.md
TABLES_ASKED = ("traffic", "geo", "age", "gender", "device", "subscribed")     # what the skill's "Read my Studio numbers" exports
BAD_ORDER = ("clicks", "retention", "reach", "topic", "title", "length", "timing")   # the one change: the first of these that went wrong
OWN_WIN_X = 3.0                        # an upload at 3x+ the channel's usual views = one of its own hits (the pick's yardstick)
OWN_MIN_ROWS = 5                       # measured uploads before the channel's own hits outrank the niche's ideas
OWN_N = 3                              # the hits the page and the brief name
OWN_MIN_HITS = 2                       # one hit alone is luck, not a pattern: the yardstick needs two
FIT_MIN = 0.2                          # how much the niche's idea must look like one of those hits (AP.similar; the same title family)
STALE_D = 2.0                          # days: an upload whose newest views check is older than the tracker's last read by this much is
#                                        one the tracker no longer reads (the week's views leave it out instead of calling them unknown)


def on():
    """the AI assistant is on for this PC (studio/flags.py assistant(): ON for every member since the owner's release, 2026-11-25,
    opened from the Reaper Intelligence tab's AI assistant card; RONA_ASSISTANT=0 turns it off on one PC)"""
    from studio.flags import assistant
    return assistant()


def _f(name):
    return AP._cf(name)                                # the channel's own Autopilot folder (autopilot.on_channel)


def _read(name, strict=False):
    return AP._j(_f(name), {}, strict=strict) or {}


def _verdict(x):
    return ("too early" if x is None else "outlier" if x >= AP.OUTLIER_X else "worked" if x >= AP.WIN_X
            else "flopped" if x < AP.FLOP_X else "normal")


def _wday(ts):
    """0 = Monday ... 6 = Sunday (the page names the day in the member's language)"""
    return time.localtime(ts).tm_wday if ts else None


# ------------------------------------------------------------------ the extra YouTube Studio tables
def tables():
    return _read("tables.json")


def import_table(data, name=""):
    """one YouTube Studio export -> the Content table (autopilot.import_studio -> studio.json, then learn) or another table
    (tables.json, the newest export of each table wins) -> {kind, note | rows, period}. SystemExit = not a Studio export."""
    try:
        res = STB.parse(data, name)
    except STB.NotThisTable:
        r = AP.import_studio(data, name)
        try:
            AP.learn()
        except Exception:                              # noqa: BLE001 - the numbers are in; the notes follow at the next track
            pass
        return {"kind": "content", "note": r.get("note"), "matched": r.get("matched"), "period": r.get("period")}
    p = _f("tables.json")
    with JIO.locked(p):
        t = AP._j(p, {}, strict=True) or {}
        t[res["kind"]] = {"rows": res["rows"][:60], "period": res.get("period"), "source": name or res["source"], "imported": time.time()}
        AP._w(p, t)
    return {"kind": res["kind"], "rows": len(res["rows"]), "period": res.get("period")}


def _kind_of_file(p):
    try:
        return STB.parse(p, os.path.basename(p))["kind"]
    except STB.NotThisTable:
        from studio import studiocsv
        studiocsv.parse(p, os.path.basename(p))        # SystemExit: a ZIP with a Content-like header that is no Studio export
        return "content"


def import_latest(folder=None, hours=None):
    """every YouTube Studio export Claude's Export clicks just saved (the Downloads folder, changed in the last 2 h): the newest file of
    each table -> [{kind, file, ...}]; SystemExit with what to do when there is none"""
    d = folder or os.path.join(os.path.expanduser("~"), "Downloads")
    hours = AP.STUDIO_LATEST_H if hours is None else hours
    done, seen, errs = [], set(), []
    for p in AP.latest_files(d, hours):                # (newest first; a file too big to be an export is never read - 2026-11-22)
        try:
            k = _kind_of_file(p)
        except (Exception, SystemExit):                # noqa: BLE001 - another download (not a Studio export, a locked, broken or
            continue                                   # encrypted file): skipped - one bad file never ends the scan
        if k in seen:
            continue                                   # an older export of a table already read
        try:
            r = import_table(p, os.path.basename(p))
        except (Exception, SystemExit) as e:           # noqa: BLE001 - said, and the next file goes on
            errs.append(f"{os.path.basename(p)}: {e}")
            continue
        seen.add(r["kind"])
        done.append(dict(r, file=os.path.basename(p)))
    if not done:
        raise SystemExit(((errs[0] + " | ") if errs else "") + f"No YouTube Studio export saved in {d} in the last {hours} h. In "
                         "YouTube Studio: Analytics -> Advanced mode -> the table (Content, Traffic source, Geography, Viewer age, Viewer "
                         "gender, Device type, Subscription status) -> Export current view -> Comma-separated values (.csv), then run "
                         "this again.")
    return done


def forget_table(kind):
    if kind == "content":
        AP.forget_studio()
        return
    if kind not in STB.KINDS:
        raise ValueError("bad_table")
    p = _f("tables.json")
    with JIO.locked(p):
        t = AP._j(p, {}, strict=True) or {}
        if t.pop(kind, None) is not None:
            AP._w(p, t)


def insights(tb=None):
    """what each extra table changes -> [{code, ...params}] (the page's words: assist.ins.<code>; the brief's: _ins_en)"""
    tb = tables() if tb is None else tb
    out = []
    t = tb.get("traffic")
    if t:
        s = STB.share(t, "search")
        bs = round((STB.share(t, "browse") or 0) + (STB.share(t, "suggested") or 0), 1)
        if s is not None and s >= 30:
            out.append({"code": "search", "share": s})
        elif bs >= 50:
            out.append({"code": "browse", "share": bs})
        sh = STB.share(t, "shorts")
        if sh is not None and sh >= 25:
            out.append({"code": "shorts_feed", "share": sh})
    d = tb.get("device")
    if d:
        tv = STB.share(d, "tv", "watch_share")
        tv = tv if tv is not None else STB.share(d, "tv")
        mob = STB.share(d, "mobile", "watch_share")
        mob = mob if mob is not None else STB.share(d, "mobile")
        if tv is not None and tv >= 20:
            out.append({"code": "tv", "share": tv})
        elif mob is not None and mob >= 60:
            out.append({"code": "mobile", "share": mob})
    g = tb.get("geo")
    if g and g.get("rows"):
        r0 = g["rows"][0]
        if r0.get("share") is not None:
            out.append({"code": "geo", "country": r0["label"], "share": r0["share"]})
    a = tb.get("age")
    if a and a.get("rows"):
        best = max(a["rows"], key=lambda r: r.get("share") or r.get("watch_share") or 0)
        if best.get("key") and (best.get("share") or best.get("watch_share")):
            out.append({"code": "age", "group": best["key"], "share": best.get("share") or best.get("watch_share")})
    gd = tb.get("gender")
    if gd:
        m, f = STB.share(gd, "male"), STB.share(gd, "female")
        if m is not None and m >= 65:
            out.append({"code": "men", "share": m})
        elif f is not None and f >= 65:
            out.append({"code": "women", "share": f})
    su = tb.get("subscribed")
    if su:
        y = STB.share(su, "yes")
        if y is not None and y < 15:
            out.append({"code": "subs_few", "share": y})
        elif y is not None and y >= 40:
            out.append({"code": "subs_many", "share": y})
    rt = tb.get("returning")
    if rt:
        r = STB.share(rt, "returning")
        if r is not None and r >= 40:
            out.append({"code": "fans", "share": r})
    for i in out:                                      # one decimal (Studio's "(%)" columns carry two decimals)
        if isinstance(i.get("share"), (int, float)):
            i["share"] = round(i["share"], 1)
    return out


def _ins_en(i):
    """one insight in the brief's English (every script reads it)"""
    c, s = i["code"], i.get("share")
    return {"search": f"YouTube search brings {s} % of the views: say the subject's name and the question early, in the title and the first line",
            "browse": f"Browse + suggested bring {s} % of the views: the thumbnail and the first 30 seconds decide the reach (curiosity over keywords)",
            "shorts_feed": f"the Shorts feed brings {s} % of the views",
            "tv": f"{s} % of the watch time is on a TV: say the subscribe ask for a TV viewer (search the channel's name, no 'tap the button'), big words on screen",
            "mobile": f"{s} % of the watch time is on phones: 3 big words on the thumbnail at most",
            "geo": f"most views come from {i.get('country')} ({s} %)",
            "age": f"the biggest age group is {i.get('group')} ({s} %): references and pace for them",
            "men": f"{s} % of the viewers are men", "women": f"{s} % of the viewers are women",
            "subs_few": f"only {s} % of the views come from subscribers: one early subscribe ask with a reason (the series, the next video)",
            "subs_many": f"subscribers bring {s} % of the views: series and follow-ups work here",
            "fans": f"{s} % returning viewers: series beat one-offs here"}.get(c, "")


# ------------------------------------------------------------------ the subscribers, once a day
def _record_subs(tr, st):
    subs = tr.get("subs")
    if subs is None:
        subs = (st.get("channel") or {}).get("subs")
    if not isinstance(subs, (int, float)) or subs < 0:
        return
    p = _f("history.json")
    with JIO.locked(p):
        h = AP._j(p, {}, strict=True) or {}
        rows = h.get("subs") or []
        day = AP._today()
        if rows and rows[-1][0] == day:
            if rows[-1][1] == subs:
                return
            rows[-1] = [day, subs]
        else:
            rows.append([day, subs])
        h["subs"] = rows[-120:]
        AP._w(p, h)


def subs_week(now_subs=None):
    """subscribers gained in the last 7 days (history.json: a row 6-9 days old) -> int | None (a week of history first)"""
    rows = _read("history.json").get("subs") or []
    if not rows:
        return None
    cur = rows[-1][1] if now_subs is None else now_subs
    now = time.time()
    for day, n in reversed(rows):
        try:
            age = (now - time.mktime(time.strptime(day, "%Y-%m-%d"))) / DAY
        except (ValueError, OverflowError):
            continue
        if 6 <= age <= 9:
            return int(cur - n)
        if age > 9:
            break
    return None


# ------------------------------------------------------------------ the channel summed up
def _same_kind(rep, short):
    return [r for r in rep.get("rows") or [] if bool(r.get("short")) == short]


def summary(st, rep, tr, sd):
    """the channel summed up -> {name, subs, subs_7d, uploads, uploads_7d, views_7d, views_7d_about, as_of, median, median_short,
    watch_h, subs_studio, period, ctr, pct, recent: [...]}"""
    ch = st.get("channel") or {}
    now = tr.get("fetched") or time.time()
    v7, about, seen, gap = 0, False, 0, 0             # gap: an older upload with no views check around a week ago (the checks were
    for v in (tr.get("videos") or {}).values():       # off) - the week's views are then unknown, never a sum of the newest ones only
        sn = sorted(v.get("snaps") or [])
        if not sn:
            continue
        cur = sn[-1][1]
        pub = AP._pub(v)
        if pub and now - pub <= 7 * DAY:
            v7 += cur
            seen += 1
            continue
        if sn[-1][0] < now - STALE_D * DAY:            # an upload the tracker no longer reads (past the newest 50 / 48 of its tab, or
            continue                                   # deleted, private or unlisted): its snapshots stopped - never a gap (2026-11-22
        #                                                review: setup seeds 60, so on any bigger channel the tile stayed "unknown" for good)
        old, exact = AP.views_at(sn, now - 7 * DAY, 2 * DAY)
        if old is None:
            gap += 1
            continue
        v7 += max(0, cur - old)
        seen += 1
        about = about or not exact
    rows = rep.get("rows") or []
    subs = tr.get("subs") if tr.get("subs") is not None else ch.get("subs")
    vids = sd.get("videos") or {}
    wh = [r.get("watch_h") for r in vids.values() if r.get("watch_h") is not None]
    ss = [r.get("subs") for r in vids.values() if r.get("subs") is not None]
    sst = {k: AP.studio_stats(sd, tr, k) for k in (False, True)} if vids else {}
    recent = []
    for r in rows[:RECENT]:
        k = bool(r.get("short"))
        rec = vids.get(r["id"]) or {}
        pct = rec.get("pct")
        if pct is None and rec.get("avd") and (rec.get("dur") or r.get("dur")):
            pct = round(100 * rec["avd"] / (rec.get("dur") or r.get("dur")), 1)
        ref = AP._pct_ref(dict(rec, dur=rec.get("dur") or r.get("dur")), sd, tr, k)[0] if rec else None
        recent.append({"id": r["id"], "title": r.get("title"), "age_d": r.get("age_d"), "views": r.get("views"), "x": r.get("perf"),
                       "verdict": r.get("verdict"), "short": k, "ctr": rec.get("ctr"), "impressions": rec.get("impressions"),
                       "ctr_ref": (sst.get(k) or {}).get("ctr") if (sst.get(k) or {}).get("n_ctr", 0) >= 3 else None,
                       "pct": pct, "pct_ref": ref, "stayed": rec.get("stayed"), "stayed_ref": (sst.get(k) or {}).get("stayed")})
    return {"name": ch.get("name") or "", "link": ch.get("link") or "", "subs": subs, "subs_7d": subs_week(subs),
            "uploads": len(rows), "uploads_7d": sum(1 for r in rows if r.get("age_d") is not None and r["age_d"] <= 7),
            "views_7d": v7 if seen and not gap else None, "views_7d_about": about, "views_7d_gap": gap, "as_of": tr.get("fetched"),
            "median": rep.get("median"), "median_short": rep.get("median_short"),
            "watch_h": round(sum(wh), 1) if wh else None, "subs_studio": int(sum(ss)) if ss else None, "period": sd.get("period"),
            "studio_at": sd.get("imported"),
            "ctr": (sst.get(False) or {}).get("ctr"), "pct": (sst.get(False) or {}).get("pct"), "recent": recent}


# ------------------------------------------------------------------ what Claude proposes
def _why_of(r, rep, ws, sd, tr):
    k = bool(r.get("short"))
    sst = AP.studio_stats(sd, tr, k) if (sd.get("videos") or {}) else None
    run = AP.run_get(r["autopilot"]) if r.get("autopilot") else None
    return AP.why(r, rep, ws or [], AP._winner_stats(ws or []), run, sd, sst)


def own_winners(rep, short=False, n=OWN_N):
    """the channel's own hits, biggest first -> [{id, title, x, family}] - [] while fewer than OWN_MIN_ROWS uploads are measured or
    fewer than OWN_MIN_HITS of them are hits"""
    rows = [r for r in _same_kind(rep, short) if r.get("perf") is not None]
    if len(rows) < OWN_MIN_ROWS:
        return []
    top = sorted((r for r in rows if r["perf"] >= OWN_WIN_X), key=lambda r: -r["perf"])[:n]
    if len(top) < OWN_MIN_HITS:
        return []
    return [{"id": r["id"], "title": r.get("title") or "", "x": round(r["perf"], 1), "family": AP.family(r.get("title") or "")}
            for r in top]


def fit(subject, wins):
    """0-1: how much an idea looks like one of the channel's own hits (their subject words, AP.similar; the same title family counts
    FIT_MIN) - None without hits"""
    if not wins:
        return None
    s = max(AP.similar(subject or "", w["title"]) for w in wins)
    f = AP.family(subject or "")
    if f and any(w.get("family") == f for w in wins):
        s = max(s, FIT_MIN)
    return round(s, 2)


def _best_other(wins, vid):
    """the channel's best hit other than this upload (what a lesson / the one change points at) or None"""
    return next((w for w in wins or [] if w["id"] != vid), None)


def one_change(rep, ws, sd, tr, short=False, rows_why=None, wins=None):
    """the ONE thing Claude changes (or keeps) after the newest measured upload of the kind Autopilot makes -> {code, title, x, ...}
    (code: keep | ctr | ret | reach | topic | title | length | timing | normal) or None (no upload measured yet). With hits of the
    channel's own (wins), a subject / title / clicks change points at the best of them (like, like_x), never at the niche's format"""
    rows = [r for r in _same_kind(rep, short) if r.get("perf") is not None]
    if not rows:
        return None
    r = rows[0]
    items = (rows_why or {}).get(r["id"]) or _why_of(r, rep, ws, sd, tr)
    base = {"id": r["id"], "title": r.get("title") or "", "x": r.get("perf"), "verdict": r.get("verdict")}
    if r.get("verdict") in ("worked", "outlier"):
        return dict(base, code="keep")
    w0 = _best_other(wins, r["id"])
    if w0:
        base.update(like=w0["title"], like_x=w0["x"])
    bad = {w["k"] for w in items if w.get("good") is False}
    k = next((k for k in BAD_ORDER if k in bad), None)
    if not k:
        return dict(base, code="normal")
    rec = (sd.get("videos") or {}).get(r["id"]) or {}
    if k == "clicks":
        st_ = AP.studio_stats(sd, tr, short)
        return dict(base, code="ctr", ctr=rec.get("ctr"), ref=st_.get("ctr") if st_.get("n_ctr", 0) >= 3 else None)
    if k == "retention":
        if short:
            return dict(base, code="ret", pct=rec.get("stayed"), ref=AP.studio_stats(sd, tr, True).get("stayed"))
        d = rec.get("dur") or r.get("dur")
        pct = rec.get("pct") if rec.get("pct") is not None else (round(100 * rec["avd"] / d, 1) if d and rec.get("avd") else None)
        return dict(base, code="ret", pct=pct, ref=AP._pct_ref(dict(rec, dur=d), sd, tr, short)[0])
    if k == "length":
        own = AP._med([x["dur"] for x in _same_kind(rep, short) if (x.get("perf") or 0) >= AP.WIN_X and x.get("dur")])
        ref = own or AP._winner_stats(ws or []).get("secs")
        return dict(base, code="length", len=AP._mmss(r.get("dur")) if r.get("dur") else "", ref=AP._mmss(ref) if ref else "")
    if k == "title":
        fams = AP._winner_stats(ws or []).get("families") or []
        return dict(base, code="title", fam=fams[0][0] if fams else "")
    if k == "timing":
        days = {}
        for x in _same_kind(rep, short):
            if x.get("ts") and x.get("perf") is not None:
                days.setdefault(_wday(x["ts"]), []).append(x["perf"])
        best = max(((d, AP._med(v)) for d, v in days.items() if len(v) >= 2), key=lambda kv: kv[1], default=None)
        return dict(base, code="timing", day=best[0] if best else None)
    return dict(base, code=k)                          # reach / topic


def proposal(st, rep, sd, tr, ws):
    """Autopilot's next pick with its reason (the Next video card's) + the one change -> {next, like, change, can_make, mode}.
    The channel's own hits are the yardstick (own_winners, fit): the member's own pick and Claude's researched one (kind "claude")
    always stand; the niche's idea only when it looks like one of the hits and is a niche winner itself (OUTLIER_X+ its feed) - else
    next = None and like = {wins, passed}: "a story like your best ones", which the member's Claude finds (the skill's "Find my next
    video"). A channel without hits of its own: the niche's pick as before."""
    short = st.get("kind") == "shorts"
    try:
        ids = AP.ideas(200, rep, ws) if st.get("channel") else []
    except Exception:                                  # noqa: BLE001 - no feeds yet: the page says so
        ids = []
    nt = AP.notes()
    wins = own_winners(rep, short) if st.get("channel") else []
    pick = AP.next_pick(st, ids, rep, sd, nt) if ids else None
    like = None
    if pick and not pick["picked"] and wins:
        i0 = next((x for x in ids if x["key"] == pick["key"]), {})
        if i0.get("kind") != "claude" and (fit(pick["subject"], wins) or 0) < FIT_MIN:
            good = [x for x in ids if x.get("kind") == "claude"
                    or (fit(x["subject"], wins) or 0) >= FIT_MIN and (x.get("xn") or 0) >= AP.OUTLIER_X]
            pick = AP.next_pick(st, good, rep, sd, nt) if good else None
            if not pick:
                like = {"wins": wins, "passed": i0.get("subject") or ""}
    elif not ids and wins:
        like = {"wins": wins, "passed": ""}
    nxt = None
    if pick:
        i = next((x for x in ids if x["key"] == pick["key"]), {})
        nxt = {"key": pick["key"], "subject": pick["subject"], "picked": pick["picked"], "why": pick["why"], "angle": pick.get("angle"),
               "ref": i.get("ref"), "ref_channel": i.get("ref_channel"), "xn": i.get("xn"), "kind": i.get("kind"),
               "fit": fit(pick["subject"], wins)}
        if i.get("kind") == "claude":                  # Claude's own pick: its reason is the numbers Claude gave with it
            nxt["why"] = {"kind": "claude", "text": (i.get("why") or [""])[0]}
    return {"next": nxt, "like": like, "change": one_change(rep, ws, sd, tr, short, wins=wins), "can_make": AP.can_make(st),
            "mode": AP.mode(st)}


# ------------------------------------------------------------------ lessons: what worked, what didn't, what Claude doubles down on
def _double(r, items, x, verdict, wins=None):
    """the double-down line of a lesson (English: it goes into the scripts' brief as it is). With hits of the channel's own (wins), a
    lesson points at them - never at the niche's format (real test 2026-11-20: one of the channel's own hits was told "the title format
    the niche's winners use", the niche's winners being another channel's "Top 10" lists)"""
    good = {w["k"] for w in items if w.get("good") is True}
    bad = [w["k"] for w in items if w.get("good") is False]
    fam = AP.family(r.get("title") or "")
    if verdict in ("worked", "outlier"):
        bits = ["more videos like this one"] if x is not None and x >= OWN_WIN_X else []
        if fam:
            bits.append(f'"{fam}" titles')
        if "clicks" in good:
            bits.append("this title + thumbnail style")
        if "retention" in good:
            bits.append("this kind of opening")
        if "length" in good and r.get("dur"):
            bits.append(f"about {AP._mmss(r['dur'])} long")
        if "topic" in good:
            bits.append("subjects the niche already proves")
        if "timing" in good and r.get("ts"):
            bits.append(time.strftime("%A", time.localtime(r["ts"])) + " uploads")
        return ("Double down: " + (", ".join(bits) if bits else "the same subject family and format")
                + (f" - it got {x:.1f}x the usual views." if x is not None else "."))
    k = next((k for k in BAD_ORDER if k in bad), None)
    w0 = _best_other(wins, r.get("id"))
    if w0:
        like = f"\"{w0['title'][:60]}\", {w0['x']:.0f}x"
        own = {"clicks": f"a title and thumbnail like your best video's ({like})",
               "reach": f"a subject like your best videos ({like})",
               "topic": f"a subject like your best videos ({like})",
               "title": f"the title shape of your best video ({like})"}.get(k)
        if own:
            return "Next time: " + own + "."
    fix = {"clicks": "a clearer title and thumbnail in the niche's winning format",
           "retention": "the title's promise in the first 15 seconds",
           "reach": "a subject the niche already proves (YouTube showed this one to few people)",
           "topic": "a subject from the niche's winners (My feeds)",
           "title": "the title format the niche's winners use",
           "length": "the length of the channel's hits",
           "timing": "the channel's best publish day"}.get(k)
    if fix:
        return "Next time: " + fix + "."
    return "Keep going: nothing stood out - the next pick follows " + ("your best videos." if w0 else "the niche's winners.")


def _lesson(r, cp, items, x, verdict, wins=None):
    worked = [w["text"] for w in items if w.get("good") is True][:3]
    didnt = [w["text"] for w in items if w.get("good") is False][:3]
    views = (r.get("v24") if cp == "24h" else r.get("v7"))
    views = views if views is not None else r.get("views")
    return {"vid": r["id"], "cp": cp, "title": r.get("title") or "", "ts": r.get("ts"), "short": bool(r.get("short")), "at": time.time(),
            "age_d": r.get("age_d"), "views": views, "x": x, "verdict": verdict, "worked": worked, "didnt": didnt,
            "double": _double(r, items, x, verdict, wins), "by": "auto"}


def update(rep=None):
    """the lessons due now (+24 h, +7 d) + today's subscriber count -> how many lessons were written. autopilot.learn() calls it after
    every track while the tab is on; nothing at all while it is off."""
    if not on():
        return 0
    st = AP.state()
    if isinstance(st, AP._Unread) or not st.get("channel"):
        return 0
    rep = rep or AP.report()
    tr = AP.track_data()
    try:
        _record_subs(tr, st)
    except Exception:                                  # noqa: BLE001 - a busy file: tomorrow's row
        pass
    cid = (st.get("channel") or {}).get("cid")
    sd = AP.studio_data()
    p = _f("lessons.json")
    new, wsk, own = 0, {}, {}
    with JIO.locked(p):
        L = AP._j(p, {}, strict=True) or {}
        items = L.get("items") or {}
        for r in rep.get("rows") or []:
            age = r.get("age_d")
            if age is None or age > LESSON_MAX_AGE_D:
                continue
            for cp, days in CPS:
                key = f"{r['id']}|{cp}"
                if key in items or age < days or (cp == "24h" and age >= 7):
                    continue                           # past the 7-day mark: only its +7 d lesson
                if cp == "24h":
                    x = r.get("x24") if r.get("x24") is not None else (r.get("vs_normal") if age <= 2 else None)
                    if x is None:
                        continue                       # not measured around +24 h (the views checks were off then): no lesson -
                else:                                  # never one made up; its +7 d one comes (real test 2026-11-20)
                    x = r.get("perf")
                    if x is None:
                        continue
                k = bool(r.get("short"))
                if k not in wsk:
                    try:
                        wsk[k] = AP.niche_winners(cid, short=k)
                    except Exception:                  # noqa: BLE001 - no feeds: the channel's own numbers only
                        wsk[k] = []
                    own[k] = own_winners(rep, k)
                items[key] = _lesson(r, cp, _why_of(r, rep, wsk[k], sd, tr), x, _verdict(x), own[k])
                new += 1
        if new:
            L.update(v=1, items=items)
            AP._w(p, L)
    return new


def lessons(hidden=False):
    """the lessons, the newest upload first (its +7 d lesson above its +24 h one) -> [{key, vid, cp, title, x, verdict, worked, didnt,
    double, by, hidden?}]"""
    items = _read("lessons.json").get("items") or {}
    out = [dict(v, key=k) for k, v in items.items() if hidden or not v.get("hidden")]
    out.sort(key=lambda v: (-(v.get("ts") or v.get("at") or 0), v.get("cp") != "7d"))
    return out


def _split(s):
    if s is None:
        return None
    return [x.strip() for x in re.split(r"\s*\|\s*|\n", str(s)) if x.strip()][:4]


def set_lesson(vid, cp="7d", worked=None, didnt=None, double=None):
    """Claude's own words for one upload's lesson (the parts not given stay) -> the lesson"""
    if cp not in dict(CPS):
        raise ValueError("bad_cp")
    if not re.fullmatch(r"[\w-]{11}", vid or ""):
        raise ValueError("bad_video")
    p = _f("lessons.json")
    with JIO.locked(p):
        L = AP._j(p, {}, strict=True) or {}
        items = L.get("items") or {}
        key = f"{vid}|{cp}"
        cur = items.get(key)
        if not cur:
            v = (AP.track_data().get("videos") or {}).get(vid)
            if not v:
                raise ValueError("unknown_video")
            cur = {"vid": vid, "cp": cp, "title": v.get("title") or "", "ts": AP._pub(v), "short": AP._is_short(v), "at": time.time(),
                   "worked": [], "didnt": [], "double": "", "x": None, "verdict": "too early"}
        w, d = _split(worked), _split(didnt)
        if w is not None:
            cur["worked"] = w
        if d is not None:
            cur["didnt"] = d
        if double is not None and str(double).strip():
            cur["double"] = str(double).strip()[:300]
        cur.update(by="claude", by_at=time.time())
        cur.pop("hidden", None)
        items[key] = cur
        L.update(v=1, items=items)
        AP._w(p, L)
    return cur


def hide(vid, cp="7d", undo=False):
    p = _f("lessons.json")
    with JIO.locked(p):
        L = AP._j(p, {}, strict=True) or {}
        items = L.get("items") or {}
        cur = items.get(f"{vid}|{cp}")
        if not cur:
            raise ValueError("unknown_lesson")
        if undo:
            cur.pop("hidden", None)
        else:
            cur["hidden"] = True
        AP._w(p, L)
    return cur


DUE_MAX = 4                            # the newest lessons the member's Claude is asked to put in its own words (never a backlog)


def due():
    """the newest lessons the member's Claude has not put in its own words yet (at most DUE_MAX: the first time the tab is on, the
    older uploads' lessons stay the measured ones)"""
    return [v for v in lessons()[:DUE_MAX] if v.get("by") != "claude"]


_INS_BRIEF = {"search": "search brings {s}%: say the subject's name early", "browse": "browse + suggested bring {s}%: the thumbnail and "
              "the first 30 s decide the reach", "shorts_feed": "the Shorts feed brings {s}%", "tv": "{s}% of the watch time is on a TV: "
              "the subscribe ask for a TV viewer (search the channel's name), big words", "mobile": "{s}% on phones: 3 big thumbnail words "
              "at most", "geo": "most views from {country}", "age": "mostly {group} year-olds", "men": "{s}% men", "women": "{s}% women",
              "subs_few": "only {s}% of the views from subscribers: one early subscribe ask with a reason", "subs_many": "subscribers "
              "bring {s}%: series and follow-ups", "fans": "{s}% returning viewers: series beat one-offs"}


def brief_lines():
    """the scripts' brief (autopilot._brief, which keeps 520 characters of it): what the newest lessons keep or change + the audience.
    "" while the tab is off"""
    if not on():
        return ""
    out = []
    try:                                               # the channel's own hits first: the next video is made in their mould
        st = AP.state()
        wins = own_winners(AP.report(), st.get("kind") == "shorts") if not isinstance(st, AP._Unread) and st.get("channel") else []
    except Exception:                                  # noqa: BLE001 - the brief works without them
        wins = []
    if wins:
        out.append("This channel's own hits (make the next one in their mould): "
                   + ", ".join(f"\"{w['title'][:55]}\" ({w['x']:.0f}x)" for w in wins))
    ls = [v for v in lessons() if v.get("double")][:BRIEF_LESSONS - 1]
    if ls:
        out.append("Lessons from the newest uploads: " + " | ".join(v["double"][:130] for v in ls))
    ins = [_INS_BRIEF[i["code"]].format(s=i.get("share"), country=i.get("country"), group=i.get("group")) for i in insights()
           if i["code"] in _INS_BRIEF]
    if ins:
        out.append("Audience (the member's YouTube Studio): " + "; ".join(ins[:3]))
    return ". ".join(out) + ("." if out else "")


def md_lines():
    """notes.md's "## Lessons from your uploads" part (autopilot._write_md) - [] while the tab is off or there is none"""
    if not on():
        return []
    ls = lessons()[:MD_LESSONS]
    ins = [s for s in (_ins_en(i) for i in insights()) if s]
    if not ls and not ins:
        return []
    L = ["", "## Lessons from your uploads (the AI assistant - written at +24 h and +7 d)"]
    for v in ls:
        L.append(f"- \"{(v.get('title') or '')[:70]}\" at +{v['cp']}" + (f" ({v['x']:.1f}x)" if v.get("x") is not None else "")
                 + f": {v.get('double') or ''}" + (" [Claude]" if v.get("by") == "claude" else ""))
    for s in ins[:4]:
        L.append(f"- Audience: {s}")
    return L


# ------------------------------------------------------------------ the member's YouTube data
def data_status(sd=None, tb=None):
    from studio import videopost as VP
    sd = AP.studio_data() if sd is None else sd
    tb = tables() if tb is None else tb
    a = VP.answers()
    content = ({"imported": sd.get("imported"), "n": len(sd.get("videos") or {}), "period": sd.get("period"), "source": sd.get("source")}
               if sd.get("videos") else None)
    tl = {k: {"imported": v.get("imported"), "period": v.get("period"), "rows": len(v.get("rows") or []), "source": v.get("source")}
          for k, v in tb.items() if k in STB.KINDS}
    last = max([(content or {}).get("imported") or 0] + [v.get("imported") or 0 for v in tl.values()])
    return {"content": content, "tables": tl, "missing": [k for k in TABLES_ASKED if k not in tl], "read": bool(a.get("read")),
            "due": bool(a.get("read")) and (not last or time.time() - last >= AP.STUDIO_EVERY), "last": last or None,
            "browser": a.get("browser") or "", "profile": a.get("profile") or ""}


# ------------------------------------------------------------------ the pages
def view():
    """the Your channel page -> {on, channel, link_stage, mode, summary, proposal, lessons, hidden, data, insights, due}; None = the
    settings were being rewritten at that instant (the page keeps what it shows and asks again)"""
    st = AP.state()
    if isinstance(st, AP._Unread):
        return None
    try:
        from studio import aplink
        stage = aplink.stage(None, st)
    except Exception:                                  # noqa: BLE001 - the page works without the link card
        stage = None
    out = {"on": on(), "channel": bool(st.get("channel")), "link_stage": stage, "now": time.time()}
    if not st.get("channel"):
        return dict(out, data=data_status(), insights=insights())
    rep = AP.report()
    try:
        update(rep)
    except Exception:                                  # noqa: BLE001 - a busy file: the loop writes them at its next track
        pass
    tr, sd = AP.track_data(), AP.studio_data()
    short = st.get("kind") == "shorts"
    try:
        ws = AP.niche_winners((st.get("channel") or {}).get("cid"), short=short)
    except Exception:                                  # noqa: BLE001
        ws = []
    ls = lessons(hidden=True)
    return dict(out, mode=AP.mode(st), kind=st.get("kind") or "long", summary=summary(st, rep, tr, sd),
                proposal=proposal(st, rep, sd, tr, ws), lessons=[v for v in ls if not v.get("hidden")][:24],
                hidden=sum(1 for v in ls if v.get("hidden")), data=data_status(sd), insights=insights(), due=len(due()))


def _waiting():
    """the upload queue, read only (studio/videopost.py queue() without its Autopilot step: a page never puts a video on it). A yes
    the member's Autopilot upload setting gave (by "autopilot") is listed only while it still counts - videopost._auto_yes, the
    re-check queue() and plan() make (2026-11-23: one from before the setting last went on, for another channel, or with the setting
    off was listed as waiting while plan() refused it); read once, never written (an older answers file without auto_at counts
    from now, as its first queue() writes it)"""
    from studio import videopost as VP
    out = []
    a = VP.answers()
    since = (a["auto_at"] if VP._num(a.get("auto_at")) else time.time()) if a["auto"] else None
    ch = VP._ap_channel() if a["auto"] else (None, None)
    try:
        slugs = sorted(os.listdir(VP.PROJ))
    except OSError:
        slugs = []
    for s in slugs:
        p = VP._post_json(s)
        pj = VP._j(p, {}) if os.path.isfile(p) else {}
        for f, e in (pj.items() if isinstance(pj, dict) else []):
            w = e.get("want") if isinstance(e, dict) else None
            if isinstance(w, dict) and not e.get("link"):
                rel = f"{s}/out/{f}"
                r = VP.run_of(rel) or {}
                if r.get("posted"):                    # Autopilot has it as posted: listed under "posted", never waiting (the
                    continue                            # console's queue holds it with `done <video> --link` to sync post.json)
                if w.get("by") == "autopilot" and not VP._auto_yes(w, r, a, since, ch):
                    continue                            # (the setting's yes no longer covers it: the console's queue asks the member)
                out.append({"video": rel, "title": VP.kit_for(rel)[0].get("title") or f, "by": w.get("by"), "at": w.get("at"),
                            "slot": w.get("slot"), "there": bool(VP.rel_ok(rel))})
    out.sort(key=lambda x: x.get("at") or 0)
    return out


def posting():
    """the Posting page -> {answers (+ missing), posting_time, waiting, ready, posted, channel, mode}"""
    from studio import videopost as VP
    st = AP.state()
    if isinstance(st, AP._Unread):
        return None
    a = VP.answers()
    cid = (st.get("channel") or {}).get("cid")
    rs = [r for r in AP.runs() if not cid or AP._run_cid(r) == cid]
    tv = AP.track_data().get("videos") or {}
    ready, posted = [], []
    for r in rs:
        rel = str(r.get("video") or "").replace("\\", "/")
        if r.get("posted"):
            p = r["posted"]
            posted.append({"rid": r["id"], "title": p.get("title") or (r.get("kit") or {}).get("title") or r.get("subject"),
                           "vid": p.get("vid"), "at": (tv.get(p.get("vid")) or {}).get("ts") or p.get("at")})
            continue                                   # (YouTube's publish time when tracked: posted.at is when the tracker MATCHED
                                                       # it - a 17-day-old upload matched today said "15 hours ago", 2026-11-21)
        if r.get("stage") != "ready" or not VP.rel_ok(rel):
            continue
        m = VP.mark_of(rel)
        ready.append({"rid": r["id"], "video": rel, "title": (r.get("kit") or {}).get("title") or r.get("subject") or rel,
                      "at": r.get("ready_at") or r.get("created"), "want": bool(m.get("want")), "slot": m.get("slot"),
                      "link": m.get("link"), "nope": bool(m.get("nope"))})
    posted.sort(key=lambda x: -(x.get("at") or 0))
    return {"answers": dict(a, missing=VP.missing_answers(a)), "posting_time": VP.settings()["time"], "waiting": _waiting(),
            "ready": ready[:12], "posted": posted[:5], "channel": bool(st.get("channel")), "mode": AP.mode(st) if st.get("channel") else None,
            "now": time.time()}


# ------------------------------------------------------------------ console
def _en(key, **p):
    from studio import videopost as VP
    return VP._en(key, **p)


OFF_LINE = "AI assistant tab: off on this PC"           # (released 2026-11-25: off = turned off on this PC; 2026-11-22 review: a
#                                                         printed line never names the variable - builders: studio/flags.py's docstring)


def status_lines():
    if not on():
        return [OFF_LINE]
    out = ["AI assistant tab: ON"]
    st = AP.state()
    if isinstance(st, AP._Unread) or not st.get("channel"):
        return out + ["no channel yet: link one (\"link my channel\", the autopilot-link skill) or set up Autopilot"]
    ds = data_status()
    c = ds["content"]
    out.append("YouTube Studio data: " + (f"Content table ({c['n']} uploads" + (f", {c['period']}" if c.get("period") else "") + ")" if c else "no Content table")
               + (", " + ", ".join(sorted(ds["tables"])) if ds["tables"] else "") + (f"; missing: {', '.join(ds['missing'])}" if ds["missing"] else ""))
    if ds["due"]:
        out.append("DUE: read the Studio numbers - the autopilot-link skill's \"read my Studio numbers\" (the Content table + the "
                   "tables above), then `python -m studio.aiassist import --latest`")
    n = due()
    if n:
        out.append(f"LESSONS to put in Claude's own words: {len(n)} - `python -m studio.aiassist lessons`, then `lesson <video id> --cp "
                   "24h|7d --worked ... --didnt ... --double ...` (the autopilot-link skill's \"learn from my uploads\")")
    try:
        ws = AP.niche_winners((st.get("channel") or {}).get("cid"), short=st.get("kind") == "shorts")
        p = proposal(st, AP.report(), AP.studio_data(), AP.track_data(), ws)
    except Exception:                                  # noqa: BLE001 - status works without it
        p = {}
    if p.get("like"):
        out.append("NEXT VIDEO to find: none of the niche's ideas looks like the channel's own hits - the autopilot-link skill's \"Find "
                   "my next video\" (`python -m studio.aiassist winners`, then the one pick with its numbers + \"make it?\"; only the "
                   "member's yes adds it: `python -m studio.autopilot idea \"<subject>\" --why ...`)")
    return out


def _print_view(v):
    if v is None:
        print("Autopilot's settings were being rewritten - try again in a second.")
        return
    if not v.get("channel"):
        print("No channel yet: link one (\"link my channel\") or set up Autopilot.")
        return
    s = v["summary"]
    print(f"{s['name']}: {format(s['subs'], ',') if s.get('subs') is not None else '?'} subscribers"
          + (f" ({s['subs_7d']:+d} in 7 days)" if s.get("subs_7d") is not None else "")
          + f", {s['uploads']} uploads tracked ({s['uploads_7d']} in 7 days)"
          + (f", ~{s['views_7d']:,} views in 7 days" if s.get("views_7d") is not None else ""))
    if s.get("watch_h") is not None:
        print(f"Studio export{' (' + s['period'] + ')' if s.get('period') else ''}: {s['watch_h']:,.0f} watch hours"
              + (f", {s['subs_studio']:,} subscribers from uploads" if s.get("subs_studio") is not None else ""))
    for r in s["recent"]:
        print(f"  {r['verdict']:>9}  {(str(r['x']) + 'x') if r.get('x') is not None else '   '}  {r['title'] or r['id']}")
    p = v["proposal"]
    if p.get("next") and p["next"].get("kind") == "claude":
        print(f"Next (Claude's pick): {p['next']['subject']}  - {(p['next'].get('why') or {}).get('text') or ''}")
    elif p.get("next"):
        from studio import aplink
        print(f"Next: {p['next']['subject']}  {aplink.why_words(p['next'].get('why'))}")
    elif p.get("like"):
        lk = p["like"]
        print("Next: a story like the channel's best videos - " + ", ".join(f"\"{w['title'][:60]}\" ({w['x']}x)" for w in lk["wins"])
              + (f". None of the niche's ideas looks like them (the best one: \"{lk['passed'][:70]}\")" if lk.get("passed") else "")
              + ". FIND IT: the autopilot-link skill's \"Find my next video\" (`python -m studio.aiassist winners`), then - after the "
                "member's yes to that one pick - `python -m studio.autopilot idea \"<subject>\" --why \"<the numbers>\"`")
    ch = p.get("change")
    if ch:
        print(f"One change after \"{ch['title']}\": {ch['code']}")
    print(f"Lessons: {len(v['lessons'])} ({v['due']} not in Claude's words yet)")
    for x in v["lessons"][:6]:
        print(f"  +{x['cp']} \"{x['title'][:60]}\" {x.get('verdict')}: {x.get('double')}" + (" [Claude]" if x.get("by") == "claude" else ""))
    for i in v["insights"]:
        print("  audience: " + _ins_en(i))


def _opt(a, k, d=None):
    if k in a:
        i = a.index(k)
        v = a[i + 1] if i + 1 < len(a) else d
        del a[i:i + 2]
        return v
    return d


def main(a):
    a = list(a)
    ch = _opt(a, "--channel")
    cid = None
    if ch:
        from studio import aptrack
        c = aptrack._find(ch, AP.channels())
        if not c:
            raise SystemExit(f"no tracked channel '{ch}' - `python -m studio.autopilot channels` lists them")
        cid = c["cid"]
    cmd = a[0] if a else "status"
    with AP.on_channel(cid):
        if cmd == "status":
            print("\n".join(status_lines()))
        elif not on():
            print(OFF_LINE)
        elif cmd == "view":
            _print_view(view())
        elif cmd == "import":
            if "--latest" in a:
                for r in import_latest(folder=_opt(a, "--dir")):     # (--dir: another folder than Downloads, as `autopilot studio`)
                    print(f"{r['file']}: {r['kind']}" + (f" - {r['note']}" if r.get("note") else f", {r.get('rows')} rows"))
            elif len(a) > 1:
                r = import_table(a[1], os.path.basename(a[1]))
                print(f"{r['kind']}: " + (r.get("note") or f"{r.get('rows')} rows" + (f" ({r['period']})" if r.get("period") else "")))
            else:
                raise SystemExit("import <file.zip | .csv> | import --latest")
        elif cmd == "forget" and len(a) > 1:
            forget_table(a[1])
            print(f"removed: {a[1]}")
        elif cmd == "lessons":
            n = update()
            if n:
                print(f"({n} new)")
            for x in lessons(hidden=True):
                print(f"{x['vid']} +{x['cp']} \"{x['title'][:70]}\" {x.get('verdict')}" + (f" {x['x']:.2f}x" if x.get("x") is not None else "")
                      + (" [hidden]" if x.get("hidden") else "") + (" [Claude]" if x.get("by") == "claude" else ""))
                for w in x.get("worked") or []:
                    print(f"    + {w}")
                for w in x.get("didnt") or []:
                    print(f"    - {w}")
                print(f"    > {x.get('double')}")
        elif cmd == "lesson" and len(a) > 1:
            cp = _opt(a, "--cp", "7d")
            x = set_lesson(a[1], cp, _opt(a, "--worked"), _opt(a, "--didnt"), _opt(a, "--double"))
            print(f"saved: {x['vid']} +{x['cp']} - {x.get('double')}")
        elif cmd == "hide" and len(a) > 1:
            cp = _opt(a, "--cp", "7d")
            hide(a[1], cp, undo="--undo" in a)
            print("back" if "--undo" in a else "hidden")
        elif cmd == "winners":
            print("\n".join(winners_lines()))
        else:
            print(__doc__)


def winners_lines():
    """`winners`: what the member's Claude reads before it looks for the next story - the channel's own hits with their Studio
    numbers, the subject words they share, its flops, and whether one of the niche's ideas already looks like them"""
    st = AP.state()
    if isinstance(st, AP._Unread) or not st.get("channel"):
        return ["No channel yet: link one (\"link my channel\") or set up Autopilot."]
    short = st.get("kind") == "shorts"
    rep, sd = AP.report(), AP.studio_data()
    vids = sd.get("videos") or {}
    rows = [r for r in _same_kind(rep, short) if r.get("perf") is not None]
    wins = own_winners(rep, short, n=6)
    if not wins:
        return [f"No hits of the channel's own yet ({len(rows)} uploads measured; a hit = {OWN_WIN_X:g}x+ the usual views, from "
                f"{OWN_MIN_ROWS} uploads on): the next video follows the niche's winners (`python -m studio.autopilot ideas`)."]

    def line(r, x):
        v = vids.get(r["id"]) or {}
        return (f"  {x:>5.1f}x  {r['title'][:90]}" + (f"  | CTR {v['ctr']} %" if v.get("ctr") is not None else "")
                + (f", {v['pct']} % viewed" if v.get("pct") is not None else ""))
    out = [f"The channel's own hits ({len(rows)} uploads measured, usual {AP._fmt(rep.get('median'))} views) - the next video is a "
           "story like these:"] + [line(w, w["x"]) for w in wins]
    c = Counter(x for w in wins for x in AP.subject_words(w["title"]))
    shared = [k for k, n in c.most_common() if n >= 2][:10]
    if shared:
        out.append("  words they share: " + ", ".join(shared))
    flops = sorted((r for r in rows if r["perf"] < AP.FLOP_X), key=lambda r: r["perf"])[:4]
    if flops:
        out += ["Flopped here (not like these):"] + [line(r, r["perf"]) for r in flops]
    try:
        ws = AP.niche_winners((st.get("channel") or {}).get("cid"), short=short)
        p = proposal(st, rep, sd, AP.track_data(), ws)
    except Exception:                                  # noqa: BLE001 - the hits alone
        p = {}
    if p.get("next"):
        out.append(f"Proposed now: \"{p['next']['subject']}\"" + (" (Claude's pick)" if p["next"].get("kind") == "claude" else
                   f" - looks like the hits ({p['next'].get('fit')})" if p["next"].get("fit") is not None else ""))
    elif p.get("like"):
        out.append("None of the niche's ideas looks like these hits" + (f" (the best one: \"{p['like']['passed'][:80]}\")" if p["like"].get("passed") else "")
                   + ": find a REAL story like them - its demand on YouTube (python -m studio.nichefinder demand \"<subject>\"), not on this "
                     "channel or the niche's lists yet, enough sources for the script - then `python -m studio.autopilot idea "
                     "\"<subject>\" --why \"<the numbers>\"`. One pick, said with its numbers: never a list for the member to choose from.")
    return out


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    try:
        main(sys.argv[1:])
    except ValueError as e:
        raise SystemExit(f"refused: {e}")
