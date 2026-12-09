# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""LINK YOUR CHANNEL (BETA) - the first card on HOME (handoff 2026-11-20-autopilot-full-loop, part 2; app/static/linkchannel.js ->
app/aplink_api.py -> here). The member gives 3 things: the channel link, where the channel is signed in (Chrome / Edge with the Claude
extension, an AdsPower profile, another browser) and the posting choices (YouTube's three questions + the posting switch, shown ON;
"Link for analytics only" = posting off). Then, in that one flow:
  1. your channel - Autopilot's tracker on that channel: the SAME setup as the Autopilot page's "Track my channel only" (one read of
     the channel; its uploads are the first snapshot). A member whose Autopilot already works on that channel keeps all of it.
  2. your niche right now - My feeds: the channel gets a feed of its OWN (its refresh reads YouTube's "up next" for that niche): it
     ranks first, and the first video waits for its read - the other feeds' winners are judged against the channel's own niche, and
     another niche's video is never made (autopilot.niche_winners / _choose; while nothing can be made the card says why:
     autopilot.link_reason) -> the winners at 2x+ their channel's usual views. The member's own Claude can widen it ("link my
     channel": the Niche Finder's "Channels like <yours>", added to My feeds).
  3. your first video - Autopilot's next pick (studio.autopilot.next_pick) with ONE reason in real numbers + 3 other ideas. "Make this
     video" = Autopilot's own "Make this video" (one video, never Full Autopilot); a member with no style or voice saved picks them
     on the card (set_look - `look` changes them any time; the video in the making takes them until its render request).
The parts in the member's signed-in browser are done by the member's OWN Claude, never by this code: YouTube Studio's numbers
(read-only, when the member ticked it: the autopilot skill's "Read my Studio numbers") and the uploads (the youtube-post skill, only
with posting on). Linking itself posts nothing, changes nothing on the channel, and this module never logs in or drives a browser.
Never required: "Set it up later" = one small line on HOME (never a popup, never a reminder); the same flow is there any time.

  python -m studio.aplink show                       the card as HOME shows it: linked or not, the 3 steps, the first video + why
  python -m studio.aplink link <channel> [--browser chrome|edge|adspower|other] [--profile "<AdsPower profile>"]
                          [--kids yes|no] [--altered yes|no] [--paid yes|no] [--post on|off] [--read on|off]
                                                     link it (YouTube's questions, posting and reading: only the member's own words;
                                                     --post on needs the three answers; --post / --read on need --browser). --post
                                                     not said: a new link is refused - ask the member first (posting is never on by
                                                     itself); a re-link or a link after Unlink keeps their saved choice; --read not
                                                     said = their saved choice (off until they turn it on)
  python -m studio.aplink look --style <style id> --voice <clone:<id> | own>
                                                     the style and voice Autopilot makes the member's picks with (the card asks
                                                     when none is saved); the video in the making takes them until its render
                                                     request, its voice while no voice-over is made or being spoken (it says which)
  python -m studio.aplink make <idea key>            "Make this video" (Autopilot's own: queued, starts at the next step)
  python -m studio.aplink later                      "Set it up later" (the card becomes one small line on HOME)
  python -m studio.aplink unlink                     posting off, Studio reading off, the card back to the small line
State: <Autopilot's folder>/link.json (library/autopilot, git-ignored, this PC only) {linked, cid, link, analytics_only, read, later,
made_tracker}. The posting choices live in studio/videopost.py's answers (one file for every switch) and the channel in Autopilot's
state (one code path with the Autopilot page).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, sys, time

from studio import autopilot as AP, jsonio as JIO

# The owner's question 1 (status/2026-11-20-autopilot-full-loop.md, answered on Sunday): who sees the whole card before they link or
# press "Set it up later". "all" = every member (today's members too: one card, one click away from a small line); "new" = only members
# who never made a video (the others get the small line at once).
OFFER_TO = "all"
OTHERS = 3                                             # "Show 3 other ideas"
LINK_RX = re.compile(r"(youtube\.com|youtu\.be)/|^@[\w.\-]+$|^UC[\w-]{22}$")   # studio.autopilot._channel_link's own test


def _file():
    return os.path.join(AP.D, "link.json")


def data(strict=False):
    """link.json ({} = never linked, never skipped)"""
    d = JIO.read_json(_file(), {}, strict=strict)
    return d if isinstance(d, dict) else {}


