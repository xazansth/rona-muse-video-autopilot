# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""GTA 6 STREAM FARM - the CLIP MEMORY (V5.1, 2026-11-17; Rona: "a clip memory ... folders of each video idea clips saved for you",
"their calls to choose how many video ideas they want because it depends on their storage").

Several GTA 6 streams are watched at once (studio.livewatch, context "gta6"); the shared brain (studio.livebrain) scores every 10-s
window of their recordings against the VIDEO IDEAS below and files the good moments into a folder per idea - other streamers'
gameplay as footage the GTA 6 pipeline can use for a video on that idea (through the existing consent + credit gates).

  python -m studio.livewatch memory [--cap N] [--per N] [--drop <idea key>] [--pin <key>|--unpin <key>]   the memory + its settings
  python -m studio.livewatch take <clip id> --cue N [--script <sid>] [--from s --to s] [--box x,y,w,h] [--member-said-yes]
                                                                       a clip -> My gameplay for that shot (part C)

IDEAS (ideas()): 1. the shipped seeds (library/gta6/live_ideas.json: police chases, easter eggs, the map, cars, money, glitches,
GTA 5 vs 6, missed details, first reactions, wildlife, tips, Lucia + Jason); 2. the idea lab's cards (library/gta6/lab/ideas.json,
not dismissed, newest 30: their title + idea words; a card in a seed's format borrows its picture tags); 3. the member's GTA scripts'
shot lists (newest 5 with a capture list): one idea "Shots for: <title>" per script, each shot's WHAT / WHERE words + one picture
prompt - a moment matching a shot is filed with its "cue". An idea's key is "<idea>-<game>": GTA 5 rehearsal clips never mix with
GTA 6 ones. Ideas whose format the GTA 6 Farm's phase plays now (its long / Shorts lists) rank x1.3.

