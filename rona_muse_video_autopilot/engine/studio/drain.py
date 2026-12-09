# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE GREY DRAIN (the image engine, device D1 - 2026-12-07, the grey drain): on a few plain full-frame colour photos the whole
picture loses its colour while the narrator says the line where the story turns bad, stays grey to the shot's end, and the next
shot cuts in hard. The study of the owner's reference channels measured it 140 times ("suddenly turning grey").

1. WHAT SHIPS: the picture loses its colour over DUR (1.4 s) on the study's curve (CURVE), keeps its brightness and its own camera
   move, and stays grey to the cut; the next shot is left as it is.
2. THE TAG: studio/meaning.py finds the lines once after the plan (projects/<slug>/meaning.json, sentence level): the model
   decides, the member's Claude overrules row by row, an English word list (VETO) can only refuse a model's row. The model is
   asked only about the candidates (candidates(): judge with pre=True - the lines spoken on a shot that can drain, as the plan
   and the words tell it before the pictures exist; 2026-12-07, the addendum's A12.1). A build never calls a model: assign only
   READS the file.
3. THE DECISION: a shot key, written by assign() right AFTER the photo engine at its three call sites (slice, render_parts,
   hf_build) - the photo engine wins every shot:
     "drain": {"v": 1, "at": <s from the shot's start to the drain's first frame, 2 decimals>, "i": <the row's word>,
               "kind": <the row's kind>, "cam": "calm", "by": "drain"}
   "by" = this chooser's own pick: dropped and picked again on every pass; a render part plays the key its plan.json holds
   (repick=False). "cam": "calm" asks the camera's owner for the calm push (the study's D2); nothing reads it in this release.
4. THE START (start()): on the bad part's first word, never before AT_MIN after the cut; when more than HOLD_AIM of grey would
   follow, later - up to LAG_MAX after that word - so the picture is seen in colour first (2026-12-07, the addendum's A4). On a
   long still whose grey would still hold over HOLD_MAX, later again while that sentence is said, up to LAG_FAR after the bad
   words (late(); A12.3).
5. THE DRAWING (the page builder, with page(), onset(), CSS and grey_copy() from here): a greyscale copy of the picture (Rec.709
   luma, the same pixel size) right above the colour one, carrying a TEXT copy of its camera calls (the two sit on the same pixels
   on every frame), its opacity keyed on CURVE - one fromTo and thirteen to calls, 0.1 s each, ease none, literal numbers; its
   window starts at the onset and ends on the cut. No filter, no blend, no profile branch: the same page on lite and full.
6. THE CAMERA: the shot keeps its own move; a tilt, and a pan that travels over PAN_MAX px, get no drain (rule 13) until the
   camera's owner plays "cam": "calm" and sets CAM_READ.
About 0.17 drains a minute on the owner's test video with the model's own tags (2 photos in 11.6 minutes; A12), under the
study's 0.6 - by design: RATE and SHARE are ceilings, not the expected number.

THE RULES (judge), in this order. The video gates first - no_tags (no meaning.json of today's script), tags_off, not_style_plan
(no photo record {"v": 1}: a plain style plan), soft_cuts, cycle, wipes, dips, credit_tags, money_rain, icons (the page's own
defaults: a missing key is the page's default). Then every tagged row, in its shot (the shot whose [start, next start) holds its
word; no_shot: none), the first rule that fails being the row's code:
   fixed            the shot is a built part's (fixed) or carries a key that is kept as it is: its page stays
   1 veto           a MODEL row with no VETO word from its word to its sentence's end, or any model row of a video whose script
                    is not English (studio/vlang.py: the list is English) - an own row is never vetoed
   2 edge           the video's first or last shot
   3 not_photo      not photofx._still (CALLED: the engine's own test) with a still move picked (stillmotion.is_still)
   4 treated        the photo engine picked the shot ("photofx" dict): it wins
   5 graphic        a graphic of its own, a soft way in or a move not the picker's (MIRRORS photofx.assign's own_gfx), a text an
                    earlier shot holds over it (stillmotion.held_text, CALLED), a picture that cannot be described or whose own
                    kind is "document" (the shot's beat is never read)
   6 template_reach a template starts within REACH before the shot (MIRRORS the engine's rule)
   7 no_footage_next the shot before or after draws no picture of its own (MIRRORS photofx.assign's empty4)
   8 soft_cut       the shot or the next one comes in soft (stylekeys.entry and cut_grammar CALLED; MIRRORS soft_in)
   9 not_sentence_start  the shot's first word does not start a sentence, or starts more than SENT_LAG after the cut
   10 short         under LEN_MIN
   11 room / long_hold / plain_after  under ROOM_MIN from the start to the cut; more than HOLD_MAX of grey after the curve (with
                    late()'s start, A12.3); a sentence after the row's that starts in the shot (before its last TAIL) is
                    neither a row of the file (an own row, or a model row the veto passes) nor within the row's "stay"
   12 colour / grey the picture's colour (photofx_draw.colour_of, CALLED) under the video's still median (a model row), or at or
                    under GREY (every row)
   13 cam_tilt / cam_pan  (while CAM_READ is False) a tilt; a pan that travels over PAN_MAX px (stillmotion.resolve, CALLED)
The first row by time that passes in a shot is its onset; the later rows of that shot are "follows". Then the rate guard: at most
RATE a minute and SHARE of the stills (rounded up), never two drains on shots that follow each other ("neighbour", the lower
rank), the rest over the cap "cap". Rank: a kept drain, an own row, KIND_W, a grey copy that is not flat (FLAT); then, under one
rank, the row farthest in time from every drain already taken, then the earlier shot (the drains spread over the video).
The page's codes (hf/drain.json, the page builder): page:held, page:other, page:not_full, page:treated, page:camera, page:room,
page:picture (Skip carries one).
Off (flags.drain(): RONA_DRAIN=0), no tag file, or no drain picked: no key is written - the plan, the page and every export are byte
for byte as before, and assign prints no line either: its one line comes only with a drain (repair 2; `python -m studio.meaning
show` says why a video has none).
Every failure is one log line and a plain colour photo, never a failed build (the call sites catch).
Prints no word of a narration in a log line: shot ids, sentence numbers, word indices, kinds and codes only."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, re, statistics

CURVE = (0.056, 0.171, 0.328, 0.485, 0.617, 0.721, 0.802, 0.865, 0.912, 0.947, 0.972, 0.988, 0.997, 1.0)   # 1 minus the study's
#                                   colour left, every 0.1 s (SPEC D1: cubic-bezier(0.25, 0.1, 0.25, 1) over 1.4 s) - the copy's opacity
DUR = 1.4                         # s: the curve's length
FPS = 30                          # the page's frame grid (the onset is snapped to it)
AT_MIN = 1.0                      # s after the cut: never earlier (the judges' floor; the study's contract says 0.8)
LAG_MAX = 1.2                     # s the start may move after the bad part's first word (the references' own latest; the addendum's A4)
HOLD_AIM = 2.6                    # s of grey after the curve that is enough (twice the references' median hold): more moves the start
LEN_MIN = 2.2                     # s: a shorter shot is "short"; the cap counts the stills from this long
ROOM_MIN = 2.0                    # s from the start to the cut: the whole curve and 0.6 s of grey (1.5 left 3 frames of grey - A4)
HOLD_MAX = 4.7                    # s of grey after the curve at most (the longest hold this PC read in the references: 4.73 s)
LAG_FAR = 3.0                     # s a long still's start may wait after the bad part's first word, its sentence still being said,
#                                   to keep the grey under HOLD_MAX (2026-12-07, the grey drain - A12.3; late())
SENT_LAG = 0.4                   # s: a shot "starts on a sentence" when its first word starts this soon after its cut (R10)
TAIL = 0.5                        # s: a sentence that starts in a shot's last TAIL belongs to the next shot (rule 11 leaves it)
REACH = 8.0                       # s: the photo engine's own template reach (photofx.REACH, tplsync.REACH)
GREY = 25.0                       # photofx_draw.TONE_GREY: at or under it a picture is grey already
PAN_MAX = 640                     # px a pan may travel on a drained shot (a third of the frame; a longer pan carries its subject off)
CAM_READ = False                  # set True by the camera's owner once it plays "cam": "calm" - rule 13 (cam_tilt / cam_pan) then goes
RATE = 1.5                        # drains a minute, at most: a ceiling, not the expected number (about 0.17 on the test video)
SHARE = 0.10                      # of the stills of LEN_MIN or more, at most (rounded up)
FLAT = 35.0                       # a grey copy whose luma spread (spread()) is under this is flat: it ranks last under the cap
KIND_W = {"death": 5, "loss": 4, "failure": 4, "closure": 4, "verdict": 3, "threat": 2, "ban": 2, "limit": 1, "unknown": 1,
          "negation": 1}         # the rank under the cap: the worse the turn, the higher
TRACK = 16                        # the copy's data-track-index (the page builder uses 0-15 and 20 up; two drains never overlap)
PX_MAX = 40_000_000               # pixels: a bigger picture gets no grey copy (this PC's RAM)
W, H = 1920, 1080                 # the frame
CSS = "\n.drain{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;transform-origin:50% 35%}"   # the page's
#                                   ONE rule for the copies: the .media rule's own declarations (added only on a page that draws one)

# the veto (plan 3.4): a MODEL row may start a drain only when one of these words (or a word ending in n't) is said from its word
# to its sentence's end. On the test video the list blocks 8 of 8 plain sentences of the free shots and passes 7 of 7 bad ones;
# 59 of 172 sentences hold a list word (62 with OVER, A12.2) - one video, not a general rate. The tag pass asks the model only
# about sentences that hold one after a word that could start a drain (candidates). The list is English: in a video whose script is not
# English (studio/vlang.py) every model row is vetoed whatever its words, and only the member's own rows drain (2026-12-07, the
# grey drain, repair 1: "no" is a word of Spanish and Portuguese too, so the list alone let every such row through)
NEGATIONS = frozenset("not no never none nothing nobody neither nor without cannot".split())
TESTED = frozenset("""lost lose loses losing loss sank sink sinks sinking sunk died die dies dead death deaths killed drowned drown
failed fail failure broke broken collapsed collapse closed shut sold sale bankrupt rotted rot rotten abandon abandoned wreck wrecked
damaged damage disrepair flooded flooding leak leaking dragged trapped stopped banned ban fined guilty sued lawsuit blamed blame
reckless missing gone danger dangerous warning worse worst crash crashed capsized lack""".split())   # tried on the test video
UNTESTED = frozenset("""fell fallen destroyed ruined ended cancelled canceled refused denied rejected arrested jailed convicted
bankruptcy debt fired resigned recalled defect fault error mistake wrong illegal fraud stolen injured fatal deadly victim victims
tragedy disaster crisis impossible unable unknown nowhere worthless alone late""".split())   # added for other niches, not tried
OVER = frozenset("rolls rolled heeled heeling buried".split())   # (2026-12-07, the grey drain - A12.2) a vessel going over or
#                                   buried by the sea: two true bad lines of the test video (sentences 1 and 127) were vetoed for want
#                                   of these words
VETO = NEGATIONS | TESTED | UNTESTED | OVER

VIDEO_CODES = ("no_tags", "tags_off", "not_style_plan", "soft_cuts", "cycle", "wipes", "dips", "credit_tags", "money_rain", "icons")
ROW_CODES = ("no_shot", "fixed", "veto", "edge", "not_photo", "treated", "graphic", "template_reach", "no_footage_next", "soft_cut",
             "not_sentence_start", "follows", "short", "room", "long_hold", "plain_after", "colour", "grey", "cam_tilt", "cam_pan",
             "neighbour", "cap")
PAGE_CODES = ("page:held", "page:other", "page:not_full", "page:treated", "page:camera", "page:room", "page:picture")
_PRE = {"file": "pre.jpg", "kind": "image"}       # (2026-12-07, the grey drain - A12.1) the tag pass's stand-in for a picture
#                                   not fetched yet: a plain full-frame photo file, so the rules that read the picture pass there
#                                   and are judged at the build


def on():
    """the grey drain is on (flags.drain(): RONA_DRAIN, default ON)"""
    from studio import flags
    return flags.drain()


class Skip(Exception):
    """a drain the page cannot draw: .code is one of PAGE_CODES - the page leaves that photo in colour and notes why"""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def _f(v, d=0.0):
    try:
        return float(v) if not isinstance(v, bool) and v is not None else d
    except (TypeError, ValueError):
        return d


def veto_ok(words, i, b):
    """3.4: a MODEL row may start a drain only when a word from i to its sentence's end (b, one past it) is in VETO or ends in n't
    (meaning.clean without digits: lower case, letters and apostrophes, a curly one straight; the apostrophes at its edges off)"""
    from studio import meaning as ME
    for k in range(i, min(b, len(words))):
        w = ME.clean(words[k].get("w") if isinstance(words[k], dict) else "", digits=False).strip("'")
        if w in VETO or w.endswith("n't"):
            return True
    return False


def start(tb, L):
    """4.4 with the addendum's A4: the drain's start in s from the shot's start, for a bad part whose first word starts tb s after
    the cut on a shot L s long - on that word and never before AT_MIN; but when more than HOLD_AIM of grey would follow the curve,
    later, up to LAG_MAX after the word (the picture is seen in colour first). Not snapped: the page snaps (onset)"""
    at0 = max(tb, AT_MIN)
    return round(max(at0, min(tb + LAG_MAX, L - DUR - HOLD_AIM)), 2)


def late(tb, L, last):
    """(2026-12-07, the grey drain - A12.3) a long still, when start()'s start would leave more than HOLD_MAX of grey: the
    earliest start that does not, while the bad sentence is still being said - no later than `last` (s from the cut to the start
    of that sentence's last word on this shot) and no later than LAG_FAR after the bad part's first word (tb) -> that start, or
    None (it would have to wait longer: the row stays long_hold). A bad line early on a long still was refused before"""
    at = round(L - DUR - HOLD_MAX, 2)
    if L - at - DUR > HOLD_MAX:                        # (the hundredth rounded down: the next one holds)
        at = round(at + 0.01, 2)
    if at > last + 1e-6 or at - tb > LAG_FAR + 1e-6:
        return None
    return at


def gate(plan, doc):
    """the video gates (4.2 step 4), in order -> the first code that holds, or None. doc = meaning.load's file (None: no_tags)"""
    plan = plan if isinstance(plan, dict) else {}
    if doc is None:
        return "no_tags"
    if doc.get("off"):
        return "tags_off"
    rec = plan.get("photofx")
    if not isinstance(rec, dict) or rec.get("v") != 1 or isinstance(rec.get("v"), bool):
        return "not_style_plan"                        # (the record photofx.record writes for a plain style plan; tested, not on())
    if not plan.get("motion") or plan.get("cuts_only") is not True:
        return "soft_cuts"
    if str(plan.get("still_moves") or "doc_calm").lower() == "cycle":
        return "cycle"
    if plan.get("wipes", 7):                           # (the page's default: a shape wipe on every 7th cut)
        return "wipes"
    if plan.get("dip_every"):
        return "dips"
    if plan.get("credit_tags"):
        return "credit_tags"
    if plan.get("money_rain", True):                   # (the page's default is on: a rain may run into the next shot)
        return "money_rain"
    if plan.get("icons", True):                        # (the page's default is on: auto stickers land on any shot)
        return "icons"
    return None


def spread(path):
    """how much a picture's grey copy varies: the population standard deviation of its Rec.709 luma on a 64 x 64 BOX copy (a JPEG
    decoded reduced, as photofx_draw.colour_of reads it; PIL and plain sums: the same number on every PC). Raises on a picture
    that cannot be read"""
    from PIL import Image
    with Image.open(path) as src:
        if (src.format or "").upper() in ("JPEG", "MPO"):
            src.draft("RGB", (256, 256))
        im = src.convert("RGB")
    px = im.resize((64, 64), getattr(Image, "Resampling", Image).BOX).tobytes()
    ys = [0.2126 * px[k] + 0.7152 * px[k + 1] + 0.0722 * px[k + 2] for k in range(0, len(px), 3)]
    m = sum(ys) / len(ys)
    return math.sqrt(sum((y - m) ** 2 for y in ys) / len(ys))


def candidates(plan, root, words):
    """(2026-12-07, the grey drain - A12.1) the sentences that CAN start a drain on this plan as the tag pass knows it, before the
    pictures exist: judge(pre=True) on the plan's shots and the words -> sorted sentence numbers ([] when a video gate holds or
    no sentence can). The tag pass asks the model about these only"""
    shots = [s for s in (plan or {}).get("shots") or [] if isinstance(s, dict)]
    return judge(shots, {}, plan, root, words=words, pre=True)["cands"]


def judge(shots, reg, plan, root, words=None, info_of=None, fixed=(), pre=False):
    """4.2 steps 3 to 7 on a COPY of the shots (it never writes: meaning show asks it any time) -> {"picks": {shot id: the key},
    "why": {n: code}, "cap", "median" (the stills' colour median, None when no row reached rule 12), "stills" (the pictures in that
    median), "gate" (a video code or None), "note" (no_tags: why - missing, script changed ...), "rows": [{"n", "i", "kind",
    "stay", "own", "t", "shot", "code", "at"}] (code None = this row's drain, at its start)}. words = words.json's words (None: the
    main project's file). info_of(sources entry) -> the picture's facts as photofx.assign takes them: a caller that describes its
    pictures itself is taken at its word ("colour", "spread", "w", "h", "kind"); else stillmotion.info_for and the file. fixed =
    the shot ids of built parts that are not built again: their keys stay and count first. Deterministic: no clock, no random.
    pre=True (2026-12-07, the grey drain - A12.1: the tag pass, at the fetch's head, before the pictures exist): no tag file is
    read; every word of every sentence is tried as a model row's word, with the SAME rules, but the parts that need the picture or
    a pick made from it are left to the build - rule 3's picture (a stand-in, _PRE) and still move, 4's pick, 5's picture, 7's
    files, 11's third test (it reads the rows), 12 and 13 (the camera is picked from the picture at the render) -> the same dict
    plus "cands": the numbers of the sentences one of whose words passes, sorted (none when a video gate holds)"""
    from studio import meaning as ME, stillmotion as SM
    shots = json.loads(json.dumps(list(shots or [])))   # (a copy: the caller's shots are never touched here)
    plan = plan if isinstance(plan, dict) else {}
    reg = reg if isinstance(reg, dict) else {}
    if pre:                                            # (A12.1: no picture is fetched yet - a stand-in for every shot)
        reg = {str(s.get("id")): dict(_PRE) for s in shots}
    fixed = set(fixed or ())
    res = {"picks": {}, "why": {}, "cap": 0, "median": None, "stills": 0, "gate": None, "note": "", "rows": []}
    if pre:
        res["cands"] = []
    for s in shots:                                    # (4.2 step 3: this chooser's own keys go; a fixed shot's and a hand key stay)
        if s.get("id") not in fixed and isinstance(s.get("drain"), dict) and "by" in s["drain"]:
            s.pop("drain")
    n = len(shots)
    kept = [k for k in range(n) if isinstance(shots[k].get("drain"), dict)]
    mroot = SM._main_root(str(root or ""))             # (the tag file and the words live in the MAIN project, never in a part)
    if words is None:
        words = ME.load_words(mroot) or []
    if pre:
        doc = {}                                       # (A12.1: the tag pass asks before there is a tag file - the plan's gates only)
    else:
        doc, res["note"] = ME.load(mroot, words)
    res["gate"] = gate(plan, doc)
    if res["gate"] or not n:
        res["picks"] = {shots[k].get("id"): shots[k]["drain"] for k in kept}
        return res
    from studio import photofx as PFX, stylekeys as SK
    sents = ME.sentences(words)
    rows = ME.rows(doc, words, sents)
    lang = {}

    def english():
        """the video's script is English (studio/vlang.py, on the main project's words.json): the veto's list is English, so in
        another language a model's row is never trusted (2026-12-07, the grey drain, repair 1: "no" is Spanish and Portuguese too)"""
        if "en" not in lang:
            from studio import vlang as VL
            lang["en"] = VL.code(VL.video_lang(mroot)) == "en"
        return lang["en"]
    covered = set()                                    # (rule 11: the sentences the file names as bad - an own row, or a model row
    for r in rows:                                     #  the veto passes: a model row the veto refuses is a plain line to it too -
        if r["kind"] == "none":                        #  2026-12-07, repair 1)
            continue
        if r["own"] or (english() and veto_ok(words, r["i"], sents[r["n"] - 1][1])):
            covered.add(r["n"])
    regs = [reg.get(str(s.get("id"))) for s in shots]
    regs = [r if isinstance(r, dict) else {} for r in regs]
    wt = [_f(w.get("s")) if isinstance(w, dict) else 0.0 for w in words]
    we = [_f(w.get("e"), wt[k]) if isinstance(w, dict) else wt[k] for k, w in enumerate(words)]
    starts = [_f(s.get("start")) for s in shots]
    ends = starts[1:] + [max([starts[-1]] + we)]       # (photofx.assign's own: a shot ends where the next starts, the last one at
    #                                                    the last word's end)
    told = info_of is not None
    held = SM.held_text(shots, reg, plan)              # CALLED: the shots an earlier shot's text stays on (photofx.assign's held)
    cutg = SK.cut_grammar(plan, shots, log=None)       # CALLED: the style's cut grammar, as photofx.assign reads it
    tpls = [j for j, s in enumerate(shots) if s.get("template")]
    firsts = {a for a, _b in sents}
    kept_k = set(kept)

    def length(k):
        return ends[k] - starts[k]

    facts, cols, med, shot_codes = {}, {}, {}, {}

    def info(k):
        """the picture's facts: the caller's (info_of), else stillmotion.info_for on the file (photofx.assign's default) - None
        when it cannot be read"""
        if k not in facts:
            try:
                v = info_of(regs[k]) if told else SM.info_for(root, regs[k]["file"])
            except Exception:                          # noqa: BLE001 - not a picture this PC can read: no drain
                v = None
            facts[k] = v if isinstance(v, dict) else None
        return facts[k]

    def colour(k):
        """the picture's colourfulness: photofx_draw.colour_of on the file (CALLED), or the caller's "colour" (photofx.assign's grey4
        takes it so) -> a number, or None (it cannot be read)"""
        if k not in cols:
            if told:
                q = info(k)
                cols[k] = _f(q.get("colour"), None) if q is not None else None   # (none told: unknown)
            else:
                try:
                    from studio import photofx_draw as PD
                    cols[k] = PD.colour_of(os.path.join(str(root or ""), str(regs[k].get("file") or "")))
                except Exception:                      # noqa: BLE001 - unreadable: no colour of its own
                    cols[k] = None
        return cols[k]

    def median():
        """the video's still median (rule 12): statistics.median of colour() over every shot stillmotion.full_still draws, each shot
        once, a readable picture only"""
        if "m" not in med:
            vals = [colour(k) for k in range(n) if SM.full_still(shots[k], regs[k])]
            vals = [v for v in vals if v is not None]
            med["m"] = statistics.median(vals) if vals else None
            res["median"] = round(med["m"], 2) if vals else None
            res["stills"] = len(vals)
        return med["m"]

    def flat(k):
        """the grey copy is flat (its luma spread under FLAT): it ranks last under the cap. The caller's "spread" when it describes
        its pictures (none named: not flat), else spread() on the file (unreadable: not flat)"""
        if told:
            return _f((info(k) or {}).get("spread"), FLAT) < FLAT
        try:
            return spread(os.path.join(str(root or ""), str(regs[k].get("file") or ""))) < FLAT
        except Exception:                              # noqa: BLE001
            return False

    def travel(k):
        """how far a pan carries the picture on screen, px: the xPercent each of its segments travels, added up (stillmotion.resolve,
        CALLED, on the picture's size as the page reads it) x the frame's width"""
        q = info(k) or {}
        if told:
            size = (q.get("w"), q.get("h")) if _f(q.get("w")) > 0 and _f(q.get("h")) > 0 else None
        else:
            size = SM.size_of(os.path.join(str(root or ""), str(regs[k].get("file") or "")))
        R = SM.resolve(shots[k].get("movement"), 0.0, length(k), size)
        tot = 0.0
        for seg in R["segs"]:                          # (every segment: a timed pan holds first and then moves - the camera's own
            x0, x1 = seg[3]                            #  release - and the first one alone read 0 px; 2026-12-07, repair 1)
            tot += abs(x1 - x0)
        return tot / 100 * W

    def own_gfx(s):
        """MIRRORS photofx.assign's own_gfx (a closure there): a graphic of the shot's own, a soft way in, a move not the picker's"""
        if s.get("template") or s.get("overlays") or s.get("card") or s.get("layout") or s.get("url") or s.get("burn"):
            return True
        if s.get("transition") and s.get("transition") != "cut":
            return True
        return bool(s.get("movement")) and not SM.picked(s.get("movement"))

    def empty(j):
        """MIRRORS photofx.assign's empty4: the page draws no picture of shot j's own (a footage shot that found nothing and has no
        card of its own, a card shot with no card to read)"""
        s_ = shots[j]
        if isinstance(s_.get("card"), dict):
            return False
        if s_.get("kind") == "card":
            return not s_.get("template")
        return not regs[j].get("file")

    def soft_in(s):
        """MIRRORS photofx.assign's soft_in: the shot comes in by a transition or a burn"""
        return bool((s.get("transition") and s.get("transition") != "cut") or s.get("burn"))

    def first_word(k):
        """the first word that starts inside shot k (its index), or None"""
        for j, t in enumerate(wt):
            if starts[k] - 1e-6 <= t < ends[k] - 1e-6:
                return j
        return None

    def shot_code(k):
        """rules 2 to 10: the shot's own, the same for every row in it -> a code or None"""
        if k not in shot_codes:
            s, r = shots[k], regs[k]
            code = None
            if k == 0 or k == n - 1:
                code = "edge"
            elif not (PFX._still(s, r) and (pre or SM.is_still(s.get("movement")))):   # CALLED: the engine's own still test
                code = "not_photo"                     # (pre: the still move is picked at the render, from the picture - A12.1)
            elif isinstance(s.get("photofx"), dict) and not (pre and PFX.picked(s["photofx"])):
                code = "treated"                       # (pre: a pick the engine made from a picture is the build's to judge)
            elif own_gfx(s) or k in held or (not pre and (info(k) is None or info(k).get("kind") == "document")):
                code = "graphic"                       # (the PICTURE's own kind: the shot's beat is never read - the check's S7)
            elif any(j < k and starts[k] - starts[j] <= REACH for j in tpls):
                code = "template_reach"
            elif empty(k - 1) or empty(k + 1):
                code = "no_footage_next"
            elif (not SK.entry(plan, cutg, s, k)[0] or not SK.entry(plan, cutg, shots[k + 1], k + 1)[0]
                  or soft_in(shots[k + 1])):
                code = "soft_cut"
            else:
                j = first_word(k)
                if j is None or j not in firsts or wt[j] - starts[k] > SENT_LAG:
                    code = "not_sentence_start"
                elif length(k) < LEN_MIN:
                    code = "short"
            shot_codes[k] = code
        return shot_codes[k]

    def row_code(k, row):
        """every rule for a row in shot k, in order -> its code, or None (it may drain: row["at"] holds its start)"""
        if shots[k].get("id") in fixed or k in kept_k:
            return "fixed"
        a, b = sents[row["n"] - 1]
        if not row["own"] and not veto_ok(words, row["i"], b):
            return "veto"
        if not pre and not row["own"] and not english():
            return "veto"                              # (a model's row in a script that is not English - 2026-12-07, repair 1;
        code = shot_code(k)                            #  pre: the tag pass reads the language itself)
        if code:
            return code
        L = length(k)
        tb = wt[row["i"]] - starts[k]
        at = start(tb, L)
        if L - at - DUR > HOLD_MAX:                    # (2026-12-07, the grey drain - A12.3: a long still - the start may wait
            said = [wt[j] for j in range(a, b) if wt[j] < ends[k] - 1e-6]   # while its sentence is still said on this shot)
            later = late(tb, L, max(said) - starts[k])
            if later is not None:
                at = later
        row["at"] = at
        if L - at < ROOM_MIN:
            return "room"
        if L - at - DUR > HOLD_MAX:
            return "long_hold"
        if pre:                                        # (A12.1: rule 11's third test reads the rows, 12 the picture, 13 the
            return None                                #  camera the render picks from it - the build judges them)
        lo = starts[k]                                 # (2026-12-07, the grey drain - A5: EVERY sentence after the row's, not
        for m in range(row["n"] + 1, len(sents) + 1):  #  only those that start after the drain's start)
            ts = wt[sents[m - 1][0]]
            if ts >= ends[k] - TAIL:
                break
            if ts < lo:
                continue
            if m not in covered and m - row["n"] > row["stay"]:
                return "plain_after"
        c = colour(k)
        if c is None:
            return "colour"
        if c <= GREY:
            return "grey"
        if not row["own"] and c < median():
            return "colour"
        if not CAM_READ:
            name = SM.name(shots[k].get("movement"))
            if name == "still_tilt":
                return "cam_tilt"
            if name == "still_pan" and travel(k) > PAN_MAX:
                return "cam_pan"
        return None

    if pre:                                            # (A12.1: the tag pass - a sentence is a candidate when one of its words,
        for m, (a, b) in enumerate(sents, 1):          #  taken as a model row's word, passes every rule it can know)
            codes = set()
            for i in range(a, b):
                k = next((k for k in range(n) if starts[k] - 1e-6 <= wt[i] < ends[k] - 1e-6), None)
                row = {"n": m, "i": i, "kind": "loss", "stay": 0, "own": False}
                code = "no_shot" if k is None else row_code(k, row)
                if code is None:                       # (its first word that passes: where, and the start it would get)
                    res["cands"].append(m)
                    res["rows"].append({"n": m, "i": i, "shot": shots[k].get("id"), "at": row["at"], "code": None})
                    break
                codes.add(code)
            else:
                res["why"][m] = "/".join(sorted(codes))   # (every code its words met: what `show` and the notes can say)
        return res
    by_shot = {}
    for row in rows:
        if row["kind"] == "none":
            continue                                   # (an own "none" row only blocks: the model's row of its n is gone)
        t = wt[row["i"]]
        k = next((k for k in range(n) if starts[k] - 1e-6 <= t < ends[k] - 1e-6), None)
        out = {**row, "t": round(t, 2), "shot": shots[k].get("id") if k is not None else None, "code": None, "at": None}
        res["rows"].append(out)
        if k is None:
            out["code"] = "no_shot"
        else:
            by_shot.setdefault(k, []).append(out)
    cands = {}                                         # shot index -> its onset row (the first row by time that passes)
    for k in sorted(by_shot):
        for row in sorted(by_shot[k], key=lambda r: (r["i"], r["n"])):
            if k in cands:
                row["code"] = "follows"
                continue
            row["code"] = row_code(k, row)
            if row["code"] is None:
                cands[k] = row
    minutes = max(we) / 60 if we else 0.0              # (4.5: the last word's end)
    stills = sum(1 for k in range(n) if SM.full_still(shots[k], regs[k]) and length(k) >= LEN_MIN)
    res["cap"] = min(int(RATE * minutes), math.ceil(SHARE * stills))
    def when(k):
        """a drain's first frame on the video's clock (s): a row's start, or a kept key's own "at" after its shot's cut"""
        if k in cands:
            return starts[k] + cands[k]["at"]
        return starts[k] + _f(shots[k]["drain"].get("at"), AT_MIN)

    rank = {k: (0, 0, 0, 0) for k in kept}             # (the kept drains first: they stay, and count)
    for k, r in cands.items():
        rank[k] = (1, 0 if r["own"] else 1, -KIND_W.get(r["kind"], 0), 1 if flat(k) else 0)
    taken, left = [], set(rank)
    while left:
        best = min(rank[k] for k in left)
        tied = sorted(k for k in left if rank[k] == best)
        # (2026-12-07, the grey drain - the addendum's A11.3: under one rank, the row farthest in time from every drain already
        #  taken, then the earlier one - the drains of one rank spread over the video instead of bunching at its start)
        k = max(tied, key=lambda j: (min((abs(when(j) - when(t)) for t in taken), default=0.0), -j))
        left.discard(k)
        if k not in cands:
            taken.append(k)
            continue
        if any(abs(k - j) == 1 for j in taken):
            cands[k]["code"] = "neighbour"
        elif len(taken) >= res["cap"]:
            cands[k]["code"] = "cap"
        else:
            taken.append(k)
    for k in sorted(taken):
        if k in cands:
            r = cands[k]
            res["picks"][shots[k].get("id")] = {"v": 1, "at": r["at"], "i": r["i"], "kind": r["kind"], "cam": "calm", "by": "drain"}
        else:
            res["picks"][shots[k].get("id")] = shots[k]["drain"]
    res["why"] = {r["n"]: r["code"] for r in res["rows"] if r["code"] is not None}
    return res


def line(res):
    """assign's ONE log line from judge's result: shot ids, sentence numbers and codes only"""
    if res["gate"]:
        return f"[drain] no grey drain - {res['gate']}" + (f" ({res['note']})" if res["note"] else "")
    ids = ", ".join(str(sid) for sid in res["picks"])
    out = f"[drain] {len(res['picks'])} grey drain(s)" + (f" (shots {ids})" if ids else "")
    out += f" from {len(res['rows'])} tagged lines, cap {res['cap']}"
    no = [f"{n}:{c}" for n, c in sorted(res["why"].items())]
    if no:
        out += " - not drained: " + ", ".join(no[:12]) + (f" +{len(no) - 12} more" if len(no) > 12 else "")
    return out


def assign(shots, reg, plan, root, words=None, info_of=None, repick=True, fixed=(), log=None):
    """the drain's chooser, run right AFTER the photo engine (slice, render_parts, hf_build): write the key "drain" on the shots
    judge picks -> how many shots carry one after the pass. The switch off: 0, nothing touched (a key left on a shot is not drawn
    either: the page asks on()). repick False (a render part's own build): nothing touched, the count. Else this chooser's own
    keys ("by") are dropped - those of the shots in `fixed` kept - and judge's picks written; ONE log line (log) when it picks a
    drain, none when it picks none (no tag file, a gate, every row refused: the render's log as before the drain - `python -m
    studio.meaning show` says why; repair 2). The same shape as photofx.assign; info_of as there (a caller that describes its
    pictures itself). It may raise on a bug: the call sites catch it and put every key back as it was"""
    if not on():
        return 0

    def count():
        return sum(1 for s in shots if isinstance(s.get("drain"), dict))
    if not repick:
        return count()
    fixed = set(fixed or ())
    for s in shots:                                    # (4.2 step 3, on the caller's shots)
        if s.get("id") not in fixed and isinstance(s.get("drain"), dict) and "by" in s["drain"]:
            s.pop("drain")
    res = judge(shots, reg, plan, root, words=words, info_of=info_of, fixed=fixed)
    if not res["gate"]:
        for s in shots:
            key = res["picks"].get(s.get("id"))
            if key is not None and not isinstance(s.get("drain"), dict):
                s["drain"] = dict(key)
    if log and res["picks"] and not res["gate"]:      # (2026-12-07, the grey drain, repair 2: a line only when a drain is picked -
        log(line(res))                                 #  no tag file, a gate or every row refused prints nothing, as before; `meaning
    return count()                                     #  show` is the place that says why a video has none)


# ------------------------------------------------------------------ the page's pieces (the page builder calls these)
_EL = r'<img id="{tid}" class="clip media" data-start="[\d.]+" data-duration="[\d.]+" data-track-index="\d+" src="media/[^"]+"(?: style="([^"]*)")? />'
_CAM = r'(?:tl\.(?:set|fromTo)\("#{tid}",[^;]*\);)+'


def onset(start, at):
    """the drain's first frame on the page's own clock, snapped to its frame grid (in a render part: the part's seconds)"""
    return round((float(start) + float(at)) * FPS) / FPS


def page(tid, sid, el, cam, start, ce, at):
    """the grey copy on the page -> (its element, its calls, t0 = the onset on the frame grid). el = the colour picture's element
    and cam = its camera text, exactly as the page builder's still branch wrote them (one <img> with no extra attribute, and only
    set / fromTo calls on its id - else Skip("page:camera"): the copy never guesses). The copy: id drain<sid> (never s..., class
    never media: no export takes it for footage), its window from t0 to the shot's end ce, the colour picture's style + opacity:0,
    track TRACK; its calls: a TEXT copy of the camera (the same numbers, eases and times on the copy's id - both pictures sit on the
    same pixels), then one fromTo and thirteen to calls of its opacity on CURVE, 0.1 s each, ease none (seek-safe: one fromTo only,
    so no frame before t0 ever shows the grey). Asked again at the build's end, it copies the camera text as it stands then"""
    tid, sid = str(tid), str(sid)
    m = re.fullmatch(_EL.replace("{tid}", re.escape(tid)), str(el or "")) if re.fullmatch(r"s[\w-]+", tid) else None
    if m is None or not re.fullmatch(_CAM.replace("{tid}", re.escape(tid)), str(cam or "")):
        raise Skip("page:camera")
    t0 = onset(start, at)
    gid = f"drain{sid}"
    style = f"{m.group(1)};opacity:0" if m.group(1) else "opacity:0"
    g_el = (f'<img id="{gid}" class="clip drain" data-start="{t0:.3f}" data-duration="{float(ce) - round(t0, 3):.3f}" '
            f'data-track-index="{TRACK}" src="media/{gid}.jpg" style="{style}" />')
    calls = [str(cam).replace(f'"#{tid}"', f'"#{gid}"')]
    calls.append(f'tl.fromTo("#{gid}",{{opacity:0}},{{opacity:{CURVE[0]:g},duration:0.1,ease:"none"}},{t0:.3f});')
    for k in range(1, len(CURVE)):
        calls.append(f'tl.to("#{gid}",{{opacity:{CURVE[k]:g},duration:0.1,ease:"none"}},{t0 + 0.1 * k:.3f});')
    return g_el, "".join(calls), t0


def _to_srgb(im, icc):
    """a picture with a colour profile of its own, turned to sRGB through it (the browser shows it so); an sRGB profile as it is.
    No ImageCms on this PC, or a profile it cannot use: it raises (grey_copy: Skip)"""
    import io
    from PIL import ImageCms
    prof = ImageCms.ImageCmsProfile(io.BytesIO(icc))
    if "srgb" in str(ImageCms.getProfileDescription(prof) or "").lower():
        return im
    return ImageCms.profileToProfile(im, prof, ImageCms.createProfile("sRGB"), outputMode="RGB")


def grey_copy(src, dst):
    """5.1: the picture's grey copy for the page (hf/media/drain<sid>.jpg): the picture as the browser turns it (EXIF orientation,
    photofx_draw's own first step), through its colour profile to sRGB, then its Rec.709 luma - (0.2126, 0.7152, 0.0722) on the
    stored values, never PIL's default (Rec.601) and never photofx_draw._tone_pic (it autocontrasts) - saved as a greyscale JPEG
    (mode L, quality 92) of the same pixel size: dst + ".tmp", then os.replace. Every grey pixel is its colour pixel's luma, so the
    brightness stays; a greyscale JPEG decodes to R = G = B, so the colour left is exactly 1 - the copy's opacity. Refused -
    Skip("page:picture"): a CMYK picture, an alpha channel or a transparency, more than PX_MAX pixels, a profile that cannot be
    used, any error of PIL"""
    try:
        from PIL import Image, ImageOps
        with Image.open(src) as im0:
            bands = im0.getbands()
            if im0.mode == "CMYK" or "A" in bands or "a" in bands or "transparency" in im0.info:
                raise Skip("page:picture")
            if im0.size[0] * im0.size[1] > PX_MAX:
                raise Skip("page:picture")
            icc = im0.info.get("icc_profile")
            im = ImageOps.exif_transpose(im0).convert("RGB")
        if icc:
            im = _to_srgb(im, icc)
        g = im.convert("L", (0.2126, 0.7152, 0.0722, 0))
        tmp = str(dst) + ".tmp"
        g.save(tmp, "JPEG", quality=92)
        os.replace(tmp, dst)
    except Skip:
        raise
    except Exception as e:                             # noqa: BLE001 - any picture PIL cannot read or write: no copy, the photo in colour
        raise Skip("page:picture") from e
