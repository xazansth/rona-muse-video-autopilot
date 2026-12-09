# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""POST ON YOUTUBE (My videos / the Autopilot ready card -> "Post on YouTube"): the posting routine of a finished video. The box checks the
publish kit against YouTube's own limits (the dry run = exactly what goes into YouTube Studio; nothing is sent), gives the next upload
slot (one posting time a day, in the channel's time zone), lists the Studio steps in order (a copy button on each field) and remembers
"scheduled" / the link (an Autopilot video's link also goes to its tracker, like `python -m studio.autopilot posted`).
"Upload it for me": the member's OWN Claude uploads and schedules the video in the member's own signed-in browser, the way a person does
(the youtube-post skill: Claude in Chrome, or Computer use) - only after the member's yes for that video (the box's button, a yes in chat
to the plan, or the member's own Autopilot upload setting). This module never uploads, never logs in and never drives a browser: it keeps
the member's answers to YouTube's questions, the queue of the videos they said yes to, and the plan = every value Claude types or picks.

  python -m studio.videopost check <video | project slug | Autopilot run id>     the dry run: each field as it goes into Studio + the checks
  python -m studio.videopost slot [--time HH:MM] [--tz <Area/City> | --tz local]  the posting time (one for every video) + the next slot
  python -m studio.videopost answers [--kids yes|no] [--altered yes|no] [--paid yes|no] [--auto on|off] [--read on|off]
                                     [--browser chrome|edge|adspower|other] [--profile <AdsPower profile name or number>]
                                     [--channel <cid | @handle>]
                                                   (--read: Claude may read the member's YouTube Studio numbers for Autopilot)
                                                   (--channel, with --browser / --profile: the channel that sign-in belongs to -
                                                   default the channel Autopilot makes videos for)
                                                   the member's own answers to YouTube's questions + where their channel is signed in
                                                   (no option: shows them; set one only with the member's own words)
  python -m studio.videopost queue                 the videos waiting for Claude to upload them (the member's Autopilot setting on: each
                                                   Autopilot video of the Autopilot channel that got ready after the setting went on is
                                                   put on it first; an older one WAITS FOR THE MEMBER'S YES - and so does one the
                                                   setting queued before it last went on, or for a channel Autopilot does not work on
                                                   now, or one whose ready time is ahead of this PC's clock; WAITS FOR THE SIGN-IN =
                                                   the saved sign-in is another channel's: it waits until
                                                   the member says where this one is signed in)
  python -m studio.videopost want <video> [--altered yes|no]    the member said yes in chat to its plan: put it on the queue
  python -m studio.videopost cancel <video>        take it off the queue (the Autopilot setting leaves it off too)
  python -m studio.videopost plan <video> [--offset <Studio's GMT offset, e.g. -6>] [--json]
                                                   every value to type / pick in Studio + the files to paste / pick (library/videopost/
                                                   up/<slug>/) + the channel it goes on ("for channel <name> (@handle)": an Autopilot
                                                   video's own); exit 1 = do not upload (it says why - other_channel: the saved sign-in
                                                   is another channel's)
  python -m studio.videopost done <video | slug | run id> [--link <youtube link>] [--at "YYYY-MM-DD HH:MM"] [--clear]
                                                   remember it as scheduled at the next free slot (a queued video: the slot kept for it;
                                                   or --at, in the posting time zone) or posted (--link: an Autopilot video is tied to its
                                                   tracker too); --clear forgets it
  python -m studio.videopost guide <video | slug | run id> [--looked] [--json]
                                                   the 6 posting steps in order (the guide next to the chat, youtube-post skill):
                                                   each done / now / wait (locked) + the studio page to show next to the chat;
                                                   --looked = Claude looked at every picture of this file (the final look)
video = the path My videos plays: <slug>/out/<file>.mp4 under projects/.

THE CHECKS - YouTube's own limits (its help and Data API pages, read 2026-11-19):
  title: 1-100 characters, no < or > (the A/B titles too);
  description: up to 5,000 BYTES (an accent counts 2, an emoji 4), no < or >. Chapters = the lines that start with a time: the first at
    0:00, at least 3, going up, each 10 s or longer, inside the video - else YouTube ignores all of them. A script's description: the
    project's own DESCRIPTION.txt comes first (studio.chapters re-times its chapter block); out/CHAPTERS.txt (app.status done /
    studio.chapters: the times of the REAL voice-over) replaces a chapter block whose times differ - a script's times are its beat
    minutes, estimates - or is added under the first paragraph. A Short's hashtags (its vertical kit keeps them apart) go at the end;
  tags: 500 characters together - the commas between them count, and a tag with a space counts its 2 quotation marks; tags that do
    not fit any more are left out (and said so);
  video: the file is there; over 15 minutes needs a verified channel (a phone code); square or vertical up to 3 minutes = a Short
    (no thumbnail upload here: its cover frame is picked in the YouTube app); vertical and longer = a normal video;
  thumbnail (not for a Short): the newest picture in out/thumbnail/ (studio/thumbnail.py makes them 1920x1080 under 2 MB); 16:9, at
    least 640 px wide; over 2 MB = from a computer only (the YouTube phone app takes 2 MB); custom thumbnails need a verified channel.
THE SLOT: one posting time for every video (default 17:00 in this PC's time zone; library/videopost/settings.json, git-ignored). The
  next slot = today at that time when it is at least 30 minutes away and no other video was marked or queued for that day, else the
  next free day. Marks: projects/<slug>/out/post.json {<file>: {slot, link, vid, at, want, up, nope}}.
THE ANSWERS (library/videopost/upload.json, git-ignored): made for kids / altered or synthetic content / paid promotion = YouTube's own
  questions, only the member answers them ("yes" / "no"; a video with realistic re-enactments gets its own altered answer on the
  queue); auto = the member's own Autopilot upload setting (off unless they turn it on; auto_at = when they did - or a ready run's
  later ready time, the clock hardening of 2026-11-23: only the videos that get ready after it go up by themselves; auto_n = its
  switch-on count, one more at each off -> on and kept while off - a new file starts at a random number - the setting's own
  count, never the clock); browser +
  profile = where the channel is signed in; cid = the channel they belong to
  (2026-11-22: one set for the PC, the channel recorded whenever the member says where a channel is signed in - in chat for the
  channel they name, else the Autopilot channel; a page form changes it only with a new sign-in. An older file without it = the
  Autopilot channel's; a channel switch pins that to the channel before - Autopilot's state "post_cid" - so "Make videos for this
  channel instead" never moves the sign-in: the new channel's videos wait (queue WAITS FOR THE SIGN-IN, plan other_channel) until the
  member says where it is signed in; a plain My videos project has no channel and posts as before). THE QUEUE: post.json "want"
  {by: page | chat | autopilot, at, slot (its day is kept), altered, n (by autopilot: the setting's auto_n then)}; `done` with the
  link takes it off ("up": uploaded by Claude);
  cancel marks it "nope" (the Autopilot setting does not put it back). A yes the setting gave (by autopilot) counts only while the
  setting is on, for the channel Autopilot works on now, given after the setting last went on - under that very switch-on (its n =
  auto_n: an off -> on with the PC's clock put back never brings it back) (_auto_yes: re-checked by queue and plan - auto_old -
  whenever it is used). A run remade and finished again keeps its first ready time (Autopilot's ready_first): ready before the
  setting went on = it still waits for the member's yes.
Automatic upload through YouTube's Data API is NOT part of this: it needs the owner's decision first.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
# (open source, MIT - no gate: rona_license.py is only a helper shim, every check passes. (c) Rona.)
import datetime as _dt, hashlib, json, os, re, secrets, shutil, subprocess, sys, time
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import jsonio as JIO, thumbnail as TH  # noqa: E402

PROJ = os.path.join(ROOT, "projects")
D = os.environ.get("RONA_VIDEOPOST_DIR") or os.path.join(ROOT, "library", "videopost")    # the env var: tests / a dry run elsewhere
EN = os.path.join(ROOT, "app", "static", "i18n", "en.json")                              # the console's words = the page's English
TITLE_MAX, DESC_BYTES, TAGS_MAX = 100, 5000, 500     # YouTube Data API: snippet.title / snippet.description (bytes) / snippet.tags
LONG_S, SHORT_S, CHAP_MIN = 15 * 60, 180, 10          # verified channel above 15 min; a Short is up to 3 min; a chapter >= 10 s
THUMB_MIN_W, THUMB_PHONE = 640, 2 * 1024 * 1024       # a thumbnail >= 640 px wide; the phone app takes 2 MB at most
LEAD = 30 * 60                                        # today's slot needs this much time to upload + process first
CLOCK_S = 60                                          # a run's ready time later than this PC's clock by more: the clock moved -> ask
DEFAULT_TIME = "17:00"
LEVELS = {"ok": 0, "warn": 1, "bad": 2}
ANSWERS = ("kids", "altered", "paid")                 # YouTube's own upload questions: only the member answers them
BROWSERS = ("chrome", "edge", "adspower", "other")    # where the member's channel is signed in
UP_BY = ("page", "chat", "autopilot")                 # whose yes put a video on the queue
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_EN = {}


def _j(p, d=None):
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def _read(p):
    try:
        with open(p, encoding="utf-8-sig") as f:
            return f.read()
    except OSError:
        return ""


def clock(sec):
    """83 -> "1:23", 3725 -> "1:02:05" (YouTube's way of writing a time)"""
    s = max(0, int(round(sec or 0)))
    h, m, s = s // 3600, s % 3600 // 60, s % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


# ------------------------------------------------------------------ the video
def rel_ok(rel):
    """<slug>/out/<file>.mp4 of a finished video under projects/ -> its absolute path, else None"""
    rel = str(rel or "").replace("\\", "/").strip()
    rel = rel[len("projects/"):] if rel.startswith("projects/") else rel
    parts = rel.split("/")
    if (len(parts) != 3 or parts[1] != "out" or not TH._safe_slug(parts[0]) or not parts[2].lower().endswith(".mp4")
            or any(x in ("", ".", "..") for x in parts)):
        return None
    p = os.path.abspath(os.path.join(PROJ, *parts))
    return p if p.startswith(os.path.abspath(PROJ) + os.sep) and os.path.isfile(p) else None


def probe(path):
    """(seconds, width, height) of a video - (0, 0, 0) when ffprobe cannot read it"""
    try:
        from studio import enc
        ff = enc.ffmpeg_exe("ffprobe")
    except Exception:  # noqa: BLE001 - enc not importable: PATH only
        ff = "ffprobe"
    try:
        r = subprocess.run([ff, "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                            "-of", "json", path], capture_output=True, text=True, errors="replace", timeout=60)
        d = json.loads(r.stdout or "{}")
        s = (d.get("streams") or [{}])[0]
        return float((d.get("format") or {}).get("duration") or 0), int(s.get("width") or 0), int(s.get("height") or 0)
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        return 0.0, 0, 0


def _runs():
    try:
        from studio import autopilot as AP
        return AP.runs()
    except Exception:  # noqa: BLE001 - My videos works without Autopilot
        return []


def run_of(rel):
    """the Autopilot run whose finished video this is (its kit, its tracker link, its channel), else None - its video, or its raw
    render from before Autopilot's sound pass (video_raw: the project's job.json names it, so My videos shows its box - 2026-11-22
    review: that box planned a 2nd channel's video as a plain project, past the channel check)"""
    rel = str(rel or "").replace("\\", "/")
    return next((r for r in _runs() if rel and rel in {str(r.get(k) or "").replace("\\", "/") for k in ("video", "video_raw")}), None)


def _family(slug):
    """the project + its parent request (a sub-project <slug>_1 / <slug>_long reads its parent's kit and script)"""
    p = TH._parent(slug)
    return [slug] + ([p] if p else [])


def _script_md(slug):
    """the project's script: its own script.md, or the Script Reaper script its request was made from - '' when none"""
    for s in _family(slug):
        job = _j(os.path.join(PROJ, s, "job.json"), {}) or {}
        sid = str((job.get("options") or {}).get("script_id") or "")
        for p in [os.path.join(PROJ, s, "script.md")] + ([os.path.join(TH.LAB, "scripts", sid, "script.md")] if TH._safe_slug(sid) else []):
            md = _read(p)
            if md.strip():
                return md
    return ""


def kit_for(rel, vertical=False):
    """-> (kit, source): the Autopilot run's kit / the project's autopilot.json kit ("autopilot"), a kit from the project's script (the
    Script Reaper's # title, TITLES, DESCRIPTION, TAGS: "script"), else a bare one with the video's name as its title ("none")"""
    slug = rel.split("/")[0]
    r = run_of(rel)
    if r and r.get("kit"):
        return dict(r["kit"]), "autopilot"
    for s in _family(slug):
        k = (_j(os.path.join(PROJ, s, "autopilot.json"), {}) or {}).get("kit")
        if isinstance(k, dict) and k:
            return dict(k), "autopilot"
    md = _script_md(slug)
    if md:
        from studio import autopilot as AP
        return (AP.kit_from_short(md) if vertical else AP.kit_from_script(md)), "script"
    job = _j(os.path.join(PROJ, slug, "job.json"), {}) or {}
    t = job.get("title") or (_j(os.path.join(PROJ, slug, "doc.json"), {}) or {}).get("title") or slug.replace("-", " ").replace("_", " ")
    return {"title": str(t), "variants": [], "description": "", "tags": []}, "none"


def thumb_of(slug):
    """the newest finished thumbnail of the project (studio/thumbnail.py's folder) -> {name, path, bytes, mtime, w, h, url}, else None"""
    made = TH.made(slug)
    if not made:
        return None
    t = dict(made[0])
    t["w"] = t["h"] = 0
    try:
        from PIL import Image
        with Image.open(t["path"]) as im:
            t["w"], t["h"] = im.size
    except Exception:  # noqa: BLE001 - unreadable: the size checks are skipped
        pass
    t["url"] = f"/media/{quote(slug)}/out/thumbnail/{quote(t['name'])}?v={int(t['mtime'])}"
    return t


# ------------------------------------------------------------------ YouTube's rules
_TS = re.compile(r"^\s*[(\[]?((?:\d{1,2}:)?\d{1,2}:\d{2})[)\]]?(?=\s|$)\s*(?:[-–—:|.]\s*)?(.*)$")


def _sec(ts):
    p = [int(x) for x in ts.split(":")]
    return p[-1] + 60 * p[-2] + (3600 * p[-3] if len(p) == 3 else 0)


def chapters(desc):
    """[(seconds, "m:ss" as written, name)] - the description's lines that start with a time (YouTube's chapters)"""
    out = []
    for line in (desc or "").splitlines():
        m = _TS.match(line)
        if m:
            out.append((_sec(m.group(1)), m.group(1), m.group(2).strip()))
    return out


def tag_chars(tags):
    """YouTube's count of the tags field: every tag + 2 for the quotation marks of a tag with a space + the commas between them"""
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + max(0, len(tags) - 1)


def fit_tags(tags):
    """-> (the tags that fit YouTube's 500 characters in their order, how many were left out); a comma would split a tag in Studio
    and < > are refused, so they become spaces; the same tag twice counts once"""
    out, seen, left = [], set(), 0
    for t in tags or []:
        t = " ".join(re.sub(r"[<>,]", " ", str(t)).split()).strip("#\"' ")
        if not t or t.lower() in seen:
            continue
        seen.add(t.lower())
        if tag_chars(out + [t]) > TAGS_MAX:
            left += 1
            continue
        out.append(t)
    return out, left


def _c(cid, level, **p):
    return {"id": cid, "level": level, "p": p}


def _check_chapters(ch, dur, out):
    """YouTube's chapter rules on [(s, as written, name)] -> check lines (out); True = they will show"""
    bad = len(out)
    if ch[0][0] != 0:
        out.append(_c("chap_first", "bad"))
    if len(ch) < 3:
        out.append(_c("chap_few", "bad", n=len(ch)))
    order = next(((a, b) for a, b in zip(ch, ch[1:]) if b[0] <= a[0]), None)
    if order:
        out.append(_c("chap_order", "bad", a=order[1][1], b=order[0][1]))
    else:
        for i, (s, ts, name) in enumerate(ch):
            end = ch[i + 1][0] if i + 1 < len(ch) else dur
            if end and end - s < CHAP_MIN:
                out.append(_c("chap_short", "bad", name=name or ts, sec=max(0, int(end - s))))
                break
    if dur and ch[-1][0] >= dur:
        out.append(_c("chap_past", "bad", at=ch[-1][1], len=clock(dur)))
    if len(out) == bad:
        out.append(_c("chap_ok", "ok", n=len(ch)))
        return True
    return False


# ------------------------------------------------------------------ the posting time + the next slot
def _hm(s):
    m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", str(s or "").strip())
    return (int(m.group(1)), int(m.group(2))) if m else None


def zone(tz):
    """None = this PC's own time zone; else its ZoneInfo (ValueError "bad_zone": a name this PC cannot read)"""
    if not tz:
        return None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(str(tz))
    except Exception:  # noqa: BLE001 - unknown name, or no time zone data on this PC (Windows without the tzdata package)
        raise ValueError("bad_zone") from None


def offset_zone(s):
    """a time zone as YouTube Studio's schedule shows it: "-6", "-06:00", "+5:30", "GMT-6", "UTC+1", "GMT" -> a fixed zone
    (ValueError "bad_zone")"""
    t = re.sub(r"^(GMT|UTC)", "", str(s or "").strip().upper().replace("−", "-").replace(" ", ""))
    if t in ("", "0", "+0", "-0", "Z"):
        return _dt.timezone.utc
    m = re.fullmatch(r"([+-]?)(\d{1,2})(?::?(\d{2}))?", t)
    if not m or int(m.group(2)) > 14 or int(m.group(3) or 0) >= 60:
        raise ValueError("bad_zone")
    off = _dt.timedelta(hours=int(m.group(2)), minutes=int(m.group(3) or 0))
    return _dt.timezone(-off if m.group(1) == "-" else off)


def settings():
    """the posting time of every video: {time: "HH:MM", tz: "" (this PC's time zone) | "Area/City"}"""
    s = _j(os.path.join(D, "settings.json"), {}) or {}
    hm = _hm(s.get("time"))
    return {"time": f"{hm[0]:02d}:{hm[1]:02d}" if hm else DEFAULT_TIME, "tz": s.get("tz") if isinstance(s.get("tz"), str) else ""}


def save_settings(tm=None, tz=None):
    """None = keep; tm "HH:MM" (ValueError "bad_time"); tz "" / "local" = this PC's time zone, else a name it can read ("bad_zone")"""
    s = settings()
    if tm is not None:
        hm = _hm(tm)
        if not hm:
            raise ValueError("bad_time")
        s["time"] = f"{hm[0]:02d}:{hm[1]:02d}"
    if tz is not None:
        tz = str(tz).strip()
        tz = "" if tz.lower() in ("local", "pc") else tz
        zone(tz)
        s["tz"] = tz
    JIO.write_json(os.path.join(D, "settings.json"), s)
    return s


def _day(ts, z):
    return (_dt.datetime.fromtimestamp(ts, z) if z else _dt.datetime.fromtimestamp(ts)).date()


def _at(day, h, m, z):
    """the posting time on that day -> epoch s (z None = this PC's time zone, its summer time included)"""
    if z is None:
        return time.mktime((day.year, day.month, day.day, h, m, 0, 0, 0, -1))
    return _dt.datetime(day.year, day.month, day.day, h, m, tzinfo=z).timestamp()


def _post_json(slug):
    return os.path.join(PROJ, slug, "out", "post.json")


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def taken_days(z, skip=None, now=None):
    """the days (in the posting time zone) that already have a video marked or queued for their slot - `skip` (a video) left out"""
    now = time.time() if now is None else now
    out = set()
    try:
        slugs = os.listdir(PROJ)
    except OSError:
        return out
    for s in slugs:
        p = _post_json(s)
        if not os.path.isfile(p):
            continue
        pj = _j(p, {})
        for f, e in (pj.items() if isinstance(pj, dict) else []):
            if not isinstance(e, dict) or f"{s}/out/{f}" == skip:
                continue
            w = e.get("want") if isinstance(e.get("want"), dict) else {}
            for at in (e.get("slot"), None if e.get("link") else w.get("slot")):
                if _num(at) and at > now - 86400:
                    out.add(_day(at, z))
    return out


def next_slot(now=None, cfg=None, skip=None):
    """the next free upload slot -> {at (epoch s), day, time, tz, today, zone_ok} (zone_ok False: the saved time zone cannot be read
    on this PC any more - this PC's own is used)"""
    cfg = cfg or settings()
    h, m = _hm(cfg.get("time")) or _hm(DEFAULT_TIME)
    try:
        z, zok = zone(cfg.get("tz")), True
    except ValueError:
        z, zok = None, False
    now = time.time() if now is None else now
    taken = taken_days(z, skip, now)
    first = _day(now, z)
    for i in range(0, 400):
        d = first + _dt.timedelta(days=i)
        at = _at(d, h, m, z)
        if at < now + LEAD or d in taken:
            continue
        return {"at": at, "day": d.isoformat(), "time": f"{h:02d}:{m:02d}", "tz": cfg.get("tz") or "" if zok else "", "today": i == 0,
                "zone_ok": zok}
    return None


# ------------------------------------------------------------------ the member's answers to YouTube's questions
def _up_file():
    return os.path.join(D, "upload.json")


def _profile(p):
    return " ".join(str(p).split())[:80] if isinstance(p, (str, int)) and not isinstance(p, bool) else ""


_CID = re.compile(r"UC[\w-]{22}")                    # a YouTube channel id (the channel a sign-in belongs to)


def cid_ok(c):
    """a channel id as upload.json may keep it ("UC" + 22 characters) -> itself, else None"""
    return c if isinstance(c, str) and _CID.fullmatch(c) else None


def _cs(c):
    return c.strip() if isinstance(c, str) and c.strip() else ""


def _ap_raw():
    """Autopilot's state.json, read-only (the copy autopilot.channels() reads) - {} without Autopilot"""
    try:
        from studio import autopilot as AP
        raw = AP._raw_state()
        return raw if isinstance(raw, dict) else {}
    except Exception:  # noqa: BLE001 - My videos works without Autopilot
        return {}


def _ap_now(raw=None):
    """the channel Autopilot makes videos for now (its cid), else "" """
    raw = _ap_raw() if raw is None else raw
    return _cs((raw.get("channel") or {}).get("cid"))


def _old_cid(raw=None):
    """the channel an answers file without its own "cid" (saved before 2026-11-22) belongs to: the channel Autopilot worked for at the
    first channel switch since (Autopilot's state "post_cid": keep_for_switch), else the one it works for now, else "" """
    raw = _ap_raw() if raw is None else raw
    return _cs(raw.get("post_cid")) or _ap_now(raw)


def _answers_of(a):
    """upload.json as it was read -> the answers (anything unknown dropped, every value checked)"""
    a = a if isinstance(a, dict) else {}
    out = {k: a.get(k) if a.get(k) in ("yes", "no") else "" for k in ANSWERS}
    out["auto"] = a.get("auto") is True
    out["read"] = a.get("read") is True                    # Claude may read their YouTube Studio numbers (Autopilot; off until they say)
    out["browser"] = a.get("browser") if a.get("browser") in BROWSERS else ""
    out["profile"] = _profile(a.get("profile"))
    out["cid"] = cid_ok(a.get("cid")) or ""                # the channel the browser + profile belong to ("" = an older file: answers())
    if out["auto"] and _num(a.get("auto_at")):
        out["auto_at"] = float(a["auto_at"])           # when the member turned the Autopilot upload setting on (queue(): only the
    #                                                    videos that got ready after it go up by themselves)
    if _epoch(a):                                      # how many times it went on - kept while it is off, so the next on is a new
        out["auto_n"] = _epoch(a)                      # one: the setting's own yeses count under their own switch-on only (_auto_yes)
    return out


def _epoch(a):
    """the Autopilot upload setting's switch-on count in answers a (auto_n; 0 = never counted: a file from before 2026-11-23)"""
    n = (a or {}).get("auto_n")
    return n if isinstance(n, int) and not isinstance(n, bool) and n > 0 else 0


def _next_epoch(a):
    """the count of a new switch-on: the last one + 1 - a file that never counted one starts at a random number (a yes the setting
    gave under an answers file deleted since never matches the new file's count)"""
    return _epoch(a) + 1 if _epoch(a) else secrets.randbelow(2 ** 31 - 2) + 1


def answers():
    """the member's own answers + how Claude uploads for them: {kids, altered, paid: "yes" | "no" | "" (not answered), auto (the
    member's Autopilot upload setting, off unless they turn it on), auto_at (when they turned it on), browser: where the channel is
    signed in (BROWSERS | ""), profile: the AdsPower profile's name or number, cid: the channel that browser + profile belong to (an
    older file without one: _old_cid() - the Autopilot channel's, the one before a switch once Autopilot switched)}"""
    a = _answers_of(_j(_up_file(), {}) or {})
    if not a["cid"]:
        a["cid"] = _old_cid()
    return a


def _yn(v):
    if isinstance(v, bool):
        return "yes" if v else "no"
    v = str(v).strip().lower()
    v = {"true": "yes", "on": "yes", "1": "yes", "false": "no", "off": "no", "0": "no"}.get(v, v)
    if v not in ("yes", "no", ""):
        raise ValueError("bad_answer")
    return v


def _auto_from():
    """the moment the Autopilot upload setting counts from when it goes on (auto_at): now - or the newest ready time of a ready
    Autopilot run (every channel's) when that is later (2026-11-23 clock hardening: a run that got ready while this PC's clock ran
    ahead never passes for one that got ready after the setting went on: every video ready at that moment waits for the member's
    yes - queue() asks when ready_at <= auto_at)"""
    newest = max((r["ready_at"] for r in _runs() if r.get("stage") == "ready" and _num(r.get("ready_at"))), default=0)
    return max(time.time(), newest)


def save_answers(kids=None, altered=None, paid=None, auto=None, browser=None, profile=None, read=None, cid=None, form=False):
    """None = keep. kids / altered / paid "yes" | "no" | "" (ValueError "bad_answer"); auto / read True / False / "on" / "off" (auto on
    needs the three answers: ValueError "no_answers"); browser one of BROWSERS or "" (ValueError "bad_browser"); profile the AdsPower
    profile's name or number. Only the member's own answers. One read-modify-write under the file's lock, its read strict (2026-11-22
    review: a read Windows refused for a moment answered {} and the write after it wiped the member's answers - now the file behind 4
    switches): a read that stays refused raises, upload.json untouched. auto turned on (from off) = auto_at now (_auto_from: or a
    ready run's later ready time).
    cid = the channel the sign-in is said for (ValueError "bad_channel": not a channel id); None = the channel Autopilot makes videos
    for now. The sign-in given (browser / profile) = "cid" becomes that channel (2026-11-22: a 2-channel member's videos went up
    through the other channel's profile); form = a page form that sends the saved sign-in back with every save - "cid" changes only
    with a NEW sign-in there (an unchanged one is never moved to another channel). A file without "cid" gets the one it reads as.
    The sign-in moved to another channel with no profile given: the old one's AdsPower profile is dropped (it is not this channel's)."""
    if cid is not None and not cid_ok(cid):
        raise ValueError("bad_channel")
    p = _up_file()
    with JIO.locked(p):
        a = _answers_of(JIO.read_json(p, {}, strict=True) or {})
        was, where = a["auto"], (a["browser"], a["profile"])
        for k, v in (("kids", kids), ("altered", altered), ("paid", paid)):
            if v is not None:
                a[k] = _yn(v)
        if auto is not None:
            a["auto"] = _yn(auto) == "yes"
        if read is not None:
            a["read"] = _yn(read) == "yes"
        if browser is not None:
            b = str(browser).strip().lower()
            if b not in BROWSERS + ("",):
                raise ValueError("bad_browser")
            a["browser"] = b
        if profile is not None:
            a["profile"] = _profile(profile)
        if (browser is not None or profile is not None) and (not form or (a["browser"], a["profile"]) != where):
            new = cid or cid_ok(_ap_now()) or ""           # where a channel is signed in, said for THAT channel
            if profile is None and new and new != (a["cid"] or cid_ok(_old_cid()) or ""):
                a["profile"] = ""                          # (moved to another channel: the old one's AdsPower profile is not its)
            a["cid"] = new
        if not a["cid"]:
            a["cid"] = cid_ok(_old_cid()) or ""            # an older file: the channel it reads as, written down
        if auto is not None and a["auto"] and missing_answers(a):
            raise ValueError("no_answers")                 # the Autopilot switch (its page, 2026-11-20) turns on only once YouTube's
        if a["auto"] and (not was or "auto_at" not in a):  # three questions have the member's own answers
            a["auto_at"] = _auto_from()                    # (on now: only the videos ready from now on go up by themselves)
            a["auto_n"] = _next_epoch(a)                   # (a new switch-on: the setting's yeses of an earlier one never count again -
        elif not a["auto"]:                                #  its own count, never the PC's clock: the 2026-11-23 review)
            a.pop("auto_at", None)
        JIO.write_json(p, a)
    return a


def missing_answers(a=None, w=None):
    """YouTube's questions still without the member's answer for this upload (altered: the video's own answer on the queue first)"""
    a = a or answers()
    alt = (w or {}).get("altered") or a["altered"]
    return [k for k in ANSWERS if not (alt if k == "altered" else a[k])]


# ------------------------------------------------------------------ marks: scheduled / posted / on the queue
_YT = re.compile(r"(?:youtu\.be/|[?&]v=|/shorts/|/live/|/embed/|/video/)([\w-]{11})(?![\w-])")


def video_id(link):
    """a YouTube link (youtu.be, watch?v=, shorts, live, Studio's /video/<id>/edit) or a bare 11-character id -> the id, else None"""
    s = str(link or "").strip()
    if re.fullmatch(r"[\w-]{11}", s):
        return s
    m = _YT.search(s)
    return m.group(1) if m and "youtu" in s.lower() else None


def mark_of(rel):
    slug, _, f = rel.split("/")
    pj = _j(_post_json(slug), {})
    e = pj.get(f) if isinstance(pj, dict) else None
    return e if isinstance(e, dict) else {}


def _edit(rel, fn):
    """change one video's entry of projects/<slug>/out/post.json: fn(a copy of the entry) -> the new entry ({} = forget it)"""
    slug, _, f = rel.split("/")
    p = _post_json(slug)
    pj = _j(p, {})
    pj = pj if isinstance(pj, dict) else {}
    e = fn(dict(pj.get(f) or {}))
    if e:
        pj[f] = e
    else:
        pj.pop(f, None)
    if pj:
        JIO.write_json(p, pj)
    elif os.path.exists(p):
        os.remove(p)
    return pj.get(f) or {}


def mark(rel, slot=None, link=None, clear=False, uploaded=False):
    """remember the video as scheduled (slot: epoch s) and / or posted (link; ValueError "no_link": not a YouTube link); clear =
    forget all of it. Scheduled or posted takes it off the queue (uploaded: Claude did it - "up"). An Autopilot video's link is tied
    to its tracker too (autopilot.posted)"""
    vid = None
    if link is not None and not clear:
        vid = video_id(link)
        if not vid:
            raise ValueError("no_link")
        r = run_of(rel)
        if r:
            from studio import autopilot as AP
            AP.posted(r["id"], f"https://youtu.be/{vid}")

    def fn(e):
        if clear:
            return {}
        if slot is not None:
            e["slot"] = float(slot)
        if vid:
            e["link"], e["vid"] = f"https://youtu.be/{vid}", vid
        if slot is not None or vid:
            w = e.pop("want", None)
            e.pop("nope", None)
            if uploaded:
                e["up"] = {"by": (w or {}).get("by") or "chat", "at": time.time()}
        e["at"] = time.time()
        return e
    return _edit(rel, fn)


def want(rel, by="page", altered=None, now=None, n=None):
    """the member's yes to an upload by Claude (by "page" = the box's "Upload it for me", "chat" = their yes in chat to the plan,
    "autopilot" = their own Autopilot upload setting) -> on the queue, the next free slot kept for it. altered: this video's own
    answer (realistic re-enactments). by "autopilot" keeps the setting's switch-on count it was given under (n: queue()'s, read with
    its decision; None = the saved one) - it counts under that switch-on only (_auto_yes). ValueError: "gone" (no finished video),
    "not_ready" (a FIX line - YouTube would refuse it), "posted" (scheduled or posted already), "no_answers" (a question of YouTube's
    not answered yet), "bad_answer"."""
    if by not in UP_BY:
        raise ValueError("bad_answer")
    altered = "" if altered is None else _yn(altered)
    if not rel_ok(rel):
        raise ValueError("gone")
    d = dry_run(rel, now)
    if d["level"] == "bad":
        raise ValueError("not_ready")
    mk = d["mark"]
    if mk.get("link") or mk.get("slot"):
        raise ValueError("posted")
    w = {"by": by, "at": time.time(), "altered": altered}
    if by == "autopilot":
        w["n"] = n if isinstance(n, int) and not isinstance(n, bool) else _epoch(answers())
    if missing_answers(None, w):
        raise ValueError("no_answers")
    old = mk.get("want") if isinstance(mk.get("want"), dict) else {}
    now_ = time.time() if now is None else now
    if _num(old.get("slot")) and old["slot"] >= now_ + LEAD:
        w["slot"] = old["slot"]
    else:
        s = next_slot(now, skip=rel)
        w["slot"] = s and s["at"]

    def fn(e):
        e.pop("nope", None)
        e["want"] = w
        return e
    return _edit(rel, fn)


def cancel(rel):
    """take the video off the queue - "nope", so the member's Autopilot upload setting does not put it back (ValueError "gone")"""
    if not rel_ok(rel):
        raise ValueError("gone")

    def fn(e):
        e.pop("want", None)
        e["nope"] = time.time()
        return e
    return _edit(rel, fn)


def _auto_since(a):
    """when the member turned the Autopilot upload setting on (answers auto_at). A setting turned on before that was kept
    (2026-11-22): from the first queue() after the update - written once, under the file's lock - so only the videos that get
    ready from then on go up by themselves; that first queue() is a new switch-on (auto_n + 1: none of the setting's earlier yeses
    counts - 2026-11-23 review). a (the caller's answers) gets the file's auto_at / auto_n"""
    if _num(a.get("auto_at")):
        return a["auto_at"]
    p = _up_file()
    with JIO.locked(p):
        b = _answers_of(JIO.read_json(p, {}, strict=True) or {})
        if not b["auto"]:
            return time.time()
        if not _num(b.get("auto_at")):
            b["auto_at"] = _auto_from()                    # (now, or a ready run's later ready time: the clock hardening)
            b["auto_n"] = _next_epoch(b)
            b["cid"] = b["cid"] or cid_ok(_old_cid()) or ""   # (and the channel an older file reads as, written down the same way)
            JIO.write_json(p, b)
    a["auto_at"], a["auto_n"] = b["auto_at"], _epoch(b)
    return b["auto_at"]


# ------------------------------------------------------------------ the channel a sign-in belongs to (2026-11-22, Part 0 of the member
# suggestions' item 1: a 2-channel member pressed "Make videos for this channel instead" and the new channel's videos were planned with
# the old channel's browser profile - they went up on the wrong one of their channels)
def keep_for_switch(st, old_cid):
    """Autopilot switches its channel (studio/aptrack.py switch_in; st = its state, changed in place and saved by the switch): an
    answers file from before 2026-11-22 (no "cid") stays with the channel Autopilot worked for until now - pinned in Autopilot's own
    state ("post_cid", the first switch only: _old_cid), never written into upload.json - so no switch moves the member's sign-in to
    the new channel (the switch's note says so: switch_words). Nothing when no answers are saved or they name their channel. A read
    of upload.json that stays refused stops the switch (SystemExit, nothing changed): never a sign-in moved by a refused read."""
    if not _cs(old_cid) or _cs(st.get("post_cid")):
        return
    try:
        raw = JIO.read_json(_up_file(), None, strict=True)
    except OSError:
        raise SystemExit("Your Post on YouTube answers could not be read just now (another step was saving them) - nothing was "
                         "switched: try again in a moment.") from None
    if isinstance(raw, dict) and not _answers_of(raw)["cid"]:
        st["post_cid"] = old_cid


def chan(cid):
    """a channel id -> {cid, name, handle} (Autopilot's record of it, tracked or archived - name / handle "" when it has none), None
    without an id"""
    cid = _cs(cid)
    if not cid:
        return None
    rec = None
    try:
        from studio import autopilot as AP
        rec, _ = AP._rec_of(cid)
    except Exception:  # noqa: BLE001 - My videos works without Autopilot
        pass
    rec = rec or {}
    h = _cs(rec.get("handle"))
    return {"cid": cid, "name": _cs(rec.get("name")), "handle": h if not h or h.startswith("@") else "@" + h}


def chan_words(c):
    """{cid, name, handle} -> "Mega Stories (@megastories)" (the name and the handle, else whichever it has, else the id)"""
    if not c:
        return ""
    n, h = c.get("name") or "", c.get("handle") or ""
    return f"{n} ({h})" if n and h else n or h or c.get("cid") or ""


def _run_ch(r):
    """the channel an Autopilot run was made for (autopilot._run_cid) - None without a run (a plain My videos project)"""
    if not r:
        return None
    try:
        from studio import autopilot as AP
        return _cs(AP._run_cid(r)) or None
    except Exception:  # noqa: BLE001 - My videos works without Autopilot
        return _cs(r.get("cid")) or None


def video_channel(rel):
    """the channel a finished video was made for: its Autopilot run's - None for a plain My videos project (no channel id)"""
    return _run_ch(run_of(rel)) if rel else None


def switch_words(cid, a=None):
    """posting is set up (a saved sign-in, or the member's Autopilot setting) for ANOTHER channel than cid -> {"old", "name"}: the
    words of the page's post.ch.stays (a channel switch's note) and post.ap.other_channel (the dashboard, the box, queue's WAITS FOR
    THE SIGN-IN, plan's other_channel) - else None (nothing saved, or it is cid's own)"""
    a = a or answers()
    cid = _cs(cid)
    if not cid or not a.get("cid") or a["cid"] == cid or not (a.get("browser") or a.get("auto")):
        return None
    return {"old": chan_words(chan(a["cid"])), "name": chan_words(chan(cid))}


def channel_ref(ref):
    """--channel <cid | @handle | name | link> -> the id of one of the member's channels on this PC (tracked or archived), else
    SystemExit (a typed channel never becomes a sign-in's channel unless Autopilot knows it)"""
    ref = str(ref or "").strip()
    c = None
    try:
        from studio import autopilot as AP, aptrack as APT
        raw = AP._raw_state()
        c = APT._find(ref, AP.channels(raw) + [x for x in raw.get("archived") or [] if isinstance(x, dict) and x.get("cid")])
    except Exception:  # noqa: BLE001 - My videos works without Autopilot
        pass
    if c and cid_ok(c.get("cid")):
        return c["cid"]
    raise SystemExit(f"no channel {ref!r} of yours on this PC - `python -m studio.autopilot channels` lists them (give its id, "
                     "@handle or name)")


def _ap_channel():
    """(the channel Autopilot makes videos for now - its cid, autopilot._run_cid) - (None, None) while Autopilot is not set up or
    its settings cannot be read this instant (then nothing is queued by itself: the next queue() takes it)"""
    try:
        from studio import autopilot as AP
        st = AP._read_state()
        if isinstance(st, AP._Unread):
            return None, None
        return (st.get("channel") or {}).get("cid"), AP._run_cid
    except Exception:  # noqa: BLE001 - My videos works without Autopilot
        return None, None


def _auto_yes(w, r, a, since=None, ch=None):
    """a yes the member's Autopilot upload setting gave (want by "autopilot") still counts - checked when it is USED (queue()'s
    waiting list, plan()), not only when queue() gave it - only while the setting is on, for a video (its run r) made for the channel
    Autopilot works on now, given after the setting last went on (2026-11-22 re-review of aaba335: a video queued for channel A went
    up on channel B after a switch; one queued before off -> on came back with no yes). The same rule as queue()'s own step (A5:
    the Autopilot channel's runs, ready after auto_at); the run's channel = autopilot._run_cid, as everywhere here (the sign-in's
    channel is the other rule: switch_words). since / ch: queue()'s own _auto_since() / _ap_channel(), read once.
    "After the setting last went on" = under that very switch-on: the yes's n is the setting's auto_n (2026-11-23 review: an off -> on
    with the PC's clock put back made an old yes, stamped while the clock ran ahead, newer than the new auto_at - it went up again with
    no yes; and an auto_at ahead of the clock cancelled the yes queue() had just given). A yes from before that (no n): its time, as
    before - only while the setting was never counted (an off -> on since, or an older file's first queue(): never again)"""
    if not a["auto"]:
        return False
    cid, run_cid = _ap_channel() if ch is None else ch
    if not (cid and r and run_cid(r) == cid):
        return False
    n = (w or {}).get("n")
    if isinstance(n, int) and not isinstance(n, bool) and _num(a.get("auto_at")):
        return n == _epoch(a)
    since = _auto_since(a) if since is None else since
    return bool(not _epoch(a) and _num((w or {}).get("at")) and w["at"] >= since)


def queue(now=None):
    """-> {"waiting": [{video, by, at, slot, run, there}] (the oldest yes first), "held": [{video, code[, vid]}], "ask": [{video, run,
    title, ready_at, why[, by, channel, ap, post_for]}]}. With the member's Autopilot upload setting on, each ready Autopilot video that
    is not posted, scheduled, waiting or taken off ("nope") is put on the queue first (by "autopilot") - only one made for the channel
    Autopilot works on now AND ready after the member turned the setting on (answers auto_at; 2026-11-22 review: turning it on queued
    every old ready run, another channel's too) AND of the channel the saved sign-in belongs to (answers cid). One it cannot take (a FIX
    line, a question not answered) is "held" with the reason; an older ready one of that channel is in "ask" (why "before"; ready
    at the moment auto_at names counts as older - _auto_from; a run remade and finished again since: its first ready time,
    Autopilot's ready_first), and so is one whose ready time is later than this PC's clock by over
    CLOCK_S (why "clock": the clock moved, nothing proves when it got ready - 2026-11-23): it waits for the member's own yes for that
    video (`want`); one whose channel is not the sign-in's (why "sign_in": "Make videos for this
    channel instead" moved Autopilot, the sign-in stayed) is in "ask" too, with both channels: it waits until the member says where
    its channel is signed in (`answers --channel`); another channel's ready videos are never put on it. A yes the setting gave earlier
    counts only while _auto_yes() holds (re-checked here, and in plan()): else it is in "ask" too, by "autopilot" (why "other_channel":
    queued for a channel Autopilot does not work on now; "before": queued before the setting last went on) - never "waiting".
    A yes whose Autopilot run is posted already (its ready card's link / the tracker) is held "posted" with its YouTube id (vid): plan()
    refuses it, `done <video> --link https://youtu.be/<vid>` writes it here and drops the yes."""
    held, ask = [], []
    a = answers()
    since, ch = None, (None, None)
    if a["auto"]:
        since = _auto_since(a)
        ch = _ap_channel()
        cid, run_cid = ch
        for r in _runs() if cid else []:
            rel = str(r.get("video") or "").replace("\\", "/")
            if r.get("stage") != "ready" or r.get("posted") or not rel_ok(rel):
                continue
            m = mark_of(rel)
            if m.get("want") or m.get("slot") or m.get("link") or m.get("nope"):
                continue
            if run_cid(r) != cid:
                continue                                   # made for another channel: never by the setting
            ready_at = r.get("ready_at") if _num(r.get("ready_at")) else 0
            first = r.get("ready_first") if _num(r.get("ready_first")) else ready_at   # (a remade run: when it was FIRST ready)
            x = {"video": rel, "run": r.get("id"), "title": (r.get("kit") or {}).get("title") or "", "ready_at": ready_at or None}
            if min(first, ready_at) <= since:              # ready before the member turned it on (or that moment) - remade and
                ask.append(dict(x, why="before"))          # finished again since, too (2026-11-23 review): their yes for THIS video
                continue                                   # first
            if ready_at > time.time() + CLOCK_S:           # (2026-11-23 clock hardening) a ready time ahead of this PC's clock: no
                ask.append(dict(x, why="clock"))           # proof it got ready after the setting went on - their yes first
                continue
            if switch_words(run_cid(r), a):                # the sign-in is another channel's (the channel switched, the sign-in did
                ask.append(dict(x, why="sign_in", channel=chan(run_cid(r)), post_for=chan(a["cid"])))   # not): never up there
                continue
            try:
                want(rel, by="autopilot", now=now, n=_epoch(a))   # (under this switch-on: _auto_yes counts it, whatever the clock)
            except ValueError as e:
                held.append({"video": rel, "code": str(e)})
    out = []
    try:
        slugs = sorted(os.listdir(PROJ))
    except OSError:
        slugs = []
    for s in slugs:
        p = _post_json(s)
        pj = _j(p, {}) if os.path.isfile(p) else {}
        for f, e in (pj.items() if isinstance(pj, dict) else []):
            w = e.get("want") if isinstance(e, dict) else None
            if isinstance(w, dict) and not e.get("link"):
                rel = f"{s}/out/{f}"
                r = run_of(rel) or {}
                if r.get("posted"):                    # (Autopilot has it as posted: plan() refuses it every time - never "waiting")
                    held.append({"video": rel, "code": "posted", "vid": (r["posted"] or {}).get("vid")})
                    continue
                if w.get("by") == "autopilot" and a["auto"] and not _auto_yes(w, r, a, since, ch):
                    other = bool(r and ch[0] and ch[1](r) != ch[0])     # (the setting's yes no longer covers it: never "waiting")
                    ask.append({"video": rel, "run": r.get("id"), "title": (r.get("kit") or {}).get("title") or "",
                                "ready_at": r.get("ready_at") if _num(r.get("ready_at")) else None, "by": "autopilot",
                                "why": "other_channel" if other else "before", "channel": chan(_run_ch(r)), "ap": chan(ch[0])})
                    continue
                out.append({"video": rel, "by": w.get("by"), "at": w.get("at"), "slot": w.get("slot"),
                            "run": r.get("id"), "there": bool(rel_ok(rel))})
    out.sort(key=lambda x: x.get("at") or 0)
    return {"waiting": out, "held": held, "ask": ask}


def _card_checks(slug, path, frames=False):
    """(2026-11-23, the owner's yacht video: 34 shots showed a dark card with the planner's search note on it) the final card gate
    (studio/cardgate.py) on the file the box shows -> its check lines: cards_left (FIX - N shots show a dark text card where footage
    should be), cards_stale (FIX - the file was made from an older render: a sound pass before the last render or join),
    cards_unchecked (WARN - made before the check and its part pages are gone: plan() looks at its frames). [] = none, or not a
    long b-roll video. The check itself failing never blocks a post"""
    try:
        from studio import cardgate as CG
        v = CG.verdict(slug, path, frames=frames)
    except Exception:                              # noqa: BLE001
        return []
    if not v:
        return []
    shots = []
    for r in v["hard"]:
        if not str(r.get("why", "")).startswith("stale"):
            for i in r.get("ids") or [r.get("id")]:
                if i is not None and i not in shots:
                    shots.append(i)
    out = [_c("cards_left", "bad", n=len(shots), ids=", ".join(map(str, shots)))] if shots else []
    if any(str(r.get("why", "")).startswith("stale") for r in v["hard"]):
        out.append(_c("cards_stale", "bad"))
    if not out and v.get("unchecked"):
        out.append(_c("cards_unchecked", "warn"))
    return out


# ------------------------------------------------------------------ the dry run
def dry_run(rel, now=None):
    """everything the page / the console shows for one finished video - nothing is sent anywhere:
    {video, name, seconds, w, h, mb, vertical, short, source, run, channel, post_for, post_other, kit, thumb, checks [{id, level, p}],
    level, settings, answers, slot, mark, would_post}. kit.description = the text to paste (chapters / a Short's hashtags included),
    kit.tags = the tags that fit. channel = the channel an Autopilot video was made for ({cid, name, handle}; None = a plain My videos
    project); post_for / post_other = the channel the saved sign-in belongs to + the words of post.ap.other_channel when posting is
    set up for ANOTHER channel (plan refuses it: other_channel), else None."""
    cfg, a = settings(), answers()
    base = {"video": rel, "settings": cfg, "answers": a, "slot": next_slot(now, cfg, skip=rel), "mark": {}, "kit": {}, "thumb": None}
    path = rel_ok(rel)
    if not path:
        return base | {"checks": [_c("video_missing", "bad")], "level": "bad"}
    slug = rel.split("/")[0]
    dur, w, h = probe(path)
    size = os.path.getsize(path)
    vertical = bool(w and h and h >= w)
    short = vertical and 0 < dur <= SHORT_S
    kit, source = kit_for(rel, vertical=vertical)
    r = run_of(rel)
    out = [_c("video_ok", "ok", name=os.path.basename(path), len=clock(dur), w=w, h=h, mb=max(1, round(size / 1e6))) if dur and w else
           _c("video_unread", "warn", name=os.path.basename(path))]
    if dur > LONG_S:
        out.append(_c("long_verify", "warn", min=int(dur // 60)))
    if short:
        out.append(_c("short_ok", "ok", sec=int(round(dur))))
    elif vertical and dur > SHORT_S:
        out.append(_c("short_long", "warn", sec=int(round(dur))))
    out += _card_checks(slug, path)                # (2026-11-23) a dark text card where footage should be: never posted
    # the title (+ the A/B titles)
    title = " ".join(str(kit.get("title") or "").split())
    if not title:
        out.append(_c("title_missing", "bad"))
    elif len(title) > TITLE_MAX:
        out.append(_c("title_long", "bad", n=len(title)))
    if re.search(r"[<>]", title):
        out.append(_c("title_brackets", "bad"))
    if title and len(title) <= TITLE_MAX and not re.search(r"[<>]", title):
        out.append(_c("title_ok", "ok", n=len(title)))
    variants = [" ".join(str(v).split()) for v in (kit.get("variants") or []) if str(v).strip()]
    for i, v in enumerate(variants, 1):
        if len(v) > TITLE_MAX or re.search(r"[<>]", v):
            out.append(_c("variant_bad", "warn", i=i, n=len(v)))
    # the description (+ chapters on the REAL voice-over, + a Short's hashtags)
    desc, added = str(kit.get("description") or "").strip(), False
    if source == "script":                         # the project's own copy first: studio.chapters re-times its chapter block
        desc = next((t for t in (_read(os.path.join(PROJ, s, "DESCRIPTION.txt")).strip() for s in _family(slug)) if t), "") or desc
    if not vertical:
        real = _read(os.path.join(PROJ, slug, "out", "CHAPTERS.txt")).strip()
        if chapters(real) and [c[0] for c in chapters(real)] != [c[0] for c in chapters(desc)]:
            from studio import chapters as CH       # the script's chapter times are estimates (its beat minutes): the real ones win
            desc, added = CH.into_description(desc, real).strip(), True
    ch = chapters(desc)
    tags_h = [h_ for h_ in (kit.get("hashtags") or []) if isinstance(h_, str) and h_.strip()]
    if tags_h and not re.search(r"(^|\s)#\w", desc):
        desc = (desc + "\n\n" + " ".join(tags_h)).strip()
    nb = len(desc.encode("utf-8"))
    if not desc:
        out.append(_c("desc_missing", "warn"))
    elif nb > DESC_BYTES:
        out.append(_c("desc_long", "bad", n=nb, max=DESC_BYTES))
    if re.search(r"[<>]", desc):
        out.append(_c("desc_brackets", "bad"))
    if desc and nb <= DESC_BYTES and not re.search(r"[<>]", desc):
        out.append(_c("desc_ok", "ok", n=nb, max=DESC_BYTES))
    if ch:
        if _check_chapters(ch, dur, out) and added:
            out.append(_c("chap_added", "ok"))
    # the tags
    tags, left = fit_tags(kit.get("tags") or [])
    if left:
        out.append(_c("tags_cut", "warn", n=left))
    out.append(_c("tags_ok", "ok", n=len(tags), chars=tag_chars(tags)) if tags else _c("tags_none", "warn"))
    # the thumbnail (a Short: its cover frame in the YouTube app)
    th = None if short else thumb_of(slug)
    if not short:
        if not th:
            out.append(_c("thumb_missing", "warn"))
        else:
            n0 = len(out)
            if th["w"] and th["w"] < THUMB_MIN_W:
                out.append(_c("thumb_small", "bad", w=th["w"]))
            if th["w"] and th["h"] and abs(th["w"] / th["h"] - 16 / 9) > 0.02:
                out.append(_c("thumb_ratio", "warn", w=th["w"], h=th["h"]))
            if th["bytes"] > THUMB_PHONE:
                out.append(_c("thumb_big", "warn", mb=round(th["bytes"] / 1048576, 1)))
            if len(out) == n0:
                out.append(_c("thumb_ok", "ok", name=th["name"], w=th["w"], h=th["h"], kb=th["bytes"] // 1024))
    mk = mark_of(rel)
    slot = base["slot"]
    w_ = mk.get("want") if isinstance(mk.get("want"), dict) else {}
    yn = lambda v: True if v == "yes" else False if v == "no" else None   # noqa: E731 - None = not answered yet
    rc = _run_ch(r)                                # (2026-11-22) the channel it goes on: an Autopilot video's own, never the sign-in's
    other = switch_words(rc, a) if rc else None
    return base | {
        "name": os.path.basename(path), "seconds": dur, "w": w, "h": h, "mb": round(size / 1e6, 1), "vertical": vertical, "short": short,
        "source": source, "run": (r or {}).get("id"), "mark": mk,
        "channel": chan(rc), "post_for": chan(a["cid"]) if other else None, "post_other": other,
        "kit": {"title": title, "variants": variants, "description": desc, "tags": tags, "tags_text": ", ".join(tags),
                "cover": kit.get("cover") or "" if short else ""},
        "thumb": {k: th[k] for k in ("name", "url", "w", "h", "bytes")} if th else None,
        "checks": out, "level": max((c["level"] for c in out), key=LEVELS.get),
        "would_post": {"file": rel, "title": title, "description": desc, "tags": tags,
                       "thumbnail": f"projects/{slug}/out/thumbnail/{th['name']}" if th else None,
                       "made_for_kids": yn(a["kids"]), "altered": yn(w_.get("altered") or a["altered"]), "paid": yn(a["paid"]),
                       "visibility": "scheduled", "publish_at": mk.get("slot") or w_.get("slot") or (slot or {}).get("at")}}


# ------------------------------------------------------------------ the plan: what Claude types / picks in YouTube Studio
WHY = {"gone": "no finished video at that path",
       "not_ready": "a FIX line above: YouTube would refuse it - fix it first",
       "posted": "it is already scheduled or posted (`done <video> --clear` if that is wrong; an Autopilot video: its ready card's link)",
       "no_yes": "the member has not said yes to this upload: show them this plan; after their yes: python -m studio.videopost want <video>",
       "auto_off": "Autopilot's upload setting queued it, and the member has turned that setting off: ask them",
       "auto_old": "Autopilot's upload setting queued it for another channel, or before the member last turned that setting on: ask "
                   "them about this video (their yes: python -m studio.videopost want <video>)",
       "no_answers": "YouTube's questions not answered yet ({miss}): ask the member, then python -m studio.videopost answers --<question> yes|no",
       "other_channel": "the saved sign-in (where the channel is signed in) is another channel's: ask the member where this video's "
                        "channel is signed in"}
BY = {"page": "the box's \"Upload it for me\" button", "chat": "their yes in chat", "autopilot": "their own Autopilot upload setting"}


def _gmt(d):
    mins = int((d.utcoffset() or _dt.timedelta(0)).total_seconds() // 60)
    h, m = divmod(abs(mins), 60)
    return "GMT" if not mins else f"GMT{'-' if mins < 0 else '+'}{h}" + (f":{m:02d}" if m else "")


def studio_time(ts, z=None):
    """an instant -> how Studio's schedule boxes take it in zone z (None = this PC's): {date "Nov 20, 2026", iso, time "5:00 PM",
    time24 "17:00", gmt "GMT-6"}"""
    d = _dt.datetime.fromtimestamp(ts, z) if z is not None else _dt.datetime.fromtimestamp(ts).astimezone()
    return {"date": f"{MONTHS[d.month - 1]} {d.day}, {d.year}", "iso": d.date().isoformat(),
            "time": f"{d.hour % 12 or 12}:{d.minute:02d} {'AM' if d.hour < 12 else 'PM'}", "time24": f"{d.hour:02d}:{d.minute:02d}",
            "gmt": _gmt(d)}


def _copy_thumb(slug, up):
    """the thumbnail to pick, copied under a short clean name (easy to type in a file box) - the one copy in up/; -> its path, else None"""
    th = thumb_of(slug)
    if not th:
        return None
    ext = os.path.splitext(th["name"])[1].lower() or ".jpg"
    clean = hashlib.sha1(f"{slug}/{th['name']}/{int(th['mtime'])}".encode("utf-8")).hexdigest()[:6] + ext
    for old in os.listdir(up):
        if old != clean and os.path.splitext(old)[1].lower() in (".jpg", ".jpeg", ".png", ".webp"):
            try:
                os.remove(os.path.join(up, old))
            except OSError:
                pass
    dst = os.path.join(up, clean)
    if not os.path.isfile(dst) or os.path.getsize(dst) != th["bytes"]:
        shutil.copyfile(th["path"], dst)
    return dst


def plan(rel, offset=None, now=None):
    """every value Claude types or picks in YouTube Studio for one upload + the files it pastes / picks (library/videopost/up/<slug>/:
    title.txt, description.txt, tags.txt, the thumbnail under a short clean name, plan.json). ok False = do not upload (why: codes of
    WHY). offset: the GMT offset Studio's schedule shows (-6, +5:30): the slot written in that zone too (ValueError "bad_zone").
    channel = the channel the video goes on (an Autopilot video's own run's - "for channel <name> (@handle)"; None = a plain My videos
    project, as before); other_channel = posting is set up for another channel of the member's (post_for): never uploaded there."""
    now = time.time() if now is None else now
    oz = offset_zone(offset) if offset not in (None, "") else None
    d = dry_run(rel, now)
    if not d.get("name"):
        return {"ok": False, "why": ["gone"], "video": rel, "checks": d["checks"], "level": "bad"}
    if any(c["id"] == "cards_unchecked" for c in d["checks"]):   # (2026-11-23) made before the card check, its part pages gone: its
        got = _card_checks(rel.split("/")[0], rel_ok(rel), frames=True)   # frames decide (the card gate) - one that shows a card is
        if any(c["level"] == "bad" for c in got):                # never uploaded
            d["checks"] = [c for c in d["checks"] if c["id"] != "cards_unchecked"] + got
            d["level"] = "bad"
    a = answers()
    mk = d.get("mark") or {}
    w = mk.get("want") if isinstance(mk.get("want"), dict) else None
    why = []
    if d["level"] == "bad":
        why.append("not_ready")
    if _posted(rel, mk):                                   # (an Autopilot video posted by hand: its ready card's link / the tracker)
        why.append("posted")
    if d.get("post_other"):                                # (2026-11-22) the saved sign-in is another channel's: never through it
        why.append("other_channel")
    if not w:
        why.append("no_yes")
    elif w.get("by") == "autopilot" and not a["auto"]:
        why.append("auto_off")
    elif w.get("by") == "autopilot" and not _auto_yes(w, run_of(rel), a):
        why.append("auto_old")                             # (2026-11-22 re-review: another channel's, or before the setting's last on)
    miss = missing_answers(a, w)
    if miss:
        why.append("no_answers")
    slot = (w or {}).get("slot")
    if not _num(slot) or slot < now + LEAD:                # the day kept for it has passed: the next free one
        s = next_slot(now, skip=rel)
        slot = s and s["at"]
        if w and slot and "posted" not in why:
            _edit(rel, lambda e: (e["want"].update(slot=slot), e)[1] if isinstance(e.get("want"), dict) else e)
    cfg = settings()
    try:
        z = zone(cfg["tz"])
    except ValueError:
        z = None
    k, slug = d["kit"], rel.split("/")[0]
    up = os.path.join(D, "up", slug)
    os.makedirs(up, exist_ok=True)
    files = {}
    for name, text in (("title", k["title"]), ("description", k["description"]), ("tags", k["tags_text"])):
        files[name] = os.path.join(up, name + ".txt")
        with open(files[name], "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    if d.get("thumb"):
        files["thumbnail"] = _copy_thumb(slug, up)
    out = {"ok": not why, "why": why, "missing": miss, "video": rel, "path": rel_ok(rel), "name": d["name"], "seconds": d["seconds"],
           "w": d["w"], "h": d["h"], "mb": d["mb"], "short": d["short"], "run": d.get("run"),
           "channel": d.get("channel"), "post_for": d.get("post_for"), "post_other": d.get("post_other"),
           "ap_vid": _ap_vid(rel, mk) if "posted" in why else None,
           "title": k["title"], "variants": k["variants"], "description": k["description"], "tags": k["tags"],
           "tags_text": k["tags_text"], "cover": k.get("cover") or "", "files": files, "thumbnail": files.get("thumbnail"),
           "kids": a["kids"], "altered": (w or {}).get("altered") or a["altered"], "paid": a["paid"],
           "by": (w or {}).get("by") or "", "yes_at": (w or {}).get("at"),
           "slot": slot, "zone": cfg["tz"], "studio": studio_time(slot, z) if slot else None,
           "studio_offset": studio_time(slot, oz) if slot and oz is not None else None,
           "browser": a["browser"], "profile": a["profile"], "checks": d["checks"], "level": d["level"]}
    JIO.write_json(os.path.join(up, "plan.json"), out)
    return out


# ------------------------------------------------------------------ console
def _en(key, **p):
    """the page's English text of a key (app/static/i18n/en.json) with its {params} filled in"""
    if "d" not in _EN:
        _EN["d"] = _j(EN, {}) or {}
    s = _EN["d"].get(key) or key
    for k, v in p.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def _when(ts, cfg):
    try:
        z = zone(cfg.get("tz"))
    except ValueError:
        z = None
    d = _dt.datetime.fromtimestamp(ts, z) if z else _dt.datetime.fromtimestamp(ts)
    return d.strftime("%a %Y-%m-%d %H:%M") + f" ({cfg.get('tz') or 'this PC' + chr(39) + 's time zone'})"


# ------------------------------------------------------------------ the guide: the posting steps in order (phase 0, 2026-11-22)
GUIDE = ("check", "answers", "browser", "look", "yes", "upload")
GUIDE_PAGE = "http://localhost:8765/#post:{video}"                     # (index.html: My videos, that video's Post on YouTube box open)
GUIDE_AP_PAGE = "http://localhost:8765/autopilot"                      # (an Autopilot video with no box in My videos: its ready card's box)
GUIDE_YOURS = {"answers", "browser", "yes"}                            # (only the member: Claude asks, shows where, then waits)
# the yes step is done ONLY by this video's yes said in the chat (want by "chat" - the one yes plan() always accepts): the Autopilot
# setting or a press of the page's "Upload it for me" never ticks it (the studio cannot tell whether the member or Claude pressed it)
_YES_WHY = {"none": "not said yet", "nope": "taken off (Don't upload it)",
            "page": "pressed Upload it for me on the page - ask in the chat",
            "autopilot": "Autopilot's setting queued it - ask in the chat", "off": "the setting is off now"}


def _yes_of(mk, a):
    """the guide's "Your yes" step -> (done, why): done only with a want by "chat" (a done yes = plan() accepts the yes)"""
    w = mk.get("want") if isinstance(mk.get("want"), dict) else None
    if w and w.get("by") == "chat":
        return True, ""
    if not w:
        return False, _YES_WHY["nope" if mk.get("nope") else "none"]
    if w.get("by") == "autopilot":
        return False, _YES_WHY["autopilot"] + ("" if a.get("auto") else "; " + _YES_WHY["off"])
    return False, _YES_WHY["page"]


def _posted(rel, mk):
    """scheduled or posted: post.json's slot / link, or the Autopilot run's own (its ready card's link field, the tracker's title match)"""
    return bool(mk.get("link") or mk.get("slot") or (run_of(rel) or {}).get("posted"))


def _ap_vid(rel, mk):
    """Autopilot has this video as posted (its ready card's link / the tracker's match) while post.json does not -> its YouTube id, else
    None (`done <video> --link https://youtu.be/<id>` writes it here and drops the yes)"""
    if mk.get("link"):
        return None
    return ((run_of(rel) or {}).get("posted") or {}).get("vid") or None


def _sync_line(rel, vid):
    return (f"Autopilot has it as posted (https://youtu.be/{vid}) - python -m studio.videopost done {rel} --link "
            f"https://youtu.be/{vid} writes it here and drops the yes")


def _boxed(rel):
    """My videos draws a Post on YouTube box for this video (index.html: the job's one finished video - never a clip list, a plain
    project with no job.json or another file of the project)"""
    j = _j(os.path.join(PROJ, rel.split("/")[0], "job.json"), {})
    if not isinstance(j, dict):
        return False
    vs = j.get("videos") if isinstance(j.get("videos"), list) else []
    if vs and (len(vs) > 1 or j.get("kind")):
        return False
    return str(j.get("video") or "").replace("\\", "/") == rel


AP_CARDS = 30                                                          # (autopilot.view(): the Autopilot channel's 30 newest runs)


def _ap_card(r):
    """the Autopilot page draws this run's ready card (its Post on YouTube box): stage "ready", made for the Autopilot channel and among
    that channel's AP_CARDS newest runs (autopilot.view()) - else that page has nothing for it (a 2nd channel's video, an older one)"""
    if not r or r.get("stage") != "ready":
        return False
    try:
        from studio import autopilot as AP
        cid = (AP.state().get("channel") or {}).get("cid")
        rs = [x for x in _runs() if not cid or AP._run_cid(x) == cid]
    except Exception:  # noqa: BLE001 - My videos works without Autopilot
        return False
    rs.sort(key=lambda x: -(x.get("created") or 0))
    return any(x.get("id") == r.get("id") for x in rs[:AP_CARDS])


def guide_page(rel):
    """the studio page that shows this video's Post on YouTube box: My videos at it, else the Autopilot page when it draws the video's
    ready card (_ap_card), else none (the guide never shows an empty pane)"""
    if _boxed(rel):
        return GUIDE_PAGE.format(video=quote(rel, safe="/"))
    return GUIDE_AP_PAGE if _ap_card(run_of(rel)) else ""


def _look_ok(rel, look):
    """the final look was made on THIS file (a remade video - another size or time - needs a new look)"""
    path = rel_ok(rel)
    if not path or not isinstance(look, dict):
        return False
    try:
        stt = os.stat(path)
    except OSError:
        return False
    return look.get("size") == stt.st_size and _num(look.get("mtime")) and abs(look["mtime"] - stt.st_mtime) < 2


def looked(rel):
    """Claude looked at the whole finished video (the contact sheets: youtube-post skill) - remembered in post.json "look" for this
    file (ValueError "gone")"""
    path = rel_ok(rel)
    if not path:
        raise ValueError("gone")
    stt = os.stat(path)
    return _edit(rel, lambda e: e | {"look": {"at": time.time(), "size": stt.st_size, "mtime": stt.st_mtime}})


def guide(rel, now=None):
    """the 6 posting steps of one video, in order (the guide next to the chat): {video, name, steps: [{id, state, yours, why, page}],
    next, done, slot, mark}. state: done / now (the first one not done) / wait (locked until the ones before it are done); yours =
    only the member does it (Claude asks, shows where, waits); page = the studio page to show next to the chat ("" = none).
    A video already scheduled or posted (by hand too): every step done. Nothing is changed or sent."""
    d = dry_run(rel, now)
    mk = d.get("mark") or {}
    a = d.get("answers") or answers()
    w = mk.get("want") if isinstance(mk.get("want"), dict) else None
    posted = _posted(rel, mk)
    page = guide_page(rel)
    bad = [c["id"] for c in d.get("checks") or [] if c.get("level") == "bad"]
    miss = missing_answers(a, w)
    ow = d.get("post_other")                           # (2026-11-22) the saved sign-in is another channel's: this one's is not said yet
    where = a["browser"] and (a["browser"] != "adspower" or a["profile"]) and not ow
    bwhy = ("" if where else f"the sign-in of {ow['name']} (Post on YouTube is set up for {ow['old']})" if ow else
            "the AdsPower profile" if a["browser"] == "adspower" else "not said yet")
    yes, ywhy = _yes_of(mk, a)
    have = {"check": (not bad, ", ".join(bad), page), "answers": (not miss, ", ".join(miss), page), "browser": (bool(where), bwhy, ""),
            "look": (_look_ok(rel, mk.get("look")), "", ""), "yes": (yes, ywhy, page), "upload": (posted, "", page)}
    steps, first = [], None
    for i, k in enumerate(GUIDE):
        ok, why, pg = have[k]
        ok = ok or posted
        if not ok and first is None:
            first = i
        steps.append({"id": k, "state": "done" if ok else ("now" if first == i else "wait"), "yours": k in GUIDE_YOURS,
                      "why": "" if ok else why, "page": pg})
    return {"video": rel, "name": d.get("name") or os.path.basename(rel), "steps": steps, "next": None if first is None else GUIDE[first],
            "done": first is None, "slot": d.get("slot"), "mark": mk}


_GUIDE_EN = {"check": "Video check - YouTube's limits (Claude)", "answers": "Your 3 answers - YouTube's questions (yours: the box, or "
             "your own words)", "browser": "Where your channel is signed in - an AdsPower profile, Chrome or Edge (yours)",
             "look": "Final look - a picture of every 15 s of the video, every second of a Short (Claude)", "yes": "Your yes - said in "
             "the chat (typed or a reply button)", "upload": "Upload + schedule (Claude, in your browser) - the link lands on the page"}
_GUIDE_LABEL = {"check": "to fix: ", "answers": "missing: ", "browser": "missing: "}     # (the yes step's why is a sentence of its own)


def _print_guide(g):
    print(f"POSTING STEPS - {g['name']} ({g['video']})")
    print("  (the guide: these 6 in the chat's task list, the page next to the chat, the yes asked with reply buttons)")
    for i, s in enumerate(g["steps"], 1):
        print(f"  {i}. [{s['state']:<4}] {_GUIDE_EN[s['id']]}" + (f" - {_GUIDE_LABEL.get(s['id'], '')}{s['why']}" if s["why"] else ""))
        if s["state"] == "now" and s["page"]:
            print(f"     page: {s['page']}")
    print("next: " + ("nothing - it is scheduled or posted" if g["done"] else g["next"]))


def resolve(ref):
    """a video path, an Autopilot run id or a project slug -> the video path (<slug>/out/<file>.mp4)"""
    ref = str(ref or "").strip().replace("\\", "/")
    if ref.lower().endswith(".mp4"):
        return ref[len("projects/"):] if ref.startswith("projects/") else ref
    r = next((r for r in _runs() if r.get("id") == ref), None)
    if r and r.get("video"):
        return str(r["video"]).replace("\\", "/")
    if TH._safe_slug(ref) and os.path.isdir(os.path.join(PROJ, ref)):
        from studio import premiere as PR
        p = PR._pick_video(ref)
        if p:
            return os.path.relpath(p, PROJ).replace("\\", "/")
    raise SystemExit(f"no finished video for {ref!r}: give its path (<slug>/out/<file>.mp4), its project or its Autopilot run id")


_KIDS = {"yes": "Yes, it's made for kids", "no": "No, it's not made for kids", "": "NOT ANSWERED - ask the member"}
_ALT = {"yes": "Yes (realistic altered or synthetic content)", "no": "No", "": "NOT ANSWERED - ask the member"}
_PAID = {"yes": "Yes (a brand paid for this video)", "no": "No", "": "NOT ANSWERED - ask the member"}   # Studio asks Yes / No (2026-11-20)
_BROWSER = {"chrome": "Chrome with the Claude extension", "edge": "Edge with the Claude extension", "adspower": "an AdsPower profile",
            "other": "another browser", "": "not said yet - ask the member once (answers --browser ...)"}


def _browser_words(a):
    return _BROWSER[a["browser"]] + (f" \"{a['profile']}\"" if a["browser"] == "adspower" and a["profile"] else "")


def _print_dry(d):
    tag = {"ok": "OK  ", "warn": "WARN", "bad": "FIX "}
    print(f"POST ON YOUTUBE - the dry run of {d['video']} (nothing is sent anywhere)")
    for c in d["checks"]:
        print(f"  [{tag[c['level']]}] {_en('post.chk.' + c['id'], **c['p'])}")
    if not d.get("kit"):
        return
    k, cfg, a = d["kit"], d["settings"], d.get("answers") or answers()
    print("\nWHAT GOES INTO YOUTUBE STUDIO")
    print(f"  Title:       {k['title']}")
    for i, v in enumerate(k.get("variants") or [], 1):
        print(f"  A/B title {i}: {v}")
    print("  Description:\n    " + (k["description"] or "(none)").replace("\n", "\n    "))
    print(f"  Tags:        {k['tags_text'] or '(none)'}")
    print(f"  Thumbnail:   {d['would_post']['thumbnail'] or ('(a Short: ' + k['cover'] + ')' if d.get('short') else '(none yet)')}")
    print(f"  Audience:    {_KIDS[a['kids']]}   (the member's own answer)")
    print(f"  Paid promotion: {_PAID[a['paid']]}   (the member's own answer)")
    print(f"  Altered content: {_ALT[a['altered']]}   (the member's own answer; YouTube: Yes only for realistic altered / synthetic content)")
    if d.get("channel"):                               # (an Autopilot video: the channel it was made for)
        print(f"  Channel:     for channel {chan_words(d['channel'])}" + (f" - {_en('post.ap.other_channel', **d['post_other'])}"
                                                                            if d.get("post_other") else ""))
    m, s = d.get("mark") or {}, d.get("slot")
    w = m.get("want") if isinstance(m.get("want"), dict) else None
    if m.get("link"):
        print(f"  Posted:      {m['link']}")
    if m.get("slot"):
        print(f"  Scheduled:   {_when(m['slot'], cfg)}")
    elif w and _num(w.get("slot")):
        print(f"  Queued:      for Claude to upload ({BY.get(w.get('by'), w.get('by'))}), slot {_when(w['slot'], cfg)}")
    elif s:
        print(f"  Schedule:    {_when(s['at'], cfg)} - the next free slot (posting time {cfg['time']})")
    print(f"\nPosted by hand: python -m studio.videopost done {d['video']}   (or --link <its link> once it is live)")
    print(f"Claude uploads it: python -m studio.videopost plan {d['video']}   (the youtube-post skill)")


def _other_line(x):
    """plan's other_channel / queue's WAITS FOR THE SIGN-IN: the member's sentence (post.ap.other_channel) + the command for their
    answer"""
    ch, pf = x.get("channel") or {}, x.get("post_for") or {}
    return (_en("post.ap.other_channel", old=chan_words(pf), name=chan_words(ch)) + " - say it to the member (never sign in, switch "
            f"account or channel yourself); their answer = python -m studio.videopost answers --channel {ch.get('cid')} --browser "
            "chrome|edge|adspower|other [--profile \"<name or number>\"]")


def _print_plan(p):
    ch = p.get("channel")
    print(f"UPLOAD PLAN - {p['video']}" + (f" for channel {chan_words(ch)}" if ch else "")
          + " (the youtube-post skill: Claude types / picks these in YouTube Studio)")
    if p["why"]:
        print("DO NOT UPLOAD:")
        for c in p["why"]:
            print("  - " + (_sync_line(p["video"], p["ap_vid"]) if c == "posted" and p.get("ap_vid") else _other_line(p)
                            if c == "other_channel" else
                            WHY[c].replace("{miss}", ", ".join(p.get("missing") or [])).replace("<video>", p["video"])))
    else:
        print(f"GO - the member's yes: {BY.get(p['by'], p['by'])}")
    tag = {"warn": "WARN", "bad": "FIX "}
    for c in p.get("checks") or []:
        if c["level"] in tag:                          # say these to the member (WARN posts anyway, FIX stops it)
            print(f"  [{tag[c['level']]}] {_en('post.chk.' + c['id'], **c['p'])}")
    if "name" not in p:
        return
    f = p["files"]
    print(f"  VIDEO:           {p['path']}   ({p['mb']} MB, {clock(p['seconds'])}, {p['w']}x{p['h']}{', a Short' if p['short'] else ''})")
    print(f"  TITLE:           {p['title']}")
    print(f"  DESCRIPTION:     paste {f['description']}   ({len(p['description'].encode('utf-8'))} bytes)")
    print(f"  TAGS:            paste {f['tags']}   ({len(p['tags'])} tags)")
    if p["short"]:
        print(f"  THUMBNAIL:       none - a Short ({p['cover'] or 'its cover frame is picked in the YouTube app'})")
    else:
        print(f"  THUMBNAIL:       {p['thumbnail'] or 'none yet - ask the member: make one first (the thumbnails skill) or post with a frame YouTube picks'}")
    print(f"  AUDIENCE:        {_KIDS[p['kids']]}")
    print(f"  PAID PROMOTION:  {_PAID[p['paid']]}")
    print(f"  ALTERED CONTENT: {_ALT[p['altered']]}")
    s, o = p.get("studio"), p.get("studio_offset")
    if s:
        print(f"  SCHEDULE:        {s['date']}, {s['time']} ({s['time24']}) - {p['zone'] or 'this PC' + chr(39) + 's time zone'}, {s['gmt']}")
    if o:
        print(f"  IN STUDIO'S {o['gmt']}: {o['date']}, {o['time']} ({o['time24']}) - type these when Studio shows that zone")
    elif s:
        print(f"                   Studio shows another zone under the time? -> plan {p['video']} --offset <its GMT offset>")
    for i, v in enumerate(p.get("variants") or [], 1):
        print(f"  A/B TITLE {i}:     {v}   (optional: Test & compare)")
    a = answers()
    lead = f"for channel {chan_words(ch)} - " if ch else ""     # (a plain My videos project names none: the member's channel)
    if p.get("post_for"):
        print(f"  CHANNEL:         {lead}its sign-in is not saved yet - Post on YouTube is set up for {chan_words(p['post_for'])}"
              + (f" (signed in to {_browser_words(a)})" if a["browser"] else ""))
    else:
        ask_ = (f"answers --channel {ch['cid']} --browser chrome|edge|adspower|other [--profile \"<name or number>\"]" if ch else
                "answers --browser chrome|edge|adspower|other")       # (an Autopilot video: the sign-in said for ITS channel)
        print("  CHANNEL:         " + lead + (f"signed in to {_browser_words(a)}" if a["browser"] else
                                             f"where it is signed in is not said yet - ask the member once ({ask_})"))
    print(f"THEN: python -m studio.videopost done {p['video']} --link <the video's link from the upload dialog>")


_ASK_WHY = {"before": "ready before Autopilot's upload setting went on",
            "clock": "its ready time is later than this PC's clock (the clock was changed), so nothing shows it got ready after "
                     "Autopilot's upload setting went on",
            "auto_before": "Autopilot's upload setting queued it before the member last turned that setting on",
            "other_channel": "Autopilot's upload setting queued it for {channel}, and Autopilot makes the videos for {ap} now"}


def _print_queue(q):
    cfg, w = settings(), q["waiting"]
    print(f"UPLOAD QUEUE - {len(w)} waiting" + (" (one by one: plan -> the steps of the youtube-post skill -> done; post at most two "
                                                 "this session, then tell the member what went up and ask before more)" if w else ""))
    for i, x in enumerate(w, 1):
        print(f"  {i}. {x['video']}" + (f"  [Autopilot run {x['run']}]" if x.get("run") else "") + ("" if x["there"] else "  (FILE GONE)"))
        print(f"     yes: {BY.get(x['by'], x['by'])}" + (f", {_when(x['at'], cfg)}" if _num(x.get("at")) else "") +
              (f"; slot {_when(x['slot'], cfg)}" if _num(x.get("slot")) else ""))
    for x in q["held"]:
        print(f"  HELD {x['video']}: " + (_sync_line(x["video"], x["vid"]) if x["code"] == "posted" and x.get("vid") else
              {"not_ready": "a FIX line - YouTube would refuse it (check)", "no_answers": "YouTube's questions not answered yet (answers)",
               "posted": "scheduled or posted already"}.get(x["code"], x["code"])))
    for x in q.get("ask") or []:                       # the setting does not cover it (any more): never up without their yes
        t_ = f" (\"{x['title']}\")" if x.get("title") else ""
        if x.get("why") == "sign_in":                  # (the saved sign-in is another channel's: never up through it)
            print(f"  WAITS FOR THE SIGN-IN {x['video']}{t_}: " + _other_line(x))
            continue
        k = ("other_channel" if x.get("why") == "other_channel" else "auto_before" if x.get("by") == "autopilot" else
             "clock" if x.get("why") == "clock" else "before")
        why = _ASK_WHY[k].format(channel=chan_words(x.get("channel")) or "another channel", ap=chan_words(x.get("ap")) or "another one")
        print(f"  WAITS FOR THE MEMBER'S YES {x['video']}{t_}: {why} - ask them about this video; their yes = python -m "
              f"studio.videopost want {x['video']}, their no = python -m studio.videopost cancel {x['video']}")
    if not w and not q["held"] and not q.get("ask"):
        print("  nothing waits" + ("" if answers()["auto"] else " (Autopilot's upload setting is off: only videos the member said yes to)"))


def _print_answers(a):
    print("YOUTUBE'S QUESTIONS (the member's own answers)")
    print(f"  made for kids:   {a['kids'] or 'not answered'}")
    print(f"  altered content: {a['altered'] or 'not answered'}")
    print(f"  paid promotion:  {a['paid'] or 'not answered'}")
    print(f"Autopilot uploads the videos that get ready after it went on: {'on' if a['auto'] else 'off'}")
    print(f"Claude reads the member's YouTube Studio numbers for Autopilot: {'on' if a.get('read') else 'off'}")
    ch = chan(a.get("cid")) if a["browser"] else None
    print("Channel signed in to: " + (_browser_words(a) if a["browser"] else "not said yet (answers --browser chrome|edge|adspower|other)")
          + (f" - for channel {chan_words(ch)}" if ch else ""))
    w = switch_words(_ap_now(), a)                     # (Autopilot makes videos for another channel than the sign-in's)
    if w:
        print(f"  {_en('post.ap.other_channel', **w)} (their words: answers --channel <that channel> --browser ... [--profile ...])")


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    opt = lambda f: rest[rest.index(f) + 1] if f in rest and rest.index(f) + 1 < len(rest) else None   # noqa: E731
    try:
        if cmd == "check" and rest:
            d = dry_run(resolve(rest[0]))
            if "--json" in rest:
                print(json.dumps(d, ensure_ascii=False, indent=1))
            else:
                _print_dry(d)
            return 0 if d["level"] != "bad" else 1
        if cmd == "slot":
            if opt("--time") is not None or opt("--tz") is not None:
                save_settings(opt("--time"), opt("--tz"))
            cfg, s = settings(), next_slot()
            print(f"posting time {cfg['time']}, {cfg['tz'] or 'this PC' + chr(39) + 's time zone'}; next free slot: "
                  f"{_when(s['at'], cfg) if s else 'none'}")
            return 0
        if cmd == "answers":
            kw = {k: opt("--" + k) for k in ("kids", "altered", "paid", "auto", "browser", "profile", "read")}
            if opt("--channel") is not None:           # the channel the sign-in said here belongs to (default: the Autopilot channel)
                if kw["browser"] is None and kw["profile"] is None:
                    raise SystemExit("--channel names the channel whose sign-in you save: give --browser chrome|edge|adspower|other "
                                     "(and --profile for AdsPower) with it - only with the member's own words")
                kw["cid"] = channel_ref(opt("--channel"))
            if any(v is not None for v in kw.values()):
                save_answers(**kw)
            _print_answers(answers())
            return 0
        if cmd == "queue":
            q = queue()
            if "--json" in rest:
                print(json.dumps(q, ensure_ascii=False, indent=1))
            else:
                _print_queue(q)
            return 0
        if cmd in ("want", "cancel", "plan") and rest:
            rel = resolve(rest[0])
            if cmd == "want":
                want(rel, by="chat", altered=opt("--altered"))
                print(f"{rel}: on the queue (the member's yes in chat) - next: python -m studio.videopost plan {rel}")
                return 0
            if cmd == "cancel":
                cancel(rel)
                print(f"{rel}: off the queue")
                return 0
            p = plan(rel, offset=opt("--offset"))
            if "--json" in rest:
                print(json.dumps(p, ensure_ascii=False, indent=1))
            else:
                _print_plan(p)
            return 0 if p["ok"] else 1
        if cmd == "guide" and rest:
            rel = resolve(rest[0])
            if "--looked" in rest:
                looked(rel)
            g = guide(rel)
            if "--json" in rest:
                print(json.dumps(g, ensure_ascii=False, indent=1))
            else:
                _print_guide(g)
            return 0
        if cmd == "done" and rest:
            rel = resolve(rest[0])
            if not rel_ok(rel):
                raise SystemExit(f"no finished video at projects/{rel}")
            if "--clear" in rest:
                mark(rel, clear=True)
                print(f"forgot the schedule / link of {rel}")
                return 0
            at, slot = opt("--at"), None
            w = mark_of(rel).get("want")
            w = w if isinstance(w, dict) else None
            if at:
                cfg = settings()
                try:
                    dt = _dt.datetime.strptime(at, "%Y-%m-%d %H:%M")
                except ValueError:
                    raise SystemExit('--at "YYYY-MM-DD HH:MM" (in the posting time zone)') from None
                slot = _at(dt.date(), dt.hour, dt.minute, zone(cfg["tz"]) if cfg["tz"] else None)
            elif w and _num(w.get("slot")):
                slot = w["slot"]                         # Claude scheduled it at the slot kept for it
            elif not opt("--link"):
                s = next_slot(skip=rel)
                slot = s and s["at"]
            e = mark(rel, slot=slot, link=opt("--link"), uploaded=bool(w))
            print(f"{rel}: " + ", ".join(x for x in (f"scheduled {_when(e['slot'], settings())}" if e.get("slot") else "",
                                                      f"posted {e['link']}" if e.get("link") else "",
                                                      "uploaded by Claude" if e.get("up") else "") if x))
            try:                                # (2026-11-30) the NEXT STEP block: one question with what to do next (studio/suggest.py)
                from studio import suggest as _SG
                _SG.emit("video_posted", slug=rel.split("/")[0], video=rel)
            except Exception:                   # noqa: BLE001 - a suggestion never stops this
                pass
            return 0
    except ValueError as e:
        raise SystemExit(_en(f"post.err.{e}")) from None
    print(__doc__)
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # a title / description with an emoji prints as "?" on a cp1252 console, never a crash
    sys.exit(main(sys.argv[1:]))