THE SCORER (rule-based, v1) per 10-s window w (rec seconds) and idea i: said = the streamer's words in [w-5, w+15] (a strong word 2,
another 1, at most 4); pic = the best SigLIP score of the idea's picture phrases on the frames (one every 6 s) in [w-5, w+15]: >= 0.20
-> 2, >= 0.10 -> 1 (a script shot's own prompt: >= 0.20 -> 2, >= 0.12 -> 1); chat = distinct chatters writing the idea's chat words in [w, w+25]: >= 3 -> 1, >= 8 -> 2; spike = a chat spike or
a loud spike in [w-5, w+15] -> 1; scene: a gameplay idea needs >= 60 % gameplay frames in the window. KEEP when said + pic + chat +
spike >= 4 from >= 2 kinds, or said >= 4 with a strong word on gameplay frames; the clip = [w-8, w+22] (adjacent keeps merge, <= 45
s), >= 90 s between two clips of one idea on one watch. With less than 3 GB of RAM free the brain LOADS no model ("light"): no idea
clips then (the quick reaction clips still come); SigLIP + WhisperX loaded already keep working down to 2 GB - the idea scorer only
with BOTH loaded (livebrain.waits: one alone, the watch waits doing nothing - "light").

GTA RULES per moment (game_ok): GTA 6 = the tools' gates open (gtacue.gates_open(): since 2026-11-17 14:45 UTC - the owner opened
them before the game is out, to catch bugs; before it "prelaunch" and the card rehearsed on GTA 5), the moment's Twitch time known,
the Twitch category is GTA VI (no
category: the title must name it - "game: unconfirmed"), the title passes gtacue.gta6_check (no leak, RP, mod, trailer, another
game); a GTA 6 moment from before the RELEASE (its Twitch time before gtacue.unlock_ts() = 2026-11-18 10:00 UTC, or filed while
gtacue.unlocked() is False) is filed with "before_release": true - its note, its idea.json entry, the brain's record and a take's
creator meta - so a later cleanup / the review can tell them apart (the fill's look reads "LOOK extra carefully" on it). The GTA 5
rehearsal: category Grand Theft Auto V + gtacue.game_check("gta5"). A moment that fails is
not filed (the row says why) - it stays a reaction moment (quick clip) only.

FILES (this PC, git-ignored): library/gta6/live/ (RONA_LIVE_MEMORY_DIR in tests) - memory.json {cap_ideas, clips_per_idea, pins},
ideas/<key>/idea.json, ideas/<key>/clips/<cid>.mp4 (16:9, NO sound: the game radio is licensed music, the streamer's voice is not the
member's) + .jpg + _sheet.jpg + .json (the note: streamer, site, time, why, words, tags, credit "Gameplay: <Streamer> (Twitch)" - a
YouTube watch's "(YouTube)" -, rights, game, violence), ideas/<key>/NOTES.md. A clip filed under two ideas = two hard links (copied
when linking fails): the disk counts it once. STORAGE = the member's number of ideas: over the cap the weakest idea goes (rank = its 5
best scores x streamers x the phase boost x freshness, halved every 3 days without a clip; pinned ideas never); each idea keeps its
best clips_per_idea clips; under the free-disk floor + 2 GB (8 GB) no new clip is saved - the memory never takes the disk below the
floor, and nothing already saved is deleted for it (the recordings' own 6-GB floor stops the watches). v2 (designed, not built): an
LLM pass over transcript windows, idea proposals, ranking with format heat / lab evidence, automatic facecam boxes."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, datetime as _dt, glob, json, math, os, re, shutil, subprocess, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEDS_P = os.path.join(ROOT, "library", "gta6", "live_ideas.json")
CAP_DEF, PER_DEF = 12, 10
CLIP_MB_DEF, EXTRA_MB = 12.0, 0.15
FRAME_S = 6.0
WIN = 10.0
SCENES = {"gameplay": "a screenshot of video game gameplay", "webcam": "a webcam video of a person talking to the camera",
          "menu": "a video game menu or map screen", "brb": "a starting soon or be right back screen"}
KEY_RX = re.compile(r"[a-z0-9_]{2,60}-(?:gta6|gta5)")
CID_RX = re.compile(r"[a-z0-9_-]{3,90}_i\d{4}")
_M = {}
_M_LOCK = threading.Lock()                                # (2026-11-22) the ideas + the patterns in _M: the page server is threaded
_TXT = {}                                                 # SigLIP text embeddings per phrase set (the brain)
_TAIL = {}                                                # watch slug -> livechat.ChatTail (the brain reads each chat incrementally)
_RJK = {}                                                 # (2026-11-22) path -> (its stat signature, its JSON): _rj_kept
_CUE_RX = {}                                              # (2026-11-22) a cue's words -> their compiled patterns (said_score / _cue_of)
_NONE = object()


def mem_d(*a):
    return os.path.join(os.environ.get("RONA_LIVE_MEMORY_DIR") or os.path.join(ROOT, "library", "gta6", "live"), *a)


def _rj(p, d=None):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return d


def _rj_kept(p, d=None):
    """(2026-11-22) _rj(p, d) parsed once per version of the file: kept on its stat signature (studio.statcache - one changed in the
    last RACY_S s is read again) - SHARED: read it, never change it (the ideas read every script's meta.json on every poll)"""
    from studio import statcache as SCC
    s = SCC.sig(p)
    if s is None:
        return _rj(p, d)
    with _M_LOCK:
        hit = _RJK.get(p)
    if hit is not None and hit[0] == s:
        return hit[1]
    v = _rj(p, _NONE)
    if v is _NONE:
        return d
    if not SCC.racy(s):
        with _M_LOCK:
            if len(_RJK) >= 4000:
                _RJK.clear()
            _RJK[p] = (s, v)
    return v


def _wj(p, obj):
    from studio.livesrc import wj
    wj(p, obj)


@contextlib.contextmanager
def _lock(wait=30.0):
    """one writer of the memory at a time (the brain files, the page prunes / pins / removes)"""
    from studio.fslock import drop_stale, excl_open
    os.makedirs(mem_d(), exist_ok=True)
    f = mem_d(".memory.lock")
    end = time.time() + wait
    while True:
        try:
            fd = excl_open(f)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            break
        except FileExistsError:
            try:
                old = time.time() - os.path.getmtime(f) > 120
            except OSError:
                old = True
            if old and drop_stale(f):
                continue
            if time.time() > end:
                raise TimeoutError("the clip memory is busy")
            time.sleep(0.1)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            os.remove(f)


def settings():
    s = _rj(mem_d("memory.json"), {}) or {}
    return {"cap_ideas": int(s.get("cap_ideas") or CAP_DEF), "clips_per_idea": int(s.get("clips_per_idea") or PER_DEF),
            "pins": [p for p in s.get("pins") or [] if KEY_RX.fullmatch(str(p))], "updated": s.get("updated")}


def set_settings(cap=None, per=None, pin=None, unpin=None):
    with _lock():
        s = settings()
        if cap is not None:
            s["cap_ideas"] = max(3, min(100, int(cap)))
        if per is not None:
            s["clips_per_idea"] = max(3, min(30, int(per)))
        if pin and KEY_RX.fullmatch(pin) and pin not in s["pins"]:
            s["pins"].append(pin)
        if unpin:
            s["pins"] = [p for p in s["pins"] if p != unpin]
        s["updated"] = time.time()
        _wj(mem_d("memory.json"), s)
    return s


# ------------------------------------------------------------------------------------------------ the ideas
def _phase_formats():
    try:
        from studio import gta6 as G
        ph = G.phase()
        return set(ph.get("long", []) + ph.get("shorts", []))
    except Exception:                                     # noqa: BLE001
        return set()


def seeds():
    return [i for i in (_rj(SEEDS_P, {}) or {}).get("ideas") or [] if isinstance(i, dict) and i.get("id")]


def _lab():
    try:
        from studio import gta6lab as LB
        b = LB.board()
    except Exception:                                     # noqa: BLE001
        return []
    out = []
    for c in (b.get("ideas") or [])[:60]:
        if c.get("status") == "dismissed" or not c.get("versions"):
            continue
        v = c["versions"][-1]
        title = str(v.get("title") or v.get("mine_title") or "").strip()
        if title:
            out.append({"id": c["id"], "title": title, "text": str(v.get("idea") or v.get("mine") or ""), "format": v.get("format"),
                        "created": c.get("created") or 0})
    return sorted(out, key=lambda x: -x["created"])[:30]


def _scripts():
    try:
        from studio import gta6 as G, scripter as SC
        d = SC.D("scripts")
        names = os.listdir(d)
    except Exception:                                     # noqa: BLE001
        return []
    rows = []
    for sid in names:
        m = _rj_kept(os.path.join(d, sid, "meta.json"), {}) or {}      # (read only - 2026-11-22)
        if not str(m.get("catalog") or "").startswith("gta6:") or m.get("short") or not (m.get("cues") or {}).get("captures"):
            continue
        rows.append((m.get("created") or 0, sid, m.get("title") or sid))
    out = []
    for _, sid, title in sorted(rows, reverse=True)[:5]:
        try:
            from studio import gta6 as G, gtacue as GC
            cues = [{"cue": c["cue"], "words": _cue_words(GC, c), "what": str(c.get("what") or "")[:120]}
                    for c in G.capture(sid, write_files=False)["cues"] if c.get("cue") and c.get("what")]
        except (Exception, SystemExit):                   # noqa: BLE001 - a script without its shot list
            continue
        if cues:
            out.append({"sid": sid, "title": title, "cues": cues})
    return out


_CQ = {}                                                  # (2026-11-22) a shot's (what, where) -> its gtacue.cue_query words


def _cue_words(GC, c):
    """gtacue.cue_query(c) - worked out once per shot text (it reads only its what + where; the ideas asked it again for every cue
    of every script on every poll). A stand-in for cue_query (a test's): asked every time"""
    if not str(getattr(getattr(GC.cue_query, "__code__", None), "co_filename", "")).endswith("gtacue.py"):
        return GC.cue_query(c)
    k = (c.get("what"), c.get("where"))
    try:
        with _M_LOCK:
            hit = _CQ.get(k)
    except TypeError:                                     # (an unhashable what / where: asked as it is)
        return GC.cue_query(c)
    if hit is None:
        hit = GC.cue_query({"what": k[0], "where": k[1]})
        with _M_LOCK:
            if len(_CQ) >= 4096:
                _CQ.clear()
            _CQ[k] = hit
    return hit


def _content_words(text, n=8):
    try:
        from studio import gta6 as G
        return list(dict.fromkeys(G._toks(text)))[:n]
    except Exception:                                     # noqa: BLE001
        return [w for w in re.findall(r"[a-z]{4,}", (text or "").lower())][:n]


def ideas(game="gta6"):
    """every idea the brain scores against -> [{"key", "id", "game", "title", "source", "ref", "format", "needs", "strong", "words",
    "chat", "tags", "cues", "boost", "first_min", "spike_req"}]. (2026-11-22) Kept while what it is made of stays the same - the
    seeds, the idea lab's cards, the scripts' shot lists (studio.gta6 capture: cached on their own files) and the phase's formats -
    never on a timer: a script added / edited / removed shows on the next call (it was kept 10 minutes, and worked out again inside
    the page's poll: the hunter's view timed out). RONA_GTA6_NOCACHE=1: worked out every time"""
    try:
        from studio import gta6 as G
        scope = G.poll_scope()                            # (its 5 scripts' shot lists check My gameplay / the shot list once)
    except Exception:                                     # noqa: BLE001
        scope = contextlib.nullcontext()
    with scope:
        hot = _phase_formats()
        sd, lab, scs = seeds(), _lab(), _scripts()
    ins = (sd, lab, scs, sorted(hot, key=str))
    with _M_LOCK:
        c = _M.get(("ideas", game))
    if c and c[0] == ins and os.environ.get("RONA_GTA6_NOCACHE") != "1":
        return c[1]
    out, by_fmt = [], {}
    for s in sd:
        i = {"id": s["id"], "title": s["title"], "source": "seed", "ref": s["id"], "format": s.get("format"), "needs": s.get("needs", "gameplay"),
             "strong": [w.lower() for w in s.get("strong") or []], "words": [w.lower() for w in s.get("words") or []],
             "chat": [w.lower() for w in s.get("chat") or []], "tags": list(s.get("tags") or []), "cues": [],
             "first_min": s.get("first_min"), "spike_req": bool(s.get("spike_req"))}
        out.append(i)
        by_fmt.setdefault(s.get("format"), i)
    for c in lab:
        seed = by_fmt.get(c.get("format"))
        out.append({"id": "lab_" + re.sub(r"[^a-z0-9_]", "", c["id"].lower())[:30], "title": c["title"], "source": "lab", "ref": c["id"],
                    "format": c.get("format"), "needs": "gameplay", "strong": [], "words": _content_words(c["title"] + " " + c["text"]),
                    "chat": [], "tags": list((seed or {}).get("tags") or []), "cues": [], "first_min": None, "spike_req": False})
    for sc in scs:
        out.append({"id": "script_" + re.sub(r"[^a-z0-9_]", "", sc["sid"].lower())[:40], "title": f"Shots for: {sc['title']}"[:120],
                    "source": "script", "ref": sc["sid"], "format": None, "needs": "gameplay", "strong": [], "words": [], "chat": [],
                    "tags": [], "cues": sc["cues"], "first_min": None, "spike_req": False})
    for i in out:
        i["game"] = game
        i["key"] = f"{i['id']}-{game}"
        i["boost"] = 1.3 if i.get("format") in hot else 1.0
    with _M_LOCK:
        _M[("ideas", game)] = (ins, out)
    return out


# ------------------------------------------------------------------------------------------------ the GTA rules
def _meta_at(w, t):
    """the Twitch title / category the watch read last before rec second t"""
    tl = [m for m in w.get("meta") or [] if isinstance(m, dict)]
    cur = {}
    for m in tl:
        if float(m.get("rec") or 0) <= t + 1:
            cur = m
    return cur or (tl[0] if tl else {})


def before_release(wall):
    """a GTA 6 moment from before the RELEASE (2026-11-17 14:45 UTC: the tools open before the game is out): its Twitch time before
    gtacue.unlock_ts() (2026-11-18 10:00 UTC), no Twitch time, or filed while gtacue.unlocked() is False -> True (its note says
    "before_release": true)"""
    from studio import gtacue as GC
    return not GC.unlocked() or wall is None or float(wall) < GC.unlock_ts()


def game_ok(w, t, wall):
    """-> (ok, code, plain words) for a moment at rec second t (Twitch time wall) of watch w"""
    from studio import gtacue as GC
    game = w.get("game") or "gta6"
    m = _meta_at(w, t)
    title, cat = str(m.get("title") or ""), str(m.get("category") or "")
    if game == "gta6":
        if not GC.gates_open():                           # (2026-11-17 14:45 UTC, the owner: "unlock it now that way we can catch bugs
            #                                               instead of waiting the next day" - the tools' gates, before the game is out;
            #                                               a moment from before the release is filed with "before_release": true)
            return False, "prelaunch", f"GTA 6 comes out on {GC.launch_day().isoformat()} - rehearse on GTA 5 until then"
        if wall is None:
            return False, "early", "its Twitch time is unknown"
        if cat and not GC.SIX_TITLE_RX.search(cat):
            return False, "category", f"not GTA 6 right now: {cat}"
        if not cat and not GC.SIX_TITLE_RX.search(title):
            return False, "unconfirmed", "the stream does not say it is GTA 6"
        r = GC.gta6_check(title or "GTA 6", ts=wall)
        if r:
            return False, r[0], r[1]
        return True, ("ok" if cat else "ok_unconfirmed"), cat or "game: unconfirmed"
    if cat and not re.search(r"grand theft auto v\b|^gta ?(5|v)\b", cat, re.I):
        return False, "category", f"not GTA 5 right now: {cat}"
    r = GC.game_check("gta5", title)
    if r:
        return False, r[0], r[1]
    return True, ("ok" if cat else "ok_unconfirmed"), cat or "game: unconfirmed"


# ------------------------------------------------------------------------------------------------ the scorer
def _phrase_rx(ws):
    ws = [w for w in ws if w]
    if not ws:
        return None
    return re.compile(r"(?<![\w])(?:" + "|".join(re.escape(w) for w in sorted(ws, key=len, reverse=True)) + r")(?![\w])", re.I)


def _rx(i):
    # (2026-11-22: keyed on the idea's words too - a lab card edited kept its old patterns while the ideas showed its new words)
    k = ("rx", i["key"], tuple(i["strong"]), tuple(i["words"]), tuple(i["chat"]))
    with _M_LOCK:
        hit = _M.get(k)
    if hit is None:
        hit = (_phrase_rx(i["strong"]), _phrase_rx(i["words"]), _phrase_rx(i["chat"]))
        with _M_LOCK:
            _M[k] = hit
    return hit


def _cue_rx(words):
    """a cue's words (gtacue.cue_query) -> one pattern per word of 3+ letters, in order (said_score / _cue_of) - (2026-11-22) compiled
    once per cue: they were compiled again for every title of every poll, past the re module's own cache of 512"""
    with _M_LOCK:
        hit = _CUE_RX.get(words)
    if hit is None:
        hit = [re.compile(r"(?<![\w])" + re.escape(x) + r"(?![\w])", re.I)
               for x in [w.lower() for w in re.findall(r"[A-Za-z0-9']{3,}", words)]]
        with _M_LOCK:
            if len(_CUE_RX) >= 4096:
                _CUE_RX.clear()
            _CUE_RX[words] = hit
    return hit


def _cue_hit(cue, text):
    """at least half of a cue's words (one at least) are said in text"""
    rxs = _cue_rx(cue["words"])
    return bool(rxs) and sum(1 for rx in rxs if rx.search(text)) >= max(1, (len(rxs) + 1) // 2)


def said_score(i, text):
    """the streamer's words of a window -> (score 0-4, strong word said, the words that hit)"""
    srx, wrx, _ = _rx(i)
    hits, strong = [], False
    sc = 0
    if srx:
        for m in srx.finditer(text):
            sc += 2
            strong = True
            hits.append(m.group(0))
    if wrx:
        for m in wrx.finditer(text):
            sc += 1
            hits.append(m.group(0))
    for cue in i.get("cues") or []:
        if _cue_hit(cue, text):
            sc += 2
            strong = True
            hits.append(cue["cue"])
    return min(4, sc), strong, list(dict.fromkeys(hits))[:6]


def _cue_of(i, text, frames_best):
    for cue in i.get("cues") or []:
        if _cue_hit(cue, text):
            return cue["cue"]
        if frames_best.get("cue:" + cue["cue"], 0) >= 0.12:
            return cue["cue"]
    return None


def score_windows(ideas_, t0, t1, words, frames, chat, spikes, first_rec=0.0):
    """the windows of [t0, t1) (rec seconds) -> [{"w", "keys": [(key, score, kinds, why, said, cue)], ...}] that KEEP for one idea or
    more. words [{"w","s","e"}]; frames [{"t", "tags": {phrase: p}, "scene"}]; chat [{"t", "name", "msg"}]; spikes [rec t]"""
    out = []
    w = math.floor(t0 / WIN) * WIN
    while w < t1:
        txt = " ".join(x["w"] for x in words if w - 5 <= float(x["s"]) < w + 15)
        fr = [f for f in frames if w - 5 <= f["t"] < w + 15]
        game_share = (sum(1 for f in fr if f.get("scene") == "gameplay") / len(fr)) if fr else 0.0
        msgs = [m for m in chat if w <= m["t"] < w + 25]
        spike = any(w - 5 <= s <= w + 15 for s in spikes)
        hits = []
        for i in ideas_:
            if i.get("first_min") and w - first_rec > float(i["first_min"]) * 60:
                continue
            if i.get("spike_req") and not spike:
                continue
            said, strong, sw = said_score(i, txt)
            best = 0.0
            fb = {}
            for f in fr:
                for ph in (i.get("tags") or []):
                    best = max(best, float((f.get("tags") or {}).get(ph, 0.0)))
                for cue in i.get("cues") or []:
                    k = "cue:" + cue["cue"]
                    fb[k] = max(fb.get(k, 0.0), float((f.get("tags") or {}).get(k, 0.0)))
            cue_best = max(fb.values()) if fb else 0.0
            pic = 2 if (best >= 0.20 or cue_best >= 0.20) else 1 if (best >= 0.10 or cue_best >= 0.12) else 0
            _, _, crx = _rx(i)
            who = {m["name"] for m in msgs if crx and crx.search(m["msg"])}
            chat_s = 2 if len(who) >= 8 else 1 if len(who) >= 3 else 0
            sp = 1 if spike else 0
            if i.get("needs") == "gameplay" and fr and game_share < 0.6:
                continue
            kinds = [k for k, v in (("said", said), ("pic", pic), ("chat", chat_s), ("spike", sp)) if v]
            total = said + pic + chat_s + sp
            keep = (total >= 4 and len(kinds) >= 2) or (said >= 4 and strong and (not fr or game_share >= 0.6))
            if keep:
                why = []
                if said:
                    why.append({"k": "said", "words": sw})
                if pic:
                    why.append({"k": "pic", "p": round(max(best, cue_best), 2)})
                if chat_s:
                    why.append({"k": "chat_words", "n": len(who)})
                if sp:
                    why.append({"k": "spike"})
                hits.append((i["key"], total, kinds, why, txt[:300], _cue_of(i, txt, fb)))
        if hits:
            tags = {}
            for f in fr:
                for ph, p in (f.get("tags") or {}).items():
                    if not ph.startswith("cue:"):
                        tags[ph] = max(tags.get(ph, 0.0), float(p))
            out.append({"w": w, "keys": hits, "tags": sorted(tags.items(), key=lambda x: -x[1])[:5]})
        w += WIN
    return out


def merge_moments(rows, last_by_idea, mid0):
    """windows that keep -> idea moments: [w-8, w+22], adjacent windows of the same idea merge (<= 45 s), >= 90 s between two moments
    of one idea on one watch (last_by_idea: {key: t of its last moment}) -> [moment]"""
    out = []
    for r in rows:
        keys = []
        for key, sc, kinds, why, txt, cue in r["keys"]:
            prev = next((m for m in reversed(out) if key in m["keys"]), None)
            if prev and r["w"] - 8 <= prev["b"] + 0.5 and (r["w"] + 22) - prev["a"] <= 45:
                prev["b"] = r["w"] + 22
                prev["score"] = max(prev["score"], sc)
                continue
            if r["w"] - last_by_idea.get(key, -1e9) < 90:
                continue
            keys.append((key, sc, kinds, why, txt, cue))
        if keys:
            m = {"id": f"i{mid0 + len(out):04d}", "t": r["w"] + 5, "a": max(0.0, r["w"] - 8), "b": r["w"] + 22,
                 "keys": [k[0] for k in keys], "score": max(k[1] for k in keys), "kinds": sorted({x for k in keys for x in k[2]}),
                 "why": keys[0][3], "said": keys[0][4], "cue": next((k[5] for k in keys if k[5]), None), "tags": r["tags"]}
            for k in keys:
                last_by_idea[k[0]] = m["t"]
            out.append(m)
    return out


# ------------------------------------------------------------------------------------------------ filing + the cap
def _idea_d(key, *a):
    if not KEY_RX.fullmatch(str(key or "")):
        raise SystemExit("not an idea key")
    return mem_d("ideas", key, *a)


def _rmtree(path, tries=6):
    """a folder removed for good: Windows refuses to delete a file a player still holds open (a clip streaming on the page) -
    tried again a few times; -> True when it is gone"""
    for k in range(tries):
        shutil.rmtree(path, ignore_errors=True)
        if not os.path.exists(path):
            return True
        time.sleep(0.25 * (k + 1))
    return not os.path.exists(path)


def _link(src, dst):
    with contextlib.suppress(OSError):
        os.remove(dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def file_moment(w, m, ideas_by_key, clip_dir_tmp):
    """one idea moment of watch w -> its clip cut once (16:9, no sound) + poster + sheet, filed under every idea it fits (hard
    links), a note per idea, NOTES.md rebuilt -> [keys filed]"""
    from studio import livecut as LC
    from studio import livewatch as LW
    cid = f"{w['slug']}_{m['id']}"
    if disk_full():                                       # (the memory never takes the disk under its floor - nothing is deleted)
        return [], "disk"
    os.makedirs(clip_dir_tmp, exist_ok=True)
    tmp = os.path.join(clip_dir_tmp, cid + ".mp4")
    try:
        with LC.cut_lock(LW.P(w["slug"])):                # (one cut at a time on this PC: the quick clips and these idea clips)
            ok, why = LC.cut(LW.P(w["slug"], "rec"), m["a"], m["b"], tmp, "g169", audio=False)
    except TimeoutError as e:
        ok, why = False, str(e)
    if not ok:
        return [], why
    LC.poster(tmp, max(0.0, m["t"] - m["a"]), tmp[:-4] + ".jpg")
    LC.sheet(tmp, tmp[:-4] + "_sheet.jpg")
    from studio.livesrc import Clock
    wall = Clock.load(LW.P(w["slug"], "rec")).wall_of_rec(m["t"])
    violence = [t for t, p in m.get("tags") or [] if p >= 0.15 and t in _violent()]
    meta = _meta_at(w, m["t"])
    disp = w.get("display") or w.get("login")
    site = w.get("site") if w.get("site") in ("twitch", "youtube") else "twitch"   # (a YouTube watch: credited as YouTube - 2026-11-18)
    early = {"before_release": True} if before_release(wall) else {}   # (a GTA 6 idea's clip from before the release: tagged)
    filed = []
    with _lock():
        for k, key in enumerate(m["keys"]):
            i = ideas_by_key.get(key)
            if not i:
                continue
            d = _idea_d(key, "clips")
            os.makedirs(d, exist_ok=True)
            for ext in (".mp4", ".jpg", "_sheet.jpg"):
                src = tmp[:-4] + ext
                if os.path.exists(src):
                    _link(src, os.path.join(d, cid + ext))
            pre = early if i["game"] == "gta6" else {}
            note = {"cid": cid, "idea": key, "streamer": disp, "login": w.get("login"), "url": w.get("url"), "title": meta.get("title"),
                    "category": meta.get("category"), "wall": _dt.datetime.fromtimestamp(wall, _dt.timezone.utc).isoformat() if wall else None,
                    "rec": [round(m["a"], 2), round(m["b"], 2)], "why": m.get("why"), "said": m.get("said"), "tags": m.get("tags"),
                    "cue": m.get("cue"), "credit": f"Gameplay: {disp} ({'YouTube' if site == 'youtube' else 'Twitch'})", "site": site,
                    "rights": w.get("rights"), "game": i["game"],
                    "violence": violence, "watch": w["slug"], "mid": m["id"], "score": m["score"], "made": round(time.time(), 1), **pre}
            _wj(os.path.join(d, cid + ".json"), note)
            ij = _rj(_idea_d(key, "idea.json"), {}) or {}
            ij.update({k2: i.get(k2) for k2 in ("key", "id", "game", "title", "source", "ref", "format")})
            ij.setdefault("made", time.time())
            ij["last"] = time.time()
            cl = [c for c in ij.get("clips") or [] if c.get("cid") != cid]
            cl.append({"cid": cid, "score": m["score"], "streamer": disp, "login": w.get("login"), "wall": wall, "made": time.time(),
                       "mb": round(os.path.getsize(tmp) / 1e6, 2), "cue": m.get("cue"), **pre})
            ij["clips"] = cl
            _wj(_idea_d(key, "idea.json"), ij)
            _notes(key)
            filed.append(key)
    for ext in (".mp4", ".jpg", "_sheet.jpg"):
        with contextlib.suppress(OSError):
            os.remove(tmp[:-4] + ext)
    prune()
    return filed, ""


def _violent():
    try:
        from studio import gta6 as G
        return set(G.VIOLENT)
    except Exception:                                     # noqa: BLE001
        return set()


def _notes(key):
    ij = _rj(_idea_d(key, "idea.json"), {}) or {}
    lines = [f"# {ij.get('title') or key}", "", f"Video idea `{key}` ({ij.get('game')}) - the clips the GTA 6 Stream Farm saved for it.",
             "Other streamers' gameplay: only in videos where the member allowed other creators' clips, always credited.", ""]
    for c in sorted(ij.get("clips") or [], key=lambda c: -(c.get("score") or 0)):
        n = _rj(_idea_d(key, "clips", c["cid"] + ".json"), {}) or {}
        why = ", ".join(x.get("k", "") for x in n.get("why") or [])
        lines.append(f"- {c['cid']}.mp4 - {n.get('streamer')} - {n.get('wall') or '?'} - score {c.get('score')} ({why})"
                     + (f" - shot {n['cue']}" if n.get("cue") else "") + (f' - said: "{(n.get("said") or "")[:90]}"' if n.get("said") else "")
                     + f" - {n.get('credit')}" + (f" - violence: {', '.join(n['violence'])}" if n.get("violence") else ""))
    open(_idea_d(key, "NOTES.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def all_ideas():
    out = []
    for p in glob.glob(mem_d("ideas", "*", "idea.json")):
        ij = _rj(p, None)
        if isinstance(ij, dict) and KEY_RX.fullmatch(str(ij.get("key") or "")):
            out.append(ij)
    return out


def rank(ij, now=None):
    now = now or time.time()
    cl = sorted([float(c.get("score") or 0) for c in ij.get("clips") or []], reverse=True)[:5]
    streamers = len({c.get("login") for c in ij.get("clips") or []})
    days = (now - float(ij.get("last") or ij.get("made") or now)) / 86400.0
    boost = 1.3 if ij.get("format") in _phase_formats() else 1.0
    return round(sum(cl) * (1 + 0.25 * min(3, max(0, streamers - 1))) * boost * 0.5 ** (days / 3.0), 3)


def _floor_gb():
    try:
        from studio import livewatch as LW
        return LW.FLOOR_GB
    except Exception:                                     # noqa: BLE001
        return 6.0


def mem_floor_gb():
    """the free disk under which the clip memory saves no new clip: the watcher's floor + 2 GB (8 GB)"""
    return _floor_gb() + 2.0


def disk_full():
    """True when the disk is under the memory's floor: no new clip is filed (the memory never takes the disk below the floor) - and
    nothing already saved is deleted for it: the member's ideas are their call (the recordings' own floor stops the watches)"""
    from studio import livewatch as LW
    return LW.free_gb() < mem_floor_gb()


def prune(say=None):
    """the member's cap: the weakest unpinned ideas over the cap go, each idea keeps its best clips_per_idea clips -> [removed idea
    keys]. Never for the free disk (2026-11-17 review: under 8 GB free it removed EVERY idea, pinned ones too - a 1080p60 buffer of
    45-90 min brings 10 GB free into that band - and every clip filed after that went again): under the floor the memory just stops
    taking new clips (disk_full, brain_step)"""
    s = settings()
    gone = []
    with _lock():
        ids = all_ideas()
        for ij in ids:                                    # clips per idea: the best (score, then the newest)
            cl = sorted(ij.get("clips") or [], key=lambda c: (-(c.get("score") or 0), -(c.get("made") or 0)))
            drop = cl[s["clips_per_idea"]:]
            if drop:
                for c in drop:
                    for ext in (".mp4", ".jpg", "_sheet.jpg", ".json"):
                        with contextlib.suppress(OSError):
                            os.remove(_idea_d(ij["key"], "clips", c["cid"] + ext))
                ij["clips"] = cl[:s["clips_per_idea"]]
                _wj(_idea_d(ij["key"], "idea.json"), ij)
                _notes(ij["key"])
        order = sorted(ids, key=lambda ij: (ij["key"] in s["pins"], rank(ij)))
        over = len(ids) - s["cap_ideas"]
        for ij in order:
            if over <= 0:
                break
            if ij["key"] in s["pins"]:
                continue
            _rmtree(_idea_d(ij["key"]))
            gone.append(ij["key"])
            over -= 1
    if gone and say:
        say(f"[memory] removed: {', '.join(gone)}")
    return gone


def usage():
    """the clip memory's disk use (hard links counted once) + the GB the member's number means"""
    seen, tot, n_mp4, mp4_b = set(), 0, 0, 0
    for p in glob.glob(mem_d("ideas", "*", "clips", "*")):
        try:
            st = os.stat(p)
        except OSError:
            continue
        k = (st.st_dev, st.st_ino) if st.st_ino else p
        if k in seen:
            continue
        seen.add(k)
        tot += st.st_size
        if p.endswith(".mp4"):
            n_mp4 += 1
            mp4_b += st.st_size
    s = settings()
    avg = (mp4_b / n_mp4 / 1e6) if n_mp4 else CLIP_MB_DEF
    est = s["cap_ideas"] * s["clips_per_idea"] * (avg + EXTRA_MB) / 1000.0
    return {"bytes": tot, "clips": n_mp4, "avg_mb": round(avg, 2), "gb_cap": round(est, 2)}


def summary():
    """the page's clip memory: the ideas sorted by rank + the settings + the disk use"""
    s = settings()
    rows = []
    for ij in all_ideas():
        cl = sorted(ij.get("clips") or [], key=lambda c: -(c.get("score") or 0))
        best = cl[0] if cl else None
        rows.append({"key": ij["key"], "title": ij.get("title"), "game": ij.get("game"), "source": ij.get("source"),
                     "clips_n": len(cl), "streamers": len({c.get("login") for c in cl}), "rank": rank(ij), "last": ij.get("last"),
                     "pinned": ij["key"] in s["pins"], "best": best and best["cid"], "best_streamer": best and best.get("streamer")})
    rows.sort(key=lambda r: (not r["pinned"], -r["rank"]))
    return {"cap_ideas": s["cap_ideas"], "clips_per_idea": s["clips_per_idea"], "ideas": rows, "usage": usage(), "full": disk_full(),
            "floor_gb": mem_floor_gb()}


def idea_view(key):
    ij = _rj(_idea_d(key, "idea.json"), None)
    if not isinstance(ij, dict):
        return None
    clips = []
    for c in sorted(ij.get("clips") or [], key=lambda c: -(c.get("score") or 0)):
        n = _rj(_idea_d(key, "clips", c["cid"] + ".json"), {}) or {}
        clips.append({"cid": c["cid"], "score": c.get("score"), "streamer": n.get("streamer"), "url": n.get("url"), "wall": n.get("wall"),
                      "credit": n.get("credit"), "why": n.get("why"), "said": n.get("said"), "cue": n.get("cue"), "game": n.get("game")})
    return {"key": key, "title": ij.get("title"), "game": ij.get("game"), "source": ij.get("source"), "pinned": key in settings()["pins"],
            "clips": clips}


def remove(key):
    with _lock():
        _rmtree(_idea_d(key))
    s = settings()
    if key in s["pins"]:
        set_settings(unpin=key)


def would_go(cap):
    """the ideas a lower cap would remove now (the page asks first)"""
    s = settings()
    ids = sorted(all_ideas(), key=lambda ij: (ij["key"] in s["pins"], rank(ij)))
    over = len(ids) - max(3, int(cap))
    return [ij["key"] for ij in ids if ij["key"] not in s["pins"]][:max(0, over)]


# ------------------------------------------------------------------------------------------------ the brain's GTA step
def _siglip(images, phrases):
    """SigLIP (studio.gate's model) sigmoid scores -> [[p per phrase] per image] or None"""
    try:
        from studio.torchguard import before_torch
        before_torch("the picture check")
        import torch
        from studio import gate as G
        M = G._load()
        if not M:
            return None
        key = tuple(phrases)
        if key not in _TXT:
            if len(_TXT) > 4:                             # (the idea list changed: the old phrase sets go)
                _TXT.clear()
            _TXT[key] = G._text_emb(M, [p if (p.startswith("a screenshot") or p in SCENES.values()) else "a screenshot of a video game showing " + p
                                 for p in phrases])
        txt = _TXT[key]
        with torch.no_grad():
            img = torch.nn.functional.normalize(M["m"].get_image_features(**M["p"](images=images, return_tensors="pt")).float(), dim=-1)
        m = M["m"]
        lg = img.cpu() @ txt.cpu().T * float(m.logit_scale.detach().exp()) + float(m.logit_bias.detach())
        return torch.sigmoid(lg).tolist()
    except Exception as e:                                # noqa: BLE001 - pictures are a help, never a blocker
        print("[brain] picture tags unavailable:", str(e)[:120], flush=True)
        return None


def _frames_tags(w, t0, t1, ideas_):
    """frames of [t0, t1) every FRAME_S s -> [{"t", "tags": {phrase: p, "cue:cueNN": p}, "scene"}] (the fake brain's in tests)"""
    from studio import livebrain as LB
    from studio import livecut as LC
    from studio import livewatch as LW
    fk = LB.fake()
    if fk is not None:
        out = []
        tg, scn = fk.get("tags") or {}, fk.get("scene") or {}
        t = math.ceil(t0 / FRAME_S) * FRAME_S
        while t < t1:
            near = min(tg, key=lambda k: abs(float(k) - t)) if tg else None
            ns = min(scn, key=lambda k: abs(float(k) - t)) if scn else None
            out.append({"t": t, "tags": {p: float(v) for p, v in (tg.get(near) or [])} if near and abs(float(near) - t) <= 3.1 else {},
                        "scene": scn.get(ns) if ns and abs(float(ns) - t) <= 3.1 else "gameplay"})
            t += FRAME_S
        return out
    if not LB.room("tags"):                               # (3 GB to LOAD SigLIP; loaded, it works down to 2 GB)
        return None
    fr = LC.frames(LW.P(w["slug"], "rec"), t0, t1, every=FRAME_S)
    if not fr:
        return []
    phrases = list(dict.fromkeys([p for i in ideas_ for p in i.get("tags") or []]))
    cues = [(c["cue"], "a screenshot of a video game showing " + c["what"]) for i in ideas_ for c in i.get("cues") or []]
    allp = phrases + [p for _, p in cues] + list(SCENES.values())
    pr = _siglip([im for _, im in fr], allp)
    if pr is None:
        return None
    out = []
    for (t, _), row in zip(fr, pr):
        tags = {p: round(v, 3) for p, v in zip(phrases, row[:len(phrases)])}
        for (cid, _), v in zip(cues, row[len(phrases):len(phrases) + len(cues)]):
            tags["cue:" + cid] = round(v, 3)
        sc = row[len(phrases) + len(cues):]
        scene = list(SCENES)[max(range(len(sc)), key=lambda k: sc[k])] if sc else "gameplay"
        out.append({"t": t, "tags": tags, "scene": scene})
    return out


def brain_step(w):
    """the brain's GTA work for ONE watch: its newest closed part not scored yet -> words + frames + chat + spikes -> idea moments ->
    the GTA rules -> filed in the clip memory (ideas_live.json is the brain's record) -> how many parts were done (0 / 1)"""
    from studio import livebrain as LB
    from studio import livechat as LCH
    from studio import livewatch as LW
    from studio.livesrc import Clock
    slug = w["slug"]
    if LB.waits(slug, ("words", "tags")):                 # (2026-11-17 review of the fixes: BOTH models need room before either runs -
        return 0                                          #  WhisperX loaded and SigLIP not, between 2 and 3 GB, transcribed the newest
    #                                                       part again every 3 s and never scored it; light mode: this part waits)
    rec = LW.P(slug, "rec")
    pj = _rj(os.path.join(rec, "parts.json"), {}) or {}
    done_p = LW.P(slug, "brain", "done.json")
    done = set((_rj(done_p, {}) or {}).get("parts") or [])
    todo = [e for e in pj.get("parts") or [] if e["p"] not in done and not e.get("gone")]
    if not todo:
        return 0
    e = todo[-1]
    t0, t1 = float(e.get("t0") or 0), float(e.get("t0") or 0) + float(e.get("dur") or e.get("ext") or 0)
    game = w.get("game") or "gta6"
    ids = ideas(game)
    ws = LB.words(slug, max(0.0, t0 - 5), t1 + 5)
    frames = _frames_tags(w, max(0.0, t0 - 5), t1, ids)
    if ws is None or frames is None:
        return 0                                          # (light mode: this part waits)
    clock = Clock.load(rec)
    tail = _TAIL.get(slug)
    if tail is None:
        tail = _TAIL[slug] = LCH.ChatTail(LW.P(slug, "chat_live.jsonl"))
    tail.update()                                         # (only the lines added since the last part: never the whole chat again)
    wa, wb = clock.wall_of_rec(max(0.0, t0 - 10)), clock.wall_of_rec(t1 + 30)
    chat = []
    for m in tail.window(wa - 1.0 if wa is not None else None, wb + 1.0 if wb is not None else None):
        t, f = clock.rec_of_wall(m.get("w"))
        if t is not None and f is None and t0 - 10 <= t <= t1 + 30:
            chat.append({"t": t, "name": m.get("name"), "msg": m.get("msg") or ""})
    lm = (_rj(LW.P(slug, "moments_live.json"), {}) or {}).get("moments") or []
    spikes = [m["t"] for m in lm if m.get("kind") in ("chat", "call", "loud") or any(c.get("k") == "loud" for c in m.get("chips") or [])]
    rows = score_windows(ids, t0, t1, ws, frames, chat, spikes)
    il_p = LW.P(slug, "ideas_live.json")
    il = _rj(il_p, {}) or {"watch": slug, "moments": [], "last": {}}
    mid0 = 1 + max([int(x["id"][1:]) for x in il["moments"]] + [0])
    ms = merge_moments(rows, il.setdefault("last", {}), mid0)
    by_key = {i["key"]: i for i in ids}
    for m in ms:
        wall = clock.wall_of_rec(m["t"])
        okg, code, words = game_ok(w, m["t"], wall)
        cat = _meta_at(w, m["t"]).get("category")
        m.update(wall=wall, game=game, rule=code)
        if not okg:
            m.update(state="skipped", reason=words)
            il["note"] = {"ok": False, "code": code, "why": words, "cat": cat}
            continue
        il["note"] = {"ok": True, "code": code, "why": words, "cat": cat}
        if disk_full():                                   # (no new clip under the floor - and nothing saved is deleted for it)
            m.update(state="skipped", rule="disk", reason=f"the disk is almost full: no new clip is saved until {mem_floor_gb():.0f} GB "
                                                          f"are free")
            il["disk"] = round(time.time(), 1)
            continue
        il.pop("disk", None)
        filed, why = file_moment(w, m, by_key, LW.P(slug, "brain", "tmp"))
        m.update(state="filed" if filed else "failed", filed=filed, reason=why or None)
        if filed and game == "gta6" and before_release(wall):
            m["before_release"] = True                    # (the brain's record too: filed before GTA 6 is out - 2026-11-17 gates)
    il["moments"] = (il["moments"] + ms)[-300:]
    LW._wj(il_p, il)
    done.add(e["p"])
    os.makedirs(os.path.dirname(done_p), exist_ok=True)
    LW._wj(done_p, {"parts": sorted(done)})
    return 1


# ------------------------------------------------------------------------------------------------ the console
def memory_lines():
    s = summary()
    u = s["usage"]
    out = [f"CLIP MEMORY ({mem_d()}): keep {s['cap_ideas']} video ideas x {s['clips_per_idea']} clips = about {u['gb_cap']:.1f} GB "
           f"(now {u['bytes'] / 1e9:.2f} GB, {u['clips']} clips, {u['avg_mb']:.1f} MB a clip)"]
    for r in s["ideas"]:
        out.append(f"  {r['key']:40s} {'PINNED ' if r['pinned'] else ''}{r['clips_n']} clips, {r['streamers']} streamers, rank {r['rank']}"
                   f" - {r['title']}")
    if not s["ideas"]:
        out.append("  (no idea folder yet - add GTA 6 streams on the GTA 6 Farm's Footage tab)")
    return out


def main(a):
    cmd = a[0]
    if cmd == "memory":
        def opt(k, cast=str):
            return cast(a[a.index(k) + 1]) if k in a and a.index(k) + 1 < len(a) else None
        if any(k in a for k in ("--cap", "--per", "--pin", "--unpin")):
            set_settings(cap=opt("--cap", int), per=opt("--per", int), pin=opt("--pin"), unpin=opt("--unpin"))
            prune(say=print)
        if "--drop" in a:
            remove(opt("--drop"))
        print("\n".join(memory_lines()))
    elif cmd == "take":
        take_cli(a)
    else:
        raise SystemExit(__doc__)



# ------------------------------------------------------------------------------------------------ (C) the clip memory -> the GTA pipeline
def find_clip(cid):
    """a clip id -> (its mp4 in the first idea folder that has it, its note) or (None, None)"""
    if not CID_RX.fullmatch(str(cid or "")):
        return None, None
    for p in sorted(glob.glob(mem_d("ideas", "*", "clips", cid + ".mp4"))):
        return p, _rj(p[:-4] + ".json", {}) or {}
    return None, None


def match(cue_text, game="gta6", n=3):
    """findshots asks the memory FIRST: a shot's words (gtacue.cue_query) against every clip's idea title + the streamer's words +
    its picture tags + its cue -> [(score 0-1, cid, note)] best first. score = the share of the shot's distinctive words found
    (IDF-weighted over the memory's clips)"""
    from studio import gtacue as GC
    want = set(GC._cue_toks(cue_text))
    if not want:
        return []
    rows = []
    for p in glob.glob(mem_d("ideas", "*", "clips", "*.json")):
        nt = _rj(p, {}) or {}
        if not nt.get("cid") or (nt.get("game") or "gta6") != (game or "gta6"):
            continue
        ij = _rj(os.path.join(os.path.dirname(os.path.dirname(p)), "idea.json"), {}) or {}
        text = " ".join([str(ij.get("title") or ""), str(nt.get("said") or "")] + [str(t) for t, _ in nt.get("tags") or []])
        rows.append((nt, set(GC._cue_toks(text)), nt.get("cue")))
    if not rows:
        return []
    df = {w: sum(1 for _, ts, _ in rows if w in ts) for w in want}
    idf = {w: math.log(1 + len(rows) / (1 + df[w])) for w in want}
    tot = sum(idf.values()) or 1.0
    best = {}
    for nt, ts, cue in rows:
        sc = sum(idf[w] for w in want & ts) / tot
        if sc > best.get(nt["cid"], (0,))[0]:
            best[nt["cid"]] = (round(sc, 2), nt)
    out = [(sc, cid, nt) for cid, (sc, nt) in best.items() if sc > 0]
    out.sort(key=lambda x: -x[0])
    return out[:n]


def take(cid, cue, script=None, a=None, b=None, box=None, member_yes=False, say=print, tag=True):
    """a memory clip -> a recording in My gameplay for that shot (the existing gates): the GTA rules again; the script's consent
    (gtacue.consent_for: refused until the member said yes to OPT_NOTICE - --member-said-yes only after their yes in chat); --box
    crops out the facecam / overlays Claude SAW on the sheet; another streamer's clip keeps its creator (site twitch, "checked":
    false: `place` leaves it out until Claude's LOOK -> gameplay ok <gid>); the member's own stream = their own recording. -> gid"""
    import tempfile
    from studio import gta6 as G, gtacue as GC, gtalink as GL
    src, note = find_clip(cid)
    if not src:
        raise SystemExit(f"no clip {cid} in the clip memory (python -m studio.livewatch memory lists the ideas)")
    cue_id = G.cue_id(cue)
    if not cue_id:
        raise SystemExit("take: --cue N is needed (the capture list's shot this clip shows)")
    game = note.get("game") or "gta6"
    try:
        wall = _dt.datetime.fromisoformat(note["wall"]).timestamp() if note.get("wall") else None
    except ValueError:
        wall = None
    why = GC.game_check(game, note.get("title") or ("GTA 6" if game == "gta6" else "GTA 5"), ts=wall) if game == "gta6" else \
        GC.game_check(game, note.get("title") or "")
    if why:
        raise SystemExit(f"take: {cid} is refused - {why[1]}")
    if not script:                                        # the one GTA script whose shot list has this shot (several: ask)
        cands = GL.cue_scripts(cue_id)
        if len(cands) > 1:
            raise SystemExit(f"take: {len(cands)} GTA scripts on this PC have a shot {cue_id} - say which one: --script <sid> "
                             f"({', '.join(cands[:5])})")
        script = cands[0] if cands else None
    own = note.get("rights") == "own"
    if script and not own:
        GC.consent_for(script, member_yes, fcue=cue_id, say=say)       # (SystemExit with the notice: ask the member first)
    elif not own:
        say("[live] take: no GTA script has this shot - this clip goes into a video only after python -m studio.gta6 optin <slug> on "
            "(the member's yes)")
    st = float(a) if a is not None else 0.0
    vf = []
    if box:
        try:
            x, y, w, h = [int(float(v)) for v in str(box).split(",")]
        except ValueError:
            raise SystemExit("take: --box x,y,w,h (pixels of the 16:9 clip - read them off its sheet)") from None
        vf = [f"crop={w}:{h}:{x}:{y}", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]
    out = os.path.join(tempfile.mkdtemp(prefix="rona_live_take_"), f"{cue_id}_{cid}.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{st:.2f}", "-i", src] + (["-t", f"{float(b) - st:.2f}"] if b is not None else []) + \
          (["-vf", ",".join(vf)] if vf else []) + ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out]
    r = subprocess.run(cmd, capture_output=True, text=True, creationflags=0x08000000 if os.name == "nt" else 0)
    if r.returncode or not os.path.exists(out):
        raise SystemExit(f"take: the clip could not be cut ({(r.stderr or '')[-160:]})")
    day = (note.get("wall") or "")[:10] or None
    creator = None if own else {"channel": note.get("streamer"), "url": note.get("url"), "title": note.get("title"),
                                "vid": f"live:{note.get('login')}:{note.get('wall')}", "t": round(float((note.get('rec') or [0])[0]) + st, 1),
                                "via": "live", "site": note.get("site") if note.get("site") in ("twitch", "youtube") else "twitch",
                                "link": note.get("url"), "checked": False, "uploaded": day,
                                "rights": note.get("rights"), "clip": cid,
                                **({"before_release": True} if note.get("before_release") else {})}   # (filed before GTA 6 was out)
    gid = G.gameplay_add(out, name=f"{cue_id} - {note.get('streamer')} live"[:80], move=True, game=None if game == "gta6" else game,
                         cue=cue_id, script=script, creator=creator)
    if tag:
        try:
            G.gameplay_tag(gid)
        except (Exception, SystemExit) as e:              # noqa: BLE001 - tags are a help, never a blocker
            say(f"[live] take: no picture tags ({str(e)[:80]})")
    clip = (sorted(glob.glob(G._gp_d(gid, "clip.*"))) or [src])[0]
    sheets = GL._sheet(clip, G._gp_d(gid, "sheets"))
    say(f"[live] {cid} -> My gameplay {gid} as {cue_id}" + (" (the member's own stream)" if own else f" (creator: {note.get('streamer')}, "
        f"credit \"{note.get('credit')}\")"))
    if not own:
        say(f"  LOOK at its sheet first ({', '.join(sheets) or 'no sheet'}): the RIGHT moment, real gameplay, the facecam / overlays "
            f"cropped out (--box), no burnt-in captions - then: python -m studio.gta6 gameplay ok {gid}   (or gameplay remove {gid})")
    return gid


def take_cli(a):
    def opt(k, cast=str):
        return cast(a[a.index(k) + 1]) if k in a and a.index(k) + 1 < len(a) else None
    if len(a) < 2 or "--cue" not in a:
        raise SystemExit("usage: python -m studio.livewatch take <clip id> --cue N [--script <sid>] [--from s --to s] [--box x,y,w,h] "
                         "[--member-said-yes]")
    take(a[1], opt("--cue"), script=opt("--script"), a=opt("--from", float), b=opt("--to", float), box=opt("--box"),
         member_yes="--member-said-yes" in a)