def _edit(fn):
    """one read-modify-write of link.json (the page and the console may both write it)"""
    p = _file()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with JIO.locked(p):
        d = data(strict=True)
        fn(d)
        JIO.write_json(p, d)
    return d


def _made_videos():
    try:
        return any(os.path.isdir(os.path.join(AP.PROJ, x)) and not x.startswith((".", "_")) for x in os.listdir(AP.PROJ))
    except OSError:
        return False


def stage(d=None, st=None):
    """"linked" (the channel card) | "later" (one small line) | "offer" (the whole card: the 3 questions)"""
    d = data() if d is None else d
    st = AP.state() if st is None else st
    if d.get("linked") and st.get("channel"):
        return "linked"
    if d.get("linked") or d.get("later"):
        return "later"
    if OFFER_TO == "new" and _made_videos():
        return "later"
    return "offer"


# ------------------------------------------------------------------ link / later / unlink
def _norm(s):
    s = str(s or "").strip().lower()
    s = re.sub(r"^https?://", "", s)
    s = re.sub(r"^(www\.|m\.)", "", s)
    s = re.sub(r"[?#].*$", "", s).rstrip("/")
    return re.sub(r"/(videos|shorts|featured|streams|about|playlists|community)$", "", s)


def same_channel(link, ch):
    """is this link the channel Autopilot already has? (no YouTube read: the saved link, its id or its @handle)"""
    n = _norm(link)
    if not n or not ch:
        return False
    if n == _norm(ch.get("link")):
        return True
    cid = (ch.get("cid") or "").lower()
    if cid and re.search(r"(^|/)" + re.escape(cid) + r"$", n):
        return True
    h = str(ch.get("handle") or "").lower().lstrip("@")
    m = re.search(r"(?:^|/)@([\w.\-]+)$", n)
    return bool(h and m and m.group(1) == h)


def post_line():
    """the plain line the card shows next to its posting switch (its own English words, link.post_title + link.post_any) + how to
    turn it off - the console and the API say it too whenever linking leaves posting on (2026-11-22 review)"""
    return (f"{_en('link.post_title')} {_en('link.post_any')} (Off: \"Link for analytics only\" on the card, the Post on YouTube "
            "switch on the Autopilot page, or python -m studio.aplink link <channel> --post off.)")


