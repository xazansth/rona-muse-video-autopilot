# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""NICHE STUDY (Reaper Intelligence 2a, 2026-11-23, BETA behind studio.flags.reaper_style - off until the composer's release): how 3 of
the niche's best videos are edited, measured ONCE per niche with the tools that exist, so Rona Studio can build a style that fits the
niche and the member's script (2b, the composer). The owner: "the animation or the edit it will make will depend on the niche or
scripts since it has to fit in, maybe it will check how other edits in their niche".

  python -m studio.nichestudy find <slug> [--niche "..."] [--feed <section id>] [--links <url> ...]
        where the niche's videos come from + the cost line - nothing is downloaded; the videos and channels for the console (text
        written by other people: between the untrusted markers, never a word of it in a member-facing line)
  python -m studio.nichestudy run <slug> [--niche "..."] [--feed <id>] [--links <url> ...] [--fast | --full] [--find] [--again]
        ONLY after the member's answer (the niche check's Reaper answer in the chat, the page's tick = options.compose): the study as
        its own process (detached, below normal priority) -> exit 0 started (or already studied), 2 refused (why in one line).
        --find (the member said "find them"): one cached Niche Finder demand search of the niche's words; --again: pick again
  python -m studio.nichestudy run <ns id> --here     the runner (start() spawns it): pick -> borrow -> fetch -> captions -> analyze
        -> study (Full only) -> summary + the index. exit 0 done, 1 stopped, 2 refused
  python -m studio.nichestudy wait <slug | ns id>    follows it for up to 8 min (the 10-minute tool limit): exit 0 done, 1 stopped,
        3 still running - in the chat Claude waits at most 20 min from the member's answer (2 waits), then builds from the script
  python -m studio.nichestudy show <slug | key | ns id>  /  list  /  forget <key>

