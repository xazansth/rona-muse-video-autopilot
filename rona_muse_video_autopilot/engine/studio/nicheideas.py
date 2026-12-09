# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""IDEA SCORER + IDEA BOARD (Niche Finder) - score video ideas against a niche's OWN numbers, keep them on a board, learn from results.
Research: research/wizofyt/LESSONS.md section 3 "Build 2" (a coach's in-house idea tool, rebuilt from public data only).

  python -m studio.nicheideas score <target> "<idea title>" ["<idea 2>" ...] [--file ideas.txt] [--offline] [--niche] [--fetch]
                                   [--fresh] [--json]
  python -m studio.nicheideas shapes <target> [--niche] [--json]     the target's title shapes + magnet tokens (no YouTube call)
  python -m studio.nicheideas backtest <target> [--n 20] [--niche]   hold out the latest N uploads: does the shape x token part predict
                                                                     their real outlier score? (no YouTube call)
  python -m studio.nicheideas boards                                 every idea board
  python -m studio.nicheideas board <name> [show] [--json]           the board + the FEEDBACK table (scored ideas vs real results)
  python -m studio.nicheideas board <name> new <target> [--baseline <views | channel link>]
  python -m studio.nicheideas board <name> add "<title>" [...] [--why "..."] [--from "<outlier it bends>"] [--target <target>]
  python -m studio.nicheideas board <name> import <channel id>       Claude's ideas of an analysed channel (analyses/<cid>/ideas.json)
  python -m studio.nicheideas board <name> score [<id> ...] [--all] [--offline] [--fresh]
  python -m studio.nicheideas board <name> verdict <id> yes|no ["reason"]       the owner's call (+ why)
  python -m studio.nicheideas board <name> status <id> proposed|approved|rejected|made|uploaded
  python -m studio.nicheideas board <name> result <id> <views> [--days 14] [--url <video link>] [--x 2.1]   paste the views later
  python -m studio.nicheideas board <name> baseline <views | channel link>      what "worked" means (x = views / baseline)
  python -m studio.nicheideas board <name> remove <id>

TARGET = what the ideas are judged against:
  "niche words" | sat:<key>   the niche sample of a CACHED saturation check (nichefinder saturation "<words>"): every channel's uploads,
                              the dedicated channels whole, the others only their on-niche titles, each video's x = views / ITS channel's
                              median. No cached check -> run `nichefinder saturation "<words>"` first (or --fetch: runs that one check).
  channel link / @handle / id the channel's own uploads (pass 1: "own winners"); --niche = its cached saturation check's sample instead
  video link                  its channel (or --niche: the video's cached saturation check)

SCORE (0-1, every part shown; Python numbers + a one-line reason):
  title SHAPE   the title masked ([PRICE] $5 / 3 cents, [YEAR], [NUMBER] incl. number words, [VILLAIN] banned / hid / buried / they don't
                want; [NAME] counts as a token, in shapes it is part of the subject slot) with every word that is not a frame word
                (TITLE_STOP / SAT_STOP / hype / format words / the target's top-phrase words from nichefinder.title_patterns, minus the
                niche's subject words) replaced by "..." (runs merged). The idea takes the most specific group with n >= 3:
                exact shape -> opening (first 2 tokens + "?") -> format family (nichefinder.FAMILIES) -> mask signature -> none (1.0x).
                A sequel marker ("(Part 2)", "Ep 3", a trailing "(2)") is left out (never [NUMBER]).
                multiple = the group's median x (one channel: x is views / its median already, so 1.0 = the median; a niche: / the
                sample's median x), shrunk toward 1.0 by size: 1 + (m - 1) * n / (n + 5); a group under 4 videos gets no credit above
                1x; beats chance = n >= 4 and >= 65 % above the median. x of a ONE-HIT channel / a channel with a median under 1k views
                counts at most 2x (a 1947x fluke is no multiplier). The backtest runs FIRST: a rank correlation under 0.2 = the format
                part is neutral (1.0x) for every idea ("the title-shape column is only a hint in this niche").
  MAGNET tokens every mask class + every unigram / bigram in >= 3 titles (>= 2 channels in a niche): median x with vs without = lift;
                magnets >= 1.3x, anti-magnets <= 0.7x. The idea's factor = geometric mean of its magnets' lifts (each shrunk by its n like the
                groups), clamped 0.67-1.5; a magnet carried by the shape group's own videos (2/3+) is not counted twice.
  TOPIC SATURATION one cached YouTube search per idea (ytsearch20:<the idea>, 1 day, under the shared fair lock, >= 4 s apart):
                SUBJECT = the idea's content words minus the niche's core, brand suffixes ("| Sleepy History", " - <channel>") and packaging /
                filler words (meant, made, says...), lemmatised (dance / danced / dancing, slept -> sleep, vanished / extinct -> disappear,
                years kept: 1518); the idea's OWN search confirms it: a word in < 10 % of the results is a hook word ("poison fungus" when
                YouTube calls it the dancing plague), words in 30 %+ of the results are synonyms ('plague', '1518'). A result is the same
                subject at >= 55 % of the subject's idf weight (a synonym stands in for a missing word); an idea from the comment miner also
                matches on its plain subject. covered = near-identical subject (nichefinder._near_dup); sat % = same-subject results of
                the last 12 months / the results (search dates moved to the middle of YouTube's "1 year ago" bucket, like _fix_ts);
                proof = the best views of a same-subject video (100K -> 0.3, 1M -> 0.7, 5M+ -> 1, log scale) or the video viewers asked it
                under (comment ideas); near-copies are judged against their own channels' cached medians ("the copies flop" only then).
                --offline: no NEW search (a cached one is still used); with none: novelty and saturation stay neutral (0.5, "not checked").
  TWIST         one twist on a proven thing (LESSONS 0.3): "niche bend" / "axis swap (era: ancient -> medieval)" = proven shape, new
                subject (+0.05); "format gap" = proven subject (100K+ proof), shape new here (+0.05); "copy" = proven shape, subject
                already made (-0.05); "untested" = new shape and no proof (-0.05).
  DEMAND        ideas from the comment miner (board items carry {people, kind, signal, idea, videos}): + 0.1 * log10(1 + people) / log10(21)
                (a segment viewers only DISCUSSED: x0.6)
  score = 0.35 * min(shape multiple x magnet factor / 3, 1) + 0.25 * proof + 0.2 * novelty (0 covered 1, 1-2 0.5, 3+ 0)
          + 0.2 * (1 - sat %) + twist + demand, clamped 0-1.
BOARD library/nichefinder/boards/<name>.json (local, git-ignored): ideas with status (proposed / approved / rejected / made / uploaded),
  the last score, the owner's verdict + reason, the result (views pasted by the member, days, x vs the baseline) -> the feedback table:
  which scored ideas worked, top-half vs bottom-half scores, owner yes vs no, rank correlation of every score part with the results.
Privacy: titles / views / channel names of public videos only; no comment authors, no Studio numbers leave the PC (results are typed).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, json, math, os, re, statistics, sys, time
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from studio import nichefinder as NF   # noqa: E402
from studio.fslock import drop_stale, excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

BOARDS = os.environ.get("RONA_NICHE_BOARDS") or NF.D("boards")
DAY = NF.DAY
STATUSES = ("proposed", "approved", "rejected", "made", "uploaded")
RECENT_DAYS = 365
STALE_H = 7 * 24                          # a niche sample older than this gets a "re-run the saturation check" note
XCAP = 20.0                               # x is capped here for group / token medians: a 1,900x fluke on a 250-view channel is "a breakout",
                                          # not a number to multiply (ranks are unchanged; best_x shows the raw value)
XCAP_WEAK, WEAK_MED = 2.0, 1000           # a ONE-HIT channel's / a channel with a median under 1k views: its x counts as "beat its median"
                                          # (at most 2x), never as a 20x multiplier (Stickstory's 1947x fluke drove a whole idea board)
SAME_SHARE = 0.55                         # a search result is the same SUBJECT when it holds >= 55 % of the idea's subject weight (idf)
DEMAND_W = 0.1                            # the demand part (viewers asking in the mined comments, log-scaled people): a bonus on top of 1.0

# ------------------------------------------------------------------ title masks + shapes
_APOS = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"})
NUM_WORDS = ("two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen "
             "twenty thirty forty fifty sixty seventy eighty ninety hundred hundreds thousand thousands million millions billion billions "
             "dozen dozens").split()
_UNIT_AFTER = r"(?!\s?(?:years?|yrs|people|men|women|soldiers|days|hours|minutes|miles|feet|ft|meters|metres|km|kg|lbs?|times)\b)"
M_PRICE = re.compile(r"[$€£]\s?\d[\d,.]*(?:\s?(?:k|m|bn|thousand|million|billion)\b)?|\b\d[\d,.]*\s?(?:¢|cents?\b)", re.I)
M_YEAR = re.compile(r"\b(?:1[0-9]|20)\d\d(?:'?s)?\b" + _UNIT_AFTER, re.I)
M_NUMBER = re.compile(r"(?<![\w$€£])\d[\d,.]*(?:\s?(?:k|m|bn|%|x)(?!\w)|%|(?!\w))|\b(?:" + "|".join(NUM_WORDS) + r")\b", re.I)
M_VILLAIN = re.compile(r"\b(?:banned|bans?|hid|hidden|hides|buried|suppressed|they don'?t want(?: you to (?:know|see))?|won'?t tell(?: you)?|"
                       r"(?:don'?t|didn'?t|doesn'?t|never) want(?:ed|s)? (?:you|us) to (?:know|see|find|hear|notice|discover))\b", re.I)
                                           # (2026-11-22, the owner's pick 15: "Rockstar didn't want you to find" read as a plain title)
SENT = {"zzprice": "[PRICE]", "zzyear": "[YEAR]", "zznumber": "[NUMBER]", "zzvillain": "[VILLAIN]"}
ACRO = r"\b(?:USA|UK|US|NASA|FBI|CIA|KGB|WW[12]|WWI+|DNA|AI|TV|BC|BCE|AD|CEO|NBA|NFL|UFC|F1|GTA|USSR|EU|UN|IQ|MRI|II|III|IV)\b"
FUNC = set(NF.TITLE_STOP) | set(NF.SAT_STOP)
SUBJECTISH = {"people", "everyone", "nobody", "someone", "humans", "human", "man", "men", "woman", "women"}
FAMILY_WORDS = set("""explained explain history vs versus rise fall survive survived surviving survival works work truth dark story evolution
timeline mystery mysteries facts fact pov comparison compared ranked ranking tier list happens happened happen reason reasons secret
secrets side untold inside life level levels started start starts stop stopped ever actually every until then realized real what if""".split())
FRAME_BASE = (FUNC - SUBJECTISH) | {w for w in NF.HYPE} | {w for w in NF.FORMATISH} | FAMILY_WORDS
AXES = [
    ("era", r"\b(ancient|medieval|middle ages|roman|romans|rome|viking|vikings|victorian|ice age|stone age|bronze age|iron age|prehistoric|"
            r"neolithic|paleolithic|caveman|cavemen|egyptian|egyptians|greek|greeks|aztec|aztecs|maya|mayan|mayans|inca|samurai|tudor|"
            r"colonial|pioneer|pioneers|wild west|ww1|wwi|ww2|wwii|world war|cold war|renaissance|zzyear|\d+(st|nd|rd|th) century|centur\w*)\b"),
    ("place / people", r"\b(usa|america\w*|canad\w+|australia\w*|britain|british|england|english|scotland|scottish|ireland|irish|german\w*|"
                       r"france|french|japan\w*|chin(a|ese)|india\w*|africa\w*|europe\w*|russia\w*|mexic\w+|brazil\w*|korea\w*|arab\w*|"
                       r"persia\w*|mongol\w*|norse|swed\w+|norw\w+|danish|denmark|dutch|spain|spanish|ital\w+|amish|texas|california|london)\b"),
    ("group / role", r"\b(peasants?|soldiers?|children|kids?|women|men|kings?|queens?|slaves?|knights?|monks?|sailors?|pirates?|farmers?|"
                     r"workers?|families|family|prisoners?|pows?|nuns?|priests?|cowboys?|hunters?|gatherers?|nomads?|warriors?|"
                     r"gladiators?|pharaohs?|emperors?|travel+ers?|merchants?|doctors?|teens?|teenagers?|babies|elders?|grandparents?|"
                     r"retirees?|seniors?|widows?|nobles?|royals?|servants?|miners?|fishermen|settlers?)\b"),
    ("number", r"\b(zznumber|zzprice)\b"),
]


def _norm(title):
    t = (title or "").translate(_APOS)
    t = re.sub(r"#\w+", " ", t)                                   # hashtags are tags, not the title's packaging
    t = re.sub(r"[\U0001F000-\U0001FFFF☀-➿]", " ", t)    # emoji
    return re.sub(r"\s+", " ", t).strip()


# a sequel marker is no title SHAPE: "(Part 2)" masked as [NUMBER] inherited the '1 Hour of ...' compilations' 15x (left out instead)
SEQUEL_RX = re.compile(r"[(\[]?\s*\b(?:part|pt|episode|ep|vol|volume|chapter|ch)\.?\s*(?:\d{1,3}|[ivx]{1,4}|one|two|three|four|five)\b\s*[)\]]?|"
                       r"\(\s*\d{1,2}\s*\)\s*$", re.I)


def _mask(title, names=None):
    """title -> (lowercase words with mask sentinels, mask set incl. [NAME] / [QUESTION] / [CAPS], question?)"""
    t = SEQUEL_RX.sub(" ", _norm(title))
    q = "?" in t
    caps = bool(re.search(r"\b[A-Z]{3,}\b", re.sub(ACRO, " ", t)))
    t = M_PRICE.sub(" zzprice ", t)
    t = M_YEAR.sub(" zzyear ", t)
    t = M_NUMBER.sub(" zznumber ", t)
    t = M_VILLAIN.sub(" zzvillain ", t)
    raw = re.findall(r"[A-Za-z0-9']+", t)
    real = [w for w in raw if w[0].isalpha() and w.lower() not in SENT and w.lower() not in NF.TITLE_STOP]   # "in / of / was" stay small
    title_case = bool(real) and sum(1 for w in real if w[0].isupper()) / len(real) > 0.6
    words, masks = [], set()
    for i, w in enumerate(raw):
        lw = w.lower().strip("'")
        if not lw:
            continue
        if lw in SENT:
            masks.add(SENT[lw])
        elif w[0].isupper() and lw not in FUNC and not w.isupper() and (
                (not title_case and words) or (names is not None and lw in names)):
            masks.add("[NAME]")
        words.append(lw)
    if q:
        masks.add("[QUESTION]")
    if caps:
        masks.add("[CAPS]")
    return words, masks, q


def _shape(words, q, frame, subject):
    out = []
    for w in words:
        if w in SENT:
            tok = SENT[w]
        else:
            s = NF._stem(w)
            keep = (w in frame or s in frame) and w not in subject and s not in subject
            tok = (w if w in FUNC else s) if keep else "..."
        if tok == "..." and out and out[-1] == "...":
            continue
        out.append(tok)
    if q:
        out.append("?")
    return " ".join(out)


def _opening(shape):
    t = [x for x in shape.split() if x != "?"]
    while t and t[0] in ("the", "a", "an"):
        t.pop(0)
    return " ".join(t[:2]) + (" ?" if shape.endswith("?") else "") if t else ""


def _families_of(title):
    low = _norm(title).lower()
    return [nm for nm, rx, _tp, _q in NF.FAMILIES if re.search(rx, low)]


def _maskkey(masks, q):
    m = sorted(masks & {"[PRICE]", "[YEAR]", "[NUMBER]", "[VILLAIN]"})
    return (" + ".join(m) if m else "plain") + (" ?" if q else "")


def _feats(words, masks):
    """unigram stems (no TITLE_STOP), bigrams, mask classes - the magnet-token candidates of one title"""
    f = set()
    for w in words:
        if w not in SENT and w not in NF.TITLE_STOP and len(w) > 1:
            f.add(NF._stem(w))
    seq = [SENT.get(w) or NF._stem(w) for w in words]
    for a, b in zip(seq, seq[1:]):
        if not (a in NF.TITLE_STOP and b in NF.TITLE_STOP):
            f.add(a + " " + b)
    return f | masks


# ------------------------------------------------------------------ the target's videos (all from the cache - no YouTube call)
def _load_channel_file(cid, mode):
    tab = "shorts" if mode == "shorts" else "videos"
    for p in (os.path.join(NF.CACHE, "channels", cid + ".json"), os.path.join(NF.CACHE, "light", f"{cid}-{tab}.json")):
        c = NF._j(p)
        if c and (c.get(tab) or []) and not c.get("missing_tab"):
            return c
    return None


def _ups(c, mode, now):
    m = NF.metrics(c, now)                            # sets v["x"] = views / the channel's median (last 30 settled uploads)
    if mode == "shorts":
        ups = [s for s in c.get("shorts") or [] if s.get("views") is not None]
    else:
        ups = [v for v in c.get("videos") or [] if v.get("views") is not None and v.get("live") not in ("is_live", "is_upcoming")
               and ((v.get("dur") or 0) >= 61 or v.get("dur") is None)]
    return m, ups


def _sat_results():
    out = []
    if os.path.isdir(NF.D("saturation")):
        for k in os.listdir(NF.D("saturation")):
            r = NF._j(NF.D("saturation", k, "result.json"))
            if r and r.get("channels"):
                out.append(r)
    return sorted(out, key=lambda r: -(r.get("created") or 0))


def _find_sat(target, mode=None, cid=None, vid=None):
    """the newest cached saturation check for niche words / a channel / a video (None = never checked)"""
    t = (target or "").strip()
    if t.lower().startswith("sat:"):
        r = NF._j(NF.D("saturation", os.path.basename(t[4:].strip()), "result.json"))
        return r if r and r.get("channels") else None
    rs = [r for r in _sat_results() if not mode or r.get("mode") == mode]
    if vid:
        return next((r for r in rs if r["key"].startswith(vid + "-")), None)
    if cid:
        return next((r for r in rs if r["key"].startswith(cid + "-")), None)
    low = t.lower()
    return next((r for r in rs if r.get("kind") == "phrase" and (r.get("input") or "").strip().lower() == low), None) or \
        next((r for r in rs if ((r.get("niche") or {}).get("query") or "").strip().lower() == low), None)


def _niche_searches(res):
    """the niche's own searches of that saturation check (cache/search, any age - read, never requested here)"""
    from urllib.parse import quote_plus
    q = (res.get("niche") or {}).get("query") or ""
    s = lambda sp: (f"https://www.youtube.com/results?search_query={quote_plus(q)}&sp={sp}", 30)
    urls = [(f"ytsearch30:{q} #shorts", 30)] if res.get("mode") == "shorts" else [s(NF.SP["year"]), s(NF.SP["month"]), (f"ytsearch30:{q}", 30)]
    topic = (res.get("niche") or {}).get("topic")
    if topic and topic.lower() != q.lower():
        urls.append((f"ytsearch20:{topic}" + (" #shorts" if res.get("mode") == "shorts" else ""), 20))
    out, seen = [], set()
    for url, n in urls:
        c = NF._j(os.path.join(NF.CACHE, "search", hashlib.md5(f"{url}|{n}".encode()).hexdigest()[:16] + ".json"))
        for e in (c or {}).get("entries") or []:
            if e.get("id") and e["id"] not in seen:
                seen.add(e["id"]); out.append(dict(e, _fetched=(c or {}).get("fetched")))   # its "1 year ago" dates are read from that time
    return out


def _family_rx(name):
    return next((rx for nm, rx, _t, _q in NF.FAMILIES if nm == name), None)


def corpus(target, niche=False, fetch=False, fresh=False, mode=None, cb=None):
    """target -> the videos ideas are judged against + where they came from. No YouTube call unless the channel / its handle is not
    cached yet (fetch_channel / resolve: ~1-3 calls under the shared lock) or fetch=True runs one saturation check for niche words."""
    now = time.time()
    t = (target or "").strip()
    if not t:
        raise SystemExit("Give a target: a niche in words (a cached saturation check), a channel link or a video link")
    try:
        kind = "sat" if t.lower().startswith("sat:") else NF.sat_input(t)
    except ValueError as e:
        raise SystemExit(str(e))
    res = None
    if kind in ("phrase", "sat"):
        res = _find_sat(t, mode)
        if not res and kind == "phrase":
            if not fetch:
                raise SystemExit(f'No saturation check of "{t}" on this PC yet - run it first (~25-45 YouTube calls, cached a day):\n'
                                 f'  python -m studio.nichefinder saturation "{t}"\n(or add --fetch here to run that one check now)')
            _log(f'[ideas] no cached check of "{t}": running the saturation check first (one check, its own etiquette)', cb)
            NF.saturation(t, mode=mode, fresh=fresh, cb=cb)
            res = _find_sat(t, mode)
        if not res:
            raise SystemExit(f"No usable saturation check for {t} (NO DATA, or the key does not exist)")
    elif niche:
        vid = NF._vid(t) if kind == "video" else None
        cid = None if vid else NF.resolve(t, cb)
        res = _find_sat(t, mode, cid=cid, vid=vid)
        if not res:
            raise SystemExit("No cached saturation check for that link - run `python -m studio.nichefinder saturation <link>` first, "
                             "or drop --niche to judge the ideas against the channel's own uploads")
    if res:
        return _niche_corpus(res, now)
    cid = NF.resolve(t, cb)
    c = NF.fetch_channel(cid, fresh=fresh, cb=cb)
    m0 = NF.metrics(c, now)
    md = mode or ("shorts" if m0["kind"] == "shorts" else "long")
    m, ups = _ups(c, md, now)
    titles = [u.get("title") or "" for u in ups[:60]]
    core = NF.niche_of(titles, None, None, c.get("keywords") or "", c.get("name") or "")["core"] if titles else []
    vids = [{"id": u["id"], "title": u.get("title") or "", "views": u["views"], "x": u.get("x"), "ts": u.get("ts"), "cid": c["id"],
             "channel": c.get("name"), "subs": c.get("subs")} for u in ups]
    return {"key": f"ch:{c['id']}-{md}", "kind": "channel", "label": c.get("name") or c["id"], "target": t, "mode": md, "videos": vids,
            "channels": {c["id"]: {"name": c.get("name"), "subs": c.get("subs"), "med": m["median_views"] if md != "shorts" else m["median_short_views"],
                                   "dedicated": True, "handle": c.get("handle")}},
            "host": [c["id"]], "core": core, "family": None, "pool": [], "age_h": round((now - (c.get("fetched") or now)) / 3600, 1),
            "sat_key": None}


def _niche_corpus(res, now):
    mode = res.get("mode") or "long"
    nic = res.get("niche") or {}
    core = set(nic.get("core") or [])
    fam = nic.get("family")
    frx = _family_rx(fam.get("name")) if isinstance(fam, dict) else None
    on = lambda title: bool(core & set(NF._ctoks(title))) or bool(frx and re.search(frx, (title or "").lower()))
    vids, chans, ages = [], {}, []
    for ch in res.get("channels") or []:
        c = _load_channel_file(ch["cid"], mode)
        if not c:
            continue
        ages.append(now - (c.get("fetched") or now))
        m, ups = _ups(c, mode, now)
        n0 = len(vids)
        for u in ups:
            if not ch.get("dedicated") and not on(u.get("title")):
                continue                              # a broad channel (WIRED, HISTORY): only its on-niche titles are this niche
            vids.append({"id": u["id"], "title": u.get("title") or "", "views": u["views"], "x": u.get("x"), "ts": u.get("ts"),
                         "cid": ch["cid"], "channel": ch.get("name") or c.get("name"), "subs": ch.get("subs")})
        med = ch.get("med") or (m["median_short_views"] if mode == "shorts" else m["median_views"])
        chans[ch["cid"]] = {"name": ch.get("name") or c.get("name"), "subs": ch.get("subs"), "med": med,
                            "dedicated": bool(ch.get("dedicated")), "videos": len(vids) - n0,
                            "one_hit": bool(NF._one_hit(ups, med))}      # its x's prove a fluke, not a shape (model() caps them)
    if not vids:
        raise SystemExit(f"The saturation check {res['key']} has no cached channel lists left - run it again "
                         f"(python -m studio.nichefinder saturation \"{res.get('input')}\")")
    return {"key": "sat:" + res["key"], "kind": "niche", "label": nic.get("query") or res.get("input"), "target": res.get("input"), "mode": mode,
            "videos": vids, "channels": chans, "host": list(chans), "core": sorted(core), "family": fam.get("name") if isinstance(fam, dict) else None,
            "pool": _niche_searches(res), "age_h": round(max(ages) / 3600, 1) if ages else None, "sat_key": res["key"],
            "verdict": res.get("verdict"), "sat_score": res.get("score")}


# ------------------------------------------------------------------ the model: shapes, opening, families, masks, tokens
def _stats(vs, base, xv):
    """a group's numbers. base = the x a group must beat: 1.0 for one channel (x is views / ITS median already), the median x of the
    whole sample for a niche (~1); xv = the capped x (XCAP, XCAP_WEAK for one-hit / tiny channels)"""
    xs = [xv(v) for v in vs]
    m = statistics.median(xs)
    top = sorted(vs, key=lambda v: -v["x"])[:2]
    share = sum(1 for x in xs if x > base) / len(xs)
    return {"n": len(xs), "median_x": round(m, 2), "best_x": round(max(v["x"] for v in vs), 2), "share_above": round(share, 2),
            "beats_chance": len(xs) >= 4 and share >= 0.65, "multiple": round(m / base, 2) if base else None,
            "channels": len({v["cid"] for v in vs}),
            "examples": [{"title": v["title"], "x": v["x"], "views": v["views"], "channel": v.get("channel")} for v in top]}


def _brand(cp):
    """the target's channel-name / handle words: '| Sleepy History' suffixes on titles are packaging, not the subject"""
    out = set()
    for ch in cp["channels"].values():
        out |= set(NF._ctoks(ch.get("name") or "")) | set(NF._ctoks(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", (ch.get("handle") or "").lstrip("@"))))
    return out


def model(cp, exclude=()):
    """everything the scorer needs from one target (pure Python on cached data)"""
    now = time.time()
    exclude = set(exclude)
    vids = [v for v in cp["videos"] if v.get("x") is not None and v["id"] not in exclude and (not v.get("ts") or now - v["ts"] >= 4 * DAY)]
    if len(vids) < 6:
        raise SystemExit(f"Only {len(vids)} settled uploads for {cp['label']} - too few to learn title shapes from")
    multi = cp["kind"] == "niche" and len({v["cid"] for v in vids}) >= 3
    # one channel: x is already views / its median (the latest 30 settled uploads) -> 1.0 is the bar (dividing by the median x of ALL its
    # uploads made 'plain' titles at exactly the median read 0.8x); a niche: the sample's median x (~1)
    med_all = (statistics.median([v["x"] for v in vids]) or 1.0) if cp["kind"] == "niche" else 1.0
    weak = {cid for cid, ch in cp["channels"].items() if cp["kind"] == "niche" and (ch.get("one_hit") or (ch.get("med") or 0) < WEAK_MED)}
    xv = lambda v: min(v["x"], XCAP_WEAK if v["cid"] in weak else XCAP)
    # names seen mid-title in sentence-case titles (lets a title-case idea's "Egypt" count as [NAME] too)
    cap, low = Counter(), Counter()
    for v in vids:
        t = re.sub(r"#\w+", " ", (v["title"] or "").translate(_APOS))
        ws = re.findall(r"[A-Za-z][A-Za-z']*", t)
        big = [w for w in ws if w.lower() not in NF.TITLE_STOP]
        if big and sum(1 for w in big if w[0].isupper()) / len(big) <= 0.6:
            for i, w in enumerate(ws):
                (cap if (i and w[0].isupper()) else low)[w.lower()] += 1
    N = len(vids)
    df = Counter()
    for v in vids:
        for s in {NF._stem(w) for w in re.findall(r"[a-z0-9']+", _norm(v["title"]).lower())}:
            df[s] += 1
    subject = set(cp["core"]) | {s for s, k in df.items() if k / N > 0.35 and s not in FRAME_BASE and not s.isdigit()}
    names = {w for w, k in cap.items() if k >= 2 and w not in low and w not in NOT_SUBJ and NF._stem(w) not in subject}
    outl = [v for v in vids if v["x"] >= 2] or sorted(vids, key=lambda v: -v["x"])[:5]
    tp = NF.title_patterns(vids, outl)
    top_words = {w for p in tp["top_phrases"] for w in p["phrase"].split()}
    frame = (FRAME_BASE | top_words | {NF._stem(w) for w in top_words}) - subject
    groups = {"shape": defaultdict(list), "opening": defaultdict(list), "family": defaultdict(list), "masks": defaultdict(list)}
    tok_v = defaultdict(list)
    for v in vids:
        words, masks, q = _mask(v["title"], names)
        sh = _shape(words, q, frame, subject)
        v["_shape"], v["_feats"] = sh, _feats(words, masks)
        groups["shape"][sh].append(v)
        groups["opening"][_opening(sh)].append(v)
        for f in _families_of(v["title"]):
            groups["family"][f].append(v)
        groups["masks"][_maskkey(masks, q)].append(v)
        for f in v["_feats"]:
            tok_v[f].append(v)
    G, gids = {}, {}
    for lv, d in groups.items():                      # a niche-level group needs 2+ channels: one channel's series is not the niche's shape
        G[lv] = {}
        for k, vs in d.items():
            if len(vs) >= 3 and k and (not multi or len({v["cid"] for v in vs}) >= 2):
                G[lv][k] = _stats(vs, med_all, xv); gids[(lv, k)] = {v["id"] for v in vs}
    xs_all = {v["id"]: xv(v) for v in vids}
    tokens, tids = {}, {}
    for f, vs in tok_v.items():
        if len(vs) < 3 or N - len(vs) < 3 or (multi and len({v["cid"] for v in vs}) < 2):
            continue
        ids = {v["id"] for v in vs}
        w_ = statistics.median([xs_all[v["id"]] for v in vs]); wo = statistics.median([x for i, x in xs_all.items() if i not in ids])
        if wo > 0:
            tokens[f] = {"token": f, "n": len(vs), "lift": max(0.05, round(w_ / wo, 2)), "median_x": round(w_, 2),
                         "channels": len({v["cid"] for v in vs})}   # 0-view uploads: a lift of 0 would break the log below
            tids[f] = ids
    brand = _brand(cp)
    ch_w = lambda e: brand | set(NF._ctoks(e.get("channel") or ""))
    docs = [_toks(v["title"], ch_w(v)) for v in cp["videos"]] + [_toks(e.get("title"), ch_w(e)) for e in cp.get("pool") or []]
    dfc = Counter(w for d in docs for w in d)
    idf = {w: math.log((len(docs) + 1) / (k + 1)) + 1 for w, k in dfc.items()}
    return {"N": N, "median_x": round(med_all, 2), "median_views": int(statistics.median([v["views"] for v in vids])), "names": names,
            "frame": frame, "subject": subject, "groups": G, "tokens": tokens, "idf": idf, "idf_n": len(docs), "vids": vids,
            "multi": multi, "top_phrases": tp["top_phrases"], "gids": gids, "tids": tids, "brand": brand, "weak": sorted(weak)}


def tables(M, top=8):
    """the shapes table (n >= 3) and the magnet / anti-magnet tokens (for the page and the ideas prompt, pass 1)"""
    sh = sorted(({"shape": k, **{a: b for a, b in s.items() if a != "examples"}, "example": s["examples"][0]["title"]}
                 for k, s in M["groups"]["shape"].items() if k != "..." and k != "... ?"), key=lambda s: (-s["n"], -s["median_x"]))
    toks = sorted(M["tokens"].values(), key=lambda t: -t["lift"])
    mag = [t for t in toks if t["lift"] >= 1.3][:top]
    anti = sorted([t for t in toks if t["lift"] <= 0.7], key=lambda t: t["lift"])[:top]
    fam = sorted(({"family": k, **{a: b for a, b in s.items() if a != "examples"}} for k, s in M["groups"]["family"].items()), key=lambda s: -s["n"])
    return {"shapes": sh[:20], "magnets": mag, "anti_magnets": anti, "families": fam, "median_x": M["median_x"], "n": M["N"]}


def estimate(M, title, trust=None):
    """the format part of a score: which shape group the idea falls in + its magnet tokens -> an expected multiple of the median.
    The group multiple is shrunk toward 1.0 by its size (1 + (m - 1) * n / (n + 5)), a group under 4 videos gets no credit above 1x,
    a magnet token carried by the group's own videos is not counted twice, and trust = the backtest's rank correlation (< 0.2 = the
    format part is neutral, 1.0x)."""
    words, masks, q = _mask(title, M["names"])
    sh = _shape(words, q, M["frame"], M["subject"])
    keys = [("shape", sh), ("opening", _opening(sh))] + [("family", f) for f in _families_of(title)] + [("masks", _maskkey(masks, q))]
    level, key, g = "none", sh, None
    for lv, k in keys:
        s = M["groups"][lv].get(k)
        if s and s["n"] >= 3 and not (lv == "shape" and k in ("...", "... ?")):
            level, key, g = lv, k, s
            break
    raw = g["multiple"] if g else 1.0
    mult, why_m = raw, None
    if g and g["n"] < 4 and not g["beats_chance"] and raw > 1.0:
        mult, why_m = 1.0, f"n {g['n']} < 4: no credit above 1x"   # 3 videos (one a 1947x fluke) prove no shape
    elif g:
        mult = 1 + (raw - 1) * g["n"] / (g["n"] + 5)                 # shrunk toward 1.0 by the group's size (n 3 -> 3/8 of the gap)
    fe = _feats(words, masks)
    gid = M.get("gids", {}).get((level, key)) if g else None
    tid = M.get("tids", {})
    hit, same_vids = [], []
    for f in fe:
        t = M["tokens"].get(f)
        if not t or not (t["lift"] >= 1.3 or t["lift"] <= 0.7):
            continue
        if gid and tid.get(f) and len(tid[f] & gid) >= 2 / 3 * max(len(tid[f]), len(gid)):   # (nearly) the same set, both ways
            same_vids.append(f); continue                           # the same videos as the shape group: counted once, not twice
        hit.append(t)
    bi = {w for t in hit if " " in t["token"] for w in t["token"].split()}
    hit = [t for t in hit if " " in t["token"] or t["token"] not in bi]          # a matched bigram stands for its words
    # each magnet's lift shrunk toward 1.0 by its size like the groups (a 3-video magnet is a hint, not a 1.6x multiplier)
    tf = math.exp(statistics.mean([math.log(max(0.05, 1 + (t["lift"] - 1) * t["n"] / (t["n"] + 5))) for t in hit])) if hit else 1.0
    tf = max(0.67, min(1.5, tf))
    if trust is not None and trust < 0.2:                           # the backtest says the title format predicts nothing here
        mult, tf, why_m = 1.0, 1.0, f"title shape not trusted here (backtest {trust:+.2f})"
    best_mag = max((t for t in M["tokens"].values() if t["lift"] >= 1.3 and t["n"] >= 4), key=lambda t: t["lift"] * math.sqrt(t["n"]), default=None)
    return {"shape": sh, "level": level, "key": key, "group": g, "multiple": round(mult, 2), "raw_multiple": round(raw, 2), "token_factor": round(tf, 2),
            "magnets": sorted(hit, key=lambda t: -abs(math.log(t["lift"])))[:4], "x_est": round(mult * tf, 2), "shape_note": why_m,
            "same_videos": same_vids[:4],
            "missing_magnet": best_mag["token"] if best_mag and best_mag["token"] not in fe else None,
            "masks": sorted(masks), "words": words}


# ------------------------------------------------------------------ topic saturation (one cached search per idea)
def _log(msg, cb=None):
    """print + the page's job log; a title with an emoji never crashes a cp1252 stdout (the page's server process)"""
    try:
        print(msg, flush=True)
    except UnicodeEncodeError:
        print(msg.encode("ascii", "replace").decode(), flush=True)
    if cb:
        try:
            cb(msg)
        except Exception:
            pass


def _query(title):
    t = re.sub(r"[^\w\s'$%€£-]", " ", _norm(title))
    return " ".join(t.split()[:12])


def _search_url(title):
    return f"ytsearch20:{_query(title)}"


def _search_cached(url, n=20):
    c = NF._j(os.path.join(NF.CACHE, "search", hashlib.md5(f"{url}|{n}".encode()).hexdigest()[:16] + ".json"))
    return (c or {}).get("entries"), (c or {}).get("fetched")


KEEP_SUBJ = {"fun", "sleep", "food", "money", "death", "war", "love", "body", "fire", "water", "gold", "night", "winter"}
FILLER = set("""meant mean means made make makes got get gets could would should did does do done say says said tell tells told
show shows showed""".split())                     # verbs of the title's frame ("Why X Meant Death", "What the DNA Says"), never the subject
NOT_SUBJ = ((FUNC | set(NF.HYPE) | set(NF.FORMATISH) | FAMILY_WORDS) - KEEP_SUBJ) | FILLER
SEG_FORMAT = set(NF.FORMATISH) | FUNC | set(NF.HYPE) | FAMILY_WORDS    # a trailing "| History for Sleep" segment of only these = packaging
IRREG = {"slept": "sleep", "ate": "eat", "eaten": "eat", "fought": "fight", "built": "build", "died": "die", "dying": "die", "dies": "die",
         "ran": "run", "went": "go", "gone": "go", "wrote": "write", "written": "write", "thought": "think", "brought": "bring", "bought": "buy",
         "caught": "catch", "taught": "teach", "fell": "fall", "fallen": "fall", "began": "begin", "begun": "begin", "drank": "drink",
         "drunk": "drink", "sank": "sink", "sunk": "sink", "froze": "freeze", "frozen": "freeze", "stole": "steal", "stolen": "steal",
         "swam": "swim", "wore": "wear", "worn": "wear", "rode": "ride", "ridden": "ride", "grew": "grow", "grown": "grow", "knew": "know",
         "known": "know", "threw": "throw", "thrown": "throw", "flew": "fly", "flown": "fly", "struck": "strike", "spoke": "speak",
         "spoken": "speak", "chose": "choose", "chosen": "choose", "gave": "give", "given": "give", "took": "take", "taken": "take",
         "fed": "feed", "kept": "keep", "felt": "feel", "paid": "pay", "sold": "sell", "held": "hold", "stood": "stand", "dug": "dig",
         "hung": "hang", "bitten": "bite", "slain": "slay", "slew": "slay", "wept": "weep", "burnt": "burn", "learnt": "learn", "fled": "flee",
         "sought": "seek", "bred": "breed", "bled": "bleed", "men": "man", "women": "woman", "children": "child", "mice": "mouse",
         "teeth": "tooth", "feet": "foot", "geese": "goose",
         "vanished": "disappear", "vanish": "disappear", "vanishes": "disappear", "extinct": "disappear", "extinction": "disappear"}
YEAR_RX = re.compile(r"\b(1[0-9]\d\d|20\d\d)(?:'?s)?\b")
SEG_RX = re.compile(r"\s+(?:\||-|–|—|•|~|//)\s+")


def _lem(s):
    """one more step than nichefinder._stem (plurals only), for subject matching on both sides: dance / danced / dancing -> danc,
    brushing / brushed -> brush, slept -> sleep (irregular forms), vanished / extinct -> disappear"""
    s = IRREG.get(s, s)
    if len(s) > 5 and s.endswith("ing"):
        s = s[:-3]
    elif len(s) > 4 and s.endswith("ed") and not s.endswith("eed"):
        s = s[:-2]
    if len(s) > 3 and s[-1] == s[-2] and s[-1] not in "lsz":
        s = s[:-1]                                    # stopp -> stop
    if len(s) >= 4 and s.endswith("e") and not s.endswith(("ee", "ie", "ye", "oe")):
        s = s[:-1]                                    # dance -> danc (= danced / dancing), house -> hous
    return s


def _unbrand(title, brand=()):
    """the title without trailing '| Sleepy History' / ' - <channel>' / '| A Short Documentary' segments (channel-name, format and
    filler words only); the first segment always stays"""
    parts = SEG_RX.split(_norm(title))
    while len(parts) > 1:
        seg = parts[-1]
        prs = NF._ctok_pairs(seg)
        if len(seg.split()) <= 6 and all(s in brand or w in brand or w in SEG_FORMAT or s in SEG_FORMAT for s, w in prs):
            parts.pop()
            continue
        break
    return " ".join(parts)


def _triples(title, brand=()):
    """(lemma, stem, word) of every content word + years ('1518' is a subject word; nichefinder's tokens drop numbers)"""
    t = re.sub(r"['’]s\b", "", _unbrand(title, brand))
    out = [(_lem(s), s, w) for s, w in NF._ctok_pairs(t)]
    return out + [(y, y, y) for y in YEAR_RX.findall(t)]


def _subj(title, drop, brand=()):
    """the subject words of a title: its content words minus the niche's own words (core), the channel brand suffix and every packaging
    word (function, hype, format, family, filler verbs) - "When Did Humans Start Drinking Coffee?" -> {drink, coff}"""
    return {l for l, s, w in _triples(title, brand) if not (s in drop or w in drop or w in NOT_SUBJ or s in NOT_SUBJ)}


def _toks(title, brand=()):
    return {l for l, _s, _w in _triples(title, brand)}


NOT_SUBJ_L = NOT_SUBJ | {_lem(NF._stem(w)) for w in NOT_SUBJ}


def _covered(a, b, pa, pb):
    """near-identical subject: nichefinder._near_dup on the SUBJECT words (>= 2 shared and Jaccard >= 0.5); a one-word subject only
    with the same opening words. Stricter than the niche-level copycat test, where frame words like "start" counted as shared."""
    if not a or not b:
        return False
    need = len(a) if len(a) <= 3 else len(a) - 1     # the idea's whole subject + promise ("medieval monk" alone is not "monks' pleasure")
    if len(a & b) >= need and NF._near_dup({"t": a, "p": None}, {"t": b, "p": None}):
        return True
    return len(a) == 1 and a == b and bool(pa) and pa == pb


def _open3(title):
    words = re.findall(r"[a-z0-9']+", _norm(title).lower())
    return " ".join(words[:3]) if len(words) >= 5 else None


def _proof_scale(v):
    if not v or v <= 1e4:
        return 0.0
    lv = math.log10(v)
    if lv < 5:
        return round(0.3 * (lv - 4), 3)
    if lv < 6:
        return round(0.3 + 0.4 * (lv - 5), 3)
    return round(min(1.0, 0.7 + 0.3 * (lv - 6) / math.log10(5)), 3)


def _search_days(e, now, fetched=None):
    """age in days of a SEARCH entry: search pages only say "1 year ago" (yt-dlp puts that at fetch time - 365 days for the whole
    12-23 month bucket, so round() let it pass 'last 12 months' all day): moved to the middle of its bucket, like nichefinder._fix_ts"""
    if not e.get("ts"):
        return None
    d0 = ((fetched or e.get("_fetched") or now) - e["ts"]) / DAY
    return (now - e["ts"]) / DAY + (182 if d0 >= 360 else 15 if d0 >= 28 else 3 if d0 >= 7 else 0)


_MEDS = {}


def _chan_med(cid):
    """a channel's median views from THIS PC's cache (any age, never a request) - judges a near-copy against its own channel"""
    if not cid:
        return None
    if cid not in _MEDS:
        med = None
        for p in (os.path.join(NF.CACHE, "channels", cid + ".json"), os.path.join(NF.CACHE, "light", f"{cid}-videos.json")):
            c = NF._j(p)
            vs = [v["views"] for v in (c or {}).get("videos") or [] if v.get("views") is not None and ((v.get("dur") or 0) >= 61 or v.get("dur") is None)]
            if len(vs) >= 5:
                med = statistics.median(vs[:30]); break
        _MEDS[cid] = med
    return _MEDS[cid]


def topic(cp, M, title, ents=None, now=None, demand=None, fetched=None):
    """covered (near-identical titles), same-subject videos (recent ones = saturation), proof (best views on the subject).
    The subject = the idea's content words that its OWN search confirms (a word in < 10 % of the results is a hook word: "poison
    fungus" -> the results call it the dancing plague), + synonyms (words in 30 %+ of the results: 'plague', '1518'), weighted by idf;
    a result is the same subject at >= SAME_SHARE of that weight. An idea mined from comments also matches on its plain subject."""
    now = now or time.time()
    drop = set(cp["core"])
    brand = M.get("brand") or set()
    ebrand = lambda e: brand | set(NF._ctoks(e.get("channel") or ""))
    s0 = _subj(title, drop, brand) or {l for l, s, w in _triples(title, brand) if s not in drop and w not in drop} or \
        {_lem(NF._stem(w)) for w in re.findall(r"[a-z0-9']+", _norm(title).lower())
         if w not in NF.TITLE_STOP and w not in NF.HYPE and NF._stem(w) not in drop and len(w) > 2}
    # never fall back to the niche's own words: "How Did Ancient Humans Know What Time It Was?" -> {know, time}, not {ancient, human}
    variants = [s0]
    if demand and demand.get("idea"):
        sv = _subj(demand["idea"], drop, brand)
        if sv and sv != s0:
            variants.append(sv)
    etoks = [_toks(e.get("title"), ebrand(e)) for e in ents or []]
    n_e = len(etoks)
    df = Counter(w for tk in etoks for w in tk)

    def confirm(S):
        if n_e < 8:
            return S
        c = {w for w in S if df[w] >= max(2, 0.1 * n_e)}
        return c if len(c) >= min(2, len(S)) else S   # the search shows nothing of it: keep the words as written
    V = [confirm(S) for S in variants]
    drop_l = drop | {_lem(x) for x in drop}
    brand_l = brand | {_lem(x) for x in brand}
    syn = ({w for w, k in df.items() if k >= 0.3 * n_e and w not in NOT_SUBJ_L and w not in drop_l and w not in brand_l} - set().union(*variants)
           if n_e >= 8 else set())
    dflt = math.log(M["idf_n"] + 1) + 1
    W = lambda w: M["idf"].get(w, dflt)

    def share(tk):
        best = 0.0
        for S in V:
            tot = sum(W(w) for w in S)
            if tot:                                   # a synonym stands in for a missing subject word (the lightest one first)
                miss = sorted(W(w) for w in S - tk)
                best = max(best, (sum(W(w) for w in S & tk) + sum(miss[:len(tk & syn)])) / tot)
        return best
    subj = V[0]
    op = _open3(title)
    host = set(cp["host"])
    rows, seen = [], set()
    srcs = [("search", e) for e in (ents or [])] + [("niche", dict(v, short=False)) for v in cp["videos"]] + \
           [("niche search", e) for e in cp.get("pool") or []]
    for src, e in srcs:
        if not e.get("id") or e["id"] in seen or not e.get("title"):
            continue
        b = ebrand(e)
        cov = _covered(subj, _subj(e["title"], drop, b), op, _open3(e["title"]))
        sh = share(_toks(e["title"], b))
        if cov or sh >= SAME_SHARE:
            seen.add(e["id"])
            days = (now - e["ts"]) / DAY if src == "niche" and e.get("ts") else _search_days(e, now, fetched if src == "search" else None)
            rows.append({"id": e["id"], "title": e["title"], "views": e.get("views") or 0, "cid": e.get("cid"), "channel": e.get("channel"),
                         "days": round(days, 1) if days is not None else None, "covered": cov, "src": src, "host": e.get("cid") in host,
                         "share": round(sh, 2)})
    covered = [r for r in rows if r["covered"]]
    out = {"query": _query(title), "subject": sorted(subj), "subject_as_written": sorted(s0), "synonyms": sorted(syn)[:6],
           "covered": len(covered), "same_subject": len(rows),
           "examples": sorted(covered, key=lambda r: -r["views"])[:3] or sorted(rows, key=lambda r: -r["views"])[:2]}
    out["host_share"] = round(sum(1 for r in covered if r["host"]) / len(covered), 2) if covered else 0.0
    out["covered_median_views"] = int(statistics.median([r["views"] for r in covered])) if covered else None
    out["covered_best_views"] = max((r["views"] for r in covered), default=None)
    # the copies judged against their OWN channels (cached medians only): 12 views on a 9-view channel is no flop
    cx = [(r["views"] / m) for r in covered for m in [_chan_med(r["cid"])] if m and m >= WEAK_MED]
    small = sum(1 for r in covered if (_chan_med(r["cid"]) or 0) < WEAK_MED)
    out["copies_x"] = round(statistics.median(cx), 2) if len(cx) >= 2 else None
    out["copies_small"] = small
    if ents is not None:
        recent = [r for r in rows if r["src"] == "search" and r["days"] is not None and r["days"] < RECENT_DAYS]
        out.update(results=len(ents), recent_same=len(recent), sat_pct=round(len(recent) / max(1, len(ents)), 2), sat_from="search")
    else:
        chans = [c for c in cp["channels"] if cp["channels"][c].get("videos", 1)]
        made = {r["cid"] for r in rows if r["src"] == "niche" and r["days"] is not None and r["days"] < RECENT_DAYS}
        if cp["kind"] == "niche" and len(chans) >= 3:
            out.update(results=0, recent_same=len(made), sat_pct=round(len(made) / len(chans), 2), sat_from=f"niche sample ({len(chans)} channels)")
        else:
            out.update(results=0, recent_same=None, sat_pct=None, sat_from="unknown (offline)")
    best = max(rows, key=lambda r: r["views"], default=None)
    outside = max((r for r in rows if not r["host"]), key=lambda r: r["views"], default=None)
    out["proof"] = {"views": best["views"], "title": best["title"], "channel": best["channel"]} if best else None
    src_v = [v for v in ((demand or {}).get("videos") or []) if v.get("views")]
    if src_v and (demand or {}).get("kind") in ("part2", "subject", "more"):
        sv = max(src_v, key=lambda v: v["views"])        # the video viewers asked it under: its audience is proven
        if not out["proof"] or sv["views"] > out["proof"]["views"]:
            out["proof"] = {"views": sv["views"], "title": sv.get("title") or sv["id"], "channel": "the video viewers asked it under",
                            "x": sv.get("x"), "from_comments": True}
    out["best_outside"] = {"views": outside["views"], "title": outside["title"], "channel": outside["channel"]} if outside else None
    out["channels"] = list(dict.fromkeys(r["channel"] for r in sorted(rows, key=lambda r: -r["views"]) if r["channel"]))[:5]
    out["covered_in_niche"] = sum(1 for r in covered if r["src"] != "search")
    out["subject_proven"] = bool(any(r["src"] == "niche" and (_vx(cp, r["id"]) or 0) >= 1.5 for r in rows) or
                                 (out["proof"] and out["proof"]["views"] >= 100_000) or (src_v and (demand or {}).get("kind") in ("part2", "subject")))
    return out


def _vx(cp, vid):
    return next((v.get("x") for v in cp["videos"] if v["id"] == vid), None)


# ------------------------------------------------------------------ twist + score
def _axis(words):
    s = " ".join(words)
    hit = [nm for nm, rx in AXES if re.search(rx, s)]
    return hit[0] if len(hit) == 1 else None


def twist(cp, M, est, top):
    """one twist on a proven thing? (LESSONS 0.3: never a 1:1 copy; exactly one new axis on a proven shape / subject)"""
    g = est["group"]
    # a proven FORMAT needs 4+ videos (or beats chance): 3 videos, one a 1947x fluke, prove no shape (same rule as estimate())
    fmt_proven = est["level"] in ("shape", "opening", "family") and g and (g["n"] >= 4 or g["beats_chance"]) and (g["multiple"] or 0) >= 1.0
    out = [v for v in M["vids"] if v["x"] >= 2] or sorted(M["vids"], key=lambda v: -v["x"])[:10]
    mine = set(NF._ctoks(" ".join(est["words"])))

    def closeness(v):
        r = 0
        if v["_shape"] == est["shape"]:
            r = 3
        elif _opening(v["_shape"]) == _opening(est["shape"]) and _opening(est["shape"]):
            r = 2
        elif set(_families_of(v["title"])) & set(_families_of(" ".join(est["words"]))):
            r = 1
        t = set(NF._ctoks(v["title"]))
        return (r, len(t & mine) / max(1, len(t | mine)), v["x"])
    frm = max(out, key=closeness, default=None)
    fr = None
    if frm:
        c = closeness(frm)
        fr = {"title": frm["title"], "x": frm["x"], "views": frm["views"], "channel": frm.get("channel"), "match": c[0]}
    covered = top["covered"] > 0
    adj, kind, axis = 0.0, None, None
    if covered and fmt_proven:
        kind, adj = ("copy (crowded)" if top["covered"] >= 3 else "copy"), -0.05
    elif covered:
        kind = "covered"                          # the subject is made already, in another shape
    elif fmt_proven:
        kind, adj = "niche bend", 0.05
        if frm and closeness(frm)[0] >= 2:
            fw, _m, _q = _mask(frm["title"], M["names"])
            new = [w for w in est["words"] if w not in fw and w not in FUNC]
            old = [w for w in fw if w not in est["words"] and w not in FUNC]
            ax = _axis(new) if new else None
            if ax and (not old or _axis(old) == ax):
                show = lambda ws: " ".join(SENT.get(w, w) for w in ws[:3])
                axis = {"axis": ax, "from": show(old) or "-", "to": show(new)}
                kind = f"axis swap ({ax})"
    elif top.get("subject_proven"):
        kind, adj = "format gap", 0.05
    else:
        kind, adj = "untested", -0.05
    return {"kind": kind, "adj": adj, "axis": axis, "from": fr, "format_proven": bool(fmt_proven),
            "subject_proven": bool(top.get("subject_proven")), "one_twist": adj > 0}


def _reason(est, top, tw, cp, offline=False, demand=None):
    g = est["group"]
    if g:
        lab = {"shape": "shape", "opening": "opening", "family": "format", "masks": "title type"}[est["level"]]
        a = f"{lab} '{est['key']}' {g['multiple']:.1f}x the {'niche' if cp['kind'] == 'niche' else 'channel'} median (n {g['n']})"
        if est.get("shape_note"):
            a += f" -> {est['shape_note']}"
        elif abs(est["multiple"] - g["multiple"]) >= 0.05:
            a += f" -> {est['multiple']:.2f}x after shrinking for n {g['n']}"
    else:
        a = "no repeated shape here (median 1.0x)" + (f" - {est['shape_note']}" if est.get("shape_note") else "")
    if est["magnets"] and est["token_factor"] == 1.0 and (est.get("shape_note") or "").startswith("title shape not trusted"):
        pass                                          # magnets are not counted when the backtest says the format predicts nothing
    elif est["magnets"]:
        t = est["magnets"][0]
        a += f", {'magnet' if t['lift'] >= 1 else 'anti-magnet'} '{t['token']}' {t['lift']:.1f}x"
    elif est.get("same_videos"):
        a += f", magnet '{est['same_videos'][0]}' = the same videos (not counted twice)"
    elif est.get("missing_magnet"):
        a += f", no magnet (best here: '{est['missing_magnet']}')"
    if top["covered"]:
        b = f"{top['covered']} near-cop{'y' if top['covered'] == 1 else 'ies'}" + (f" ({top['covered_in_niche']} in the niche)" if top["covered_in_niche"] else "")
        if top["covered"] >= 3 and top.get("covered_median_views") is not None:
            b += f", their median {NF.fmt(top['covered_median_views'])} views"
            if top.get("copies_x") is not None:
                b += f" ({top['copies_x']:.1f}x their channels' medians" + (" - the copies flop)" if top["copies_x"] < 0.7 else ")")
            elif top.get("copies_small", 0) >= max(1, top["covered"] / 2):
                b += " on small / unknown channels (says little about the subject)"
    elif offline:
        b = "near-copies not checked (offline)"
    else:
        b = "subject not made yet"
    if offline:
        b += ", saturation not checked (offline" + (f"; {top['recent_same']} of the sample's channels made it" if top.get("recent_same") else "") + ")"
    elif top.get("sat_pct") is not None:
        b += f", {int(round(top['sat_pct'] * 100))} % recent saturation"
    p = top.get("proof")
    c = (f"proof {NF.fmt(p['views'])} views" + (" (the video viewers asked it under)" if p.get("from_comments") else "")) if p else \
        ("no proof found offline" if offline else "no proof on YouTube")
    d = tw["kind"]
    if tw.get("axis"):
        d += f": {tw['axis']['from']} -> {tw['axis']['to']}"
    dm = ""
    if demand and demand.get("people"):
        dm = f"; {demand['people']} viewer{'s' if demand['people'] != 1 else ''} {'discussed it' if demand.get('signal') == 'discussed' else 'asked'}"
    return f"{d}; {a}; {b}; {c}{dm}"[:360]


def _demand_v(demand):
    """the demand part: distinct people asking in the mined comments, log scale (1 -> 0.23, 3 -> 0.46, 17 -> 0.94 of DEMAND_W); a segment
    viewers only DISCUSSED (reactions, no request) counts 0.6x"""
    n = (demand or {}).get("people") or 0
    if n <= 0:
        return 0.0
    v = min(1.0, math.log10(1 + n) / math.log10(21))
    return v * (0.6 if (demand or {}).get("signal") == "discussed" else 1.0)


def score_one(cp, M, title, ents=None, now=None, demand=None, trust=None, fetched=None):
    est = estimate(M, title, trust)
    top = topic(cp, M, title, ents, now, demand, fetched)
    tw = twist(cp, M, est, top)
    offline = ents is None
    shape_v = min(est["x_est"] / 3.0, 1.0)
    proof_v = _proof_scale((top.get("proof") or {}).get("views"))
    # offline: a 20-channel sample of broad compilations never holds a specific subject - "0 near-copies, 0 % saturated" is no
    # measurement, so novelty / saturation stay neutral (0.5) unless the sample itself shows the subject made
    nov = (0.5 if top["covered"] == 0 else 0.5 if top["covered"] <= 2 else 0.0) if offline else \
        (1.0 if top["covered"] == 0 else 0.5 if top["covered"] <= 2 else 0.0)
    if offline:
        sat_v = 0.5 if not top.get("sat_pct") else min(0.5, max(0.0, 1 - top["sat_pct"]))
    else:
        sat_v = 0.5 if top.get("sat_pct") is None else max(0.0, 1 - top["sat_pct"])
    parts = {"shape": round(0.35 * shape_v, 3), "proof": round(0.25 * proof_v, 3), "novelty": round(0.2 * nov, 3),
             "saturation": round(0.2 * sat_v, 3), "twist": tw["adj"]}
    if demand and demand.get("people"):
        parts["demand"] = round(DEMAND_W * _demand_v(demand), 3)
    sc = round(max(0.0, min(1.0, sum(parts.values()))), 2)
    g = est["group"]
    return {"title": title, "score": sc, "parts": parts, "reason": _reason(est, top, tw, cp, offline, demand),
            "shape": {"shape": est["shape"], "level": est["level"], "key": est["key"], "multiple": est["multiple"], "raw_multiple": est["raw_multiple"],
                      "token_factor": est["token_factor"], "x_est": est["x_est"], "note": est.get("shape_note"),
                      **({k: g[k] for k in ("n", "median_x", "best_x", "share_above", "beats_chance", "channels")} if g else {"n": 0}),
                      "examples": (g or {}).get("examples", [])},
            "magnets": est["magnets"], "missing_magnet": est["missing_magnet"], "masks": est["masks"],
            "topic": {k: v for k, v in top.items() if k != "subject_proven"}, "proof_value": proof_v, "novelty": nov, "twist": tw,
            "target": cp["key"], "scored_at": time.time(), "search": "offline" if offline else "search", "demand": demand or None}


def _bt_note(bt):
    r = bt["spearman_combined"]
    return {"rho": r, "n": bt["held_out"],
            "note": "the title-format part predicted this target's latest uploads " +
                    ("well" if (r or 0) >= 0.4 else "somewhat" if (r or 0) >= 0.2 else "weakly") +
                    f" (rank correlation {r}, {bt['held_out']} uploads held out) - " +
                    ("a real signal" if (r or 0) >= 0.4 else "treat the shape column as a hint; proof, novelty and your results matter more"
                     if (r or 0) >= 0.2 else "the title-shape column is only a hint in this niche: no shape credit (neutral 1.0x)")}


def score(target, titles, offline=False, niche=False, fetch=False, fresh=False, mode=None, cb=None, max_searches=25, cp=None, extras=None):
    """score idea titles against a target. Online: ONE cached search per idea (ytsearch20, 1 day) through nichefinder._search_flat
    (the shared fair YouTube lock, >= 4 s apart); a block stops the searches at once and the rest is scored offline.
    extras = {title: {"demand": {...}}} (ideas from the comment miner: people asking, kind, the source videos)."""
    titles = [re.sub(r"\s+", " ", t).strip() for t in titles if t and t.strip()]
    titles = list(dict.fromkeys(titles))
    if not titles:
        raise SystemExit("Give at least one idea title")
    extras = extras or {}
    cp = cp or corpus(target, niche=niche, fetch=fetch, fresh=fresh, mode=mode, cb=cb)
    M = model(cp)
    try:                                              # how well the FORMAT part (shape x tokens) predicts this target's own recent uploads:
        fb = _bt_note(backtest(None, n=30, cp=cp, min_hold=10))   # computed FIRST - under 0.2 the shape part is neutral for every idea
    except SystemExit as e:
        fb = {"rho": None, "n": 0, "note": str(e)}
    trust = fb.get("rho")
    c0, now = NF._CALLS[0], time.time()
    out, blocked, n_search = [], None, 0
    _log(f"[ideas] {cp['kind']} '{cp['label']}': {M['N']} settled uploads, {len(cp['channels'])} channel(s), median x {M['median_x']} "
         f"(cached {cp['age_h']} h ago) - scoring {len(titles)} idea(s)" + (" offline" if offline else ""), cb)
    for i, t in enumerate(titles):
        url = _search_url(t)
        ents, fetched = _search_cached(url)
        if ents is not None and not fresh and fetched and time.time() - fetched < NF.SEARCH_TTL:
            pass                                      # a search younger than a day: reused
        elif offline or blocked or n_search >= max_searches:
            ents = ents                               # an older cached search still counts offline; none = offline measures
        else:
            try:
                NF._check_block()
                got = NF._search_flat(url, 20, cb, fresh)
                n_search += 1
                if got:
                    ents, fetched = got, time.time()
                else:                                 # an empty answer (rate limit / refusal) is never "0 % saturated"
                    _log(f"  [warn] the search for idea {i + 1} came back empty - its saturation is measured offline", cb)
            except NF.YtBlocked as e:
                blocked = str(e)
                _log(f"[ideas] {blocked} - the remaining ideas are scored offline", cb)
        if ents:
            ents = [e for e in ents if NF._sat_keep(e, cp["mode"], False)] or None
        else:
            ents = None
        r = score_one(cp, M, t, ents, now, (extras.get(t) or {}).get("demand"), trust, fetched)
        out.append(r)
        _log(f"  [{i + 1}/{len(titles)}] {r['score']:.2f}  {t[:70]}", cb)
    calls = NF._CALLS[0] - c0
    tb = tables(M)
    _log(f"[ideas] done: {calls} YouTube call(s) ({n_search} new search(es); the rest cached)" + (f" - stopped: {blocked}" if blocked else ""), cb)
    return {"target": cp["key"], "label": cp["label"], "kind": cp["kind"], "mode": cp["mode"], "median_x": M["median_x"],
            "median_views": M["median_views"], "n": M["N"], "channels": len(cp["channels"]), "age_h": cp["age_h"],
            "stale": bool(cp["age_h"] and cp["age_h"] > STALE_H), "youtube_calls": calls, "blocked": blocked, "ideas": out,
            "tables": tb, "format_backtest": fb, "weak_channels": len(M.get("weak") or [])}


# ------------------------------------------------------------------ backtest (does the format part predict real results?)
def _ranks(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and xs[o[j + 1]] == xs[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(a, b):
    if len(a) < 3:
        return None
    ra, rb = _ranks(a), _ranks(b)
    ma, mb = statistics.mean(ra), statistics.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return round(num / den, 2) if den else None


def backtest(target, n=20, niche=False, cb=None, cp=None, min_hold=5):
    """hold out the latest n uploads that are >= 14 days old, learn shapes + tokens from the rest, estimate each held-out title,
    compare with its real x (no YouTube call). Saturation / proof are left out: a search would find the video itself."""
    cp = cp or corpus(target, niche=niche, cb=cb)
    now = time.time()
    dated = sorted([v for v in cp["videos"] if v.get("x") is not None and v.get("ts") and now - v["ts"] >= 14 * DAY], key=lambda v: -v["ts"])
    hold = dated[:min(n, max(0, len(dated) - 12))]    # always keep 12+ uploads to learn from
    if len(hold) < min_hold:
        raise SystemExit(f"too few uploads to backtest the format part ({len(dated)} older than 14 days; needs {min_hold + 12}+)")
    M = model(cp, exclude={v["id"] for v in hold})
    rows = []
    for v in hold:
        e = estimate(M, v["title"])
        rows.append({"title": v["title"], "x": v["x"], "views": v["views"], "channel": v.get("channel"), "x_est": e["x_est"],
                     "shape_mult": e["multiple"], "token_factor": e["token_factor"], "level": e["level"], "key": e["key"]})
    xs = [r["x"] for r in rows]
    half = sorted(rows, key=lambda r: -r["x_est"])
    k = len(half) // 2
    return {"target": cp["key"], "held_out": len(rows), "learned_from": M["N"],
            "spearman_combined": spearman([r["x_est"] for r in rows], xs), "spearman_shape": spearman([r["shape_mult"] for r in rows], xs),
            "spearman_tokens": spearman([r["token_factor"] for r in rows], xs),
            "top_half_median_x": round(statistics.median([r["x"] for r in half[:k]]), 2) if k else None,
            "bottom_half_median_x": round(statistics.median([r["x"] for r in half[k:]]), 2) if k else None,
            "levels": dict(Counter(r["level"] for r in rows)), "rows": rows}


# ------------------------------------------------------------------ idea boards
def _bpath(name):
    return os.path.join(BOARDS, NF._slug(name, 60) + ".json")


class _BLock:
    """one writer per board file (the page and the console may both write): an O_EXCL lock file, stale after 60 s"""

    def __init__(self, name):
        self.p = _bpath(name) + ".lock"

    def __enter__(self):
        os.makedirs(BOARDS, exist_ok=True)
        t0 = time.time()
        while True:
            try:
                fd = excl_open(self.p, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, str(os.getpid()).encode()); os.close(fd)
                return self
            except FileExistsError:                           # (also Windows' delete-pending lock file: held)
                try:
                    if time.time() - os.path.getmtime(self.p) > 60 and drop_stale(self.p):
                        continue                              # removed (a refused remove - Windows delete pending - waits below)
                except FileNotFoundError:                     # released in between: try again at once
                    continue
                except OSError:                               # (there, its age unreadable: waited for like a held lock)
                    pass
                if time.time() - t0 > 30:
                    raise SystemExit(f"the board is busy (another save is running) - try again in a moment")
                time.sleep(0.2)

    def __exit__(self, *a):
        try:
            os.remove(self.p)
        except OSError:
            pass


def _bload(name, must=True):
    b = NF._j(_bpath(name))
    if not b and must:
        raise SystemExit(f'no idea board "{name}" - create it: python -m studio.nicheideas board {name} new "<niche words | channel link>"')
    return b


def _bsave(b):
    b["updated"] = time.time()
    NF._w(_bpath(b["name"]), b)
    return b


def _iid(b, ref):
    r = str(ref).strip().lower()
    r = r if r.startswith("i") else "i" + r
    it = next((i for i in b["ideas"] if i["id"] == r), None)
    if not it:
        raise SystemExit(f"no idea {ref} on board {b['name']} (ids: {', '.join(i['id'] for i in b['ideas'][:30])})")
    return it


def _baseline(value, cb=None):
    v = str(value).strip()
    if re.fullmatch(r"[\d\s.,]+[kKmM]?", v):
        n = NF._num(v)
        if not n:
            raise SystemExit(f"a baseline of \"{v}\" views can't be used - type your channel's typical views (e.g. 5000) or its link")
        return {"views": int(n), "source": "typed"}
    cid = NF.resolve(v, cb)
    c = NF.fetch_channel(cid, cb=cb)
    m = NF.metrics(c)
    med = m["median_short_views"] if m["kind"] == "shorts" else m["median_views"]
    return {"views": int(med), "source": f"median of {c.get('name')} (public views, {time.strftime('%Y-%m-%d', time.localtime(c.get('fetched') or time.time()))})",
            "cid": cid}


def board_new(name, target, baseline=None, cb=None):
    bl = _baseline(baseline, cb) if baseline else None   # a channel baseline may wait for YouTube: never while holding the board
    with _BLock(name):
        b = _bload(name, must=False)
        if b:
            b["target"] = target or b.get("target")
        else:
            b = {"name": NF._slug(name, 60), "title": name, "target": target, "created": time.time(), "ideas": [], "next": 1, "baseline": None}
        if bl:
            b["baseline"] = bl
        return _bsave(b)


def board_add(name, titles, why=None, frm=None, source="member", target=None, fmt=None, demand=None):
    """demand = what the comment miner measured behind an idea (scored as the demand part + proof from the video viewers asked it under):
    {"people": distinct commenters, "kind": subject|part2|format|more, "signal": asked|discussed|corrected, "idea": the want in plain words,
     "videos": [{id, views, x, title}], "commenters": all commenters read} - numbers and public video ids only, never comment text"""
    with _BLock(name):
        b = _bload(name, must=False) or {"name": NF._slug(name, 60), "title": name, "target": target, "created": time.time(), "ideas": [],
                                          "next": 1, "baseline": None}
        if target and not b.get("target"):
            b["target"] = target
        have = {re.sub(r"\W+", " ", i["title"].lower()).strip() for i in b["ideas"]}
        added = []
        for t in titles:
            t = re.sub(r"\s+", " ", t or "").strip()[:200]
            k = re.sub(r"\W+", " ", t.lower()).strip()
            if not t or k in have:
                continue
            have.add(k)
            it = {"id": f"i{b['next']}", "title": t, "why": why, "from": frm, "format": fmt, "source": source, "added": time.time(),
                  "status": "proposed", "score": None, "verdict": None, "result": None}
            if demand:
                it["demand"] = demand
            b["next"] += 1; b["ideas"].append(it); added.append(it)
        _bsave(b)
    return b, added


def board_import(name, cid):
    d = NF._j(NF.D("analyses", os.path.basename(cid), "ideas.json")) or {}
    got = d.get("claude_ideas") or []
    if not got:
        raise SystemExit(f"no saved ideas for {cid} (run `nichefinder ideas <channel>` and save Claude's answer first)")
    b, added = None, []
    for i in got:
        b, a = board_add(name, [i.get("title")], why=i.get("why"), frm=i.get("from"), source="claude (nichefinder ideas)",
                         target=d.get("cid") or cid, fmt=i.get("format"))
        added += a
    return b, added


def board_score(name, ids=None, all_=False, offline=False, fresh=False, cb=None):
    b = _bload(name)
    if not b.get("target"):
        raise SystemExit(f"board {name} has no target - set it: python -m studio.nicheideas board {name} new \"<niche words | channel link>\"")
    pick = [_iid(b, i) for i in ids] if ids else [i for i in b["ideas"] if all_ or not i.get("score")]
    if not pick:
        _log("[ideas] nothing to score (every idea has a score - add --all to re-score)", cb)
        return b, None
    extras = {re.sub(r"\s+", " ", i["title"]).strip(): {"demand": i.get("demand")} for i in pick if i.get("demand")}
    res = score(b["target"], [i["title"] for i in pick], offline=offline, fresh=fresh, cb=cb, extras=extras)
    by_title = {r["title"]: r for r in res["ideas"]}
    with _BLock(name):
        b = _bload(name)
        for it in b["ideas"]:
            r = by_title.get(re.sub(r"\s+", " ", it["title"]).strip())
            if r:
                it["score"] = {k: r[k] for k in ("score", "parts", "reason", "scored_at", "search", "target")}
                it["score"].update(shape=r["shape"]["key"], level=r["shape"]["level"], multiple=r["shape"]["multiple"],
                                   token_factor=r["shape"]["token_factor"], sat_pct=r["topic"].get("sat_pct"), covered=r["topic"]["covered"],
                                   proof=(r["topic"].get("proof") or {}).get("views"), twist=r["twist"]["kind"],
                                   magnets=[f"{m['token']} {m['lift']}x" for m in r["magnets"]], bends=(r["twist"].get("from") or {}).get("title"),
                                   shape_note=r["shape"].get("note"), proof_from_comments=bool((r["topic"].get("proof") or {}).get("from_comments")),
                                   demand_people=(r.get("demand") or {}).get("people"), demand_signal=(r.get("demand") or {}).get("signal"))
        b["last_score"] = {"at": time.time(), "youtube_calls": res["youtube_calls"], "median_x": res["median_x"], "n": res["n"],
                           "label": res["label"], "blocked": res["blocked"], "format_backtest": res.get("format_backtest"),
                           "weak_channels": res.get("weak_channels")}
        _bsave(b)
    return b, res


def board_verdict(name, iid, ok, reason=""):
    with _BLock(name):
        b = _bload(name); it = _iid(b, iid)
        it["verdict"] = {"ok": bool(ok), "reason": (reason or "").strip()[:300], "at": time.time()}
        if it["status"] in ("proposed", "approved", "rejected"):
            it["status"] = "approved" if ok else "rejected"
        return _bsave(b), it


def board_status(name, iid, status):
    if status not in STATUSES:
        raise SystemExit(f"status must be one of {', '.join(STATUSES)}")
    with _BLock(name):
        b = _bload(name); it = _iid(b, iid); it["status"] = status
        return _bsave(b), it


def board_result(name, iid, views, days=None, url=None, x=None):
    n = NF._num(str(views))
    if n is None:
        raise SystemExit(f"could not read the views \"{views}\" - type a number, e.g. 45000, 45 000 or 45k")
    with _BLock(name):
        b = _bload(name); it = _iid(b, iid)
        base = (b.get("baseline") or {}).get("views")
        xv = float(x) if x not in (None, "") else (round(n / base, 2) if base else None)
        it["result"] = {"views": int(n), "days": int(days) if days not in (None, "") else None, "url": (url or "").strip()[:300] or None,
                        "x": xv, "x_source": "typed" if x not in (None, "") else ("baseline" if base else None), "at": time.time()}
        it["status"] = "uploaded"
        return _bsave(b), it


def board_baseline(name, value, cb=None):
    bl = _baseline(value, cb)
    with _BLock(name):
        b = _bload(name); b["baseline"] = bl
        for it in b["ideas"]:                          # re-read every pasted result against the new baseline
            r = it.get("result")
            if r and r.get("x_source") != "typed":
                r["x"] = round(r["views"] / bl["views"], 2) if bl["views"] else None; r["x_source"] = "baseline"
        return _bsave(b)


def board_remove(name, iid):
    with _BLock(name):
        b = _bload(name); it = _iid(b, iid)
        b["ideas"] = [i for i in b["ideas"] if i["id"] != it["id"]]
        return _bsave(b), it


def feedback(b):
    """which scored ideas actually worked: per idea + top-half vs bottom-half scores + owner yes vs no + correlation per score part"""
    rows = []
    for it in b["ideas"]:
        r, s = it.get("result"), it.get("score")
        if not r:
            continue
        worked = None if r.get("x") is None else r["x"] >= 1.0
        rows.append({"id": it["id"], "title": it["title"], "score": (s or {}).get("score"), "parts": (s or {}).get("parts") or {},
                     "owner": None if not it.get("verdict") else ("yes" if it["verdict"]["ok"] else "no"),
                     "views": r["views"], "x": r.get("x"), "days": r.get("days"), "worked": worked,
                     "early": bool(r.get("days") is not None and r["days"] < 14)})
    out = {"rows": rows, "n": len(rows), "lines": []}
    if not rows:
        out["lines"].append("No results yet: when an idea is uploaded, paste its views (board <name> result <id> <views> --days N).")
        return out
    base = (b.get("baseline") or {}).get("views")
    if not base and all(r["x"] is None for r in rows):
        out["lines"].append("Set a baseline (your channel's median views) so results read as x: board <name> baseline <views | channel link>.")
    judged = [r for r in rows if r["worked"] is not None]
    if judged:
        out["lines"].append(f"{sum(1 for r in judged if r['worked'])} of {len(judged)} uploaded ideas beat the baseline (x >= 1).")
    sc = sorted([r for r in judged if r["score"] is not None], key=lambda r: -r["score"])
    if len(sc) >= 2:
        k = (len(sc) + 1) // 2
        hi, lo = sc[:k], sc[k:]
        out["top_half"] = {"n": len(hi), "worked": sum(1 for r in hi if r["worked"]), "min_score": hi[-1]["score"]}
        out["bottom_half"] = {"n": len(lo), "worked": sum(1 for r in lo if r["worked"])}
        out["lines"].append(f"Top-half scores (>= {hi[-1]['score']:.2f}): {out['top_half']['worked']}/{len(hi)} worked · "
                            f"bottom half: {out['bottom_half']['worked']}/{len(lo)}.")
    yes = [r for r in judged if r["owner"] == "yes"]; no = [r for r in judged if r["owner"] == "no"]
    if yes or no:
        out["lines"].append(f"Owner yes: {sum(1 for r in yes if r['worked'])}/{len(yes)} worked · owner no (made anyway): "
                            f"{sum(1 for r in no if r['worked'])}/{len(no)}.")
    val = [r for r in rows if r["score"] is not None]
    use_x = bool(val) and all(r["x"] is not None for r in val)         # never rank x against raw views in one list
    target = [(r["x"] if use_x else r["views"]) for r in val]
    if len(val) >= 4:
        out["spearman"] = spearman([r["score"] for r in val], target)
        out["parts"] = {p: spearman([r["parts"].get(p, 0) for r in val], target) for p in ("shape", "proof", "novelty", "saturation", "twist")}
        best = max(((p, v) for p, v in out["parts"].items() if v is not None), key=lambda pv: pv[1], default=None)
        out["lines"].append(f"Rank correlation score vs result: {out['spearman']:+.2f} (n {len(val)})" +
                            (f"; the part that predicted best so far: {best[0]} ({best[1]:+.2f})" if best else "") +
                            (" - early numbers, judge after 10+ results" if len(val) < 10 else ""))
    if any(r["early"] for r in rows):
        out["lines"].append("Results younger than 14 days are marked 'early' (still growing).")
    return out


def board_view(name):
    b = _bload(name)
    return dict(b, feedback=feedback(b))


def boards():
    out = []
    if os.path.isdir(BOARDS):
        for f in sorted(os.listdir(BOARDS)):
            if f.endswith(".json"):
                b = NF._j(os.path.join(BOARDS, f))
                if b:
                    out.append({"name": b["name"], "title": b.get("title"), "target": b.get("target"), "ideas": len(b["ideas"]),
                                "scored": sum(1 for i in b["ideas"] if i.get("score")), "results": sum(1 for i in b["ideas"] if i.get("result")),
                                "updated": b.get("updated")})
    return sorted(out, key=lambda x: -(x.get("updated") or 0))


# ------------------------------------------------------------------ console output
def _cut(s, n):
    s = s or ""
    return s if len(s) <= n else s[:n - 1] + "…"


def print_scores(res):
    st = " - the sample is over a week old: re-run the saturation check for new numbers" if res.get("stale") else ""
    print(f"\n{res['kind'].upper()} '{res['label']}' ({res['mode']}): {res['n']} settled uploads from {res['channels']} channel(s), "
          f"median x {res['median_x']}, median views {NF.fmt(res['median_views'])} · {res['youtube_calls']} YouTube call(s){st}")
    print(f"{'#':>2}  {'score':5}  {'shape (level)':34} {'mult':>5} {'mag':>5} {'sat':>5} {'cov':>3} {'proof':>6}  {'twist':22} title")
    for i, r in enumerate(sorted(res["ideas"], key=lambda r: -r["score"]), 1):
        sh, tp = r["shape"], r["topic"]
        sat = "-" if tp.get("sat_pct") is None else f"{int(round(tp['sat_pct'] * 100))}%"
        pv = NF.fmt((tp.get("proof") or {}).get("views")) if tp.get("proof") else "-"
        print(f"{i:>2}  {r['score']:.2f}   {_cut(sh['key'] + ' (' + sh['level'] + ')', 34):34} {sh['multiple']:>4.1f}x {sh['token_factor']:>4.2f} "
              f"{sat:>5} {tp['covered']:>3} {pv:>6}  {_cut(r['twist']['kind'], 22):22} {_cut(r['title'], 70)}")
        print(f"      -> {r['reason']}")
    if res.get("format_backtest"):
        print(f"\nbacktest: {res['format_backtest']['note']}")
    if res.get("weak_channels"):
        print(f"{res['weak_channels']} one-hit / under-1k-median channel(s) in the sample: their x counts at most {XCAP_WEAK:g}x in the shape part")
    t = res["tables"]
    if t["magnets"] or t["anti_magnets"]:
        print("\nmagnets: " + ", ".join(f"'{m['token']}' {m['lift']}x (n {m['n']})" for m in t["magnets"][:6]) +
              ("\nanti-magnets: " + ", ".join(f"'{m['token']}' {m['lift']}x (n {m['n']})" for m in t["anti_magnets"][:5]) if t["anti_magnets"] else ""))


def print_tables(t, label):
    print(f"\n{label}: {t['n']} settled uploads, median x {t['median_x']}")
    print(f"\n{'n':>3} {'med x':>6} {'best':>6} {'above':>5} {'beats':5}  shape  (example)")
    for s in t["shapes"]:
        print(f"{s['n']:>3} {s['median_x']:>6} {s['best_x']:>6} {int(s['share_above'] * 100):>4}% {'yes' if s['beats_chance'] else '':5}  {s['shape']}  ({_cut(s['example'], 60)})")
    print("\nformat families: " + ", ".join(f"{f['family']} n {f['n']} {f['multiple']}x" for f in t["families"][:8]))
    print("magnets:      " + ", ".join(f"'{m['token']}' {m['lift']}x (n {m['n']})" for m in t["magnets"]))
    print("anti-magnets: " + ", ".join(f"'{m['token']}' {m['lift']}x (n {m['n']})" for m in t["anti_magnets"]))


def print_board(v):
    bl = v.get("baseline") or {}
    print(f"\nBOARD {v['name']} - target: {v.get('target') or '(none)'} · baseline: " +
          (f"{NF.fmt(bl['views'])} views ({bl['source']})" if bl else "(none - results show raw views)"))
    print(f"{'id':4} {'score':5} {'status':9} {'owner':5} {'views':>7} {'x':>5}  {'twist':18} title")
    for it in v["ideas"]:
        s, r, vd = it.get("score") or {}, it.get("result") or {}, it.get("verdict")
        print(f"{it['id']:4} {('%.2f' % s['score']) if s else '  -  '} {it['status']:9} {('yes' if vd['ok'] else 'no') if vd else '-':5} "
              f"{NF.fmt(r['views']) if r else '-':>7} {(str(r['x']) if r.get('x') is not None else '-') if r else '-':>5}  "
              f"{_cut(s.get('twist') or '-', 18):18} {_cut(it['title'], 66)}")
        if s.get("reason"):
            print(f"      -> {s['reason']}")
        if vd and vd.get("reason"):
            print(f"      owner: {vd['reason']}")
    fb = v["feedback"]
    print("\nFEEDBACK (scored ideas vs real results)")
    if fb["rows"]:
        print(f"{'id':4} {'score':5} {'owner':5} {'views':>7} {'x':>5} {'days':>4}  worked  title")
        for r in sorted(fb["rows"], key=lambda r: -(r["score"] or 0)):
            w = "-" if r["worked"] is None else ("YES" if r["worked"] else "no")
            print(f"{r['id']:4} {('%.2f' % r['score']) if r['score'] is not None else '  -  '} {r['owner'] or '-':5} {NF.fmt(r['views']):>7} "
                  f"{r['x'] if r['x'] is not None else '-':>5} {r['days'] if r['days'] is not None else '-':>4}  {w + (' (early)' if r['early'] else ''):7} {_cut(r['title'], 60)}")
    for ln in fb["lines"]:
        print("  " + ln)


# ------------------------------------------------------------------ CLI
def _flag(a, f):
    if f in a:
        a.remove(f); return True
    return False


def main(argv):
    a = list(argv)
    if not a:
        sys.exit(__doc__)
    try:
        sys.stdout.reconfigure(errors="replace")      # emoji in a title never crash a cp1252 console
    except Exception:
        pass
    cmd = a.pop(0)
    as_json, fresh, offline, niche, fetch, all_ = (_flag(a, f) for f in ("--json", "--fresh", "--offline", "--niche", "--fetch", "--all"))
    mode = "shorts" if _flag(a, "--shorts") else ("long" if _flag(a, "--long") else None)
    if cmd == "score":
        fl = NF._arg(a, "--file")
        mx = NF._arg(a, "--max-searches", 25, int)
        if not a:
            sys.exit('usage: python -m studio.nicheideas score <"niche words" | channel | video | sat:<key>> "<idea>" ["<idea>" ...] [--file ideas.txt]')
        target, titles = a[0], a[1:]
        if fl:
            titles += [ln.strip(" -*\t") for ln in open(fl, encoding="utf-8").read().splitlines() if ln.strip(" -*\t")]
        res = score(target, titles, offline=offline, niche=niche, fetch=fetch, fresh=fresh, mode=mode, max_searches=mx)
        print(json.dumps(res, ensure_ascii=False, indent=1, default=list) if as_json else "", end="")
        if not as_json:
            print_scores(res)
    elif cmd == "shapes":
        cp = corpus(a[0], niche=niche, mode=mode)
        t = tables(model(cp))
        print(json.dumps(t, ensure_ascii=False, indent=1)) if as_json else print_tables(t, f"{cp['kind']} '{cp['label']}'")
    elif cmd == "backtest":
        n = NF._arg(a, "--n", 20, int)
        r = backtest(a[0], n=n, niche=niche)
        if as_json:
            print(json.dumps(r, ensure_ascii=False, indent=1)); return
        print(f"\nBACKTEST {r['target']}: held out the latest {r['held_out']} uploads (>= 14 days old), learned from {r['learned_from']}")
        for x in sorted(r["rows"], key=lambda x: -x["x_est"]):
            print(f"  est {x['x_est']:>5.2f} (shape {x['shape_mult']:.2f} x tokens {x['token_factor']:.2f}, {x['level']:7})  real {x['x']:>6.2f}  {_cut(x['title'], 70)}")
        print(f"rank correlation estimate vs real x: combined {r['spearman_combined']}, shape only {r['spearman_shape']}, tokens only {r['spearman_tokens']}")
        print(f"median real x: top half by estimate {r['top_half_median_x']} vs bottom half {r['bottom_half_median_x']} · levels {r['levels']}")
    elif cmd == "boards":
        for x in boards():
            print(f"{x['name']:30} {x['ideas']:>3} ideas, {x['scored']:>3} scored, {x['results']:>3} results · {x.get('target')}")
    elif cmd == "board":
        if not a:
            sys.exit("usage: python -m studio.nicheideas board <name> [show|new|add|import|score|verdict|status|result|baseline|remove] ...")
        name = a.pop(0)
        sub = a.pop(0) if a else "show"
        if sub == "show":
            v = board_view(name)
            print(json.dumps(v, ensure_ascii=False, indent=1)) if as_json else print_board(v)
        elif sub == "new":
            bl = NF._arg(a, "--baseline")
            b = board_new(name, a[0] if a else None, bl)
            print(f"board {b['name']} -> {_bpath(b['name'])} (target: {b.get('target')})")
        elif sub == "add":
            why, frm, tg = NF._arg(a, "--why"), NF._arg(a, "--from"), NF._arg(a, "--target")
            b, added = board_add(name, a, why=why, frm=frm, target=tg)
            print(f"added {len(added)} idea(s): " + ", ".join(f"{i['id']} {i['title']}" for i in added))
        elif sub == "import":
            b, added = board_import(name, a[0])
            print(f"imported {len(added)} idea(s) from {a[0]} into {b['name']} (target {b.get('target')})")
        elif sub == "score":
            b, res = board_score(name, ids=a or None, all_=all_, offline=offline, fresh=fresh)
            if res:
                print_scores(res)
            print_board(board_view(name))
        elif sub == "verdict":
            if len(a) < 2 or a[1].lower() not in ("yes", "no", "y", "n"):
                sys.exit('usage: board <name> verdict <id> yes|no ["reason"]')
            b, it = board_verdict(name, a[0], a[1].lower().startswith("y"), " ".join(a[2:]))
            print(f"{it['id']} -> {it['status']}: {it['title']}")
        elif sub == "status":
            b, it = board_status(name, a[0], a[1])
            print(f"{it['id']} -> {it['status']}")
        elif sub == "result":
            days, url, x = NF._arg(a, "--days"), NF._arg(a, "--url"), NF._arg(a, "--x")
            if len(a) < 2:
                sys.exit("usage: board <name> result <id> <views> [--days 14] [--url <link>] [--x 2.1]")
            b, it = board_result(name, a[0], a[1], days=days, url=url, x=x)
            print(f"{it['id']}: {NF.fmt(it['result']['views'])} views" + (f" = {it['result']['x']}x" if it["result"]["x"] is not None else ""))
        elif sub == "baseline":
            b = board_baseline(name, " ".join(a))
            print(f"baseline {NF.fmt(b['baseline']['views'])} views ({b['baseline']['source']})")
        elif sub == "remove":
            b, it = board_remove(name, a[0])
            print(f"removed {it['id']} {it['title']}")
        else:
            sys.exit(__doc__)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    try:
        main(sys.argv[1:])
    except NF.YtBlocked as e:
        sys.exit(str(e))