def link(link, browser=None, profile=None, kids=None, altered=None, paid=None, post=None, read=None, cb=None, form=False):
    """the card's "Link my channel". None = keep the saved answer. ValueError codes (the page has its own words): bad_link, bad_answer,
    bad_browser, no_post (a new link with posting not said), no_answers (posting on needs YouTube's three questions), no_browser
    (posting or reading needs where the channel is signed in), other_channel (Full Autopilot makes videos for another channel:
    change it on the Autopilot page first). SystemExit: YouTube could not read the channel (plain words). Nothing is turned on when
    the channel cannot be read.
    post / read None = the member said nothing about it (2026-11-22 review: both defaulted to ON outside the card, so a re-link
    quietly turned posting back on). Posting not said is never ON by itself (A7, the release check 2026-11-23): a NEW link (link.json
    never linked, never unlinked) is refused - no_post, before anything is read or set up: the console asks the member (the owner's
    "Linked = the posting workflow is on" is the card's switch, shown ON before the member presses Link; the card always sends it);
    a re-link / "change my link" / a link after Unlink keeps the saved answer (Unlink saved it off: it stays off). Reading = the
    saved answer: off until the member turns it on (never a default). The sign-in said here belongs to the linked channel
    (studio/videopost.py save_answers cid; form = the card, which sends the saved sign-in back: only a new one moves to this
    channel). -> {cid, note, post (posting on after it), post_default (the member did not say: the saved answer kept), post_stays
    (posting is set up for another channel: videopost.switch_words, else None)}"""
    from studio import videopost as VP
    link = str(link or "").strip()
    if not LINK_RX.search(link):
        raise ValueError("bad_link")
    a = VP.answers()
    yn = {k: (VP._yn(v) if v is not None else a[k]) for k, v in (("kids", kids), ("altered", altered), ("paid", paid))}
    b = a["browser"] if browser is None else str(browser).strip().lower()
    if b not in VP.BROWSERS + ("",):
        raise ValueError("bad_browser")
    st0 = AP.state(strict=True)                        # (strict: a refused read never passes for "not linked yet")
    d0 = data()                                        # (a read refused for a moment = {}: a new link - refused below, never on)
    post_default = post is None
    if post_default and not (d0.get("linked") or d0.get("unlinked")):
        raise ValueError("no_post")                    # a NEW link with posting not said: the member's own words first (A7, 2026-11-23)
    auto_set = None if post_default else bool(post)    # not said on a re-link / after an Unlink: the saved choice stays (Unlink's off)
    read_set = None if read is None else bool(read)    # not said: the saved choice (off until the member turns it on)
    post = bool(a["auto"]) if auto_set is None else auto_set
    read = bool(a["read"]) if read_set is None else read_set
    if post and [k for k in VP.ANSWERS if not yn[k]]:
        raise ValueError("no_answers")
    if (post or read) and not b:
        raise ValueError("no_browser")
    ch0 = st0.get("channel") or {}
    made, note = False, ""
    if ch0.get("cid") and same_channel(link, ch0):
        cid = ch0["cid"]                               # the channel Autopilot already has: nothing of Autopilot changes
    else:
        cid = None
        if ch0.get("cid"):                             # another-looking link: which channel is it? (one read; while clips are being
            _, cid, _ = AP._channel_now(AP._channel_link(link), cb)   # downloaded only a channel known here is answered)
        if cid and cid == ch0.get("cid"):
            pass
        elif ch0.get("cid") and AP.mode(st0) == "autopilot":
            raise ValueError("other_channel")          # never switch a Full Autopilot's channel from HOME (its page's Change settings)
        else:
            st, note = AP.setup_tracker(link, cb, own=True)   # the Autopilot page's "Track my channel only" (+ its own feed, named
                                                       # after the channel - never "My channel's niche")
            cid, made = st["channel"]["cid"], not ch0.get("cid")
    try:                                               # the channel's OWN feed, every time - a new channel too (setup_tracker adds
        from studio import nichefeed as _NFD           # one only when none exists; 2026-11-22: a PC's older feeds of another niche
        n0 = len(_NFD.sections())                      # gave a yacht channel an aviation pick) - a no-op when it exists, and then
        note2 = AP._ensure_feed(ch0.get("link") or link if cid == ch0.get("cid") else link, cid, own=True)   # setup_tracker's own note
        if note2 and (not note or len(_NFD.sections()) != n0):             # (its "add 1-4 competitor channels" advice) stays
            note = note2
    except Exception:                                  # noqa: BLE001
        pass
    if cid == ch0.get("cid"):
        if not AP.tracking(st0):                       # linking = Claude reads the channel: its views check back on (an Unlink or the
            try:                                       # Autopilot page turned it off) - and a later Unlink turns it off again
                AP.set_tracking(True)
                made = True
            except SystemExit:
                pass
    VP.save_answers(kids=yn["kids"], altered=yn["altered"], paid=yn["paid"], browser=b,
                    profile=profile, auto=auto_set, read=read_set,      # (None = the saved choice stays exactly as it is)
                    cid=VP.cid_ok(cid), form=form or browser is None)   # (the sign-in not said: never moved to this channel)

    def fn(d):
        d.update(linked=time.time(), cid=cid, link=link, analytics_only=not post, read=read)
        d.pop("later", None)
        if made:
            d["made_tracker"] = True
    _edit(fn)
    return {"cid": cid, "note": note, "post": post, "post_default": post_default, "post_stays": VP.switch_words(cid)}


def later():
    """"Set it up later": the card becomes one small line on HOME (never a popup, never a reminder)"""
    def fn(d):
        d["later"] = time.time()
    return _edit(fn)


def unlink():
    """the card's Unlink: the member's two switches off (posting, Claude reading their Studio numbers) and the card back to the small
    line. Autopilot's own setup stays (its page has its own switches); a views check that linking itself started stops."""
    from studio import videopost as VP
    VP.save_answers(auto=False, read=False)
    d = data()
    st = AP.state()
    if d.get("made_tracker") and AP.mode(st) == "tracker" and (st.get("channel") or {}).get("cid") == d.get("cid"):
        try:
            AP.set_tracking(False)
        except SystemExit:
            pass

    def fn(d):
        d.pop("linked", None)
        d.pop("made_tracker", None)
        d["later"] = d["unlinked"] = time.time()
    return _edit(fn)