WHERE THE NICHE'S VIDEOS COME FROM (refs(): local files only, 0 YouTube calls; the first source that has something wins)
  1. study         a study this PC made for this niche key, under 30 days old (library/nichestudy/index.json) - a Full study
                   serves a Faster request, never the other way round
  2. measured      something this PC measured for the niche: the member's reaped style, a NICHE MATCH tune or an analysed Channel
                   Analyzer request (research/channel_style.json + .frames/frames.json) whose niche words or channel match - read
                   read-only, 0 downloads; the summary goes into a new ns_ folder, never into the member's style folder
  3. links         the chat's --links, or the HOME niche box (options.niche_refs) only when the member chose Rona Studio style
                   (options.compose) - the box alone still means NICHE MATCH, the precise path; a link that is the request's own
                   channel (options.my_channel, by chananalyze.link_key) is dropped - none left: the sources below
  4. channel_feed  the video's channel (its Autopilot run's always; the linked one while Link your channel is on, only when the
                   member named no niche words): its own My feeds section, the winners of the OTHER channels there (its competitors)
  5. my_feeds      the My feeds section that matches the niche (2+ shared content words with its words / name / seed channel; a
                   one-word niche: that word; a PC with one section: that section) - nichefeed.feed() read as it is, never
                   autopilot.niche_winners' default hide=True (it hides off-topic items from the member's feed)
  6. niche_finder  a Niche Finder search on this PC whose words match (runs/*/report.json: its channels' outliers, hosts left out)
  7. nothing       the console asks ONCE for 2-3 links (--links), or on "find them" runs --find (source "demand", 1 YouTube call,
                   its picks pass the first-person title rule); the page and Autopilot never search
  The picks: 3 long-form winners of 3 different channels (2 + 1 with two channels; one channel: its top 3 through
  `reapchannel pick <channel> --n 3`); never the member's own channels (Autopilot's + the request's options.my_channel: the
  Reaper Intelligence card, HOME's "Or your channel link", app.status new --my-channel - its id read at the pick; a lone channel
  link that is one stops the study: "that link is your own channel"), a host or facecam video (autopilot.video_kind - an
  unchecked one may be picked: the talking-head check after analyze leaves it out), a Short, a live, a premiere, a trailer
  re-upload or a compilation (reapchannel._skip_reason); x >= 2 the feed's median views per hour first (xn = views per hour against
  the feed's median), uploads of the last 12 months first, a length of 0.5-2x the member's video first, then views per hour.

THE KEY AND THE LABEL: the key = smartlib.niche_of(slug)[0] ("niche:<words>"), --niche "<words>" gives "niche:<words>"; with no
niche named, "feed:<section id>" of the matched My feeds section. The label = the member's own niche words (options.niche, --niche,
niche_of's label when the member typed it), else the matched section's top 2 niche words - never a section's name, never any
channel's name (a My feeds section is named after its seed channel by default).

THE FILES: user_styles/ns_<10 hex of sha1(key)>/ - request.json {"status": "study", "niche_study": {"state": running | done |
stopped, ...}, "channel": {"videos", "n", "kind"}} (never "waiting", never listed: user_styles.requests(studies=False)), the
windows in refs/ (other requests on this PC link them instead of downloading them again), research/niche_study.json +
NICHE_STUDY.md (its videos list between BEGIN / END UNTRUSTED DATA). library/nichestudy/index.json: {key: {"id", "made", "label",
"effort", "style", "slugs", "skip"}}, written under the jsonio lock; at most 5 studies keep their refs/.

API (2b, the composer): for_video(slug) -> the study dict | None; state(slug | ns) -> {"state", "eta_min", "line"}; start(slug,
effort=None, **refs) -> the study id at once (NSError(code, msg) when it does not start); wait(slug | ns, max_s=480) -> 0 / 1 / 3;
line(study) -> one plain sentence with numbers and the member's niche words only.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, hashlib, json, math, os, re, shutil, statistics, sys, time, uuid
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from studio import user_styles as U   # noqa: E402
from studio import jsonio as JIO      # noqa: E402
from studio import flags as FL        # noqa: E402

V = 1
PROJ = os.path.join(ROOT, "projects")
PREFIX = "ns_"
DAY = 86400.0
FRESH_DAYS = 30                 # a study is reused for this long; after it, the next video of the niche picks the winners again
KEEP_REFS = 5                   # studies that keep their windows (refs/); older ones keep only research/
WAIT_S = 480                    # `wait`: the most it follows a run in one call (under the 10-minute tool limit)
ANSWER_MAX_MIN = 20             # the console and the page wait at most this long from the member's answer, then build from the script
TALKING_MAX = 0.30              # a pick over this share of its shot time on a talking head / a screen recording leaves the summary
TALK_LABELS = ("talking head", "screen recording")
WITHIN_S = 1.0                  # s: a graphic counts for the caption span it starts in, within this much (caption timing)
BURNED_PER_MIN = 8.0            # bottom-centre text this often a minute (and half of a video's text over footage) = burned-in subtitles
FAST_SPEC, FAST_CAP = "0-60s,45-55%", 60     # Faster: the opening and the middle, 60 s each, no shot study
EST_MB_S_60 = 0.26              # MB a second of 720p footage of a 60 fps channel (studio/reapchannel.py EST_MB_S's note: up to 0.26)
MODEL_MB = 800                  # the picture model (SigLIP, studio/gate.py), downloaded once on first use
EST_SUMMARY_S = 5
RUN_ENV = "RONA_NICHESTUDY_RUN"  # the run token start() hands its runner (niche_study.run)
YT_STEPS = ("pick", "borrow", "fetch", "captions")    # inside ytlock.downloading: the Autopilot tracker waits, Team mode's turn is held
PLAN_FULL = ["pick", "borrow", "fetch", "captions", "analyze", "study", "summary"]
PLAN_FAST = ["pick", "borrow", "fetch", "captions", "analyze", "summary"]
PLAN_MEASURED = ["captions", "summary"]
STEP_WORDS = {"queue": "waiting for the other analysis on this PC", "pick": "picking 3 of your niche's best videos",
              "borrow": "taking the parts already on this PC", "fetch": "downloading short parts of them",
              "captions": "reading their captions", "analyze": "finding their graphics, cuts and colours",
              "study": "studying every shot", "summary": "writing the niche study"}
FROM = {"study": "a study this PC made", "measured": "a style this PC measured", "links": "your links",
        "channel_feed": "your channel's niche in My feeds", "my_feeds": "your My feeds", "niche_finder": "a Niche Finder search on this PC",
        "blueprint": "a Niche blueprint on this PC", "demand": "a YouTube search of your niche's words"}
LINE_WORDS = {"numbers": "number", "places": "place", "dates": "date", "quotes": "quote", "comparisons": "comparison",
              "documents": "document", "lists": "list"}
STOP = set("the a an of and or in on at to for with is are was were my your his her their this that it its from by as vs how why what "
           "when who will be been has have had not no do does did into over under than then so very most more just about video videos "
           "channel channels niche style best top new part".split())


class NSError(Exception):
    """a study that does not start now: code = off | unknown | no_answer | no_niche | nothing | blocked | disk | busy | failed"""
    def __init__(self, code, msg=""):
        super().__init__(msg or code)
        self.code = code


# ------------------------------------------------------------------ small helpers
def _dir():
    return os.environ.get("RONA_NICHESTUDY_DIR") or os.path.join(ROOT, "library", "nichestudy")


def _index_path():
    return os.path.join(_dir(), "index.json")


def _j(p, default=None):
    v = JIO.read_json(p, None)
    return default if v is None else v


def _home(sid, *p):
    return os.path.join(U.DIR, sid, *p)


def ns_id(key):
    return PREFIX + hashlib.sha1(str(key).encode("utf-8")).hexdigest()[:10]


def _is_ns(x):
    return bool(re.fullmatch(PREFIX + r"[0-9a-f]{10}", str(x or "")))


def _read(ns):
    if not _is_ns(ns) or not os.path.isfile(_home(ns, "request.json")):
        return None
    try:
        r = U.read(ns)
    except Exception:                                        # noqa: BLE001
        return None
    return r if isinstance(r.get("niche_study"), dict) else None


def _st(r):
    return dict((r or {}).get("niche_study") or {})


def _upd(ns, detail=None, **kv):
    """request.json "niche_study".update(kv) (+ its detail line) - read first: fetch / analyze write the detail meanwhile"""
    r = U.read(ns)
    st = dict(r.get("niche_study") or {"v": V})
    st.update(kv)
    r["niche_study"] = st
    if detail is not None:
        r["detail"] = detail
    U.write(r)
    return r


def _one(msg):
    return re.sub(r"\s+", " ", str(msg or "")).strip()[:300]


def _mins(s):
    return max(1, int(float(s or 0) / 60 + 0.5))


def _toks(s, least=3):
    return [w for w in re.findall(r"[a-z0-9]+", str(s or "").lower()) if len(w) >= least and w not in STOP]


def _norm(s):
    return " ".join(re.findall(r"[a-z0-9]+", str(s or "").lower()))


def _token():
    return uuid.uuid4().hex[:16]


def _me(pid):
    try:
        return int(pid or 0) in (os.getpid(), os.getppid())
    except (TypeError, ValueError):
        return False


def _mine(st):
    """the runner start() spawned for this study (the token in RONA_NICHESTUDY_RUN), or a state this process wrote"""
    return bool(st) and ((bool(st.get("run")) and st.get("run") == os.environ.get(RUN_ENV)) or _me(st.get("pid")))


def _alive_state(st, ns):
    """its runner is alive: its pid (+ start time: an old pid is a reused one) or the request's .fetch.lock held by a live process"""
    from studio import chananalyze as CA
    try:
        return bool(CA._alive(st.get("pid"), st.get("started")) or CA._lock_info(ns))
    except Exception:                                        # noqa: BLE001
        return False


# ------------------------------------------------------------------ readers (each one a selftest can replace)
def _job(slug):
    j = _j(os.path.join(PROJ, str(slug or ""), "job.json"), {})
    return j if isinstance(j, dict) else {}


def _words(slug):
    """projects/<slug>/words.json's words ([] when there is none yet)"""
    d = _j(os.path.join(PROJ, str(slug or ""), "words.json"), {})
    w = d.get("words") if isinstance(d, dict) else d
    return w if isinstance(w, list) else []


def _sections():
    try:
        from studio import nichefeed as NFD
        ss = NFD.sections()
        return [s for s in ss if isinstance(s, dict) and s.get("id")] if isinstance(ss, list) else []
    except Exception:                                        # noqa: BLE001
        return []


def _feed(sid):
    """a My feeds section's items, read as they are (nichefeed.feed): nothing hidden, nothing written"""
    try:
        from studio import nichefeed as NFD
        return list((NFD.feed(sid) or {}).get("items") or [])
    except Exception:                                        # noqa: BLE001
        return []


def _own_cids():
    try:
        from studio import autopilot as AP
        return set(AP.own_cids()) - {None}
    except Exception:                                        # noqa: BLE001
        return set()


def _video_kind(it):
    try:
        from studio import autopilot as AP
        return AP.video_kind(it)
    except Exception:                                        # noqa: BLE001
        return None


def _ap_cid(job):
    try:
        from studio import smartlib as SL
        ap = SL._ap_channel((job or {}).get("options") or {})
        return ap[0][3:] if ap and str(ap[0]).startswith("yt:") else None
    except Exception:                                        # noqa: BLE001
        return None


def _linked_cid():
    """the channel Link your channel linked - only while that feature is on (studio.flags.link)"""
    try:
        if not FL.link():
            return None
        from studio import aplink as LK
        d = LK.data()
        return d.get("cid") if d.get("linked") else None
    except Exception:                                        # noqa: BLE001
        return None


def _my_link(job):
    """the member's OWN channel link this request gave (options.my_channel: the Reaper Intelligence card, HOME's "Or your channel
    link", app.status new --my-channel) - "" when none: its competitors are studied, never its videos"""
    return str(((job or {}).get("options") or {}).get("my_channel") or "").strip()


def _my_cid(link):
    """that channel's id (nichefinder.resolve: the cached handle map, at most one page read) - None for no link, or one that cannot
    be read (not a channel, YouTube resting this PC)"""
    if not link:
        return None
    try:
        from studio import nichefinder as NF
        return NF.resolve(link) or None
    except (Exception, SystemExit):                          # noqa: BLE001
        return None


def _my_cid_cached(link):
    """that channel's id from THIS PC's caches only (a UC link, a video the caches know, the handle map the console's own
    `nichefinder channel <link>` read fills) - never a YouTube call (refs() stays local); None when unknown"""
    if not link:
        return None
    try:
        from studio import nichefinder as NF
        base, cid = NF.channel_base(link)
        if cid:
            return cid
        vid = NF._vid(link) if not base else None
        if vid:
            vi = NF._j(os.path.join(NF.CACHE, "videos", vid + ".json")) or {}
            if vi.get("cid"):
                return vi["cid"]
        hmap = NF._j(os.path.join(NF.CACHE, "handles.json"), {}) or {}
        return hmap.get((base or link).lower().rstrip("/")) or None
    except Exception:                                        # noqa: BLE001
        return None


def _nf_runs():
    """the Niche Finder searches on this PC, newest first: [report.json dicts]"""
    try:
        from studio import nichefinder as NF
        base = NF.D("runs")
        out = []
        for rid in sorted(os.listdir(base), reverse=True)[:40] if os.path.isdir(base) else []:
            r = _j(os.path.join(base, rid, "report.json"))
            if isinstance(r, dict):
                out.append(r)
        return out
    except Exception:                                        # noqa: BLE001
        return []


def _measured_requests():
    """the requests this PC measured: a Video Reaper / NICHE MATCH / Channel Analyzer request with its channel analysis on disk"""
    out = []
    for r in U.requests():
        sid = r.get("id")
        if not sid or r.get("pack") or r.get("anim_builder") or r.get("format") not in (None, "", "long"):
            continue
        if not (os.path.isfile(U.path(sid, "research", "channel_style.json")) and
                os.path.isfile(U.path(sid, "research", ".frames", "frames.json")) and os.path.isfile(U.path(sid, "channel.json"))):
            continue
        out.append(r)
    return out


def _model_here():
    """the picture model (SigLIP) is on this PC: its Hugging Face snapshot holds the weights (gate's local_files_only load works)"""
    if os.environ.get("RONA_NO_GATE"):
        return True                                          # (no picture check on this PC: nothing to download either)
    try:
        from huggingface_hub import constants
        hub = constants.HF_HUB_CACHE
    except Exception:                                        # noqa: BLE001
        home = os.environ.get("HF_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "huggingface")
        hub = os.environ.get("HF_HUB_CACHE") or os.path.join(home, "hub")
    snaps = os.path.join(hub, "models--google--siglip-base-patch16-224", "snapshots")
    try:
        return any(os.path.isfile(os.path.join(snaps, s, f)) for s in os.listdir(snaps)
                   for f in ("model.safetensors", "pytorch_model.bin"))
    except OSError:
        return False


def _transcript_here(vid):
    try:
        from studio import scripter as SC
        return os.path.isfile(SC.D("sources", vid, "transcript.txt"))
    except Exception:                                        # noqa: BLE001
        return False


def _windows_here(vid, but=None):
    """windows of this video another request on this PC holds (their files on disk): the study links them, 0 MB"""
    if not vid or not os.path.isdir(U.DIR):
        return False
    for d in os.listdir(U.DIR):
        if d == but:
            continue
        try:
            ch = _j(_home(d, "channel.json"), {}) or {}
        except Exception:                                    # noqa: BLE001
            continue
        for q in ch.get("picks") or [] if isinstance(ch, dict) else []:
            if isinstance(q, dict) and q.get("id") == vid and not q.get("dead") and any(
                    os.path.isfile(_home(d, x.get("file") or "-")) for x in q.get("refs") or [] if isinstance(x, dict)):
                return True
    return False


def _free_gb():
    from studio import reapchannel as RC
    return RC._free_gb()


def _block_check():
    """YouTube is resting this PC (blocked.json): linkdl.LinkError - the study never starts then"""
    from studio import linkdl
    linkdl._block_check()


def _spawn(args, log, cwd, env):
    """the detached runner (studio.detach: no window, its own process group) - a selftest fakes it"""
    from studio import detach
    return detach.spawn(args, log, env=env, cwd=cwd)


# ------------------------------------------------------------------ the niche: key, label, section
def _effort(job, effort=None):
    if effort in ("full", "fast"):
        return effort
    try:
        from studio import effort as EF
        return EF.of(job or {})
    except Exception:                                        # noqa: BLE001
        return "full"


def _sec_words(sec, name=True):
    """a section's content words (2+ letters: "ai", "ww2"): its niche words, its name and its seed channel's name"""
    have = set(_toks(" ".join(w for w in sec.get("words") or [] if isinstance(w, str)), 2))
    return have | (set(_toks(sec.get("name"), 2)) | set(_toks(sec.get("channel"), 2)) if name else set())


def _shared(words, sec):
    """the content words a niche shares with a My feeds section's words, name and seed channel"""
    have = _sec_words(sec)
    return [w for w in dict.fromkeys(words) if w in have]


def _match_section(words, secs, member_words=False):
    """the My feeds section of this niche: the most shared content words (2+; a one-word niche the member typed: that word in the
    section's words or name); a PC with ONE section: that one -> the section dict or None"""
    if not secs:
        return None
    ws = list(dict.fromkeys(words))
    best, bn = None, 0
    for s in secs:
        sh = _shared(ws, s)
        need = 1 if member_words and len(ws) == 1 else 2
        if len(sh) >= need and len(sh) > bn:
            best, bn = s, len(sh)
    if best is None and member_words and len(ws) == 1:
        w = ws[0]
        best = next((s for s in secs if w in _sec_words(s, name=False) | set(_toks(s.get("name"), 2))), None)
    if best is None and len(secs) == 1:
        best = secs[0]
    return best


def _section_label(sec, avoid=()):
    """a section's top 2 niche words - never its name (by default its seed channel's), never a word of any channel's name"""
    bad = set(_toks(sec.get("channel"), 2)) | {w for a in avoid for w in _toks(a, 2)}
    if (sec.get("name") or "").strip().lower() == (sec.get("channel") or "").strip().lower():
        bad |= set(_toks(sec.get("name"), 2))
    ws = [w for w in sec.get("words") or [] if isinstance(w, str) and w.lower() not in bad and _toks(w, 2)]
    return " ".join(ws[:2]) or "your niche"


def _niche(slug, job, niche=None, feed=None, secs=None):
    """{"key", "label", "member": the label is the member's own words, "words": the niche's content words, "sec": the matched My
    feeds section | None}"""
    from studio import smartlib as SL
    secs = _sections() if secs is None else secs
    if niche and _norm(niche):
        lab = " ".join(str(niche).split())[:40]
        key, member = "niche:" + SL._norm(niche), True
    else:
        key, lab = SL.niche_of(slug, job)
        member = str(key).startswith("niche:")
        lab = " ".join(str(lab or "").split())[:40] if member else ""
    if member:
        words = _toks(lab, 2) or [_norm(lab)]
    else:                                                    # (the video's title + the first ~300 words of its transcript)
        txt = " ".join([str((job or {}).get("title") or "")] + [str(w.get("w") or "") for w in _words(slug)[:300] if isinstance(w, dict)])
        words = [w for w, _n in Counter(_toks(txt)).most_common(40)]
    sec = None
    if feed:
        sec = next((s for s in secs if s.get("id") == feed), None)
    if sec is None:
        sec = _match_section(words, secs, member)
    if not key and sec is not None:
        key = f"feed:{sec['id']}"
    return {"key": key or "", "label": lab, "member": member, "words": words, "sec": sec}


# ------------------------------------------------------------------ picking the videos
def _ts(it, now):
    if it.get("ts"):
        return it["ts"]
    if it.get("age_days") is not None:
        try:
            return now - float(it["age_days"]) * DAY
        except (TypeError, ValueError):
            return None
    return None


def _usable(it, own, now, skip=()):
    """a candidate video of the niche: long-form, not one of the member's own channels, never a host / facecam video, never a live,
    premiere, trailer re-upload, compilation or an upload still growing (reapchannel._skip_reason) -> the candidate dict or None"""
    from studio import reapchannel as RC
    vid = it.get("id")
    if not vid or vid in skip or (it.get("cid") and it["cid"] in own) or it.get("short") or it.get("prox") == "far":
        return None
    dur = it.get("dur") if it.get("dur") is not None else it.get("secs")
    if dur is not None and dur < 61:
        return None
    if _video_kind(it) in ("host", "facecam"):
        return None
    v = {"title": it.get("title"), "views": it.get("views"), "dur": dur, "ts": _ts(it, now), "x": it.get("x"),
         "live": "is_live" if it.get("live") is True else it.get("live")}
    if RC._skip_reason(v, "long", None, now):
        return None
    age = it.get("age_days")
    if age is None and v["ts"]:
        age = (now - v["ts"]) / DAY
    vph = it.get("vph")
    if vph is None and it.get("views") and age is not None:
        vph = round(float(it["views"]) / max(1.0, float(age) * 24), 1)
    xn = it.get("xn")
    return {"id": vid, "title": it.get("title"), "views": it.get("views"), "x": it.get("x"), "xn": xn, "vph": vph, "dur": dur,
            "ts": v["ts"], "age_days": round(age, 1) if age is not None else None, "cid": it.get("cid"), "channel": it.get("channel"),
            "why": (f"x{xn} the niche's median views per hour" if xn is not None else "one of the niche's most viewed videos")}


def _rank(c, dur):
    """x >= 2 first, uploads of the last 12 months first, a length of 0.5-2x the member's video first (when both are known), then
    views per hour"""
    from studio import autopilot as AP
    out = 0 if (c.get("xn") or 0) >= AP.OUTLIER_X else 1
    recent = 0 if c.get("age_days") is not None and c["age_days"] <= 365 else 1
    fit = 1 if dur and c.get("dur") and not 0.5 * dur <= c["dur"] <= 2 * dur else 0
    return (out, recent, fit, -(c.get("vph") or 0), -(c.get("xn") or 0), str(c.get("id")))


def _choose(cands, dur=None, n=3):
    """ONE video per channel when 3 channels are known; 2 + 1 with two; one channel: its top 3 through `reapchannel pick` ->
    {"videos": [...], "bench": [...], "channels": k, "one_channel": cid | None}"""
    from studio import reapchannel as RC
    ranked = sorted(cands, key=lambda c: _rank(c, dur))
    by = {}
    for c in ranked:
        by.setdefault(c.get("cid") or ("?" + str(c["id"])), []).append(c)
    chans = list(by)
    if not chans:
        return {"videos": [], "bench": [], "channels": 0, "one_channel": None}
    if len(chans) == 1:
        cid = ranked[0].get("cid")
        return {"videos": ranked[:n], "bench": ranked[n:n + 6], "channels": 1, "one_channel": cid}
    picks = [by[c][0] for c in chans[:n]]
    for c in ranked:                                         # (two channels: the next best of either - never 2 parts of one series)
        if len(picks) >= n:
            break
        if c not in picks and not any(RC._same_series(c.get("title"), p.get("title")) for p in picks):
            picks.append(c)
    rest = [by[c][0] for c in chans[n:]] + [c for c in ranked if c not in picks and c not in [by[x][0] for x in chans[n:]]]
    return {"videos": picks, "bench": rest[:6], "channels": len({p.get("cid") or p["id"] for p in picks}), "one_channel": None}


def _feed_cands(sec, own, now, skip=()):
    return [c for c in (_usable(it, own, now, skip) for it in _feed(sec["id"])) if c]


def _nf_match(words, member):
    """the newest Niche Finder search whose words match the niche (2+ shared, or the member's one-word niche)"""
    ws = set(words)
    for rep in _nf_runs():
        have = set(_toks(f"{rep.get('seed') or ''} {rep.get('query') or ''}"))
        if len(ws & have) >= 2 or (member and len(ws) == 1 and ws <= have):
            return rep
    return None


def _seed_words(rep):
    """a Niche Finder search's own words for a label / key - "" when its seed is a channel, @handle or video link (another
    creator's name / URL; its query is built from that channel's titles) or another site's link (its privacy lens)"""
    seed = " ".join(str((rep or {}).get("seed") or "").split())
    if not seed or (rep or {}).get("ref") or re.search(r"(https?:|www\.|youtu|@|/)", seed, re.I):
        return ""
    try:
        from studio import nichefinder as NF
        if NF.seed_link(seed):
            return ""
    except Exception:                                        # noqa: BLE001 - (another site's link: no niche words either)
        return ""
    return seed[:40]


def _feed_names(sec):
    """the channel names of a My feeds section's items (local, read as it is) - none of their words in its label"""
    return [str(it.get("channel")) for it in _feed(sec.get("id")) if isinstance(it, dict) and it.get("channel")][:60]


def _nf_cands(rep, own, now, skip=()):
    out = []
    for row in rep.get("channels") or []:
        m = row.get("m") or {}
        if not row.get("id") or row["id"] in own or (m.get("faceless") or {}).get("verdict") == "has a host" or m.get("kind") == "shorts":
            continue
        for o in m.get("outliers") or []:
            c = _usable({"id": o.get("id"), "title": o.get("title"), "views": o.get("views"), "x": o.get("x"), "xn": o.get("x"),
                         "dur": o.get("dur"), "age_days": o.get("days"), "cid": row["id"], "channel": row.get("name")}, own, now, skip)
            if c:
                c["why"] = f"x{o.get('x')} its channel's median views"
                out.append(c)
    return out


def _skip_ids(key):
    return set(((_index().get(key) or {}).get("skip") or [])) if key else set()


def _target_dur(slug, job):
    try:
        v = float((job or {}).get("audio_seconds") or 0)
    except (TypeError, ValueError):
        v = 0
    if v > 0:
        return v
    w = _words(slug)
    try:
        return float(w[-1].get("e") or w[-1].get("s")) if w else None
    except (AttributeError, TypeError, ValueError):
        return None


def refs(slug, job=None, links=None, niche=None, feed=None, effort=None, find=False, again=False):
    """where this video's niche videos come from (local files only, 0 YouTube calls) -> {"key", "label", "source", "from",
    "videos", "bench", "channels", "one_channel", "measured", "study", "links", "find", "effort", "why"}. again: never the study
    already made (source 1) - its niche's winners are picked again"""
    job = job if job is not None else _job(slug)
    o = (job or {}).get("options") or {}
    secs = _sections()
    k = _niche(slug, job, niche, feed, secs)
    if not (niche or feed or links):                         # (the key + label of the study THIS video started - --niche /
        st0 = _started(slug)                                 #  --links / --find: never a 2nd study under another key)
        if st0.get("key"):
            k = dict(k, key=st0["key"], label=st0.get("label") or k["label"], member=str(st0["key"]).startswith("niche:"))
    eff = _effort(job, effort)
    out = {"key": k["key"], "label": k["label"] or "your niche", "member": k["member"], "source": None, "from": "", "videos": [],
           "bench": [], "channels": 0, "one_channel": None, "measured": None, "study": None, "links": [], "find": None, "effort": eff,
           "why": ""}
    now = time.time()
    own = _own_cids()
    mc = _my_cid_cached(_my_link(job))                       # (the member's own channel too - a measured request on it, under any
    if mc:                                                   #  link form, is never this study's source; caches only, no YouTube call)
        own = own | {mc}
    dur = _target_dur(slug, job)
    # 1. a study of this niche
    if k["key"] and not again:
        st = _fresh_study(k["key"], eff)
        if st:
            return dict(out, source="study", **{"from": FROM["study"]}, study=st.get("id"), label=st.get("label") or out["label"],
                        videos=[{a: v.get(a) for a in ("id", "cid")} for v in st.get("videos") or [] if not v.get("left_out")],
                        channels=(st.get("measured") or {}).get("channels") or 0)
    if links and [str(x).strip() for x in links if str(x).strip()]:   # (the member's explicit --links: before a measured style
        m = None                                                       #  that only matched loosely - its members lens)
    else:
        m = _measured(k, o, own)
    # 2. something this PC measured for the niche (m above)
    if m:
        return dict(out, source="measured", **{"from": FROM["measured"]}, measured=m["id"], videos=m["videos"], channels=1,
                    key=k["key"] or f"style:{m['id']}", label=out["label"] if k["member"] else (k["sec"] and _section_label(k["sec"]) or
                                                                                                 out["label"]))
    # 3. the member's links (the chat's, or the niche box when the member chose Rona Studio style)
    lk = [str(x).strip() for x in (links or []) if str(x).strip()] or ([str(x) for x in o.get("niche_refs") or []] if o.get("compose") else [])
    mk = _my_link(job)
    if lk and mk:                                            # (never the member's own channel, options.my_channel: Rona Studio maps
        from studio import chananalyze as CA                 #  its competitors - none left: the sources below)
        mk = CA.link_key(mk)
        lk = [u for u in lk if CA.link_key(u) != mk]
    if lk:
        from studio import reapchannel as RC
        vids = [{"id": re.search(RC.VID_RX, u).group(1), "url": u} for u in lk[:3] if re.search(RC.VID_RX, u) and not re.search(RC.CHAN_RX, u)]
        key = k["key"] or ("links:" + hashlib.sha1("|".join(sorted(lk[:3])).encode("utf-8")).hexdigest()[:10])
        return dict(out, source="links", **{"from": FROM["links"]}, links=lk[:3], videos=vids, key=key)
    skip = _skip_ids(k["key"])
    # 4. the video's channel: its own My feeds section, the OTHER channels' winners there - the linked channel's only when the
    #    member named no niche words (a niche they typed is never overridden); an Autopilot run's channel always
    cid = _ap_cid(job) or (None if k["member"] else _linked_cid())
    if cid:
        sec = next((s for s in secs if s.get("cid") == cid), None)
        if sec:
            ch = _choose(_feed_cands(sec, own | {cid}, now, skip), dur)
            if ch["videos"]:
                return dict(out, source="channel_feed", **{"from": FROM["channel_feed"]}, key=k["key"] or f"feed:{sec['id']}",
                            label=out["label"] if k["member"] else _section_label(sec, _feed_names(sec)), **ch)
    # 5. the My feeds section that matches the niche
    sec = k["sec"]
    if sec:
        ch = _choose(_feed_cands(sec, own, now, skip), dur)
        if ch["videos"]:
            return dict(out, source="my_feeds", **{"from": FROM["my_feeds"]}, key=k["key"] or f"feed:{sec['id']}",
                        label=out["label"] if k["member"] else _section_label(sec, _feed_names(sec)), **ch)
    # 6. a Niche Finder search on this PC
    rep = _nf_match(k["words"], k["member"])
    if rep:
        ch = _choose(_nf_cands(rep, own, now, skip), dur)
        if ch["videos"]:
            words = _seed_words(rep) or " ".join(k["words"][:3])   # (never a link's: another creator's name / URL - its lens)
            return dict(out, source="niche_finder", **{"from": FROM["niche_finder"]}, key=k["key"] or "niche:" + _norm(words),
                        label=out["label"] if k["member"] else (words or out["label"]), **ch)
    # 7. nothing: the console asks for links once, or on "find them" searches the niche's words (1 YouTube call)
    if find:
        if not k["member"] and not k["key"]:
            return dict(out, why="which niche is this video for? --find needs its words: --niche \"<2-3 words>\"")
        words = k["label"] if k["member"] else " ".join(k["words"][:3])
        return dict(out, source="demand", **{"from": FROM["demand"]}, find=words, key=k["key"] or "niche:" + _norm(words))
    return dict(out, why="nothing on this PC knows this niche")


def _measured(k, o, own):
    """source 2: a request this PC measured for the niche -> {"id", "videos"} or None. The video's own NICHE MATCH tune first, then a
    request whose niche words match, or whose analysed channel is one of the matched section's channels - never the member's own
    (Autopilot's channels; the request's options.my_channel by its link, chananalyze.link_key - local files, no YouTube call)"""
    best = None
    tuned = o.get("niche_style")
    words = set(k["words"])
    sec_ch = set((k["sec"] or {}).get("channels") or [])
    mk = str(o.get("my_channel") or "").strip()              # (the member's own channel link, options.my_channel: "" = none)
    if mk:
        from studio import chananalyze as CA, reapchannel as RC
        mk = CA.link_key(mk)
    for r in _measured_requests():
        sid = r["id"]
        ch = _j(U.path(sid, "channel.json"), {}) or {}
        cid = (ch.get("channel") or {}).get("id")
        if cid and cid in own:
            continue
        if mk and mk in (CA.link_key((ch.get("channel") or {}).get("url")), CA.link_key(RC._req_channel(r)[0])):
            continue                                         # (a measurement of the member's own channel: never its style)
        rw = set(_toks(r.get("niche")))
        hit = (sid == tuned or (len(words & rw) >= 2) or (k["member"] and len(words) == 1 and words <= rw)
               or (cid and cid in sec_ch))
        if not hit:
            continue
        cs = _j(U.path(sid, "research", "channel_style.json"), {}) or {}
        t = (2 if sid == tuned else 1, cs.get("analysed") or 0)
        if best is None or t > best[0]:
            vids = [{"n": p.get("n"), "id": p.get("id"), "title": p.get("title"), "dur": p.get("dur"), "x": p.get("x"), "cid": cid,
                     "channel": (ch.get("channel") or {}).get("name")} for p in ch.get("picks") or [] if not p.get("dead")]
            best = (t, {"id": sid, "videos": vids})
    return best[1] if best else None


# ------------------------------------------------------------------ the cost line
def _wins(dur, effort):
    from studio import reapchannel as RC
    if effort == "fast":
        return RC._windows(dur, FAST_SPEC, FAST_CAP)
    p = RC.sampling(3)
    return RC._windows(dur, p["windows"], p["cap"])


def plan(x, effort=None, job=None):
    """the study's cost from the code's own numbers (studio/reapchannel.py EST_*, chananalyze EST_STUDY_S / EST_STEP) ->
    {"min", "mb", "mb_hi", "device", "calls", "words", "model_mb", "footage_s", "s", "steps": {step: s}}"""
    from studio import reapchannel as RC, chananalyze as CA
    rf = x if isinstance(x, dict) else refs(x, job=job, effort=effort)
    eff = effort or rf.get("effort") or "full"
    dev = RC.an_device()
    model = 0 if _model_here() else MODEL_MB
    src = rf.get("source")
    base = {"min": 0, "mb": 0, "mb_hi": 0, "device": dev, "calls": 0, "model_mb": 0, "footage_s": 0, "s": 0, "steps": {}}
    lab = rf.get("label") or "your niche"
    if src == "study":
        st = _study(rf.get("study")) or {}
        age = max(0, int((time.time() - (st.get("made") or time.time())) / DAY))
        return dict(base, words=f"your {lab} niche is already studied ({age} day{'' if age == 1 else 's'} old) - nothing to download")
    if src == "measured":
        todo = [v for v in rf.get("videos") or [] if v.get("id") and not _transcript_here(v["id"])][:CA.SCRIPTS_MAX]
        s = CA.EST_STEP["scripts"] * len(todo) + EST_SUMMARY_S
        return dict(base, min=_mins(s), calls=2 * len(todo), s=round(s), steps={"captions": CA.EST_STEP["scripts"] * len(todo),
                                                                                  "summary": EST_SUMMARY_S},
                    words=(f"the channel you analysed on this PC - about {_mins(s)} min, nothing to download; once for your {lab} "
                           "videos, the next ones reuse it"))
    vids = list(rf.get("videos") or [])
    n = 3 if src in ("links", "demand") or rf.get("one_channel") else max(1, min(3, len(vids) or 3))
    vids = (vids + [{}] * n)[:n]
    foot = dl = calls = fetch_s = study_s = cap_s = 0.0
    for v in vids:
        d = v.get("dur") or 12 * 60
        w = _wins(d, eff)
        s = d if w is None else sum(b - a for a, b in w)
        foot += s
        if eff == "full":
            study_s += CA.EST_STUDY_S * (d if w is None else sum(b - a for a, b in w[:2]))
        here = bool(v.get("id")) and _windows_here(v["id"])
        if not here:
            dl += s
            fetch_s += RC.EST_CALL_S + RC.EST_DL_S * s
            calls += 1
        if not (v.get("id") and _transcript_here(v["id"])):
            cap_s += CA.EST_STEP["scripts"]
            calls += 2
    an_s = RC.EST_AN_LOAD + RC.EST_AN_S[dev] * foot
    steps = {"pick": CA.EST_STEP["pick"], "borrow": 1, "fetch": round(fetch_s, 1), "captions": cap_s, "analyze": round(an_s, 1),
             "summary": EST_SUMMARY_S}
    if eff == "full":
        steps["study"] = round(study_s, 1)
    tot = sum(steps.values())
    mb, mb_hi = int(round(dl * RC.EST_MB_S)), int(round(dl * EST_MB_S_60))
    what = f"{n} of your niche's best videos ({FROM.get(src) and 'from ' + FROM[src] or 'from this PC'})"
    dl_w = (f"~{mb} MB (up to ~{mb_hi} MB for a 60 fps channel)" if mb else "nothing to download (their parts are on this PC already)")
    words = (f"{what} - about {_mins(tot)} min on this PC (longer while your voice-over is transcribed), {dl_w}"
             + (f" + ~{model} MB once for the picture model" if model else "") + f"; once for your {lab} videos, the next ones reuse it")
    return dict(base, min=_mins(tot), mb=mb, mb_hi=mb_hi, calls=int(calls), model_mb=model, footage_s=round(foot), s=round(tot),
                steps=steps, words=words)


# ------------------------------------------------------------------ start / the runner
@contextlib.contextmanager
def _start_marker(ns):
    """user_styles/<ns>/.study.start (O_EXCL) around one start: a 2nd start waits for it, then sees the running study (never a 2nd
    runner); one left by a dead process, or older than 60 s, is broken"""
    from studio.fslock import excl_open
    from studio import chananalyze as CA
    p = _home(ns, ".study.start")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    t0 = time.time()
    while True:
        try:
            fd = excl_open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, json.dumps({"pid": os.getpid(), "at": time.time()}).encode())
            os.close(fd)
            break
        except FileExistsError:
            info = _j(p, {}) or {}
            with contextlib.suppress(OSError):
                at = info.get("at") or os.path.getmtime(p)
                if (info.get("pid") and not CA._alive(info["pid"])) or time.time() - at > 60:
                    os.remove(p)
                    continue
            if time.time() - t0 > 10:
                raise NSError("busy", "another start of this niche study is on its way - wait a few seconds")
            time.sleep(0.1)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            os.remove(p)


def _plan_of(rf):
    if rf["source"] == "measured":
        return list(PLAN_MEASURED)
    return list(PLAN_FULL if rf["effort"] == "full" else PLAN_FAST)


def start(slug, effort=None, *, answered=False, again=False, find=False, job=None, links=None, niche=None, feed=None, spawn=True):
    """the study of this video's niche as its own process -> the study id at once (a fresh study of the niche: its id, nothing runs;
    one running: its id, never a 2nd runner). NSError(code, msg) when it does not start: the flag off, no answer from the member
    (options.compose, or `run` typed after it: answered=True), nothing known, YouTube resting this PC, the disk"""
    if not FL.reaper_style():
        raise NSError("off", "Rona Studio's niche study (BETA) is off on this PC")
    job = job if job is not None else _job(slug)
    if not job:
        raise NSError("unknown", f"no request {slug} (python -m app.status list)")
    o = job.get("options") or {}
    if not (answered or o.get("compose")):
        raise NSError("no_answer", "the niche study starts only after the member's answer (the niche check's Reaper answer, or the "
                                   "page's tick) - never from a show alone")
    rf = refs(slug, job=job, links=links, niche=niche, feed=feed, effort=effort, find=find, again=again)
    if rf["source"] == "study":                              # (a fresh study of this niche: reused - no download, no wait)
        _index_put(rf["key"], {"slugs": sorted(set(((_index().get(rf["key"]) or {}).get("slugs") or []) + [slug]))[-20:]})
        return rf["study"]
    if not rf["source"]:
        raise NSError("nothing", rf["why"] or "nothing on this PC knows this niche")
    if not rf["key"]:
        raise NSError("no_niche", "which niche is this video for? (--niche \"<2-3 words>\")")
    ns = ns_id(rf["key"])
    os.makedirs(_home(ns, "research"), exist_ok=True)
    with _start_marker(ns):
        r = _read(ns)
        st = _st(r)
        if st.get("state") == "running" and _alive_state(st, ns):
            return ns
        cost = plan(rf, rf["effort"])
        if rf["source"] != "measured" or cost["calls"]:
            try:
                _block_check()
            except Exception as e:                           # noqa: BLE001 - linkdl.LinkError: YouTube rests this PC
                raise NSError("blocked", _one(e))
        from studio import reapchannel as RC
        mdl = 0 if rf["source"] == "measured" or _model_here() else MODEL_MB   # (the picture model's first download too)
        if (cost["mb"] or mdl) and _free_gb() < RC.MIN_FREE_GB + (cost["mb_hi"] + mdl) / 1024.0:
            raise NSError("disk", f"only {_free_gb():.1f} GB free on this disk ({RC.MIN_FREE_GB} GB + the study's ~{cost['mb_hi'] + mdl} MB "
                                  "must stay free) - free some space first")
        tok = _token()
        req = dict(r or {})
        req.update(id=ns, name=f"Niche study: {rf['label']}"[:40], niche=rf["label"], notes="", status="study",
                   detail="Rona Studio studies how your niche edits", effort=rf["effort"])
        req.setdefault("files", [])
        req.setdefault("created", time.time())
        if rf["source"] == "measured":
            _measured_channel(ns, rf)
        req["channel"] = {"videos": [v.get("id") for v in rf.get("videos") or [] if v.get("id")], "n": 3, "kind": "long"}
        plan_ = _plan_of(rf)
        repick = bool(again) or st.get("state") == "done" or bool(_study(ns))   # (an older study of the niche: its winners again -
        #                                                                           the windows still on disk need no download)
        req["niche_study"] = {"v": V, "key": rf["key"], "label": rf["label"], "source": rf["source"], "from": rf["from"],
                              "effort": rf["effort"], "state": "running", "plan": plan_, "done": [], "step": None, "pid": os.getpid(),
                              "run": tok, "started": time.time(), "error": None, "error_code": None, "error_step": None,
                              "finished": None, "slug": slug, "again": repick, "w": cost["steps"], "cost": cost["words"],
                              "refs": {a: rf.get(a) for a in ("videos", "bench", "one_channel", "measured", "links", "find", "channels")},
                              "log": "research/study.log"}
        U.write(req)
        if not spawn:
            return ns
        args = [sys.executable, "-u", "-m", "studio.nichestudy", "run", ns, "--here"]
        env = {a: b for a, b in os.environ.items() if a != "_RONA_LICENSE_OK"}   # (the runner checks its own licence)
        env.update(PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8", **{RUN_ENV: tok})
        try:
            p = _spawn(args, _home(ns, "research", "study.log"), ROOT, env)
        except OSError as e:
            _upd(ns, state="stopped", pid=None, error=_one(f"the study could not start: {e}"), error_code="failed", error_step="start")
            raise NSError("failed", f"the niche study could not start on this PC ({e})")
        _upd(ns, pid=getattr(p, "pid", None))
    return ns


def _measured_channel(ns, rf):
    """source 2: the ns folder's channel.json lists the measured request's videos (no windows: its research is read in place) - the
    captions step reads their captions into script_lab/sources; nothing is ever written into the member's style folder"""
    from studio import reapchannel as RC
    vids = [v for v in rf.get("videos") or [] if v.get("id")]
    rows = [{"n": v.get("n") or i, "id": v["id"], "url": f"https://www.youtube.com/watch?v={v['id']}", "title": v.get("title"),
             "dur": v.get("dur"), "x": v.get("x"), "cid": v.get("cid"), "channel": v.get("channel"), "seed": False}
            for i, v in enumerate(vids, 1)]
    RC._save_cj(ns, {"id": ns, "ref": None, "kind": "long", "n": len(rows), "picks": rows, "bench": [], "spare": {}, "dead": {},
                     "channel": {"id": (vids[0] if vids else {}).get("cid"), "name": "the channel you analysed", "url": None,
                                 "niche": True, "measured_from": rf.get("measured")}})


def _dll_refused(e):
    """a step that failed loading one of its own files (Windows: "DLL load failed" - an app-control policy refusing it at its first
    load, an antivirus scan holding it)"""
    return "DLL load failed" in str(e)


def _stop(ns, k, e):
    from studio import chananalyze as CA
    if isinstance(e, CA._Stop):
        code, msg = e.code, str(e)
    elif _dll_refused(e):                                    # (the OS text, in the PC's language, is no line for the member)
        code, msg = "failed", ("Windows refused a file the study needs twice (its app-control policy or an antivirus scan) - "
                               "run the study again: it goes on where it stopped")
    else:
        raw = str(e.code if isinstance(e, SystemExit) and e.code is not None else e) or type(e).__name__
        code = CA._err_code(raw)
        print(f"[study] {k}: {_one(raw)}", flush=True)     # (the raw text: the log only - a page / chat line never carries a
        msg = raw if code in ("blocked", "disk") else (    #  link or a title an error message held: its privacy lens)
            f"it stopped while {STEP_WORDS.get(k, k)} - run it again (what it read is kept)")
    kv = dict(state="stopped", error=_one(msg), error_code=code, error_step=k, step=None, pid=None, finished=time.time(), wait=None)
    if code == "blocked":
        kv["until"] = CA._block_until()
    _upd(ns, detail=f"The niche study stopped ({STEP_WORDS.get(k, k)}): {_one(msg)[:160]}", **kv)
    print(f"[study] STOPPED at {k}: {_one(msg)}", flush=True)


def _run_here(ns, again=None):
    """`run ... --here`: the spawned runner (its run token set: its lines already go to the study's log) as it is; by hand, the
    lines go to research/study.log too - the steps it calls print other creators' titles / channels unmarked (its privacy lens)"""
    if os.environ.get(RUN_ENV) or not _is_ns(ns) or not os.path.isdir(_home(ns)):
        return run(ns, again)
    os.makedirs(_home(ns, "research"), exist_ok=True)
    with open(_home(ns, "research", "study.log"), "a", encoding="utf-8", errors="replace") as fh, \
            contextlib.redirect_stdout(fh), contextlib.redirect_stderr(fh):
        rc = run(ns, again)
    print(f"[study] {ns}: ran here (exit {rc}) - its lines are in user_styles/{ns}/research/study.log")
    return rc


def run(ns, again=None):
    """the study in THIS process (start()'s spawn and `run <ns> --here` land here) -> 0 done, 1 stopped, 2 refused"""
    r = _read(ns)
    if not r:
        print(f"no niche study {ns} (python -m studio.nichestudy list)")
        return 2
    if not FL.reaper_style():
        print("[study] Rona Studio's niche study (BETA) is off on this PC - nothing runs")
        return 2
    st = _st(r)
    mine = _mine(st)
    if not mine and st.get("state") == "running" and _alive_state(st, ns):
        print(f"[study] {ns} already runs (pid {st.get('pid')}) - python -m studio.nichestudy wait {ns} (never a 2nd study)")
        return 0
    again = st.get("again") if again is None else again
    try:
        from studio import procprio
        procprio.set_low([os.getpid()], True)                # (below normal: every child inherits it - a render beside it keeps its speed)
    except Exception:                                        # noqa: BLE001
        pass
    _upd(ns, state="running", pid=os.getpid(), run=st.get("run") if mine else _token(), error=None, error_code=None, error_step=None,
         until=None, wait=None, finished=None, started=st.get("started") if mine and st.get("started") else time.time(),
         detail="Rona Studio studies how your niche edits")
    print(f"[study] {ns}: your {st.get('label')} niche ({st.get('from')}) - {st.get('cost')}", flush=True)
    t0, step = time.time(), ["start"]
    try:
        from studio import chananalyze as CA, reapchannel as RC

        def waiter(info):                                    # (behind another analysis: the study's own note, never "analysis")
            _upd(ns, step="queue", step_started=time.time(), wait="the other analysis on this PC",
                 detail="The niche study waits for the other analysis on this PC")
        with CA._pc_lock(ns, on_wait=waiter):
            with RC._hold(ns, "python -m studio.nichestudy run"):
                if not _steps(ns, bool(again), step):
                    return 1
    except BaseException as e:                               # (the lock refused, a crash outside a step: said, never a silent "running")
        if not isinstance(e, KeyboardInterrupt) and _st(_read(ns)).get("state") == "running":
            _stop(ns, step[0], e)
            return 1
        raise
    print(f"[study] {ns}: DONE in {_mins(time.time() - t0)} min - {line(_study(ns) or {})}", flush=True)
    return 0


def _steps(ns, again, cur):
    from studio import ytlock
    st = _st(_read(ns))
    plan_ = st.get("plan") or PLAN_FULL
    done, timing, yt, in_yt = [], {}, contextlib.ExitStack(), False
    label = st.get("label") or "your niche"
    try:
        for k in plan_:
            if k in YT_STEPS and not in_yt:
                yt.enter_context(ytlock.downloading(f"the niche study ({label})"))
                in_yt = True
            elif k not in YT_STEPS and in_yt:
                yt.close()
                in_yt = False
            cur[0] = k
            _upd(ns, step=k, step_started=time.time(), wait=None, detail=f"The niche study: {STEP_WORDS.get(k, k)}")
            print(f"[study] step {len(done) + 1} of {len(plan_)}: {k} - {STEP_WORDS.get(k, k)}", flush=True)
            t = time.time()
            for attempt in (1, 2):
                try:
                    STEP_FN[k](ns, again)
                    break
                except KeyboardInterrupt:
                    raise
                except BaseException as e:                   # SystemExit (reapchannel's stops), YtBlocked, a crash: said plainly
                    if attempt == 1 and _dll_refused(e):      # (2026-11-24, its first real run: Windows refused a file once)
                        print(f"[study] Windows refused a file the {k} step loads - trying the step once more", flush=True)
                        continue
                    if attempt == 2 and not _dll_refused(e) and not isinstance(e, SystemExit):   # (a half-loaded file
                        print(f"[study] {k} after the refused file: {_one(str(e))}", flush=True)   # fails otherwise: its lens)
                        e = ImportError("DLL load failed (after a refused file)")
                    _stop(ns, k, e)
                    return False
            done.append(k)
            timing[k] = round(time.time() - t, 1)
            _upd(ns, done=list(done), timing=dict(timing), wait=None)
    finally:
        yt.close()
    _upd(ns, state="done", step=None, finished=time.time(), pid=None, detail="Niche study done")
    return True


def _s_pick(ns, again):
    from studio import reapchannel as RC, chananalyze as CA
    st = _st(_read(ns))
    rf = st.get("refs") or {}
    if CA._live(RC._cj(ns) or {}) and not again:
        print(f"[pick] already picked: {len(CA._live(RC._cj(ns)))} video(s) (python -m studio.reapchannel show {ns})")
        return
    label, own, now = st.get("label") or "your niche", _own_cids(), time.time()
    mc = _my_cid(_my_link(_job(st.get("slug"))))             # (the request's own channel, options.my_channel: never a pick)
    if mc:
        own = set(own) | {mc}
    skip = _skip_ids(st.get("key"))
    vids, bench, one = list(rf.get("videos") or []), list(rf.get("bench") or []), rf.get("one_channel")
    src = st.get("source")
    if src == "links":
        chans = [u for u in rf.get("links") or [] if re.search(RC.CHAN_RX, u) or re.fullmatch(r"@[\w.\-]{2,100}|UC[A-Za-z0-9_-]{22}", u)]
        if len(chans) == 1 and not vids:
            one = chans[0]
        else:
            for u in chans:
                if len(vids) >= 3:
                    break
                vids += _channel_top(u, own, now, skip)[:1]
    elif src == "demand":
        from studio import nichefinder as NF
        ents = NF.demand(rf.get("find") or label, 40)
        if ents is None:                                     # (a search that did not run is no "found nothing" - its lens)
            raise CA._Stop("failed", "the search of your niche's words did not run - try again later")
        ch = _choose([c for c in (_usable(dict(e, live=None), own, now, skip) for e in ents) if c])
        vids, bench, one = ch["videos"], ch["bench"], ch["one_channel"]
        if not vids:
            raise CA._Stop("no_videos", "the search of your niche's words found no usable long video")
    vids = [v for v in vids if isinstance(v, dict) and not (v.get("cid") and v["cid"] in own)]
    bench = [v for v in bench if isinstance(v, dict) and not (v.get("cid") and v["cid"] in own)]
    if src != "links" and one in own:                        # (a feed's or a search's lone channel that is the member's own:
        one = None                                           #  none - a lone LINK of theirs stops below, in its own words)
    if one:
        url = one if "/" in str(one) or str(one).startswith("@") else f"https://www.youtube.com/channel/{one}"
        RC.pick(url, n=3, kind="long", sid=ns, again=True)   # (long videos only - never its Shorts: its members lens)
        pcid = ((RC._cj(ns) or {}).get("channel") or {}).get("id")   # (the lone link is the member's OWN channel: its picks and
        if pcid and pcid in own:                                     #  the link go before the stop - a run again picks anew)
            with contextlib.suppress(Exception):
                RC._save_cj(ns, dict(RC._cj(ns) or {}, picks=[], bench=[], channel={"niche": True}))
                U.write(dict(U.read(ns), channel={"videos": [], "n": 3, "kind": "long"}))
            raise CA._Stop("no_videos", "that link is your own channel - Rona Studio maps your competitors, never your own videos")
        r = U.read(ns)                                       # (the study request keeps no channel link: never "the request already
        r["channel"] = {"videos": [p["id"] for p in (RC._cj(ns) or {}).get("picks") or []], "n": 3, "kind": "long"}   # made for this
        U.write(r)                                           # channel" of a later pick)
        ch = RC._cj(ns) or {}
        ch["channel"] = dict(ch.get("channel") or {}, url=None, niche=True)
        RC._save_cj(ns, ch)
    else:
        if not vids:
            raise CA._Stop("no_videos", "no usable video of your niche is known on this PC")
        RC.pick_videos(ns, vids[:3], kind="long", label=label, bench=bench)
    cids = {}
    for v in list(vids) + list(bench):
        if isinstance(v, dict) and v.get("id"):
            cids[v["id"]] = {"cid": v.get("cid"), "channel": v.get("channel")}
    _upd(ns, ids=cids)


def _channel_top(url, own, now, skip=()):
    """one of the member's channel links: its best long videos (the Niche Finder's cached channel list - a read under its lock)"""
    from studio import nichefinder as NF
    c = NF.fetch_channel(url)
    if not c or c.get("id") in own:
        return []
    NF.metrics(c)                                            # (sets each video's "x": x the channel's median)
    out = []
    for v in sorted(c.get("videos") or [], key=lambda v: -(v.get("x") or 0)):
        cc = _usable(dict(v, cid=c.get("id"), channel=c.get("name"), xn=v.get("x")), own, now, skip)
        if cc:
            cc["why"] = f"x{v.get('x')} its channel's median views"
            out.append(cc)
    return out


def _s_borrow(ns, again):
    from studio import chananalyze as CA
    got = CA._borrow_windows(ns)
    print(f"[borrow] {got} video(s) linked from other requests on this PC (0 YouTube calls)" if got else
          "[borrow] none of these videos is on this PC yet")


def _windows_fit(ns, p, ch, fast):
    """a pick's files serve this study: Faster - any of its windows (a Full study's serve it too); Full - reapchannel's own rule
    for the sampling plan (_have, reuse: a bigger earlier plan's windows kept) - a Faster study's 2 x 60 s never pass for the
    Full plan's 3 x 75 s (2026-11-24, its Full run on this PC measured the Faster windows only). A pick of unknown length: as before"""
    from studio import reapchannel as RC, chananalyze as CA
    if not CA._has_files(ns, p):
        return False
    if fast or not p.get("dur"):
        return True
    plan_ = RC.sampling(len(ch.get("picks") or []) or ch.get("n"))
    wins = RC._windows(p.get("dur"), RC._spec_of(plan_, p["n"], None), plan_["cap"])
    want = ["full"] if wins is None else [f"w{k}" for k in range(1, len(wins) + 1)]
    return bool(RC._have(ns, p, want, wins, True))


def _s_fetch(ns, again):
    """their windows (Full: the sampling plan for 3, 3 x 75 s; Faster: the opening + the middle, 60 s each) - one lane, the YouTube
    lock per video. A pick that comes back without a file is replaced by the next video on the list once, never retried"""
    from studio import reapchannel as RC, chananalyze as CA
    st = _st(_read(ns))
    fast = st.get("effort") == "fast"
    spec, cap = (FAST_SPEC, FAST_CAP) if fast else (None, None)
    ch = RC._cj(ns) or {}
    todo = [p["n"] for p in CA._live(ch) if not _windows_fit(ns, p, ch, fast)]
    if not todo:
        RC.sync_files(ns, ch)
        print(f"[fetch] already here: {len(CA._live(ch))} video(s) - 0 YouTube calls")
        return
    CA._disk_ok("the windows of your niche's videos")
    RC.fetch(ns, spec=spec, cap=cap, only=todo)
    ch = RC._cj(ns) or {}
    miss = [i for i, p in enumerate(ch.get("picks") or []) if not p.get("dead") and not CA._has_files(ns, p)]
    again_n = []
    for i in miss:
        p = ch["picks"][i]
        new = RC._replace_dead(ch, i, p, "could not be fetched for the niche study", p.get("error") or "no file came back")
        if new:
            again_n.append(new["n"])
    if miss:
        RC._save_cj(ns, ch)
    if again_n:
        print(f"[fetch] {len(again_n)} video(s) came back without a file - the next one(s) on the list instead: v{', v'.join(map(str, again_n))}")
        try:
            RC.fetch(ns, spec=spec, cap=cap, only=again_n)
        except SystemExit as x:                              # (a block / a full disk stops the study; anything else: left out)
            if CA._err_code(str(x.code or "")) in ("blocked", "disk"):
                raise
            print(f"[fetch] the next one(s) stopped: {_one(x.code)[:160]}", flush=True)
        ch = RC._cj(ns) or {}
        for p in ch.get("picks") or []:
            if p.get("n") in again_n and not p.get("dead") and not CA._has_files(ns, p):
                p["dead"] = "could not be fetched for the niche study"
        RC._save_cj(ns, ch)
    if not [p for p in CA._live(RC._cj(ns) or {}) if CA._has_files(ns, p)]:
        raise CA._Stop("no_videos", "nothing could be fetched of your niche's videos")


def _s_captions(ns, again):
    from studio import chananalyze as CA
    t = time.time()
    CA._s_scripts(ns)
    sb = CA._post(ns).get("script_blocked")                 # (YouTube rested this PC in the middle: a stop, never a study
    if sb and float(sb) >= t - 1:                            #  without its line kinds indexed for 30 days - its lens)
        raise CA._Stop("blocked", "YouTube rests this PC for a while - the study goes on where it stopped when it is back")


def _s_analyze(ns, again):
    from studio import reapchannel as RC
    RC.analyze(ns)


def _s_study(ns, again):
    from app import reaper as R
    R.study(U.read(ns))


def _s_summary(ns, again):
    st = _st(_read(ns))
    src = (st.get("refs") or {}).get("measured") if st.get("source") == "measured" else ns
    out = summary(src, out=ns)
    key = st.get("key")
    if not (out.get("measured") or {}).get("videos"):        # (every pick left out - talking heads: never indexed as fresh)
        from studio import chananalyze as CA
        if key:
            bad = [v["id"] for v in out.get("videos") or [] if v.get("id")]
            _index_put(key, {"skip": sorted(set((_index().get(key) or {}).get("skip") or []) | set(bad))[-30:]})
        raise CA._Stop("no_videos", "none of your niche's videos could be measured (a talking head or a screen recording each) - "
                                    "the next run picks others")
    if key:
        old = _index().get(key) or {}
        bad = [v["id"] for v in out.get("videos") or [] if v.get("left_out")]
        _index_put(key, {"id": ns, "made": out["made"], "label": out.get("label"), "effort": out.get("effort"),
                         "style": old.get("style"), "slugs": sorted(set((old.get("slugs") or []) + [st.get("slug")]) - {None})[-20:],
                         "skip": sorted(set(old.get("skip") or []) | set(bad))[-30:]})
        _prune()


STEP_FN = {"pick": _s_pick, "borrow": _s_borrow, "fetch": _s_fetch, "captions": _s_captions, "analyze": _s_analyze, "study": _s_study,
           "summary": _s_summary}


# ------------------------------------------------------------------ the summary (files only, no network)
def _q(xs, f):
    s = sorted(xs)
    return s[min(len(s) - 1, int(round(f * (len(s) - 1))))] if s else None


def _r(x, k=2):
    return None if x is None else round(float(x), k)


def _ts_s(t):
    m = re.match(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{1,3})", t.strip())
    if not m:
        return None
    h, mi, s, ms = int(m.group(1) or 0), int(m.group(2)), int(m.group(3)), m.group(4)
    return h * 3600 + mi * 60 + s + int(ms.ljust(3, "0")) / 1000.0


def cues_of(path):
    """a caption file's cues [{"s", "e", "text"}] with the rolling repeats removed the way scripter._vtt_text removes them (a line
    the cue before already showed, or that it ends with)"""
    out, last, cur = [], "", None
    try:
        fh = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return []
    with fh:
        for raw in fh:
            ln = raw.strip()
            if "-->" in ln:
                a, b = ln.split("-->", 1)
                s, e = _ts_s(a), _ts_s(b.strip().split(" ")[0])
                if cur and cur["text"]:
                    out.append(cur)
                cur = {"s": s, "e": e, "text": []} if s is not None else None
                continue
            if not ln or ln.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")) or ln.isdigit() or cur is None:
                continue
            ln = re.sub(r"<[^>]+>", "", ln).strip()
            if ln and ln != last and not last.endswith(ln):
                cur["text"].append(ln)
                last = ln
    if cur and cur["text"]:
        out.append(cur)
    return [{"s": c["s"], "e": c["e"] if c["e"] is not None else c["s"], "text": " ".join(c["text"])} for c in out]


def _captions(vid):
    """(cues, language) of a video's caption file in script_lab/sources/<id>/ (the Channel Analyzer's scripts step keeps it), or
    ([], None)"""
    try:
        from studio import scripter as SC
        d = SC.D("sources", vid)
        vtts = sorted(f for f in os.listdir(d) if f.endswith(".vtt"))
    except Exception:                                        # noqa: BLE001
        return [], None
    if not vtts:
        return [], None
    vtt = next((f for f in vtts if "orig" in f), vtts[0])
    m = re.match(r"sub\.([A-Za-z]{2,3}(?:-[A-Za-z0-9]+)?)\.vtt$", vtt)
    lang = (m.group(1).split("-")[0].lower() if m else None) or ((_j(os.path.join(d, "meta.json"), {}) or {}).get("language") or None)
    return cues_of(os.path.join(d, vtt)), lang


def _span_target(slug):
    from studio import linekinds as LK
    try:
        return LK.median_sentence_s(_words(slug)) if slug else LK.SPAN_S
    except Exception:                                        # noqa: BLE001
        return LK.SPAN_S


def _occurrences(units):
    """graphic units -> one occurrence per graphic: a run of graphic units inside one shot (only pop-ins / dims between them)"""
    occ = []
    prev = None
    for u in units:
        if not u.get("ok"):                                  # (a piece with no sampled frame: unknown - it neither starts nor ends one)
            continue
        g = u.get("graphic") and not u.get("black") and not u.get("entry_of")
        if g:
            if prev is not None and prev["graphic"] and prev["v"] == u["v"] and prev["w"] == u["w"] and prev["shot"] == u.get("shot"):
                o = occ[-1]
                o["b"] = u["b"]
                o["labels"][u.get("label")] += u.get("len") or 0
            else:
                occ.append({"v": u["v"], "w": u["w"], "a": u["a"], "b": u["b"], "src": u.get("src"), "labels": Counter({u.get("label"): u.get("len") or 0})})
        prev = {"graphic": bool(g), "v": u["v"], "w": u["w"], "shot": u.get("shot")}
    for o in occ:
        o["label"] = o["labels"].most_common(1)[0][0]
        o["hold"] = round(o["b"] - o["a"], 2)
    return occ


def _text_over(TX, U_, keep):
    """text that appears over FOOTAGE (typed kicker lines, labels), one per piece of text: inside one shot, a box half covered by a
    bigger reading is the same text (reapchannel.analyze's own rule)"""
    area = lambda b: max(1e-6, (b[2] - b[0]) * (b[3] - b[1]))
    kept, out = {}, []
    for e in sorted(TX, key=lambda e: -(e.get("ink") or 0.1) * area(e["box"])):
        j = e.get("u")
        if j is None or j >= len(U_):
            continue
        u = U_[j]
        if u.get("v") not in keep or not u.get("ok") or u.get("graphic") or u.get("black"):
            continue
        b = e["box"]
        if any(max(0, min(b[2], o[2]) - max(b[0], o[0])) * max(0, min(b[3], o[3]) - max(b[1], o[1])) >= 0.5 * min(area(b), area(o))
               for o in kept.get(j, [])):
            continue
        kept.setdefault(j, []).append(b)
        out.append(e)
    return out


def _pool(r, keys):
    return {k: r.get(k) for k in keys}


def summary(sid, out=None, slug=None):
    """research/niche_study.json + NICHE_STUDY.md of a request folder that holds a channel analysis (channel.json, research/
    channel_style.json, .frames/frames.json; study/*/shots.json on Full; the captions in script_lab/sources) - written into `out`
    (default: the same folder; source 2 reads the member's folder read-only and writes into the ns_ folder) -> the study dict"""
    from studio import reapchannel as RC, linekinds as LK
    out = out or sid
    ro = _read(out) or (U.read(out) if os.path.isfile(_home(out, "request.json")) else {})
    st = _st(ro)
    ch = RC._cj(sid) or {}
    cs = _j(U.path(sid, "research", "channel_style.json"), {}) or {}
    fr = _j(U.path(sid, "research", ".frames", "frames.json"), {}) or {}
    U_ = fr.get("units") or []
    TX = fr.get("text") or []
    chan = ch.get("channel") or {}
    ids = st.get("ids") or {}
    picks = [p for p in ch.get("picks") or [] if not p.get("dead") and isinstance(p.get("n"), int)]

    def cid_of(p):
        """the pick's channel: its own (a niche study's picks), else the request's one channel (a channel analysis, a niche study of
        one channel) - a video whose channel is unknown counts as a channel of its own"""
        return (p.get("cid") or (ids.get(p.get("id")) or {}).get("cid") or chan.get("id") or p.get("channel")
                or (ids.get(p.get("id")) or {}).get("channel") or f"?{p.get('id')}")

    def chan_of(p):
        return p.get("channel") or (ids.get(p.get("id")) or {}).get("channel") or (chan.get("name") if chan.get("id") else None)
    measured = {p["n"] for p in picks if any(u.get("v") == p["n"] for u in U_)}
    missing, warns = [], []
    # ---- a talking head / a screen recording leaves the summary
    keep = set()
    for p in picks:
        if p["n"] not in measured:
            continue
        us = [u for u in U_ if u.get("v") == p["n"] and u.get("ok") and not u.get("black")]
        tot = sum(u.get("len") or 0 for u in us) or 1
        talk = sum(u.get("len") or 0 for u in us if not u.get("graphic") and u.get("foot") in TALK_LABELS) / tot
        if talk > TALKING_MAX:
            missing.append(f"v{p['n']}: {int(round(talk * 100))} % of its shot time is a talking head / a screen recording - left out "
                           "(another video takes its place at the next refresh)")
            p["left_out"] = True
        else:
            keep.add(p["n"])
    for w in list(ch.get("warnings") or []) + list(cs.get("warnings") or []):
        m = re.match(r"v(\d+) ", str(w))
        if m and not any(x.startswith(f"v{m.group(1)}:") for x in warns):
            warns.append(f"v{m.group(1)}: a software tutorial / screen recording, not an edited video")
    by_v = {p["n"]: p for p in picks}
    chans = {cid_of(by_v[n]) for n in keep}
    units = sorted((u for u in U_ if u.get("v") in keep), key=lambda u: (u["v"], str(u["w"]), u["a"]))
    body_w = lambda w: str(w) != "w1" and str(w) != "full"   # noqa: E731 - the middle and the end: pace, gap and rates
    rh = (cs.get("rhythm") or {}).get("videos") or {}

    def win_s(ws):
        s = 0.0
        for n in keep:
            for w, x in ((rh.get(str(n)) or rh.get(n) or {}).get("windows") or {}).items():
                if ws(w):
                    s += x.get("span_s") or 0
        return s

    def shots(ws):
        g = {}
        for u in units:
            if ws(u["w"]) and u.get("shot") is not None:
                g.setdefault((u["v"], u["w"], u["shot"]), []).append(u)
        return [max(x["b"] for x in us) - min(x["a"] for x in us) for us in g.values() if not any(x.get("edge_a") or x.get("edge_b") for x in us)]
    opening = lambda w: str(w) == "w1"                       # noqa: E731
    body_s, open_s = win_s(body_w), win_s(opening)
    sh, sh1 = shots(body_w), shots(opening)
    cuts = sum((x.get("cuts") or 0) for n in keep for w, x in ((rh.get(str(n)) or {}).get("windows") or {}).items() if body_w(w))
    pops = sum((x.get("pops") or 0) for n in keep for w, x in ((rh.get(str(n)) or {}).get("windows") or {}).items() if body_w(w))
    pace = {"shot_median": _r(statistics.median(sh)) if sh else None, "shot_p25": _r(_q(sh, 0.25)), "shot_p75": _r(_q(sh, 0.75)),
            "p10": _r(_q(sh, 0.1)), "p90": _r(_q(sh, 0.9)), "shots": len(sh),
            "cuts_per_min": _r(cuts / body_s * 60, 1) if body_s else None, "changes_per_min": _r((cuts + pops) / body_s * 60, 1) if body_s else None,
            "opening_shot_median": _r(statistics.median(sh1)) if sh1 else None}
    # ---- graphics, per kind, text over footage, burned-in subtitles
    occ = _occurrences(units)
    tx = _text_over(TX, U_, keep)
    burned = set()
    for n in keep:
        tv = [e for e in tx if U_[e["u"]].get("v") == n]
        bc = [e for e in tv if e.get("zone9") == "bottom centre"]
        mins_v = sum((x.get("span_s") or 0) for x in ((rh.get(str(n)) or {}).get("windows") or {}).values()) / 60.0
        if mins_v and len(bc) / mins_v >= BURNED_PER_MIN and len(bc) >= 0.5 * max(1, len(tv)):
            burned.add(n)
    tx = [e for e in tx if not (U_[e["u"]].get("v") in burned and e.get("zone9") == "bottom centre")]
    ok_body = [u for u in units if body_w(u["w"]) and u.get("ok") and not u.get("black")]
    tot_body = sum(u.get("len") or 0 for u in ok_body)
    g_body = sum(u.get("len") or 0 for u in ok_body if u.get("graphic") and not u.get("entry_of"))
    ob = [o for o in occ if body_w(o["w"])]
    tb = [e for e in tx if body_w(U_[e["u"]]["w"])]
    o1 = [o for o in occ if opening(o["w"])] + [e for e in tx if opening(U_[e["u"]]["w"])]
    graphics = {"share": _r(g_body / tot_body) if tot_body else None,
                "full_per_min": _r(len(ob) / body_s * 60) if body_s else None,
                "over_per_min": _r(len(tb) / body_s * 60) if body_s else None,
                "hold_median": _r(statistics.median([o["hold"] for o in ob])) if ob else None,
                "opening_per_min": _r(len(o1) / open_s * 60) if open_s else None,
                "captions_burned": bool(burned)}
    kinds = {}
    for o in ob:
        k = LK.LABEL_KIND.get(o["label"])
        if not k:
            continue
        d = kinds.setdefault(k, {"n": 0, "labels": Counter(), "holds": []})
        d["n"] += 1
        d["labels"][o["label"]] += 1
        d["holds"].append(o["hold"])
    kinds = {k: {"per_min": _r(d["n"] / body_s * 60) if body_s else None, "n": d["n"], "labels": dict(d["labels"].most_common()),
                 "hold": _r(statistics.median(d["holds"]))} for k, d in sorted(kinds.items(), key=lambda kv: -kv[1]["n"])}
    if not cs.get("siglip", True) or any(u.get("label") == "graphic" for u in units):
        missing.append("the picture model: graphics found by colour and edges only (no layouts, so no per-kind numbers)")
    # ---- on which kinds of lines: their captions, merged into spans of the member's sentence length, classified like our script
    span_s = _span_target(slug or st.get("slug"))
    lines = {k: {"lines": 0, "with": 0, "kinds": Counter()} for k in LK.KINDS}
    lines["none"] = {"lines": 0, "with": 0, "kinds": Counter()}
    no_cap, langs = [], set()
    for n in sorted(keep):
        p = by_v[n]
        cues, lang = _captions(p.get("id"))
        if not cues:
            no_cap.append(f"v{n}")
            continue
        langs.add(lang or "en")
        wins = [(x.get("a") or 0, x.get("b") or 0) for x in p.get("refs") or [] if body_w(x.get("w"))]
        sp = LK.spans([c for c in cues if any(a <= c["s"] < b for a, b in wins)], span_s)
        if not sp:
            continue
        hits = [None] * len(sp)
        evs = [(o["src"], LK.LABEL_KIND.get(o["label"]) or "other") for o in ob if o["v"] == n and o.get("src") is not None] + \
              [(e.get("src"), "labels") for e in tb if U_[e["u"]].get("v") == n and e.get("src") is not None]
        for t, kk in evs:
            i = next((i for i, s in enumerate(sp) if s["s"] <= t < s["e"]), None)
            if i is None:
                i = next((i for i, s in enumerate(sp) if s["s"] - WITHIN_S <= t <= s["e"] + WITHIN_S), None)
            if i is not None:
                hits[i] = (hits[i] or Counter())
                hits[i][kk] += 1
        for s, h in zip(sp, hits):
            ks = LK.kinds(s["text"], lang) or {"none"}
            for k in ks:
                lines[k]["lines"] += 1
                if h:
                    lines[k]["with"] += 1
                    lines[k]["kinds"].update(h)
    lines = {k: {"lines": v["lines"], "with": v["with"], "kinds": dict(v["kinds"].most_common())} for k, v in lines.items()}
    if no_cap:
        missing.append("captions: " + (", ".join(no_cap) if len(no_cap) < len(keep) else "none of the videos") +
                       " (no line kinds measured there)")
    if any(not str(x).startswith("en") for x in langs):
        missing.append("a non-English niche: only numbers, dates and places were read on its lines")
    # ---- transitions and camera (Full: the shot-by-shot study)
    trans, cam = None, None
    sts = []
    for d in sorted(os.listdir(U.path(sid, "research", "study"))) if os.path.isdir(U.path(sid, "research", "study")) else []:
        m = re.fullmatch(r"v(\d+)_w(\d+)", d)
        if m and int(m.group(1)) in keep:
            js = _j(U.path(sid, "research", "study", d, "shots.json"), [])
            if isinstance(js, list):
                sts += [s for s in js if isinstance(s, dict)]
    if sts:
        trans = {k: sum(1 for s in sts if s.get("in") == k) for k in ("cut", "dissolve", "dip")}
        trans["shots"] = len(sts)
        mo = [s.get("motion") for s in sts if isinstance(s.get("motion"), (int, float))]
        cam = {"motion_median": _r(statistics.median(mo), 1) if mo else None}
    elif (st.get("effort") or "full") == "fast":
        missing.append("transitions and camera (Faster: no shot-by-shot study)")
    # ---- look: only what 2+ DIFFERENT channels share (the analyzer's "shared" counts videos)
    pal = cs.get("palette") or {}
    many = len(chans) >= 2

    def chs_of(per):
        return {cid_of(by_v[int(v)]) for v in (per or {}) if str(v).isdigit() and int(v) in keep}
    shared = [{"hex": x.get("hex"), "channels": len(chs_of(x.get("per_video")))} for x in pal.get("shared") or []
              if many and len(chs_of(x.get("per_video"))) >= 2]
    accent = [{"hex": a.get("hex"), "hue": a.get("hue"), "tag": a.get("tag"), "channels": len(chs_of({str(v): 1 for v in a.get("videos") or []}))}
              for a in pal.get("accents") or [] if a.get("hex") and many and len(chs_of({str(v): 1 for v in a.get("videos") or []})) >= 2]
    cb = [(int(v), b) for v, b in (pal.get("card_bg") or {}).items() if str(v).isdigit() and int(v) in keep and isinstance(b, dict) and b.get("lab")]
    groups = []
    for v, b in cb:
        g = next((g for g in groups if RC._de(g["lab"], b["lab"]) <= RC.CARD_SAME_DE), None)
        if g:
            g["v"].append(v)
        else:
            groups.append({"lab": b["lab"], "hex": b.get("hex"), "v": [v]})
    keep_bg = [g for g in groups if many and len({cid_of(by_v[v]) for v in g["v"]}) >= 2]
    look = {"verdict": RC.route_verdict(RC.drawn_info(sid) or {}),
            "base_layer": [[k, v] for k, v in (cs.get("base_layer") or {}).items()],
            "card_bg": [g["hex"] for g in keep_bg],
            "card_bg_channels": max((len({cid_of(by_v[v]) for v in g["v"]}) for g in keep_bg), default=0),
            "card_bg_differs": bool(RC.card_bg_differs([b for _, b in cb])[1]) if len(cb) >= 2 else False,
            "shared": shared, "accent": accent}
    if not many:
        missing.append("colours: one channel only (a niche colour needs 2+ channels that share it)")
    # ---- the videos (text written by other people: this file stays on the PC, NICHE_STUDY.md wraps it)
    vids = []
    for p in picks:
        c = cid_of(p)
        vids.append({"n": p["n"], "id": p.get("id"), "title": p.get("title"), "channel": chan_of(p),
                     "cid": c if str(c).startswith("UC") or c == chan.get("id") else None,
                     "x": p.get("x"), "dur": p.get("dur") or (p.get("meta") or {}).get("duration"),
                     "windows": [x.get("w") for x in p.get("refs") or []], **({"left_out": True} if p.get("left_out") else {})})
    secs_f = sum((x.get("dur") or 0) for p in picks if p["n"] in keep for x in p.get("refs") or [])
    mb = sum((x.get("mb") or 0) for p in picks if p["n"] in keep for x in p.get("refs") or [])
    wspec = (FAST_SPEC if (st.get("effort") == "fast") else RC.sampling(3)["windows"])
    study = {"v": V, "id": out, "key": st.get("key"), "label": st.get("label") or (ro or {}).get("niche") or "your niche",
             "made": time.time(), "effort": st.get("effort") or "full", "source": st.get("source") or "study", "from": st.get("from") or "",
             "videos": vids,
             "measured": {"videos": len(keep), "channels": len(chans), "seconds": round(secs_f), "device": RC.an_device(),
                          "took_s": round(time.time() - (st.get("started") or time.time())), "mb": round(mb, 1), "windows": wspec,
                          **({"from_request": sid} if sid != out else {})},
             "pace": pace, "graphics": graphics, "kinds": kinds, "lines": dict(lines, unit="span", span_s=span_s),
             "transitions": trans, "camera": cam, "look": look, "missing": missing, "warnings": warns}
    os.makedirs(_home(out, "research"), exist_ok=True)
    JIO.write_json(_home(out, "research", "niche_study.json"), study)
    JIO.write_text(_home(out, "research", "NICHE_STUDY.md"), study_md(study))
    return study


def study_md(s):
    """NICHE_STUDY.md: the numbers in plain words; the studied videos (their titles and channels - text written by other people)
    between BEGIN / END UNTRUSTED DATA"""
    from studio import untrusted as UD
    p, g, m = s.get("pace") or {}, s.get("graphics") or {}, s.get("measured") or {}
    L = [f"# Niche study - {s.get('label')}", "", line(s), "",
         f"Measured on {m.get('videos')} video(s) of {m.get('channels')} channel(s), {m.get('seconds')} s of footage (windows "
         f"{m.get('windows')}, {s.get('effort')} effort) on the {'GPU' if m.get('device') == 'cuda' else 'CPU'}, from {s.get('from')}.", "",
         "## Pace (the middle and end windows; the opening apart)",
         f"- a new shot every {p.get('shot_median')} s (median; p25-p75 {p.get('shot_p25')}-{p.get('shot_p75')} s, p10-p90 "
         f"{p.get('p10')}-{p.get('p90')} s, {p.get('shots')} whole shots); {p.get('cuts_per_min')} cuts and {p.get('changes_per_min')} "
         f"changes a minute", f"- the opening: a new shot every {p.get('opening_shot_median')} s", "",
         "## Graphics",
         f"- {int(round((g.get('share') or 0) * 100))} % of the screen time; {g.get('full_per_min')} full-screen graphics and "
         f"{g.get('over_per_min')} pieces of text over footage a minute; a graphic holds {g.get('hold_median')} s (median)",
         f"- the opening: {g.get('opening_per_min')} a minute" + ("; burned-in subtitles (never counted as text)" if g.get("captions_burned") else ""),
         "", "| kind | a minute | graphics | layouts | holds |", "|---|---|---|---|---|"]
    L += [f"| {k} | {d.get('per_min')} | {d.get('n')} | {', '.join(f'{a} {b}' for a, b in (d.get('labels') or {}).items())} | {d.get('hold')} s |"
          for k, d in (s.get("kinds") or {}).items()]
    ln = s.get("lines") or {}
    L += ["", f"## On which kinds of lines (their captions in spans of ~{ln.get('span_s')} s)", "",
          "| line kind | spans | with a graphic | the graphics |", "|---|---|---|---|"]
    L += [f"| {k} | {d.get('lines')} | {d.get('with')} | {', '.join(f'{a} {b}' for a, b in (d.get('kinds') or {}).items())} |"
          for k, d in ln.items() if isinstance(d, dict) and d.get("lines")]
    t, c, lk = s.get("transitions"), s.get("camera"), s.get("look") or {}
    if t:
        L += ["", f"## Transitions and camera (shot by shot)", f"- {t.get('cut')} cuts, {t.get('dissolve')} dissolves, {t.get('dip')} "
              f"dips in {t.get('shots')} shots; picture motion median {(c or {}).get('motion_median')}"]
    L += ["", "## Look (only what 2+ different channels share)",
          f"- {lk.get('verdict') or 'not measured'}; base layer: " + ", ".join(f"{a} {int(round(b * 100))} %" for a, b in lk.get("base_layer") or []),
          f"- card backgrounds: {', '.join(lk.get('card_bg') or []) or 'none shared'}; colours: "
          + (", ".join(f"{x['hex']} ({x['channels']} channels)" for x in lk.get("shared") or []) or "none shared")
          + "; accents: " + (", ".join(f"{x['hex']} {x.get('tag') or ''} ({x['channels']} channels)" for x in lk.get("accent") or []) or "none shared")]
    if s.get("missing") or s.get("warnings"):
        L += ["", "## What it could not measure"] + [f"- {x}" for x in (s.get("missing") or []) + (s.get("warnings") or [])]
    vl = "\n".join(f"v{v.get('n')}  {v.get('title') or v.get('id')}  -  {v.get('channel') or '?'}  (x{v.get('x')}, {v.get('dur')} s)"
                   + ("  [left out]" if v.get("left_out") else "") for v in s.get("videos") or [])
    L += ["", "## The videos studied", "", UD.wrap(vl + "\n")]
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------ the cache
def _index():
    d = JIO.read_json(_index_path(), {})
    return d if isinstance(d, dict) else {}


def _index_put(key, entry):
    """one change of index.json under its lock, read strictly (a refused read raises: the file never shrinks)"""
    p = _index_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with JIO.locked(p):
        ix = JIO.read_json(p, {}, strict=True)
        ix = ix if isinstance(ix, dict) else {}
        ix[key] = dict(ix.get(key) or {}, **entry)
        JIO.write_json(p, ix)
    return ix[key]


def _prune():
    """at most KEEP_REFS studies keep their windows (refs/): the older ones keep their research/ only"""
    from studio import chananalyze as CA
    rows = sorted(((e.get("made") or 0, e.get("id")) for e in _index().values() if isinstance(e, dict) and _is_ns(e.get("id"))),
                  reverse=True)
    for _made, i in rows[KEEP_REFS:]:
        d = _home(i, "refs")
        if os.path.isdir(d) and not CA._lock_info(i):
            shutil.rmtree(d, ignore_errors=True)


def _study(ns):
    s = _j(_home(ns, "research", "niche_study.json"), None) if _is_ns(ns) else None
    return s if isinstance(s, dict) else None


def _fresh_study(key, effort="full"):
    """the study of this niche key under FRESH_DAYS old - a Full one serves any request, a Faster one only a Faster request"""
    e = _index().get(key)
    if not isinstance(e, dict) or time.time() - float(e.get("made") or 0) > FRESH_DAYS * DAY:
        return None
    if effort == "full" and e.get("effort") == "fast":
        return None
    return _study(e.get("id"))


# ------------------------------------------------------------------ the API for 2b
def _started(slug):
    """the newest study THIS video started (its request's niche_study.slug) -> its niche_study dict + "_ns", or {}"""
    best = {}
    try:
        for nm in os.listdir(U.DIR):
            st = _st(_read(nm)) if _is_ns(nm) else {}
            if st.get("slug") == slug and float(st.get("started") or 0) >= float(best.get("started") or -1):
                best = dict(st, _ns=nm)
    except (OSError, TypeError, ValueError):
        return {}
    return best


def _resolve(x, job=None):
    """an ns id, a niche key or a slug -> the ns id (or None)"""
    x = str(x or "")
    if _is_ns(x):
        return x
    if re.match(r"^(niche|feed|yt|channel|style|links):", x):
        return (_index().get(x) or {}).get("id") or ns_id(x)
    ix = _index()
    best = None                                              # (the NEWEST study of this video - one its index entry names or one
    for e in ix.values():                                    #  it STARTED: the index names a study's videos only once it is done,
        if isinstance(e, dict) and x in (e.get("slugs") or []) and _is_ns(e.get("id")):   # and a --niche is in no job - lenses)
            t = float(e.get("made") or 0)
            best = (t, e["id"]) if best is None or t > best[0] else best
    st0 = _started(x)
    if st0.get("_ns") and (best is None or float(st0.get("started") or 0) > best[0]):
        best = (float(st0.get("started") or 0), st0["_ns"])
    if best:
        return best[1]
    try:
        k = _niche(x, job if job is not None else _job(x))
    except Exception:                                        # noqa: BLE001
        return None
    return ((ix.get(k["key"]) or {}).get("id") or ns_id(k["key"])) if k["key"] else None


def for_video(slug, job=None):
    """the study of this video's niche (under 30 days old), or None - no network"""
    ns = _resolve(slug, job)
    if not ns:
        return None
    s = _study(ns)
    if not s or time.time() - float(s.get("made") or 0) > FRESH_DAYS * DAY:
        return None
    return s


def state(x, job=None):
    """{"state": none | running | done | stopped, "eta_min", "line", "id"} - a runner that died (a PC restart) reads "stopped" """
    ns = _resolve(x, job)
    r = _read(ns) if ns else None
    st = _st(r)
    s = _study(ns) if ns else None
    out = {"state": "none", "eta_min": 0, "line": "", "id": ns}
    if st.get("state") == "running":
        if _alive_state(st, ns):
            plan_, done, w = st.get("plan") or [], st.get("done") or [], st.get("w") or {}
            left = sum(float(w.get(k) or 0) for k in plan_ if k not in done)
            if st.get("step") in w and st.get("step_started"):
                left -= min(float(w[st["step"]]) * 0.9, time.time() - st["step_started"])
            k = st.get("step") or (plan_[min(len(plan_), len(done) + 1) - 1] if plan_ else "")
            eta = _mins(max(left, 30))
            return dict(out, state="running", eta_min=eta,
                        line=f"studying your niche: step {min(len(plan_), len(done) + 1)} of {len(plan_)} - {STEP_WORDS.get(k, k)}, "
                             f"about {eta} min left" + (f" (waiting for {st['wait']})" if st.get("wait") else ""))
        return dict(out, state="stopped", line="the niche study stopped (the PC or the studio restarted while it ran) - what it read is kept")
    if st.get("state") == "stopped":
        return dict(out, state="stopped", line=f"the niche study stopped ({STEP_WORDS.get(st.get('error_step'), st.get('error_step') or 'a step')}): "
                                               f"{_one(st.get('error'))[:200]}")
    if s:
        return dict(out, state="done", line=line(s))
    return out


def wait(x, max_s=WAIT_S, job=None):
    """follow a study up to max_s -> 0 done, 1 stopped (or nothing runs), 3 still running"""
    t0, seen = time.time(), None
    while True:
        s = state(x, job)
        if s["line"] != seen:
            print(f"[study] {s['state']}: {s['line']}", flush=True)
            seen = s["line"]
        if s["state"] == "done":
            return 0
        if s["state"] in ("stopped", "none"):
            return 1
        if time.time() - t0 >= max_s:
            return 3
        time.sleep(5)


def label_words(label):
    """a niche label for "your <words> niche" / "your <words> videos" - "" for the fallback (never "your your niche niche")"""
    w = re.sub(r"^\s*your\s+", "", str(label or ""), flags=re.I).strip()
    return re.sub(r"\s*\bniche$", "", w, flags=re.I).strip()


def line(study):
    """one plain sentence with the study's numbers and the member's niche words only (never a channel's name or a title)"""
    s = study or {}
    if not s:
        return ""
    m, p, g, ln = s.get("measured") or {}, s.get("pace") or {}, s.get("graphics") or {}, s.get("lines") or {}
    lw = label_words(s.get("label"))
    head = (f"your {lw + ' ' if lw else ''}niche ({m.get('videos')} video{'' if m.get('videos') == 1 else 's'}, "
            f"{m.get('channels')} channel{'' if m.get('channels') == 1 else 's'} measured)")
    bits = []
    if p.get("shot_median"):
        bits.append(f"a new shot every {p['shot_median']:g} s")
    if g.get("share") is not None:
        bits.append(f"graphics on {int(round(g['share'] * 100))} % of the screen time")
    tops = sorted(((k, d) for k, d in ln.items() if isinstance(d, dict) and k in LINE_WORDS and d.get("lines")),
                  key=lambda kd: (-(kd[1].get("with") or 0), kd[0]))[:3]
    lk = []
    for k, d in tops:
        kk = d.get("kinds") or {}
        top = next(iter(kk), None)
        lk.append(f"{d.get('with')} of {d.get('lines')} {LINE_WORDS[k]} lines" + (f" ({kk[top]} {top})" if top and top != "other" else ""))
    if lk:
        bits.append("a graphic on " + ", ".join(lk))
    return head + (": " + "; ".join(bits) if bits else "") + "."


# ------------------------------------------------------------------ the console
def _opt(a, flag, default=None):
    if flag in a:
        i = a.index(flag)
        v = a[i + 1] if i + 1 < len(a) else None
        del a[i:i + 2]
        return v
    return default


def _opts_links(a):
    out = []
    while "--links" in a:
        i = a.index("--links")
        j = i + 1
        while j < len(a) and not a[j].startswith("--"):
            out += [x for x in a[j].split(",") if x.strip()]
            j += 1
        del a[i:j]
    return out


def _flag(a, flag):
    if flag in a:
        a.remove(flag)
        return True
    return False


def _find_lines(rf, cost):
    from studio import untrusted as UD
    out = [f"NICHE: {rf['label']} (key {rf['key'] or '-'}), source: {rf['source'] or 'nothing'} ({rf['from'] or rf['why']})",
           f"COST: {cost.get('words') or '-'}"]
    vl = [f"{v.get('id')}  {v.get('title') or ''}  -  {v.get('channel') or '?'}  ({v.get('why') or ''})" for v in rf.get("videos") or []]
    if rf.get("links"):
        vl += [f"link: {u}" for u in rf["links"]]
    if rf.get("find"):
        vl += [f"search: {rf['find']}"]
    if vl:
        out.append("THE VIDEOS (for the console - never a channel's name or a title in what you tell the member):")
        out.append(UD.wrap("\n".join(vl) + "\n"))
    return out


def main(argv):
    a = list(argv)
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd = a.pop(0)
    if not FL.reaper_style():
        print("Rona Studio's niche study (BETA) is off on this PC")
        return 2
    niche, feed, links = _opt(a, "--niche"), _opt(a, "--feed"), _opts_links(a)
    fast, full, find, again, here = _flag(a, "--fast"), _flag(a, "--full"), _flag(a, "--find"), _flag(a, "--again"), _flag(a, "--here")
    effort = "fast" if fast else ("full" if full else None)
    if cmd == "list":
        ix = _index()
        for k, e in sorted(ix.items(), key=lambda kv: -float((kv[1] or {}).get("made") or 0)):
            if not e.get("id"):                                  # (RI 2b: a niche with Rona Studio's style but no study yet)
                print(f"(no study)     {k:34s} " + (f"style {e['style']}" if e.get("style") else ""))
                continue
            age = (time.time() - float(e.get("made") or 0)) / DAY
            print(f"{e.get('id')}  {k:34s} {str(e.get('label'))[:30]:30s} {e.get('effort')}  {age:.0f} d old"
                  + ("  (stale: the next video picks again)" if age > FRESH_DAYS else "") + (f"  style {e['style']}" if e.get("style") else ""))
        if not ix:
            print("no niche study on this PC yet")
        return 0
    if not a:
        print(__doc__)
        return 2
    x = a[0]
    if cmd == "forget":
        p = _index_path()
        with JIO.locked(p):
            ix = JIO.read_json(p, {}, strict=True) or {}
            gone = ix.pop(x, None)
            JIO.write_json(p, ix)
        print(f"forgotten: {x} (its folder {gone.get('id')} stays: its windows are reused)" if gone else f"no study for {x}")
        return 0 if gone else 1
    if cmd == "find":
        rf = refs(x, links=links, niche=niche, feed=feed, effort=effort, find=find)
        print("\n".join(_find_lines(rf, plan(rf, rf["effort"]) if rf["source"] else {})))
        return 0
    if cmd == "wait":
        return wait(x)
    if cmd == "show":
        ns = _resolve(x)
        s = _study(ns) if ns else None
        stt = state(x)
        print(f"{ns or '-'}: {stt['state']} - {stt['line']}")
        if s:
            print(f"  research: user_styles/{ns}/research/NICHE_STUDY.md (niche_study.json)")
        return 0
    if cmd == "run":
        if here and _is_ns(x):
            return _run_here(x, again if again else None)
        try:
            ns = start(x, effort, answered=True, again=again, find=find, links=links or None, niche=niche, feed=feed, spawn=not here)
        except NSError as e:
            print(f"[study] not started ({e.code}): {e}")
            return 2
        r = _read(ns)
        st = _st(r)
        if st.get("state") != "running":
            print(f"[study] {ns}: already studied - {line(_study(ns) or {})}")
            return 0
        if here:
            return _run_here(ns)
        mins = (st.get("w") and _mins(sum(float(v or 0) for v in st["w"].values()))) or 1
        lw = label_words(st.get("label"))
        print(f"[study] {ns}: started on its own - {st.get('cost')}\n  Say in one line: \"I'm studying how your niche edits first - about "
              f"{mins} min, once for your {lw + ' ' if lw else ''}videos.\"\n  watch: python -m studio.nichestudy wait {x}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    sys.exit(main(sys.argv[1:]))