BUSY = "Autopilot is busy with a step of the video in the making - try again in a minute"


def set_look(style, voice):
    """the style and the voice Autopilot makes the member's picks with (the card asks when none is saved; `look` changes them any
    time): the Autopilot page's own checks; Full Autopilot stays off (the member's choice on the Autopilot page) -> Autopilot's state
    + relook (the video in the making - _relook). Who renders: _render_for (the member's "Claude console" choice stays). All under
    Autopilot's MAKE_LOCK: a making step never writes a run back over the switch the line reports (review: not after 30 s without it)"""
    if not AP.voice_ok(voice):
        raise SystemExit(AP.NEED_VOICE)
    cat = AP.styles()
    s = next((x for x in cat if x["id"] == style), None)
    if not s:
        raise SystemExit(f"unknown style '{style}' - pick one of the catalog styles")
    pages = {x["id"]: bool(x.get("page")) for x in cat}
    vname = AP.OWN_NAME if voice == AP.OWN else next((v["name"] for v in AP.my_voices() if v["id"] == voice), voice)
    with AP._Lock(AP.MAKE_LOCK, wait=30, stale=600) as L:
        if not L.ok:
            raise SystemExit(BUSY)
        with AP._state_edit() as st:
            if not st.get("channel"):
                raise SystemExit("link your channel first")
            if st.get("kind") == "shorts":
                raise SystemExit("Your Autopilot makes Shorts: pick the Shorts format and the voice on the Autopilot page (Change "
                                 "settings).")
            pick = _render_pick(st, pages, st.get("render_pick"))
            st.update(style=style, style_name=s["name"], voice=voice, voice_name=vname, render=_render_for(s, pick))   # (Who renders:
            if pick:                                   # the Autopilot page) - the member's choice, kept through a console-only style
                st["render_pick"] = pick
        relook = _relook(st, style, s, voice, vname, pages, pick)
    return dict(st, relook=relook)     # (a copy: relook is never saved in the state)


def _render_pick(rec, pages, pick=None):
    """the member's own "Who renders" choice: a page-capable style's render (the Autopilot page's own setup keeps that choice:
    autopilot.setup); a console-only style's "claude" is forced - it says nothing of the choice, so the choice from before it stands
    (pick: the state's saved render_pick - the 22:58 review, low 3: it was lost after a console-only look and back to a page style)"""
    if pages.get(rec.get("style")) and rec.get("render") in ("page", "claude"):
        return rec["render"]
    return pick if pick in ("page", "claude") else None


def _render_for(s, pick):
    """who renders a video in the new style s: the Claude console when s is console-only, or when the member CHOSE the console (pick:
    _render_pick); else the studio itself (review of item 5: `look` moved a "Claude console" video to the auto-approved page pipeline)"""
    return "claude" if not s.get("page") or pick == "claude" else "page"


def _voice_state(r):
    """where the run's voice-over stands -> "made" (made already: autopilot.voice_made - voice.mp3 in the run's own voice, or the
    member's own recording, uploaded on the card or on the Script Reaper page -, or a run at render: SC.to_video sends the voice.mp3
    that is there), "busy" (being spoken right now: autopilot.voice_speaking), else "none" (nothing made, nothing spoken: its voice may
    switch - a voice-over that failed or died with the studio too: its tries alone never mean "busy"). The voice step's own two rules
    (the 22:58 review, lows 1-2: never "none" here while that step counts it made, never "busy" while it starts it again). A failed
    run: where its Try again starts (autopilot._retry's rule). An own voice-over not uploaded yet is "none" (add_voice checks again
    under its lock)"""
    stage = r.get("stage")
    if stage == "error":
        stage = "script" if not r.get("sid") else "render" if r.get("slug") else "voice"
    if stage == "script":
        return "none"
    if stage != "voice" or not r.get("sid"):
        return "made"
    if AP.voice_made(r):                               # (before the own check: an uploaded recording is never spoken over - review N1)
        return "made"
    if r.get("voice") == AP.OWN:
        return "none"
    return "busy" if AP.voice_speaking(r) else "none"


def _relook(st, style, s, voice, vname, pages, pick=None):
    """the video in the making takes the new look (handoff 2026-11-22-channel-workflow-test item 5: `look` said "Autopilot makes the
    member's picks with <X>" while the run already made kept the old style in its run file - the render step's to_video reads
    r["style"]). A long video of this channel with no render request yet (script, voice, render with no project, or a failed one -
    its Try again makes it in the new look) takes the new style + _render_for's renderer (its own Who renders, or the member's
    pick when its style forced the console); the new voice only while nothing of its voice-over is made or being spoken
    (_voice_state - otherwise it keeps its voice and says why); a switched voice starts with no tries (the old voice's voice_error
    never fails it at its next step). One past its render request keeps its look. Called under set_look's MAKE_LOCK -> [{run, title,
    switched, style, voice, voice_kept, voice_why, kept, failed}]"""
    cid = (st.get("channel") or {}).get("cid")
    out = []
    for r in AP.runs():
        stage = r.get("stage")
        failed = stage == "error" and not r.get("slug")
        if r.get("kind") == "shorts" or (stage not in AP.ACTIVE and not failed) or (cid and AP._run_cid(r) != cid):
            continue
        title = (r.get("kit") or {}).get("title") or (r.get("idea") or {}).get("subject") or r["id"]
        new_style, new_voice = r.get("style") != style, r.get("voice") != voice
        if r.get("slug") or stage == "sound":          # its render request is made: the editor has its look
            if new_style or new_voice:
                out.append({"run": r["id"], "title": title, "switched": False, "style": False, "voice": False, "voice_kept": False,
                            "voice_why": None, "kept": True, "failed": False})
            continue
        why = _voice_state(r) if new_voice else None
        sw_voice = new_voice and why == "none"
        if new_style:
            r.update(style=style, render=_render_for(s, _render_pick(r, pages, pick)))
        if sw_voice:
            r.update(voice=voice, voice_tries=0)       # (autopilot._retry's reset: the step fails on voice_error only after a try)
        if new_style or sw_voice:
            AP._log(r, "the member's new look: " + " and ".join(x for x, on in ((s["name"], new_style), (vname, sw_voice)) if on))
            AP.run_put(r)
        if new_style or new_voice:
            out.append({"run": r["id"], "title": title, "switched": new_style or sw_voice, "style": new_style, "voice": sw_voice,
                        "voice_kept": new_voice and not sw_voice, "voice_why": None if sw_voice else why, "kept": False,
                        "failed": failed})
    return out


_VOICE_WHY = {"made": "its voice-over is already made", "busy": "its voice-over is being spoken now"}


def relook_line(x, st):
    """one plain line per video in the making after `look` (the console: Claude says it to the member)"""
    t_ = x["title"]
    if x["kept"]:
        return f'"{t_}" is already in the editor: it keeps its look - the new one starts with the next video'
    why = _VOICE_WHY.get(x.get("voice_why") or "", "its voice-over is made or being made")
    if x["switched"]:
        what = " and ".join(w for w, on in ((st["style_name"], x.get("style")), (st["voice_name"], x.get("voice"))) if on)
        head = (f'the failed video "{t_}" switches to {what} too - its Try again makes it so' if x.get("failed") else
                f'the video in the making - "{t_}" - switches to {what} too')
        return head + (f"; it keeps its voice ({why})" if x["voice_kept"] else "")
    return f'"{t_}" keeps its voice ({why}) - the new one starts with the next video'


# ------------------------------------------------------------------ the card
def _studio_line(sd):
    return {"imported": sd.get("imported"), "n": len(sd.get("videos") or {})} if sd.get("videos") else None


def _you(st, rep, sd):
    ch = st.get("channel") or {}
    short = st.get("kind") == "shorts"
    rows = [r for r in rep.get("rows") or [] if bool(r.get("short")) == short] or rep.get("rows") or []
    best = max((r for r in rows if r.get("x")), key=lambda r: r["x"], default=None)
    return {"name": ch.get("name") or "", "link": ch.get("link") or "", "subs": rep.get("subs") or ch.get("subs"),   # the tracker's
            # newest count first (the state keeps the one read at setup, often far below today's - 2026-11-21)
            "uploads": len(rep.get("rows") or []), "read": bool(rep.get("fetched")),
            "best": {"id": best["id"], "title": best.get("title") or "", "x": best["x"]} if best and best["x"] >= 1.2 else None,
            "studio": _studio_line(sd)}


def _niche(cid, short, rep=None):
    from studio import nichefeed as NFD
    secs = NFD.sections()
    runs_ = [NFD._RUN.get(s["id"]) for s in secs]
    ws = AP.niche_winners(cid, short=short, hide=False, rep=rep)   # a read only (the Autopilot page's own pass hides drifted items)
    out = [w for w in ws if (w.get("xn") or 0) >= AP.OUTLIER_X and AP.nfit_ok(w)]
    link = AP._link_fit(cid)
    if link and any(w.get("nfit") for w in ws):        # (Link your channel: only the channel's own niche counts - its own feed + the
        out = [w for w in out if w.get("nfit") in ("own", "fit")]   # winners that fit it; the re-review 2026-11-22: never another
    own = next((s for s in secs if cid and s.get("cid") == cid), None)   # niche's outliers next to "your own feed comes first")
    xs = [w["xn"] for w in out]
    return ws, {"feeds": len(secs), "own": (own or {}).get("name") or "", "read": any(s.get("refreshed") for s in secs), "link": link,
                "busy": any(r and "pct" in r for r in runs_),
                "error": next((r["error"] for r in runs_ if r and r.get("error")), None), "outliers": len(out),
                "channels": len({w.get("cid") or w.get("channel") for w in out}), "lo": min(xs) if xs else None,
                "hi": max(xs) if xs else None,
                "top": [{"id": w["id"], "title": w.get("title") or "", "channel": w.get("channel") or "", "xn": w.get("xn")} for w in out[:3]]}


def _idea_row(i):
    claude = i.get("kind") == "claude"                 # Claude's own researched pick (the AI assistant): no winner video behind it -
    return {"key": i["key"], "subject": i["subject"], "xn": i.get("xn"), "channel": i.get("ref_channel") or "", "ref": i.get("ref"),
            "angle": i.get("angle"), "short": bool(i.get("short")), "kind": i.get("kind") or "",   # its ref is a source, its reason
            "claude_why": ((i.get("why") or [""])[0] or "") if claude else ""}                     # Claude's own numbers (2026-11-21)


def _make_state(st, cid):
    act = AP.active_run()
    act = act if act and AP._run_cid(act) == cid else None
    rs = [r for r in AP.runs() if AP._run_cid(r) == cid]
    can = AP.can_make(st)
    out = {"can": can, "queued": list(st.get("queue") or []), "mode": AP.mode(st), "on": bool(st.get("on")),
           "kind": st.get("kind") or "long", "style": st.get("style_name") or "", "voice": st.get("voice_name") or "",
           "own": st.get("voice") == AP.OWN,
           "format": bool(st.get("catalog")), "ready": sum(1 for r in rs if r.get("stage") == "ready"),
           "making": {"id": act["id"], "stage": act.get("stage"), "subject": (act.get("idea") or {}).get("subject") or ""} if act else None}
    if not can:                                        # the card's one-time pick (set_look): long-form styles + the member's voices
        out["styles"] = [{"id": s["id"], "name": s["name"], "page": bool(s.get("page"))} for s in AP.styles()]
        out["voices"] = AP.my_voices()
    return out


def view(brief=False):
    """the card: {stage, link, channel, answers, missing, posting_time, analytics_only, relink (linked before: the form shows the saved
    posting choice, as link() keeps it)} + when linked {you, niche, first, others, make}.
    None = Autopilot's settings were being rewritten at that instant (the page keeps what it shows and asks again). brief = the
    stage part only (the AI assistant tab's one line: its own page shows the channel, the niche and the next video)"""
    from studio import videopost as VP
    d, st = data(), AP.state()
    if isinstance(st, AP._Unread):
        return None
    sg = stage(d, st)
    ch = st.get("channel") or {}
    a = VP.answers()
    out = {"stage": sg, "link": ch.get("link") or d.get("link") or "", "channel": ch.get("name") or "", "has_channel": bool(ch),
           "mode": AP.mode(st) if ch else None, "answers": a, "missing": VP.missing_answers(a), "posting_time": VP.settings()["time"],
           "analytics_only": bool(d.get("analytics_only")), "now": time.time(),
           "relink": bool(d.get("linked") or d.get("unlinked")),               # (link()'s rule: posting not said keeps the saved choice -
           "linked_at": d.get("linked") if sg == "linked" else None}           # the card's switch shows it; after Unlink: off - A7)
    if sg != "linked" or brief:
        return out
    cid = ch.get("cid")
    short = st.get("kind") == "shorts"
    rep = AP.report()
    sd = AP.studio_data()
    ws, niche = _niche(cid, short, rep)
    ids = AP.ideas(200, rep, ws)                       # (no winners yet: Claude's own pick still shows - ideas() reads an empty list)
    pick = AP.next_pick(st, ids, rep, sd, AP.notes()) if ids else None
    niche["wait"] = None if pick else AP.link_reason(cid, ids, short)   # (Link: why nothing can be made - the card's step 2)
    by = {i["key"]: i for i in ids}
    out.update(you=_you(st, rep, sd), niche=niche, make=_make_state(st, cid),
               first=(_idea_row(by[pick["key"]]) | {"picked": pick["picked"], "why": pick["why"]}) if pick else None,
               others=[_idea_row(i) for i in ids if not pick or i["key"] != pick["key"]][:OTHERS])
    return out


# ------------------------------------------------------------------ console
def _en(key, **p):
    from studio import videopost as VP
    return VP._en(key, **p)


def why_words(w):
    """next_pick's reason in the page's English words"""
    if not w:
        return ""
    k = w.get("kind")
    p = {"n": w.get("n"), "family": w.get("family"), "x": w.get("x"), "channel": w.get("channel") or "a niche channel"}
    return _en(f"autopilot.next.why_{k}", **p) if k in ("ret", "ctr", "views", "niche") else ""


def _print(v):
    if v is None:
        print("Autopilot's settings were being rewritten just now - run this again"); return
    from studio import videopost as VP
    a = v["answers"]
    if v["stage"] != "linked":
        print("Link your channel (BETA): " + ("not linked - the member pressed \"Set it up later\" (HOME shows one small line)"
                                              if v["stage"] == "later" else "not linked yet (HOME shows the card)"))
        if v["has_channel"]:
            print(f"Autopilot's channel: {v['channel']} ({v['link']}) - linking it changes nothing of Autopilot")
        print("link it, with the member's own words: python -m studio.aplink link <channel> --browser <...> --kids yes|no --altered yes|no "
              "--paid yes|no --post on|off --read on|off")
        return
    y, n, m = v["you"], v["niche"], v["make"]
    print(f"Link your channel (BETA): LINKED - {y['name']} ({y['link']})")
    print(f"  posting: {'ON - the videos that get ready after it went on go on the upload queue (the youtube-post skill: post my videos)' if a['auto'] else 'off (analytics only)'}"
          f" · signed in: {VP._browser_words(a)} · Studio numbers: {'Claude reads them' if a['read'] else 'not read (the member did not tick it)'}")
    best = f" · your best: \"{y['best']['title']}\" ({y['best']['x']}x your usual views)" if y["best"] else ""
    print(f"1. your channel: {y['subs'] or '?'} subs · {y['uploads']} uploads tracked{best}" + (
        f" · YouTube Studio numbers of {y['studio']['n']} videos" if y["studio"] else ""))
    if n.get("wait"):                                  # (Link's rules left nothing to make: the real reason + the way out)
        n2 = AP.link_words(n["wait"])
    elif n["busy"]:
        n2 = "being read now (My feeds)"
    elif n["outliers"]:
        n2 = (f"{n['channels']} channel(s) with {n['outliers']} video(s) at {n['lo']}-{n['hi']}x their channel's usual views "
              f"(My feeds: {n['feeds']} feed(s))")
    elif n.get("link") and n["read"]:
        n2 = "no video in your niche is at 2x its channel's usual views yet - the first video comes from your own feed's best ones"
    else:
        n2 = f"no winner found yet (My feeds: {n['feeds']} feed(s){' - ' + n['error'] if n['error'] else ''}): add 1-4 competitor channels"
    print(f"2. your niche right now: {n2}")
    for w in n["top"]:
        print(f"     {w['xn']}x  {w['title'][:80]}  ({w['channel']})")
    f = v["first"]
    if m["making"]:
        print(f"   in the making: {m['making']['subject'][:80]} [{m['making']['stage']}] (run {m['making']['id']})")
    if not f:
        print("3. your first video: not yet - " + ("see step 2" if n.get("wait") else "it comes from the niche's winners (step 2)")); return
    print(f"3. your first video: \"{f['subject']}\"" + (" (the member's pick)" if f["picked"] else "")
          + (" (Claude's own pick)" if f.get("kind") == "claude" else ""))
    if f.get("kind") == "claude" and f.get("claude_why"):
        print(f"   why: {f['claude_why']}" + (f" (source: {f['ref']})" if f.get("ref") else ""))
    elif why_words(f["why"]):
        print(f"   {why_words(f['why'])}")
    print(f"   make it (the member's yes): python -m studio.aplink make {f['key']}")
    if not m["can"]:
        print("   first the style + voice it is made with (ask the member which): python -m studio.aplink look --style <id> --voice <clone:id | own>")
        print("     styles: " + ", ".join(f"{s['id']} ({s['name']})" for s in m.get("styles") or [])[:900])
        print("     voices: " + ", ".join([f"{x['id']} ({x['name']})" for x in m.get("voices") or []] + ["own (the member's own voice-over)"]))
    for o in v["others"]:
        src = "Claude's own pick" if o.get("kind") == "claude" else f"{o['xn'] or '?'}x, {o['channel'] or 'a niche channel'}"
        print(f"   other idea: {o['subject'][:80]} ({src}) - make {o['key']}")


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    from studio.flags import link as _link_on
    if not _link_on():                                 # BETA, ON since 2026-11-25: off only on a PC that turned it off (studio/flags.py link())
        print("Link your channel is not on for this studio (turned off on this PC). Meanwhile: the Autopilot page's \"Track my channel\".")
        return
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d
    onoff = lambda k, d: d if opt(k) is None else opt(k).lower() in ("on", "yes", "1", "true")
    cmd = a[0]
    if cmd == "show":
        _print(view())
    elif cmd == "link" and len(a) > 1:
        try:
            r = link(a[1], browser=opt("--browser"), profile=opt("--profile"), kids=opt("--kids"), altered=opt("--altered"),
                     paid=opt("--paid"), post=onoff("--post", None), read=onoff("--read", None), cb=print)   # (not said: link() decides)
        except ValueError as e:
            print({"bad_link": "Paste the channel's link (youtube.com/@yourchannel)",
                   "bad_answer": "kids / altered / paid take yes or no",
                   "bad_browser": "--browser takes chrome, edge, adspower or other",
                   "no_post": "nothing linked: posting is the member's own choice - ask them first (on: Claude uploads and schedules "
                              "the videos that get ready after it went on, in their own browser; off: Link for analytics only), then "
                              "link again with their answer: --post on (with --kids / --altered / --paid and --browser) or --post off",
                   "no_answers": "posting on needs the member's three answers: --kids yes|no --altered yes|no --paid yes|no (or --post off)",
                   "no_browser": "posting or reading needs where the channel is signed in: --browser chrome|edge|adspower|other",
                   "other_channel": "Full Autopilot makes videos for another channel: change it on the Autopilot page first (Change "
                                    "settings), or link that channel"}.get(str(e), str(e)))
            return
        except SystemExit as e:
            print(e); return
        if r["note"]:
            print(r["note"])
        if r["post"]:                                  # the card's own plain line, said here too - tell the member
            print(("Posting: ON - the member's saved choice, kept (--post not said). " if r["post_default"] else
                   "Posting: ON. ") + post_line())
        if r.get("post_stays"):                        # (2026-11-22) the saved sign-in is another channel's: say it to the member
            print(_en("post.ch.stays", **r["post_stays"]))
        _print(view())
        try:                                    # (2026-11-30) the NEXT STEP block: one question with what to do next (studio/suggest.py)
            from studio import suggest as _SG
            _SG.emit("channel_linked")
        except Exception:                       # noqa: BLE001 - a suggestion never stops this
            pass
    elif cmd == "look":
        st = set_look(opt("--style"), opt("--voice"))
        print(f"Autopilot makes the member's picks with {st['style_name']} and {st['voice_name']}")
        for x in st["relook"]:
            print("  " + relook_line(x, st))
    elif cmd == "make" and len(a) > 1:
        AP.make_idea(a[1])
        k = AP.kick(why="python -m studio.aplink make")
        print("\n".join(AP.kick_words(k)) or "queued: Autopilot starts it at its next step (the studio must be running)")
    elif cmd == "later":
        later(); print("Set it up later: HOME shows one small \"Link your channel (BETA)\" line")
    elif cmd == "unlink":
        unlink(); print("Unlinked: posting off, Studio reading off; HOME shows the small line again")
    else:
        print(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                      # the console guard (tools/console_output_selftest.py)
    main(sys.argv[1:])
